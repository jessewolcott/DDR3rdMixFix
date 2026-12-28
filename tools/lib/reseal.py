"""Reseal the flash checksum file (C1 at 0xFE0000) of a 3rdMIX-era image after patching.

The 3rdMIX-era games other than Korea 2 check the per-block sums at boot ("ERROR 147/177
Checksum error", with the bad chips listed). checksum.regenerate rewrites the sums and then
balances the last block with spare bytes. The spare bytes used here are the last 1 KB before
the file table at 0xFE4000, which is 0xFF padding on all five discs (the 0xFEF000 area DDRShine
uses is not free on the 3rdMIX Asia disc).

    reseal(G, C) -> (bad_before, bad_after) or raises if the spare bytes are not free

Used by tools/fix3.py after patching (so merge3.py's output is sealed too) and tools/testdisc.py.
makedisc.py has its own onboard-only reseal (cdpaths.reseal_onboard) for the bytes it changes
when it writes a disc. Format of the checksum file: checksum.py; both are in the shared library
(lib/k573tools/k573/), which tools/fix3.py and tools/testdisc.py put on sys.path.
"""
import checksum

CK = 0xFE0000
COMP = range(0xFE3C00, 0xFE4000)


def comp_free(G) -> bool:
    """True if the spare bytes 0xFE3C00-0xFE4000 are all 0xff (not yet used by a reseal)."""
    return set(G[COMP.start:COMP.stop]) == {0xFF}


def reseal(G: bytearray, C: bytes, force=False):
    """Recompute every block sum of checksum.dat (onboard and card) after a patch.

    G: onboard image (bytearray, rewritten in place: the sums at 0xFE0000 and the spare bytes);
    C: card image; force: reseal even though the spare bytes were already used by an earlier
    reseal of this image. Returns (bad blocks before, bad blocks after) as checksum.verify lists;
    after is [] on success. Raises ValueError if the spare bytes are in use and not force."""
    ck = bytes(G[CK:CK + 0x2000])
    # zero_is_no_card: a card block count of 0 means no card (DDR USA), not 0xe0 as on EXTREME
    before = checksum.verify(G, C, ck, zero_is_no_card=True)
    if not (comp_free(G) or force):
        raise ValueError("checksum spare bytes at 0xFE3C00 are in use")
    checksum.regenerate(G, C, ck, CK, comp=COMP, zero_is_no_card=True)
    after = checksum.verify(G, C, bytes(G[CK:CK + 0x2000]), zero_is_no_card=True)
    return before, after
