"""Find code in one MIPS program that matches code around an address in another.

Instruction words are compared with version-dependent parts masked (jump targets, lui
immediates, load/store offsets), so relocated copies of the same code still match.

    locate(ref, p, addr, n=8) -> [addresses in p]
"""
import mips

_LS = mips._LOADSTORE


def norm(w):
    op = w >> 26
    if op in (2, 3):
        return None
    if op == 0x0F or (op in _LS and op != 0x09) or (op == 0x09 and (w >> 21) & 31 != 0):
        return w & 0xFFFF0000
    return w


def locate(ref, p, addr, n=8, before=None, after=None):
    b = n if before is None else before
    a = n if after is None else after
    pat = [norm(ref.w(addr + 4 * k)) for k in range(-b, a + 1)]
    W = p.words
    return [p.base + 4 * i for i in range(b, len(W) - a - 1)
            if all(x is None or norm(W[i - b + k]) == x for k, x in enumerate(pat))]


def best(ref, p, addr, sizes=(12, 10, 8, 6, 5, 4)):
    """Unique match using the widest window that gives exactly one hit; tries one-sided windows too."""
    for n in sizes:
        for b, a in ((n, n), (n, 0), (0, n)):
            h = locate(ref, p, addr, before=b, after=a)
            if len(h) == 1:
                return h[0], (b, a)
    return None, None
