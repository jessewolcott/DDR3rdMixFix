# DDR3rdMixFix

I fixed things that annoyed me about DDR 3rdMIX.

> This has been tested on a real machine, and we found no issues. For any bugs or graphical inconsistencies, or feature requests, please use Github's Issues Tracker

3rdMIX came in five flavours: 3rdMIX, Ver.KOREA, Ver.KOREA2, 3rdMIX PLUS and DDR USA. Every one of
them is missing songs the others have, and the best one (Ver.KOREA2) hides its best features
behind button codes. So:

1. **STEP STEP REVOLUTION by default.** SSR mode is the good one, and you had to punch in
   ◄◄◄►►►◄► before pressing Start to get it. Now the game **boots straight into SSR**. The original
   3rdMIX mode is still there behind ◄►◄.
2. **The play-style menu always shows.** SINGLE, VERSUS, UNISON and DOUBLE used to need Left+Right
   held while you pressed Start. Now the pop-up **opens on every Start**.
3. **VIVID arrows by default.** In SSR mode you got FLAT arrows unless you knew the code. Now it's
   **VIVID from the start**. The old code switches back to FLAT if that's your thing.
4. **The AMD remixes are always there.** gentle stress, Jam Jam Reggae, GRADIUSIC CYBER and
   LUV TO ME (AMD mixes) only appeared if you picked exactly the right pair of characters. Now
   **all four are on the wheel**, whoever you pick.
5. **Every song, on one game.** Korea2 and PLUS each now have **all 106 songs**: the 98 from the five
   3rd-era discs, plus the 8 that were only on Dancing Stage EuroMIX. That's 25 more for Korea2 and
   18 more for PLUS.
6. **60 seconds on the song wheel.** Stock, Select Music gave you 15 seconds. With 106 songs on the
   wheel, that's not enough to find anything. Now it's **60 seconds**, on both games. The little
   pauses the game already gave you (2 s for each new song you stop on, 3 s of scrolling) are still
   there.
7. **One wheel, in alphabetical order.** Stock, the 2ndMIX songs hide in a separate 2ndMIX mode. Now **all
   106 songs are on the wheel the game opens with**, A to Z, on both games. It opens on OH NICK PLEASE NOT SO
   QUICK; ► goes on through the alphabet and wraps around to A. 2ndMIX mode is gone, and so is the "Press
   ◄◄►► to play 2ndMIX" prompt on Korea2's title.

![Korea2 and PLUS with every song, and the omni installer menu](docs/images/all-songs-overview.png)

*Top row, Korea2: La Señorita Virtual (from PLUS) and XANADU (from 3rdMIX) on the wheel, then I Will
Survive (from EuroMIX) playing in SSR with VIVID arrows. Bottom row, PLUS: SHOCK (from Korea2) and
STRICTLY BUSINESS (back from 3rdMIX), then the omni disc's installer menu.*

![60 seconds on Select Music](docs/images/wheel-timer-60.png)

*60 on the clock as Korea2's wheel opens, 32 left half a minute later, and 60 on PLUS.*

![The eight Dancing Stage EuroMIX songs](docs/images/euromix-songs.png)

*The eight Dancing Stage EuroMIX songs, four shown on Korea2 and four on PLUS. Both games have all
eight.*

## The discs

All built from **your own** discs with the SuperDisc installer, and all fit a CD-R:

| Disc | What it installs | Size |
|---|---|---|
| `DDR3rdKorea2Fix` | 3rdMIX Ver.KOREA2: all 106 songs, all four fixes and the 60 s song wheel | 225.6 MB |
| `DDR3rdPlusFix` | 3rdMIX PLUS: all 106 songs, the play-style menu, the AMD remixes and the 60 s song wheel | 225.6 MB |
| `DDR3rdMixOmni` | Both. Pick one from the installer menu | 374.1 MB |

Install it like any 573 mix and leave the disc in: the game reads its songs from it.

PLUS gets fewer fixes because it has fewer to fix. PLUS has no SSR mode or VIVID arrows, so
there's nothing to default.

**DDR USA is on hold.** Its boot program needs DDR USA's own security cassette, so it isn't part
of the set.

## What's here (and what isn't)

This repo has **tools and documentation only**. No Konami data is in it and none ever will be.
Every game file, extracted image and built disc lives in `Source/`, which is git-ignored. Even the
few program bytes some fixes need are read from your discs when the tools run, not stored here.
You bring your own 3rdMIX discs and your own SuperDisc DVD (for its installer). I don't host the
disc images anywhere, so please don't ask.

