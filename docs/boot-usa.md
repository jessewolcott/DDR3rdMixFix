# DDR USA (on hold)

**On hold (2026-12-26).** DDR USA's boot program requires DDR USA's own security cassette, and the
SuperDisc setup these discs are made for doesn't have one. So USA is not on the 3rd-mix discs
([installer.md](installer.md)), and this project doesn't patch its cassette check.

What is known about USA, for when it's picked up again on a cabinet that has its cassette:

* It is a different engine from Korea 2 (about 64% shared code), closest to 3rdMIX PLUS. It has no
  S.S.R., VIVID, mode codes or PC card ([versions.md](versions.md)).
* It has 26 of the 98 songs. Its flash has about 4.97 MB free, and the 72 missing songs need about
  4.4 MB. Its charts are a newer format, so the older mixes' charts may need converting
  ([merge-plan.md](merge-plan.md#ddr-usa-on-hold)).
* The play-style pop-up and timer fixes are found in USA's program (`tools/fix3.py list`;
  [address-reference.md](address-reference.md)).
* Its boot shell checks the flash checksum file at boot, like 5thMIX's; `tools/lib/reseal.py`
  handles that.
