# FAQ

Contents:

- [Does it work on a real cabinet?](#does-it-work-on-a-real-cabinet)
- [What do I need on the cabinet?](#what-do-i-need-on-the-cabinet)
- [Can I download the discs?](#can-i-download-the-discs)
- [Why isn't DDR USA included?](#why-isnt-ddr-usa-included)
- [Why only Korea2 and PLUS, not 3rdMIX or Ver.KOREA?](#why-only-korea2-and-plus-not-3rdmix-or-verkorea)
- [Why don't the added songs save scores?](#why-dont-the-added-songs-save-scores)
- [Why does PLUS get fewer fixes?](#why-does-plus-get-fewer-fixes)
- [How do I change the song wheel timer?](#how-do-i-change-the-song-wheel-timer)
- [How do I leave out a fix?](#how-do-i-leave-out-a-fix)
- [How do I get 3rdMIX mode (or FLAT arrows) back?](#how-do-i-get-3rdmix-mode-or-flat-arrows-back)
- [How do I get the stock game back?](#how-do-i-get-the-stock-game-back)
- [Do I have to leave the disc in?](#do-i-have-to-leave-the-disc-in)
- [Which disc should I burn?](#which-disc-should-i-burn)
- [Can I switch games on the omni disc?](#can-i-switch-games-on-the-omni-disc)
- [The song wheel is slow to play previews. Can it be faster?](#the-song-wheel-is-slow-to-play-previews-can-it-be-faster)
- [Can I use a new disc with a game I installed from an older one?](#can-i-use-a-new-disc-with-a-game-i-installed-from-an-older-one)
- [Why do the audio files have names like `0.0`?](#why-do-the-audio-files-have-names-like-00)
- [What order are the songs in?](#what-order-are-the-songs-in)
- [Where did 2ndMIX mode go?](#where-did-2ndmix-mode-go)
- [Will my memory card scores survive a new build?](#will-my-memory-card-scores-survive-a-new-build)
- [Have all the added songs been played?](#have-all-the-added-songs-been-played)
- [Can I add songs from other mixes?](#can-i-add-songs-from-other-mixes)
- [Is any Konami data in this repo?](#is-any-konami-data-in-this-repo)
- [Something went wrong. Where do I look?](#something-went-wrong-where-do-i-look)

## Does it work on a real cabinet?

Yes. It's been tested on a real machine, with no issues found. The detailed checks in these docs are from MAME, on
DDRShine's `ddrshine` machine (a 573 with the digital I/O board, a 32 MB PC card and no cassette). BOOT INSTALLED on
the disc's menu needed a change on December 30 that has only run in MAME so far. If the graphical menu gives
trouble, rebuild with `python tools/disc/build3rdfix.py --text-menu`. Please report problems on GitHub's issue
tracker. ([installer.md](installer.md#open-questions))

## What do I need on the cabinet?

A System 573 with the digital I/O board, a CD drive, and a 32 MB PC card in slot 2 (both games
write to it). No security cassette: the SuperDisc installer doesn't check for one, and the Korea2
and DVD PLUS images boot without one. ([installer.md](installer.md#burn-and-install-on-a-cabinet))

## Can I download the discs?

No. The repo has tools and documentation only, and the discs are never hosted anywhere. You build
them from your own 3rdMIX-era discs and your own SuperDisc DVD.
([getting-started.md](getting-started.md))

## Why isn't DDR USA included?

Its boot program requires DDR USA's own security cassette, and the SuperDisc setup these discs are
made for doesn't have one. This project doesn't patch cassette checks, so USA is on hold. It's
also a different engine, so the merge would need porting and its charts may need converting.
([boot-usa.md](boot-usa.md))

## Why only Korea2 and PLUS, not 3rdMIX or Ver.KOREA?

The stand-alone 3rdMIX (Asia), Ver.KOREA and PLUS images all need their own cassettes. Korea2's
image boots without one, and so does the PLUS image on the SuperDisc DVD. Between them, Korea2 and
PLUS cover every 3rd-era song, so nothing is lost. `fix3.py` still finds the fix sites in 3rdMIX and
Ver.KOREA ([address-reference.md](address-reference.md)).

## Why don't the added songs save scores?

The game keeps scores in a table indexed by song number, with 80 slots on Korea2. Most
added songs get numbers above the stock ones (85-107 on Korea2, 95-107 on PLUS), past the end of that table.
The game checks the number before it saves, so these songs play normally and just don't record a
score, the same way Korea2's own Korean songs already worked. A few
EuroMIX songs use numbers the build left free in the middle (73 and 75 on Korea2; 35, 36, 49 and 53
on PLUS), because the ring's mini jackets stop at 107; nothing in either program names those numbers.
Whether those few keep their scores after a power cycle wasn't tested. ([merge-plan.md](merge-plan.md#where-each-added-song-came-from))

## Why does PLUS get fewer fixes?

PLUS has no S.S.R. mode and no VIVID arrows, so there's nothing to make the default. It gets the
play-style pop-up, the AMD remixes and the 60 s timer. Porting VIVID to PLUS would mean new drawing
code, not a setting. ([fix-vivid.md](fix-vivid.md#porting-vivid-to-usa-and-plus-not-done))

## How do I change the song wheel timer?

`merge3.py` applies the timer fix with `fix3.py`'s default, `TIMER_SECONDS = 60` near the top of
`tools/fix3.py`. To build with another length, change that number (1-99) and rebuild:

```
python tools/merge3.py k2
python tools/merge3.py plus
python tools/disc/build3rdfix.py
```

Check `Source/out/k2/patches.txt`: the `update: seconds shown` line's new word is `0x2402` followed
by 30 × N + 29 in hex (60 s: `24020725`).

Patching an existing output again with `fix3.py apply --seconds N --base-g Source/out/k2/GAME.DAT`
doesn't work: the timer words are no longer stock (fix3 stops on the old-word check), and the
checksum's spare bytes are already used. `merge3.py --no-fixes` doesn't help either, since it
still reseals its output. Always rebuild from the stock images.

The limits: 1-99 seconds (the counter has two digits), and the game's 2 s / 3 s pauses stay, so an
idle wheel runs N + 2 s. ([wheel-timer.md](wheel-timer.md#the-60-s-patch))

## How do I leave out a fix?

Edit the fix list in `tools/merge3.py` `main()` (`{"k2": ["ssr", "style", "vivid", "hidden",
"timer"], "plus": ["style", "hidden", "timer"]}`), then rerun the merge and the disc build. With
`--no-fixes` you get the merge alone.

## How do I get 3rdMIX mode (or FLAT arrows) back?

In game, no rebuild needed:

- **3rdMIX mode:** ◄►◄ on the menu buttons at the title screen, before the second Start. There is
  no 2ndMIX mode any more: its songs are on the main wheel. ([fix-ssr-default.md](fix-ssr-default.md))
- **FLAT arrows in S.S.R. mode:** enter the VIVID code (◄►◄◄►►◄►) on Select Music; it toggles the
  same bit back. ([fix-vivid.md](fix-vivid.md))
- **The play-style pop-up:** it has its own timer and defaults to SINGLE, so pressing Start twice
  plays single as before.

## How do I get the stock game back?

Reinstall from a stock disc: set DIP 4 OFF and install from your original install disc (or the
SuperDisc). Nothing on the cabinet outside the flash and the PC card is changed. To build stock
versions of our discs (same folders and menu, no merge, no fixes), run
`python tools/disc/build3rdfix.py --stock`.

## Do I have to leave the disc in?

Yes. The install puts the program and data in flash, but the songs' audio is read from the disc
while you play ("NOW LOADING..."), the same as the stock games.

## Which disc should I burn?

| You want | Burn |
|---|---|
| The best 3rd-era game, with S.S.R. and VIVID | `DDR3rdKorea2Fix` |
| PLUS's look and modes | `DDR3rdPlusFix` |
| Both, switchable | `DDR3rdMixOmni` |

All three fit a 74-minute CD-R (225.6 MB, 225.6 MB, 374.0 MB). Either game's single disc or the
omni disc works as its song disc, since each game reads only its own folder.

## Can I switch games on the omni disc?

Yes: DIP 4 OFF, boot the disc, install the other entry, DIP 4 ON, hold TEST on the first boot.
Only one game is installed at a time.

## The song wheel is slow to play previews. Can it be faster?

Use a disc built on 2027-01-01 or later, and install from it. Older builds kept the added songs in a second
folder, and going from one folder to the other was slow. The new ones have one folder, previews in wheel
order, and 8x instead of 2x on Korea2.

## Can I use a new disc with a game I installed from an older one?

No. The audio files have new names, so the game stops at "CDROM FILE NOT FOUND". Install again from the
new disc.

## Why do the audio files have names like `0.0`?

Korea2 reads at most 4 sectors of a CD folder. With short names all 220 files fit, so one folder is enough.
([architecture.md](architecture.md#cd-folders))

## What order are the songs in?

Alphabetical, all 106 on one wheel, opening on OH NICK PLEASE NOT SO QUICK. (PLUS's 3rdMIX mode, ►►► on the
title, still lists only its own 38.) For Konami's order and modes, 2ndMIX mode included, with the added songs at
the end, build with `merge3.py --stock-wheels`.
To open on another song, change `START` in `tools/lib/wheelorder.py`.
([merge-plan.md](merge-plan.md#one-alphabetical-wheel-2026-12-28))

## Where did 2ndMIX mode go?

Its 34 songs are on the main wheel now, so the mode was empty and we retired it. Its title code (◄◄►► on Korea2,
◄◄ on PLUS) goes to the main mode, and Korea2's title no longer advertises it. One difference: in VERSUS these
songs use their normal single charts, not 2ndMIX's couple charts.
([merge-plan.md](merge-plan.md#one-alphabetical-wheel-2026-12-28))

## Will my memory card scores survive a new build?

Probably not in the right places. The card's score list follows the main mode's song list, and that list has
grown. This comes from reading the code; it wasn't tested.

## Have all the added songs been played?

No, a sample of each kind: on Korea2, La Señorita Virtual, XANADU, TUBTHUMPING, DROP
THE BOMB, think ya better D, LOVE THIS FEELIN', TRIP MACHINE (luv mix) and IF YOU CAN SAY GOODBYE;
on PLUS, SHOCK, ROSE, STRICTLY BUSINESS and LUV TO ME (AMD MIX). All eight EuroMIX songs start on both
games, and I Will Survive was played to the end on both. Every added song shows on the wheel.
The 34 former 2ndMIX songs start on both games too. In DOUBLE and VERSUS, only BRILLIANT 2U (Orchestra) and
PARANOiA were started. ([merge-plan.md](merge-plan.md#verified-in-mame))

## Can I add songs from other mixes?

Only from mixes built on the 3rd-era engine. `merge3.py` copies songs between discs whose chart and file
formats match, which is how the Dancing Stage EuroMIX songs came over (its charts only needed their extra
beginner chart taken out). Songs from later mixes would need their charts and pictures converted first,
which nothing here does.

There's also hardly any room left: the ring's jacket sheets stop at song number 107, and each game has one
free number. ([merge-plan.md](merge-plan.md#euromix-songs-2026-12-28))

## Is any Konami data in this repo?

No. Every game file, extracted image and built disc lives in `Source/`, which is git-ignored. Even
the code the fixes are matched against is read from your discs at run time. The docs hold only
addresses, constants and short instruction words.

## Something went wrong. Where do I look?

[troubleshooting.md](troubleshooting.md) lists every error seen so far, with its cause and fix.
