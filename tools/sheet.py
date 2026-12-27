"""Contact sheet of a run's snapshots: python tools/sheet.py SNAPDIR OUT.png [cols] [first] [last]

    python tools/sheet.py Source/runs/k2fix/play/snap Source/runs/k2fix/play/sheet.png 6
    python tools/sheet.py Source/runs/k2fix/play/snap sheet.png 4 10 22   # snapshots 10..21 only

Every PNG in SNAPDIR (sorted by name) is scaled to 320x240 and laid out `cols` per row, with its
file name above it in yellow. first/last slice the sorted list (Python slice semantics).
Needs Pillow.
"""
import os
import sys

from PIL import Image, ImageDraw


def sheet(d, out, cols=6, first=0, last=None):
    """Write a contact sheet of the PNGs in folder d to the file out (see the module docstring)."""
    fs = sorted(f for f in os.listdir(d) if f.endswith(".png"))[first:last]
    ims = [Image.open(os.path.join(d, f)).convert("RGB") for f in fs]
    w, h = 320, 240
    s = Image.new("RGB", (w * cols, (h + 12) * ((len(ims) + cols - 1) // cols)))
    dr = ImageDraw.Draw(s)
    for i, (f, im) in enumerate(zip(fs, ims)):
        x, y = (i % cols) * w, (i // cols) * (h + 12)
        s.paste(im.resize((w, h)), (x, y + 12))
        dr.text((x + 2, y), f, fill=(255, 255, 0))
    s.save(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    sheet(a[0], a[1], int(a[2]) if len(a) > 2 else 6, int(a[3]) if len(a) > 3 else 0, int(a[4]) if len(a) > 4 else None)
