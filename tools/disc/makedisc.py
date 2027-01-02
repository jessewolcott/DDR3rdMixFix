"""Build a SuperDisc-style installer disc for the 3rd-era mixes or 5thMIX.

    python tools/disc/makedisc.py build --preset omni --out Source/discs/omni-stock/omni.iso
    python tools/disc/makedisc.py build --preset 5th --out Source/discs/5th-stock/5th.iso
    python tools/disc/makedisc.py build --preset k2 --out Source/discs/k2-fix/k2.iso \\
        --onboard k2=Source/out/k2/GAME.DAT --card k2=Source/out/k2/CARD.DAT --cd k2=Source/out/k2/DAT
    python tools/disc/makedisc.py size [--preset omni]     # what each game needs, vs CD/DVD sizes
    python tools/disc/makedisc.py selftest                 # rename+names on Korea2 == the DVD's IN/3KG

The disc holds the SuperDisc installer (PSX.EXE from the user's SuperDisc DVD, under its four
boot names) with our menu, each game's flash images under IN/, and each game's CD folder. The
installer copies the chosen images into the onboard flash and the PC card; the game then runs
from flash and reads its folder from this same disc, which stays in the drive. Each game reads
a folder of its own (cdpaths.py patches the folder name in its program), so games that both
use /DAT/ can share the disc. See docs/installer.md.

Game data comes from the stock discs under Source/ unless overridden per game:
  --onboard G=FILE   the 16 MB onboard flash image (GAME.DAT); patched programs go here
  --card G=FILE|none the PC card image (CARD.DAT)
  --cd G=DIR         a folder of CD files that replaces the stock folder (e.g. all songs)
  --cd-add G=DIR     files added to / replacing files in the stock folder
  --cd-extra G=DIR   a second folder, for a program that reads /DA2/ (renamed to the game's
                     extra_cd folder, e.g. 3KW). Merged builds before 2027-01-01 used it
  --title G=TEXT     the menu title
  --folder G=NAME    the disc folder (3 letters, as long as DAT). Two games may name the same
                     folder (e.g. USA reading Korea2's audio) if every file name they share holds
                     the same bytes; otherwise the build stops.
Every literal CD path in an onboard image (Korea2/USA name each file) must exist on the disc,
or the build stops: that catches a patched program whose song files weren't supplied.

Inputs (Source/ is git-ignored): the stand-alone discs at the K2_ISO, PLUS_GM, USA_* paths below;
PLUS's flash images at Source/work/3rdplus_G.bin / 3rdplus_C.bin (the SuperDisc DVD's IN/3PG and
IN/3PC); the SuperDisc PSX.EXE from the first of DVD_CANDIDATES that exists ($DDRFIX_SUPERDISC =
a DVD image or a PSX.EXE, Source/superdisc/PSX.EXE, DDRShine's DVD image). chdman.exe comes from
$DDRFIX_MAME (default H:\Github\mame). The graphical menu needs Pillow and numpy.

Outputs: OUT.iso, OUT.chd (unless --no-chd) and OUT.json: the menu, each game's folders and file
counts, the patches made ("/DAT/ -> /3KV/ x340", ...), the number of literal CD paths checked,
and which media it fits (MEDIA). tools/mame3.py and mametest.py read the .json to find the menu.

The builder itself is the shared library's (lib/k573tools/k573/discbuild.py, a git submodule:
`git submodule update --init`); this file holds the games (GAMES, PRESETS, BANNER_RGB), where
the SuperDisc PSX.EXE may be (DVD_CANDIDATES) and the selftest. Based on DDRShine's disc builder
(H:/Github/DDRShine/tools/builds.py make_disc, docs/superdisc.md; both in the DDRShine repo).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "lib"))
sys.path.insert(0, os.path.join(REPO, "lib", "k573tools", "k573"))   # the shared library

import cdpaths  # noqa: E402
import discbuild  # noqa: E402
import fastcd  # noqa: E402
from discbuild import *  # noqa: E402,F401,F403  source_path, read_image, plan, build, ...
from iso9660 import Iso  # noqa: E402

SOURCE = os.path.join(REPO, "Source")
# PSX.EXE comes from the user's SuperDisc DVD: a copy in this repo's Source/ if there is one,
# else DDRShine's (read only).
DVD_CANDIDATES = [os.environ.get("DDRFIX_SUPERDISC", ""), os.path.join(SOURCE, "superdisc", "PSX.EXE"),
                  r"H:\Github\DDRShine\Source\clarity-with-stage2-dvd.iso"]

K2_ISO = "DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO"
USA_IN = "DanceDanceRevolution_USA/DDR_USA_IN.ISO"
USA_GM = "DanceDanceRevolution_USA/DDR_USA_GM.ISO"
FIFTH_BIN = "573 - DDR 5th Mix/DDR5thMix.bin"
PLUS_GM = "DanceDanceRevolution_3rdMIX_PLUS/DDR_3RDPLUS_GM.ISO"

# Each game: its images (source, disc path), its CD folders (source iso, folder on that disc,
# folder on our disc), and the program folder renames that go with them.
GAMES = {
    "k2": dict(title="DDR 3rdMIX KOREA2", engine="3rdMIX", version="Ver.KOREA2",
               onboard=(K2_ISO, "GAME.DAT"), card=(K2_ISO, "CARD.DAT"),
               images=("IN/3KG", "IN/3KC"), cd=[(K2_ISO, "DAT", "3KV")],
               # only for --cd-extra; tools/merge3.py now puts every file in DAT/ (lib/fastcd.py)
               extra_cd=("DA2", "3KW")),
    "usa": dict(title="DDR USA", engine="3rdMIX", version="USA",
                # on hold: DDR USA's boot program needs DDR USA's own security cassette, which a
                # SuperDisc setup doesn't have (docs/boot-usa.md). Kept so the size report works.
                onboard=(USA_GM, "GAME.DAT"), card=None,
                images=("IN/USG", None), cd=[(USA_GM, "DAT", "USA"), (USA_GM, "MOV", "MOV")]),
    "plus": dict(title="DDR 3rdMIX PLUS", engine="3rdMIX", version="PLUS",
                 # the stand-alone PLUS image stops at ERROR 120 without its cassette; the SuperDisc
                 # DVD's PLUS image (IN/3PG + IN/3PC, a different shell build) boots. It already
                 # reads /3PL/ and is named IN/3PG / IN/3PC. Its audio is the PLUS game disc's DAT/,
                 # byte-identical to the DVD's 3PL/ (all 184 files compared)
                 onboard=os.path.join(SOURCE, "work", "3rdplus_G.bin"),
                 card=os.path.join(SOURCE, "work", "3rdplus_C.bin"),
                 images=("IN/3PG", "IN/3PC"), cd=[(PLUS_GM, "DAT", "3PL")],
                 extra_cd=("DA2", "3PM")),
    "5th": dict(title="DDR 5thMIX", engine="5thMIX", version="JAA",
                onboard=(FIFTH_BIN, "GAME.DAT"), card=(FIFTH_BIN, "CARD.DAT"),
                images=("IN/5G", "IN/5C"), cd=[(FIFTH_BIN, "DAT", "DAT")]),
}
# DDR USA is on hold (its boot needs its own security cassette, docs/boot-usa.md): the usa
# preset stays for testing, but no multi-game preset includes it.
PRESETS = {"k2": dict(games=["k2"], volume="DDR3K2FIX", header="3RD KOREA2"),
           "usa": dict(games=["usa"], volume="DDRUSAFIX", header="DDR USA"),
           "plus": dict(games=["plus"], volume="DDR3PLUSFIX", header="3RD PLUS"),
           "omni": dict(games=["k2", "plus"], volume="DDR3OMNI", header="3RD MIX OMNI"),
           "5th": dict(games=["5th"], volume="DDR5FIX", header="DDR 5TH FIX")}
BANNER_RGB = {"k2": (150, 40, 70), "usa": (30, 60, 150), "plus": (150, 110, 20), "5th": (40, 120, 70)}

discbuild.configure(SOURCE, GAMES, PRESETS, BANNER_RGB, DVD_CANDIDATES)
WORK = discbuild.WORK

# The merged games' audio goes on the disc in wheel order (tools/lib/fastcd.py); the shared builder
# sorts by path, so this reorders what it hands to the ISO writer.
_write_iso = discbuild.isowrite.write
discbuild.isowrite.write = lambda out, files, **kw: _write_iso(out, fastcd.disc_order(files), **kw)


def selftest():
    """Korea2 from DDR3RDKV2.ISO with our patches must equal the SuperDisc DVD's IN/3KG.

    Renames /DAT/ to /3KV/ and names the images IN/3KG / IN/3KC on the stock Korea 2 image, then
    compares with the DVD's IN/3KG. Needs the DVD *image* (an .iso among DVD_CANDIDATES; a bare
    PSX.EXE isn't enough: then the next() below raises StopIteration). Prints the result and
    returns True if equal (or if the Korea 2 disc is missing, which skips the test)."""
    if not os.path.exists(source_path(K2_ISO)):
        print("selftest needs", K2_ISO, "in Source/ (the 3rd-mix repo); skipped")
        return True
    dvd = next(c for c in DVD_CANDIDATES if c and c.lower().endswith(".iso") and os.path.exists(c))
    G = bytearray(read_image(GAMES["k2"]["onboard"]))
    cdpaths.rename_folder(G, "DAT", "3KV")
    cdpaths.name_images(G, "IN/3KG", "IN/3KC")
    ref = Iso(dvd).read_file("IN/3KG")
    print("k2 patched == DVD IN/3KG:", bytes(G) == ref)
    return bytes(G) == ref


if __name__ == "__main__":
    discbuild.main(description=__doc__, commands={"selftest": selftest})
