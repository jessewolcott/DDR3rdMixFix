# Address reference

Every address and constant the tools patch, per version, in one place. The fix sites come from
`python tools/fix3.py list` (and `fix3.sites()` for the old and new words); the merge sites come from
`Source/out/k2/merge.txt` and `Source/out/plus_dvd/merge.txt`. All are RAM addresses in the game
program (load address 0x80010000; file offset = address − 0x80010000 + 0x800). Words are
little-endian u32 instruction words as `fix3.py` prints them.

What each change does and how it was found: [fix-ssr-default.md](fix-ssr-default.md),
[fix-play-style.md](fix-play-style.md), [fix-vivid.md](fix-vivid.md),
[fix-hidden-remixes.md](fix-hidden-remixes.md), [wheel-timer.md](wheel-timer.md),
[merge-plan.md](merge-plan.md). Formats: [architecture.md](architecture.md).

Version ids: `3rd` 3rdMIX (Asia), `k1` Ver.KOREA, `k2` Ver.KOREA2, `plus` 3rdMIX PLUS, `usa` DDR
USA. Only `k2` and `plus` are built into the discs; the other versions' sites are found but those
games weren't booted (their stand-alone images need their own security cassettes).

Contents:

- [Which fix applies where](#which-fix-applies-where)
- [ssr: boot in S.S.R. mode](#ssr-boot-in-ssr-mode)
- [style: the play-style pop-up](#style-the-play-style-pop-up)
- [vivid: VIVID arrows by default](#vivid-vivid-arrows-by-default)
- [hidden: the AMD remixes](#hidden-the-amd-remixes)
- [timer: the Select Music timer](#timer-the-select-music-timer)
- [Merge: Korea 2](#merge-korea-2)
- [Merge: PLUS](#merge-plus)
- [Image-level changes (makedisc)](#image-level-changes-makedisc)
- [Installer (PSX.EXE)](#installer-psxexe)
- [Useful RAM addresses (Korea 2)](#useful-ram-addresses-korea-2)

## Which fix applies where

| Fix | 3rd | k1 | k2 | plus | usa | Words |
|---|---|---|---|---|---|---|
| `ssr` | yes | yes | **built** | no S.S.R. mode | no S.S.R. mode | 6 |
| `style` | yes | yes | **built** | **built** | found | 1 |
| `vivid` | yes | yes | **built** | no VIVID | no VIVID | 2 |
| `hidden` | yes | yes | **built** | **built** | no locked songs | 4 |
| `timer` | yes | yes | **built** | **built** | found | 12 |

Korea 2 gets 25 words (`ssr style vivid hidden timer`), PLUS 17 (`style hidden timer`); both are in
the build's `patches.txt`.

## ssr: boot in S.S.R. mode

Every store that resets the game-mode byte to 1 (3rdMIX) now stores 2 (S.S.R.). Same old and new
words in every version that has S.S.R. mode.

| Site | Old | New | 3rd | k1 | k2 |
|---|---|---|---|---|---|
| title idle reset | `24020001` li v0,1 | `24020002` li v0,2 | 8001ced8 | 8001d794 | 8001d8ac |
| per-credit init | `00c01021` move v0,a2 | `24020002` li v0,2 | 8001d514 | 8001ddd0 | 8001dee8 |
| title entry | `24030001` li v1,1 | `24030002` li v1,2 | 8001db80 | 8001e444 | 8001e55c |
| attract/title setup | `24020001` | `24020002` | 8001fde8 | 8002058c | 800206a4 |
| attract loop entry | `24020001` | `24020002` | 8001f9f0 | 80020194 | 800202ac |
| ranking after game over | `24020001` | `24020002` | 800204f8 | 80020d18 | 80020e30 |

Constants: mode byte 0 = 2ndMIX, 1 = 3rdMIX, 2 = S.S.R. Korea 2's mode byte is 0x800d5abc; the
code table is at 0x8001083c (3rd: 0x800104a8). `fix3.py` refuses the fix unless the S.S.R. code
entry (◄◄◄►►►◄►, 0xff, mode 2) is in the program.

## style: the play-style pop-up

The `beqz` that skips the pop-up when neither menu button is held becomes a `nop`.

| Version | Address | Old | New |
|---|---|---|---|
| 3rd | 80022d28 | `1040003e` beqz v0 | `00000000` nop |
| k1 | 8002365c | `1040003e` | `00000000` |
| k2 | 80023774 | `1040003e` | `00000000` |
| plus | 80023884 | `1040003e` | `00000000` |
| usa | 800237ec | `1040003c` | `00000000` |

Constants: menu buttons ► = input bit 0x40, ◄ = 0x20; the "always pop-up" flag is scene block +
0x14 (Korea 2 0x800d5ac4, also event mode); player state 3 = pop-up open.

## vivid: VIVID arrows by default

`skin bit = (mode != 2)` becomes `skin bit = 1`.

| Version | Addresses | Old | New |
|---|---|---|---|
| 3rd | 80022954, 80022958 | `38420002` xori v0,v0,2 ; `0002102b` sltu v0,zero,v0 | `24020001` li v0,1 ; `00000000` nop |
| k1 | 80023288, 8002328c | same | same |
| k2 | 800233a0, 800233a4 | same | same |

Constants: player options word = player block + 0x4c (Korea 2 P1 0x800d5afc); bits 4-5 = arrow
skin (0 FLAT, 1 coloured: VIVID in S.S.R. mode).

## hidden: the AMD remixes

Each of the four character-pair checks ends in `bne v1,v0,<skip song>`; all four become `nop`. The
branch offsets differ, so the old words differ per site.

| Version | Sites (old word) |
|---|---|
| 3rd | 8008bd94 (`14620045`), 8008bdc8 (`14620038`), 8008bdfc (`1462002b`), 8008be30 (`1462001e`) |
| k1 | 8008be54 (`14620045`), 8008be88 (`14620038`), 8008bebc (`1462002b`), 8008bef0 (`1462001e`) |
| k2 | 8008bf6c (`14620045`), 8008bfa0 (`14620038`), 8008bfd4 (`1462002b`), 8008c008 (`1462001e`) |
| plus | 8008bba8 (`1462003d`), 8008bbdc (`14620030`), 8008bc10 (`14620023`), 8008bc44 (`14620016`) |

Constants: record flag bits 0x10 (gentle stress), 0x20 (LUV TO ME), 0x80 (GRADIUSIC CYBER), 0x40
(Jam Jam Reggae); the chosen pair is player byte 0xd (Korea 2 0x800d5abd); pairs n and n+4 unlock
the same song. Availability function: Korea 2 0x8008be48.

## timer: the Select Music timer

The limit (450 updates = 15 s at 30 updates per second) and the constants derived from it, in
Select Music's update and its scene handler. L = 30 × seconds; the words below are for 60 s
(L = 1800 = 0x708), the build default.

| Site | Old | Stock value | New value | New word (60 s) |
|---|---|---|---|---|
| handler: counter < limit? (Start) | `284201c2` slti v0,v0,0x1c2 | 450 | L | `28420708` |
| handler: li limit (Start sets counter) | `240201c2` li v0,0x1c2 | 450 | L | `24020708` |
| handler: li limit (== limit: time-up sound) | `240201c2` | 450 | L | `24020708` |
| handler: counter < limit? (unpicked players take the highlighted song) | `284201c2` | 450 | L | `28420708` |
| handler: leave the screen | `284201da` slti v0,v0,0x1da (USA `286301da` slti v1,v1) | 474 | L + 24 | `28420720` (USA `28630720`) |
| update: fade-out starts | `288201c2` slti v0,a0,0x1c2 | 450 | L | `28820708` |
| update: fade level | `2482fe40` addiu v0,a0,-0x1c0 | −448 | −(L − 2) | `2482f8fa` |
| update: seconds shown | `240201df` li v0,0x1df | 479 | L + 29 | `24020725` |
| update: event-mode hold | `286201c2` slti v0,v1,0x1c2 | 450 | L | `28620708` |
| update: resting-pause cut-off | `2862012c` slti v0,v1,0x12c | 300 | L − 150 | `28620672` |
| update: scrolling pause | `286201c2` | 450 | L | `28620708` |
| update: time up | `284201c2` | 450 | L | `28420708` |

Addresses, in the order `fix3.py list` prints them (sorted):

| Version | handler ×5 | update ×7 |
|---|---|---|
| 3rd | 80020fc0, 80020fc8, 80020ff0, 8002107c, 800210dc | 80074430, 80074444, 80074b14, 80074f34, 80074fb0, 80074ff8, 80075230 |
| k1 | 800218c8, 800218d0, 800218f8, 80021984, 800219e4 | 80074438, 8007444c, 80074bfc, 8007501c, 80075098, 800750e0, 80075318 |
| k2 | 800219e0, 800219e8, 80021a10, 80021a9c, 80021afc | 80074550, 80074564, 80074d14, 80075134, 800751b0, 800751f8, 80075430 |
| plus | 80021968, 80021970, 80021998, 80021a24, 80021a88 | 80073eb4, 80073ec8, 80074614, 80074a34, 80074ab0, 80074af8, 80074d30 |
| usa | 80021d18, 80021d20, 80021d48, 80021dd4, 80021e34 | 80073e4c, 80073e60, 80074360, 800743fc, 80074474, 800744bc, 80074710 |

Left stock: the pause budgets (90 updates = 3 s of scrolling, set at Korea 2 0x80074288; 60
updates = 2 s per new song, Korea 2 0x800747dc) and the three `slti 0x1f` pause-start thresholds.
The other timed screens on the same counter keep their 450. The counter, event flag and the other
per-version timer addresses are in [wheel-timer.md](wheel-timer.md#per-version-addresses).

Formula for other lengths: `python tools/fix3.py apply --version k2 --fix timer --seconds N`
(1-99; two digits on screen).

## Merge: Korea 2

From `Source/out/k2/merge.txt`.

| What | Stock | Merged |
|---|---|---|
| records | 90 | 115 |
| song numbers added | | 85-107, 73, 75 |
| audio table | 0x800bfd20, 170 × 12 B | 0x8000ac00, 220 × 12 B |
| new path strings (`/DA2/D0170.DAT`-`D0219.DAT`) | | 0x8000b650 |
| audio state array | 0x8014a040, 0xaa0 B | 0x8000ba00, 0xdc0 B |
| mdb buffer | 0x8013caf0, 0x1500 B | 0x803b8000, 0x1a00 B |
| record-count limit (`slti`) at 0x8008c478 | 0x60 | 0x75 |
| audio count limits at 0x800914f0, 0x80091a5c, 0x80091d90, 0x80091de8, 0x80091e20 | 0xaa | 0xdc |
| audio count limit at 0x80092018 | 0xab | 0xdd |
| file-table RAM copy | 0x800ff890, 8 sectors / 0x400 entries | 0x803b0000, 16 sectors / 0x800 entries |
| file-table loader: sector count at 0x80027df8 | `a1 = 8` | 16 |
| file-table loader: entry limit at 0x80027e44 | `sltiu 0x400` | 0x800 |
| entry point | 0x80017b14 | stub at 0x800d4d70 (copies 3440 B from 0x800d4000 to 0x8000ac00, then `j 0x80017b14`) |
| program size | 0xc4800 B | 0xc5800 B |
| boot shell (loaded at 0x80300000): DIP switch 4 check at 0x8030c644 | `10400018` beqz | nop (for BOOT INSTALLED) |
| ◄◄►► title code's mode byte at 0x8001084b | 0 (2ndMIX) | 2 (S.S.R.) |
| 3rdMIX title prompt "Press ◄◄►► to play 2ndMIX", branch at 0x80062a78 | `14620021` bne | `10000021` b (never drawn) |
| disc sheets loaded: state limit at 0x80021340, loop limit at 0x80022be4 | 8, 5 | 9, 6 |
| flash files | 934 | 1079 (1.60 MB free below the checksum; 25 × 6 = 150 song files and two disc sheets, one of them new, written, but stock Korea 2 already held XANADU's six files with no record, so they are replaced) |

Repointed lui pairs (lui address: use address → new target):

- audio table: 80091664: 80091668, 8009197c: 80091980, 80091a88: 80091a94 → 8000ac00;
- state array: 800911c0: 800911c8, 800914b8: 800914bc, 80091628: 8009162c, 8009187c: 80091880,
  80091964: 80091968, 80091a68: 80091a6c, 80091c00: 80091c04, 80091dc4: 80091dc8,
  80091dfc: 80091e00, 80091e28: 80091e34 → 8000ba00;
- mdb buffer: 8008c1ec: 8008c1f4, 8008c44c: 8008c450 → 803b8000;
- file table: 80027b2c: 80027b30, 80027b94: 80027b98, 80027df0: 80027df4 → 803b0000.

## Merge: PLUS

From `Source/out/plus_dvd/merge.txt` (the SuperDisc DVD's PLUS image).

| What | Stock | Merged |
|---|---|---|
| records | 98 | 115 (STRICTLY BUSINESS replaces the placeholder in place, number 18) |
| song numbers added | | 95-107, 35, 36, 49, 53 |
| audio table | 0x800c013c, 184 × 12 B | 0x8000ac00, 220 × 12 B |
| new path strings (`/DA2/D0184.DAT`-`D0219.DAT`) | | 0x8000b650 |
| audio state array | 0x80150410, 0xb80 B | 0x8000b900, 0xdc0 B |
| mdb buffer | 0x8013cfc0, 0x1c00 B | 0x803b8000, 0x1a00 B |
| record-count limit at 0x8008c094 | 0x80 | 0x75 |
| audio count limits at 0x80091010, 0x8009157c, 0x800918b0, 0x80091908, 0x80091940 | 0xb8 | 0xdc |
| audio count limit at 0x80091b38 | 0xb9 | 0xdd |
| file-table RAM copy | 0x800ffd60, 8 sectors / 0x400 entries | 0x803b0000, 16 / 0x800 |
| file-table loader: sector count at 0x80027d68, entry limit at 0x80027db4 | 8, 0x400 | 16, 0x800 |
| entry point | 0x80017b58 | stub at 0x800d5490 (copies 3216 B from 0x800d4800 to 0x8000ac00, then `j 0x80017b58`) |
| program size | 0xc5000 B | 0xc6000 B |
| boot shell (loaded at 0x80300000): DIP switch 4 check at 0x8030d620 | `10400018` beqz | nop (for BOOT INSTALLED) |
| ◄◄ title code's mode byte at 0x80010849 | 0 (2ndMIX) | 2 (PLUS set) |
| flash files | 973 | 1075 (1.68 MB free; STRICTLY BUSINESS's six files were already there and are replaced) |

The repointed lui pairs are listed in `Source/out/plus_dvd/merge.txt` (same kinds as Korea 2).

Low RAM used by the merge: 0x8000ac00-0x8000e000 (`merge3.LOW_RAM`); the layout ends at
0x8000c7c0 on Korea 2 and 0x8000c6c0 on PLUS. High RAM: the file table copy at 0x803b0000 and the mdb
buffer at 0x803b8000-0x803b9a00 (`merge3.MDB_RAM`; free up to 0x803e0000).

## Image-level changes (makedisc)

Byte changes `tools/disc/makedisc.py` makes in each onboard image while writing a disc (strings
only, same length):

| Game | String | Becomes | Count in the merged image |
|---|---|---|---|
| k2 | `/DAT/` | `/3KV/` | 340 (170 strings, twice: the live program and its stale old copy) |
| k2 | `/DA2/` | `/3KW/` | 34 |
| k2 | `/cdrom/game.dat` (boot shell) | `/cdrom/IN/3KG` | 1 |
| k2 | `/CARD.DAT` (program) | `/IN/3KC` | 2 |
| plus | `/3PL/` | already `/3PL/` | 368 |
| plus | `/DA2/` | `/3PM/` | 20 |
| plus | image names | already `/cdrom/IN/3PG`, `/IN/3PC` | |

Then `checksum.dat` (0xFE0000) is resealed (`cdpaths.reseal_onboard`).

Flash offsets used by the tools: file table 0xFE4000; `checksum.dat` 0xFE0000 (8 KB); reseal spare
bytes 0xFE3C00-0xFE4000 (`tools/lib/reseal.py`); files kept below 0xFE0000 (`flashw.FS_END`).

## Installer (PSX.EXE)

From the SuperDisc DVD's installer (load address 0x80300000), patched by `lib/k573tools/k573/installer.py`,
`fancymenu.py` and `makedisc.py`:

| Address | What |
|---|---|
| 0x803011ec | menu table, 12-byte entries {title, onboard path, card path} (13 on the DVD) |
| 0x80300ce8-0x80300ef0 | menu string block |
| 0x80317c80 / 0x80317c84 | lui/ori of the table pointer |
| 0x80317efc | `slti 13`: entry count |
| 0x80317fcc, 0x80318024 | wrap value 12 (count − 1) |
| 0x80300454 | default image path (`/cdrom/IN/8G` → our first entry's image) |
| 0x8030baec | `jal 0x80317c08` (text menu) → `jal 0x80300a18` (the graphical menu's loader stub) |
| 0x80300a18-0x80300bfc | dead printf jump table → the loader stub (`fancymenu/stub.bin`, 456 bytes) |
| 0x80302010 | the installer's entry-copy routine (called by both menus) |
| 0x80220000 / 0x80230000 | graphical menu program / its data block (read from `MENU.BIN` by the stub) |

## Useful RAM addresses (Korea 2)

For MAME sequence files ([testing.md](testing.md)). Other versions differ; the timer addresses for
all five are in [wheel-timer.md](wheel-timer.md#per-version-addresses).

| Address | What |
|---|---|
| 0x800d5ab0 | scene (u16); scene block base |
| 0x800d5abc | game mode (u8: 0 2ndMIX, 1 3rdMIX, 2 S.S.R.) |
| 0x800d5abd | chosen character pair (u8, 0-7) |
| 0x800d5ac4 | event-mode flag (also opens the play-style pop-up) |
| 0x800d5acc | P1 state (1 Start pressed, 2 single without pop-up, 3 pop-up open, 9 character select) |
| 0x800d5afc | P1 options word (bits 4-5 arrow skin) |
| 0x800d5468 / 0x800d5470 | P1 buttons held / newly pressed |
| 0x800d5aa4 | screen update counter (30 per second; Select Music times out at L) |
| 0x8001083c | mode-code table |
| 0x80015540 | Select Music code strings (VIVID is `LRLLRRLR>1`) |
