"""MAME runs for the 3rd-era mixes, on DDRShine's `ddrshine` machine (a 573 with the digital
I/O board, a 32 MB card in slot 2, no cassette; see H:/Github/DDRShine/tools/mame/README.md).

    # install menu entry N of a test disc (tools/testdisc.py) into a fresh flash -> OUT/nvram
    python tools/mame3.py install --chd Source/discs/t/t.chd --entry 1 --out Source/runs/x
    # boot that flash and run a sequence file (tools/mame/lua/seq.lua); snapshots in OUT/snap
    python tools/mame3.py run --out Source/runs/x --seq seq.txt [--chd ...] [--name boot1] [--test-hold 8]

`run` works on a copy of OUT/nvram (OUT/<name>/nvram), so the installed flash stays clean.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "lib"))
MAME_DIR = os.environ.get("DDR3_MAME", r"H:\Github\mame")
LUA = os.path.join(HERE, "mame", "lua")
TIMEOUT = int(os.environ.get("DDR3_MAME_TIMEOUT", "3600"))


def _common(chd, nv, snaps, video=False, debug=False):
    return [os.path.join(MAME_DIR, "ksys573.exe"), "ddrshine", "-cdrom", chd, "-nvram_directory", nv,
            "-snapshot_directory", snaps, "-rompath", os.path.join(MAME_DIR, "roms"), "-nothrottle", "-sound", "none", "-skip_gameinfo",
            "-window"] + ([] if video else ["-video", "none"]) + (["-debug", "-debugger", "none", "-log"] if debug else [])


def install(chd, entry, out):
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
                                                  os.path.join(LUA, "install.lua")],
                       cwd=MAME_DIR, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    open(os.path.join(out, "install.log"), "w").write(r.stdout + r.stderr)
    json.dump({"chd": chd, "entry": entry, "menu": meta["menu"][entry]}, open(os.path.join(out, "install.json"), "w"))
    print("installed", meta["menu"][entry]["title"], "->", nv, "rc", r.returncode)


def run(out, seq, name="run", chd=None, test_hold=0, keep_nvram=False, debug=False):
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
