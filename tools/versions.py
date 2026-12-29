"""The five 3rd-era versions and Dancing Stage EuroMIX: where their flash images and CD data are, and readers for them.

    python tools/versions.py                  # summary per version: images, program, song database
    python tools/versions.py extract          # write each program to Source/work/<id>_prog.exe

Expected output of the summary (one line per disc):

    3rd   3rdMIX               files  907 prog 806912 pc 80017888 mdb data/mdb/ja_mdb.bin records 81
    k1    3rdMIX Ver.KOREA     files  916 prog 804864 pc 800179fc mdb data/mdb/aa_mdb.bin records 81
    k2    3rdMIX Ver.KOREA2    files  934 prog 804864 pc 80017b14 mdb data/mdb/aa_mdb.bin records 90
    plus  3rdMIX PLUS          files  973 prog 806912 pc 80017b58 mdb data/mdb/ja_mdb.bin records 98
    usa   DDR USA              files  601 prog 811008 pc 80017a9c mdb data/mdb/ua_mdb.bin records 35
    euro  Dancing Stage EuroMIX files  665 prog 794624 pc 8001744c mdb data/mdb/ea_mdb.bin records 45

Every other tool imports this module to find the discs: put them at these paths under Source/
(docs/getting-started.md).

Versions and files (Source/ is git-ignored; the user's own disc images):

| id | Game | Install disc (flash images) | Game disc (CD data) |
|---|---|---|---|
| 3rd   | 3rdMIX (Asia release)       | DanceDanceRevolution_3rdMIX/DDR_3RDMIX_IN.ISO        | DDR_3RDMIX_GM.ISO |
| k1    | 3rdMIX Ver.KOREA (GN887 KAA)| DanceDanceRevolution_3rdMIX_VerKorea/..._IN.ISO      | DDR_3RDMIXKV1_GM.ISO |
| k2    | 3rdMIX Ver.KOREA2 (KBA)     | DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO (one disc) |
| plus  | 3rdMIX PLUS (GCA22 JAA)     | DanceDanceRevolution_3rdMIX_PLUS/DDR_3RDPLUS_IN.ISO  | DDR_3RDPLUS_GM.ISO |
| usa   | DDR USA (GKA44 UAA)         | DanceDanceRevolution_USA/DDR_USA_IN.ISO              | DDR_USA_GM.ISO |
| euro  | Dancing Stage EuroMIX       | Dancing Stage EuroMIX DIPSW4 Unlocked (No IO Check).iso (one disc; a song donor only) |

Each disc's GAME.DAT is the 16 MB onboard flash image, CARD.DAT the 16 MB PC card image (USA
and EuroMIX have none). The SuperDisc DVD carries k2 (IN/3KG, IN/3KC) and plus (IN/3PG, IN/3PC) too.
The plain "3rdMIX" disc is the Asia release ("ONLY IN ASIA EXCLUDING JAPAN."), not the Japanese
one (docs/versions.md). The game codes in brackets are as the discs were labelled; they were not
checked against the programs.

Music database records (56 bytes; rec_fields() decodes them):
    +0  code (4-5 ASCII chars)    +6  song number   +7  group     +9  song number again
    +10 full-song audio number    +11 preview audio number          +12 mode flags (u32 at +12)
    +16 single BASIC (low nibble) / ANOTHER (high)   +17 the same for double
    +18 MANIAC single (low) / double (high)
    +20 sort slot                 +21 per-build marker               +24 title (32 bytes, NUL-padded)
"""
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib", "k573tools", "k573"))   # the shared library

import ddrfs  # noqa: E402
import konami_lz  # noqa: E402
from iso9660 import Iso  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, ".."))
SOURCE = os.path.join(REPO, "Source")
WORK = os.path.join(SOURCE, "work")

VERSIONS = {
    "3rd": dict(name="3rdMIX", inst="DanceDanceRevolution_3rdMIX/DDR_3RDMIX_IN.ISO",
                game="DanceDanceRevolution_3rdMIX/DDR_3RDMIX_GM.ISO"),
    "k1": dict(name="3rdMIX Ver.KOREA", inst="DanceDanceRevolution_3rdMIX_VerKorea/DDR_3RDMIXKV1_IN.ISO",
               game="DanceDanceRevolution_3rdMIX_VerKorea/DDR_3RDMIXKV1_GM.ISO"),
    "k2": dict(name="3rdMIX Ver.KOREA2", inst="DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO",
               game="DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO"),
    "plus": dict(name="3rdMIX PLUS", inst="DanceDanceRevolution_3rdMIX_PLUS/DDR_3RDPLUS_IN.ISO",
                 game="DanceDanceRevolution_3rdMIX_PLUS/DDR_3RDPLUS_GM.ISO"),
    "usa": dict(name="DDR USA", inst="DanceDanceRevolution_USA/DDR_USA_IN.ISO",
                game="DanceDanceRevolution_USA/DDR_USA_GM.ISO"),
    # a song donor only (tools/merge3.py); its charts carry a beginner chart (lib/cmschart.py)
    "euro": dict(name="Dancing Stage EuroMIX", inst="Dancing Stage EuroMIX DIPSW4 Unlocked (No IO Check).iso",
                 game="Dancing Stage EuroMIX DIPSW4 Unlocked (No IO Check).iso"),
}
RECORD = 56


