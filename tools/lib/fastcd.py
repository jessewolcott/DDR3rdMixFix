"""Faster CD loading for the merged games: one audio folder, wheel-order layout, 8x on Korea 2.

The games read a folder's listing once and keep it, but only for one folder at a time. With the
added songs in a second folder, every wheel step from one folder to the other made Korea 2 go back
to the start of the disc for the listing, and made PLUS identify the drive, mount the disc and set
its speed all over again. So all the audio goes in one folder, as on Konami's discs.

* Names. Korea 2 reads at most 4 sectors of a folder. A directory entry takes 33 bytes plus the
  name, so "D0000.DAT" (42 bytes) stops at about 190 files and a 3-character name (36 bytes) at 223. Audio
  file i gets name(n), two base-36 digits with a dot ("0.0", "0.1", ... "6.3"), where n is its place in
  order(): the previews as the wheel shows them going right, then the songs, then the rest.
* Layout. disc_order() puts files on the disc by those names, for both games together: the wheel's
  next preview is the next file, also on the omni disc, where the games have the same wheel.
* Speed. At start-up the game sends the drive SET CD SPEED: Korea 2 asks for 0x161 KB/s (2x), PLUS
  for 0x584 (8x). set_speed() gives Korea 2 PLUS's value (0x8009310c).
"""
import re
import struct

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SHORT = re.compile(r"[0-9A-Z]\.[0-9A-Z]")
LISTING_MAX = 4 * 2048                   # Korea 2's folder buffer; PLUS's is twice that
SPEED_2X, SPEED_8X = 0x24040161, 0x24040584      # addiu a0,zero,KB/s in the delay slot of the jal


def name(n):
    """Disc file name number n: 0 -> "0.0", 35 -> "0.Z", 36 -> "1.0"."""
    return f"{DIGITS[n // 36]}.{DIGITS[n % 36]}"


def order(recs, count):
    """Audio file numbers 0..count-1 in disc order. recs: 56-byte song records (+10 song, +11
    preview, +20 wheel slot: the first song, then right goes from the highest slot down)."""
    w = sorted((r for r in recs if r[20]), key=lambda r: r[20])
    w = w[:1] + w[:0:-1]
    seq = [r[11] for r in w] + [r[10] for r in w] + list(range(count))
    out = [i for i in dict.fromkeys(seq) if i < count]
    assert sorted(out) == list(range(count))
    return out


def names(recs, count):
    """{audio file number: disc file name}; checks that the folder's listing fits Korea 2."""
    per_sector = 2048 // 36
    first = (2048 - 2 * 34) // 36                # "." and ".." come first
    assert count <= first + (LISTING_MAX // 2048 - 1) * per_sector, f"{count} files don't fit one folder"
    return {i: name(n) for n, i in enumerate(order(recs, count))}


def rename(img, folder, table):
    """Rewrite every "/FOLDER/Dnnnn.DAT" string in the flash image (also in the old, unused copy of
    the program: makedisc checks that each path in the image is on the disc). Returns the count."""
    pat = re.compile(rb"/" + folder.encode() + rb"/D(\d{4})\.DAT\0")
    new, n = pat.subn(lambda m: f"/{folder}/{table[int(m[1])]}".encode().ljust(15, b"\0"), bytes(img))
    img[:] = new
    return n


def set_speed(exe, base, log):
    """Ask the drive for 8x where the program asks for 2x (exe: bytearray, patched in place)."""
    at = [o for o in range(0x804, len(exe) - 3, 4) if struct.unpack_from("<I", exe, o)[0] == SPEED_2X
          and exe[o - 1] >> 2 == 3]                                # after a jal
    fast = [o for o in range(0x804, len(exe) - 3, 4) if struct.unpack_from("<I", exe, o)[0] == SPEED_8X]
    assert len(at) + len(fast) == 1, "SET CD SPEED call not found"
    if at:
        struct.pack_into("<I", exe, at[0], SPEED_8X)
        log.append(f"CD speed {base + at[0] - 0x800:08x}: 0x161 KB/s (2x) -> 0x584 (8x)")


def disc_order(files):
    """A disc's {path: source} with the files named by name() sorted by name, then folder, in the
    place of the first of them; the rest keeps its order."""
    short = sorted((p for p in files if SHORT.fullmatch(p.rsplit("/", 1)[-1])),
                   key=lambda p: (p.rsplit("/", 1)[-1], p))
    if not short:
        return files
    rest = [p for p in files if p not in set(short)]
    at = next(k for k, p in enumerate(files) if p in set(short))
    return {p: files[p] for p in rest[:at] + short + rest[at:]}
