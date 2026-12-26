"""Reseal the flash checksum file (C1 at 0xFE0000) of a 3rdMIX-era image after patching.

The 3rdMIX-era games other than Korea 2 check the per-block sums at boot ("ERROR 147/177
Checksum error", with the bad chips listed). checksum.regenerate rewrites the sums and then
balances the last block with spare bytes. The spare bytes used here are the last 1 KB before
the file table at 0xFE4000, which is 0xFF padding on all five discs (the 0xFEF000 area DDRShine
uses is not free on the 3rdMIX Asia disc).

    reseal(G, C) -> (bad_before, bad_after) or raises if the spare bytes are not free
"""
import checksum

CK = 0xFE0000
COMP = range(0xFE3C00, 0xFE4000)


def comp_free(G) -> bool:
    return set(G[COMP.start:COMP.stop]) == {0xFF}


def reseal(G: bytearray, C: bytes, force=False):
    """force: the spare bytes were already used by an earlier reseal of this image."""
    ck = bytes(G[CK:CK + 0x2000])
    before = checksum.verify(G, C, ck)
    if not (comp_free(G) or force):
        raise ValueError("checksum spare bytes at 0xFE3C00 are in use")
    checksum.regenerate(G, C, ck, CK, comp=COMP)
    after = checksum.verify(G, C, bytes(G[CK:CK + 0x2000]))
    return before, after
