# Changelog

Dates are 2026-12-26 (the first release was built in one day) unless given. Newest first. Commit hashes are this
repo's.

## 2027-01-01: faster disc loading

- All of a game's audio is in one CD folder again. With the added songs in a second folder, many steps on
  the song wheel made Korea2 read the folder listing again and PLUS set up the drive from scratch.
- The song previews are next to each other on the disc, in wheel order.
- Korea2 asks the drive for 8x, as PLUS does. It asked for 2x.
- New: `tools/lib/fastcd.py`. The audio files have 3-character names. `merge3.py` writes them all to `DAT/`.
- A game installed from an older disc needs a new install: it looks for the old file names.

## 2026-12-30: BOOT INSTALLED works

- The installer menu (k573tools `cad3f52`) opens on BOOT INSTALLED, has a TEST MODE and a new look.
- `tools/lib/bootshell.py`: BOOT INSTALLED stopped at ERROR 140 on both games, because their boot shell checks DIP
  switch 4 itself. `merge3.py` removes that check.
- `tools/mame3.py`: `install` counts the menu's new entries.
- Docs: tested on a real machine; FAQ on 2ndMIX mode and memory card scores; menu picture retaken.

## 2026-12-28: one alphabetical song wheel

- `tools/lib/onewheel.py`: all 106 songs are on the main wheel of both games. 2ndMIX mode is gone, with its title
  code and Korea2's "Press ◄◄►► to play 2ndMIX" title prompt.
- `tools/lib/wheelorder.py`: the wheel is alphabetical and opens on OH NICK PLEASE NOT SO QUICK.
- `merge3.py --stock-wheels` keeps the stock modes and order.
- Pictures retaken. Details: [docs/merge-plan.md](docs/merge-plan.md#one-alphabetical-wheel-2026-12-28).

## 2026-12-28: Dancing Stage EuroMIX songs, ring jackets

- `tools/merge3.py`: the 8 songs only EuroMIX has go to both Korea2 and PLUS (106 songs each).
- Fixed: the songs added by the first merge showed noise or "sorry" discs on the Select Music ring. Every
  added song now has its mini jacket (`tools/lib/ringcd.py`), and Korea2 loads a sixth jacket sheet.
- `tools/lib/cmschart.py`: chart files, and dropping EuroMIX's beginner chart.
- The music database buffer moved to 0x803b8000; song numbers stay at 107 or below.
- `tools/versions.py`, `tools/songmatrix.py`: EuroMIX is version `euro` (a song donor only).
- Disc sizes: 226.1 MB, 226.1 MB, 374.5 MB.
- Docs: every picture retaken on this build, plus a new one of the EuroMIX songs; EuroMIX added to
  [versions.md](docs/versions.md) and its song matrix.
- Corrected: DDR USA's charts aren't a newer format, they only have an extra beginner chart
  ([docs/merge-plan.md](docs/merge-plan.md#ddr-usa-on-hold)).
- Details and tests: [docs/merge-plan.md](docs/merge-plan.md#euromix-songs-2026-12-28).

## Unreleased: documentation pass

No change to what the tools do: `python tools/fix3.py list` prints the same sites as before, and
every Python file compiles.

- New docs: [getting-started.md](docs/getting-started.md) (from an empty clone to burned discs,
  with the exact `Source/` layout and expected output), [architecture.md](docs/architecture.md)
  (pipeline, modules, data formats), [address-reference.md](docs/address-reference.md) (every
  patched address and constant per version), [troubleshooting.md](docs/troubleshooting.md),
  [glossary.md](docs/glossary.md), [faq.md](docs/faq.md), and this changelog.
- README: a docs table listing every doc, an FAQ section, the 60 s item reworded.
- Every tool has a module docstring with usage examples, and every public function a docstring
  (inputs, outputs, errors). Comments on the non-obvious parts: the entry stub, the second CD
  folder, the pattern matching, the lui/low-half relocation.
- Corrected stale text in the code: `merge3.py`'s docstring described an older layout (the table
  moving into the string area, the state array at 0x8000c400); `flashnv.py` showed a `--c` option
  that doesn't exist; `build3rdfix.py` didn't list the timer in the builds; `versions.py` called
  the Asia disc "GN887 JAA"; the `cdpaths.py` counts example.
- `fix3.py --help` no longer crashes on a Windows cp1252 console (its docstring is now ASCII).
- Existing docs: cross-links, the 99-minute CD-R row, the `tap` sequence action, the environment
  variables, the XANADU files already in Korea 2's flash.

## 2f0cb3c: 60 s Select Music timer on Korea2 and PLUS

- `tools/fix3.py`: the `timer` fix (`--seconds N`, default 60, 1-99). It changes the 11
  instructions that hold the 15 s limit or values derived from it, plus the resting-pause cut-off,
  12 words per version, found by pattern in all five programs. The pause budgets (2 s per new song,
  3 s of scrolling) stay stock; the other 15 s screens on the same counter are untouched.
- `tools/merge3.py` applies it to both builds (Korea2: `ssr style vivid hidden timer`; PLUS:
  `style hidden timer`).
- [docs/wheel-timer.md](docs/wheel-timer.md): how the stock timer works (30 updates per second, the
  pauses, event mode), every site in every version, the MAME results for 60 s.
- Tested in MAME from fresh installs of all three discs: 60 on screen, time up 62.2 s after the
  wheel opens, the highlighted song plays.
- Disc sizes unchanged: 211.5 MB, 211.5 MB, 359.9 MB.

## 54b1e6d: Every 3rd-era song on Korea2 and PLUS; S.S.R., play-style menu, VIVID, AMD remixes by default

- `tools/merge3.py`: all 98 songs into Ver.KOREA2 (+17) and 3rdMIX PLUS (+10). The audio table
  (204 entries), its state array and the music database buffer move to unused low RAM through an
  appended entry stub; the flash file-table copy doubles; the added audio goes in a second CD
  folder. New: `tools/lib/flashw.py` (flash writer), `reloc.py`, `audiotab.py`.
- `tools/fix3.py`: S.S.R. at boot, the play-style pop-up on every Start, VIVID by default, the AMD
  remixes for any character pair. Sites found by code pattern in each version.
- `tools/disc/build3rdfix.py` and `makedisc.py`: the `DDR3rdKorea2Fix`, `DDR3rdPlusFix` and
  `DDR3rdMixOmni` installer discs (SuperDisc installer with our menu, run from disc, checksum
  reseal, literal-path check, identical files stored once).
- DDR USA on hold (its boot needs its own security cassette).
- MAME harness: `tools/mame3.py`, `tools/mame/lua/seq.lua`, `tools/flashnv.py` (quick-flash),
  `tools/testdisc.py`, `tools/disc/mametest.py`, `tools/sheet.py`.
- Research tools: `tools/versions.py`, `tools/songmatrix.py`, `tools/lib/mips.py`, `portmatch.py`,
  `stores.py`.
- Docs for every fix, the merge, the discs, the versions and testing; README with screenshots.

## 4c7ab80: Initial commit

README stub; `Source/` git-ignored.