## Quick start

The full walk-through, with the exact file names, what each step prints and how long it takes, is
[docs/getting-started.md](docs/getting-started.md). The short version:

```
pip install capstone pillow numpy

# 1. Put your discs in Source/ (exact names: docs/getting-started.md):
#    3rdMIX, Ver.KOREA2, 3rdMIX PLUS and Dancing Stage EuroMIX ISOs (Ver.KOREA and USA too, for
#    the song matrix), your SuperDisc DVD's PSX.EXE in Source/superdisc/, and its IN/3PG + IN/3PC
#    as Source/work/3rdplus_G.bin + 3rdplus_C.bin

# 2. Merge every song into each game, with the fixes
python tools/merge3.py k2        # Korea2 -> Source/out/k2
python tools/merge3.py plus      # PLUS   -> Source/out/plus_dvd

# 3. Build the three discs
python tools/disc/build3rdfix.py # -> Source/out/discs/<name>/<name>.iso (+ .cue, .chd for MAME)
```

Then burn and install. [docs/installer.md](docs/installer.md) covers it: DIP 4 off to install,
on to play, hold TEST on the first boot. After that you can leave DIP 4 off and
pick BOOT INSTALLED on the disc's menu to play. If something goes wrong,
[docs/troubleshooting.md](docs/troubleshooting.md) has every error I ran into.

## The fixes in pictures

Stock Korea2 boots to the 3rdMIX title. The fixed one boots to STEP STEP REVOLUTION. ◄►◄ on the
title still gets you 3rdMIX mode:

![Stock title vs SSR by default](docs/images/ssr-default-boot.png)

*Left to right: the stock Korea2 title (3rdMIX); the fixed build's title at boot; its Select Music
in S.S.R. mode, no code entered; the same build in 3rdMIX mode after ◄►◄.*

All four AMD remixes on the wheel with the default characters (stock shows only gentle stress):

![The four AMD remixes](docs/images/amd-remixes.png)

*The fixed build's S.S.R. wheel with the default characters: gentle stress, Jam Jam Reggae, LUV TO
ME and GRADIUSIC CYBER, all with the VIVID label. On the right, stock with the same characters:
only gentle stress.*

## Where the extra songs came from

