"""Add the songs a 3rd-era game is missing, from the other 3rd-era discs (see docs/merge-plan.md).

    python tools/merge3.py k2   [--out Source/out/k2]        # Korea 2 + 25 songs, then ssr style vivid hidden timer
    python tools/merge3.py plus [--out Source/out/plus_dvd]  # SuperDisc DVD's PLUS image + 18 songs, then style hidden timer
    python tools/merge3.py k2 --dry-run                      # print the plan only, write nothing
    python tools/merge3.py k2 --no-fixes                     # the merge alone (checksum still resealed)
    python tools/merge3.py k2 --stock-wheels                 # keep the games' own modes and wheel order, added songs at the end

Inputs (all under Source/, git-ignored): the stand-alone discs named in tools/versions.py
(donors, and the Korea 2 target), and for `plus` the SuperDisc DVD's PLUS images
Source/work/3rdplus_G.bin + 3rdplus_C.bin (versions.dvd_plus_game() reads IN/3PG off the DVD
image when the .bin isn't there; the card image must be there). Each target takes a few
seconds.

For every added song it copies, from a donor game:
  * the six flash files data/mdb/<code>/<code>{.cms,.lmp,.per,_cd.cmt,_ta.cmt,_bk.cmt}, raw
    (a EuroMIX .cms loses its beginner chart, which these games don't know: lib/cmschart.py);
  * its 56-byte music-database record, renumbered (song number, audio numbers, sort slot) and
    given the target's mode flags (mode_flags());
  * (every song, stock and added; not with --stock-wheels) the main mode's flag, so that all 106 are
    on one wheel (lib/onewheel.py), and a sort slot that makes it alphabetical (lib/wheelorder.py);
  * its mini jacket on the Select Music ring, from the donor's disc sheets (lib/ringcd.py);
  * its two CD audio files (full song, preview) with their decryption keys (the keys go into the
    target's audio table; the files are copied byte for byte).

Program changes (all found by pattern, none hard-coded; every word is logged in merge.txt):
  * the audio table {path, key, key2} grows from its stock count (Korea 2 170, PLUS 184) to 220.
    The whole table, followed by the new path strings, is copied into unused
    low RAM at 0x8000ac00 by an entry stub appended to the program (add_entry_stub); the stock
    path strings stay where they are and the stock entries keep pointing at them. The count
    limits in the audio code (slti/sltiu count, count + 1) are raised.
  * the per-audio-file state array (16 bytes per entry, in BSS) grows with the table, so it
    moves to low RAM after the table and strings (Korea 2 0x8000b800, PLUS 0x8000b700).
  * the music database buffer (Korea 2 0x1500 bytes = 96 records, PLUS 0x1c00) moves to
    0x803b8000, after the file table copy (0x1a00 bytes = 118 records; with the EuroMIX songs it
    no longer fits in low RAM), and the record-count loop limit becomes 0x75.
  * the boot-time RAM copy of the flash file table (8 sectors, 0x400 entries) moves to
    0x803b0000 and reads 16 sectors / 0x800 entries, since the merged images hold 1079 / 1075 files.
  * Korea 2 loads a sixth disc sheet, as PLUS does (two loop limits; lib/ringcd.py).
  * 2ndMIX mode, now empty, loses its title code and Korea 2's title prompt (lib/onewheel.py).
  * every lui/addiu (or lui/load/store) pair pointing into a moved block is repointed
    (tools/lib/reloc.py).
  * all audio file names become short ones in wheel order, so that one CD folder holds them all, and
    Korea 2 asks the drive for 8x as PLUS does (lib/fastcd.py).
Then the boot shell stops checking DIP switch 4, so the installer menu's BOOT INSTALLED works
(lib/bootshell.py), the fixes (tools/fix3.py) are applied and the flash checksum is resealed.

Writes OUT/GAME.DAT, OUT/CARD.DAT, OUT/DAT/ (the CD audio, stock and added), OUT/merge.txt (what
came from where, every program word changed) and OUT/patches.txt (the fix words). All of the output is Konami data: Source/ only.
"""
import argparse
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib", "k573tools", "k573"))   # the shared library

import audiotab  # noqa: E402
import fastcd  # noqa: E402
import cmschart  # noqa: E402
import ddrfs  # noqa: E402
import fix3  # noqa: E402
import konami_lz  # noqa: E402
import mips  # noqa: E402
import bootshell  # noqa: E402
import onewheel  # noqa: E402
import reloc  # noqa: E402
import ringcd  # noqa: E402
import versions  # noqa: E402
import wheelorder  # noqa: E402
from flashw import FlashWriter  # noqa: E402
from iso9660 import Iso  # noqa: E402

