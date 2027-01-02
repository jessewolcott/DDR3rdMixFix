# All songs: Korea 2 and 3rdMIX PLUS with every 3rdMIX-era song

> **2026-12-28: Dancing Stage EuroMIX added.** Both games now have 106 songs. The rest of this page
> describes the first merge (98 songs, 2026-12-26) and its counts; what changed since is in
> [EuroMIX songs](#euromix-songs-2026-12-28) and [One alphabetical wheel](#one-alphabetical-wheel-2026-12-28)
> (2ndMIX mode, mentioned below, is gone). Current addresses: [address-reference.md](address-reference.md).

Built and tested in MAME (2026-12-26). The five discs hold 98 distinct songs ([versions.md](versions.md)).
Every address below, in one table per game: [address-reference.md](address-reference.md#merge-korea-2).
The formats (records, audio table, flash table): [architecture.md](architecture.md#data-formats).
Korea 2 had 81 and PLUS had 88; both now have all 98.

```
python tools/merge3.py k2   [--dry-run] [--no-fixes] [--stock-wheels]   # -> Source/out/k2/
python tools/merge3.py plus [--dry-run] [--no-fixes] [--stock-wheels]   # -> Source/out/plus_dvd/
python tools/disc/build3rdfix.py --only k2,plus,omni   # the installer discs (installer.md)
```

Each run writes these files:

* `GAME.DAT` and `CARD.DAT`: songs merged, then the fixes applied by `tools/fix3.py`, with the
  checksum resealed.
* `DAT/`: the CD audio, stock and added, under short names in wheel order.
* `merge.txt`: every song, number, flag, slot, audio file and program word changed.
* `patches.txt`: the fix words.

## Where each added song came from

**Korea 2: 17 songs added (90 → 107 records, audio table 170 → 204 entries)**

| code | title | donor | mode flags on Korea 2 |
|---|---|---|---|
| cans | IF YOU CAN SAY GOODBYE | 3rdMIX (Asia) | 3rdMIX + S.S.R. |
| etup | GET UP (BEFORE THE NIGHT IS OVER) | 3rdMIX (Asia) | 3rdMIX + S.S.R. |
| upan | GET UP AND DANCE | 3rdMIX (Asia) | 3rdMIX + S.S.R. |
| xana | XANADU | 3rdMIX (Asia) | 3rdMIX + S.S.R. |
| love | LOVE | 3rdMIX (Asia) | 2ndMIX mode |
| stom | stomp to my beat | 3rdMIX (Asia) | 2ndMIX mode |
| tubt | TUBTHUMPING | 3rdMIX (Asia) | 2ndMIX mode |
| afte | AFTER THE GAME OF LOVE | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| bumb | BUMBLE BEE | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| cuti | CUTIE CHASER | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| gimm | GIMME GIMME GIMME | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| kher | HERO (KCP DISCOTIQUE MIX) | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| luvm | TRIP MACHINE (luv mix) | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| theb | DROP THE BOMB | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| thin | think ya better D | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| this | LOVE THIS FEELIN' | 3rdMIX PLUS | 3rdMIX + S.S.R. |
| virt | La Senorita Virtual | 3rdMIX PLUS | 3rdMIX + S.S.R. |

* Every Ver.KOREA song was already on Korea 2, so none come from Ver.KOREA.
* The three 2ndMIX-mode songs keep the flag they have on 3rdMIX (Asia): they show only in 2ndMIX
  mode (◄◄►► on the title).
* A song picked in S.S.R. mode must not carry the 2ndMIX bit (flag 0x1). If it does, the game
  loads the 2ndMIX background set and hangs on the loading screen. In the first build luvm, thin
  and this had 0x5 and did exactly that, so the PLUS songs now get 0x6.

**3rdMIX PLUS: 10 songs added (98 → 107 records, audio table 184 → 204 entries)**

| code | title | donor | mode flags on PLUS |
|---|---|---|---|
| kor2 | GAGAAI | Korea 2 | PLUS set (Korean group 251) |
| kor5 | ROSE | Korea 2 | PLUS set (Korean group 251) |
| kor6 | HOGISIM | Korea 2 | PLUS set (Korean group 251) |
| kor7 | SHOCK | Korea 2 | PLUS set (Korean group 251) |
| kor8 | STARIAN | Korea 2 | PLUS set (Korean group 251) |
| kor9 | GYOUNG GO (WARNING) | Korea 2 | PLUS set (Korean group 251) |
| kora | BEAUTIFUL 21C | Korea 2 | PLUS set (Korean group 251) |
| korc | GIMME GIMME | Korea 2 | PLUS set (Korean group 251) |
| kord | MASK TIME | Korea 2 | PLUS set (Korean group 251) |
| stri | STRICTLY BUSINESS | 3rdMIX (Asia) | 2ndMIX mode (replaces PLUS's empty placeholder record) |

PLUS already had every 3rdMIX (Asia) song, every PLUS song and the Ver.KOREA songs. Its stri record
was a placeholder with no audio, so the merge overwrites it in place and keeps its number, group
and slot.

**Songs that could not be added: none.** Every song on the five discs is now on both games.

Not carried over: scores for the new songs.
* Korea 2's score table has 80 slots, and the new song numbers lie past them. The lookup is
  bounds-checked, so these songs play normally but don't save a record, the same as Korea 2's own
  Korean songs.
* PLUS's score table was not measured. Expect the same result.

## What the merge changes

For each song the tool copies:

* the 56-byte mdb record;
* the six flash files `data/mdb/<code>/<code>{.cms,.lmp,.per,_cd.cmt,_ta.cmt,_bk.cmt}`, raw, with
  their LZ flag;
* the two CD audio files (full song and preview).

Stock Korea 2's flash already holds XANADU's six files, with no record pointing at them. The
merge overwrites them with the 3rdMIX (Asia) copies, so Korea 2 goes
from 934 to 1030 files, not 1036. On PLUS the STRICTLY BUSINESS files are replaced the same way.

Numbering:

* New song numbers go above the highest number in use. Gaps in the middle are left alone, because
  program tables may still name them.
* Sort slots continue after the highest one in the target's mode (now only with `--stock-wheels`; see
  [One alphabetical wheel](#one-alphabetical-wheel-2026-12-28)).
* Audio files are numbered after the stock ones: from D0170 on Korea 2, from D0184 on PLUS.

The stock program can't hold the extra entries, so `merge3.py` changes it as follows. Every address
is found by pattern; none is hardcoded.

1. **Audio table and its strings.**
   - The 12-byte entries {path, key, key2} move out of the program's data. The new
     path strings follow them, then the per-entry state array (16 B each).
   - All of it goes into low RAM at 0x8000ac00–0x8000e000. That range is zero in every RAM dump
     of both versions checked (Korea 2 and PLUS).
2. **Music database buffer.** The mdb buffer moves to the same area: 0x1800 B, room for 109
   records.
   - Korea 2's record loop limit goes from 0x60 to 0x6c.
   - PLUS's limit goes from 0x80 to 0x6c, which still covers its 107 records.
3. **Entry stub.** crt0 clears BSS (0x800d3bc0 onwards), so a table appended to the program would
   be wiped at startup. Instead, a small stub is appended and becomes the new entry point. It
   copies the blob into low RAM, then jumps to the original entry.
4. **Pointers and limits.**
   - `tools/lib/reloc.py` repoints every lui/addiu or lui/lw pair that forms an address inside the
     old table, state array or mdb buffer.
   - It follows branches, and it stops with an error if a lui also forms an address outside the
     moved block.
   - The audio-table count limits (`slti …,0xaa`/`0xab` on Korea 2, `0xb8`/`0xb9` on PLUS) are
     raised to the new count.
5. **Flash file table in RAM.**
   - At boot the game copies 8 sectors of the flash file table into RAM, at most 0x400 entries.
     A file it can't find raises "FLASH ROM FILE ACCESS ERROR -1N".
   - Korea 2 now has 1030 files and PLUS 1027, more than 0x400.
   - The copy now goes to 0x803b0000 (also zero in every dump) and reads 16 sectors / 0x800
     entries.
6. **Second CD folder.**
   - Korea 2's CD directory reader takes only 4 sectors of a folder, and its 3KV folder
     (170 files) fills them.
   - At 204 files the folder would need 5 sectors. The files in the 5th sector gave "CDROM FILE
     NOT FOUND -1M".
   - PLUS's stock 3PL folder (184 files) already takes 5 sectors and works, so PLUS's reader takes
     more; its limit was not measured.
   - Until 2027-01-01 the new audio went into a second folder, which made the wheel slow. Now all 220
     files are in one, with 3-character names that fit in 4 sectors
     ([architecture.md](architecture.md#cd-folders)).
7. **Flash writer.** `tools/lib/flashw.py` places the files in free gaps below the checksum block
   (bottom-up first fit). It rewrites the sorted file table and moves the program if it grew.

Space left after the merge:

| game | files | free below the checksum | program growth |
|---|---|---|---|
| Korea 2 | 1030 | 2.19 MB | 4 KB |
| PLUS | 1027 | 2.24 MB | 4 KB |

## Verified in MAME

![Korea2 and PLUS with every song](images/all-songs-overview.png)

*Top row, Korea2: La Señorita Virtual (from PLUS) and XANADU (from 3rdMIX) on the wheel, then
I Will Survive (from EuroMIX) playing in S.S.R. mode with VIVID arrows. Bottom row, PLUS: SHOCK (from Korea2) and STRICTLY
BUSINESS (back from 3rdMIX), then the omni disc's installer menu. Taken on the current build (106
songs, 60 s timer); the results below are from the first merge.*


How each game was tested:

* Korea 2: a full install from the built disc.
* PLUS: the disc's IN/3PG written into a PLUS DVD install with `tools/flashnv.py`.
* Then both games were installed again from the omni disc.

Screenshots are in `Source/review/3rd_allsongs/`.

* **Korea 2**
  - BOOT CHECK passes, and the game boots in S.S.R. with the VIVID label.
  - The S.S.R. wheel lists all 14 added S.S.R. songs and the four AMD remixes.
  - The 2ndMIX wheel (◄◄►►) lists TUBTHUMPING, LOVE and stomp to my beat.
  - Played on the full install: La Senorita Virtual, XANADU, TUBTHUMPING (2ndMIX mode), and stock
    SHOCK.
  - Played on the quick-flash build: DROP THE BOMB, think ya better D, LOVE THIS FEELIN', TRIP
    MACHINE (luv mix) and IF YOU CAN SAY GOODBYE.
  - Every song played reached gameplay with notes and no errors.
  - The new DAT files decode to MP3 like the stock ones.
* **PLUS**
  - BOOT CHECK passes.
  - The wheel lists all nine Korea 2 songs and the AMD remixes. In one run the wheel timer ran out
    on LUV TO ME (AMD MIX), which then played.
  - The 2ndMIX wheel lists STRICTLY BUSINESS.
  - Played: SHOCK, ROSE, STRICTLY BUSINESS (2ndMIX mode), and stock BUMBLE BEE.
* **Omni**: both entries install from the one disc and boot. Korea 2 plays XANADU; PLUS plays
  SHOCK.

Not checked:
* every added song on both games (a sample of each kind was played);
* DOUBLE charts (two songs started since: [One alphabetical wheel](#one-alphabetical-wheel-2026-12-28));
* a full install of the single PLUS disc (PLUS's full install was tested from the omni disc,
  which carries the same images).

Testing note: give `flashnv.py` the disc's IN/xxG, not `Source/out/<game>/GAME.DAT`. The image in
Source/out still says /DAT/ on Korea 2; makedisc renames that to 3KV only when it writes the disc.

## EuroMIX songs (2026-12-28)

Dancing Stage EuroMIX has 36 numbered records: 26 songs both games already had after the first merge,
two nonstop courses (`nons`, `kicc`: not songs, left out) and 8 songs of its own, added to both games:

| code | title | number on Korea 2 | number on PLUS |
|---|---|---|---|
| sogo | So Good | 102 | 104 |
| word | Word Up | 103 | 105 |
| more | MORE THAN THIS'99 | 104 | 106 |
| vide | Video Killed The Radio Star | 105 | 107 |
| magi | Magic Alec Presents Resonance | 106 | 35 |
| much | (Mucho Mambo)Sway | 107 | 36 |
| rush | Rushing | 73 | 49 |
| iwil | I Will Survive | 75 | 53 |

![The eight EuroMIX songs](images/euromix-songs.png)

*Top: four of them on Korea 2's S.S.R. wheel. Bottom: the other four on PLUS's.*

They are 3rdMIX + S.S.R. songs on Korea 2 (flags 0x6) and in the PLUS set on PLUS (0x4). What else changed:

* **Charts.** EuroMIX's "newer" chart file is the old one plus a beginner chart. The merge drops that
  chart ([architecture.md](architecture.md#charts-cms)); BASIC, ANOTHER and MANIAC are unchanged.
* **The ring's mini jackets.** The first merge never touched the shared jacket sheets, so its added songs
  showed noise or a yellow "sorry" disc on the ring. Every added song now brings its own disc, and
  Korea 2 loads a sixth sheet. The sheets stop at song number 107, so the last few songs use numbers the
  builds left free. Nothing in either program names those numbers (checked: the by-number lookups'
  constants and the data tables).
* **Badges.** EuroMIX marks four licensed songs with group 255, "Konami original" here. They get 253 (no
  badge) on PLUS and 0 on Korea 2.
* **RAM.** The music database no longer fits in low RAM. It moved to 0x803b8000, after the file table copy.
* **Limits left.** Both programs loop over song numbers 0-119, but the jacket sheets are nearly full: one
  number is free on each game (76 on Korea 2, 86 on PLUS).

Verified in MAME on fresh installs of both omni entries, or on the same images written over an earlier
install: all 8 songs start on both games; I Will Survive played to the end by a script (175/175 on
Korea 2's S.S.R. chart, cleared on PLUS's BASIC) through the results screen to stage 2; XANADU, SHOCK and
the 2ndMIX wheels still work; RAM dumps during play show 115 records and nothing written around them.

Before the wheels were sorted, Korea 2's S.S.R. wheel (72 songs) and PLUS's opening wheel (38) were each walked all the way round:
every added song on them is there with its own title, jacket and ring disc, and so are the four AMD
remixes. Contact sheets: `Source/review/euromix/`.

Not checked: the other seven songs to their end, DOUBLE charts.

## One alphabetical wheel (2026-12-28)

All 106 songs are on the wheel each game opens with, A to Z. `merge3.py --stock-wheels` keeps the stock modes and
Konami's order instead, with the added songs at the end.

**One wheel** (`tools/lib/onewheel.py`). Stock, a mode lists only its own songs, and 34 were in 2ndMIX mode only.

* Every song gets the main mode's flag (0x4: S.S.R. on Korea 2, the PLUS set on PLUS), and no song keeps the 2ndMIX
  flag (0x1), which makes Korea 2 hang when such a song is picked in S.S.R. On Korea 2 the 34 songs join 3rdMIX mode
  too, so that wheel also has all 106. PLUS's 3rdMIX mode keeps its own 38.
* 2ndMIX mode is empty, so its title code (Korea 2 ◄◄►►, mode byte at 0x8001084b; PLUS ◄◄, 0x80010849) now names the
  main mode.
* Korea 2's 3rdMIX title no longer shows "Press ◄◄►► to play 2ndMIX": the branch at 0x80062a78 (14620021 → 10000021)
  always skips the 255 x 66 picture. PLUS has no such prompt.
* 2ndMIX songs without a MANIAC double rating (3 on Korea 2, all 34 on PLUS) get their ANOTHER one. For all but
  BRILLIANT 2U (Orchestra) and DUB-I-DUB the two double charts are the same.
* In VERSUS these songs now use their single charts, as all 3rdMIX songs do. Their 2ndMIX couple charts aren't used.
* The memory card score lists (read in the code, not tested) are per mode, in song number order and of limited
  length. With 34 more songs on the list, S.S.R. or PLUS-set scores on a card written by an earlier build won't line up.

**The order** (`tools/lib/wheelorder.py`). Every song gets a new sort slot (record byte +20).

* One function reads the byte (Korea 2 0x8007427c, PLUS 0x80073be0; no other lookup of a song record does). It sorts the
  mode's songs by it, opens on the lowest, and ► steps to the highest and counts down. The byte is signed, so slots
  stay below 128. The wheel's song list has room for 120.
* The order is by the title in the song database, ignoring case and punctuation, digits before A. THE RACE is under T
  and (Mucho Mambo)Sway under M. Korean songs go by their database names, which don't always match the banner:
  가면의 시간 is under MASK TIME.
* The opening song is OH NICK PLEASE NOT SO QUICK (`START`). The wheel is a ring, so the alphabet just starts there.

Verified in MAME: the 106-song wheel walked all the way round on both games, in order; each of the 34 former 2ndMIX
songs started on both games; BRILLIANT 2U (Orchestra) and PARANOiA also in DOUBLE and
VERSUS; the title codes and titles. Both omni entries were also installed fresh: the flash and PC card match the
copies used for the other tests, both open on OH NICK, and the attract demos run.
Contact sheets: `Source/review/euromix/one_*.png`.

## DDR USA (on hold)

USA is on hold: it won't boot without its own security cassette ([boot-usa.md](boot-usa.md)). Its merge is
not built. What it would take:

* **A different engine.** No Korea 2 or PLUS address carries over. merge3.py finds its sites by
  pattern, so the work is checking each pattern against USA:
  - the audio table (61 entries) and its state array;
  - the mdb buffer;
  - the record and count limits;
  - the flash-table copy;
  - the CD reader's folder limit.
* **80 songs to add (26 → 106).**
  - The flash files come to about 4.9 MB (4.4 MB for the first 72, 0.5 MB for the EuroMIX songs), and
    USA has 4.97 MB free below the checksum. With sector rounding and the ring jackets, all 80 may
    not fit.
  - The low-RAM area would have to hold about 149 more audio entries, and the mdb buffer about
    115 records. Both need re-measuring on USA.
* **Beginner charts.** USA's .cms files are the ordinary format plus a beginner chart
  ([architecture.md](architecture.md#charts-cms)). Without it, 15 of USA's 26 are byte-identical to
  PLUS's (the other 11 have different charts). So nothing needs converting, but the songs from the other
  discs have no beginner chart, and what USA does without one hasn't been tried. The EuroMIX songs have one.
* **Ring jackets.** USA's jacket sheets and their song number limit haven't been looked at.
* **More CD folders.** USA's folder holds 61 files. 80 songs add 160 audio files, so at least two
  more folders.

Recommendation if USA comes back: port the Korea 2 tooling, and get one song without a beginner
chart playing before moving the rest.
