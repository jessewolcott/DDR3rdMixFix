"""Alphabetical Select Music wheels: sets the sort slot (byte +20) of every song record.

How the game uses the slot (the same code on both games, Korea 2 0x8007427c, PLUS 0x80073be0; no
other code reads the byte): it lists the mode's songs in ascending slot order and opens on the
first. Pressing right goes back through that list: from the first song to the last, then the one
before it, and so on. The slot is read as a signed byte, so it must stay below 0x80.

The wheel is a ring, so the alphabet can start anywhere: START (OH NICK PLEASE NOT SO QUICK) gets the
lowest slot, and the rest run backwards from the title after it, so right goes on through the
alphabet and wraps from Z to A. A song has one slot for every mode it is in, and one list covers all
modes. A mode without the START song opens on the last title before it.

    recs = alphabetical(recs)      # 56-byte records in, the same with new slots out

    python tools/lib/wheelorder.py # self-test
"""
import re
import struct

SLOT = 20
START = "ohni"                 # the opening song: OH NICK PLEASE NOT SO QUICK
MODES = (1, 2, 4)              # +12 bits: 2ndMIX, 3rdMIX, S.S.R. (PLUS: its own song set)
REMOVED = 0x400


def title(r):
    """A record's title."""
    return r[24:56].split(b"\0")[0].decode("latin1")


def key(t):
    """Sort key of a title: case and punctuation ignored, compared word by word, digits before
    letters. "(Mucho Mambo)Sway" sorts under M and "THE RACE" under T."""
    return re.findall(r"[a-z0-9]+", t.lower().replace("'", ""))


def flags(r):
    """A record's mode flags (u32 at +12)."""
    return struct.unpack_from("<I", r, 12)[0]


def in_mode(r, bit):
    """True if the song is listed in the mode with this flag bit."""
    return bool(flags(r) & bit) and not flags(r) & REMOVED


def wheel(recs, bit):
    """Titles of one mode's wheel as a player sees them: the opening song, then pressing right."""
    w = sorted((r for r in recs if in_mode(r, bit)), key=lambda r: r[SLOT])
    return [title(r) for r in w[:1] + w[:0:-1]]


def alphabetical(recs, start=START):
    """The records with every song's slot set for A-Z wheels that open on the song with code
    `start`; everything else is unchanged."""
    order = sorted((i for i, r in enumerate(recs) if any(in_mode(r, b) for b in MODES)),
                   key=lambda i: (key(title(recs[i])), title(recs[i])))
    n = next(n for n, i in enumerate(order) if recs[i][:5].split(b"\0")[0].decode("latin1") == start)
    order = order[n:] + order[:n]                    # as seen going right
    if len(order) >= 0x80:
        raise ValueError(f"{len(order)} songs: the slot is a signed byte")
    out = [bytearray(r) for r in recs]
    for s, i in enumerate(order[:1] + order[:0:-1], 1):
        out[i][SLOT] = s
    return [bytes(r) for r in out]


def is_ring(titles):
    """True if the titles, as a ring, are alphabetical (one wrap from Z to A at most)."""
    k = [(key(t), t) for t in titles]
    return sum(a > b for a, b in zip(k, k[1:] + k[:1])) <= 1


def selftest():
    """Checks overlapping modes, a mode without the opening song, a removed song and a system record."""
    def rec(code, t, f):
        return struct.pack("<4s8xI8x32s", code, f, t.encode())
    r = [rec(b"race", "THE RACE", 2), rec(b"much", "(Mucho Mambo)Sway", 6), rec(b"nove", "20,NOVEMBER", 2),
         rec(b"ohni", "OH NICK", 6), rec(b"para", "PARANOiA", 1), rec(b"myfi", "MY FIRE", 1), rec(b"getu", "GET UP'N MOVE", 1),
         rec(b"etup", "GET UP", 3), rec(b"gone", "GONE", 0x401), rec(b"name", "Name Entry", 0)]
    o = alphabetical(r)
    assert wheel(o, 1) == ["MY FIRE", "PARANOiA", "GET UP", "GET UP'N MOVE"], wheel(o, 1)
    assert wheel(o, 2) == ["OH NICK", "THE RACE", "20,NOVEMBER", "GET UP", "(Mucho Mambo)Sway"], wheel(o, 2)
    assert wheel(o, 4) == ["OH NICK", "(Mucho Mambo)Sway"], wheel(o, 4)
    assert all(is_ring(wheel(o, b)) for b in MODES)
    assert all(a[:SLOT] + a[SLOT + 1:] == b[:SLOT] + b[SLOT + 1:] for a, b in zip(r, o))
    assert o[-2:] == r[-2:]
    print("wheelorder: ok")


if __name__ == "__main__":
    selftest()
