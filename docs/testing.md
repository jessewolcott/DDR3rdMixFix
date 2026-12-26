# Testing in MAME

The harness uses the `ddrshine` machine (`H:\Github\mame\ksys573.exe`, set `DDR3_MAME` to
change) and the SuperDisc installer from the DVD image (`Source/clarity-with-stage2-dvd.iso`, or
DDRShine's copy; set `DDR3_DVD`).

1. **Test disc**: the installer, a text menu and the images to test.

   ```
   python tools/testdisc.py --out Source/discs/k2fix/k2fix.iso \
       --entry "KOREA2 FIX" Source/out/k2/GAME.DAT Source/out/k2/CARD.DAT \
       --folder "Source/DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO:DAT"
   ```

   Image files are copied to `<out>_images/` with their boot names changed to the entry's
   `IN/X<n>G` / `IN/X<n>C` and the checksum resealed. `--folder ISO:DIR` copies the audio folder
   from a stand-alone game disc; they are all called `DAT`, so one version per test disc.

2. **Install** a menu entry into fresh flash (about 15 minutes of emulation, runs unthrottled).
   Discs with the graphical menu ask "INSTALL MIX?": set `DDRS_CONFIRM=1` so the script
   presses Start a second time, or the install never starts:

   ```
   python tools/mame3.py install --chd Source/discs/k2fix/k2fix.chd --entry 0 --out Source/runs/k2fix
   ```

3. **Run** a sequence on a copy of that flash:

   ```
   python tools/mame3.py run --out Source/runs/k2fix --seq Source/seq/play_fix.txt --name play [--debug]
   ```

   Snapshots go to `Source/runs/k2fix/play/snap`, the log to `mame.log` (and `error.log` with
   `--debug`). `python tools/sheet.py DIR/snap DIR/sheet.png 6` makes a contact sheet.

## Sequence files (`tools/mame/lua/seq.lua`)

One action per line, `<seconds> <action>`:

* `press <keys> [dur]`, `hold`, `release`: keys `L D U R S` are P1 pad and Start, lowercase P2,
  `B` / `X` the P1 ◄ / ► menu buttons, `A` button 1, `C` coin.
* `snap`, `dump <name>` (4 MB of RAM), `poke <addr> <8|16|32> <val>`, `exit`.
* `wp|rp <addr> [len]`, `bp <addr>` (needs `--debug`): logs `ddr3 wp pc=... addr=... data=...`.
* `bps <addr> [reg]` (needs `--debug`): breakpoint that logs 32 bytes at the address in `reg`
  (default `a0`), e.g. the path given to the CD file search. Output in `<run>/error.log`.
* Directives: `every <s>` (snapshot every s seconds), `watch <addr> <8|16|32> [name]` (log changes),
  `pokeall <addr> <8|16|32> <val>`.

Korea 2 timings with the harness: title ~112 s (first Start), mode codes on the title between the
two Starts, select music ~123 s, gameplay ~139 s.

Useful Korea 2 addresses: scene 0x800d5ab0 (u16), mode 0x800d5abc, P1 state 0x800d5acc,
P1 options 0x800d5afc, chosen character pair 0x800d5abd.

## Quick test without an install

`tools/flashnv.py` writes a flash image straight into a copy of an installed run's nvram (seconds
instead of a 15-minute install):

```
python tools/flashnv.py --from Source/runs/plusdvd --out Source/runs/plusm_nv --g Source/work/plusm_3PG.bin
python tools/mame3.py run --out Source/runs/plusm_nv --chd Source/out/discs/DDR3rdPlusFix/DDR3rdPlusFix.chd --seq Source/seq/wheel_all.txt --name wheel
```

Give it the image **from the built disc** (`IN/3KG`, `IN/3PG`): makedisc renames the folders in it
(`/DA2/` → `3KW`/`3PM`). The image in `Source/out/` still says `/DA2/`, and the game then stops at
"CDROM FILE NOT FOUND -1M" on the first added song. `--chd` makes the run use the new disc.
