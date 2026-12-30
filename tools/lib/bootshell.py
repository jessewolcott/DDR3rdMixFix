"""Let the installer menu's BOOT INSTALLED start a 3rd-era game.

The boot shell in the onboard flash (PS-X EXE header at 0x24, program at 0x824, loaded at
0x80300000) works out for itself where it was started from: with DIP switch 4 off (CD) it assumes the
CD and installs from /cdrom/game.dat. BOOT INSTALLED (lib/k573tools/k573/fancymenu/boot.c) starts the
shell with DIP 4 still off, so it stopped at "ERROR 140 File not found. FILE=/cdrom/game.dat".

The shell on the flash is only ever started from the flash, so the check isn't needed: patch() turns
its branch into a nop, and the shell always looks for itself in the PC cards and the onboard flash.
    Korea 2 0x8030c644, PLUS 0x8030d620:  beqz v0, +0x18 (10400018) -> nop
A normal boot (DIP 4 on) never took that branch.
"""
import struct

BASE, START = 0x80300000, 0x824
CODE = struct.pack("<5I", 0x97A20014, 0, 0x30420008, 0x10400018, 0x2411FFFF)
#      lhu v0,0x14(sp); nop; andi v0,v0,8 (DIP 4); beqz v0,not flash; addiu s1,zero,-1


def patch(img, log=print):
    """Patch the shell in the onboard image `img` (bytearray) in place. The caller reseals."""
    size = struct.unpack_from("<I", img, 0x24 + 0x1C)[0]
    shell = bytes(img[START:START + size])
    if img[0x24:0x2C] != b"PS-X EXE" or shell.count(CODE) != 1:
        raise SystemExit(f"boot shell: {shell.count(CODE)} matches for the DIP switch 4 check, expected 1")
    at = shell.index(CODE) + 12
    struct.pack_into("<I", img, START + at, 0)
    log(f"boot shell {BASE + at:08x} 10400018 -> 00000000  don't check DIP switch 4 (BOOT INSTALLED)")
