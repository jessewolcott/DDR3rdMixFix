# Glossary

Terms used across these docs, in alphabetical order. Links go to the doc that covers each one in
depth.

**2ndMIX mode.** One of the three game modes on the 3rd-era discs (mode byte 0, green UI): the
2ndMIX song list. Entered with ◄◄►► on the stock title screen (◄◄ on PLUS). Our builds have no 2ndMIX mode:
its songs are on the main wheel. [merge-plan.md](merge-plan.md#one-alphabetical-wheel-2026-12-28)

**3rdMIX (Asia).** The disc labelled plain "3rdMIX" in `Source/` (version id `3rd`). It is the Asia
release ("ONLY IN ASIA EXCLUDING JAPAN."), not the Japanese one, and already has S.S.R. and VIVID.
[versions.md](versions.md)

**3rdMIX mode.** Mode byte 1 (blue UI), the stock default. With the `ssr` fix it is behind ◄►◄ on
the title screen.

**3KV, 3KW, 3PL, 3PM.** The CD folders on our discs: Korea 2's stock audio (`3KV`) and added audio
(`3KW`), PLUS's stock audio (`3PL`) and added audio (`3PM`). `3KV` and `3PL` are the names the
SuperDisc DVD uses. [installer.md](installer.md#whats-on-the-discs)

**573, System 573.** Konami's arcade board (PlayStation-based) that runs these games. The *digital*
I/O board variant plays MP3 audio from the CD.

**AMD remixes.** gentle stress (AMD SEXUAL MIX), LUV TO ME (AMD MIX), GRADIUSIC CYBER (AMD G5 MIX)
and Jam Jam Reggae (AMD SWING MIX): stock, each appears only for one character pair. The `hidden`
fix removes that check. [fix-hidden-remixes.md](fix-hidden-remixes.md)

**Audio table.** The program's table of 12-byte entries {path, key, key2}, one per CD audio file,
indexed by the audio numbers in the song records. Grown from 170 (Korea 2) / 184 (PLUS) to 220 by
the merge. [architecture.md](architecture.md#the-audio-table)

**Beginner chart.** An extra, easier single chart (type 0x0400) in DDR USA's and EuroMIX's `.cms` files.
The merge drops it, because Korea 2 and PLUS don't know it. [architecture.md](architecture.md#charts-cms)

**BOOT CHECK.** The boot screen where the game checks its hardware and flash. "BOOT CHECK passes"
in these docs means the game got past it to NOW LOADING and the title.

**BSS.** The part of a program's memory that starts zeroed. crt0 clears it at start-up, which is
why the merge can't simply append its tables to the program and copies them to low RAM instead.

**CARD.DAT.** The 16 MB PC card image on a stand-alone install disc. On our discs it's `IN/3KC` or
`IN/3PC`. DDR USA has none.

**Character pair.** The two dancers chosen before Select Music; stored as a number 0-7 (Korea 2
0x800d5abd). Pairs n and n+4 unlock the same AMD remix.

**CHD.** MAME's compressed disc image format, made from the ISO by `chdman createcd`. Used only for
MAME; burn the ISO.

**checksum.dat.** The "C1" file at 0xFE0000 in the onboard image: a 16-bit sum per 128 KB block.
3rdMIX (Asia) and Ver.KOREA (ERROR 147), PLUS and USA (ERROR 177) check it at boot; Korea 2 doesn't.
[architecture.md](architecture.md#checksumdat)

**`.cms`.** A song's chart file: the tempo map, then one chart per difficulty and style.
[architecture.md](architecture.md#charts-cms)

**crt0.** The program's start-up code, at its entry point. It sets up the global pointer and clears
BSS before the game's main code runs.

**CUE.** A text cue sheet describing the ISO as one Mode 1 data track, written next to each ISO for
burning tools that want one.

**DA2.** The folder name the merged programs use for the added songs' audio (`/DA2/D0170.DAT`...).
It only exists in `Source/out/<game>/DA2/`; `makedisc.py` renames it to `3KW` or `3PM` on the disc.

**Dancing Stage EuroMIX, `euro`.** The European 3rd-era release. Only a donor here: the 8 songs no other
disc has go to both games. [merge-plan.md](merge-plan.md#euromix-songs-2026-12-28)

**DAT, Dnnnn.DAT.** The stand-alone discs' audio folder and files: one encrypted MP3 per file, a
full song and a preview per song.

**DDR USA.** The North American 3rd-era release (version id `usa`): a different engine, 26 songs,
no PC card. On hold: its boot needs its own security cassette. [boot-usa.md](boot-usa.md)

**ddrshine machine.** The MAME machine from the DDRShine project used for every test: a System 573
with the digital I/O board, a 32 MB PC card in slot 2 and no cassette.

**DDRS_CONFIRM.** Environment variable for the MAME install script: `1` makes it press Start a
second time, for the graphical menu's "INSTALL MIX?" screen.

**DIP switch 4.** On the 573: OFF boots from the CD (to run the installer), ON boots from the flash
(to play). Install with it off, play with it on.

**Donor.** The disc an added song is copied from (3rdMIX (Asia), PLUS, Korea 2 or EuroMIX).

**Entry stub.** The small piece of code `merge3.py` appends to the program and makes its entry
point: it copies the new audio table to low RAM, then jumps to the original entry.
[architecture.md](architecture.md#the-game-program)

**Event mode.** An operator setting that freezes the Select Music timer (it shows 99). Korea 2's
flag is 0x800d5ac4, the same flag that opens the play-style pop-up. [wheel-timer.md](wheel-timer.md#event-mode)

**FLAT.** The flat-coloured arrow skin; the stock default in S.S.R. mode.

**Flash boot shell.** The small program at the start of the onboard image that boots the game from
flash (or installs it from CD). Korea 2's is BOOT VER1.3, the DVD's PLUS image has BOOT VER1.7.

**Flash file table.** The sorted table of 16-byte entries at 0xFE4000 in the onboard image that
lists every file (hash, sector, device, flags, size). [architecture.md](architecture.md#the-flash-filesystem)

**GAME.DAT.** The 16 MB onboard flash image on a stand-alone install disc. On our discs it's
`IN/3KG` or `IN/3PG`; in `Source/out/<game>/` it's the merged and fixed image.

**gp (global pointer).** MIPS register 28; the 3rd-era programs address many variables relative to
it (Korea 2 gp = 0x800d3bb8).

**IN/3KG, IN/3KC, IN/3PG, IN/3PC.** The flash images on the SuperDisc DVD and on our discs: Korea 2
onboard (G) and card (C), PLUS onboard and card.

**Installer, SuperDisc installer.** `PSX.EXE` on the SuperDisc DVD: Konami's flash installer with a
mix menu. Our discs use it with our own menu. [installer.md](installer.md#the-installer)

**ISO.** An ISO 9660 disc image with 2048-byte sectors: what you burn.

**khash.** The flash file-name hash (CRC-style, polynomial 0x04C11DB7, low 6 bits of each
character) used as the file table's key.

**Konami LZ.** The compression many flash files use (flags low byte 1). `lib/k573tools/k573/konami_lz.py`.

**Korea 2, Ver.KOREA2, k2.** 3rdMIX Ver.KOREA2, a single-disc release with 81 songs, S.S.R., VIVID,
and a boot shell that checks neither the cassette nor the checksum. One of the two games we build.

**Low RAM.** 0x8000ac00-0x8000e000, below the program's load address, which the game never uses. The
merge moves the audio table and its state array there.

**lui / addiu pair.** How MIPS code forms a 32-bit address: `lui` loads the high half, a following
`addiu`, load or store adds the signed low half. Moving a table means rewriting both halves of every
pair that points into it (`tools/lib/reloc.py`).

**MDEC.** The PlayStation's video decoder; the graphical menu's background video is stored as MDEC
data (`lib/k573tools/k573/mdecvid.py`).

**mdb, music database.** `data/mdb/aa_mdb.bin` (Korea 2) or `ja_mdb.bin` (PLUS): one 56-byte record
per song (code, number, audio numbers, mode flags, ratings, sort slot, title).
[architecture.md](architecture.md#music-database-records)

**Menu buttons.** The ◄ and ► buttons on the cabinet's control panel (not the pad arrows), used for
the mode codes and the play-style pop-up. Input bits 0x20 (◄) and 0x40 (►).

**Mode byte.** The game mode, one byte (Korea 2 0x800d5abc): 0 2ndMIX, 1 3rdMIX, 2 S.S.R.

**Mode codes.** Menu-button sequences on the title screen: ◄◄◄►►►◄► (S.S.R.), ◄◄►► (2ndMIX), ◄►◄
(3rdMIX). Table at 0x8001083c on Korea 2.

**nvram (MAME).** The folder where MAME keeps a machine's flash chips, PC card and RTC between runs.
`mame3.py install` writes one; `flashnv.py` writes an image straight into a copy of one.

**Omni.** The `DDR3rdMixOmni` disc: Korea 2 and PLUS on one disc, picked from the installer menu.

**Onboard flash.** The 16 MB of flash on the 573's main board (eight 2 MB chips) that holds the
game program and data after an install.

**PC card.** The 32 MB PCMCIA flash card in slot 2 that holds the rest of the game data (the 16 MB
`CARD.DAT` image). Both games write to it during the install.

**Play-style pop-up.** The PLAY OPTION pop-up (SINGLE / VERSUS / UNISON / DOUBLE). Stock, it needs
both menu buttons held on Start; the `style` fix opens it on every Start.
[fix-play-style.md](fix-play-style.md)

**PLUS, 3rdMIX PLUS.** The 3rd-era update with 10 new songs and the Ver.KOREA songs, no S.S.R. or
VIVID. We build from the SuperDisc DVD's PLUS image, which boots without its cassette.

**PS-X EXE.** The PlayStation executable format: a 0x800-byte header (entry point, load address,
size) and the code. The game program, the boot shell and the installer are all PS-X EXEs.

**Quick-flash.** Writing an image straight into a MAME nvram with `tools/flashnv.py` instead of a
15-minute install.

**Reseal.** Recomputing `checksum.dat` after a change so the boot check passes.

**Ring, ring jackets.** The ring of small discs around the Select Music screen, drawn from shared picture
sheets (`data/tim/allcd/`) by song number. [architecture.md](architecture.md#the-rings-mini-jackets)

**S.S.R., SSR, STEP STEP REVOLUTION.** Mode byte 2 (red UI, TOUGH difficulty, its own title logo):
the mode the `ssr` fix makes the default. Not on PLUS or USA. [fix-ssr-default.md](fix-ssr-default.md)

**Scene.** The current screen, a u16 at Korea 2 0x800d5ab0 (Select Music, title, and so on).

**Security cassette.** The cartridge that plugs into the 573 and identifies the game. The
stand-alone 3rdMIX (Asia), Ver.KOREA, PLUS and USA images stop with ERROR 120 without theirs. This
project doesn't patch that check.

**Select Music, song wheel.** The song selection screen. Stock it gives 15 s; the `timer` fix makes
it 60. [wheel-timer.md](wheel-timer.md)

**Sequence file.** A text file of timed actions (presses, snapshots, RAM pokes, watches) that
`tools/mame/lua/seq.lua` plays during a MAME run. [testing.md](testing.md#sequence-files)

**Song code.** The 4- or 5-letter id of a song (`xana` XANADU, `kor7` SHOCK, `bril2`), used in the
record and the flash file names.

**Sort slot.** A record's position in its mode's wheel order (byte +20). The merge sets them all, so the
wheel is alphabetical. [merge-plan.md](merge-plan.md#one-alphabetical-wheel-2026-12-28)

**State array.** A 16-byte-per-file array in BSS that the audio code keeps next to the audio
table; it grows and moves with the table.

**SuperDisc.** A compilation installer disc for the 573 that installs many mixes from one disc
(the DVD version is the one used here; DDRShine documents it). Our discs reuse its installer program and copy its approach: one disc, a menu, the
flash images under `IN/`, and each game's audio in its own folder.

**TEST button.** On the 573: hold it while the game boots after an install to reset the RTC and
backup data. Korea 2 shows "RTC DATA INITIALIZE. PLEASE RELEASE TEST BUTTON".

**Update (counter).** One pass of the game's main loop; the game logic runs 30 updates per second.
The Select Music limit is counted in updates (450 = 15 s, 1800 = 60 s).

**Ver.KOREA, k1.** 3rdMIX Ver.KOREA: the same engine as Korea 2 with 72 songs. Its sites are
found by `fix3.py`, but it isn't built (it needs its cassette).

**Version ids.** The short names the tools use: `3rd`, `k1`, `k2`, `plus`, `usa`,
`euro` (`tools/versions.py`).

**VIVID.** The bright arrow skin S.S.R. mode can use. The `vivid` fix makes it the default in
S.S.R. mode. PLUS and USA don't have it. [fix-vivid.md](fix-vivid.md)
