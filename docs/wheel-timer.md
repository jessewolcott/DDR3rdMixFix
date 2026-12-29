# Select Music timer (song wheel)

Stock, every version gives you 15 s. Our builds now give you 60 s (`tools/fix3.py apply --fix timer`, see
[The 60 s patch](#the-60-s-patch) at the end). Everything above that section describes the stock
code; the table rows for our builds show the timer before and after the patch.

| Version | Timer | How we know |
|---|---|---|
| **Our Korea2 build** (`Source/out/k2`, disc `DDR3rdKorea2Fix`) | **60 s** (was 15 s), plus the same pauses | MAME: shows 60, time up 62.2 s after the counter starts (before the patch: 15, 17.07 s) |
| **Our PLUS build** (`Source/out/plus_dvd`, disc `DDR3rdPlusFix`) | **60 s** (was 15 s), same pauses | MAME: same timings to the frame |
| Stock Korea2 | 15 s | MAME (`Source/runs/k2stock`), and the code is identical to our build |
| Stock PLUS (SuperDisc DVD image) | 15 s | code identical to our build (not booted for this) |
| Stock 3rdMIX (Asia) | 15 s | same code and constants (not booted: needs its cassette) |
| Stock Ver.KOREA | 15 s | same code and constants (not booted: needs its cassette) |
| Stock DDR USA | 15 s | same code and constants (not booted: needs its cassette) |

It's the same in S.S.R., 3rdMIX and 2ndMIX mode (all three run in MAME on our Korea2 build, before 2ndMIX mode was retired). Every
Select Music visit uses the same code and starts fresh, so it should be the same on every stage.
Only the first stage was run.

The 15 s isn't a flat countdown. Select Music **pauses the timer**:

- **for 2 s each time the wheel stops on a song you haven't highlighted yet on this visit** (the
  first song counts, so an idle player always gets 2 s extra);
- **while the wheel is moving, for up to 3 s in total** per visit.

With no input, the number on screen is 15 for 1 s, **14 for 3 s** (1 s plus the 2 s pause), then 13
down to 1 one second each. Time runs out about 17.1 s after the counter starts. The game then picks
the highlighted song, and the song plays.

**Why the old screenshots said 14 the whole time.** Those sequences (`wheel_all.txt`,
`play_fix.txt`) press ► every 0.45 s from 123.4 s. Each press lands on a new song, which re-arms the
2 s pause, and the moving frames come out of the 3 s budget. So the timer stayed at 14 until the
moving budget ran out (129.1 s, after about 13 presses). The start really is 15, shown for 1 s
before the first press. The harness didn't hold it: none of those sequences pokes memory.

Event mode (operator setting) freezes the timer and shows 99. Before the timer patch, the merge and
the other fixes didn't touch any of it: every word of the timer code was the same in the stock and
built programs.

## How it works (Korea2 addresses; the other versions are in the table further down)

### The counter

- `0x800d5aa4` (u32, also `0x800d5460 + 0x644`) counts game updates since the current screen opened.
  The main loop (`0x8001cb6c`) adds 1 every pass (`0x8001cbac`). The game logic runs at **30 updates
  per second**: in MAME the counter goes up 30 per emulated second. Every screen with a timer shares
  this counter.
- `0x800d5aa0` next to it is the free-running update count (used for blinking).
- Select Music's enter function (`0x800218bc`) sets the counter to 0 (`0x8002194c`) and calls the
  wheel set-up `0x8007427c`.

### The limit

The limit is **450 updates = 15 s** (0x1c2), a hard-coded immediate.

- **On screen:** `seconds = (479 - counter) / 30`, where 479 is 0x1df = limit + 29 (`0x80074d14`,
  then a multiply by 0x88888889, which is /30). It shows 15 while the counter is 0–29, 14 for
  30–59, ..., 1 for 420–449 and 0 from 450.
- **Drawing:** `0x80055474(.., seconds, ..)` draws two digits (seconds mod 100) and keeps the last
  value at `0x800bc880`. Under 6 it plays sound 0xd5 on each change (the countdown beep) and blinks
  the digits blue.
- **Time up:** the update function `0x8007450c` returns 0 at once when counter ≥ 450 (`0x80075430`).
  The scene handler `0x80021998` then does the following:
  - plays sound 0xce when counter == 450 (`0x80021a10`);
  - takes the highlighted song for each player who hasn't picked one (≥ 450, `0x80021a9c`);
  - fades the wheel out (the update's `0x80074550`/`0x80074564` turn counter 448–472 into a fade
    level);
  - leaves the screen at 474 (0x1da, `0x80021afc`), 0.8 s after time up.
- **Start:** when the update reports a pick, the handler sets the counter to 450 if it is below
  (`0x800219e0` `slti`, `0x800219e8` `li v0,0x1c2`). Start and time up then take the same exit, and
  the display drops to 0 for the fade. Start is ignored for the first 9 updates (`0x80075900`).

### The pauses

The wheel's work area is the handler's a0 + 4 (at run time 0x800e2774 in our build; it's on the
heap, so don't rely on the address). Its fields:

- +0x04: wheel position;
- +0x08: wheel target;
- +0x2c: moving budget;
- +0x30: resting budget;
- +0x138: one "seen" flag per wheel slot.

- **Set-up** (`0x8007427c`): moving budget = 90 (3 s, `0x80074288` `li v0,0x5a`). The seen flags
  are cleared.
- **New song highlighted** (`0x800747b8`): if this slot's seen flag is 0, set it and make the
  resting budget 60 (2 s, `0x800747dc` `li v0,0x3c`). Otherwise the resting budget is 0.
- **Every update** (`0x80075178`), after the main loop's +1:
  - wheel at rest (position == target), resting budget > 0 and 31 ≤ counter < 300
    (`0x800751a8` `slti 0x1f`, `0x800751b0` `slti 0x12c`): counter − 1 and resting budget − 1;
  - wheel moving, moving budget > 0 and 31 ≤ counter < 450 (`0x800751f0` `slti 0x1f`,
    `0x800751f8` `slti 0x1c2`): counter − 1 and moving budget − 1.

So the counter is held at 30/31 and the display at 14 for the first 2 s pause. The resting pause
stops working once the display is down to 5 (counter 300). The moving pause works to the end.

The longest possible visit is 15 s + 3 s of moving + 2 s for every song on the wheel, if you stop on
each one while the display is still 6 or more. In the MAME scroll run (26 presses) time ran out
8.6 s late.

### Event mode

`0x800d5ac4` (`0x800d5ab0 + 0x14`) is the event-mode flag. It's set at `0x8001deb4` from bit 0x1000
of the operator settings word (`[0x800d5460] + 0x18`). The program has an "EVENT MODE" string at
0x80010908, but the test-menu item wasn't looked at. The same flag also opens the play-style
pop-up (see [fix-play-style.md](fix-play-style.md)). With the flag on:

- the update adds −1 to the counter while 31 ≤ counter < 450 (`0x80075110` `lb`, `0x8007512c`,
  `0x80075134`), so the counter never gets past 31: the wheel never times out;
- the display shows 99 (`0x80074cd8` `lb`, then `li a2,0x63` at `0x80074cf8`).

No other setting changes the timer. Difficulty, mode, stage and the operator's other options
aren't read by this code.

### Other screens on the same counter (not changed, not part of Select Music)

The same counter and the same 15 s formula (`0x1c2`/`0x1df`) are used by other timed screens drawn
through `0x80055474`:

- `0x80071c7c` and `0x80072a9c`, plus `0x8007c5ec` and `0x800849bc` (constants not checked);
- `0x80076048`, with its own 0x275 (629 = 20 s + 29).

The two screens before Select Music (scenes 9 and 8) are also 15 s screens on this counter. In
MAME, scene 8 (its title ends in "...MODE") showed 14 when Start was pressed. Their handlers,
`0x80021448` and `0x80021574`, set the counter to 450 on Start (`0x800214b8`, `0x800215e4`; seen
with a watchpoint). Which draw function belongs to which screen wasn't mapped. A Select Music
patch must leave all of these alone.

## Per-version addresses

The code is the same function in all five programs. Only the addresses move (and the counter
address, which follows each version's globals). Words are identical where the table shows the same
instruction.

| | 3rd (Asia) | Ver.KOREA | Korea2 (= our k2) | PLUS (= our PLUS, = DVD PLUS) | USA |
|---|---|---|---|---|---|
| counter | 800de29c | 800d58a4 | 800d5aa4 | 800d5f74 | 800d7174 |
| event flag | 800de2bc | 800d58c4 | 800d5ac4 | 800d5f94 | 800d7194 |
| Select Music update | 800743ec | 800743f4 | 8007450c | 80073e70 | 80073e08 |
| wheel set-up (90-update moving budget) | 8007415c (`0x5a` at 80074168) | 80074164 (80074170) | 8007427c (80074288) | 80073be0 (80073bec) | 80073b5c (80073b68) |
| scene handler | 80020f78 | 80021880 | 80021998 | 8002191c | 80021cd4 |
| timer draw | 800554d4 | 8005535c | 80055474 | 80055300 | 80061104 |
| fade `slti a0,0x1c2` / `addiu -0x1c0` | 80074430 / 80074444 | 80074438 / 8007444c | 80074550 / 80074564 | 80073eb4 / 80073ec8 | 80073e4c / 80073e60 |
| display `li v0,0x1df` | 80074b14 | 80074bfc | 80074d14 | 80074614 | 80074360 |
| display event check `lb` / `li a2,99` | 80074ad8 / 80074af8 | 80074bc0 / 80074be0 | 80074cd8 / 80074cf8 | 800745d8 / 800745f8 | 80074324 / 80074344 |
| freeze event check `lb` | 80074f10 | 80074ff8 | 80075110 | 80074a10 | 800743d8 (`lb v0,0x14(s0)`) |
| `slti 0x1c2`: event / moving / time up | 80074f34 / 80074ff8 / 80075230 | 8007501c / 800750e0 / 80075318 | 80075134 / 800751f8 / 80075430 | 80074a34 / 80074af8 / 80074d30 | 800743fc / 800744bc / 80074710 |
| `slti 0x1f` ×3 (pause starts at 31) | 80074f2c, 80074fa8, 80074ff0 | 80075014, 80075090, 800750d8 | 8007512c, 800751a8, 800751f0 | 80074a2c, 80074aa8, 80074af0 | 800743f4, 8007446c, 800744b4 |
| resting cut-off `slti 0x12c` | 80074fb0 | 80075098 | 800751b0 | 80074ab0 | 80074474 |
| resting budget `li 0x3c` | 800745dc | 800746c4 | 800747dc | 800740dc | 80073f24 |
| handler: `slti 0x1c2`, `li 0x1c2` (Start), `li 0x1c2` (== time up), `slti 0x1c2`, `slti 0x1da` (leave) | 80020fc0, 80020fc8, 80020ff0, 8002107c, 800210dc | 800218c8, 800218d0, 800218f8, 80021984, 800219e4 | 800219e0, 800219e8, 80021a10, 80021a9c, 80021afc | 80021968, 80021970, 80021998, 80021a24, 80021a88 | 80021d18, 80021d20, 80021d48, 80021dd4, 80021e34 |

USA's next handler (`0x80021ee8`) has three more 0x1c2s (0x80021f2c/34/44). That handler belongs to
another screen (it calls `0x80074d0c`, not Select Music).

### Our builds vs stock (before the 60 s patch)

The update, set-up and scene handler match word for word: Korea2 vs our k2 build, and the DVD's PLUS
vs our PLUS build. The two stand-alone PLUS programs (`plus_prog.exe` and the DVD's) match each
other too. Across the whole program, the 58 changed words in our Korea2 build and the 50 in our PLUS
build are the fixes and the merge's relocations:

- **Korea2 build:** 0x8001d8ac–0x8001e55c, 0x800202ac–0x80027e44 and 0x8008bf6c–0x80092018;
- **PLUS build:** 0x80023884–0x80027db4 and 0x8008bba8–0x80091b38.

None is in the timer code, the counter's main-loop increment or the timer draw. The programs checked
were taken from `Source/out/k2/GAME.DAT` and `Source/out/plus_dvd/GAME.DAT`, which the build turns
into `IN/3KG` and `IN/3PG` on the discs. The disc copies were the ones booted. Their programs differ only in
the file-path strings that makedisc rewrites (`/DAT/`, `/DA2/`, `CARD.DAT`).

## MAME evidence

Runs on DDRShine's `ddrshine` machine. Each build's disc image (`IN/3KG`, `IN/3PG` read from
`DDR3rdKorea2Fix.iso` / `DDR3rdPlusFix.iso`) was written into an installed nvram with
`tools/flashnv.py`. The runs used the built disc's CHD. The flash images are under
`Source/work/wheeltimer/`, and the runs are in `Source/runs/wt_k2`, `Source/runs/wt_plus` and
`Source/runs/k2stock/wt_idle`. The sequences are `Source/seq/wt_*.txt`. They watch the counter, and
their logs are each run's `mame.log`. Times are emulated seconds since power-on.

| Run | Counter 0 | Pause (held at 30/31) | Time up (450) | Leaves (474) | Result |
|---|---|---|---|---|---|
| Korea2 build, no input (SSR) | 122.52 | 123.54–125.61 | 139.59 | 140.39 | SHOCK (highlighted) plays |
| Korea2 build, 2ndMIX mode | 122.52 | 123.52–125.60 | 139.57 | 140.37 | |
| Korea2 build, 3rdMIX mode | 122.52 | 123.56–125.63 | 139.60 | 140.41 | |
| PLUS build, no input | 122.52 | 123.54–125.61 | 139.59 | 140.39 | BUMBLE BEE (highlighted) plays |
| stock Korea2, no input | 122.51 | 123.51–125.58 | 139.55 | 140.36 | |
| Korea2 build, ► every 0.45 s from 123.4 to 135.1 | 122.52 | 123.57–129.34, then short ones | 148.15 | 148.95 | 27 resting budgets armed; moving budget empty at 129.09 |
| Korea2 build, event flag poked to 1 every frame | 122.57 | from 123.61 to the end (200 s) | never | | shows 99 |

Screenshots (`Source/review/wheel-timer/`):

- `k2_idle.png`: our Korea2 build with no input: 15, 14 (held), 9, 1, 0 at time up, and the
  highlighted SHOCK playing.
- `plus_idle.png`: the same for our PLUS build, ending on BUMBLE BEE's READY.
- `k2_scroll.png`: scrolling: 14 on La Señorita Virtual, HERO and GET UP, then 13, 11 and 0 at
  148.5.
- `modes.png`: S.S.R., 2ndMIX and 3rdMIX mode all show 15 at 123.5 s and 10 at 130.0 s.
- `k2_event.png`: event flag on: 99 throughout.
- `k2_stock_idle.png`: stock Korea2: 15, 9, 0, at the same times as our build.

A debug run (`Source/runs/wt_k2/wp2`, `scroll_dbg`) put watchpoints on the counter and the two
budgets. The counter is written only by:

- the main loop (`0x8001cbac`);
- the enter functions (`= 0`);
- the pause and event code (`0x800751bc`, `0x80075204`);
- the handler (`= 450`).

The budgets are written only at `0x800742a0` (90), `0x800747e4`/`0x800747e8` (60 / 0) and the
decrements.

## What changing it takes

It's like 5thMIX's patch (`H:\Github\DDR5thMixFix\docs\wheel-timer.md`): immediates only, no new
code. The differences:

- the game counts at 30 per second, not 60;
- the display constant is limit + 29;
- the limit is split between the update and the scene handler;
- the pauses are separate constants.

**For a new length of S seconds** (L = 30 × S), per version, using the addresses in the table:

| Sites | Stock | New |
|---|---|---|
| update: event, moving, time-up `slti` (3) | 0x1c2 | L |
| update: fade `slti a0` (1) | 0x1c2 | L |
| update: fade `addiu v0,a0,-0x1c0` (1) | −0x1c0 | −(L − 2) |
| update: display `li v0,0x1df` (1) | 0x1df | L + 29 |
| handler: `slti`, `li` (Start), `li` (time up), `slti` (4) | 0x1c2 | L |
| handler: leave `slti 0x1da` (1) | 0x1da | L + 24 |

That's **11 instructions per version**, all in Select Music's own update and scene handler. Don't
touch the other 15 s screens that share the counter. All are signed 16-bit immediates, so the
instructions take L up to 32 743. But **the display only draws two digits (seconds mod 100)**, so
keep S ≤ 99, or the number wraps (a 120 s timer would show 20 at the start).

Related limits to decide on:

- **The resting cut-off** 0x12c (300 = L − 150: no resting pause below 6 s shown). Set it to
  L − 150 to keep "no pause in the last 5 s", or leave 300 to stop the pauses earlier.
- **The pause budgets:** 90 (3 s moving, set-up) and 60 (2 s per new song). Set them to 0 for a
  plain countdown with no pauses. The 31 start thresholds (×3) can stay.
- **Freeze (never time out) without event mode:** change the freeze `lb` (Korea2 `0x80075110`) to
  `li v0,1` (0x24020001). The counter then holds at 31, as in event mode. The display then shows
  (L + 29 − 31) / 30, which is 14 at stock. To show 99, change the display's `lb` (`0x80074cd8`) to
  `li v0,1` as well. Start still picks a song. USA's freeze check reads `lb v0,0x14(s0)`, not an
  absolute address. It changes the same way.

**Where it gets applied.** The program lives in the flash image (`GAME.DAT` / `IN/3KG` /
`IN/3PG`), so the change goes in after the merge and the fixes, before the discs are built. After
that:

- the flash checksum must be resealed, as `tools/fix3.py` does (`tools/lib/reseal.py`);
- the program's checksum file is per 128 KB block, so one or two blocks change.

The sites can be found by pattern in every version, as `fix3.py` finds its fixes. The anchor is the
`slti 0x1f` / `slti 0x12c` pair, and the handler is the only caller of the update. Nothing outside
the program (data files, card image, operator settings) holds the 15 s.

## Not verified

- Stages 2 and later, two players and DOUBLE. Every visit runs the same set-up, so they should
  match.
- Event mode through the real operator setting. The flag was poked in RAM. The test-menu item that
  sets config bit 0x1000 wasn't looked at.
- 3rdMIX (Asia), Ver.KOREA and USA in MAME. Their stand-alone images need their own cassettes. Their
  timer code was compared statically only.
- What exactly sound 0xce is (it plays at time up and on Start).

## The 60 s patch

`tools/fix3.py` has a `timer` fix (`--seconds N`, default 60, 1–99), and `tools/merge3.py` applies it
to both builds (Korea2: `ssr style vivid hidden timer`; PLUS: `style hidden timer`).

```
python tools/fix3.py list                                # timer sites for all five versions
python tools/fix3.py apply --version k2 --fix timer --seconds 60 --out DIR
```

It finds Select Music's update by its resting-pause test (`slti 0x1f`; ..; `slti 0x12c`), skips a
look-alike on another screen in PLUS by checking the counts, and takes the scene handler as the
update's only caller. Every old word is checked. **12 words** per version, L = 30 × N (1800 for 60 s):

| Site | Stock | 60 s |
|---|---|---|
| update: fade `slti a0,0x1c2` | 288201c2 | 28820708 (L) |
| update: fade `addiu v0,a0,-0x1c0` | 2482fe40 | 2482f8fa (−(L − 2)) |
| update: display `li v0,0x1df` | 240201df | 24020725 (L + 29) |
| update: event hold, moving pause `slti 0x1c2` ×2 | 286201c2 | 28620708 (L) |
| update: time up `slti 0x1c2` | 284201c2 | 28420708 (L) |
| update: resting cut-off `slti 0x12c` | 2862012c | 28620672 (L − 150: no pause once 5 is shown, as stock) |
| handler: `slti 0x1c2` ×2 | 284201c2 | 28420708 (L) |
| handler: `li 0x1c2` ×2 (Start, time-up sound) | 240201c2 | 24020708 (L) |
| handler: leave `slti 0x1da` | 284201da | 28420720 (L + 24) |

The pause budgets (90 and 60 updates) and the 31 start thresholds are stock. The other 15 s screens
on the shared counter aren't touched.

Sites (from `fix3.py list`; our builds use the Korea2 and PLUS ones, in `Source/out/k2/patches.txt`
and `Source/out/plus_dvd/patches.txt`; the old and new words for every version are in
[address-reference.md](address-reference.md#timer-the-select-music-timer)):

| Version | Sites |
|---|---|
| 3rd (Asia) | 80020fc0, 80020fc8, 80020ff0, 8002107c, 800210dc, 80074430, 80074444, 80074b14, 80074f34, 80074fb0, 80074ff8, 80075230 |
| Ver.KOREA | 800218c8, 800218d0, 800218f8, 80021984, 800219e4, 80074438, 8007444c, 80074bfc, 8007501c, 80075098, 800750e0, 80075318 |
| Korea2 | 800219e0, 800219e8, 80021a10, 80021a9c, 80021afc, 80074550, 80074564, 80074d14, 80075134, 800751b0, 800751f8, 80075430 |
| PLUS | 80021968, 80021970, 80021998, 80021a24, 80021a88, 80073eb4, 80073ec8, 80074614, 80074a34, 80074ab0, 80074af8, 80074d30 |
| USA | 80021d18, 80021d20, 80021d48, 80021dd4, 80021e34 (`slti v1,v1,0x1da`), 80073e4c, 80073e60, 80074360, 800743fc, 80074474, 800744bc, 80074710 |

Only Korea2 and PLUS are built and tested. The timer doesn't change the disc sizes.

### Verified in MAME (fresh installs from the built discs)

![60 seconds on Select Music](images/wheel-timer-60.png)

*Korea2's wheel at 60 as it opens, the same visit at 32 about half a minute later, and PLUS's wheel
at 60. Taken on the current build (106 songs, alphabetical); the runs below are from the first timer build (98 songs).*


`DDRS_CONFIRM=1 python tools/mame3.py install` of each disc (`Source/runs/t60_k2`, `t60_plus`,
`t60_omni` with the omni's PLUS entry), then `Source/seq/t60_*.txt` with nobody touching the wheel:

| Run | Counter 0 | Time up (1800) | Leaves (1824) | Result |
|---|---|---|---|---|
| Korea2 | 122.52 | 184.72 (62.2 s: 60 s + the 2 s first-song pause) | 185.54 | SHOCK (highlighted) plays |
| PLUS | 122.52 | 184.72 | 185.52 | BUMBLE BEE (highlighted) plays |
| Omni, PLUS entry | 122.52 | (run stopped at 135 s, showing 55) | | shows 60 |

- The display reads 60 for the first second, 59 through the 2 s pause, then counts down to 1 and 0.
- The two screens before Select Music still use their own 450: Start sets the counter to 0x1c2
  there (119.53 and 121.54 s), and SELECT GAME MODE shows 15.
- Korea2 still shows the earlier fixes: the SSR title, the PLAY OPTION pop-up on a plain Start,
  VIVID on the wheel. A scroll run (► every 0.45 s) shows LOVE THIS FEELIN' (from PLUS) on 60,
  XANADU, ROSE and all four AMD remixes.

Screenshots (`Source/review/wheel-timer-60/`):

- `k2_idle.png`: SSR title, pop-up, SELECT GAME MODE 15, Select Music 60, 32, 1, 0, SHOCK playing.
- `plus_idle.png`: the same for PLUS, ending on BUMBLE BEE.
- `omni_plus.png`: omni's PLUS entry: SELECT GAME MODE 15, then 60 and 55.
- `k2_scroll.png`: added songs and the AMD remixes on the 60 s wheel.
- `readme_60.png`: the README picture of that build (since retaken: `docs/images/wheel-timer-60.png`).

To build with another length, see [faq.md](faq.md#how-do-i-change-the-song-wheel-timer).

Not tested with the patch: event mode, Start partway through (it sets the counter to the new limit,
the same path as time up), later stages, and a real cabinet.
