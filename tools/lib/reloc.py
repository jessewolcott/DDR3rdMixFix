"""Repoint lui/low-half address pairs in a MIPS program (PS-X EXE bytes).

    sites = pairs(exe, target)           # [(lui_addr, use_addrs)] forming target (+ in-block offsets)
    repoint(exe, old_lo, old_hi, new_lo) # move every reference into [old_lo, old_hi) by new_lo-old_lo

A `lui rX,hi` is followed by uses `addiu/ori/load/store ...,lo(rX)`. repoint() finds every use
whose effective address falls in the block, then rewrites its lui and all of that lui's uses. It
refuses when a lui also feeds an address outside the block (the new hi would break that use).

Why this is needed: MIPS code builds a 32-bit address in two instructions, `lui rX,hi` then a use
with a signed 16-bit low half (`addiu rY,rX,lo`, `lw rY,lo(rX)`, ...). Moving a table means
rewriting both halves of every such pair. Finding the pairs is the hard part: the use can be
several instructions after the lui, in a branch delay slot, or past a branch. lui_uses() follows
the code forward from each lui until rX is overwritten, a call clobbers it, or the window ends,
and it skips code after an unconditional jump unless a branch seen earlier lands there.
Addresses formed through gp (gp-relative) aren't handled; the blocks merge3.py moves are not
addressed that way.

Used by tools/merge3.py (audio table, state array, mdb buffer, flash file-table copy). Every
rewritten pair is logged ("lui 80091664: 80091668 -> 8000ac00" in merge.txt).
"""
import struct

BASE = 0x80010000
LOADSTORE = (0x09, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x28, 0x29, 0x2A, 0x2B, 0x2E)


def _words(exe):
    """The program's code (after the 0x800-byte header) as a list of u32 words."""
    n = (len(exe) - 0x800) // 4
    return list(struct.unpack_from(f"<{n}I", exe, 0x800))


def _s16(v):
    """16-bit value as signed."""
    return v - 0x10000 if v & 0x8000 else v


def _writes(w):
    """Register written by instruction w (None if none / unknown-safe)."""
    op = w >> 26
    if op == 0:
        return (w >> 11) & 31
    if op in (0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26):
        return (w >> 16) & 31
    if op == 3:
        return 31
    return None


def _branch_target(W, j):
    """Word index a conditional branch at index j jumps to (beq/bne/blez/bgtz, bltz/bgez and
    their -al forms), or None if W[j] isn't one."""
    x = W[j]
    op = x >> 26
    if op in (0x04, 0x05, 0x06, 0x07) or (op == 0x01 and ((x >> 16) & 31) in (0, 1, 16, 17)):
        return j + 1 + _s16(x & 0xFFFF)
    return None


def lui_uses(W, i, window=24):
    """Uses (index, effective address) of the lui at word index i, until rX is overwritten.

    Code after an unconditional j/jr (and its delay slot) is only followed again where a
    conditional branch seen since the lui (or the one the lui sits in the delay slot of) lands."""
    w = W[i]
    rt, hi = (w >> 16) & 31, w & 0xFFFF
    out = []
    targets = set()
    t = _branch_target(W, i - 1) if i > 0 else None
    if t is not None:
        targets.add(t)
    dead = False
    j = i + 1
    while j < min(len(W), i + 1 + window):
        x = W[j]
        if dead:
            if j in targets:
                dead = False
            else:
                j += 1
                continue
        t = _branch_target(W, j)
        if t is not None:
            targets.add(t)
        op, rs = x >> 26, (x >> 21) & 31
        if rs == rt and op in LOADSTORE:
            out.append((j, ((hi << 16) + _s16(x & 0xFFFF)) & 0xFFFFFFFF))
        elif rs == rt and op == 0x0D:
            out.append((j, (hi << 16) | (x & 0xFFFF)))
        if x >> 26 == 0x0F and (x >> 16) & 31 == rt:
            break
        call = op == 0x03 or (op == 0 and x & 0x3F == 0x09)
        if call and rt not in (16, 17, 18, 19, 20, 21, 22, 23, 28, 29, 30):
            if j + 1 < len(W):          # the delay slot runs before the call clobbers rX
                y = W[j + 1]
                if (y >> 21) & 31 == rt and (y >> 26) in LOADSTORE:
                    out.append((j + 1, ((hi << 16) + _s16(y & 0xFFFF)) & 0xFFFFFFFF))
            break
        uncond = (op == 0 and x & 0x3F == 0x08) or op == 0x02
        if uncond:
            # the delay slot still runs with rX
            if j + 1 < len(W):
                y = W[j + 1]
                if (y >> 21) & 31 == rt and (y >> 26) in LOADSTORE:
                    out.append((j + 1, ((hi << 16) + _s16(y & 0xFFFF)) & 0xFFFFFFFF))
            dead = True
            j += 2
            continue
        if _writes(x) == rt and not (op in LOADSTORE and op >= 0x28):
            break
        j += 1
    return out


def repoint(exe, old_lo, old_hi, new_lo, log=None):
    """Move every reference into [old_lo, old_hi) by new_lo - old_lo.

    exe: program bytes (bytearray, rewritten in place); log: list to append one line per lui.
    For each lui with a use inside the block: every use must be inside (RuntimeError otherwise),
    a new hi is chosen so each new low half fits a signed 16 bits, and the lui and its uses are
    rewritten. Returns [(lui address, [use addresses])]."""
    W = _words(exe)
    delta = new_lo - old_lo
    changed = []
    for i, w in enumerate(W):
        if w >> 26 != 0x0F:
            continue
        uses = lui_uses(W, i)
        inside = [(j, ea) for j, ea in uses if old_lo <= ea < old_hi]
        if not inside:
            continue
        outside = [(j, ea) for j, ea in uses if not (old_lo <= ea < old_hi)]
        if outside:
            raise RuntimeError(f"lui at {BASE + 4 * i:08x} also forms {[hex(e) for _, e in outside]}")
        for j, ea in inside:
            assert (W[j] >> 26) != 0x0D, "ori-formed address; not handled"
        # all uses move by delta; choose hi so every new low half fits in 16 bits signed
        news = [ea + delta for _, ea in inside]
        hi = (news[0] + 0x8000) >> 16
        for (j, ea), ne in zip(inside, news):
            lo = ne - (hi << 16)
            assert -0x8000 <= lo < 0x8000, f"cannot reach {ne:08x} from hi {hi:04x}"
            W[j] = (W[j] & 0xFFFF0000) | (lo & 0xFFFF)
        W[i] = (w & 0xFFFF0000) | (hi & 0xFFFF)
        changed.append((BASE + 4 * i, [BASE + 4 * j for j, _ in inside]))
        if log is not None:
            log.append(f"lui {BASE + 4 * i:08x}: {', '.join(f'{BASE + 4 * j:08x}' for j, _ in inside)} "
                       f"-> {', '.join(f'{n:08x}' for n in news)}")
    struct.pack_into(f"<{len(W)}I", exe, 0x800, *W)
    return changed