| Added to | Songs | From |
|---|---|---|
| Korea2 | IF YOU CAN SAY GOODBYE, GET UP, GET UP AND DANCE, XANADU | 3rdMIX |
| Korea2 | LOVE, stomp to my beat, TUBTHUMPING | 3rdMIX |
| Korea2 | AFTER THE GAME OF LOVE, BUMBLE BEE, CUTIE CHASER, GIMME GIMME GIMME, HERO (KCP DISCOTIQUE MIX), TRIP MACHINE (luv mix), DROP THE BOMB, think ya better D, LOVE THIS FEELIN', La Senorita Virtual | 3rdMIX PLUS |
| PLUS | GAGAAI, ROSE, HOGISIM, SHOCK, STARIAN, GYOUNG GO, BEAUTIFUL 21C, GIMME GIMME, MASK TIME | Ver.KOREA2 |
| Both | So Good, Word Up, MORE THAN THIS '99, Video Killed The Radio Star, Magic Alec Presents Resonance, (Mucho Mambo) Sway, Rushing, I Will Survive | Dancing Stage EuroMIX |
| PLUS | STRICTLY BUSINESS (PLUS dropped it; it's back) | 3rdMIX |

Making room took more than copying files. Each game's audio table grew to 220 entries and moved to
free memory, along with the song database and the per-song state. The flash file-table copy got
bigger, and the new audio goes in a second CD folder. [docs/merge-plan.md](docs/merge-plan.md) has
every address and why.

One catch: **most of the added songs don't save scores.** They sit past the game's 80-song
score table. They play fine, the same way Korea2's own Korean songs already worked.

## How I know it works

It's been tested on a real machine, with no issues found. The details below are from MAME, on the System 573
machine from my DDRShine project:

- **Korea2**, full install from the disc:
  - the boot check passes and it boots in SSR with VIVID;
  - every added song and all four AMD remixes are on the wheel;
  - played: La Señorita Virtual, XANADU, TUBTHUMPING and stock SHOCK. An earlier build
    also played DROP THE BOMB, think ya better D, LOVE THIS FEELIN', TRIP MACHINE (luv mix) and
    IF YOU CAN SAY GOODBYE.
- **PLUS:**
  - the boot check passes, and the nine Korea2 songs and the AMD remixes are on the wheel;
  - played: SHOCK, ROSE, STRICTLY BUSINESS, LUV TO ME (AMD MIX) and stock BUMBLE BEE.
- **Omni:** both entries install and boot. Korea2 plays XANADU and PLUS plays SHOCK.
- **The 60 s wheel**, fresh installs of all three discs (the 98-song build):
  - Korea2 and PLUS both open Select Music on 60 and count down with nobody touching anything.
    Time runs out about 62 s after the wheel opens (60 s plus the game's own 2 s pause), and the
    highlighted song plays.
  - Korea2 still boots in SSR, opens the play-style menu, and shows VIVID. The added songs and all
    four AMD remixes are on the wheel.
  - Omni's PLUS entry shows 60 too.
  - The screens before Select Music still give you their own 15 s.
- **The EuroMIX songs**, on fresh installs of both omni entries:
  - all 8 are on both wheels and start playing with their own art, notes and audio file;
  - Korea2's SSR wheel and PLUS's opening wheel were each walked all the way round: every added song
    on them is there with its own jacket;
  - I Will Survive was played start to finish by a script stepping the real chart: a 175/175 full
    combo on Korea2, cleared on PLUS, then the results screen and stage 2.
- **The one alphabetical wheel:**
  - walked all the way round on both games: 106 songs, in order;
  - each of the 34 former 2ndMIX songs starts on both games, and so does OH NICK PLEASE NOT SO QUICK;
  - BRILLIANT 2U (Orchestra) and PARANOiA also start in DOUBLE and VERSUS on both;
  - both omni entries were installed fresh: they open on OH NICK, and the attract demos run.
- **The new installer menu:** every entry on all three discs installs. BOOT INSTALLED starts both games, and so does
  a normal boot with DIP switch 4 on.

**Not tested yet, or only in MAME:**
- every added song to the end (a sample was played; one EuroMIX song was finished);
- DOUBLE and VERSUS beyond the start of those two songs;
- memory card scores (a card written by an earlier build probably won't line up with the new song list);
- BOOT INSTALLED on a real machine: the change that makes it work here (December 30) has only run in MAME.

If you burn one and try it, I'd love to hear how it goes.

## Things I looked into and left alone

- **DDR USA** is a different engine from Korea2, closer to PLUS. Its boot program needs DDR USA's
  security cassette, so it's on hold. [docs/boot-usa.md](docs/boot-usa.md) has what's known.
- **VIVID on PLUS (and USA)** isn't a setting to flip. Those versions never had VIVID: it's a
  colouring choice in Korea2's arrow-drawing code. Porting it means new code in each version's
  drawing routine. [docs/fix-vivid.md](docs/fix-vivid.md) has what it would take.
- **What PLUS changed** compared with 3rdMIX:
  - 10 new songs and the 7 Ver.KOREA songs;
  - some chart changes;
  - STRICTLY BUSINESS dropped;
  - SSR and VIVID gone, with reworked mode codes.

  See [docs/versions.md](docs/versions.md).

## Docs

| Doc | What's in it |
|---|---|
| [docs/getting-started.md](docs/getting-started.md) | Start here: what you need, the exact `Source/` layout, every step from an empty clone to burned discs, with expected output |
| [docs/faq.md](docs/faq.md) | Real cabinets, why not USA, scores, changing the timer, getting stock back, which disc to burn |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Every error seen so far (ERROR 113/118/120/147/151/177, CDROM FILE NOT FOUND -1M, tool and MAME errors), its cause and fix |
| [docs/architecture.md](docs/architecture.md) | How the tools fit together, what each module does, and the data formats: flash filesystem, checksum.dat, program, song records, audio table, CD folders, installer menu |
| [docs/address-reference.md](docs/address-reference.md) | Every patched address and constant, per version, in one place |
| [docs/glossary.md](docs/glossary.md) | 573 and DDR terms: onboard flash, PC card, CHD, SuperDisc, S.S.R., VIVID, DIP 4 and the rest |
| [docs/installer.md](docs/installer.md) | The three discs: building, what's on them, how the installer and run-from-disc work, size budget, burning, cabinet install, every MAME run |
| [docs/merge-plan.md](docs/merge-plan.md) | The all-songs merge: where each song came from, every program change (tables moved, limits raised), MAME results, the remaining USA work |
| [docs/fix-ssr-default.md](docs/fix-ssr-default.md) | SSR at boot: the mode byte, the six places that reset it, the title-screen codes |
| [docs/fix-play-style.md](docs/fix-play-style.md) | The play-style pop-up: the one branch that hid it |
| [docs/fix-vivid.md](docs/fix-vivid.md) | VIVID by default, and what porting it to PLUS/USA would take |
| [docs/fix-hidden-remixes.md](docs/fix-hidden-remixes.md) | The AMD remixes: the character-pair checks and the song flags |
| [docs/wheel-timer.md](docs/wheel-timer.md) | The Select Music timer: 15 s in every stock version, the pauses that stretch it, event mode, and the 60 s patch |
| [docs/versions.md](docs/versions.md) | The five discs and EuroMIX compared: engines, the song matrix, what PLUS changed, USA vs Korea2, how the stock images boot |
| [docs/boot-usa.md](docs/boot-usa.md) | DDR USA (on hold) |
| [docs/testing.md](docs/testing.md) | The MAME harness, sequence files, the fast flash-write test, and the pitfalls |
| [CHANGELOG.md](CHANGELOG.md) | What changed, commit by commit |

## Tools

Every tool has a docstring with examples; `python <tool> --help` prints it.
[docs/architecture.md](docs/architecture.md#modules) describes each module.

| Tool | What it does |
|---|---|
| `tools/merge3.py` | The all-songs merge for `k2` or `plus`, then the fixes (`--dry-run`, `--no-fixes`, `--stock-wheels`) |
| `tools/fix3.py` | The fixes alone: `list` finds each fix's sites in every version; `apply --version V [--fix ...] [--seconds N]` |
| `tools/disc/build3rdfix.py` | Builds the three discs (`--only k2,plus,omni`, `--text-menu`, `--no-chd`, `--stock`) |
| `tools/disc/makedisc.py` | The installer disc builder underneath it (`build`, `size`, `selftest`) |
| `tools/versions.py`, `tools/songmatrix.py` | Reads each disc; the cross-version song matrix |
| `tools/lib/` | Flash filesystem reader and writer, audio table, relocation, MIPS helpers, checksums, ISO 9660, Konami LZ |
| `tools/disc/` | The disc builder's own modules: folder renames, the SuperDisc menu (text and graphical), ISO writer |
| `tools/mame3.py`, `tools/mame/` | MAME install and scripted runs (sequence files, RAM watches, debugger watchpoints) |
| `tools/flashnv.py` | Writes a flash image straight into MAME's save, skipping the 15-minute install |
| `tools/testdisc.py`, `tools/disc/mametest.py`, `tools/sheet.py` | Quick test discs, install-and-boot in one go, contact sheets |

You need Python 3.10+, capstone, Pillow and numpy. For testing, you also need a MAME build with
the `ddrshine` machine.

## FAQ

The short answers. [docs/faq.md](docs/faq.md) has the long ones, and more.

- **Does it work on a real cabinet?** Yes, it's been tested on a real machine with no issues found. If you hit one,
  open an issue on GitHub.
- **Can I download the discs?** No. Build them from your own discs.
- **Why no DDR USA?** Its boot needs DDR USA's own security cassette, and I'm not patching that.
  It's on hold.
- **Why don't the added songs save scores?** Most of their song numbers sit past the game's 80-slot score
  table. The game checks before it saves, so they play fine and just don't record a score.
- **How do I change the timer?** Change `TIMER_SECONDS` in `tools/fix3.py` (1-99), then rerun the
  two merges and the disc build. [Details](docs/faq.md#how-do-i-change-the-song-wheel-timer).
- **I want 3rdMIX mode / FLAT arrows.** ◄►◄ on the title gets 3rdMIX mode; the VIVID code on Select
  Music switches back to FLAT.
- **How do I get stock back?** Reinstall from your original disc, DIP 4 off.
- **Do I leave the disc in?** Yes. The songs play from it.

## Thanks

This builds on the reverse engineering in my DDRShine project (the 573 flash format, checksums, the
SuperDisc installer and the MAME harness). The tools copied from it keep their attribution. The
button codes and the AMD remix character pairs come from RemyWiki.

DanceDanceRevolution is a trademark of Konami. This is a fan project and isn't affiliated with or
endorsed by Konami.
