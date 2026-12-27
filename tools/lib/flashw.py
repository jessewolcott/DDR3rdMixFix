"""Write side of the 3rd-era flash filesystem (read side: ddrfs.py).

The onboard image (16 MB) holds files at 0x800-byte sectors and a table at 0xFE4000 of 16-byte
entries <IHHII hash, sector, device, flags, size>, sorted by hash, ended by an all-zero entry
(the game binary-searches it). Space between files that the table does not point at is free;
on the stock images it holds stale data from Konami's build, which nothing reads.

    w = FlashWriter(G)                 # G: bytearray of the onboard image (modified in place)
    w.put(name_or_hash, data, flags)   # add or replace a file; new data goes into free sectors
    w.write_table()                    # write the sorted table back

Used by tools/merge3.py: it puts the added songs' files, the grown program and the new music
database, then writes the table. Files go into the lowest free run of sectors (first fit from the
bottom); a file that grows past its old sectors moves, and its old sectors become free (their
bytes are left as they were). Everything stays below FS_END, the checksum block.
"""
import struct

from ddrfs import TABLE_START, khash

SECTOR = 0x800
FS_END = 0xFE0000          # the checksum block starts here; files stay below it
TABLE_LIMIT = 0xFF0000     # the table may grow up to here (the game stops at 0x7ff entries)
MAX_ENTRIES = 0x7FF


class FlashWriter:
    """Writer for one onboard image; see the module docstring."""
    low_first = True      # first fit from the bottom of the image (False: from the top down)

    def __init__(self, G):
        """G: the 16 MB onboard image as a bytearray, modified in place. Reads the existing table
        up to its all-zero terminator and marks the sectors its onboard files use."""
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
        """self.used: one byte per sector below FS_END, 1 where an onboard file lies."""
        used = bytearray(FS_END // SECTOR)
        for sec, dev, flags, size in self.table.values():
            if dev == 0:
                for s in range(sec, min(sec + max(1, -(-size // SECTOR)), len(used))):
                    used[s] = 1
        self.used = used

    def free_sectors(self):
        """Free 0x800-byte sectors below FS_END (merge3.py logs this as MB free)."""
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
        """Add or replace a file. name: flash path or hash; data: the bytes as stored (already
        compressed if flags say LZ); flags: the table's flags word (0 raw, 1 Konami LZ).
        A file that still fits stays in place (spare sectors are freed); otherwise it moves to a
        new free run. The tail of the last sector is padded with 0xff. Returns the first sector.
        Card-image files (device 1) are replaced by an onboard copy."""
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
        """Write the table, sorted by hash (the game binary-searches it), at 0xFE4000 with an
        all-zero terminator, after clearing the old table area to 0xff. Asserts at most
        MAX_ENTRIES files. The game program reads only 0x400 entries into RAM unless merge3.py's
        patch_file_table() has raised that to 0x800."""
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
