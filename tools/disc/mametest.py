"""Test an installer disc in MAME: install menu entry N on a fresh machine, power-cycle with
DIP 4 on and TEST held, boot the game from flash with the disc still in, drive it, take
screenshots and make contact sheets.

    python tools/disc/mametest.py --chd Source/discs/3rd-stock/3rd-stock.chd --entry 0 \\
        --out Source/runs/disc-k2 [--seq "60:C,62:S,70:S"] [--stop 200] [--every 10]

Needs DDRShine's `ddrshine` MAME machine (H:/Github/DDRShine/tools/mame/README.md: System 573,
digital I/O, 32 MB card in slot 2, no cassette) at DDRFIX_MAME (default H:/Github/mame).
OUT/install/  snapshots of the menu and the install (inst_*.png), install_sheet.png
OUT/boot/     snapshots of the boot (*.png), boot_sheet.png
Based on DDRShine's `ddrshine.py test` (H:/Github/DDRShine/tools/ddrshine.py cmd_test).

Example on a built disc (the .json next to the CHD gives the menu):

    python tools/disc/mametest.py --chd Source/out/discs/DDR3rdMixOmni/DDR3rdMixOmni.chd --entry 1 \
        --out Source/runs/omni_plus --seq "120:C,122:S,124:S" --stop 200

Unlike tools/mame3.py, this sets DDRS_CONFIRM=1 by itself when the disc's menu is graphical.
--seq is the short "time:keys" form of tools/disc/lua/boot.lua, not a sequence file; use
tools/mame3.py run for sequence files, watches and debugger breakpoints. Environment:
DDRFIX_MAME (MAME folder), DDRFIX_MAME_TIMEOUT (s, default 3600).

The runner is the shared library's (lib/k573tools/k573/disctest.py, a git submodule:
`git submodule update --init`), with its Lua scripts in lib/k573tools/mame/lua/.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "lib", "k573tools", "k573"))   # the shared library

import disctest  # noqa: E402
from disctest import *  # noqa: E402,F401,F403  run, sheet, MAME_DIR, LUA, TIMEOUT

if __name__ == "__main__":
    disctest.main(description=__doc__)