REC = 56                  # bytes per music-database (mdb) record
CD_DIR = {"k2": "DAT", "plus": "3PL"}   # the CD folder the program reads (makedisc: DAT -> 3KV)
SUFFIXES = (".cms", ".lmp", ".per", "_cd.cmt", "_ta.cmt", "_bk.cmt")
# Unused low RAM (below the program's 0x80010000 load address) for the moved tables. It stays
# zero in every RAM dump of Korea 2 and PLUS sessions (docs/merge-plan.md). low_ram_layout()
# asserts that the table, strings and state array fit inside it.
LOW_RAM = (0x8000AC00, 0x8000E000)

# songs each target lacks, and where they come from. 3rd Asia (the "3rd" version) is the closest
# relative of Korea 2 for the 3rdMIX songs; PLUS is the only source of its own songs.
# Dancing Stage EuroMIX's own eight songs go to both games.
EURO = [(c, "euro") for c in ("sogo", "word", "more", "vide", "magi", "much", "rush", "iwil")]
PLAN = {
    "k2": [("cans", "3rd"), ("etup", "3rd"), ("love", "3rd"), ("stom", "3rd"), ("tubt", "3rd"),
           ("upan", "3rd"), ("xana", "3rd"),
           ("afte", "plus"), ("bumb", "plus"), ("cuti", "plus"), ("gimm", "plus"), ("kher", "plus"),
           ("luvm", "plus"), ("theb", "plus"), ("thin", "plus"), ("this", "plus"), ("virt", "plus")] + EURO,
    # PLUS lacks Korea 2's nine Korean songs, and its STRICTLY BUSINESS record is a "* sorry *"
    # placeholder (the song was pulled from PLUS); the 3rdMIX Asia song replaces it
    "plus": [("kor2", "k2"), ("kor5", "k2"), ("kor6", "k2"), ("kor7", "k2"), ("kor8", "k2"),
             ("kor9", "k2"), ("kora", "k2"), ("korc", "k2"), ("kord", "k2"), ("stri", "3rd")] + EURO,
}
REPLACE = {"plus": {"stri"}}       # records that exist but are placeholders: replaced in place
# (PLAN lists every song a target lacks; build() skips any the target already has, except these)


class Target:
    """The image being extended: a stock version (k2) or the SuperDisc DVD's PLUS image (plus).

    Attributes: G, C (onboard and card image bytes), fs (ddrfs.FlashFS), prog_hash (the file-table
    hash of the game program), exe (the program, a PS-X EXE), name (for the log).
    PLUS uses the DVD's image, not the stand-alone disc's: the stand-alone PLUS image needs its
    own security cassette to boot, the DVD's doesn't (docs/installer.md)."""

    def __init__(self, target):
        """target: 'k2' or 'plus'. Raises SystemExit if the DVD's PLUS image isn't available."""
        if target == "plus":
            G = versions.dvd_plus_game()
            if G is None:
                raise SystemExit("plus: needs the SuperDisc DVD's PLUS image (Source/work/3rdplus_G.bin)")
            cpath = os.path.join(versions.WORK, "3rdplus_C.bin")
            self.G = bytes(G)
            self.C = open(cpath, "rb").read()
            self.fs = ddrfs.FlashFS(self.G, self.C)
            self.prog_hash = next(h for h in self.fs.table if self.fs.raw(h)[:8] == b"PS-X EXE")
            self.exe = self.fs.raw(self.prog_hash)
            self.name = "3rdMIX PLUS (SuperDisc DVD image)"
        else:
            v = versions.Version(target)
            self.G, self.C, self.fs, self.prog_hash, self.exe = v.G, v.C, v.fs, v.prog_hash, v.exe
            self.name = v.cfg["name"]

    def mdb_name(self):
        """Flash path of the music database (Korea 2: data/mdb/aa_mdb.bin, PLUS: ja_mdb.bin)."""
        for n in ("ja_mdb", "aa_mdb", "ka_mdb", "ua_mdb", "ea_mdb", "kb_mdb", "mdb"):
            if self.fs.entry(f"data/mdb/{n}.bin"):
                return f"data/mdb/{n}.bin"

    def read(self, name):
        """A flash file's contents, decompressed; None if there is no such file."""
        e = self.fs.entry(name)
        if e is None:
            return None
        d = self.fs.raw(name)
        return konami_lz.decompress(d) if e[2] & 0xFF == 1 else d

    def records(self):
        """The music database as a list of 56-byte records, up to the first record whose first
        byte is 0 (the terminator). Decompresses the file if its flags say Konami LZ."""
        import konami_lz
        e = self.fs.entry(self.mdb_name())
        d = self.fs.raw(self.mdb_name())
        d = konami_lz.decompress(d) if e[2] & 0xFF == 1 else d
        out = []
        for i in range(0, len(d) - REC + 1, REC):
            if d[i] == 0:
                break
            out.append(bytes(d[i:i + REC]))
        return out


