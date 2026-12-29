# The five 3rdMIX-era discs, and Dancing Stage EuroMIX

All numbers come from the images in `Source/` (see `tools/versions.py`, which knows where each
disc lives). Program = the PS-X EXE stored raw in the onboard flash (load address 0x80010000).

| id | disc | program | entry | gp | music db | records | CD audio |
|---|---|---|---|---|---|---|---|
| 3rd | 3rdMIX (Asia, GN887 AAA: "ONLY IN ASIA EXCLUDING JAPAN.") | 806912 B | 80017888 | 800d4028 | ja_mdb | 81 | 152 × /DAT/Dnnnn.DAT |
| k1 | 3rdMIX Ver.KOREA ("ONLY IN KOREA.") | 804864 B | 800179fc | 800d39bc | aa_mdb | 81 | 152 |
| k2 | 3rdMIX Ver.KOREA2 ("KOREAN MUSICS A-D") | 804864 B | 80017b14 | 800d3bb8 | aa_mdb | 90 | 170 |
| plus | 3rdMIX PLUS | 806912 B | 80017b58 | 800d408c | ja_mdb | 98 | 184 |
| usa | DDR USA | 811008 B | 80017a9c | 800d53f8 | ua_mdb | 35 | 61 (+ MOV/D30F_8S.SBS) |
| euro | Dancing Stage EuroMIX | 794624 B | 8001744c | 800d15b0 | ea_mdb | 45 | 78 |

Each stand-alone disc has an install CD (GAME.DAT = 16 MB onboard flash image, CARD.DAT = 16 MB
PC-card image) and a game CD (/DAT audio). Korea 2 is a single disc. USA has no CARD.DAT and no
PC card; everything it has fits in the onboard flash. The EuroMIX image is a single disc with no
CARD.DAT either.

