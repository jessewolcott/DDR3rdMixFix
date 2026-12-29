"""The mini jackets on the Select Music ring: the data/tim/allcd/ sheets of the 3rd-era games.

Each sheet is a 16-bit TIM of 128 x 256 pixels holding 18 discs of 42 x 42, three across. The disc
of song number N is cell N % 18 of sheet N // 18. Cells no song uses show a yellow "sorry" disc,
and so does cell 0 of sheet 0. A song whose number lies past the last sheet draws whatever is in
video memory. File names end in the sheet's digit: alcda0.cmt (Korean builds, EuroMIX), allcd0.cmt
(3rdMIX, PLUS). Korea 2 has 5 sheets, PLUS 6; the sheets go to video memory at 0x200,0x200 on, two
to a column, and a sixth one fits in both games (their texture maps match there).

    s = Sheets(read)             # read(name) -> decompressed flash file or None
    disc = s.cell(36)            # the pixels of song number 36
    s.set_cell(101, disc)        # needs s.grow(6) first if sheet 5 doesn't exist
    s.changed                    # {flash name: new file contents (not compressed)}
    raise_sheet_count(exe, p, old, new, log)     # make the program load `new` sheets
"""
import struct

PER_SHEET, COLS, SIZE = 18, 3, 42
W, H, HEAD = 128, 256, 20
MAX_SHEETS = 6
MAX_SONG = PER_SHEET * MAX_SHEETS - 1        # 107: the highest song number with a disc
NAMES = ("data/tim/allcd/alcda%d.cmt", "data/tim/allcd/allcd%d.cmt")


class Sheets:
    """One game's sheets, read through read(name); edits collect in .changed."""

    def __init__(self, read):
        self.name = next(n for n in NAMES if read(n % 0) is not None)
        self.data = []
        while (d := read(self.name % len(self.data))) is not None:
            assert len(d) == HEAD + 2 * W * H and struct.unpack_from("<HH", d, 16) == (W, H), "not a disc sheet"
            self.data.append(bytearray(d))
        self.changed = {}

    @staticmethod
    def _rows(num):
        """Byte offset in the sheet of each pixel row of song number num's cell."""
        c = num % PER_SHEET
        x, y = c % COLS * SIZE, c // COLS * SIZE
        return [HEAD + 2 * ((y + r) * W + x) for r in range(SIZE)]

    def cell(self, num):
        """The pixels of song number num's disc (42 rows of 84 bytes)."""
        d = self.data[num // PER_SHEET]
        return [bytes(d[o:o + 2 * SIZE]) for o in self._rows(num)]

    def set_cell(self, num, rows):
        """Put a disc from cell() at song number num."""
        i = num // PER_SHEET
        for o, r in zip(self._rows(num), rows):
            self.data[i][o:o + 2 * SIZE] = r
        self.changed[self.name % i] = self.data[i]

    def grow(self, count):
        """Add sheets of "sorry" discs until there are `count`."""
        assert count <= MAX_SHEETS
        sorry = self.cell(0)
        while len(self.data) < count:
            i = len(self.data)
            self.data.append(bytearray(self.data[-1]))
            for c in range(PER_SHEET):
                self.set_cell(i * PER_SHEET + c, sorry)


def raise_sheet_count(exe, p, name, old, new, log):
    """Make the program load `new` sheets instead of `old` (exe: bytearray, patched in place).

    p: mips.Prog of the program; name: the sheets' name pattern (Sheets.name). The function that
    forms the first sheet's name is called with the sheet number in a0 from two places: a loop
    (`sltiu v0,a0,old` just before the call) and a loading state machine (states 3 on: the call's
    delay slot is `addiu a0,a0,-3`, the state test before it `sltiu v0,a0,old+3`)."""
    addr = p.raw.find((name % 0).encode() + b"\0") - 0x800 + p.base
    calls = p.calls(p.func_start(p.refs(addr)[0]))
    assert len(calls) == 2, "expected two callers of the sheet loader"
    for c in calls:
        state = p.w(c + 4) == 0x2484FFFD                      # addiu a0,a0,-3
        lim = old + 3 if state else old
        hits = [a for a in range(c - (0x80 if state else 0x10), c, 4) if p.w(a) == 0x2C820000 | lim]
        assert len(hits) == 1, f"sheet limit not found before {c:08x}"
        struct.pack_into("<I", exe, p.off(hits[0]), 0x2C820000 | (lim + new - old))
        log.append(f"disc sheets {hits[0]:08x}: {lim:#x} -> {lim + new - old:#x}")
