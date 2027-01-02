# Troubleshooting

Every error and surprise seen while building and testing these discs, with its cause and fix. The
game's own errors come first (what you'd see on the screen), then the tools' errors, then MAME.

Contents:

- [On the 573 (or in MAME): game and installer errors](#on-the-573-or-in-mame-game-and-installer-errors)
- [Gameplay surprises](#gameplay-surprises)
- [Tool errors](#tool-errors)
- [MAME harness](#mame-harness)

## On the 573 (or in MAME): game and installer errors

### ERROR 113 (installer, at start-up)

**Cause:** the SuperDisc installer opens its default image, `/cdrom/IN/8G`, as soon as it starts
and stops if that file isn't on the disc. Our discs don't carry `IN/8G`.

**Fix:** none needed for discs from `makedisc.py`: it rewrites the default path (at 0x80300454 in
`PSX.EXE`) to the first menu entry's image. You'd only see this with a hand-made disc that uses the
SuperDisc's `PSX.EXE` unchanged. ([installer.md](installer.md#the-installer))

### ERROR 118 "Config file error FILE=/iffs/s573/config.dat"

**Cause:** a stock flash image put on a SuperDisc-style disc without renaming its boot path. The
image's loader opens `/cdrom/game.dat`; when that isn't on the disc it falls back to the config
file and stops.

**Fix:** let the tools rename it. `makedisc.py` (via `cdpaths.name_images`) and `testdisc.py` (via
`tools/lib/retarget.py`) rewrite `/cdrom/game.dat` to the image's own `IN/...` path and `/CARD.DAT`
to the card image's path. ([versions.md](versions.md#how-the-stock-images-boot))

### ERROR 120 "Cassette is not installed"

**Cause:** the stand-alone 3rdMIX (Asia), Ver.KOREA, 3rdMIX PLUS and DDR USA images need their own
security cassettes. The SuperDisc setup has none.

**Fix:** use the images that boot without one, which is what the discs do: Korea 2's own image
and the SuperDisc DVD's PLUS image (`IN/3PG`, `IN/3PC`). This project doesn't patch cassette
checks. That is why DDR USA is on hold. ([boot-usa.md](boot-usa.md))

### ERROR 140 "File not found" (`FILE=/cdrom/game.dat`) after BOOT INSTALLED

**Cause:** the installed game's boot shell reads DIP switch 4, sees it off and looks for an install image on the CD.
Images merged before 2026-12-30, stock images and `--no-fixes` ones do this.

**Fix:** turn DIP 4 on and restart; the installed game is fine. To make BOOT INSTALLED work, rebuild with the current
`merge3.py` and `build3rdfix.py`, then install again. ([installer.md](installer.md#the-installer))

### ERROR 147 / ERROR 177 "Checksum error" (lists flash chips, e.g. 31M and 27M)

**Cause:** the flash image was changed and `checksum.dat` (0xFE0000) no longer matches. 3rdMIX
(Asia) and Ver.KOREA report ERROR 147, PLUS and USA report ERROR 177. The chips listed are the ones
holding the bad blocks (in MAME: 31M and 27M, the loader and program). Korea 2's boot shell doesn't
check, so Korea 2 boots anyway.

**Fix:** reseal after every change. `fix3.py apply` and `merge3.py` reseal with
`tools/lib/reseal.py`; `makedisc.py` reseals after its own string changes; `testdisc.py` reseals
the images it rewrites. If you patch an image by hand, reseal it from Python with
`tools/lib/reseal.py`:

```
python -c "import sys; sys.path.insert(0, 'tools/lib'); from reseal import reseal; G = bytearray(open('GAME.DAT', 'rb').read()); C = open('CARD.DAT', 'rb').read(); print(reseal(G, C)[1]); open('GAME.DAT', 'wb').write(G)"
```

It prints the blocks still bad afterwards (`[]` when sealed).
([architecture.md](architecture.md#checksumdat))

### ERROR 151 "File not found" (installer)

**Cause:** a menu entry without a card image makes the installer read `/cdrom/CARD.DAT`.

**Fix:** `makedisc.py` adds an empty `CARD.DAT` in the root when any entry has no card image. Korea 2
and PLUS both have card images, so their discs don't need it.

### "FLASH ROM FILE ACCESS ERROR -1N" (at boot)

**Cause:** the game copies only 0x400 entries (8 sectors) of the flash file table into RAM at
boot. A file past that can't be found. The merged images hold 1079 (Korea 2) and 1075 (PLUS) files.

**Fix:** `merge3.py` patches the loader to copy 16 sectors / 0x800 entries into 0x803b0000
(`patch_file_table`). You'd see this only with a merged image built without that step.
([merge-plan.md](merge-plan.md#what-the-merge-changes), step 5)

### "CDROM FILE NOT FOUND -1M" (when a song loads)

Four causes are known:

1. **A CD folder too big for the directory reader.** Korea 2 reads at most 4 sectors of a folder
   (about 180 files). With all 220 audio files in one folder, the files in the 5th sector raised
   this error. **Fix:** the merge gives the files 3-character names, so up to 223 fit. Don't add
   files with long names to `3KV/` with `makedisc.py --cd-add`.
   ([merge-plan.md](merge-plan.md#what-the-merge-changes), step 6)
2. **Quick-flashing the image from `Source/out/` instead of the one on the disc.**
   `Source/out/k2/GAME.DAT` still names `/DAT/`; `makedisc.py` renames it to `/3KV/` only in the
   copy it writes to the disc. **Fix:** give `tools/flashnv.py` the disc's `IN/3KG` or
   `IN/3PG` (extract it from the ISO). ([testing.md](testing.md#quick-test-without-an-install))
3. **A game installed from a disc built before 2027-01-01, with a newer disc in the drive** (or the
   other way round). The audio files have new names. **Fix:** install again from the disc you use.
4. **Booting with the wrong disc.** A quick-flashed run still uses the CHD it was installed from
   unless told otherwise. **Fix:** pass the new disc to `mame3.py run --chd`.

On a cabinet: make sure the disc you leave in the drive is one that carries that game's folders
(its own single-game disc or the omni disc).

### "RTC DATA INITIALIZE. PLEASE RELEASE TEST BUTTON"

Not an error: it's what Korea 2 shows on the first boot after an install when TEST is held, as the
install instructions say. Release TEST and it carries on.

## Gameplay surprises

### An added song hangs on the loading screen (S.S.R. mode)

**Cause:** an early build gave TRIP MACHINE (luv mix), think ya better D and LOVE THIS FEELIN' the
flags they have on PLUS, 0x5 (2ndMIX + third mode). On Korea 2 a song picked in S.S.R. mode with
the 2ndMIX bit (0x1) set loads the 2ndMIX background set and stops.

**Fix:** in the current merge every PLUS song gets 0x6 (3rdMIX + S.S.R.) on Korea 2
(`merge3.mode_flags`). Rebuild with the current tools if you have an old image.

### Noise or yellow "sorry" discs on the Select Music ring

**Cause:** builds from before the EuroMIX songs never touched the ring's shared jacket sheets, so the
added songs drew an empty or missing cell.

**Fix:** rebuild with the current tools: every added song brings its own ring disc.
([architecture.md](architecture.md#the-rings-mini-jackets))

### The mode goes back to 3rdMIX after a game over

**Cause:** the first S.S.R. build patched four mode resets; the ranking screen after a game over and
the attract loop each had another one.

**Fix:** the `ssr` fix now patches all six ([fix-ssr-default.md](fix-ssr-default.md)).

### Most of the added songs don't save scores

Expected. Most of them have song numbers past the 80-slot score table, and the game's bounds check skips
the save. They play normally. See the [FAQ](faq.md#why-dont-the-added-songs-save-scores).

### The wheel times out at about 62 s, not 60

Expected. The game pauses the counter for 2 s whenever the wheel rests on a song you haven't
highlighted yet on this visit (the first song counts), and for up to 3 s while the wheel moves. An
idle wheel therefore times out 62.2 s after it opens. ([wheel-timer.md](wheel-timer.md))

### Old screenshots show 14 on the wheel the whole time

Expected for those runs: they pressed ► every 0.45 s, and each new song re-armed the 2 s pause.
([wheel-timer.md](wheel-timer.md))

### `--seconds 120` is refused

The on-screen counter draws two digits (seconds mod 100), so `fix3.py` accepts 1-99 only.

## Tool errors

### `UnicodeEncodeError: 'charmap' codec can't encode character '\u25c4'` from `fix3.py --help`

**Cause:** the old `fix3.py` docstring had ◄/► arrows, which a Windows console in cp1252 can't
print. **Fix:** the docstring is now plain ASCII. For any other tool, `set PYTHONIOENCODING=utf-8`
(PowerShell: `$env:PYTHONIOENCODING = "utf-8"`) works around it.

### `ModuleNotFoundError: No module named 'capstone'` (or `PIL`, `numpy`)

`pip install capstone pillow numpy`. capstone is imported by `tools/lib/mips.py`, which `fix3.py`
and `merge3.py` load; Pillow and numpy are needed for the graphical menu and contact sheets
(`build3rdfix.py --text-menu` avoids them).

### `TypeError: unsupported operand type(s) for |` at import

Python older than 3.10 (`tools/lib/retarget.py` uses `str | None`). Use Python 3.10+.

### `FileNotFoundError` / "No such file" for an `.ISO` under `Source/`

A disc isn't at the path `tools/versions.py` expects. Check the names in
[getting-started.md](getting-started.md#the-source-folder), including the space in
`DanceDanceRevolution 3rdMIX VerKorea2`. `versions.py` and `fix3.py list` open all six discs;
`merge3.py` needs 3rdMIX (Asia), Ver.KOREA2 and PLUS.

### `plus: needs the SuperDisc DVD's PLUS image (Source/work/3rdplus_G.bin)`

`merge3.py plus` found neither `Source/work/3rdplus_G.bin` nor a DVD image to read `IN/3PG` from.
Extract `IN/3PG` and `IN/3PC` to `Source/work/3rdplus_G.bin` and `3rdplus_C.bin`
([getting-started.md](getting-started.md#the-source-folder)). The card image has to be there as a
file either way.

### `k2 ssr 8001d8ac: expected 24020001, found 24020002` (from `fix3.py apply`)

The image already has that fix, or it isn't the version you named. Patch the stock image (leave
out `--base-g`) or the merge's intermediate image, not an output that's already fixed.

### `ValueError: checksum spare bytes at 0xFE3C00 are in use`

`reseal.py` balances the checksum with the 1 KB of 0xff padding at 0xFE3C00. After one reseal those
bytes are used, and a second `fix3.apply` on the same image refuses. Start from the stock or the
merged image instead. (`reseal(G, C, force=True)` reseals over them on purpose; `testdisc.py` does
that for images it knows were clean.)

### `<fix> does not apply (sites not found)`

Printed, not fatal: that fix's code isn't in that version (S.S.R. and VIVID on PLUS/USA, the
remixes on USA). `fix3.py list` shows which apply.

### `RuntimeError: lui at 8009xxxx also forms [...]` (from `merge3.py`)

`reloc.repoint` found a `lui` that addresses both the block being moved and something outside it,
so moving it would break the other use. It hasn't happened on Korea 2 or PLUS. On another version
it means the move needs a hand-written split for that site.

### `RuntimeError: audio state array not found` / `file table loader not found` / `record-count limit not found` / `music database buffer not found`

A pattern `merge3.py` relies on isn't in this program. Expected only on versions the merge wasn't
written for (DDR USA, whose engine differs: [boot-usa.md](boot-usa.md)).

### `AssertionError: low RAM layout ends at ..., past 8000e000`

Too many audio entries or records for the low-RAM area. Only possible if `PLAN` grows well beyond
the current 220 entries / 115 records.

### `no free run of N sectors left in the onboard image`

The flash is full below the checksum block. The merged images have about 2.2 MB free, so this means
much more was added than the current plan.

### `no SuperDisc PSX.EXE: set DDRFIX_SUPERDISC ...` (from `makedisc.py`)

Put `PSX.EXE` in `Source/superdisc/`, or set `DDRFIX_SUPERDISC` to the DVD image or a `PSX.EXE`.

### `k2: the program reads N files that aren't on the disc: ['3KV/0.0', ...]`

The onboard image names files the disc won't have: usually a merged image built without its
audio folder (`--cd` missing, or `Source/out/k2/DAT/` deleted). Rerun `merge3.py` or pass
`--cd k2=Source/out/k2/DAT`. `build3rdfix.py` passes it when the folder exists.

### `k2: no '/DA2/' or '/3KW/' in the onboard image`

`--cd-extra` was given for an image that has no second folder. Current builds have none.

### `unexpected default image path in PSX.EXE`

The `PSX.EXE` isn't the SuperDisc DVD's installer (or is already patched). Use the DVD's own.

### `StopIteration` from `makedisc.py selftest`

The self-test compares with the DVD's `IN/3KG`, so it needs the DVD *image*, not just `PSX.EXE`.
Set `DDRFIX_SUPERDISC` or `DDR3_DVD` to the image, or put it at `Source/clarity-with-stage2-dvd.iso`.

### `chdman.exe` not found

`makedisc.py` looks in `DDRFIX_MAME` (default `H:\Github\mame`). Set it, or build with `--no-chd`.

## MAME harness

### The install never starts (stuck on the menu or on "INSTALL MIX?")

The graphical menu asks for confirmation. `tools/mame3.py install` presses Start a second time only
with `DDRS_CONFIRM=1` in the environment. `tools/disc/mametest.py` sets it itself for graphical
menus. A text-menu disc (`testdisc.py`, `--text-menu`) doesn't need it.

### `digital-id.bin WRONG CHECKSUMS ... WARNING: the machine might not run correctly.`

Expected. DDRShine's `ddrshine` machine uses a self-made DS2401 serial ID for the digital I/O board
(MAME has no good dump of a real one to compare with). It runs correctly. The same log also shows
`hd6473644h.18e NOT FOUND (NO GOOD DUMP KNOWN)` and `-video none doesn't make much sense without
-seconds_to_run`; neither stops the run.

### Debugger watchpoints log nothing

`wp`, `rp`, `bp` and `bps` need `mame3.py run --debug`. The hits go to `<run>/error.log`, not
`mame.log`.

### A quick-flashed run behaves like the old build

`flashnv.py` writes only the onboard image; the run boots the CHD named in `install.json` unless you
give `--chd`. See "CDROM FILE NOT FOUND -1M" above for the related image mix-up.

### The run times out

`DDR3_MAME_TIMEOUT` (default 3600 s of real time) caps each MAME process. Raise it for long
sequences on a slow machine.
