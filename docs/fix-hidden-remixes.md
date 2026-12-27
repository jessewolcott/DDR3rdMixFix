# Fix 4: AMD remixes without the character requirement

`python tools/fix3.py apply --version k2 --fix hidden --out Source/out/k2_hidden`

The build applies this fix for you (`tools/merge3.py`, see [getting-started.md](getting-started.md)). The command above patches the stock image on its own, for testing; give it its own `--out` folder so it doesn't overwrite the merged build in `Source/out/k2`. Every site, per version: [address-reference.md](address-reference.md).

## How it works (Korea 2)

Song availability is decided per record by the function at 0x8008be48 (it loops over at most 0x78 =
120 records). The flag word at record + 0xc:

| bit | meaning |
|---|---|
| 0x1 / 0x2 / 0x4 | listed in mode 0 (2ndMIX) / 1 (3rdMIX) / 2 (S.S.R.) |
| 0x8 | stage condition |
| 0x10 | needs character pair 0 or 4: gentle stress (AMD SEXUAL MIX), flags 0x16 |
| 0x20 | pair 1 or 5: LUV TO ME (AMD MIX), flags 0x26 |
| 0x80 | pair 2 or 6: GRADIUSIC CYBER (AMD G5 MIX), flags 0x86 |
| 0x40 | pair 3 or 7: Jam Jam Reggae (AMD SWING MIX), flags 0x46 |
| 0x400 | removed |
| 0x1000 | hidden |

The chosen pair is the byte at 0x800d5abd (0–7; pairs n and n+4 unlock the same song, matching the two
character pairs listed for each remix). Pair 0 is BOLDO & TRACY, the default (the stock run with that pair shows gentle stress);
which pair number is which of the other characters was not checked. Each character test is:

```
8008bf5c  lb   v1,0xd(s1)      ; chosen pair
8008bf64  beqz v1,ok           ; pair 0 always passes the first test
8008bf68  li   v0,4
8008bf6c  bne  v1,v0,reject    ; not the other pair either: skip the song  <- nop
```

The flag at 0x800d5ac4 skips all four tests (it is also what opens the play-style pop-up); it is
not set in normal play.

## The patch

NOP the four `bne` rejects. Found by pattern in every version that has the remixes:

| version | addresses |
|---|---|
| Korea 2 | 8008bf6c 8008bfa0 8008bfd4 8008c008 |
| Ver.KOREA | 8008be54 8008be88 8008bebc 8008bef0 |
| 3rd (Asia) | 8008bd94 8008bdc8 8008bdfc 8008be30 |
| PLUS | 8008bba8 8008bbdc 8008bc10 8008bc44 |

The songs keep their mode bits (3rdMIX and S.S.R.), so they show in those modes for every
character. DDR USA has no character-locked songs: Jam Jam Reggae and LUV TO ME are ordinary songs
there and the other two aren't on the disc.

## Verified in MAME (Korea 2)

![The four AMD remixes on the wheel](images/amd-remixes.png)

*The fixed build's S.S.R. wheel with the default character pair: gentle stress, Jam Jam Reggae,
LUV TO ME and GRADIUSIC CYBER. Rightmost: stock with the same pair, which shows only gentle
stress.*


All four remixes are on the S.S.R. wheel with the default character (BOLDO & TRACY):
`Source/review/k2_4_hidden_amd.png`. Stock with the same character shows only gentle stress.

Not checked: playing one of them to the end, or the 3rdMIX-mode wheel.

Ver.KOREA: LUV TO ME (AMD MIX) is on the wheel with the default character; PLUS (SuperDisc-image
base): gentle stress and Jam Jam Reggae are on the wheel and Jam Jam Reggae was played
(`Source/review/k1_fixes.png`, `Source/review/plus_fixes.png`). 3rdMIX Asia: patched, not booted.
