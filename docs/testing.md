# Testing in MAME

The harness uses the `ddrshine` machine (`H:\Github\mame\ksys573.exe`, set `DDR3_MAME` to
change) and the SuperDisc installer from the DVD image (`Source/clarity-with-stage2-dvd.iso`, or
DDRShine's copy; set `DDR3_DVD`).

Two ways to get a disc to test:

* **The real discs** from `tools/disc/build3rdfix.py` ([installer.md](installer.md)): install them
  with step 2 below. This is how the 60 s builds were tested.
* **A quick test disc** from `tools/testdisc.py` (step 1): text menu, folders under their stock
  names. It can't carry a merged build's second audio folder, so use it for stock images and the
  fixes alone.

Environment variables:

| Variable | Used by | Default |
|---|---|---|
| `DDR3_MAME` | `mame3.py`, `testdisc.py` (chdman) | `H:\Github\mame` |
| `DDR3_DVD` | `testdisc.py`, `versions.py` | `Source/clarity-with-stage2-dvd.iso`, then DDRShine's |
| `DDR3_MAME_TIMEOUT` | `mame3.py` (seconds of real time per MAME run) | 3600 |
| `DDRS_CONFIRM` | `lib/k573tools/mame/lua/install.lua`: `1` presses Start again on "INSTALL MIX?" | unset |
| `DDRFIX_MAME`, `DDRFIX_MAME_TIMEOUT` | `tools/disc/makedisc.py` (chdman), `tools/disc/mametest.py` | `H:\Github\mame`, 3600 |

MAME's "digital-id.bin WRONG CHECKSUMS" warning is expected on the `ddrshine` machine
([troubleshooting.md](troubleshooting.md#mame-harness)).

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
   # a built disc (graphical menu):
   set DDRS_CONFIRM=1
   python tools/mame3.py install --chd Source/out/discs/DDR3rdKorea2Fix/DDR3rdKorea2Fix.chd --entry 0 --out Source/runs/t60_k2
   ```

   The run folder gets `nvram/` (the installed flash, card and RTC), `install.json`, `install.log`
   and `snap_install/`. On the omni disc, entry 0 is Korea2 and entry 1 is PLUS.

3. **Run** a sequence on a copy of that flash:

   ```
   python tools/mame3.py run --out Source/runs/k2fix --seq Source/seq/play_fix.txt --name play [--debug]
   ```

   Snapshots go to `Source/runs/k2fix/play/snap`, the log to `mame.log` (and `error.log` with
   `--debug`). `python tools/sheet.py DIR/snap DIR/sheet.png 6` makes a contact sheet.

## Sequence files

Played by `tools/mame/lua/seq.lua`. One action per line, `<seconds> <action>`, where seconds are
emulated time since power-on; `#` starts a comment. Addresses and values are hex.

* `coin`, `press <keys> [dur]` (default 0.15 s), `hold <keys>`, `release <keys>`: keys `L D U R S`
  are P1 pad and Start, `l d u r s` P2 pad and Start, `B` / `X` the P1 ◄ / ► menu buttons, `A`
  button 1, `C` coin.
* `snap`, `dump <name>` (4 MB of RAM from 0x80000000 to `<run>/<name>.bin`),
  `poke <addr> <8|16|32> <val>`, `exit`.
* `tap <start> <end>`: from then on, print every CPU write into the range with its PC
  (`ddr3: tap t=... pc=... addr=... data=...` in `mame.log`).
* `wp|rp <addr> [len]`, `bp <addr>` (needs `--debug`): logs `ddr3 wp pc=... addr=... data=...`.
* `bps <addr> [reg]` (needs `--debug`): breakpoint that logs 32 bytes at the address in `reg`
  (default `a0`), e.g. the path given to the CD file search. Output in `<run>/error.log`.
* Directives: `every <s>` (snapshot every s seconds), `watch <addr> <8|16|32> [name]` (log changes),
  `pokeall <addr> <8|16|32> <val>`.

An example, shortened from the idle 60 s timer test on Korea2 (`Source/seq/t60_k2_idle.txt`; the
cabinet is on free play, so no coin):

```
watch 800d5ab0 16 scene
watch 800d5aa4 32 counter
112 press S 0.3
114.5 press S 0.3
116.5 press S 0.2
119.5 press S 0.2
121.5 press S 0.2
every 1
215 exit
```

The five Starts take the game from the title, through the play-style pop-up and the two screens
before Select Music, to Select Music, which opens at about 122.5 s; nobody touches the wheel after
that. (The
real file lists its snapshot times one by one instead of `every 1`.) Every action and
watch is logged to `<run>/mame.log` as `ddr3: ...` lines.

Korea 2 timings with the harness: title ~112 s (first Start), mode codes on the title between the
two Starts, select music ~123 s, gameplay ~139 s.

There is now one alphabetical wheel, so sequence files made for an earlier build land on different songs.
`merge.txt` lists each wheel in ► order from the opening song: count the presses there.

`python tools/lib/cmschart.py` checks the chart reader on your discs: it takes the beginner chart out of
EuroMIX's files and compares them with PLUS's (19 of 26 identical).

Useful Korea 2 addresses: scene 0x800d5ab0 (u16), mode 0x800d5abc, P1 state 0x800d5acc,
P1 options 0x800d5afc, chosen character pair 0x800d5abd, Select Music counter 0x800d5aa4. More in
[address-reference.md](address-reference.md#useful-ram-addresses-korea-2).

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