class Donor:
    """A song source: a stand-alone disc read through versions.Version, cached per version id."""
    _cache = {}

    @classmethod
    def get(cls, vid):
        """versions.Version(vid) with three extras: .audio (its audiotab.AudioTable), .recs
        ({song code: 56-byte record}) and .discs (its ringcd.Sheets)."""
        if vid not in cls._cache:
            v = versions.Version(vid)
            v.audio = audiotab.find(v.exe)
            v.recs = {versions.rec_fields(r)["code"]: r for r in v.records()}
            v.discs = ringcd.Sheets(v.read)
            cls._cache[vid] = v
        return cls._cache[vid]


def mode_flags(target, donor_flags, code):
    """The mode-flag byte (+12) an added song gets on the target.

    target: 'k2' or 'plus'; donor_flags: the donor record's byte (unused: the flags are chosen
    per target); code: the song code. Korea 2 flag bits: 1 = 2ndMIX mode, 2 = 3rdMIX mode,
    4 = S.S.R. mode (+ character locks 0x10-0x80, not used for added songs).
    Returns 0x1 or 0x6 on Korea 2, 0x1 or 0x4 on PLUS."""
    if target == "k2":
        if code in ("stom", "tubt", "love"):
            return 0x1                 # 2ndMIX songs, listed like Korea 2's other 2ndMIX songs
        # luvm/thin/this were 2ndMIX-mode songs on PLUS (0x5 there), but with bit 0 set Korea 2
        # hangs on the loading screen when they are picked in S.S.R. mode (it loads the 2ndMIX
        # stage set, data/back/trip/, then stops; seen in MAME). List them as 3rdMIX/S.S.R. songs.
        return 0x6                     # 3rdMIX mode and S.S.R., like Korea 2's 3rdMIX songs
    if target == "plus":
        # PLUS bits: 1 = 2ndMIX mode, 2 = 3rdMIX mode, 4 = the PLUS set (its default list, with
        # PLUS's own Korean songs). Korea 2's Korean songs and the EuroMIX songs join that set; STRICTLY BUSINESS is a
        # 2ndMIX song, as on 3rdMIX Asia.
        return 0x1 if code == "stri" else 0x4
    raise ValueError(target)


def group(target, code, dvid, g):
    """The group byte (+7) an added song gets on the target; g: the donor record's.

    255 means "Konami original": PLUS shows that badge on the wheel and both games play that
    announcer line. EuroMIX uses it for licensed songs without a compilation badge, so those get
    PLUS's no-badge group (253) or, on Korea 2, the group of its own Korean songs (0; Korea 2 has no
    badges, and 253 changes a label there)."""
    if target == "plus" and code.startswith("kor"):
        return 251                     # PLUS's group for its own Korean songs (Korea 2 uses 0)
    if dvid == "euro" and g == 255:
        return 253 if target == "plus" else 0
    return g


