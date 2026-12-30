# The 3rd-mix installer discs

Bootable System 573 discs that install 3rd-era DDR games. They use the DDR SuperDisc's installer
program with our own menu. After the install the game runs from flash, and reads its songs from the
same disc, which stays in the drive. The 5thMIX disc is a separate project (DDR5thMixFix), with its
own copy of the same tools.

Three discs, built by one command (`tools/disc/build3rdfix.py`):

| Disc | Installs | Preset | Size | Media |
|---|---|---|---|---|
| `DDR3rdKorea2Fix` | 3rdMIX Ver.KOREA2: all 106 songs + fixes | `k2` | 225.6 MB | CD-R |
| `DDR3rdPlusFix` | 3rdMIX PLUS: all 106 songs + fixes | `plus` | 225.6 MB | CD-R |
| `DDR3rdMixOmni` ("3rd mix omni") | both; pick one from the menu | `omni` | 374.1 MB | CD-R |

What each game gets:

* **Songs:** the merged all-songs library, `tools/merge3.py` ([merge-plan.md](merge-plan.md)).
* **Fixes:** `tools/fix3.py` and the `fix-*.md` docs ([fix-ssr-default.md](fix-ssr-default.md),
  [fix-play-style.md](fix-play-style.md), [fix-vivid.md](fix-vivid.md),
  [fix-hidden-remixes.md](fix-hidden-remixes.md)).
  * Korea 2: S.S.R. mode at boot, the play-style pop-up, VIVID by default, the AMD remixes, a 60 s
    Select Music timer.
  * PLUS: the play-style pop-up, the AMD remixes and the 60 s Select Music timer. PLUS has no mode
    select or VIVID to change.
  * The timer is [wheel-timer.md](wheel-timer.md).

**DDR USA is on hold.** It does not boot on these discs, because its boot program requires DDR
USA's own security cassette. It is not on the omni disc and not in the default build.
`GAMES["usa"]` and the `usa` preset stay in `makedisc.py` for later ([boot-usa.md](boot-usa.md)).

Everything Konami lives under `Source/` (git-ignored): the source discs, the SuperDisc `PSX.EXE`,
and every image and disc built here. [getting-started.md](getting-started.md) has the exact layout
and the whole build step by step; [troubleshooting.md](troubleshooting.md) has the errors;
[architecture.md](architecture.md) has the formats (flash filesystem, installer menu, disc layout).

## Contents

