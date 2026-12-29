"""Song matrix across the five 3rdMIX-era discs and Dancing Stage EuroMIX, from each game's music database.

    python tools/songmatrix.py            # CSV -> Source/out/songmatrix.csv, summary on stdout
    python tools/songmatrix.py --md       # Markdown table on stdout (for docs/versions.md)

A cell is the record's availability for that version:
  2 3 S  available in 2ndMIX / 3rdMIX / SSR mode (flag bits 0, 1, 2 of the word at +0xc)
  h      hidden until unlocked (0x1000), c = character-locked (0x10/0x20/0x40/0x80)
  x      record present but removed (0x400)
  -      no record
Ratings are single basic/another/maniac (SB/SA/SM).

The CSV has, per version, three columns: the cell, the single ratings ("SB/SA/SM") and the raw
flag word (hex). Rows run in order of the first version that has the song (3rd, k1, k2, plus,
usa, euro). The Markdown table in docs/versions.md was made with --md, then the system records
(instruction, title movie, name entry and so on) were taken out by hand.
Reads all six discs through tools/versions.py.
"""
import csv
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import versions  # noqa: E402

ORDER = ("3rd", "k1", "k2", "plus", "usa", "euro")


def cell(word):
    """One matrix cell from a record's u32 flag word at +0xc (see the module docstring)."""
    if word & 0x400:
        return "x"
    s = "".join(ch for b, ch in ((1, "2"), (2, "3"), (4, "S")) if word & b)
    if word & 0x1000:
        s += "h"
    if word & 0xF0:
        s += "c"
    return s or "?"


def collect():
    """{song code: row} over the six versions; a row has code, title, first (the first version
    that has it) and, per version present, <vid> (cell), <vid>_r (ratings), <vid>_word (hex)."""
    rows = {}
    for vid in ORDER:
        v = versions.Version(vid)
        for r in v.records():
            f = versions.rec_fields(r)
            word = struct.unpack_from("<I", r, 12)[0]
            row = rows.setdefault(f["code"], {"code": f["code"], "title": f["title"], "first": vid})
            row[vid] = cell(word)
            row[vid + "_r"] = f"{f['sb']}/{f['sa']}/{f['sm']}"
            row[vid + "_word"] = f"{word:08x}"
    return rows


def main():
    """Write Source/out/songmatrix.csv; print a summary, or the Markdown table with --md."""
    rows = collect()
    out = os.path.join(versions.SOURCE if hasattr(versions, "SOURCE") else "Source", "out")
    os.makedirs(out, exist_ok=True)
    cols = ["code", "title"] + [c for v in ORDER for c in (v, v + "_r", v + "_word")]
    ordered = sorted(rows.values(), key=lambda r: (ORDER.index(r["first"]), r["code"]))
    with open(os.path.join(out, "songmatrix.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        for r in ordered:
            w.writerow({c: r.get(c, "-") for c in cols})
    if "--md" in sys.argv:
        print("| code | title | " + " | ".join(ORDER) + " |")
        print("|---|---|" + "---|" * len(ORDER))
        for r in ordered:
            print(f"| {r['code']} | {r['title']} | " + " | ".join(r.get(v, "-") for v in ORDER) + " |")
        return
    union = len(rows)
    print(f"{union} distinct records over {', '.join(ORDER)}")
    for v in ORDER:
        n = sum(1 for r in rows.values() if v in r)
        only = [r["code"] for r in rows.values() if v in r and all(o not in r for o in ORDER if o != v)]
        missing = sum(1 for r in rows.values() if v not in r)
        print(f"  {v:5} {n:3} records, {missing:3} missing, only here: {' '.join(sorted(only)) or '-'}")
    print("wrote", os.path.join(out, "songmatrix.csv"))


if __name__ == "__main__":
    main()
