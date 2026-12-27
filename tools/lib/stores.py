"""Constant stores in a 3rd-era program: for each fixed RAM address (lui-based or gp-relative), the
constants the code stores there (addiu rX, zero, K shortly before sb/sh/sw rX). The scene variable
is the address with the most distinct small constants (the same trick as DDRShine's mixprofile).

    python tools/lib/stores.py PROG.EXE [top]

Prints the `top` (default 20) addresses with the most constant stores: address, number of
distinct (store, constant) pairs, and the first constants. A research helper: it is how scene
and mode variables (Korea 2: scene 0x800d5ab0, mode 0x800d5abc) are spotted. Not used by the build.
"""
import sys
from collections import defaultdict

import mips


def const_stores(p):
    """{address: {(store opcode, constant): [store addresses]}} for program p (mips.Prog).
    The address comes from gp + offset or from the nearest preceding lui of the base register;
    the constant from an `addiu rt,zero,K` shortly before (or 0 for stores of $zero)."""
    gp = mips.find_gp(p)
    res = defaultdict(lambda: defaultdict(list))
    W = p.words
    for i, x in enumerate(W):
        op = x >> 26
        if op not in (0x28, 0x29, 0x2B):
            continue
        rs, rt, imm = (x >> 21) & 31, (x >> 16) & 31, x & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        ea = None
        if rs == 28 and gp:
            ea = (gp + simm) & 0xFFFFFFFF
        else:
            for j in range(i - 1, max(i - 16, 0), -1):
                y = W[j]
                if y >> 26 == 0x0F and (y >> 16) & 31 == rs:
                    ea = (((y & 0xFFFF) << 16) + simm) & 0xFFFFFFFF
                    break
                if ((y >> 11) & 31 == rs and y >> 26 == 0) or ((y >> 16) & 31 == rs and y >> 26 in (8, 9, 0x0D, 0x23)):
                    break
        if ea is None:
            continue
        val = None
        if rt == 0:
            val = 0
        else:
            for j in range(i - 1, max(i - 8, 0), -1):
                y = W[j]
                if y >> 26 == 9 and (y >> 21) & 31 == 0 and (y >> 16) & 31 == rt:
                    v = y & 0xFFFF
                    val = v - 0x10000 if v & 0x8000 else v
                    break
                if (y >> 16) & 31 == rt or (y >> 11) & 31 == rt:
                    break
        if val is not None:
            res[ea][(op, val)].append(p.base + 4 * i)
    return res


if __name__ == "__main__":
    p = mips.Prog(sys.argv[1])
    top = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    r = const_stores(p)
    rank = sorted(r.items(), key=lambda kv: -len(kv[1]))[:top]
    for ea, vals in rank:
        print(hex(ea), len(vals), sorted({v for (_, v) in vals})[:40])
