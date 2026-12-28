"""Build a small SuperDisc-style test disc for MAME: the SuperDisc installer with a text menu,
the stock 3rd-era images and any patched images, and the mix's CD folder.

    python tools/testdisc.py --out Source/discs/t1/t1.iso \
        --entry "KOREA2 STOCK" IN/3KG IN/3KC \
        --entry "KOREA2 FIX" Source/work/fix_G.bin IN/3KC

An entry's image is either an IN/... path on the SuperDisc DVD or a file on disk (it is put on
the disc as IN/X<n>G or IN/X<n>C). Folders (--folder, default 3KV and 3PL) are copied from the
DVD; --folder "path/to/GAME.ISO:DAT" copies a folder from another disc image (the stand-alone
discs all name theirs DAT, so only one of them fits on a test disc). Image files from a stock
disc have their /cdrom/game.dat and /CARD.DAT names rewritten to the entry's IN/X<n> names
(tools/lib/retarget.py) and the checksum resealed; the copies go in <out>_images/. Writes the ISO,
a CHD next to it (chdman) and a .json with the menu.

Example (the merged Korea 2 build with its own disc's audio; docs/testing.md):

    python tools/testdisc.py --out Source/discs/k2fix/k2fix.iso \
        --entry "KOREA2 FIX" Source/out/k2/GAME.DAT Source/out/k2/CARD.DAT \
        --folder "Source/DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO:DAT"

testdisc.py is the quick test-disc tool from before makedisc.py: text menu only, folders copied
under their source names (so a stock image reads /DAT/ from the disc), no folder renames and no
second audio folder. A merged build's added songs read /DA2/, which a test disc doesn't have:
use tools/disc/build3rdfix.py for those. Environment: DDR3_DVD (the SuperDisc DVD image; default
Source/clarity-with-stage2-dvd.iso, then DDRShine's copy), DDR3_MAME (folder with chdman.exe;
default H:\Github\mame). The DVD image is required: the installer, INST.STR, CARD.DAT and IN/8G
are copied from it.

Based on DDRShine's builds.make_disc (H:/Github/DDRShine/tools/builds.py); text menu only.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib", "k573tools", "k573"))   # the shared library

import checksum  # noqa: E402
from reseal import comp_free, reseal  # noqa: E402
import installer  # noqa: E402
from retarget import retarget  # noqa: E402
import isowrite  # noqa: E402
from iso9660 import Iso  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, ".."))
SOURCE = os.path.join(REPO, "Source")
DVD = os.environ.get("DDR3_DVD") or os.path.join(SOURCE, "clarity-with-stage2-dvd.iso")
if not os.path.exists(DVD):
    DVD = r"H:\Github\DDRShine\Source\clarity-with-stage2-dvd.iso"
MAME_DIR = os.environ.get("DDR3_MAME", r"H:\Github\mame")
BOOT_NAMES = ("PSX.EXE", "QSY.DXD", "SSW.BXF", "TSV.AXG")
COMMON = ("INST.STR", "CARD.DAT", "GAME.DAT", "IN/8G")


def isowrite_read(iso, lba, size):
    """size bytes from sector lba of the image file iso."""
    with open(iso, "rb") as f:
        f.seek(lba * 2048)
        return f.read(size)


def make(out_iso, entries, folders=("3KV", "3PL"), chd=True):
    """Build the test disc.

    out_iso: output .iso path; entries: [(title, onboard, card)], where onboard/card is an IN/...
    path on the DVD, a file, or None/"-" for no card; folders: DVD folder names, or "ISO:DIR" to
    copy DIR from another image; chd: also write a .chd with chdman.
    Returns {'iso', 'sectors', 'menu', 'menu_style', 'chd'} (also written as <out>.json)."""
    tree = isowrite.tree(DVD)
    files = {}
    for p in COMMON:
        lba, size = tree[p]
        files[p] = ("iso", DVD, lba, size)
    for top in folders:
        # "ISO:DIR" names a folder on another image; the [2:] skips a Windows drive letter
        # ("C:\\...") so that its colon isn't taken for the separator
        src, top = top.rsplit(":", 1) if ":" in top[2:] else (DVD, top)
        t = tree if src == DVD else isowrite.tree(src)
        for p, (lba, size) in t.items():
            if p.startswith(top + "/"):
                files[p] = ("iso", src, lba, size)
    menu = []
    stage = os.path.splitext(os.path.abspath(out_iso))[0] + "_images"
    for i, (title, g, c) in enumerate(entries):
        paths = []
        for kind, src in (("G", g), ("C", c)):
            if src is None or src == "-":
                paths.append(None)
            elif src.startswith("IN/") and src in tree:
                lba, size = tree[src]
                files[src] = ("iso", DVD, lba, size)
                paths.append("/cdrom/" + src)
            else:
                name = f"IN/X{i}{kind}"
                files[name] = ("file", os.path.abspath(src))
                paths.append("/cdrom/" + name)
        if not g.startswith("IN/"):
            # stock images name /cdrom/game.dat and /CARD.DAT: point them at this entry's files
            G = bytearray(open(g, "rb").read())
            C = open(c, "rb").read() if c not in (None, "-") and not c.startswith("IN/") else None
            if C is None and c not in (None, "-"):
                lba, size = tree[c]
                C = isowrite_read(DVD, lba, size)
            Cc = C if C is not None else b"\0" * 16
            # reseal if the spare bytes are still free, or if the image was clean (sealed) as it
            # came; an image with bad blocks *and* used spare bytes is left as it is
            sealed = not checksum.verify(G, Cc, bytes(G[0xFE0000:0xFE2000]), zero_is_no_card=True)
            done = retarget(G, paths[0], paths[1][len("/cdrom"):] if paths[1] else None)
            if comp_free(G) or sealed:
                bad = reseal(G, Cc, force=True)[1]
                print(f"   entry {i}: checksum resealed, {len(bad)} blocks bad")
            else:
                print(f"   entry {i}: checksum NOT resealed (spare bytes in use, image was not clean)")
            os.makedirs(stage, exist_ok=True)
            fn = os.path.join(stage, f"X{i}G.bin")
            open(fn, "wb").write(G)
            files[f"IN/X{i}G"] = ("file", fn)
            for off, old, new in done:
                print(f"   entry {i}: {off:#x} {old} -> {new}")
        menu.append((title, paths[0], paths[1]))
    iso = Iso(DVD)
    exe = installer.write_menu(bytearray(iso.read_file("PSX.EXE")), menu)
    iso.close()
    for n in BOOT_NAMES:
        files[n] = ("bytes", bytes(exe))

    def key(p):
        # disc order: root files first, then the audio folders, then the flash images under IN/
        top = p.split("/")[0] if "/" in p else ""
        return (0 if not top else 2 if top == "IN" else 1, p)
    ordered = {p: files[p] for p in sorted(files, key=key)}
    os.makedirs(os.path.dirname(os.path.abspath(out_iso)), exist_ok=True)
    sectors = isowrite.write(out_iso + ".part", ordered, volume_id="DDR3FIX")
    os.replace(out_iso + ".part", out_iso)
    result = {"iso": os.path.abspath(out_iso), "sectors": sectors,
              "menu": [{"title": t, "onboard": g, "card": c} for t, g, c in menu], "menu_style": "text"}
    if chd:
        out_chd = os.path.splitext(out_iso)[0] + ".chd"
        if os.path.exists(out_chd):
            os.remove(out_chd)
        subprocess.run([os.path.join(MAME_DIR, "chdman.exe"), "createcd", "-i", out_iso, "-o", out_chd],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        result["chd"] = os.path.abspath(out_chd)
    json.dump(result, open(os.path.splitext(out_iso)[0] + ".json", "w"), indent=1)
    return result


def main():
    """Command line: make() with the given entries and folders, then print the menu."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--entry", nargs=3, action="append", metavar=("TITLE", "ONBOARD", "CARD"), required=True)
    ap.add_argument("--folder", action="append")
    ap.add_argument("--no-chd", action="store_true")
    a = ap.parse_args()
    r = make(a.out, a.entry, tuple(a.folder or ("3KV", "3PL")), chd=not a.no_chd)
    for i, m in enumerate(r["menu"]):
        print(f"{i:2} {m['title']:28} {m['onboard']} {m['card']}")
    print("wrote", r["iso"], r.get("chd", ""))


if __name__ == "__main__":
    main()