EuroMIX is only a song donor here: its 8 own songs go to both games
([merge-plan.md](merge-plan.md#euromix-songs-2026-12-28)). It isn't in the engine comparisons below, and
none of the fixes were looked for in it.

Note: the disc labelled plain "3rdMIX" in `Source/` is the **Asia** release, not the Japanese
one. It already has S.S.R. mode, VIVID and the mode codes, the same as the Korean builds.

## Engines

Similarity of the programs (Jaccard index of 8-instruction sequences, with immediates and branch
targets masked so that relocated code still matches):

|  | 3rd | k1 | k2 | plus | usa |
|---|---|---|---|---|---|
| 3rd | – | .91 | .91 | .83 | .64 |
| k1 | .91 | – | **.99** | .84 | .65 |
| k2 | .91 | **.99** | – | .84 | .64 |
| plus | .83 | .84 | .84 | – | .67 |
| usa | .64 | .65 | .64 | .67 | – |

* **k1 and k2 are the same engine** (identical program size; k2 adds the nine new Korean songs and
  their records, and changes a few ratings, e.g. WA 2/2/6 → 3/3/6).
* **3rd (Asia)** is the parent of both Korean builds.
* **PLUS** is a 3rd-era engine with the S.S.R./VIVID code removed and a different mode table (below).
* **DDR USA is not the Korea 2 engine.** It shares only about 64 % of its code sequences with k2,
  less than with PLUS. It has its own global pointer and memory layout, no S.S.R. mode, no VIVID,
  no mode-code table, no PC card, and KIC/password strings the Korean builds don't have. It is a
  separate branch of the same family (closest relative: PLUS). Every patch for USA has to be found
  in USA's own code; the Korea 2 addresses don't carry over.

What each engine has (from strings, code tables and the fix-site search in `tools/fix3.py`):

| feature | 3rd | k1 | k2 | plus | usa |
|---|---|---|---|---|---|
| mode code table (◄◄◄►►►◄► S.S.R. / ◄◄►► 2nd / ◄►◄ 3rd) | 800104a8 | 8001083c | 8001083c | different table | none |
| VIVID code (◄►◄◄►►◄►) | yes | yes | yes | no | no |
| Left+Right play-style pop-up | yes | yes | yes | yes | yes (different code) |
| character-locked AMD remixes | 4 | 4 | 4 | 4 | none (2 of them are normal songs) |
| PC card (CARD.DAT) | yes | yes | yes | yes | no |
| checks the flash checksum at boot | yes | yes | no | yes | yes |
| boots on the SuperDisc without its cassette | no | no | yes | no | no |

### The PLUS mode table

PLUS's table at 0x8001083c has three entries: ►►► → 1, ◄◄ → 0, ◄►◄ → 2. In PLUS's records the
2ndMIX songs have bit 0, the 3rdMIX songs bit 1 and the PLUS-only and Korean songs bit 2, so mode
2 in PLUS is the PLUS song set, not S.S.R. (decoded from the code; not checked in MAME).

## What 3rdMIX PLUS changed

Compared with the 3rdMIX (Asia) disc it is built on:

* **Songs added (17):** 10 new: BUMBLE BEE (bumb), GIMME GIMME GIMME (gimm), HERO (KCP DISCOTIQUE
  MIX) (kher), TRIP MACHINE (luv mix) (luvm), think ya better D (thin), LOVE THIS FEELIN' (this),
  AFTER THE GAME OF LOVE (afte), CUTIE CHASER (cuti), DROP THE BOMB (theb), La Senorita Virtual
  (virt); and the 7 Korean songs from Ver.KOREA: WA, TELL ME TELL ME, BU DAM, BYUL, FACE, SUNG SUK,
  BA KKWO (group 251).
* **Song removed:** STRICTLY BUSINESS (stri): the record is kept but flagged removed, with
  "* sorry *" in its data.
* **Modes:** S.S.R. mode and VIVID are gone; the mode table is reworked (above) so the third mode
  is the PLUS song set. The availability bits of every record were rewritten to match.
* **Charts:** some charts changed (for example AFRONOVA's background chart file is a different
  size). The 2ndMIX songs have no single MANIAC rating in either 3rd or PLUS; the Korean builds
  have them.
* **Program:** about 83 % code overlap with 3rd; the rest is the mode/skin rework and the new
  song plumbing. CD audio grows from 152 to 184 files.

So "added some charts and songs" is right, plus the loss of S.S.R./VIVID and STRICTLY BUSINESS.

## Song matrix

Generated by `python tools/songmatrix.py --md` (CSV with ratings and raw flags:
`Source/out/songmatrix.csv`). Cells: which modes list the song (`2` 2ndMIX, `3` 3rdMIX, `S` S.S.R.,
or in PLUS its third mode), `c` character-locked, `x` record kept but removed, `-` not on the disc.
System records (instruction, title movie, name entry and so on) and EuroMIX's two nonstop courses are
left out. In the euro column the `c` isn't an AMD character lock: it only means the record has one of the
same flag bits set, and what EuroMIX uses them for wasn't looked into.

106 distinct songs across the six discs (98 on the five 3rdMIX-era discs):

| disc | songs | missing from the union | only on this disc |
|---|---|---|---|
| 3rd | 72 | 34 | – |
| k1 | 72 | 34 | – |
| k2 | 81 | 25 | the 9 new Korean songs (kor2 kor5 kor6 kor7 kor8 kor9 kora korc kord) |
| plus | 89 (88 playable) | 17 | afte bumb cuti gimm kher theb thin virt |
| usa | 26 | 80 | – |
| euro | 34 | 72 | sogo word more vide magi much rush iwil |

Korea 2 is missing: cans, etup, love, stom, tubt, upan, xana (on 3rd and PLUS) and the 10 PLUS
songs (afte bumb cuti gimm kher luvm theb thin this virt), plus the 8 EuroMIX songs, which only EuroMIX has.
DDR USA is missing 80.

| code | title | 3rd | k1 | k2 | plus | usa | euro |
|---|---|---|---|---|---|---|---|
| afro | AFRONOVA | 3S | 3S | 3S | 3 | 3 | 3 |
| ajam | MAKE A JAM! | 2 | 2 | 2 | 2 | 3 | 3 |
| badg | BAD GIRLS | 2 | 2 | 2 | 2 | - | - |
| boom | BOOM BOOM DOLLAR | 2 | 2 | 2 | 2 | - | - |
| boys | BOYS | 2 | 2 | 2 | 2 | 2 | - |
| bril | BRILLIANT 2U | 2 | 2 | 2 | 2 | 3 | - |
| bril2 | BRILLIANT 2U(Orchestra) | 2 | 2 | 2 | 2 | - | - |
| butt | butterfly | 2 | 2 | 2 | 2 | - | - |
| cans | IF YOU CAN SAY GOODBYE | 3S | - | - | 3 | - | - |
| capt | CAPTAIN JACK | 3S | 3S | 3S | 3 | - | 3 |
| clea | PARANOiA KCET(clean mix) | 2 | 2 | 2 | 2 | 3 | 3c |
| damd | DAM DARIRAM | 3S | 3S | 3S | 3 | - | 3 |
| dead | DEAD END | 3S | 3S | 3S | 3 | 3 | 3 |
| dgen | gentle stress(AMD SEXUAL MIX) | 3Sc | 3Sc | 3Sc | 3Sc | - | - |
| dgra | GRADIUSIC CYBER(AMD G5 MIX) | 3Sc | 3Sc | 3Sc | 3Sc | - | - |
| djam | Jam Jam Reggae(AMD SWING MIX) | 3Sc | 3Sc | 3Sc | 3Sc | 3 | 3c |
| dluv | LUV TO ME(AMD MIX) | 3Sc | 3Sc | 3Sc | 3Sc | 3 | 3 |
| doit | DO IT ALL NIGHT | 3S | 3S | 3S | 3 | - | 3 |
| dubi | DUB-I-DUB | 2 | 2 | 2 | 2 | 2 | 3 |
| dyna | DYNAMITE RAVE | 3S | 3S | 3S | 3 | 3 | 3 |
| elri | EL RITMO TROPICAL | 2 | 2 | 2 | 2 | 2 | 3 |
| endo | END OF THE CENTURY | 3S | 3S | 3S | 3 | 3 | 3 |
| etup | GET UP | 3S | - | - | 3 | - | - |
| flas | FLASHDANCE(WHAT A FEELING) | 3S | 3S | 3S | 3 | - | - |
| foll | FOLLOW THE SUN | 3S | 3S | 3S | 3 | - | - |
| getu | GET UP'N MOVE | 2 | 2 | 2 | 2 | - | - |
| have | HAVE YOU NEVER BEEN MELLOW | 2 | 2 | 2 | 2 | - | - |
| hboo | BOOM BOOM DOLLAR(K.O.G G3 MIX) | 3S | 3S | 3S | 3 | - | - |
| hbut | butterfly(UPSWING MIX) | 3S | 3S | 3S | 3 | - | - |
| hero | HERO | 2 | 2 | 2 | 2 | - | - |
| holi | HOLIDAY | 3S | 3S | 3S | 3 | - | 3 |
| ibel | I believe in miracles | 2 | 2 | 2 | 2 | 2 | - |
| ifyo | IF YOU WERE HERE | 2 | 2 | 2 | 2 | - | - |
| imth | LET THEM MOVE | 3S | 3S | 3S | 3 | 3 | 3c |
| inth | IN THE NAVY '99 | 3S | 3S | 3S | 3 | - | - |
| iton | IT ONLY TAKES A MINUTE | 3S | 3S | 3S | 3 | - | - |
| keep | KEEP ON MOVIN' | 3S | 3S | 3S | 3 | 3 | 3 |
| kung | KUNG-FU FIGHTING | 2 | 2 | 2 | 2 | - | 3 |
| lase | La Senorita | 3S | 3S | 3S | 3 | 3 | 3 |
| lets | LET'S GET DOWN | 2 | 2 | 2 | 2 | - | - |
| litt | LITTLE BITCH | 2 | 2 | 2 | 2 | - | - |
| love | LOVE | 2 | - | - | 2 | - | - |
| make | MAKE IT BETTER | 2 | 2 | 2 | 2 | 3 | - |
| make2 | MAKE IT BETTER(So-REAL Mix) | 2 | 2 | 2 | 2 | - | - |
| mrwo | MR.WONDERFUL | 3S | 3S | 3S | 3 | - | - |
| myfi | MY FIRE(UKS Remix) | 2 | 2 | 2 | 2 | - | - |
| nove | 20,NOVEMBER(D.D.R. version) | 3S | 3S | 3S | 3 | 3 | 3c |
| ohni | OH NICK PLEASE NOT SO QUICK | 3S | 3S | 3S | 3 | - | - |
| oper | OPERATOR | 3S | 3S | 3S | 3 | - | - |
| para | PARANOiA | 2 | 2 | 2 | 2 | - | - |
| para2 | PARANOiA MAX(DIRTY MIX) | 2 | 2 | 2 | 2 | - | - |
| puty | PUT YOR FAITH IN ME | 2 | 2 | 2 | 2 | 3 | - |
| puty2 | PUT YOR FAITH IN ME(Jazzy) | 2 | 2 | 2 | 2 | - | - |
| race | THE RACE | 3S | 3S | 3S | 3 | - | - |
| rebi | PARANOiA Rebirth | 3S | 3S | 3S | 3 | 3 | 3 |
| rock | ROCK BEAT | 3S | 3S | 3S | 3 | - | - |
| sile | Silent Hill | 3S | 3S | 3S | 3 | 3 | 3 |
| smok | SMOKE | 2 | 2 | 2 | 2 | - | - |
| soma | SO MANY MEN | 3S | 3S | 3S | 3 | 2 | 3 |
| sptr | SP-TRIP MACHINE(JUNGLE MIX) | 2 | 2 | 2 | 2 | - | - |
| star | AM-3P | 2 | 2 | 2 | 2 | - | - |
| stom | stomp to my beat | 2 | - | - | 2 | 2 | 3 |
| stri | STRICTLY BUSINESS | 2 | 2 | 2 | x | - | - |
| that | THAT'S THE WAY(I LIKE IT) | 2 | 2 | 2 | 2 | - | - |
| trip | TRIP MACHINE | 2 | 2 | 2 | 2 | 3 | - |
| tubt | TUBTHUMPING | 2 | - | - | 2 | - | 3 |
| turn | TURN ME ON | 3S | 3S | 3S | 3 | - | - |
| upan | GET UP AND DANCE | 3S | - | - | 3 | - | - |
| upsi | UPSIDE DOWN | 3S | 3S | 3S | 3 | - | - |
| volf | VOL.4 | 3S | 3S | 3S | 3 | - | - |
| wond | WONDERLAND(UKS Mix) | 3S | 3S | 3S | 3 | - | - |
| xana | XANADU | 3S | - | - | 3 | - | - |
| bak8 | BA KKWO | - | 3S | 3S | S | - | - |
| bud4 | BU DAM | - | 3S | 3S | S | - | - |
| bye5 | BYUL | - | 3S | 3S | S | - | - |
| fac6 | FACE | - | 3S | 3S | S | - | - |
| sen7 | SUNG SUK | - | 3S | 3S | S | - | - |
| tel3 | TELL ME TELL ME | - | 3S | 3S | S | - | - |
| waa1 | WA | - | 3S | 3S | S | - | - |
| kor2 | GAGAAI | - | - | 3S | - | - | - |
| kor5 | ROSE | - | - | 3S | - | - | - |
| kor6 | HOGISIM | - | - | 3S | - | - | - |
| kor7 | SHOCK | - | - | 3S | - | - | - |
| kor8 | STARIAN | - | - | 3S | - | - | - |
| kor9 | GYOUNG GO | - | - | 3S | - | - | - |
| kora | BEAUTIFUL 21C | - | - | 3S | - | - | - |
| korc | GIMME GIMME | - | - | 3S | - | - | - |
| kord | MASK TIME | - | - | 3S | - | - | - |
| afte | AFTER THE GAME OF LOVE | - | - | - | S | - | - |
| bumb | BUMBLE BEE | - | - | - | S | - | - |
| cuti | CUTIE CHASER | - | - | - | S | - | - |
| gimm | GIMME GIMME GIMME | - | - | - | S | - | - |
| kher | HERO (KCP DISCOTIQUE MIX) | - | - | - | S | - | - |
| luvm | TRIP MACHINE(luv mix) | - | - | - | 2S | 3 | 3c |
| theb | DROP THE BOMB | - | - | - | S | - | - |
| thin | think ya better D | - | - | - | 2S | - | - |
| this | LOVE THIS FEELIN' | - | - | - | 2S | 3 | 3c |
| virt | La Senorita Virtual | - | - | - | S | - | - |
| iwil | I Will Survive | - | - | - | - | - | 3c |
| magi | Magic Alec Presents Resonance | - | - | - | - | - | 3c |
| more | MORE THAN THIS'99 | - | - | - | - | - | 3c |
| much | (Mucho Mambo)Sway | - | - | - | - | - | 3c |
| rush | Rushing | - | - | - | - | - | 3c |
| sogo | So Good | - | - | - | - | - | 3c |
| vide | Video Killed The Radio Star | - | - | - | - | - | 3c |
| word | Word Up | - | - | - | - | - | 3c |

## How the stock images boot

The flash image starts with a small loader at offset 0x800 that opens `/cdrom/game.dat` (stand-alone
discs). The game program opens `/CARD.DAT` for the card image and `/DAT/Dnnnn.DAT` for audio. On
the SuperDisc DVD these strings are rewritten (Korea 2: `/cdrom/IN/3KG`, `/IN/3KC`, `/3KV/`). A stock
image put on a SuperDisc unchanged stops with "ERROR 118 Config file error
FILE=/iffs/s573/config.dat" because the loader can't find game.dat; `tools/testdisc.py` now
rewrites both names (`tools/lib/retarget.py`) and reseals the checksum.

### Flash checksum

Every image carries a checksum file ("C1", 8 KB at 0xFE0000: a 16-bit sum per 128 KB block and
byte lane, onboard and card). 3rdMIX Asia, Ver.KOREA, PLUS and USA check it **at boot**; a patched
image that isn't resealed stops with ERROR 147 (Asia, Ver.KOREA) or ERROR 177 (PLUS, USA)
"Checksum error" and lists the bad flash chips (in MAME: 31M and 27M, the chips holding the loader
and the program). Korea 2 doesn't stop: the stand-alone Korea 2 image already has three bad blocks
and boots. The SuperDisc DVD's own PLUS image also has bad blocks; it has a different boot shell, and
whether that shell checks the sums was not tested (our PLUS build from it is resealed).
The tools here reseal (`tools/lib/reseal.py`): they rewrite
the sums and balance the last block with the last 1 KB of 0xFF padding before the file table
(0xFE3C00–0xFE4000), which is free on all six discs. USA's header has a card block count of 0.

### Security cassette

On the SuperDisc only Korea 2's own image boots without a cassette (its flash boot shell has no
cassette check), and so does the SuperDisc DVD's PLUS image. The stand-alone 3rdMIX Asia,
Ver.KOREA, PLUS and USA images stop with "ERROR 120 Cassette is not installed": they need their own
security cassettes, and this project doesn't patch that check. That's why the discs are built
from Korea 2 and from the DVD's PLUS image.
