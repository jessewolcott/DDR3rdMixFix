# Getting started: from an empty clone to burned discs

This walks through the whole build: putting your discs in place, merging the songs, building the
three installer discs, testing them in MAME and burning them. The other docs explain why each step
works. This one only says what to run and what you should see.

Contents:

- [What you need](#what-you-need)
- [The Source/ folder](#the-source-folder)
- [Step by step](#step-by-step)
- [Testing in MAME (optional)](#testing-in-mame-optional)
- [Burning and installing](#burning-and-installing)
- [Starting over](#starting-over)

## What you need

| What | Why | Notes |
|---|---|---|
| Your own 3rdMIX-era discs (as `.ISO` images) | Songs, flash images and CD audio | 3rdMIX (Asia), Ver.KOREA2, 3rdMIX PLUS and Dancing Stage EuroMIX are needed for the build. Ver.KOREA and DDR USA are only read by `tools/fix3.py list` and `tools/songmatrix.py` |
| Your own DDR SuperDisc DVD | Its installer program (`PSX.EXE`) and its PLUS flash images (`IN/3PG`, `IN/3PC`) | The discs are built around the SuperDisc installer. PLUS is built from the DVD's PLUS image because the stand-alone PLUS image needs its own security cassette |
| Python 3.10 or newer | Every tool | 3.10 because of `str \| None` annotations. Built and tested with 3.10.11 on Windows |
| `capstone` | `tools/lib/mips.py`, imported by `fix3.py` and `merge3.py` | `pip install capstone` |
| `Pillow` and `numpy` | The graphical installer menu (`lib/k573tools/k573/fancymenu.py`, `mdecvid.py`) and contact sheets | `pip install pillow numpy`. Not needed with `build3rdfix.py --text-menu` |
| MAME's `chdman` | The `.chd` next to each ISO, for MAME | Optional: `--no-chd` skips it. Looked for in `DDRFIX_MAME` (default `H:\Github\mame`) |
| A MAME build with the `ddrshine` machine | Testing only | From the DDRShine project: a System 573 with the digital I/O board, a 32 MB PC card in slot 2 and no cassette. `ksys573.exe` in `DDR3_MAME` (default `H:\Github\mame`) |
| A CD burner and CD-Rs | The real thing | Every disc fits a 74-minute CD-R |

Nothing Konami-made is in this repo, and the tools never download anything. Every game file comes
from your own discs, under `Source/`, which git ignores.

```
pip install capstone pillow numpy
```

## The Source/ folder

`Source/` sits at the top of the repo, next to `tools/`. The paths below are the ones the tools
look for (`tools/versions.py` `VERSIONS`, `tools/disc/makedisc.py` `GAMES` and `DVD_CANDIDATES`).
Folder and file names must match exactly, including the space in the Korea2 folder name.

```
Source/
  DanceDanceRevolution_3rdMIX/
    DDR_3RDMIX_IN.ISO              3rdMIX (Asia) install disc   (GAME.DAT, CARD.DAT)     needed
    DDR_3RDMIX_GM.ISO              3rdMIX (Asia) game disc      (DAT/: CD audio)         needed
  DanceDanceRevolution_3rdMIX_VerKorea/
    DDR_3RDMIXKV1_IN.ISO           Ver.KOREA install disc                                list/matrix only
    DDR_3RDMIXKV1_GM.ISO           Ver.KOREA game disc                                   list/matrix only
  DanceDanceRevolution 3rdMIX VerKorea2/
    DDR3RDKV2.ISO                  Ver.KOREA2, one disc (GAME.DAT, CARD.DAT and DAT/)    needed
  DanceDanceRevolution_3rdMIX_PLUS/
    DDR_3RDPLUS_IN.ISO             PLUS install disc                                     needed
    DDR_3RDPLUS_GM.ISO             PLUS game disc (DAT/: the 184 audio files)            needed
  DanceDanceRevolution_USA/
    DDR_USA_IN.ISO                 DDR USA install disc                                  list/matrix only
    DDR_USA_GM.ISO                 DDR USA game disc                                     list/matrix only
  Dancing Stage EuroMIX DIPSW4 Unlocked (No IO Check).iso   (GAME.DAT and DAT/)          needed
  superdisc/
    PSX.EXE                        the SuperDisc DVD's installer program                 needed for discs
  work/
    3rdplus_G.bin                  the SuperDisc DVD's IN/3PG (PLUS onboard flash, 16 MB) needed
    3rdplus_C.bin                  the SuperDisc DVD's IN/3PC (PLUS PC card, 16 MB)       needed
  clarity-with-stage2-dvd.iso      the SuperDisc DVD image                               optional (see below)
```

Notes:

- **Why PLUS needs both the stand-alone discs and the DVD's images.** The PLUS build starts from
  the DVD's PLUS image, which boots without a cassette. The stand-alone `DDR_3RDPLUS_IN.ISO` is
  still read: `tools/fix3.py` takes its code patterns from the PLUS program on it, and the song
  matrix reads its database. The audio comes from the game disc `DDR_3RDPLUS_GM.ISO`, whose `DAT/`
  files are byte-identical to the DVD's `3PL/` folder.
- **The DVD image is optional** for the main build, if you put `PSX.EXE` and the two `.bin` files
  in place yourself. It is needed by `tools/testdisc.py` and by `makedisc.py selftest`. The tools
  look for it at `DDR3_DVD`, then `Source/clarity-with-stage2-dvd.iso`, then DDRShine's copy
  (`H:\Github\DDRShine\Source\clarity-with-stage2-dvd.iso`). `DDRFIX_SUPERDISC` can point
  `makedisc.py` at either the DVD image or a `PSX.EXE`.
- Images in `.bin`/`.cue` form (MODE1/2352) work where `makedisc.py` reads them (it converts them
  to `.iso` under `Source/work/` once), but `tools/versions.py` wants `.ISO` (2048-byte sectors).

To pull `PSX.EXE`, `IN/3PG` and `IN/3PC` off the DVD image with the repo's own ISO reader:

```
python -c "import sys; sys.path.insert(0, 'tools/lib'); from iso9660 import Iso; d = Iso('Source/clarity-with-stage2-dvd.iso'); import os; os.makedirs('Source/superdisc', exist_ok=True); os.makedirs('Source/work', exist_ok=True); open('Source/superdisc/PSX.EXE', 'wb').write(d.read_file('PSX.EXE')); open('Source/work/3rdplus_G.bin', 'wb').write(d.read_file('IN/3PG')); open('Source/work/3rdplus_C.bin', 'wb').write(d.read_file('IN/3PC'))"
```

## Step by step

Run everything from the top of the repo. Times are from the author's Windows PC with the inputs on
a local disk.

The disc tools' shared code is the k573tools library in `lib/k573tools`, a git submodule: clone
with `--recurse-submodules`, or run `git submodule update --init` once.

### 1. Check the discs are where the tools expect them (a few seconds)

```
python tools/versions.py
```

Expected:

```
3rd   3rdMIX               files  907 prog 806912 pc 80017888 mdb data/mdb/ja_mdb.bin records 81
k1    3rdMIX Ver.KOREA     files  916 prog 804864 pc 800179fc mdb data/mdb/aa_mdb.bin records 81
k2    3rdMIX Ver.KOREA2    files  934 prog 804864 pc 80017b14 mdb data/mdb/aa_mdb.bin records 90
plus  3rdMIX PLUS          files  973 prog 806912 pc 80017b58 mdb data/mdb/ja_mdb.bin records 98
usa   DDR USA              files  601 prog 811008 pc 80017a9c mdb data/mdb/ua_mdb.bin records 35
euro  Dancing Stage EuroMIX files  665 prog 794624 pc 8001744c mdb data/mdb/ea_mdb.bin records 45
```

`versions.py` opens all six, so a missing Ver.KOREA or USA disc stops it with a "No such file"
error. The build itself doesn't need those two. If the numbers differ, you have a different
pressing or a bad rip; see [troubleshooting.md](troubleshooting.md).

### 2. Check the fixes find their sites (about 2 seconds)

```
python tools/fix3.py list
```

You should see the same addresses as [address-reference.md](address-reference.md), for example:

```
k2    ssr     8001d8ac, 8001dee8, 8001e55c, 800206a4, 800202ac, 80020e30
k2    style   80023774
...
plus  timer   80021968, 80021970, 80021998, 80021a24, 80021a88, 80073eb4, 80073ec8, 80074614, 80074a34, 80074ab0, 80074af8, 80074d30
```

A `-` means the fix doesn't apply to that version (PLUS and USA have no S.S.R. or VIVID; USA has no
character-locked remixes). That is expected.

### 3. Merge every song into Korea2 and PLUS (a few seconds each)

```
python tools/merge3.py k2        # -> Source/out/k2/
python tools/merge3.py plus      # -> Source/out/plus_dvd/
```

Add `--dry-run` first if you want to see the plan without writing anything. Each run prints one
line per added song, each wheel's songs in ► order (the 2ndMIX one is empty), then every program change,
then the fixes. The last lines should be:

```
flash: 1079 files, 1.60 MB free below the checksum
CD: 50 new files -> ...\Source\out\k2\DA2 (read as /DA2/; the stock DAT/ is unchanged)
k2: ssr     8001d8ac 24020001 -> 24020002  title idle reset: mode = 1 -> 2
...
k2: timer   80075430 284201c2 -> 28420708  update: time up
k2: checksum resealed (57 blocks bad before, 0 after); wrote ...\Source\out\k2
```

and for PLUS `flash: 1075 files, 1.68 MB free`, `CD: 36 new files` and `checksum resealed (34
blocks bad before, 0 after)`. "0 after" is what matters.

What's in each output folder:

| File | What |
|---|---|
| `GAME.DAT` | The 16 MB onboard flash image: all songs, the fixes, resealed |
| `CARD.DAT` | The 16 MB PC card image (unchanged from the source) |
| `DA2/` | The added songs' CD audio: 50 files on Korea2 (`D0170.DAT`-`D0219.DAT`), 36 on PLUS (`D0184.DAT`-`D0219.DAT`) |
| `merge.txt` | Every song, number, flag, slot, audio file and program word the merge changed |
| `patches.txt` | Every word the fixes changed |

To build with a different timer, see the [FAQ](faq.md#how-do-i-change-the-song-wheel-timer).

### 4. Build the discs (well under a minute for all three)

```
python tools/disc/build3rdfix.py
```

Expected (paths shortened):

```
== DDR3rdKorea2Fix
 0 3rdMIX KOREA2 FIX            /cdrom/IN/3KG /cdrom/IN/3KC
   k2: folders {'3KV': 170, '3KW': 50}; /DAT/ -> /3KV/ x170; /DA2/ -> /3KW/ x50; game.dat -> IN/3KG x1, /CARD.DAT -> IN/3KC x1; checksum.dat resealed; 220 literal CD paths, all on the disc
wrote ...\DDR3rdKorea2Fix.iso (225.6 MB) and ...\DDR3rdKorea2Fix.chd
fits: CD-R 74 min (650 MB), CD-R 80 min (700 MB), CD-R 90 min (800 MB), CD-R 99 min (870 MB), DVD-R single layer (4.7 GB)
== DDR3rdPlusFix
 0 3rdMIX PLUS FIX              /cdrom/IN/3PG /cdrom/IN/3PC
   plus: folders {'3PL': 184, '3PM': 36}; /DAT/ -> /3PL/ x184 (already); /DA2/ -> /3PM/ x36; ; checksum.dat resealed; 220 literal CD paths, all on the disc
wrote ...\DDR3rdPlusFix.iso (225.6 MB) and ...\DDR3rdPlusFix.chd
...
== DDR3rdMixOmni
 0 3rdMIX KOREA2 FIX            /cdrom/IN/3KG /cdrom/IN/3KC
 1 3rdMIX PLUS FIX              /cdrom/IN/3PG /cdrom/IN/3PC
   ...
wrote ...\DDR3rdMixOmni.iso (374.1 MB) and ...\DDR3rdMixOmni.chd
```

The counts are doubled (`x340`, not 170) because the merged image still holds the old copy of the
program in free flash space; see [architecture.md](architecture.md#the-flash-filesystem). The
menu draws its own background, so there's no video to encode.

Each disc lands in `Source/out/discs/<name>/`:

| File | What |
|---|---|
| `<name>.iso` | The disc, 2048-byte sectors. This is what you burn |
| `<name>.cue` | A one-track cue sheet for burning tools that want one |
| `<name>.chd` | The same disc for MAME |
| `<name>.json` | The menu, each game's folders and the patches, which media it fits |

Options: `--only k2,plus,omni` builds some of them, `--text-menu` uses the installer's plain text
menu, `--no-chd` skips chdman, `--stock` builds discs from the stock images and audio (no merge, no
fixes). [installer.md](installer.md) has the rest, including `makedisc.py` by hand.

## Testing in MAME (optional)

A full install takes about 15 minutes of emulated time (run unthrottled, so usually less of yours).
[testing.md](testing.md) has the details and the sequence-file format.

```
set DDRS_CONFIRM=1                                       (PowerShell: $env:DDRS_CONFIRM = "1")
python tools/mame3.py install --chd Source/out/discs/DDR3rdKorea2Fix/DDR3rdKorea2Fix.chd --entry 0 --out Source/runs/my_k2
python tools/mame3.py run --out Source/runs/my_k2 --seq Source/seq/t60_k2_idle.txt --name idle
python tools/sheet.py Source/runs/my_k2/idle/snap Source/runs/my_k2/idle/sheet.png 6
```

`DDRS_CONFIRM=1` is needed because the graphical menu asks "INSTALL MIX?" and the install script
otherwise presses Start only once. The sequence files under `Source/seq/` are the author's own and
aren't in the repo; [testing.md](testing.md#sequence-files) shows how to write one.

What a good run looks like: the install snapshots end with every chip OK and INSTALLATION
COMPLETE; the boot shows BOOT CHECK, then NOW LOADING, then the title (the S.S.R. title on Korea2).

## Burning and installing

1. Burn `Source/out/discs/<name>/<name>.iso` to a CD-R as a plain data disc (ISO 9660, Mode 1, one
   session). Slower burns are kinder to old 573 drives.
2. On the cabinet: **DIP switch 4 OFF**, disc in, power on. The menu opens on BOOT INSTALLED, then lists
   the disc's games and TEST MODE.
3. Pick a game with the 1P menu buttons, press **1P START**, then 1P START again on "INSTALL MIX?".
   Every chip shows OK, then INSTALLATION COMPLETE.
4. **DIP switch 4 ON**, power cycle, and **hold TEST while it boots** (first boot only).
5. **Leave the disc in.** The game reads its songs from it.

After that first boot you can set DIP 4 back to OFF and leave it there: BOOT INSTALLED on the menu starts the installed game.

[installer.md](installer.md#burn-and-install-on-a-cabinet) has the full procedure and what you
need on the cabinet (a 32 MB PC card in slot 2, the digital I/O board, a CD drive).

## Starting over

Everything the tools write is under `Source/out/`, `Source/work/` and `Source/runs/`. To redo a
step, run it again: each tool overwrites its own outputs (`merge3.py` clears its `DA2/` folder
first). To go back to stock on a cabinet, see the
[FAQ](faq.md#how-do-i-get-the-stock-game-back).