class Version:
    """One stand-alone disc, opened from Source/.

    Attributes: id, cfg (the VERSIONS entry), iso (the install disc), game_iso (the disc with the
    CD audio), G (onboard image bytes, GAME.DAT), C (card image, CARD.DAT; 16 zero bytes for DDR
    USA, which has none), fs (ddrfs.FlashFS), prog_hash, exe (the game program, a PS-X EXE).
    Konami data, read from the user's own discs only."""

    def __init__(self, vid, image="inst"):
        """vid: a VERSIONS key; image: which VERSIONS path holds GAME.DAT ('inst')."""
        self.id = vid
        self.cfg = VERSIONS[vid]
        self.iso_path = os.path.join(SOURCE, self.cfg[image])
        self.iso = Iso(self.iso_path)
        self.game_iso = Iso(os.path.join(SOURCE, self.cfg["game"]))
        self.G = self.iso.read_file("GAME.DAT")
        try:
            self.C = self.iso.read_file("CARD.DAT")
        except Exception:  # noqa: BLE001
            self.C = b"\0" * 16
        self.fs = ddrfs.FlashFS(self.G, self.C)
        self.prog_hash = next(h for h in self.fs.table if self.fs.raw(h)[:8] == b"PS-X EXE")
        self.exe = self.fs.raw(self.prog_hash)

    @property
    def shell(self):
        """The flash boot shell: the PS-X EXE stored raw at GAME.DAT offset 0x24 (load 0x80300000)."""
        off = 0x24
        assert self.G[off:off + 8] == b"PS-X EXE", "no boot shell at GAME.DAT 0x24"
        text = struct.unpack_from("<I", self.G, off + 0x1c)[0]
        return bytes(self.G[off:off + 0x800 + text])

    def shell_offset(self):
        """Offset of the flash boot shell's PS-X EXE header in GAME.DAT (always 0x24)."""
        return 0x24

    def read(self, name):
        """A flash file's contents by name, LZ-decompressed if its flags say so; None if absent."""
        e = self.fs.entry(name)
        if e is None:
            return None
        data = self.fs.raw(name)
        return konami_lz.decompress(data) if e[2] & 0xFF == 1 else data

    def mdb_name(self):
        """Flash path of the music database (ja_mdb on 3rd/PLUS, aa_mdb on the Korean builds,
        ua_mdb on USA), or None."""
        for n in ("ja_mdb", "aa_mdb", "ka_mdb", "ua_mdb", "ea_mdb", "kb_mdb", "mdb"):
            if self.fs.entry(f"data/mdb/{n}.bin"):
                return f"data/mdb/{n}.bin"
        return None

    def records(self):
        """The music database as a list of 56-byte records, up to the all-zero terminator."""
        d = self.read(self.mdb_name())
        out = []
        for i in range(0, len(d) - RECORD + 1, RECORD):
            r = d[i:i + RECORD]
            if r[0] == 0:
                break
            out.append(r)
        return out


def superdisc_dvd():
    """Path to the DDR SuperDisc DVD image (holds the stock Korea2 and PLUS install images).

    Tries $DDR3_DVD, Source/clarity-with-stage2-dvd.iso, then DDRShine's copy. None if none exist."""
    for p in (os.environ.get("DDR3_DVD"),
              os.path.join(SOURCE, "clarity-with-stage2-dvd.iso"),
              r"H:\Github\DDRShine\Source\clarity-with-stage2-dvd.iso"):
        if p and os.path.exists(p):
            return p
    return None


def dvd_plus_game():
    """The SuperDisc DVD's own 3rdMIX PLUS GAME.DAT (flash image), or None if the DVD is absent.

    Prefers the cached copy under Source/work (made by extract), else reads IN/3PG off the DVD.
    This is Konami data; it is only ever read from the user's own files under Source/."""
    cached = os.path.join(SOURCE, "work", "3rdplus_G.bin")
    if os.path.exists(cached):
        return open(cached, "rb").read()
    dvd = superdisc_dvd()
    if not dvd:
        return None
    from iso9660 import Iso as _Iso
    return _Iso(dvd).read_file("IN/3PG")


def dvd_plus_prog():
    """The program (PS-X EXE) inside the SuperDisc DVD's PLUS GAME.DAT, or None."""
    G = dvd_plus_game()
    if G is None:
        return None
    fs = ddrfs.FlashFS(G, b"\0" * 16)
    h = next(hh for hh in fs.table if fs.raw(hh)[:8] == b"PS-X EXE")
    return fs.raw(h)


def rec_fields(r):
    """Decode a 56-byte music-database record into a dict: code, num, group, b8, num2, full,
    prev, flags (byte +12 only), sb/sa/db/da/sm/dm (ratings), b13_15, b19_23 (raw hex) and title."""
    code = r[0:4].decode("latin1") + (chr(r[4]) if r[4] else "")
    title = r[24:56].split(b"\0")[0].decode("latin1")
    return dict(code=code, num=r[6], group=r[7], b8=r[8], num2=r[9], full=r[10], prev=r[11], flags=r[12],
                sb=r[16] & 15, sa=r[16] >> 4, db=r[17] & 15, da=r[17] >> 4, sm=r[18] & 15, dm=r[18] >> 4,
                b13_15=r[13:16].hex(), b19_23=r[19:24].hex(), title=title)


def main(argv):
    """Print one summary line per version; with argv ['extract'] also write each program to
    Source/work/<id>_prog.exe (handy for disassembly with tools/lib/mips.py)."""
    os.makedirs(WORK, exist_ok=True)
    for vid in VERSIONS:
        v = Version(vid)
        n = v.mdb_name()
        recs = v.records() if n else []
        print(f"{vid:5} {v.cfg['name']:20} files {len(v.fs.table):4} prog {len(v.exe)} "
              f"pc {struct.unpack_from('<I', v.exe, 0x10)[0]:08x} mdb {n} records {len(recs)}")
        if argv and argv[0] == "extract":
            open(os.path.join(WORK, f"{vid}_prog.exe"), "wb").write(v.exe)


if __name__ == "__main__":
    main(sys.argv[1:])
