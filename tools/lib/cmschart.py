"""The charts file (.cms) of the 3rd-era games, and the one difference between their versions.

A decompressed .cms is a run of chunks {u32 size (including itself), data}, ended by a zero word.
The first chunk is the tempo map. Each later one is a chart, whose second word is its type:

    low byte 0x00 single, 0x01 couple (2ndMIX songs only), 0x02 double
    high byte 0x00 BASIC, 0x01 ANOTHER, 0x02 MANIAC, 0x04 beginner (single only)

Only DDR USA and Dancing Stage EuroMIX have the beginner chart; 3rdMIX, the Korean builds and PLUS
don't know it. Taking it out gives the older games' file: for most songs that EuroMIX shares with
3rdMIX or PLUS the result is byte-identical to theirs.

    old = strip_beginner(new)      # both decompressed

    python tools/lib/cmschart.py   # self-test on the discs in Source/: EuroMIX vs PLUS
"""
import os
import struct
import sys

BEGINNER = 0x0400


def chunks(d):
    """The chunks of a decompressed .cms (each with its size word), without the ending zero word.
    Raises ValueError if the sizes don't lead exactly to the zero word at the end of the file."""
    out, o = [], 0
    while o + 4 <= len(d):
        n = struct.unpack_from("<I", d, o)[0]
        if n == 0 and o + 4 == len(d):
            return out
        if n < 8 or o + n > len(d):
            break
        out.append(bytes(d[o:o + n]))
        o += n
    raise ValueError(f"not a .cms file: bad chunk at {o:#x}")


def chart_type(chunk):
    """The type word of a chart chunk (not meaningful for the first chunk, the tempo map)."""
    return struct.unpack_from("<I", chunk, 4)[0]


def strip_beginner(d):
    """The decompressed .cms without its beginner chart; unchanged if it has none."""
    ch = chunks(d)
    keep = ch[:1] + [c for c in ch[1:] if chart_type(c) != BEGINNER]
    return b"".join(keep) + b"\0" * 4


def selftest():
    """Strip every EuroMIX chart file that PLUS also has and compare. Songs whose chart set PLUS
    lists with couple charts, or whose charts were revised, differ; print the count of each.
    Returns True if at least one song matches and none keeps a beginner chart."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(here))
    import versions
    euro, plus = versions.Version("euro"), versions.Version("plus")
    same, differ = [], []
    for r in euro.records():
        code = versions.rec_fields(r)["code"]
        name = f"data/mdb/{code}/{code}.cms"
        if euro.fs.entry(name) is None or plus.fs.entry(name) is None:
            continue
        s = strip_beginner(euro.read(name))
        assert all(chart_type(c) != BEGINNER for c in chunks(s)[1:]), code
        (same if s == plus.read(name) else differ).append(code)
    print(f"byte-identical to PLUS after the strip: {len(same)}: {' '.join(same)}")
    print(f"different charts: {len(differ)}: {' '.join(differ)}")
    return bool(same)


if __name__ == "__main__":
    sys.exit(0 if selftest() else 1)
