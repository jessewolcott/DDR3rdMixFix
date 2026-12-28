"""Quality-of-life patches for the 3rd-era DDR programs (docs/fix-*.md, docs/wheel-timer.md).

    python tools/fix3.py list                         # which fixes apply to which version, with addresses
    python tools/fix3.py apply --version k2 [--fix ssr style vivid hidden timer] [--seconds 60] [--out Source/out/k2]
    python tools/fix3.py apply --version k2 --base-g G.bin --base-c C.bin --out DIR   # patch other images

Examples:
    python tools/fix3.py apply --version k2 --fix ssr --out Source/out/k2_ssr_only
    python tools/fix3.py apply --version plus --fix timer --seconds 90 --out Source/out/plus_90s

You normally don't run `apply` by hand: tools/merge3.py calls apply() on its merged images
(Korea 2: ssr style vivid hidden timer; PLUS: style hidden timer). Without --base-g, `apply` patches
the stock image of the stand-alone disc named by --version (tools/versions.py).

Fixes (all program patches; the song database is not touched). The mode codes below are entered
with the cabinet's menu buttons: L = the left (<) button, R = the right (>) button.
  ssr     SSR mode is the default (game mode byte = 2); the code L R L + Start gives 3rdMIX mode,
          L L R R 2ndMIX, L L L R R R L R SSR as before          (3rdMIX Asia, Korea, Korea 2)
  style   the SINGLE/VERSUS/UNISON/DOUBLE pop-up opens on every 1P/2P Start, no L+R hold  (all five)
  vivid   arrow-skin bit (player options +0x4c bits 4-5) starts at 1 in every mode: VIVID in SSR mode,
          normal arrows in the others (stock: 0 = FLAT in SSR mode)          (3rdMIX Asia, Korea, Korea 2)
  hidden  the four AMD remixes ignore the character check                    (3rdMIX Asia, Korea, Korea 2, PLUS)
  timer   Select Music gives --seconds N (default 60, at most 99) instead of 15; the pauses
          (2 s per new song, 3 s of scrolling) stay as stock (docs/wheel-timer.md)      (all five)

Sites are found by code pattern (the Korea 2 code, with address immediates masked), so the same
patch works on every version whose code matches; `list` shows what was found. Each site's old word
is checked before writing. Writes GAME.DAT (onboard flash image, program patched in place) and
CARD.DAT (copied) to --out, plus patches.txt (one line per changed word), with the flash checksum
file resealed (tools/lib/reseal.py): every version except Korea 2 checks it at boot.

(This docstring is plain ASCII on purpose: argparse prints it for --help, and a Windows console
using cp1252 can't print the arrow characters the docs use.)
"""
import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib", "k573tools", "k573"))   # the shared library
sys.path.insert(0, HERE)

from reseal import reseal  # noqa: E402
import ddrfs  # noqa: E402
import mips  # noqa: E402
import versions  # noqa: E402

NOP = 0x00000000
FIXES = ("ssr", "style", "vivid", "hidden", "timer")
TIMER_SECONDS = 60          # default for --seconds
STOCK_LIMIT = 0x1C2         # 450 updates at 30 per second = 15 s


def _norm(w):
    """Instruction word with version-dependent parts masked (jumps, lui, address offsets).

    Returns None for j/jal (any target matches), the opcode/registers only for lui, loads, stores
    and addiu from a register other than zero (their immediates are addresses that move between
    versions), and the whole word otherwise (constants such as `li v0,1` must match exactly).
    Same rule as tools/lib/portmatch.norm."""
    op = w >> 26
    if op in (2, 3):
        return None
    if op == 0x0F or (op in mips._LOADSTORE and op != 0x09) or (op == 0x09 and (w >> 21) & 31 != 0):
        return w & 0xFFFF0000
    return w


class Ref:
    """Korea 2's program, the reference the patterns are cut from (loaded once, from the user's
    Korea 2 disc in Source/; no Konami code is stored in this repo)."""
    _p = None

    @classmethod
    def prog(cls):
        """The Korea 2 program as a mips.Prog (read on first use, then cached)."""
        if cls._p is None:
            cls._p = mips.Prog(versions.Version("k2").exe)
        return cls._p


