# Fix 1: boot in S.S.R. mode; 3rdMIX mode behind a code

`python tools/fix3.py apply --version k2 --fix ssr --out Source/out/k2_ssr`

The build applies this fix for you (`tools/merge3.py`, see [getting-started.md](getting-started.md)). The command above patches the stock image on its own, for testing; give it its own `--out` folder so it doesn't overwrite the merged build in `Source/out/k2`. Every site, per version: [address-reference.md](address-reference.md).

## How the mode works (Korea 2)

* The game mode is one byte at **0x800d5abc** (scene block 0x800d5ab0 + 0xc):
  0 = 2ndMIX (green UI), 1 = 3rdMIX (stock default), 2 = STEP STEP REVOLUTION / S.S.R. (red UI,
  TOUGH difficulty, its own title logo and ranking).
* The codes are entered on the title screen that appears after the first Start (scene 0x17,
  "Press ◄◄►► to play 2ndMIX"), with the cabinet **menu buttons**, not the pads: ◄ is input bit
  0x20, ► is 0x40. Input words: P1 held at 0x800d5468, P1 new presses at 0x800d5470.
* The code table is at **0x8001083c**: `00 00 00 01 01 01 00 01 ff 02` (◄◄◄►►►◄► → 2),
  `00 00 01 01 ff 00` (◄◄►► → 0), `00 01 00 ff 01` (◄►◄ → 1); 0 = ◄, 1 = ►, `ff` ends the code and
  the next byte is the mode. The matcher runs in the function around 0x8001d6bc–0x8001d7a8 and
  stores the mode at 0x8001d620 (`sb v0,0xc(s0)`).
* Because the ◄►◄ code already sets mode 1, no new code is needed: after the patch ◄►◄ is the
  "original mode" code, ◄◄►► still gives 2ndMIX and ◄◄◄►►►◄► still gives S.S.R.
  That is this fix on its own. The merged build has no 2ndMIX mode: there ◄◄►► gives S.S.R. too, and
  the title prompt is gone:
  [merge-plan.md](merge-plan.md#one-alphabetical-wheel-2026-12-28).

## The patch

Every place that resets the mode to 1 now resets it to 2. Writers were found with a MAME debugger
watchpoint on 0x800d5abc (`wp 800d5abc 1` in a sequence file, `--debug`).

| Korea 2 address | stock | patched | where |
|---|---|---|---|
| 8001d8ac | `li v0,1` 24020001 | `li v0,2` 24020002 | title idle reset |
| 8001dee8 | `move v0,a2` 00c01021 | `li v0,2` 24020002 | per-credit init (its callers pass 1) |
| 8001e55c | `li v1,1` 24030001 | `li v1,2` 24030002 | title entry |
| 800206a4 | `li v0,1` 24020001 | `li v0,2` 24020002 | attract / title setup |
| 800202ac | `li v0,1` 24020001 | `li v0,2` 24020002 | attract loop entry |
| 80020e30 | `li v0,1` 24020001 | `li v0,2` 24020002 | ranking after game over |

The last two were found after the first test: after a game over the ranking screen put the mode
back to 1, so the attract loop showed 3rdMIX until the next credit.

The same six sites are found by pattern in the other versions (`tools/fix3.py list`):
3rd (Asia) 8001ced8 8001d514 8001db80 8001fde8 8001f9f0 800204f8; Ver.KOREA 8001d794 8001ddd0
8001e444 8002058c 80020194 80020d18. PLUS and USA have no S.S.R. mode, so the fix doesn't apply.

## Verified in MAME (Korea 2, `Source/runs/k2u_fix`)

![Stock title vs S.S.R. by default](images/ssr-default-boot.png)

*Left to right: stock Korea 2's title (3rdMIX mode); the fixed build's title, in S.S.R. mode from
boot; its Select Music with no code entered (red, S.S.R.); Select Music in 3rdMIX mode (blue) after
◄►◄. Taken on the current 106-song build.*


* Mode byte is 2 from boot; title shows the STEP STEP SSR REVOLUTION logo; select music is red
  with the SSR badge and TOUGH (`Source/review/k2_1_ssr_default.png`, run `play`).
* ◄►◄ (B X B in the harness) on the title sets the mode to 1 at t=114.18; the game then runs in
  3rdMIX (blue UI, SOFT), run `play3rd`.
* Stock baseline (`Source/runs/k2u_stock/play`) stays in 3rdMIX.
* With all six sites the mode stays 2 through a failed stage, game over, the ranking and the
  attract loop to t=300 s; the watchpoint shows every writer storing 2 (`Source/runs/k2fix2/long`,
  `error.log`). The first build (four sites) went 2 → 1 at the ranking screen.

Not checked: ◄◄►► on the patched build (the code table is untouched, and it worked on stock);
two-player starts.

3rdMIX Asia and Ver.KOREA: the patch sites are found, but they weren't booted (their stand-alone
images need their own cassettes).
