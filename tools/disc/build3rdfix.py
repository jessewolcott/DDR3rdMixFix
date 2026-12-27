"""Build the 3rd-mix installer discs in one go.

    python tools/disc/build3rdfix.py [--only k2,plus,omni] [--text-menu] [--no-chd] [--stock]

Examples:
    python tools/disc/build3rdfix.py                    # all three discs, after tools/merge3.py k2 and plus
    python tools/disc/build3rdfix.py --only k2,omni     # some of them
    python tools/disc/build3rdfix.py --stock --no-chd   # stock images and audio only, no MAME CHD

Discs (Source/out/discs/<name>/<name>.iso + .cue + .chd + .json):

    DDR3rdKorea2Fix   Korea2 alone          (preset k2)
    DDR3rdPlusFix     3rdMIX PLUS alone     (preset plus)
    DDR3rdMixOmni     Korea2 + PLUS         (preset omni)

DDR USA is on hold (its boot needs its own security cassette, docs/boot-usa.md): it is not in
the default build or in omni. The `usa` entry stays in DISCS for when it's picked up again.

Each game's flash images come from the patch work when it's there, else the stock ones:

    k2    Source/out/k2/GAME.DAT + CARD.DAT          (all songs, SSR default, play-style pop-up,
                                                       VIVID, AMD remixes, 60 s timer; tools/merge3.py k2)
    plus  Source/out/plus_dvd/GAME.DAT + CARD.DAT    (all songs, play-style pop-up, AMD remixes,
                                                       60 s timer; tools/merge3.py plus)
    usa   Source/out/usa/GAME.DAT                    (on hold; whatever tools/fix3.py wrote there)

and the merge's new audio from Source/out/<game>/DA2, which goes into a second CD folder next to the
stock one (3KW for k2, 3PM for plus; makedisc --cd-extra). A Source/out/<game>/DAT folder, if
there is one, replaces the stock folder; the program must name every file, makedisc checks. --stock ignores all
of Source/out. makedisc renames the images' boot names, renames the CD folder, and reseals the
flash checksum; see docs/installer.md.

After each disc it writes <name>.cue (one MODE1/2048 track, CRLF line ends) next to the ISO, for
burning tools that want a cue sheet. A disc takes seconds once the menu video is cached in
Source/work/ (the first build encodes it).
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(REPO, "Source", "out")

DISCS = [("k2", "DDR3rdKorea2Fix", {"k2": "3rdMIX KOREA2 FIX"}),
         ("usa", "DDR3rdUSAFix", {"usa": "DDR USA FIX"}),
         ("plus", "DDR3rdPlusFix", {"plus": "3rdMIX PLUS FIX"}),
         ("omni", "DDR3rdMixOmni", {"k2": "3rdMIX KOREA2 FIX", "plus": "3rdMIX PLUS FIX"})]
# per game: (folder under Source/out holding its patched images, whether it has a CARD.DAT)
PATCHED = {"k2": ("k2", True), "usa": ("usa", False), "plus": ("plus_dvd", True)}


def overrides(games, stock):
    """makedisc.py override arguments for these games: --onboard/--card from Source/out/<dir>/,
    --cd from its DAT/ and --cd-extra from its DA2/, each only if present. [] with stock."""
    args = []
    for g in games:
        if stock:
            continue
        d, has_card = PATCHED[g]
        gd = os.path.join(OUT, d)
        if os.path.isfile(os.path.join(gd, "GAME.DAT")):
            args += ["--onboard", f"{g}={os.path.join(gd, 'GAME.DAT')}"]
            if has_card and os.path.isfile(os.path.join(gd, "CARD.DAT")):
                args += ["--card", f"{g}={os.path.join(gd, 'CARD.DAT')}"]
        if os.path.isdir(os.path.join(gd, "DAT")):
            args += ["--cd", f"{g}={os.path.join(gd, 'DAT')}"]
        if os.path.isdir(os.path.join(gd, "DA2")):
            args += ["--cd-extra", f"{g}={os.path.join(gd, 'DA2')}"]
    return args


def main():
    """Run makedisc.py build once per selected disc, then write its .cue."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="k2,plus,omni")
    ap.add_argument("--text-menu", action="store_true")
    ap.add_argument("--no-chd", action="store_true")
    ap.add_argument("--stock", action="store_true", help="stock images and folders only")
    a = ap.parse_args()
    want = a.only.split(",")
    games_of = {"k2": ["k2"], "usa": ["usa"], "plus": ["plus"], "omni": ["k2", "plus"]}
    for preset, name, titles in DISCS:
        if preset not in want:
            continue
        d = os.path.join(OUT, "discs", name)
        os.makedirs(d, exist_ok=True)
        iso = os.path.join(d, name + ".iso")
        cmd = [sys.executable, os.path.join(HERE, "makedisc.py"), "build", "--preset", preset, "--out", iso]
        cmd += overrides(games_of[preset], a.stock)
        if not a.stock:
            for g, t in titles.items():
                cmd += ["--title", f"{g}={t}"]
        if a.text_menu:
            cmd.append("--text-menu")
        if a.no_chd:
            cmd.append("--no-chd")
        print(f"== {name}", flush=True)
        subprocess.run(cmd, check=True)
        with open(os.path.join(d, name + ".cue"), "w", newline="\r\n") as f:
            f.write(f'FILE "{name}.iso" BINARY\n  TRACK 01 MODE1/2048\n    INDEX 01 00:00:00\n')


if __name__ == "__main__":
    main()
