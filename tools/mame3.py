"""MAME runs for the 3rd-era mixes, on DDRShine's `ddrshine` machine (a 573 with the digital
I/O board, a 32 MB card in slot 2, no cassette; see H:/Github/DDRShine/tools/mame/README.md).

    # install menu entry N of a test disc (tools/testdisc.py) into a fresh flash -> OUT/nvram
    python tools/mame3.py install --chd Source/discs/t/t.chd --entry 1 --out Source/runs/x
    # boot that flash and run a sequence file (tools/mame/lua/seq.lua); snapshots in OUT/snap
    python tools/mame3.py run --out Source/runs/x --seq seq.txt [--chd ...] [--name boot1] [--test-hold 8]

`run` works on a copy of OUT/nvram (OUT/<name>/nvram), so the installed flash stays clean.

Examples (docs/testing.md has the sequence-file format):

    # discs with the graphical menu ask "INSTALL MIX?": DDRS_CONFIRM=1 presses Start again
    DDRS_CONFIRM=1 python tools/mame3.py install --chd Source/out/discs/DDR3rdKorea2Fix/DDR3rdKorea2Fix.chd \
        --entry 0 --out Source/runs/t60_k2
    python tools/mame3.py run --out Source/runs/t60_k2 --seq Source/seq/t60_k2_idle.txt --name idle
    python tools/mame3.py run --out Source/runs/k2fix2 --seq my_watch.txt --name long --debug  # wp/bp -> error.log

Files: OUT/nvram (installed flash, card, RTC), OUT/install.json (chd, entry, menu entry),
OUT/install.log, OUT/snap_install/; per run OUT/<name>/snap/*.png, OUT/<name>/mame.log (the
script's "ddr3: ..." lines and MAME's output), OUT/<name>/error.log with --debug, and RAM dumps
from `dump`. An install takes about 15 minutes of emulated time (900 s), run unthrottled.
Environment: DDR3_MAME (MAME folder with ksys573.exe and roms/, default H:\Github\mame),
DDR3_MAME_TIMEOUT (seconds, default 3600), DDRS_CONFIRM (see above).
MAME prints "digital-id.bin WRONG CHECKSUMS ... might not run correctly" for the ddrshine
machine's self-made DS2401 ID; that's expected and harmless (docs/troubleshooting.md).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib", "k573tools", "k573"))   # the shared library
MAME_DIR = os.environ.get("DDR3_MAME", r"H:\Github\mame")
LUA = os.path.join(HERE, "mame", "lua")                     # seq.lua
LIB_LUA = os.path.join(os.path.dirname(HERE), "lib", "k573tools", "mame", "lua")   # install.lua (shared)
TIMEOUT = int(os.environ.get("DDR3_MAME_TIMEOUT", "3600"))


def _common(chd, nv, snaps, video=False, debug=False):
    """The MAME command line shared by install and run: the ddrshine machine with the CHD as its
    CD, the given nvram and snapshot folders, unthrottled, no sound, no window output unless
    video, and with debug the debugger (no UI) plus -log (error.log)."""
    return [os.path.join(MAME_DIR, "ksys573.exe"), "ddrshine", "-cdrom", chd, "-nvram_directory", nv,
            "-snapshot_directory", snaps, "-rompath", os.path.join(MAME_DIR, "roms"), "-nothrottle", "-sound", "none", "-skip_gameinfo",
            "-window"] + ([] if video else ["-video", "none"]) + (["-debug", "-debugger", "none", "-log"] if debug else [])


def install(chd, entry, out):
    """Install menu entry `entry` of the disc `chd` into fresh flash at OUT/nvram.

    Reads the menu from the .json next to the CHD (written by makedisc.py or testdisc.py) to
    work out how many menu-right presses reach the entry. Drives the installer with
    lib/k573tools/mame/lua/install.lua for 900 emulated seconds. Writes OUT/install.json and install.log.
    Does not set DDRS_CONFIRM: set it yourself for discs with the graphical menu."""
    import installer
    out = os.path.abspath(out)
    chd = os.path.abspath(chd)
    meta = json.load(open(os.path.splitext(chd)[0] + ".json"))
    nv, snaps = os.path.join(out, "nvram"), os.path.join(out, "snap_install")
    shutil.rmtree(nv, ignore_errors=True)
    shutil.rmtree(snaps, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, DDRS_STOP="900", DDRS_MIX_PRESSES=str(installer.presses_for(entry, len(meta["menu"]))))
    r = subprocess.run(_common(chd, nv, snaps) + ["-snapname", "inst_%i", "-autoboot_script",
                                                  os.path.join(LIB_LUA, "install.lua")],
                       cwd=MAME_DIR, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    open(os.path.join(out, "install.log"), "w").write(r.stdout + r.stderr)
    json.dump({"chd": chd, "entry": entry, "menu": meta["menu"][entry]}, open(os.path.join(out, "install.json"), "w"))
    print("installed", meta["menu"][entry]["title"], "->", nv, "rc", r.returncode)


def run(out, seq, name="run", chd=None, test_hold=0, keep_nvram=False, debug=False):
    """Boot the flash installed at OUT/nvram (a copy of it) and play the sequence file `seq`.

    name: subfolder for this run; chd: disc to boot with (default: the one it was installed
    from, per install.json); test_hold: hold TEST for the first N s (resets the RTC/backup);
    keep_nvram: keep the run's nvram copy; debug: MAME debugger on (needed by wp/rp/bp/bps).
    Returns the run folder OUT/<name>."""
    out = os.path.abspath(out)
    chd = os.path.abspath(chd) if chd else json.load(open(os.path.join(out, "install.json")))["chd"]
    d = os.path.join(out, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    nv = os.path.join(d, "nvram")
    shutil.copytree(os.path.join(out, "nvram"), nv)
    snaps = os.path.join(d, "snap")
    env = dict(os.environ, DDR3_SEQ=os.path.abspath(seq), DDR3_OUT=d, DDR3_TEST_HOLD=str(test_hold))
    r = subprocess.run(_common(chd, nv, snaps, debug=debug) + ["-snapname", "%i", "-autoboot_script",
                                                              os.path.join(LUA, "seq.lua")],
                       cwd=d if debug else MAME_DIR, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    open(os.path.join(d, "mame.log"), "w").write(r.stdout + r.stderr)
    if not keep_nvram:
        shutil.rmtree(nv, ignore_errors=True)
    print("ran", name, "rc", r.returncode, "->", d)
    return d


def main():
    """Command line: `install` or `run` (see the module docstring)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("install")
    a.add_argument("--chd", required=True)
    a.add_argument("--entry", type=int, required=True)
    a.add_argument("--out", required=True)
    b = sub.add_parser("run")
    b.add_argument("--out", required=True)
    b.add_argument("--seq", required=True)
    b.add_argument("--name", default="run")
    b.add_argument("--chd")
    b.add_argument("--test-hold", type=float, default=0)
    b.add_argument("--keep-nvram", action="store_true")
    b.add_argument("--debug", action="store_true", help="MAME debugger on; wp/rp/bp hits land in <out>/<name>/error.log")
    x = ap.parse_args()
    if x.cmd == "install":
        install(x.chd, x.entry, x.out)
    else:
        run(x.out, x.seq, x.name, x.chd, x.test_hold, x.keep_nvram, x.debug)


if __name__ == "__main__":
    main()
