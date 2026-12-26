"""Write side of the 3rd-era flash filesystem (read side: ddrfs.py).

The onboard image (16 MB) holds files at 0x800-byte sectors and a table at 0xFE4000 of 16-byte
entries <IHHII hash, sector, device, flags, size>, sorted by hash, ended by an all-zero entry
(the game binary-searches it). Space between files that the table does not point at is free;
on the stock images it holds stale data from Konami's build, which nothing reads.

    w = FlashWriter(G)                 # G: bytearray of the onboard image (modified in place)
    w.put(name_or_hash, data, flags)   # add or replace a file; new data goes into free sectors
    w.write_table()                    # write the sorted table back
"""
import struct

from ddrfs import TABLE_START, khash

SECTOR = 0x800
FS_END = 0xFE0000          # the checksum block starts here; files stay below it
TABLE_LIMIT = 0xFF0000     # the table may grow up to here (the game stops at 0x7ff entries)
MAX_ENTRIES = 0x7FF


class FlashWriter:
    low_first = True

    def __init__(self, G):
        assert isinstance(G, bytearray) and len(G) == 0x1000000
        self.G = G
        self.table = {}
        i = 0
        while True:
            e = G[TABLE_START + 16 * i:TABLE_START + 16 * i + 16]
            if e == b"\0" * 16:
                break
            h, sec, dev, flags, size = struct.unpack("<IHHII", e)
            self.table[h] = [sec, dev, flags, size]
            i += 1
        self.stock_count = i
        self._rebuild_map()

    def _rebuild_map(self):
        used = bytearray(FS_END // SECTOR)
        for sec, dev, flags, size in self.table.values():
            if dev == 0:
                for s in range(sec, min(sec + max(1, -(-size // SECTOR)), len(used))):
                    used[s] = 1
        self.used = used

    def free_sectors(self):
        return self.used.count(0)

    def _alloc(self, nsec):
        """First fit from the bottom of the image (low_first) or from the top down."""
        u = self.used
        if self.low_first:
            run = 0
            for s in range(len(u)):
                run = run + 1 if not u[s] else 0
                if run == nsec:
                    for k in range(s - nsec + 1, s + 1):
                        u[k] = 1
                    return s - nsec + 1
            raise RuntimeError(f"no free run of {nsec} sectors left in the onboard image")
        run = 0
        for s in range(len(u) - 1, -1, -1):
            run = run + 1 if not u[s] else 0
            if run == nsec:
                for k in range(s, s + nsec):
                    u[k] = 1
                return s
        raise RuntimeError(f"no free run of {nsec} sectors left in the onboard image")

    def put(self, name, data, flags=0):
        h = khash(name) if isinstance(name, str) else name
        nsec = max(1, -(-len(data) // SECTOR))
        old = self.table.get(h)
        if old and old[1] == 0 and -(-old[3] // SECTOR) >= nsec:
            sec = old[0]
            for k in range(sec + nsec, sec + -(-old[3] // SECTOR)):
                self.used[k] = 0
        else:
            if old and old[1] == 0:
                for k in range(old[0], old[0] + max(1, -(-old[3] // SECTOR))):
                    self.used[k] = 0
            sec = self._alloc(nsec)
        o = sec * SECTOR
        self.G[o:o + nsec * SECTOR] = data + b"\xff" * (nsec * SECTOR - len(data))
        self.table[h] = [sec, 0, flags, len(data)]
        return sec

    def write_table(self):
        n = len(self.table)
        assert n <= MAX_ENTRIES, f"{n} files; the game reads at most {MAX_ENTRIES}"
        end = TABLE_START + 16 * (n + 1)
        assert end <= TABLE_LIMIT
        # clear the old table area (stock: entries then 0xff padding)
        old_end = TABLE_START + 16 * (self.stock_count + 1)
        self.G[TABLE_START:max(old_end, end)] = b"\xff" * (max(old_end, end) - TABLE_START)
        for i, h in enumerate(sorted(self.table)):
            sec, dev, flags, size = self.table[h]
            struct.pack_into("<IHHII", self.G, TABLE_START + 16 * i, h, sec, dev, flags, size)
        self.G[TABLE_START + 16 * n:TABLE_START + 16 * n + 16] = b"\0" * 16