def locate(p, k2_addr, n=8):
    """Addresses in program p whose surroundings match Korea 2's code around k2_addr.

    p: a mips.Prog; k2_addr: an address in Korea 2's program; n: words compared on each side.
    The pattern is the 2n+1 words around k2_addr, masked with _norm(). The centre word itself
    must be identical (it is the word the fix rewrites, so its old value has to be the same).
    Returns every matching address in p; callers want exactly one."""
    r = Ref.prog()
    pat = [_norm(r.w(k2_addr + 4 * k)) for k in range(-n, n + 1)]
    own = r.w(k2_addr)
    W = p.words
    return [p.base + 4 * i for i in range(n, len(W) - n - 1)
            if W[i] == own and all(x is None or _norm(W[i - n + k]) == x for k, x in enumerate(pat))]


# ---- fix definitions: (k2 address, old word, new word, note)
# ssr and vivid are given as Korea 2 sites and carried to other versions with locate(); style,
# hidden and timer have their own finders below because their code differs a little more.
SSR_SITES = [
    (0x8001d8ac, 0x24020001, 0x24020002, "title idle reset: mode = 1 -> 2"),
    (0x8001dee8, 0x00C01021, 0x24020002, "per-credit init: mode = a2 (1) -> 2"),
    (0x8001e55c, 0x24030001, 0x24030002, "title entry: mode = 1 -> 2"),
    (0x800206a4, 0x24020001, 0x24020002, "attract/title setup: mode = 1 -> 2"),
    (0x800202ac, 0x24020001, 0x24020002, "attract loop entry: mode = 1 -> 2"),
    (0x80020e30, 0x24020001, 0x24020002, "ranking after game over: mode = 1 -> 2"),
]
VIVID_SITES = [
    (0x800233a0, 0x38420002, 0x24020001, "skin bit = (mode != 2) -> 1"),
    (0x800233a4, 0x0002102B, NOP, ""),
]


def find_style(p):
    """First ◄+► check of the Start handler: lb v0,0x14(s6) (the 'always pop-up' flag) then
    beqz v0 -> no pop-up. The beqz becomes a nop.

    p: a mips.Prog. Returns [(address, old word, NOP, note)] with one site, or [] if the
    pattern isn't in this program. Korea 2's code (docs/fix-play-style.md):
        andi v0,v1,0x40 ; beqz ... ; andi v0,v1,0x20 ; bnez ...   (both menu buttons held?)
        lb   v0,0x14(s6)  ; ... ; beqz v0,<plain single>         (flag set? else no pop-up)
    """
    W = p.words
    for i in range(len(W) - 8):
        # andi v0,v1,0x40 / beq-type / andi v0,v1,0x20 / bne-type: the menu-button test
        if W[i] == 0x30620040 and W[i + 2] == 0x30620020 and W[i + 1] >> 26 == 4 and W[i + 3] >> 26 == 5:
            for j in range(i + 4, i + 9):
                # lb v0,0x14(s6) (the flag at scene block + 0x14), then beqz v0 two words on
                if W[j] == 0x82C20014 and W[j + 2] >> 16 == 0x1040:
                    return [(p.base + 4 * (j + 2), W[j + 2], NOP, "no Left+Right held and flag 0 -> skip pop-up: nop")]
    return []


def find_hidden(p):
    """The four character-pair checks (record flags 0x10/0x20/0x80/0x40 vs the chosen pair at
    player byte 0xd): each ends in bne v1,v0,<not available>, which becomes a nop.

    p: a mips.Prog. Returns the four sites [(address, old word, NOP, note)], or [] unless exactly
    four are found (DDR USA has no character-locked songs, so it gets [])."""
    W = p.words
    out = []
    for i, w in enumerate(W):
        if w == 0x8223000D:                                    # lb v1, 0xd(s1)
            for j in range(i + 1, i + 6):
                if W[j] >> 16 == 0x1462 and W[j + 1] == NOP:   # bne v1, v0, X ; nop
                    out.append((p.base + 4 * j, W[j], NOP, "character check: nop"))
                    break
    return out if len(out) == 4 else []


def _end(p, a):
    """Address after the first jr ra at or after a: a cheap end-of-function marker (the delay
    slot after jr ra is not included)."""
    i = (a - p.base) // 4
    while p.words[i] != 0x03E00008:
        i += 1
    return p.base + 4 * i + 4


def _imm(w, v):
    """Instruction word w with its 16-bit immediate replaced by v (negative v wraps, e.g. -1798
    -> 0xf8fa)."""
    return (w & 0xFFFF0000) | (v & 0xFFFF)


