"""MIPS helpers for the 3rd-era programs (PS-X EXE, loaded at the header's address, file offset 0x800):
disassembly (capstone), address references (lui + addiu/ori/lw/sw...), callers of a function.

    python tools/lib/mips.py dis PROG.EXE 0x80012345 [count]
    python tools/lib/mips.py refs PROG.EXE 0x800160e4        # code that forms this address
    python tools/lib/mips.py calls PROG.EXE 0x80023456        # jal sites

Get a PROG.EXE with `python tools/versions.py extract` (Source/work/<id>_prog.exe). In code:

    p = Prog(exe_bytes_or_path)
    p.w(0x80023774)          # instruction word at an address
    p.off(0x80023774)        # file offset of that address
    p.refs(0x800d5abc)       # instructions forming this address with lui + low half
    p.calls(0x8007450c)      # jal sites
    p.func_start(a)          # nearest preceding `addiu sp,sp,-N`

Needs capstone (only for dis()).
"""
import struct
import sys

import capstone

_md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)
_LOADSTORE = (0x09, 0x0D, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x28, 0x29, 0x2A, 0x2B, 0x2E)


class Prog:
    """A PS-X EXE: raw (all bytes), base (load address), code (bytes after the 0x800 header),
    end, and words (the code as u32s)."""

    def __init__(self, path_or_bytes):
        """path_or_bytes: a file path or the program bytes. Asserts the PS-X EXE magic."""
        d = open(path_or_bytes, "rb").read() if isinstance(path_or_bytes, str) else bytes(path_or_bytes)
        assert d[:8] == b"PS-X EXE"
        self.raw = d
        self.base = struct.unpack_from("<I", d, 0x18)[0]
        self.code = d[0x800:]
        self.end = self.base + len(self.code)
        self.words = struct.unpack_from("<%dI" % (len(self.code) // 4), self.code)

    def off(self, a):
        """File offset of a RAM address."""
        return a - self.base + 0x800

    def w(self, a):
        """Instruction word at RAM address a."""
        return self.words[(a - self.base) // 4]

    def dis(self, a, n=40):
        """Disassembly of n words from address a, one "address word mnemonic operands" line each."""
        out = []
        o = a - self.base
        for i in _md.disasm(self.code[o:o + 4 * n], a):
            out.append(f"{i.address:08x}  {struct.unpack_from('<I', self.code, i.address - self.base)[0]:08x}  "
                       f"{i.mnemonic:8} {i.op_str}")
        return "\n".join(out)

    def refs(self, target, window=16):
        """Instructions whose effective address (lui rX,hi + addiu/ori/load/store via rX) is target."""
        hits = []
        for i, w in enumerate(self.words):
            if w >> 26 != 0x0F:
                continue
            rt, hi = (w >> 16) & 31, w & 0xFFFF
            if hi not in ((target + 0x8000) >> 16 & 0xFFFF, target >> 16):
                continue
            for j in range(i + 1, min(i + 1 + window, len(self.words))):
                x = self.words[j]
                op, rs, imm = x >> 26, (x >> 21) & 31, x & 0xFFFF
                if rs == rt and op in _LOADSTORE:
                    ea = ((hi << 16) | imm) if op == 0x0D else ((hi << 16) + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xFFFFFFFF
                    if ea == target:
                        hits.append(self.base + 4 * j)
                if x >> 26 == 0x0F and (x >> 16) & 31 == rt:
                    break
        return hits

    def calls(self, target):
        """Addresses of every `jal target`."""
        jal = 0x0C000000 | ((target >> 2) & 0x3FFFFFF)
        return [self.base + 4 * i for i, w in enumerate(self.words) if w == jal]

    def func_start(self, a):
        """Walk back to the likely function start (addiu sp,sp,-N). None if there is none.
        A heuristic: leaf functions without a stack frame give the start of an earlier function."""
        i = (a - self.base) // 4
        while i > 0:
            w = self.words[i]
            if w >> 16 == 0x27BD and w & 0x8000:
                return self.base + 4 * i
            i -= 1
        return None


def main(argv):
    """Command line: dis | refs | calls PROG.EXE ADDR [count]."""
    p = Prog(argv[1])
    a = int(argv[2], 16)
    if argv[0] == "dis":
        print(p.dis(a, int(argv[3]) if len(argv) > 3 else 40))
    elif argv[0] == "refs":
        for h in p.refs(a):
            print(hex(h), "in", hex(p.func_start(h) or 0))
    elif argv[0] == "calls":
        for h in p.calls(a):
            print(hex(h), "in", hex(p.func_start(h) or 0))


if __name__ == "__main__":
    main(sys.argv[1:])


def gp_refs(p, target, gp=None):
    """Instructions addressing target as gp + imm (3rd-era gp: set at the program's entry)."""
    if gp is None:
        gp = find_gp(p)
    imm = (target - gp) & 0xFFFF
    if not -0x8000 <= target - gp < 0x8000:
        return []
    return [p.base + 4 * i for i, w in enumerate(p.words)
            if (w >> 21) & 31 == 28 and w & 0xFFFF == imm and (w >> 26) in _LOADSTORE]


def find_gp(p):
    """The global pointer the program sets at start-up (first `lui gp,hi` + `addiu gp,gp,lo`
    pair), or None. Korea 2: 0x800d3bb8 (docs/versions.md)."""
    for i, w in enumerate(p.words):
        if w >> 16 == 0x3C1C and p.words[i + 1] >> 16 == 0x279C:
            lo = p.words[i + 1] & 0xFFFF
            return ((w & 0xFFFF) << 16) + (lo - 0x10000 if lo & 0x8000 else lo)
    return None
