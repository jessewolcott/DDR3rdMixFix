"""The CD-audio table in a 3rd-era program (3rdMIX, Ver.KOREA, Korea 2, PLUS).

The program holds one path string per CD audio file ("/DAT/D0000.DAT", 16 bytes each) and a table
of 12-byte entries {u32 path pointer, u32 key, u32 key2}, indexed by the audio number that the
music database records hold at +10 (full song) and +11 (preview). The keys decrypt the file
(tools/lib/k573mp3.py). Korea 2: 170 strings at 0x80016330, table at 0x800bfd20.

    find(exe) -> AudioTable(base, entries=[(number, key, key2)], str_lo, str_hi)
"""
import re
import struct

BASE = 0x80010000
PATH_RE = re.compile(rb"/[A-Z0-9]{3}/D(\d{4})\.DAT\0")   # /DAT/ on the game discs; /3PL/ on the DVD's PLUS


def _w(exe, a):
    return struct.unpack_from("<I", exe, a - BASE + 0x800)[0]


class AudioTable:
    def __init__(self, exe):
        strs = {}
        for m in PATH_RE.finditer(exe):
            strs[m.start() - 0x800 + BASE] = int(m.group(1))
        self.strings = strs
        self.str_lo = min(strs)
        self.str_hi = max(strs) + 16
        n = (len(exe) - 0x800) // 4
        words = struct.unpack_from(f"<{n}I", exe, 0x800)
        hits = [BASE + 4 * i for i, w in enumerate(words) if w in strs]
        self.base = hits[0]
        self.count = len(hits)
        assert hits == [self.base + 12 * i for i in range(self.count)], "audio table is not contiguous"
        self.entries = []
        self.ptrs = []
        for i in range(self.count):
            a = self.base + 12 * i
            p, k1, k2 = _w(exe, a), _w(exe, a + 4), _w(exe, a + 8)
            assert strs[p] == i, f"entry {i} points at D{strs[p]:04d}"
            self.entries.append((k1, k2))
            self.ptrs.append(p)

    def ptr(self, i):
        return self.ptrs[i]

    @property
    def end(self):
        return self.base + 12 * self.count


def find(exe):
    return AudioTable(exe)