def find_timer(p, seconds=TIMER_SECONDS):
    """Select Music's limit (docs/wheel-timer.md): 450 updates (0x1c2) at 30 per second. The update
    function is found by its resting-pause test (slti 0x1f; ..; slti 0x12c), the scene handler as
    its only caller. 12 immediates change: 11 that are the limit or derived from it, plus the
    resting-pause cut-off (300 = limit - 150, so the pause still stops when 5 is shown).

    p: a mips.Prog; seconds: 1..99 (the on-screen counter has two digits). Returns the 12 sites
    [(address, old word, new word, note)] sorted by address, or [] if not found.
    Raises SystemExit for seconds outside 1..99."""
    if not 1 <= seconds <= 99:
        raise SystemExit("--seconds must be 1..99 (the display has two digits)")
    L = 30 * seconds
    W = p.words
    for i in range(len(W) - 2):
        # slti v0,v1,0x1f ; <one word> ; slti v0,v1,0x12c: "31 <= counter < 300", the resting
        # pause test. PLUS has the same test in another screen; _timer_sites rejects that one.
        if W[i] == 0x2862001F and W[i + 2] == 0x2862012C:
            s = _timer_sites(p, p.base + 4 * i, L)
            if s:
                return s
    return []


def _timer_sites(p, rest, L):
    """The 12 sites if `rest` is in Select Music's update (some versions have the same pause test on
    another screen; that one doesn't match the counts and is skipped).

    p: a mips.Prog; rest: address of the `slti 0x1f` of the resting-pause test; L: the new limit
    in updates (30 x seconds). The update function runs from its `addiu sp,sp,-N` to the first
    `jr ra` after `rest`; the scene handler is the update's only caller, bounded the same way.
    Every expected word must appear exactly the expected number of times in its range, or the
    result is [] (that's what rejects look-alikes). Returns [(address, old, new, note)]."""
    f = p.func_start(rest)
    e = _end(p, rest)
    calls = p.calls(f)   # jal sites of the update: Select Music's scene handler, and only it
    if len(calls) != 1:
        return []
    h = p.func_start(calls[0])
    he = _end(p, calls[0])

    def slti_1da(w):            # Korea/PLUS: slti v0,v0,0x1da; USA: slti v1,v1,0x1da
        return w >> 26 == 0x0A and w & 0xFFFF == 0x1DA

    want = [  # (range, match, count, new value, note)
        ((f, e), 0x288201C2, 1, L, "update: fade-out starts at the limit (slti a0)"),
        ((f, e), 0x2482FE40, 1, -(L - 2), "update: fade level = counter - (limit - 2)"),
        ((f, e), 0x240201DF, 1, L + 29, "update: seconds shown = (limit + 29 - counter) / 30"),
        ((f, e), 0x286201C2, 2, L, "update: event-mode hold / scrolling pause run to the limit"),
        ((f, e), 0x284201C2, 1, L, "update: time up"),
        ((f, e), 0x2862012C, 1, L - 150, "update: resting pause stops when 5 is shown"),
        ((h, he), 0x284201C2, 2, L, "handler: counter < limit? (Start sets it to the limit / unpicked players take the highlighted song)"),
        ((h, he), 0x240201C2, 2, L, "handler: li limit (counter := limit on Start / counter == limit: time-up sound)"),
        ((h, he), slti_1da, 1, L + 24, "handler: leave the screen 0.8 s after the limit"),
    ]
    out = []
    for (lo, hi), match, n, val, note in want:
        hits = [a for a in range(lo, hi, 4) if (match(p.w(a)) if callable(match) else p.w(a) == match)]
        if len(hits) != n:
            return []
        out += [(a, p.w(a), _imm(p.w(a), val), note) for a in hits]
    return sorted(out)


def sites(p, fix, seconds=TIMER_SECONDS):
    """The patch sites of one fix in program p.

    p: a mips.Prog; fix: one of FIXES; seconds: for the timer fix only.
    Returns [(address, old word, new word, note)], or [] when the fix doesn't apply to this
    program (pattern not found, more than one match, or, for ssr, no S.S.R. code table)."""
    if fix == "timer":
        return find_timer(p, seconds)
    if fix == "style":
        return find_style(p)
    if fix == "hidden":
        return find_hidden(p)
    table = {"ssr": SSR_SITES, "vivid": VIVID_SITES}[fix]
    out = []
    for k2a, old, new, note in table:
        hits = locate(p, k2a)
        if len(hits) != 1 or p.w(hits[0]) != old:
            return []
        out.append((hits[0], old, new, note))
    # the S.S.R. entry of the mode-code table: <<<>>><> (0 = left, 1 = right), 0xff, mode 2
    if fix == "ssr" and p.code.find(bytes([0, 0, 0, 1, 1, 1, 0, 1, 0xFF, 2])) < 0:
        return []                                              # no SSR code table: no SSR mode
    return out


