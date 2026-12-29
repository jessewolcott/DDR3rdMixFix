"""One wheel: every song in the game's main mode, and 2ndMIX mode retired.

Stock, a mode lists only its own songs (flags at record byte +12: 0x1 2ndMIX, 0x2 3rdMIX, 0x4 S.S.R. on
Korea 2 / the PLUS set on PLUS). records() gives every song the main mode's bit (0x4) and takes
0x1 away: with 0x1 set, Korea 2 hangs on the loading screen when the song is picked in S.S.R. The old 2ndMIX
songs join Korea 2's 3rdMIX mode too, like its other songs.

2ndMIX mode is then empty, so program() takes away the ways in:
  * its title code (Korea 2 <<>>, PLUS <<) now names the main mode, so entering it does nothing;
  * Korea 2's 3rdMIX title no longer draws the blinking "Press <<>> to play 2ndMIX" picture (PLUS has none).
"""
import struct

MAIN = 0x4                     # S.S.R. on Korea 2, the PLUS set on PLUS
REMOVED = 0x400

# title codes, three 10-byte slots: 0 left, 1 right, 0xff ends a code, then its mode
CODES = {"k2": ("00000001010100 01ff02", "00000101ff00", "000100ff01"),
         "plus": ("010101ff01", "0000ff00", "000100ff02")}          # the second slot is 2ndMIX's
MAIN_MODE = 2                  # the mode byte of the main mode, on both games


def records(target, recs):
    """The records (56 bytes each) with every listed song in the main mode and none in 2ndMIX mode.
    A 2ndMIX song without a MANIAC double rating gets its ANOTHER one: the charts are the same."""
    out = []
    for r in recs:
        f = struct.unpack_from("<I", r, 12)[0]
        r = bytearray(r)
        if f & 7 and not f & REMOVED:
            r[12] = (r[12] & ~1) | MAIN
            if f & 1:
                if target == "k2":
                    r[12] |= 2
                if not r[18] >> 4:
                    r[18] |= r[17] & 0xF0
        out.append(bytes(r))
    return out


def program(target, exe, log):
    """Patch the program (a PS-X EXE bytearray, load address 0x80010000) in place."""
    slots = [bytes.fromhex(c) for c in CODES[target]]
    table = b"".join(c.ljust(10, b"\0") for c in slots)
    n = exe.count(table)
    assert n == 1, f"title code table: {n} matches"
    o = exe.index(table) + 10 + len(slots[1]) - 1
    assert exe[o] == 0
    log.append(f"2ndMIX title code {0x80010000 - 0x800 + o:08x}: mode {exe[o]} -> {MAIN_MODE} (the main mode: does nothing)")
    exe[o] = MAIN_MODE
    if target == "k2":
        # addiu v0,zero,1 ; bne v1,v0,skip ; addiu s1,zero,0xff ; move a0,s5 ; move a1,s4 ;
        # lh a2,4(s2) ; lh a3,6(s2) ; addiu s0,zero,0x42: mode 1's sprite, 255 x 66
        pat = struct.pack("<I", 0x24020001), struct.pack("<7I", 0x241100FF, 0x02A02021, 0x02802821, 0x86460004, 0x86470006,
                                                         0x24100042, 0xAFB10010)
        hits = [i for i in range(0x800, len(exe) - 40, 4) if exe[i:i + 4] == pat[0] and exe[i + 8:i + 36] == pat[1]]
        assert len(hits) == 1, f"title overlay: {len(hits)} matches"
        o = hits[0] + 4
        w = struct.unpack_from("<I", exe, o)[0]
        assert w >> 16 == 0x1462, f"title overlay branch: {w:08x}"
        struct.pack_into("<I", exe, o, 0x10000000 | w & 0xFFFF)
        log.append(f"title overlay {0x80010000 - 0x800 + o:08x}: {w:08x} -> {0x10000000 | w & 0xFFFF:08x} (never drawn)")
