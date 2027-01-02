# Architecture

How the tools fit together, what each module does, and the data formats they read and write.
For the reasons behind each program change see [merge-plan.md](merge-plan.md) and the `fix-*.md`
docs; for the commands see [getting-started.md](getting-started.md).

Contents:

- [The pipeline](#the-pipeline)
- [Modules](#modules)
- [Data formats](#data-formats): [the flash filesystem](#the-flash-filesystem),
  [checksum.dat](#checksumdat), [the game program](#the-game-program),
  [music database records](#music-database-records), [the audio table](#the-audio-table),
  [CD folders](#cd-folders), [the installer menu](#the-installer-menu),
  [the disc layout](#the-disc-layout)
- [Design rules](#design-rules)

## The pipeline

```
 your discs, under Source/ (git-ignored)
   3rdMIX (Asia), Ver.KOREA, Ver.KOREA2, PLUS, USA: *_IN.ISO / *_GM.ISO / DDR3RDKV2.ISO
   SuperDisc DVD: PSX.EXE, IN/3PG + IN/3PC (-> Source/work/3rdplus_G.bin, _C.bin)
        |
        v
 tools/versions.py          opens each disc: GAME.DAT, CARD.DAT, flash file table, program, mdb
        |                   (lib/k573tools/k573/iso9660.py, ddrfs.py, konami_lz.py)
        v
 tools/merge3.py k2|plus    adds the missing songs: flash files, mdb records, audio table,
        |                   program relocation (tools/lib/audiotab.py, reloc.py, flashw.py, mips.py)
        |                   -> Source/out/<k2|plus_dvd>/GAME.DAT.merged, CARD.DAT.merged, DAT/, merge.txt
        v
 tools/fix3.py (apply)      S.S.R., play-style pop-up, VIVID, AMD remixes, 60 s timer;
        |                   reseals checksum.dat (tools/lib/reseal.py, checksum.py)
        |                   -> Source/out/<...>/GAME.DAT, CARD.DAT, patches.txt
        v
 tools/disc/build3rdfix.py  one makedisc.py run per disc (k2, plus, omni)
 tools/disc/makedisc.py     folder renames + image names (cdpaths.py), reseal, literal-path check,
        |                   installer menu (installer.py, fancymenu.py, mdecvid.py),
        |                   ISO with identical files stored once (isowrite.py), CHD (chdman)
        |                   -> Source/out/discs/<name>/<name>.iso, .cue, .chd, .json
        v
 tools/mame3.py install/run MAME tests on the ddrshine machine (lib/k573tools/mame/lua/install.lua, seq.lua)
 tools/flashnv.py           quick-flash an image into an installed nvram (skips the install)
 tools/sheet.py             contact sheets of the snapshots
        |
        v
 burn the .iso, install on the cabinet (docs/installer.md)
```

`merge3.py` calls `fix3.apply()` itself, so in practice the build is two commands per game plus one
for the discs. `fix3.py` also runs on its own against any of the five stock images (`apply
--version`), which is how the fixes were first tested.

Side tools: `tools/songmatrix.py` (the cross-version song matrix in [versions.md](versions.md)),
`tools/testdisc.py` (small text-menu test discs straight from the DVD), `tools/disc/mametest.py`
(install + boot in one go), `tools/lib/stores.py` and `tools/lib/mips.py` (research helpers).

## Modules

### Top-level tools (`tools/`)

| Module | Does | Reads | Writes |
|---|---|---|---|
| `versions.py` | Knows where each of the six discs lives; `Version(id)` opens one (images, flash table, program, mdb records); `dvd_plus_game()` gets the DVD's PLUS image; `rec_fields()` decodes a record | `Source/*/*.ISO`, `Source/work/3rdplus_G.bin` | `Source/work/<id>_prog.exe` (`extract`) |
| `merge3.py` | The all-songs merge (`build`), then the fixes. `PLAN` lists the songs and donors | 3rdMIX, Korea 2, PLUS and EuroMIX discs, the DVD PLUS images | `Source/out/k2/`, `Source/out/plus_dvd/` |
| `fix3.py` | The five fixes: finds each fix's sites by pattern (`sites`), checks the old words, patches, reseals (`apply`) | a version's images (or `--base-g/--base-c`) | `GAME.DAT`, `CARD.DAT`, `patches.txt` |
| `songmatrix.py` | Which song is on which disc, in which mode | all six discs | `Source/out/songmatrix.csv` (or Markdown on stdout) |
| `testdisc.py` | A text-menu test disc from the DVD's files and any images | the DVD image | ISO, CHD, JSON, `<out>_images/` |
| `mame3.py` | MAME install of a menu entry, and runs of sequence files | a disc's CHD + JSON | `Source/runs/<out>/` |
| `flashnv.py` | Writes an onboard image into a copy of an installed nvram | an install run, an image | a new run folder |
| `sheet.py` | Contact sheet of a folder of snapshots | PNGs | one PNG |

### Libraries (`tools/lib/`)

| Module | Does | Origin |
|---|---|---|
| `ddrfs.py` | Flash filesystem reader: `khash` (file-name hash), `FlashFS` (table, raw and decoded reads) | DDRShine |
| `flashw.py` | Flash filesystem writer: `FlashWriter.put` (first-fit placement), `write_table` | this repo |
| `konami_lz.py` | Konami LZ decompress/compress | DDRShine |
| `checksum.py` | `checksum.dat`: block sums, verify, regenerate | DDRShine, card count 0 = no card |
| `reseal.py` | Reseals a 3rd-era image using the spare bytes at 0xFE3C00 | this repo |
| `audiotab.py` | Finds a program's CD audio table and path strings | this repo |
| `fastcd.py` | One audio folder in wheel order, and 8x on Korea 2 | this repo |
| `mips.py` | `Prog` (a PS-X EXE: words, address/offset maths, `refs`, `calls`, `func_start`), disassembly via capstone, `find_gp` | this repo |
| `cmschart.py` | Splits a chart file (`.cms`) into its charts and drops EuroMIX's beginner chart; run it for a self-test | this repo |
| `ringcd.py` | The mini jackets on the Select Music ring (`data/tim/allcd/`): read, write, add a sheet, raise the program's sheet count | this repo |
| `bootshell.py` | Stops the boot shell checking DIP switch 4, so the menu's BOOT INSTALLED works | this repo |
| `onewheel.py` | Puts every song in the main mode and retires 2ndMIX mode (its title code, Korea 2's title prompt) | this repo |
| `wheelorder.py` | The alphabetical Select Music wheel: a new sort slot for every song; run it for a self-test | this repo |
| `reloc.py` | Repoints every lui/low-half pair that addresses a moved block | this repo |
| `portmatch.py` | Matches code around an address in one program to another (masked compare) | this repo |
| `retarget.py` | Renames a stock image's `/cdrom/game.dat` and `/CARD.DAT` for `testdisc.py` | this repo |
| `stores.py` | Lists the constants the code stores at each fixed address (finding scene/mode variables) | this repo |
| `iso9660.py`, `isowrite.py` | ISO 9660 reader and writer | DDRShine |
| `installer.py` | Rewrites the SuperDisc installer's menu table | DDRShine |
| `k573mp3.py` | The digital I/O board's MP3 cipher (not used by the build: audio files are copied as they are) | DDRShine (ported from MAME) |

### The disc builder (`tools/disc/`)

| Module | Does |
|---|---|
| `build3rdfix.py` | Builds the three discs: one `makedisc.py build` per disc with the right overrides, then a `.cue` |
| `makedisc.py` | The disc builder: `GAMES` (where each game's images and folders come from), `PRESETS` (disc contents, volume name, menu header), `plan` (patches and file list), `build` (ISO, CHD, JSON), `size`, `selftest` |
| `cdpaths.py` | `rename_folder`, `name_images`, `literal_paths`, and the onboard-only reseal (`reseal_onboard`) |
| `installer.py`, `iso9660.py`, `isowrite.py`, `checksum.py` | Copies of the DDRShine modules (the 5thMIX repo has its own copies). `isowrite.py` here stores identical files once |
| `fancymenu.py`, `fancymenu/menu.c`, `menu.ld`, `menu.bin` | The graphical installer menu (a small MIPS program, prebuilt as `menu.bin`; `fancymenu.py compile` rebuilds it with `mipsel-none-elf-gcc`) |
| `mdecvid.py` | The menu's background video, as MDEC data |
| `fonts/` | Press Start 2P (SIL Open Font License, `OFL.txt`) for the menu text |
| `mametest.py`, `lua/install.lua`, `lua/boot.lua` | Install + boot test in one command |

### MAME scripts (`tools/mame/lua/`)

| Script | Does |
|---|---|
| `install.lua` | Drives the SuperDisc installer: menu-right presses, Start (twice with `DDRS_CONFIRM=1`), snapshots, stop at 900 s |
| `seq.lua` | Boots from flash (DIP 4 on) and plays a sequence file: presses, snapshots, RAM dumps, pokes, watches, write taps, debugger watchpoints and breakpoints ([testing.md](testing.md#sequence-files)) |

## Data formats

All offsets are in the 16 MB onboard image (`GAME.DAT`, `IN/3KG`, `IN/3PG`) unless stated. No
Konami data is reproduced here, only the layout.

### The flash filesystem

| Offset | What |
|---|---|
| 0x000000 | Boot header; the flash boot shell (a PS-X EXE whose header is at 0x24, loaded at 0x80300000). Its loader (from 0x800) opens `/cdrom/game.dat` when the shell installs from CD |
| sectors | Files, in 0x800-byte sectors, placed anywhere below 0xFE0000 |
| 0xFE0000 | `checksum.dat` (8 KB) |
| 0xFE3C00-0xFE4000 | 0xff padding, free on all six discs: `reseal.py` balances the last block's sum here |
| 0xFE4000 | The file table |

The file table is a run of 16-byte entries, sorted by hash and ended by an all-zero entry:

| Bytes | Field |
|---|---|
| 0-3 | hash of the file name (`ddrfs.khash`: a CRC-style hash, polynomial 0x04C11DB7, over the low 6 bits of each character) |
| 4-5 | first sector (×0x800) |
| 6-7 | device: 0 onboard, 1 PC card (`CARD.DAT`) |
| 8-11 | flags: low byte 0 = stored, 1 = Konami LZ; higher bits = encrypted (not seen on the 3rd-era discs) |
| 12-15 | size in bytes |

At boot the game program copies the table into RAM, 8 sectors (0x400 entries). The merged images
have 1079 (Korea 2) and 1075 (PLUS) files, so `merge3.py` moves that copy to 0x803b0000 and makes it
16 sectors / 0x800 entries. `flashw.py` refuses more than 0x7ff files.

`flashw.FlashWriter` keeps a sector map of what the table points at. A file that grows moves to the
lowest free run; its old sectors are marked free but not cleared. That's why a merged image still
holds a stale copy of the old program and why `makedisc.py` counts every folder string twice
(`/DAT/ -> /3KV/ x340` on a merge with fewer songs; now the new files happen to cover the stale copy, so x170): it rewrites both copies, and only the one the table points at is read.

### checksum.dat

The "C1" file at 0xFE0000 ([lib/k573tools/k573/checksum.py](../lib/k573tools/k573/checksum.py)):

- a 16-byte header: "C1", the onboard block count (0x80) and the card block count (0xe0; 0 on DDR
  USA, which has no card);
- 4 bytes per 128 KB block from 0x10: the 16-bit sum of the block's even bytes and of its odd bytes
  (end-around carry; block 0 skips its first 0x20 bytes). Onboard blocks 0-0x7f, card blocks
  0x400-0x4df;
- the file checks itself: its even bytes and its odd bytes must each fold to 1. Spare bytes at
  0x1C00-0x2000 of the file balance that.

Who checks it at boot ([versions.md](versions.md#flash-checksum)): 3rdMIX (Asia) and Ver.KOREA
(ERROR 147), PLUS and USA (ERROR 177). Korea 2's boot shell doesn't. Every image these tools write
is resealed anyway: `fix3.apply` uses `reseal.py` (onboard and card), and `makedisc.py` uses
`cdpaths.reseal_onboard` after its own byte changes.

### The game program

A PS-X EXE stored raw (flags 0) on the onboard flash, loaded at 0x80010000:

| Header offset | Field |
|---|---|
| 0x00 | "PS-X EXE" |
| 0x10 | initial pc (entry point; Korea 2 0x80017b14, PLUS 0x80017b58) |
| 0x18 | load address (0x80010000) |
| 0x1c | text size |
| 0x800 | the code and data, loaded at the load address |

The merged program is 4 KB longer: `merge3.add_entry_stub` appends the audio table, the new path
strings and a copy loop, and points the entry at the loop.

```
 stub (Korea 2 at 0x800d4bb0):
   t0 = blob start, t1 = 0x8000ac00 (low RAM), t2 = blob end
 loop:
   lw t3,0(t0); addiu t0,t0,4; sw t3,0(t1); sltu at,t0,t2
   bne at,zero,loop; addiu t1,t1,4 (delay slot)
   j <original entry>; nop
```

The copy has to happen before the original entry runs, because crt0 clears BSS from the end of the
program's data, and anything appended to the program lies in that range. Low RAM
(0x8000ac00-0x8000e000, below the program) is never touched by the game: it reads zero in every
RAM dump taken.

### Music database records

`data/mdb/aa_mdb.bin` (Korea 2) or `ja_mdb.bin` (3rdMIX, PLUS), `ua_mdb.bin` (USA), `ea_mdb.bin` (EuroMIX).
56-byte records, ended by a record whose first byte is 0. The program reads them into a buffer
(Korea 2 0x1500 bytes = 96 records; PLUS 0x1c00) and counts them in a loop with a `slti` limit;
the merge moves the buffer to 0x803b8000 (0x1a00 bytes) and sets the limit to 0x75.

| Offset | Field |
|---|---|
| 0-4 | song code, 4 or 5 ASCII characters (`xana`, `bril2`) |
| 6 | song number (indexes the score table and the program's per-song tables) |
| 7 | group (PLUS's own Korean songs: 251) |
| 9 | song number again |
| 10 | audio number of the full song (index into the audio table) |
| 11 | audio number of the preview |
| 12-15 | flags (u32): 0x1 2ndMIX mode, 0x2 3rdMIX mode, 0x4 S.S.R. mode (PLUS: its third song set), 0x8 stage condition, 0x10/0x20/0x40/0x80 character pair locks (the AMD remixes), 0x400 removed, 0x1000 hidden |
| 16 | single ratings: BASIC (low nibble), ANOTHER (high) |
| 17 | double ratings, the same way |
| 18 | MANIAC: single (low), double (high) |
| 20 | sort slot within the mode's wheel (signed): it opens on the lowest, and ► goes to the highest and counts down |
| 21 | a per-build marker on the Korean songs (cleared for added songs) |
| 24-55 | title, NUL-padded |

Each song also has six flash files, `data/mdb/<code>/<code>` + `.cms` (charts), `.lmp`, `.per`,
`_cd.cmt`, `_ta.cmt`, `_bk.cmt` (pictures), copied raw with their flags.

The score table is indexed by song number and has 80 slots on Korea 2; most added songs' numbers
(85-107 on Korea 2, 95-107 on PLUS) lie past it, and the bounds check skips saving their scores. The
exceptions are the EuroMIX songs on free low numbers (73 and 75 on Korea 2; 35, 36, 49 and 53 on PLUS)
and STRICTLY BUSINESS, which keeps PLUS's number 18. PLUS's score table wasn't measured.

### Charts (`.cms`)

Decompressed, a `.cms` is a run of chunks `{u32 size, data}` ended by a zero word: the tempo map, then
one chart each. A chart's second word is its type: low byte 0 single, 1 couple, 2 double; high byte 0
BASIC, 1 ANOTHER, 2 MANIAC, 4 beginner. Steps follow as `{u32 tick, u32 arrows}`, one nibble per
arrow (left, down, up, right). Only DDR USA and EuroMIX have the beginner chart (0x0400). Without it, 19
of the 26 EuroMIX chart files that PLUS also has are byte-identical to PLUS's; the other 7 have
different charts on the two discs. The same goes for USA: 15 of its 26 match PLUS's.

### The ring's mini jackets

`data/tim/allcd/alcda0.cmt`... (Korean builds, EuroMIX) or `allcd0.cmt`... (3rdMIX, PLUS): 16-bit TIMs of
128 x 256 holding 18 discs of 42 x 42, three across. Song number N is cell N % 18 of sheet N // 18.
Stock Korea 2 has 5 sheets (numbers up to 89), PLUS 6 (up to 107); a number past the last sheet draws
whatever is in video memory. The merge copies each added song's disc from its donor, gives Korea 2 a
sixth sheet and keeps every song number at 107 or below.

### The audio table

One 16-byte path string per CD audio file (`/DAT/D0000.DAT`, NUL-padded) and a table of 12-byte
entries `{u32 path pointer, u32 key, u32 key2}`, indexed by the audio numbers in the records. The
keys decrypt the file on the digital I/O board. Next to it, in BSS, a 16-byte state per entry. The
audio code checks indexes against the count (`slti`/`sltiu` with `count` and `count + 1`; six
sites on both games).

| | Korea 2 stock | PLUS (DVD) stock | both, merged |
|---|---|---|---|
| entries | 170 at 0x800bfd20 | 184 at 0x800c013c | 220 at 0x8000ac00 |
| path strings | 0x80016330-0x80016dd0 | 0x8001632c-0x80016eac | stock ones stay; new ones at 0x8000b650 |
| state array | 0x8014a040 (0xaa0 B) | 0x80150410 (0xb80 B) | 0x8000ba00 / 0x8000b900 (0xdc0 B) |
| count limits | 0xaa, 0xab | 0xb8, 0xb9 | 0xdc, 0xdd |

### CD folders

The 3rd-era programs open each audio file by its ISO 9660 path, through the path strings above, so
a file only has to be on the disc under the right folder and name. Folder names are 3 characters,
and the tools only ever replace one with another of the same length.

| Game | Program reads | On our discs |
|---|---|---|
| Korea 2 | `/DAT/0.0`-`/DAT/6.3` | `3KV/` (220 files) |
| PLUS (DVD image) | `/3PL/0.0`-`/3PL/6.3` | `3PL/` (220 files) |

A stock game names the files `D0000.DAT`, `D0001.DAT`, ... The merged ones have short names, for speed
(`lib/fastcd.py`):

- **One folder.** The games keep the listing of one folder at a time. When the next file was in another
  folder, Korea 2 read that listing from the start of the disc, and PLUS identified the drive, mounted
  the disc and set its speed again. The first merged builds had a second folder for the added songs, so this
  happened all over the alphabetical wheel.
- **3-character names.** Korea 2 reads at most 4 sectors of a folder. An entry takes 33 bytes plus the name,
  so 4 sectors hold about 190 names like `D0000.DAT`, or 223 of 3 characters. PLUS reads 8 sectors.
- **Wheel order.** Names count up in base 36: the 106 previews as the wheel shows them going right, the
  106 songs in the same order, then the 8 other files. `makedisc.py` lays the files out by name for both
  games together, so on the omni disc too the next preview is at most one file away.
- **8x.** At start-up the game sends the drive SET CD SPEED: 0x161 KB/s (2x) on Korea 2, 0x584 (8x) on PLUS.
  The merge gives Korea 2 PLUS's value.

`merge.txt` lists which number got which name.

`makedisc.py` then lists every literal `DIR/FILE.EXT` path in the program (`cdpaths.literal_paths`)
and stops if one isn't on the disc.

### The installer menu

`PSX.EXE` from the SuperDisc DVD is Konami's flash installer with a mix menu written over it
(reverse-engineered in DDRShine). It loads at 0x80300000.

- The menu is a table of 12-byte entries `{title, onboard image path, card image path or 0}`.
  Paths are at most 15 characters (`/cdrom/IN/` + 5), copied into 16-byte buffers on START.
- `installer.write_menu` writes a new table and strings over the old ones and patches the table
  pointer and the entry count (at most 16 rows).
- The default image path at 0x80300454 (`/cdrom/IN/8G` on the DVD) is opened at start-up; the
  installer stops with ERROR 113 if it is missing, so `makedisc.py` points it at our first entry.
- The graphical menu (`fancymenu.py`): PSX.EXE keeps the SuperDisc's exact size and load address
  (the shape known to boot on real cabinets). The menu program and its data are `MENU.BIN` in the
  disc's root; a 456-byte stub in the EXE's dead printf jump table (0x80300a18) reads it into
  0x80220000 with the installer's own open/read and runs it, or runs the text menu if the file
  is missing or damaged. The call to the text menu (`jal` at 0x8030baec) is pointed at the stub. When the player confirms, it calls the installer's own
  entry-copy routine (0x80302010) and returns. It adds an "INSTALL MIX?" confirm screen.
- The installer is stored under the four names the 573 boot ROMs look for: `PSX.EXE`, `QSY.DXD`,
  `SSW.BXF`, `TSV.AXG` (one extent, thanks to deduplication).
- An entry with no card image makes the installer read `/cdrom/CARD.DAT` (ERROR 151 if absent), so
  `makedisc.py` adds an empty one then. Korea 2 and PLUS both have card images.

### The disc layout

`makedisc.build` writes an ISO 9660 level 1 image (`isowrite.write`), root files first, then the
audio folders, then `IN/`. Identical files are stored once (`dedup=True`): the four installer
names, and on the omni disc the songs both games carry (Korea 2's added PLUS songs, PLUS's added
Korean songs). The `.json` next to the ISO records the menu, every patch and the media it fits; the
MAME tools read it to find the menu.

| Disc | Volume | Menu header | Sectors | Bytes |
|---|---|---|---|---|
| `DDR3rdKorea2Fix` | `DDR3K2FIX` | 3RD KOREA2 / INSTALLER | 110,170 | 225,628,160 |
| `DDR3rdPlusFix` | `DDR3PLUSFIX` | 3RD PLUS / INSTALLER | 110,170 | 225,628,160 |
| `DDR3rdMixOmni` | `DDR3OMNI` | 3RD MIX OMNI / INSTALLER | 182,641 | 374,048,768 |

## Design rules

- **No Konami data in the repo.** Every game byte is read from `Source/` at run time, including the
  code the fixes are matched against (`fix3.Ref` reads Korea 2's program from your disc). The docs
  hold only addresses, constants and short instruction words.
- **Find, don't hard-code.** Every merge site is found by a code pattern, and the fixes carry Korea
  2 patterns to the other versions with masked matching. Each site's old word is checked before it
  is written; a mismatch stops the tool.
- **Log every word.** `merge.txt`, `patches.txt` and the disc `.json` list every changed word and
  string, so a build can be audited without diffing 16 MB images.
- **Reseal everything.** Any image that is changed gets a valid `checksum.dat`, whether or not that
  game checks it.
- **No security-cassette work.** Only images that boot without a cassette on the SuperDisc setup
  are used (Korea 2's own and the DVD's PLUS). DDR USA is on hold for that reason.
