"""Point a stock 3rdMIX-era flash image at the file names it has on a SuperDisc.

A stock image boots through a small loader at flash offset 0x800 that opens
"/cdrom/game.dat"; the game program itself opens "/CARD.DAT" (under /cdrom) for the
PC card image.  On a SuperDisc each game's images live at /cdrom/IN/<name>, so the
SuperDisc builds rewrite both strings (Korea 2 on the DVD: "/cdrom/IN/3KG" and
"/IN/3KC").  Left alone, the loader cannot find game.dat, falls back to
/iffs/s573/config.dat and stops with "ERROR 118 Config file error".

    retarget(G, "/cdrom/IN/X1G", "/IN/X1C") -> list of (offset, old, new)
"""
import re

LOADER = re.compile(rb"/cdrom/[ -~]*?\0")
CARD = re.compile(rb"/CARD\.DAT\0|/IN/[0-9A-Z]{3}\0")


def _put(G, m, new):
    """Overwrite regex match m in G with new + NUL, padded to the old length. Returns
    (offset, old string, new string); ValueError if new is longer."""
    old = m.group()
    b = new.encode("ascii") + b"\0"
    if len(b) > len(old):
        raise ValueError(f"{new!r} longer than {old!r}")
    G[m.start():m.start() + len(old)] = b.ljust(len(old), b"\0")
    return (m.start(), old.rstrip(b"\0").decode(), new)


def retarget(G: bytearray, onboard: str, card: str | None):
    """Rename the loader's image path and the program's card path in onboard image G (in place).

    onboard e.g. '/cdrom/IN/X1G'; card e.g. '/IN/X1C' (path under /cdrom) or None.
    The loader path is the first "/cdrom/..." string in 0x800-0x2000 (the loader); the card path
    is the one "/CARD.DAT" or "/IN/xxx" string after 0x2000 (already-retargeted images match too).
    Returns [(offset, old, new)]; ValueError if a string isn't found or is ambiguous.
    Used by tools/testdisc.py; makedisc.py uses cdpaths.name_images (lib/k573tools/k573) instead."""
    done = []
    m = LOADER.search(G, 0x800, 0x2000)
    if not m:
        raise ValueError("loader path not found")
    done.append(_put(G, m, onboard))
    if card:
        hits = [m for m in CARD.finditer(G) if m.start() > 0x2000]
        if len(hits) != 1:
            raise ValueError(f"card path: {len(hits)} candidates")
        done.append(_put(G, hits[0], card))
    return done