- [Build it](#build-it)
- [What's on the discs](#whats-on-the-discs)
- [How it works](#how-it-works): the installer, folders per game, checksums, PLUS
- [Size budget](#size-budget)
- [Patched games plug in here](#patched-games-plug-in-here)
- [Burn and install on a cabinet](#burn-and-install-on-a-cabinet)
- [What was checked in MAME](#what-was-checked-in-mame)
- [Tools](#tools)
- [Open questions](#open-questions)

## Build it

Inputs (all git-ignored, under `Source/`):

| What | Path |
|---|---|
| 3rdMIX Ver.KOREA2, one disc | `Source/DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO` |
| 3rdMIX PLUS, game disc (audio) | `Source/DanceDanceRevolution_3rdMIX_PLUS/DDR_3RDPLUS_GM.ISO` |
| 3rdMIX PLUS flash images (the SuperDisc DVD's `IN/3PG`, `IN/3PC`) | `Source/work/3rdplus_G.bin`, `Source/work/3rdplus_C.bin` |
| The other discs (song donors for the merge) | paths in `tools/versions.py` |
| Merged and patched images (used when present) | `Source/out/k2/{GAME,CARD}.DAT`, `Source/out/plus_dvd/{GAME,CARD}.DAT` |
| The merge's new CD audio (used when present) | `Source/out/k2/DA2/`, `Source/out/plus_dvd/DA2/` |
| SuperDisc `PSX.EXE` | `Source/superdisc/PSX.EXE`, or `DDRFIX_SUPERDISC` = the DVD image or a `PSX.EXE` (falls back to `H:\Github\DDRShine\Source\clarity-with-stage2-dvd.iso`) |
| Python 3 + Pillow + numpy | for the graphical menu (`--text-menu` needs neither) |
| MAME's `chdman`, optional | the `.chd` for the MAME test (`DDRFIX_MAME`, default `H:\Github\mame`) |

```
python tools/merge3.py k2                             # Korea 2: all songs + fixes -> Source/out/k2/
python tools/merge3.py plus                           # PLUS: all songs + fixes   -> Source/out/plus_dvd/
python tools/disc/build3rdfix.py                      # k2, plus, omni -> Source/out/discs/<name>/<name>.iso/.cue/.chd/.json
python tools/disc/build3rdfix.py --only k2,omni       # some of them
python tools/disc/build3rdfix.py --stock              # stock images and songs only
```

One disc by hand (what `build3rdfix.py` runs):

```
python tools/disc/makedisc.py size  --preset omni                     # sizes and which media it fits
python tools/disc/makedisc.py build --preset k2 --out Source/out/discs/DDR3rdKorea2Fix/DDR3rdKorea2Fix.iso \
    --onboard k2=Source/out/k2/GAME.DAT --card k2=Source/out/k2/CARD.DAT --cd-extra k2=Source/out/k2/DA2 \
    --title "k2=3rdMIX KOREA2 FIX"
python tools/disc/makedisc.py selftest                                # our stock Korea2 image == the SuperDisc's IN/3KG
```

`build` writes three files:

* the ISO (2048-byte sectors);
* a `.chd` next to it, for MAME;
* a `.json` with the menu and every patch it made.

It prints the per-game patches. For the omni disc:

```
 0 3rdMIX KOREA2 FIX            /cdrom/IN/3KG /cdrom/IN/3KC
 1 3rdMIX PLUS FIX              /cdrom/IN/3PG /cdrom/IN/3PC
   k2: folders {'3KV': 170, '3KW': 50}; /DAT/ -> /3KV/ x170; /DA2/ -> /3KW/ x50; game.dat -> IN/3KG x1, /CARD.DAT -> IN/3KC x1; checksum.dat resealed; 220 literal CD paths, all on the disc
   plus: folders {'3PL': 184, '3PM': 36}; /DAT/ -> /3PL/ x184 (already); /DA2/ -> /3PM/ x36; ; checksum.dat resealed; 220 literal CD paths, all on the disc
```

Other options:

* `--game k2 --game plus`: pick or reorder entries instead of using `--preset`.
* `--title GAME=TEXT`: the menu title.
* `--text-menu`: the plain text menu.
* `--video FILE|chevrons`: a video behind the menu instead of the sunburst.
* `--no-chd`: skip the `.chd`.

## What's on the discs

| Path | Size | What | On |
|---|---|---|---|
| `PSX.EXE`, `QSY.DXD`, `SSW.BXF`, `TSV.AXG` | 1.2 MB, stored once | The SuperDisc installer with our menu, under the four boot names the boot ROMs look for | all |
| `3KV/` | 170 files, 146.6 MB | Korea2's stock CD data (`DAT/` on its own disc) | Korea2, omni |
| `3KW/` | 50 files | Korea2's 25 added songs (full + preview audio) | Korea2, omni |
| `3PL/` | 184 files, 158.0 MB | 3rdMIX PLUS's stock CD data (`DAT/` on its game disc, `3PL/` on the SuperDisc DVD; the 184 files are byte-identical) | PLUS, omni |
| `3PM/` | 36 files | PLUS's 18 added songs | PLUS, omni |
| `IN/3KG`, `IN/3KC` | 16 MB + 16 MB | Korea2's onboard flash and PC card images | Korea2, omni |
| `IN/3PG`, `IN/3PC` | 16 MB + 16 MB | PLUS's onboard flash and PC card images (same names as on the SuperDisc DVD) | PLUS, omni |

* Volume names: `DDR3K2FIX`, `DDR3PLUSFIX`, `DDR3OMNI`.
* Menu headers: "3RD KOREA2", "3RD PLUS", "3RD MIX OMNI", each followed by "INSTALLER".

Korea2 and PLUS share many byte-identical audio files (the PLUS songs added to Korea2, the Korean
songs added to PLUS). `isowrite` stores each of them once, which is why omni is much smaller than
the two single discs added together.

## How it works

### The installer

The SuperDisc's `PSX.EXE` is Konami's flash installer shell with a mix menu written over part of
it (worked out in DDRShine, `H:\Github\DDRShine\docs\superdisc.md`). Each menu entry is
`{title, onboard image, PC card image or 0}`. On START the installer:

* writes the onboard flash and the PC card;
* verifies them;
* asks you to flip DIP 4 ON, restart and hold TEST.

The graphical menu adds two entries of its own: BOOT INSTALLED (first, selected at start) and TEST MODE (last).

BOOT INSTALLED starts the game's boot shell from the flash with DIP 4 still off. The 3rd-era shell reads DIP 4
itself: off means "started from the CD", so it stopped at `ERROR 140 File not found. FILE=/cdrom/game.dat`.
`merge3.py` removes that check (`tools/lib/bootshell.py`; Korea 2 0x8030c644, PLUS 0x8030d620). It changes nothing
for a normal boot, because the BIOS only starts the flash with DIP 4 on. Discs built with `--stock` or
`--no-fixes` images still show the error.

The builder changes four things:

1. **The menu** (`installer.write_menu`, DDRShine): one entry per game.
2. **The default image** `/cdrom/IN/8G` at `0x80300454`. The installer opens it at start-up and
   stops with ERROR 113 if it's missing, so it now names our first entry's image.
3. **The graphical menu** (DDRShine's `fancymenu`), unless `--text-menu` is given.
4. **An empty `CARD.DAT` in the root**, only when an entry has no card image. Without it the
   installer stops at ERROR 151. Korea2 and PLUS both have card images, so these discs don't
   need it.

### Where the games look for their CD files

The 3rd-era games read the CD **by ISO 9660 path**, not by sector. Each program has one string
per file, in its audio table:

| Game | Strings | Folders |
|---|---|---|
| 3rdMIX Ver.KOREA2, merged | `/DAT/D0000.DAT` ... `/DAT/D0169.DAT` (stock), `/DA2/D0170.DAT` ... `/DA2/D0219.DAT` (added) | `3KV`, `3KW` |
| 3rdMIX PLUS (DVD image), merged | `/3PL/D0000.DAT` ... `/3PL/D0183.DAT`, `/DA2/D0184.DAT` ... `/DA2/D0219.DAT` | `3PL`, `3PM` |

So the files can sit anywhere on the disc. The game finds them as long as the folder and names
match. (The flash file table inside the images is a separate thing: that's the flash, not the CD.)

Both games use the same file names (`D0000.DAT` ...) with different contents, so each game gets its
own folders. `cdpaths.rename_folder` rewrites the folder strings in the onboard image:

* `/DAT/` → `/3KV/` (Korea2);
* `/DA2/` → `/3KW/` (Korea2) or `/3PM/` (PLUS).

Each new name has the same length as the old one, so nothing else moves. The SuperDisc DVD does
exactly this for Korea2: our stock Korea2 image with `/3KV/` and the two image names below is
**byte-identical to the DVD's `IN/3KG`** (`makedisc.py selftest`).

The merge's new audio goes into a second folder for each game, not into the stock one. Korea 2's CD
directory reader reads only 4 sectors of a folder, and its 3KV folder already fills them
([merge-plan.md](merge-plan.md)). makedisc's `--cd-extra GAME=DIR` adds the folder;
`build3rdfix.py` passes `Source/out/<game>/DA2` when it exists.

Two more strings in the onboard image name the images, as on the DVD:

* the boot shell's `/cdrom/game.dat` (its CD-to-flash install path) becomes `/cdrom/IN/3KG`;
* the program's `/CARD.DAT` (test menu: rewrite the card from CD) becomes `/IN/3KC`.

After the folder patch, the builder lists every literal `DIR/FILE.EXT` path in the program and
**stops if any is missing from the disc**. That catches a merged program whose new song files
weren't supplied.

Flash checksums: `checksum.dat` sits at `0xFE0000` in `GAME.DAT`.

* Korea2's boot shell (BOOT VER1.3) doesn't check it. PLUS's does.
* After patching, the builder reseals every image that has a valid `checksum.dat`, the same way
  as for 5thMIX.
* Both games pass the boot's flash check in MAME.

### 3rdMIX PLUS

The stand-alone PLUS image needs PLUS's own security cassette. The
SuperDisc DVD's PLUS image boots: `IN/3PG` + `IN/3PC`, BOOT VER1.7, a different shell build. So
the `plus` entry starts from one of these:

* `Source/work/3rdplus_G.bin` / `_C.bin` (stock);
* `Source/out/plus_dvd/`: all songs and the fixes, from `tools/merge3.py plus`.

That image already reads `/3PL/` and already has the names `/cdrom/IN/3PG` and `IN/3PC`, so the
builder only checks them (`/DAT/ -> /3PL/ ... (already)`). The `3PL/` folder is copied from the
PLUS game disc's `DAT/`.

### DDR USA (on hold)

DDR USA's boot program checks for DDR USA's own security cassette and will not start the game
without it. The SuperDisc setup has no such cassette, so USA is left out of the disc set. Where
that work stopped: [boot-usa.md](boot-usa.md).

## Size budget

Sectors are 2048 bytes.

| Media | Sectors | Size |
|---|---|---|
| CD-R 74 min | 333,000 | 682 MB |
| CD-R 80 min (sold as "700 MB") | 360,000 | 737 MB |
| CD-R 90 min (sold as "800 MB") | 405,000 | 829 MB |
| CD-R 99 min (sold as "870 MB") | 445,500 | 912 MB |
| DVD-R | 2,295,104 | 4.7 GB |

| Disc | Built | Fits |
|---|---|---|
| `DDR3rdKorea2Fix` (all songs) | 225.6 MB | every CD-R |
| `DDR3rdPlusFix` (all songs) | 225.6 MB | every CD-R |
| `DDR3rdMixOmni` (both, all songs) | 374.1 MB | every CD-R; about 305 MB spare on a 74-minute disc |

Each image is 16.8 MB, and each game carries two. The added audio is about 1.7 MB per song: two
`D####.DAT` files, the full song and the preview.

## Patched games plug in here

`build3rdfix.py` passes `Source/out/<game>/` for each game (`plus` uses `Source/out/plus_dvd/`).
These are the options, per game (`k2` or `plus`); any of them can be given:

| Flag | What |
|---|---|
| `--onboard GAME=FILE` | A patched 16 MB onboard flash image (GAME.DAT). The folder rename and image names are applied on top. An image that already says `/3KV/` (or `/3PL/`) is accepted as is |
| `--card GAME=FILE` or `none` | The PC card image |
| `--cd-extra GAME=DIR` | A second CD folder of **new** files, read by the program as `/DA2/` and renamed on the disc (k2 → `3KW`, plus → `3PM`). This is how the merged songs go on |
| `--cd GAME=DIR` | A folder of CD files that **replaces** the game's stock folder |
| `--cd-add GAME=DIR` | Files **added to** (or replacing files in) the stock folder. Watch Korea2's 4-sector folder limit |
| `--folder GAME=NAME` | Another 3-letter disc folder |
| `--title GAME=TEXT` | Menu title |

The program must name every file on the disc and every file it names must be there; the build stops
and lists any mismatch.

## Burn and install on a cabinet

You need:

* a System 573 with the digital I/O board;
* a CD drive;
* a 32 MB PC card in slot 2 (both games write to it).

No cassette is needed. The SuperDisc installer doesn't check for one, and Korea2 and the DVD's
PLUS image boot without one.

1. Burn the `.iso` to a CD-R as plain data (ISO 9660, Mode 1, one session), slowly.
2. Set **DIP switch 4 OFF**, insert the disc and power on. The menu opens on BOOT INSTALLED,
   then shows the disc's games (one on the single-game discs, two on the omni disc) and TEST MODE.
3. Pick a game with the 1P left/right buttons and press **1P START**, then 1P START again on
   "INSTALL MIX?". Each chip shows OK, then INSTALLATION COMPLETE.
4. Flip **DIP switch 4 ON**, restart, and **hold TEST while it boots** (Korea2 shows "RTC DATA
   INITIALIZE. PLEASE RELEASE TEST BUTTON").
5. Leave the disc in. The game loads its songs from its folders ("NOW LOADING...").

After that first boot you can set DIP 4 back to OFF and leave it there: the disc's menu comes up at power-on, and 1P START on
**BOOT INSTALLED** starts the installed game. **TEST MODE** checks the cabinet's sound, pads and lamps
([k573tools' README](../lib/k573tools/README.md#test-mode)).

To switch games on the omni disc, set DIP 4 OFF and install the other entry. After a game is
installed, either its single-game disc or the omni disc works as its song disc, because each game
reads only its own folders.

## What was checked in MAME

Setup:

* DDRShine's `ddrshine` machine: 573, digital I/O, 32 MB card in slot 2, no cassette.
* Fresh flash for each install.
* Tools: `tools/mame3.py install` and `run`, with `tools/mame/lua/seq.lua` sequences
  ([testing.md](testing.md)).
* The graphical menu's "INSTALL MIX?" confirm screen needs `DDRS_CONFIRM=1` (set it in the
  environment for `mame3.py install`; `tools/disc/mametest.py` sets it itself).

Screenshots (git-ignored): `Source/review/3rd_allsongs/`; for the 60 s timer builds,
`Source/review/wheel-timer-60/`; for the 106-song build, `Source/review/euromix/`.

| Disc, entry | Install | Boot | Seen |
|---|---|---|---|
| `DDR3rdKorea2Fix` (all songs) | all chips OK | BOOT CHECK, NOW LOADING | S.S.R. by default with VIVID; every added song on the wheel, AMD remixes listed; La Senorita Virtual, XANADU, TUBTHUMPING (2ndMIX mode) and SHOCK play |
| `DDR3rdPlusFix` (all songs; disc image flashed into a PLUS install) | (`flashnv.py`) | BOOT CHECK, NOW LOADING | the nine Korea 2 songs and AMD remixes on the wheel; SHOCK, ROSE, STRICTLY BUSINESS (2ndMIX mode), BUMBLE BEE and LUV TO ME (AMD MIX) play |
| `DDR3rdMixOmni`, entry 0 (Korea2) | all chips OK | as above | XANADU plays |
| `DDR3rdMixOmni`, entry 1 (PLUS) | all chips OK | as above | SHOCK plays |
| `DDR3rdKorea2Fix`, 60 s timer build (fresh install) | all chips OK | as above | SSR title, play-style pop-up, VIVID; Select Music shows 60 and times out 62.2 s after it opens, then SHOCK plays; LOVE THIS FEELIN', XANADU and all four AMD remixes on the wheel |
| `DDR3rdPlusFix`, 60 s timer build (fresh install) | all chips OK | as above | Select Music shows 60, times out at 62.2 s, BUMBLE BEE plays |
| `DDR3rdMixOmni` entry 1 (PLUS), 60 s timer build | all chips OK | as above | Select Music shows 60 |
| `DDR3rdMixOmni`, entry 0 (Korea2), 106-song build (fresh install) | all chips OK | as above | whole S.S.R. wheel walked (72 songs), ring jackets right; all 8 EuroMIX songs start; I Will Survive played to the end; XANADU plays |
| `DDR3rdMixOmni`, entry 1 (PLUS), 106-song build (fresh install) | all chips OK | as above | whole opening wheel walked (38 songs), ring jackets right; all 8 EuroMIX songs start; I Will Survive cleared; SHOCK plays |
| `DDR3rdMixOmni`, both entries, one alphabetical wheel (fresh install) | all chips OK | as above | open on OH NICK PLEASE NOT SO QUICK; attract demos run; the wheel walks and song starts were on the same images written over an earlier install |
| All three discs, all four entries, k573tools `cad3f52` menu and the BOOT INSTALLED change (fresh installs, 2026-12-30) | all chips OK | as above | PARANOiA plays after a normal boot on both games; BOOT INSTALLED (DIP 4 off) reaches the title and attract loop on both |

For the 106-song build, some of the song starts were on the same images written over an earlier install.
The two single-game discs of that build weren't installed. In the 2026-12-30 build they were, and the flash and PC
card come out identical to omni's.

Earlier stock-song builds also showed the play-style pop-up with nothing held, on both games.

## Tools

| File | What |
|---|---|
| `tools/disc/build3rdfix.py` | Builds the three discs |
| `tools/disc/makedisc.py` | The game catalogue, presets and `selftest`; it runs the shared builder `lib/k573tools/k573/discbuild.py` (overrides, folder and image-name patches, literal-path check, checksum handling, ISO + CHD + JSON, `size`, `selftest` |
| `lib/k573tools/k573/cdpaths.py` | `rename_folder`, `name_images`, `literal_paths`, `onboard_sealed`, `reseal_onboard` |
| `tools/disc/mametest.py` (runs `lib/k573tools/k573/disctest.py`), `lib/k573tools/mame/lua/install.lua`, `boot.lua` | MAME install + boot test with a timed input sequence |
| `lib/k573tools/k573/installer.py`, `fancymenu.py`, `mdecvid.py`, `fancymenu/`, `fonts/`, `iso9660.py`, `isowrite.py`, `checksum.py` | The shared library (`lib/k573tools`, a git submodule also used by DDRShine and DDR5thMixFix). `isowrite.write(dedup=True)` stores identical files once; `fancymenu.set_header` names the disc |

The builder and its helpers live in the shared library `lib/k573tools` (`git submodule update --init`
after cloning); the games, presets and patches for the 3rd discs live here.

## Open questions

- **Real hardware:** tested on a real machine with no issues found. The 2026-12-30 build (BOOT INSTALLED) has only
  run in MAME. `--text-menu` is the fallback if the graphical menu gives trouble.
- **Cassettes on a real cabinet:** Korea2 and the DVD's PLUS image boot without one in MAME. A
  real cabinet with some other cassette fitted hasn't been tried.
