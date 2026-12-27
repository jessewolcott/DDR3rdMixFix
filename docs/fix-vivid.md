# Fix 3: VIVID arrows by default

`python tools/fix3.py apply --version k2 --fix vivid --out Source/out/k2_vivid`

The build applies this fix for you (`tools/merge3.py`, see [getting-started.md](getting-started.md)). The command above patches the stock image on its own, for testing; give it its own `--out` folder so it doesn't overwrite the merged build in `Source/out/k2`. Every site, per version: [address-reference.md](address-reference.md).

## How it works (Korea 2)

Player options are a word at player block + 0x4c (P1: 0x800d5afc). Bits 0–1 are the appearance
(NORMAL/HIDDEN/SUDDEN/STEALTH), bit 2 LITTLE, **bits 4–5 the arrow skin**: 0 = FLAT, 1 = coloured.
Coloured means the normal arrows in 2ndMIX/3rdMIX mode and VIVID in S.S.R. mode. That is why the
two codes share one bit: FLAT (◄◄◄►►►) only works when the mode is not 2, VIVID (◄►◄◄►►◄►) only
when it is 2.

Select Music codes are ASCII strings at 0x80015540 ("LRLLRRLR>1" is VIVID for P1, lowercase
copies for P2), with a pointer table at 0x800bdd58 and a value table at 0x80015618; the handler is
in the function at 0x80082e84 (VIVID toggles 0x10 at 0x800834d4). Both skin codes are refused in
UNISON (style 8 or 9 at +0x46).

The skin bit is set when a credit starts, at 0x80023390–0x800233c4:

```
80023398  ...                      ; v0 = mode
800233a0  xori  v0,v0,2            ; 38420002
800233a4  sltu  v0,zero,v0         ; 0002102b   v0 = (mode != 2)
...       sll 4, or into +0x4c     ; FLAT in S.S.R., coloured otherwise
```

## The patch

| Korea 2 address | stock | patched |
|---|---|---|
| 800233a0 | `xori v0,v0,2` | `li v0,1` 24020001 |
| 800233a4 | `sltu v0,zero,v0` | nop |

The bit is now always 1: VIVID in S.S.R. mode, normal arrows in 3rdMIX/2ndMIX (as before). The
FLAT and VIVID codes still toggle it, so a player can still get FLAT in S.S.R. by entering the
VIVID code. Also found in Ver.KOREA (80023288/8002328c) and 3rd Asia (80022954/80022958); PLUS and
USA have no VIVID skin.

## Verified in MAME (Korea 2)

* Options word 0x800d5afc is 0x10 from the first Start and stays 0x10 in S.S.R. mode; the select
  music screen shows the VIVID label, and the gameplay arrows are the VIVID skin
  (`Source/review/k2_3_vivid.png`). In stock S.S.R. mode the arrows are FLAT and the label only
  appears after the code (`Source/runs/k2stock/viv_cmp.png`).
* In 3rdMIX mode (◄►◄) the word becomes 0x50 at mode select, the same as stock.

Not checked: entering the VIVID code on the patched build (it should switch to FLAT).

Ver.KOREA: boots in S.S.R. with the VIVID label and VIVID arrows (`Source/review/k1_fixes.png`).
3rdMIX Asia: patched, not booted.

## VIVID on DDR USA and 3rdMIX PLUS

USA and PLUS have **no VIVID skin at all**: their programs contain the strings "NORMAL" and "FLAT"
but not "VIVID", and the skin-select code (the `(mode != 2)` logic patched by this fix on the other
discs) is absent — those builds have no S.S.R. mode, which is the only mode VIVID ever applied to.

So "make VIVID the default on USA/PLUS" is not a one-bit flip. Their default arrows are already the
standard **NORMAL colored** arrows (not FLAT).

## Porting VIVID to USA and PLUS (not done)

Left for now, by decision (2026-12-26). This is what a port would need.

**The textures are already the same.** The step arrows are one 16-colour texture, `arrow_16`. The
program binds it by name through `data/all/texbind.bin`, from `data/back/game/arrow_16.cmt`:

| version | `arrow_16.cmt` (LZ) | unpacked |
|---|---|---|
| Korea 2 | 1352 B | 4160 B |
| DDR USA | 1352 B, byte-identical to Korea 2 | 4160 B |
| 3rdMIX PLUS | 1354 B | 4160 B; differs from Korea 2 only in 8 header bytes (12–15, 56–59) |

No texbind on any of the three has a separate VIVID, FLAT or LITTLE texture. So VIVID is not a
texture on Korea 2. It is a colouring choice made in code, when the arrows are drawn:

* the arrow-skin bits 4–5 of the options word, combined with mode == 2 (S.S.R.);
* plus Korea 2's Select Music code table entry for "VIVID" (strings at 0x800138d4, handler in
  0x80082e84).

USA and PLUS have the FLAT and LITTLE strings but no VIVID string, and no S.S.R. mode.

**A texture swap would do nothing.** The texture is already identical, so the port is code:

1. Find, in Korea 2, the arrow-draw path that reads skin bits 4–5 and the mode, and see what VIVID
   changes. Likely candidates: the colour per beat, the palette row, or the UV offset in
   `arrow_16`.
2. Find the same draw function in USA and PLUS. `fix3.locate` matches Korea 2 code by pattern.
   Then find where their NORMAL/FLAT choice is made.
3. Add the VIVID branch to that function there, forced on, in a code cave or an appended block,
   the way `merge3.py` appends its entry stub. The Select Music code and the VIVID label can be
   left out: the request is VIVID by default, not a selectable option.
4. Compare in MAME against Korea 2's VIVID screenshots (`Source/review/k2_3_vivid.png`).

**Risks.**
* If VIVID also depends on S.S.R.-only data (a palette in an S.S.R. background set, for example),
  that data has to be carried over too.
* PLUS's 8 differing header bytes may be a different palette or CLUT position, so a colour
  change that works on USA may look wrong on PLUS.
* Arrow drawing runs every frame. A mistake there shows up as broken notes in every song, not as
  a clean error.

**Effort.**
* Step 1 is most of the work: a reverse-engineering session on Korea 2's draw code, with RAM and
  VRAM watch points in MAME, likely a day.
* Each port after that is small, a few instructions, plus MAME verification on each version.
* USA can only be tested once it boots (it is on hold).
