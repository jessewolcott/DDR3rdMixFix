"""Write a flash image straight into an installed MAME nvram set, skipping the 15-minute install.

    python tools/flashnv.py --from Source/runs/plusdvd --out Source/runs/plusm_nv --g Source/work/plusm_3PG.bin
    python tools/mame3.py run --out Source/runs/plusm_nv --chd Source/out/discs/DDR3rdPlusFix/DDR3rdPlusFix.chd \
        --seq Source/seq/wheel_all.txt --name wheel

Only the onboard image is written; the PC card in the copied nvram stays as the install left it
(there is no --c option). Give it the onboard image *from the built disc* (IN/3KG or IN/3PG,
extracted from the ISO), not Source/out/<game>/GAME.DAT: makedisc renames the program's /DA2/
folder to 3KW/3PM and the image names only when it writes the disc, and an image that still says
/DA2/ stops at "CDROM FILE NOT FOUND -1M" on the first added song (docs/troubleshooting.md).
Pass the new disc's CHD to `mame3.py run --chd`, or the run uses the disc it was installed from.

The ddrshine onboard flash is 8 x 2 MB chips, four 4 MB banks with 16-bit interleave:
bank b = image[b*4MB:(b+1)*4MB], even bytes in 29f016a.31{m,l,j,h}, odd bytes in 27{m,l,j,h}
(m = bank 0 ... h = bank 3). The SuperDisc installer writes the image as is except the first 0x20
bytes, which it stamps; those are kept from the existing install. --from must be a run folder made by
`mame3.py install` (its nvram/ and install.json are copied).
"""
import argparse
import json
import os
import shutil

CHIPS = "mljh"


def write_onboard(nvdir, G, keep_head=True):
    """Split the 16 MB onboard image G into MAME's eight 29F016A chip files in nvdir.

    Chip file 29f016a.<lane><bank>: lane "31" holds the even bytes, "27" the odd ones; banks m, l,
    j, h are the image's four 4 MB quarters. keep_head keeps the first 0x10 bytes of chip 31m and
    27m (= the image's first 0x20 bytes, which the installer stamps) from the existing install."""
    for b, ch in enumerate(CHIPS):
        for lane, pre in ((0, "31"), (1, "27")):
            fn = os.path.join(nvdir, f"29f016a.{pre}{ch}")
            old = open(fn, "rb").read()
            seg = bytearray(G[b * 0x400000 + lane:(b + 1) * 0x400000:2])
            if b == 0 and keep_head:
                seg[:0x10] = old[:0x10]
            open(fn, "wb").write(seg)


def main():
    """Copy --from's nvram/ and install.json to --out (replacing --out), then write --g into it."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--g", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        shutil.rmtree(a.out)
    shutil.copytree(os.path.join(a.src, "nvram"), os.path.join(a.out, "nvram"))
    shutil.copy(os.path.join(a.src, "install.json"), os.path.join(a.out, "install.json"))
    G = open(a.g, "rb").read()
    write_onboard(os.path.join(a.out, "nvram", "ddrshine"), G)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
