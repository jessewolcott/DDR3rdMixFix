# Fix 2: play-style pop-up without holding Left+Right

`python tools/fix3.py apply --version k2 --fix style --out Source/out/k2_style`

The build applies this fix for you (`tools/merge3.py`, see [getting-started.md](getting-started.md)). The command above patches the stock image on its own, for testing; give it its own `--out` folder so it doesn't overwrite the merged build in `Source/out/k2`. Every site, per version: [address-reference.md](address-reference.md).

## How it works (Korea 2)

The start handler is the function at 0x800235c0. Player 1's state byte is 0x800d5acc (player
block 0x800d5ab0 + 0x1c; player 2 is 0x615c further on): 1 = Start pressed, 2 = single without
pop-up, 3 = pop-up open. When player 1 starts alone:

```
80023750  lhu   v1,0(v0)          ; P1 held buttons
80023758  andi  v0,v1,0x40        ; ► menu button held?
8002375c  beqz  v0,8002376c
80023760  andi  v0,v1,0x20        ; ◄ menu button held?
80023764  bnez  v0,8002377c       ; both: open the pop-up
8002376c  lb    v0,0x14(s6)       ; flag 0x800d5ac4 (also opens it)
80023774  beqz  v0,80023870       ; neither: plain single, no pop-up   <- patched to nop
8002377c  jal   8007d90c          ; open the pop-up (drawn by 80078834)
80023784  li    v0,3 / sb v0,0x1c(s1)
```

The "Left and Right" in the manual are the menu buttons (bits 0x40 and 0x20), not the pad arrows.

## The patch

| version | address | stock | patched |
|---|---|---|---|
| Korea 2 | 80023774 | `beqz v0,80023870` 1040003e | nop |
| Ver.KOREA | 8002365c | same branch | nop |
| 3rd (Asia) | 80022d28 | same branch | nop |
| PLUS | 80023884 | same branch | nop |
| USA | 800237ec | `beqz` 1040003c | nop |

`tools/fix3.py` finds the branch by pattern (the 0x40/0x20 test followed by `lb v0,0x14(s6)` and
`beqz`), so it works on every version. With the branch gone the code always falls into the pop-up
path. The pop-up's own timer and default (SINGLE) are unchanged, so a player who just presses Start
twice still gets single.

The second start path (0x800237e0, used when the other player has already started) is left stock:
there the style is decided by the two players.

## Verified in MAME (Korea 2)

* Pressing Start once with nothing held: player state 1 → 3 at t=114.6 and the PLAY OPTION pop-up
  (SINGLE / UNISON / VERSUS / DOUBLE, 10-second timer) is on screen
  (`Source/review/k2_2_play_style.png`). Stock goes 1 → 9 (straight to character select).
* Start again chooses SINGLE and the game carries on to character and mode select.

Other versions: PLUS (SuperDisc-image base) opens the pop-up on a plain Start too
(`Source/review/plus_fixes.png`). The patch sites are also found in 3rdMIX Asia, Ver.KOREA and USA,
which weren't booted (their stand-alone images need their own cassettes).