def build(target, out, dry=False, wheels=True):
    """Merge PLAN[target]'s songs into the target image.

    target: 'k2' or 'plus'; out: output folder; dry: only print the plan (records, numbers,
    slots, the moves and limits it would make) and write nothing; wheels: every
    song on the main wheel (onewheel.py), in alphabetical order (wheelorder.py); else the stock modes and
    order, with the added songs at the end.
    Writes OUT/GAME.DAT.merged and OUT/CARD.DAT.merged (the merged images, before the fixes and
    before the reseal; main() hands them to fix3.apply and deletes them), OUT/DAT/ and
    OUT/merge.txt. Returns the two .merged paths, or None for a dry run."""
    log = []
    tv = Target(target)
    G = bytearray(tv.G)
    C = bytes(tv.C)
    fs = FlashWriter(G)
    exe = bytearray(tv.exe)
    at = audiotab.find(bytes(exe))
    recs = tv.records()
    have = {versions.rec_fields(r)["code"] for r in recs}
    used_nums = {r[6] for r in recs}
    # New song numbers go above the highest in use, up to the last one with a disc on the ring
    # (107; the programs' own song loops stop at 0x77). The last few songs take numbers the build
    # left free in the middle, whose discs are "sorry" placeholders.
    top = max(n for n in used_nums if n < 0x80)
    free_nums = list(range(top + 1, ringcd.MAX_SONG + 1)) + [n for n in range(1, top) if n not in used_nums]
    discs = ringcd.Sheets(tv.read)
    old_sheets = len(discs.data)
    discs.grow(ringcd.MAX_SHEETS)
    songs = [(c, d) for c, d in PLAN[target] if c not in have or c in REPLACE.get(target, ())]
    log.append(f"target {target}: {len(recs)} records, audio table {at.count} entries at {at.base:08x}, "
               f"strings {at.str_lo:08x}-{at.str_hi:08x}; adding {len(songs)} songs")

    # sort slot (+20): unique per mode group; new 3rdMIX/S.S.R. songs go after the last one,
    # 2ndMIX songs keep their donor slot (Korea 2 left exactly their slots free)
    newmask = 0x6 if target == "k2" else 0x4
    slot6 = max(r[20] for r in recs if r[12] & newmask) + 1
    recs = list(recs)
    new_recs, new_audio, dat_copies = [], [], []
    nxt = at.count
    for code, dvid in songs:
        d = Donor.get(dvid)
        r = bytearray(d.recs[code])
        f = versions.rec_fields(r)
        disc = d.discs.cell(r[6])
        full_src, prev_src = r[10], r[11]
        replace = code in have
        if replace:                    # keep the placeholder's number, group and slot
            i_old = next(i for i, x in enumerate(recs) if versions.rec_fields(x)["code"] == code)
            o = recs[i_old]
            num = o[6]
            r[7], r[20] = o[7], o[20]
        else:
            num = free_nums.pop(0)
        r[6] = r[9] = num
        discs.set_cell(num, disc)
        r[10], r[11] = nxt, nxt + 1
        flags = mode_flags(target, r[12], code)
        r[12] = flags
        r[13:16] = b"\0\0\0" if dvid in ("plus", "k2") else r[13:16]
        if flags & newmask and not replace:
            r[20] = slot6
            slot6 += 1
        r[21] = 0                      # +21 is a per-build marker for the Korean songs; not carried
        if not replace:
            r[7] = group(target, code, dvid, r[7])
        if replace:
            recs[i_old] = bytes(r)
        else:
            new_recs.append(bytes(r))
        for src in (full_src, prev_src):
            k1, k2 = d.audio.entries[src]
            new_audio.append((k1, k2))
            dat_copies.append((dvid, src, nxt))
            nxt += 1
        # flash files
        files = []
        for s in SUFFIXES:
            name = f"data/mdb/{code}/{code}{s}"
            e = d.fs.entry(name)
            assert e is not None, f"{dvid} has no {name}"
            sec, dev, fl, size = e
            data = d.fs.raw(name)
            if s == ".cms" and dvid == "euro":     # drop the beginner chart
                old = cmschart.strip_beginner(konami_lz.decompress(data) if fl & 0xFF == 1 else data)
                data = konami_lz.compress(old)
                assert konami_lz.decompress(data) == old and fl & 0xFF == 1, name
            files.append((name, data, fl))
        if not dry:
            for name, data, fl in files:
                fs.put(name, bytes(data), fl)
        log.append(f"{code:5} {f['title'][:34]:34} from {dvid:4}{' (replaces placeholder)' if replace else ''}: num {num:3}, flags {flags:#x}, "
                   f"audio {d.cfg['name']} D{full_src:04d}/D{prev_src:04d} -> D{r[10]:04d}/D{r[11]:04d}, "
                   f"{sum(len(x[1]) for x in files)} B of flash files")
    total = nxt
    if wheels:                         # every song, stock ones included: main mode, sort slot
        recs, new_recs = onewheel.records(target, recs), onewheel.records(target, new_recs)
        both = wheelorder.alphabetical(recs + new_recs)
        recs, new_recs = both[:len(recs)], both[len(recs):]
        assert all(wheelorder.is_ring(wheelorder.wheel(both, bit)) for bit in wheelorder.MODES)
        for bit, name in zip(wheelorder.MODES, ("2ndMIX", "3rdMIX", "S.S.R." if target == "k2" else "PLUS")):
            if wheelorder.wheel(both, bit):
                log.append(f"{name} wheel, A-Z: " + " | ".join(wheelorder.wheel(both, bit)))
    log.append(f"audio entries {at.count} -> {total}; records {len(recs)} -> {len(recs) + len(new_recs)}")

    # ---- program: audio table, strings, state array, mdb buffer ----
    # The audio tables move to LOW_RAM, the mdb buffer to MDB_RAM. The code that uses the audio table sits in one
    # area of the program (Korea 2 0x800911c0-0x80092018), so the limit and state-array searches
    # look only from 0x600 bytes before the first table reference to 0x800 after the last.
    p = mips.Prog(bytes(exe))
    nrec = len(recs) + len(new_recs) + 1
    lay = low_ram_layout(total, total - at.count, nrec)
    tab_refs = p.refs(at.base)
    lo_mod, hi_mod = min(tab_refs) - 0x600, max(tab_refs) + 0x800
    state = find_state_array(p, tab_refs, at.count)
    bounds = [a for a in range(lo_mod, hi_mod, 4)
              if (p.w(a) >> 26) in (0x0A, 0x0B) and (p.w(a) & 0xFFFF) in (at.count, at.count + 1)]
    mdb_buf, mdb_size = find_mdb_buffer(p, tv.mdb_name())
    log.append(f"audio table {at.base:08x} ({at.count} x 12 B) -> {lay['table']:08x} ({total} x 12 B); "
               f"new path strings at {lay['strings']:08x}")
    log.append(f"state array {state:08x} ({16 * at.count:#x} B) -> {lay['state']:08x} ({16 * total:#x} B)")
    log.append(f"mdb buffer {mdb_buf:08x} ({mdb_size:#x} B) -> {lay['mdb']:08x} ({lay['mdb_size']:#x} B)")
    log.append("count limits: " + ", ".join(f"{a:08x} {p.w(a) & 0xFFFF:#x}" for a in bounds))
    if dry:
        print("\n".join(log))
        return
    # the block the entry stub copies to low RAM: table, then the new path strings. Stock entries
    # keep pointing at the stock strings inside the program; new entries point at the new strings,
    # 16 bytes each, right after the table.
    blob = bytearray()
    for i, (k1, k2) in enumerate(at.entries):
        blob += struct.pack("<III", at.ptr(i), k1, k2)
    for i, (k1, k2) in enumerate(new_audio):
        blob += struct.pack("<III", lay["strings"] + 16 * i, k1, k2)
    assert len(blob) == lay["strings"] - lay["table"]
    for i in range(at.count, total):
        blob += f"/{CD_DIR[target]}/D{i:04d}.DAT".encode().ljust(16, b"\0")
    plog = []
    reloc.repoint(exe, at.base, at.end, lay["table"], plog)
    reloc.repoint(exe, state, state + 16 * at.count, lay["state"], plog)
    reloc.repoint(exe, mdb_buf, mdb_buf + mdb_size, lay["mdb"], plog)
    for a in bounds:
        o = p.off(a)
        w = struct.unpack_from("<I", exe, o)[0]
        lim = (w & 0xFFFF) - at.count + total
        struct.pack_into("<I", exe, o, (w & 0xFFFF0000) | lim)
        plog.append(f"limit {a:08x}: {w & 0xFFFF:#x} -> {lim:#x}")
    # the record-count loop after the database load (k2 8008c478 `slti a0,0x60`: 96 records)
    lim_at = find_record_limit(p, mdb_buf)
    cap = lay["mdb_size"] // REC - 1
    w = p.w(lim_at)
    struct.pack_into("<I", exe, p.off(lim_at), (w & 0xFFFF0000) | cap)
    plog.append(f"record limit {lim_at:08x}: {w & 0xFFFF:#x} -> {cap:#x}")
    # the flash file table is copied to RAM at boot: 8 sectors, at most 0x400 entries (k2 at
    # 0x800ff890). With more files it moves to FILE_TABLE_RAM and reads 16 sectors / 0x800 entries.
    plog += patch_file_table(exe, p)
    if len(discs.data) != old_sheets:
        ringcd.raise_sheet_count(exe, p, discs.name, old_sheets, len(discs.data), plog)
    if wheels:
        onewheel.program(target, exe, plog)
    fastcd.set_speed(exe, p.base, plog)
    exe, slog = add_entry_stub(exe, bytes(blob), lay["table"])
    log += plog + slog
    # program back into flash (raw; it grew, so it may move to a free run)
    fs.put(tv.prog_hash, bytes(exe), 0)
    # music database: stock records + new ones + an empty terminator, stored raw
    mdb = b"".join(recs) + b"".join(new_recs)
    mdb += b"\0" * REC
    fs.put(tv.mdb_name(), mdb, 0)
    for name, data in discs.changed.items():
        z = konami_lz.compress(bytes(data))
        assert konami_lz.decompress(z) == data, name
        fs.put(name, z, 1)
    log.append("disc sheets written: " + ", ".join(sorted(discs.changed)))
    fs.write_table()
    cd_names = fastcd.names(recs + new_recs, total)
    n = fastcd.rename(G, CD_DIR[target], cd_names)
    log.append(f"CD file names: {n} path strings renamed, in wheel order: " +
               ", ".join(f"D{i:04d}={cd_names[i]}" for i in range(total)))
    log.append(f"flash: {len(fs.table)} files, {fs.free_sectors() * 0x800 / 1e6:.2f} MB free below the checksum")

    os.makedirs(out, exist_ok=True)
    gpath = os.path.join(out, "GAME.DAT")
    cpath = os.path.join(out, "CARD.DAT")
    open(gpath + ".merged", "wb").write(G)
    open(cpath + ".merged", "wb").write(C)
    # CD audio, stock and added, in one folder under the short names (fastcd.py)
    for old in ("DA2", "DAT"):
        shutil.rmtree(os.path.join(out, old), ignore_errors=True)
    dat = os.path.join(out, "DAT")
    os.makedirs(dat)
    for dvid, src, dst in [(target, i, i) for i in range(at.count)] + dat_copies:
        data = Donor.get(dvid).game_iso.read_file(f"DAT/D{src:04d}.DAT")
        open(os.path.join(dat, cd_names[dst]), "wb").write(data)
    log.append(f"CD: {total} files ({len(dat_copies)} of them new) -> {dat} (read as /{CD_DIR[target]}/)")
    with open(os.path.join(out, "merge.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))
    return gpath + ".merged", cpath + ".merged"


def low_ram_layout(total, new_paths, nrec):
    """Places the blocks that grow: audio table, new path strings and state array (16 B per audio
    file) in the unused low RAM below the program, the music database buffer at MDB_RAM.

    total: audio entries after the merge (220); new_paths: added entries (50 on Korea 2, 36 on
    PLUS); nrec: records + 1 for the terminator. Returns {'table', 'strings', 'state', 'mdb',
    'mdb_size', 'end'}; the state array starts on a 0x100 boundary. Korea 2:
    table 0x8000ac00, strings 0x8000b650, state 0x8000ba00, mdb 0x803b8000 (0x1a00 B).
    Asserts that both parts end inside their free areas."""
    a = LOW_RAM[0]
    lay = {"table": a}
    a += 12 * total
    lay["strings"] = a
    a += 16 * new_paths
    a = (a + 0xFF) & ~0xFF
    lay["state"] = a
    a += 16 * total
    lay["mdb"] = MDB_RAM
    lay["mdb_size"] = (nrec * REC + 0xFF) & ~0xFF
    assert MDB_RAM + lay["mdb_size"] <= FREE_HIGH_END
    assert a <= LOW_RAM[1], f"low RAM layout ends at {a:08x}, past {LOW_RAM[1]:08x}"
    lay["end"] = a
    return lay


def _i(op, rs, rt, imm):
    """Encode a MIPS I-type instruction word (opcode, rs, rt, 16-bit immediate)."""
    return (op << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def add_entry_stub(exe, blob, dst):
    """Append blob + a copy loop to the program and make the loop its entry point.

    The program's own entry (crt0) clears BSS from the end of its data, which covers anything
    appended to the file, so the stub copies the blob to dst (low RAM) first, then jumps to the
    original entry. Returns the new program bytes and log lines."""
    # PS-X EXE header: 0x10 = initial pc (entry), 0x18 = load address, 0x1c = text size.
    # File offset 0x800 is loaded at `base`.
    exe = bytearray(exe)
    base = struct.unpack_from("<I", exe, 0x18)[0]
    pc0 = struct.unpack_from("<I", exe, 0x10)[0]
    end = base + len(exe) - 0x800
    src = end
    blob = blob + b"\0" * (-len(blob) % 4)
    code_at = src + len(blob)
    src_end = code_at
    def hl(v):
        # lui/addiu halves: addiu sign-extends its immediate, so round the high half up
        return (v + 0x8000) >> 16, v & 0xFFFF
    T0, T1, T2, T3, AT = 8, 9, 10, 11, 1
    # The stub (t0 = source, t1 = destination, t2 = source end):
    #     lui/addiu t0,src ; lui/addiu t1,dst ; lui/addiu t2,src_end
    # loop: lw t3,0(t0) ; addiu t0,t0,4 ; sw t3,0(t1) ; sltu at,t0,t2
    #     bne at,zero,loop ; addiu t1,t1,4 (delay slot) ; j <original entry> ; nop
    # It uses only temporaries, which crt0 doesn't expect to hold anything at entry.
    c = []
    for reg, v in ((T0, src), (T1, dst), (T2, src_end)):
        h, l = hl(v)
        c += [_i(0x0F, 0, reg, h), _i(0x09, reg, reg, l)]
    loop = code_at + 4 * len(c)
    c += [_i(0x23, T0, T3, 0),                    # lw   t3,0(t0)
          _i(0x09, T0, T0, 4),                    # addiu t0,t0,4
          _i(0x2B, T1, T3, 0),                    # sw   t3,0(t1)
          (T0 << 21) | (T2 << 16) | (AT << 11) | 0x2B,   # sltu at,t0,t2
          ]
    br = code_at + 4 * len(c)
    c += [_i(0x05, AT, 0, (loop - (br + 4)) >> 2),  # bne at,zero,loop
          _i(0x09, T1, T1, 4),                    # addiu t1,t1,4 (delay slot)
          (0x02 << 26) | ((pc0 >> 2) & 0x3FFFFFF),  # j original entry
          0]
    code = b"".join(struct.pack("<I", w) for w in c)
    exe += blob + code
    # pad the text to a whole 0x800 sector, then set the new entry point and text size
    exe += b"\0" * (-(len(exe) - 0x800) % 0x800)
    struct.pack_into("<I", exe, 0x10, code_at)
    struct.pack_into("<I", exe, 0x1C, len(exe) - 0x800)
    return exe, [f"entry stub at {code_at:08x}: copy {len(blob)} B from {src:08x} to {dst:08x}, "
                 f"then j {pc0:08x}; program {end - base + 0x800:#x} -> {len(exe):#x} B"]


def find_state_array(p, tab_refs, count):
    """The BSS array the audio code indexes by audio number * 16 (k2: 0x8014a040): the pointer
    that the init loop (the first `slti ..,count` near the table code) steps by 0x10.

    p: mips.Prog; tab_refs: addresses that form the audio table's address; count: stock entry
    count. Walks: the `slti/sltiu rX,count` loop test -> an `addiu rN,rN,0x10` within 4 words
    (the loop's pointer step) -> the `addiu rN,rX,lo` that set rN before the loop -> the
    `lui rX,hi` before that. Returns the array address; raises RuntimeError if not found."""
    lo, hi = min(tab_refs) - 0x600, max(tab_refs) + 0x800
    W = reloc._words(p.raw)
    for a in range(lo, hi, 4):
        w = p.w(a)
        if (w >> 26) in (0x0A, 0x0B) and (w & 0xFFFF) == count:
            for b in range(a, a + 16, 4):       # addiu rN,rN,0x10 next to the loop branch
                x = p.w(b)
                if x >> 26 == 0x09 and (x & 0xFFFF) == 0x10 and (x >> 21) & 31 == (x >> 16) & 31:
                    rn = (x >> 16) & 31
                    for c in range(a - 4, a - 0x80, -4):   # rN = lui/addiu before the loop
                        y = p.w(c)
                        if y >> 26 == 0x09 and (y >> 16) & 31 == rn and (y >> 21) & 31 != rn:
                            rx = (y >> 21) & 31
                            for d in range(c - 4, c - 0x40, -4):
                                z = p.w(d)
                                if z >> 26 == 0x0F and (z >> 16) & 31 == rx:
                                    return ((z & 0xFFFF) << 16) + reloc._s16(y & 0xFFFF) & 0xFFFFFFFF
    raise RuntimeError("audio state array not found")


FILE_TABLE_RAM = 0x803B0000   # 0x803a0000-0x803e0000 stays zero in every RAM dump (merge-plan.md);
                              # 0x800 entries x 16 B = 0x8000 B, so the copy ends at 0x803b8000
MDB_RAM = FILE_TABLE_RAM + 0x800 * 16          # 0x803b8000: the music database buffer, right after it
FREE_HIGH_END = 0x803E0000


def patch_file_table(exe, p):
    """Move the boot-time RAM copy of the flash file table and let it hold 0x800 entries.

    exe: program bytes (patched in place); p: mips.Prog of the same program (for addresses).
    The loader is the function with `sltiu v0,v1,0x400` (entry limit) that also loads a1 = 8
    (sectors to read) and forms the buffer address with a lui. Both constants are doubled and
    every reference to the old 0x4000-byte buffer is repointed to FILE_TABLE_RAM.
    Returns log lines; raises RuntimeError if the loader isn't found. Without this, files past
    the first 0x400 table entries raise "FLASH ROM FILE ACCESS ERROR -1N" at boot."""
    # the lookup raises FLASH ROM FILE ACCESS ERROR; find the loader: `addiu a1,zero,8` +
    # `sltiu v1,0x400` in the function that forms the table address and calls the sector reader
    out = []
    W = reloc._words(p.raw)
    for i, w in enumerate(W):
        if w == 0x2C620400:                              # sltiu v0,v1,0x400
            a = p.base + 4 * i
            lo = a - 0x60
            sets = [b for b in range(lo, a, 4) if p.w(b) == 0x24050008]   # addiu a1,zero,8
            forms = []
            for b in range(lo, a, 4):
                x = p.w(b)
                if x >> 26 == 0x0F:
                    forms += [ea for _, ea in reloc.lui_uses(W, (b - p.base) // 4)]
            if len(sets) == 1 and forms:
                buf = forms[0]
                o = p.off(a)
                struct.pack_into("<I", exe, o, 0x2C620800)
                struct.pack_into("<I", exe, p.off(sets[0]), 0x24050010)
                reloc.repoint(exe, buf, buf + 0x4000, FILE_TABLE_RAM, out)
                out.append(f"file table: RAM copy {buf:08x} (8 sectors, 0x400 entries) -> {FILE_TABLE_RAM:08x} "
                           f"(16 sectors, 0x800 entries); {sets[0]:08x} a1 8->16, {a:08x} 0x400->0x800")
                return out
    raise RuntimeError("file table loader not found")


def find_record_limit(p, mdb_buf):
    """`slti rN,limit` in the loop that counts records after the load (stride 0x38).

    p: mips.Prog; mdb_buf: the (old) mdb buffer address. Looks within 0x80 bytes after each
    reference to the buffer for a slti whose second-next word is `addiu ..,0x38` (the record
    pointer step). Returns its address (Korea 2 0x8008c478, PLUS 0x8008c094); raises
    RuntimeError if not found."""
    for ref in p.refs(mdb_buf):
        for a in range(ref, ref + 0x80, 4):
            w = p.w(a)
            if w >> 26 == 0x0A and p.w(a + 8) >> 26 == 0x09 and p.w(a + 8) & 0xFFFF == REC:
                return a
    raise RuntimeError("record-count limit not found")


def find_mdb_buffer(p, mdb_name):
    """Buffer the music database is read into: the lui/addiu in the loader called with its name.

    p: mips.Prog; mdb_name: flash path of the database. Finds the string, the code that loads its
    address (the jal's delay slot), the called loader, and the first address in 0x80100000-
    0x80200000 the loader forms. The buffer's size is taken as the distance to the next address
    the program forms anywhere (all_targets). Returns (address, size); Korea 2: (0x8013caf0,
    0x1500), PLUS: (0x8013cfc0, 0x1c00). Raises RuntimeError if not found."""
    name_addr = p.raw.find(mdb_name.encode() + b"\0") - 0x800 + p.base
    ref = p.refs(name_addr)[0]
    # jal loader; addiu a0,... (delay slot) — the loader forms the buffer address
    j = p.w(ref - 4)
    loader = ((j & 0x3FFFFFF) << 2) | 0x80000000
    W = reloc._words(p.raw)
    for a in range(loader, loader + 0x40, 4):
        i = (a - p.base) // 4
        if W[i] >> 26 == 0x0F:
            for jj, ea in reloc.lui_uses(W, i):
                if 0x80100000 <= ea < 0x80200000:
                    # buffer size: up to the next address the program forms above it
                    nxt = min(t for t in all_targets(W, p.base) if t > ea)
                    return ea, nxt - ea
    raise RuntimeError("music database buffer not found")


_targets = None


def all_targets(W, base):
    """Sorted list of every address formed by a lui and its uses in the program words W
    (computed once and cached in _targets; `base` is unused)."""
    global _targets
    if _targets is None:
        t = set()
        for i, w in enumerate(W):
            if w >> 26 == 0x0F:
                for j, ea in reloc.lui_uses(W, i):
                    t.add(ea)
        _targets = sorted(t)
    return _targets


def main():
    """Command line: build() the merge, then fix3.apply() the target's fixes on the merged images
    (which also reseals the checksum and writes GAME.DAT, CARD.DAT and patches.txt), then delete
    the intermediate .merged files."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", choices=sorted(PLAN))
    ap.add_argument("--out")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-fixes", action="store_true")
    ap.add_argument("--stock-wheels", action="store_true", help="keep the stock modes and wheel order")
    a = ap.parse_args()
    out = a.out or os.path.join(versions.SOURCE, "out", {"plus": "plus_dvd"}.get(a.target, a.target))
    r = build(a.target, out, a.dry_run, not a.stock_wheels)
    if a.dry_run or not r:
        return
    g, c = r
    fixes = {"k2": ["ssr", "style", "vivid", "hidden", "timer"], "plus": ["style", "hidden", "timer"]}[a.target]
    if a.no_fixes:
        fixes = []
    else:       # the installer menu's BOOT INSTALLED
        img = bytearray(open(g, "rb").read())
        def log(line):
            print(line)
            with open(os.path.join(out, "merge.txt"), "a", encoding="utf-8") as f:
                f.write(line + "\n")
        bootshell.patch(img, log)
        open(g, "wb").write(img)
    fix3.apply(a.target, fixes, out, base_g=g, base_c=c)
    os.remove(g)
    os.remove(c)


if __name__ == "__main__":
    main()