def program_offset(fs, prog_hash):
    """Byte offset of the game program inside the onboard image.

    fs: a ddrfs.FlashFS of the image; prog_hash: the program's file-table hash. The program is
    a raw (uncompressed) file on the onboard flash, so its words can be patched in place."""
    sec, dev, flags, size = fs.entry(prog_hash)
    assert dev == 0 and flags == 0, "program is stored raw on the onboard flash"
    return sec * 0x800


def apply(vid, fixes, out, base_g=None, base_c=None, seconds=TIMER_SECONDS):
    """Patch the fixes into an onboard image and write it out.

    vid: a version id (tools/versions.py: 3rd, k1, k2, plus, usa); fixes: names from FIXES;
    out: output folder; base_g/base_c: image files to patch instead of the stock ones (merge3.py
    passes its merged images); seconds: the timer length.
    The sites are searched in the version's *stock* program (v.exe) and written at the program's
    position in the given image, so a merged image whose program grew (by the appended entry
    stub) still matches: the stub sits after all the patched code. For `plus`, merge3.py passes
    the SuperDisc DVD's PLUS image; its program has the same code layout as the stand-alone PLUS
    disc's (the old-word check at every site would stop the run otherwise).
    Writes OUT/GAME.DAT (resealed), OUT/CARD.DAT (unchanged copy; not written for DDR USA, which
    has no card) and OUT/patches.txt. Prints each changed word.
    Returns [(fix, address, old, new, note)]. Raises SystemExit if a site holds an unexpected
    word. A fix whose sites aren't found is skipped with a message, not an error."""
    v = versions.Version(vid)
    G = bytearray(open(base_g, "rb").read() if base_g else v.G)
    C = bytes(open(base_c, "rb").read() if base_c else v.C)
    p = mips.Prog(v.exe)
    # the program may have moved (tools/merge3.py grows it): take its place from the image's table
    poff = program_offset(ddrfs.FlashFS(bytes(G), C), v.prog_hash)
    assert bytes(G[poff:poff + len(v.exe)]) == v.exe or base_g, "image program differs from the version's"
    done = []
    for fix in fixes:
        s = sites(p, fix, seconds)
        if not s:
            print(f"{vid}: {fix} does not apply (sites not found)")
            continue
        for a, old, new, note in s:
            o = poff + p.off(a)
            cur = struct.unpack_from("<I", G, o)[0]
            if cur != old:
                raise SystemExit(f"{vid} {fix} {a:08x}: expected {old:08x}, found {cur:08x}")
            struct.pack_into("<I", G, o, new)
            done.append((fix, a, old, new, note))
    bad_before, bad_after = reseal(G, C)
    note = f"checksum resealed ({len(bad_before)} blocks bad before, {len(bad_after)} after)"
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "GAME.DAT"), "wb").write(G)
    if v.C != b"\0" * 16:
        open(os.path.join(out, "CARD.DAT"), "wb").write(C)
    with open(os.path.join(out, "patches.txt"), "w", encoding="utf-8") as f:
        for fix, a, old, new, n in done:
            f.write(f"{fix:7} {a:08x} {old:08x} -> {new:08x}  {n}\n")
        f.write(note + "\n")
    for fix, a, old, new, n in done:
        print(f"{vid}: {fix:7} {a:08x} {old:08x} -> {new:08x}  {n}")
    print(f"{vid}: {note}; wrote {out}")
    return done


def main():
    """Command line: `list` prints every fix's sites for all five versions (one line per version
    and fix, '-' where it doesn't apply); `apply` calls apply() for one version."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    a = sub.add_parser("apply")
    a.add_argument("--version", required=True, choices=list(versions.VERSIONS))
    a.add_argument("--fix", nargs="+", choices=FIXES, default=list(FIXES))
    a.add_argument("--out")
    a.add_argument("--base-g")
    a.add_argument("--base-c")
    a.add_argument("--seconds", type=int, default=TIMER_SECONDS, help="timer fix: Select Music seconds (1-99)")
    x = ap.parse_args()
    if x.cmd == "list":
        for vid in versions.VERSIONS:
            p = mips.Prog(versions.Version(vid).exe)
            for fix in FIXES:
                s = sites(p, fix)
                print(f"{vid:5} {fix:7} " + (", ".join(f"{a:08x}" for a, *_ in s) if s else "-"))
    else:
        apply(x.version, x.fix, x.out or os.path.join(versions.SOURCE, "out", x.version), x.base_g, x.base_c,
              x.seconds)


if __name__ == "__main__":
    main()
