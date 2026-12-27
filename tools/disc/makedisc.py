"""Build a SuperDisc-style installer disc for the 3rd-era mixes or 5thMIX.

    python tools/disc/makedisc.py build --preset omni --out Source/discs/omni-stock/omni.iso
    python tools/disc/makedisc.py build --preset 5th --out Source/discs/5th-stock/5th.iso
    python tools/disc/makedisc.py build --preset k2 --out Source/discs/k2-fix/k2.iso \\
        --onboard k2=Source/out/k2/GAME.DAT --card k2=Source/out/k2/CARD.DAT --cd-extra k2=Source/out/k2/DA2
    python tools/disc/makedisc.py size [--preset omni]     # what each game needs, vs CD/DVD sizes
    python tools/disc/makedisc.py selftest                 # rename+names on Korea2 == the DVD's IN/3KG

The disc holds the SuperDisc installer (PSX.EXE from the user's SuperDisc DVD, under its four
boot names) with our menu, each game's flash images under IN/, and each game's CD folder. The
installer copies the chosen images into the onboard flash and the PC card; the game then runs
from flash and reads its folder from this same disc, which stays in the drive. Each game reads
a folder of its own (cdpaths.py patches the folder name in its program), so games that both
use /DAT/ can share the disc. See docs/installer.md.

Game data comes from the stock discs under Source/ unless overridden per game:
  --onboard G=FILE   the 16 MB onboard flash image (GAME.DAT); patched programs go here
  --card G=FILE|none the PC card image (CARD.DAT)
  --cd G=DIR         a folder of CD files that replaces the stock folder (e.g. all songs)
  --cd-add G=DIR     files added to / replacing files in the stock folder
  --cd-extra G=DIR   the game's second folder: the CD audio of songs tools/merge3.py added, which
                     the program reads as /DA2/ (renamed to the game's extra_cd folder, e.g. 3KW)
  --title G=TEXT     the menu title
  --folder G=NAME    the disc folder (3 letters, as long as DAT). Two games may name the same
                     folder (e.g. USA reading Korea2's audio) if every file name they share holds
                     the same bytes; otherwise the build stops.
Every literal CD path in an onboard image (Korea2/USA name each file) must exist on the disc,
or the build stops: that catches a patched program whose song files weren't supplied.

Inputs (Source/ is git-ignored): the stand-alone discs at the K2_ISO, PLUS_GM, USA_* paths below;
PLUS's flash images at Source/work/3rdplus_G.bin / 3rdplus_C.bin (the SuperDisc DVD's IN/3PG and
IN/3PC); the SuperDisc PSX.EXE from the first of DVD_CANDIDATES that exists ($DDRFIX_SUPERDISC =
a DVD image or a PSX.EXE, Source/superdisc/PSX.EXE, DDRShine's DVD image). chdman.exe comes from
$DDRFIX_MAME (default H:\Github\mame). The graphical menu needs Pillow and numpy.

Outputs: OUT.iso, OUT.chd (unless --no-chd) and OUT.json: the menu, each game's folders and file
counts, the patches made ("/DAT/ -> /3KV/ x340", ...), the number of literal CD paths checked,
and which media it fits (MEDIA). tools/mame3.py and mametest.py read the .json to find the menu.

Based on DDRShine's disc builder (H:/Github/DDRShine/tools/builds.py make_disc, docs/superdisc.md;
both in the DDRShine repo).
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cdpaths  # noqa: E402
import installer  # noqa: E402
import isowrite  # noqa: E402
from iso9660 import Iso  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SOURCE = os.path.join(REPO, "Source")
WORK = os.path.join(SOURCE, "work")
MAME_DIR = os.environ.get("DDRFIX_MAME", r"H:\Github\mame")
# PSX.EXE comes from the user's SuperDisc DVD: a copy in this repo's Source/ if there is one,
# else DDRShine's (read only).
DVD_CANDIDATES = [os.environ.get("DDRFIX_SUPERDISC", ""), os.path.join(SOURCE, "superdisc", "PSX.EXE"),
                  r"H:\Github\DDRShine\Source\clarity-with-stage2-dvd.iso"]
BOOT_NAMES = ("PSX.EXE", "QSY.DXD", "SSW.BXF", "TSV.AXG")
DEFAULT_IMAGE = 0x80300454          # the installer's default image path ("/cdrom/IN/8G", 16 bytes)

SECTOR = 2048
MEDIA = [("CD-R 74 min (650 MB)", 333000), ("CD-R 80 min (700 MB)", 360000),
         ("CD-R 90 min (800 MB)", 405000), ("CD-R 99 min (870 MB)", 445500),
         ("DVD-R single layer (4.7 GB)", 2295104)]

K2_ISO = "DanceDanceRevolution 3rdMIX VerKorea2/DDR3RDKV2.ISO"
USA_IN = "DanceDanceRevolution_USA/DDR_USA_IN.ISO"
USA_GM = "DanceDanceRevolution_USA/DDR_USA_GM.ISO"
FIFTH_BIN = "573 - DDR 5th Mix/DDR5thMix.bin"
PLUS_GM = "DanceDanceRevolution_3rdMIX_PLUS/DDR_3RDPLUS_GM.ISO"

# Each game: its images (source, disc path), its CD folders (source iso, folder on that disc,
# folder on our disc), and the program folder renames that go with them.
GAMES = {
    "k2": dict(title="DDR 3rdMIX KOREA2", engine="3rdMIX", version="Ver.KOREA2",
               onboard=(K2_ISO, "GAME.DAT"), card=(K2_ISO, "CARD.DAT"),
               images=("IN/3KG", "IN/3KC"), cd=[(K2_ISO, "DAT", "3KV")],
               # songs added by tools/merge3.py read /DA2/ (the game's CD directory reader takes
               # at most 4 sectors of a folder, ~185 files, so they can't join DAT/)
               extra_cd=("DA2", "3KW")),
    "usa": dict(title="DDR USA", engine="3rdMIX", version="USA",
                # on hold: DDR USA's boot program needs DDR USA's own security cassette, which a
                # SuperDisc setup doesn't have (docs/boot-usa.md). Kept so the size report works.
                onboard=(USA_GM, "GAME.DAT"), card=None,
                images=("IN/USG", None), cd=[(USA_GM, "DAT", "USA"), (USA_GM, "MOV", "MOV")]),
    "plus": dict(title="DDR 3rdMIX PLUS", engine="3rdMIX", version="PLUS",
                 # the stand-alone PLUS image stops at ERROR 120 without its cassette; the SuperDisc
                 # DVD's PLUS image (IN/3PG + IN/3PC, a different shell build) boots. It already
                 # reads /3PL/ and is named IN/3PG / IN/3PC. Its audio is the PLUS game disc's DAT/,
                 # byte-identical to the DVD's 3PL/ (all 184 files compared)
                 onboard=os.path.join(SOURCE, "work", "3rdplus_G.bin"),
                 card=os.path.join(SOURCE, "work", "3rdplus_C.bin"),
                 images=("IN/3PG", "IN/3PC"), cd=[(PLUS_GM, "DAT", "3PL")],
                 extra_cd=("DA2", "3PM")),
    "5th": dict(title="DDR 5thMIX", engine="5thMIX", version="JAA",
                onboard=(FIFTH_BIN, "GAME.DAT"), card=(FIFTH_BIN, "CARD.DAT"),
                images=("IN/5G", "IN/5C"), cd=[(FIFTH_BIN, "DAT", "DAT")]),
}
# DDR USA is on hold (its boot needs its own security cassette, docs/boot-usa.md): the usa
# preset stays for testing, but no multi-game preset includes it.
PRESETS = {"k2": dict(games=["k2"], volume="DDR3K2FIX", header="3RD KOREA2"),
           "usa": dict(games=["usa"], volume="DDRUSAFIX", header="DDR USA"),
           "plus": dict(games=["plus"], volume="DDR3PLUSFIX", header="3RD PLUS"),
           "omni": dict(games=["k2", "plus"], volume="DDR3OMNI", header="3RD MIX OMNI"),
           "5th": dict(games=["5th"], volume="DDR5FIX", header="DDR 5TH FIX")}
BANNER_RGB = {"k2": (150, 40, 70), "usa": (30, 60, 150), "plus": (150, 110, 20), "5th": (40, 120, 70)}


def source_path(rel):
    """Absolute path of a Source/-relative disc image; a .bin (MODE1/2352) is converted to an
    .iso in Source/work first (bin_to_iso)."""
    p = os.path.join(SOURCE, rel)
    if p.lower().endswith(".bin"):
        return bin_to_iso(p)
    return p


def bin_to_iso(path):
    """A MODE1/2352 .bin -> a 2048-byte-sector .iso in Source/work (made once)."""
    out = os.path.join(WORK, os.path.splitext(os.path.basename(path))[0] + ".iso")
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(path):
        return out
    os.makedirs(WORK, exist_ok=True)
    n = os.path.getsize(path) // 2352
    with open(path, "rb") as f, open(out + ".part", "wb") as g:
        for i in range(n):
            s = f.read(2352)
            if s[15] != 1:
                raise SystemExit(f"{path}: sector {i} isn't MODE1")
            g.write(s[16:16 + SECTOR])
    os.replace(out + ".part", out)
    return out


def superdisc_exe():
    """The SuperDisc installer program (PSX.EXE bytes) from the first DVD_CANDIDATES entry that
    exists: a PSX.EXE file is read as is, an image has PSX.EXE read out of it. SystemExit if none."""
    for c in DVD_CANDIDATES:
        if not c or not os.path.exists(c):
            continue
        if c.upper().endswith(".EXE"):
            return open(c, "rb").read()
        iso = Iso(c)
        try:
            return iso.read_file("PSX.EXE")
        finally:
            iso.close()
    raise SystemExit("no SuperDisc PSX.EXE: set DDRFIX_SUPERDISC to the DVD image or a PSX.EXE, "
                     "or put PSX.EXE in Source/superdisc/")


def _kv(pairs, games):
    """Parse repeated GAME=VALUE options into {game: value}; SystemExit for an unknown game."""
    out = {}
    for p in pairs or []:
        g, _, v = p.partition("=")
        if g not in games or not v:
            raise SystemExit(f"{p!r}: want GAME=VALUE with GAME one of {', '.join(games)}")
        out[g] = v
    return out


def read_image(spec):
    """(iso rel, path) or a file path -> bytes."""
    if isinstance(spec, tuple):
        iso = Iso(source_path(spec[0]))
        try:
            return iso.read_file(spec[1])
        finally:
            iso.close()
    return open(spec, "rb").read()


def dir_files(d):
    """{NAME (upper case): ("file", absolute path)} for the plain files in folder d."""
    out = {}
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            out[name.upper()] = ("file", os.path.abspath(p))
    return out


def plan(game_ids, over):
    """Work out the disc's contents and patch each game's onboard image.

    game_ids: games in menu order (GAMES keys); over: {'onboard', 'card', 'cd', 'cd_add',
    'cd_extra', 'title', 'folder': {game: value}} from the command line.
    Per game: collect its CD folder(s) (stock, or --cd / --cd-add), the --cd-extra second folder,
    rename the folder strings in the program (cdpaths.rename_folder), name the images
    (cdpaths.name_images), reseal checksum.dat if the image has one, and check that every literal
    CD path the program names is on the disc.
    Returns (menu, files, report): menu = [(title, onboard path, card path or None)] for the
    installer; files = {disc path: isowrite source}; report = one dict per game for the .json.
    Raises SystemExit on a missing file, a folder clash or an unexpected image."""
    menu, files, report = [], {}, []
    used_folders = {}
    for gid in game_ids:
        g = dict(GAMES[gid])
        title = over["title"].get(gid, g["title"])
        onboard_spec = over["onboard"].get(gid, g["onboard"])
        card_spec = over["card"].get(gid, g["card"])
        if card_spec == "none":
            card_spec = None
        img_g, img_c = g["images"]
        cd = list(g["cd"])
        if gid in over["folder"]:
            new = over["folder"][gid].upper()
            cd[0] = (cd[0][0], cd[0][1], new)
        r = {"game": gid, "title": title, "onboard": onboard_spec if isinstance(onboard_spec, str) else
             f"{onboard_spec[0]}:{onboard_spec[1]}", "card": None if card_spec is None else
             card_spec if isinstance(card_spec, str) else f"{card_spec[0]}:{card_spec[1]}", "folders": {}}
        # CD folders
        for k, (iso_rel, src_dir, dst_dir) in enumerate(cd):
            shared_with = used_folders.get(dst_dir)
            used_folders.setdefault(dst_dir, gid)
            fl = {}
            if k == 0 and gid in over["cd"]:
                fl = dir_files(over["cd"][gid])
            else:
                iso_path = source_path(iso_rel)
                for p, (lba, size) in isowrite.tree(iso_path).items():
                    if p.startswith(src_dir + "/"):
                        fl[p[len(src_dir) + 1:]] = ("iso", iso_path, lba, size)
            if k == 0 and gid in over["cd_add"]:
                fl.update(dir_files(over["cd_add"][gid]))
            for name, src in fl.items():
                p = f"{dst_dir}/{name}"
                if shared_with and p in files and not same_bytes(files[p], src):
                    # two games may share a folder (--folder usa=3KV) only where their files agree
                    raise SystemExit(f"{gid}: {p} differs from {shared_with}'s file of that name; "
                                     f"give {gid} its own folder")
                files[p] = src
            r["folders"][dst_dir] = len(fl)
        extra = None
        if gid in over.get("cd_extra", {}):
            if "extra_cd" not in g:
                raise SystemExit(f"{gid}: no second CD folder defined for it (GAMES[{gid!r}]['extra_cd'])")
            src_dir, dst_dir = g["extra_cd"]
            if dst_dir in used_folders:
                raise SystemExit(f"{gid}: folder {dst_dir} is already used by {used_folders[dst_dir]}")
            used_folders[dst_dir] = gid
            fl = dir_files(over["cd_extra"][gid])
            for name, src in fl.items():
                files[f"{dst_dir}/{name}"] = src
            r["folders"][dst_dir] = len(fl)
            extra = (src_dir, dst_dir)
        # images: folder renames and image names in the onboard program
        G = bytearray(read_image(onboard_spec))
        was_sealed = cdpaths.onboard_sealed(G)
        notes = []
        for iso_rel, src_dir, dst_dir in cd + ([(None,) + extra] if extra else []):
            if src_dir != dst_dir:
                n = cdpaths.rename_folder(G, src_dir, dst_dir)
                if n == 0:
                    raise SystemExit(f"{gid}: no '/{src_dir}/' or '/{dst_dir}/' in the onboard image")
                notes.append(f"/{src_dir}/ -> /{dst_dir}/ x{abs(n)}" + (" (already)" if n < 0 else ""))
        for off, old, new, why in g.get("image_patches", []):
            if G[off:off + len(new)] == new:
                notes.append(why + " (already)")
            elif G[off:off + len(old)] == old:
                G[off:off + len(new)] = new
                notes.append(why)
            else:
                raise SystemExit(f"{gid}: unexpected bytes at 0x{off:x}: {G[off:off + len(old)].hex()}")
        names = cdpaths.name_images(G, img_g, img_c if card_spec else None)
        notes.append(", ".join(f"{k} -> {v} x{n}" for (k, n), v in zip(names.items(), (img_g, img_c)) if n))
        # The flash boot shells of 5thMIX and DDR USA check these sums at every boot (ERROR 177
        # "Checksum error" otherwise, seen in MAME); Korea2's doesn't. Reseal whenever the image
        # has a valid checksum.dat, even one that didn't match its image as it came (USA's
        # game-disc image), so every game boots and FLASH ROM CHECK passes.
        if cdpaths.has_checksum(G) and not cdpaths.onboard_sealed(G):
            cdpaths.reseal_onboard(G)
            notes.append("checksum.dat resealed" + ("" if was_sealed else " (it didn't match as it came)"))
        elif not cdpaths.has_checksum(G):
            notes.append("no checksum.dat at 0xFE0000; left alone")
        r["patches"] = notes
        files[img_g] = ("bytes", bytes(G))
        if card_spec:
            files[img_c] = ("bytes", read_image(card_spec)) if isinstance(card_spec, tuple) else \
                ("file", os.path.abspath(card_spec))
        # the program's literal CD paths must be on the disc
        missing = sorted(p for p in cdpaths.literal_paths(bytes(G)) if p not in files
                         and p.split("/")[0] in used_folders)
        foreign = sorted(p for p in cdpaths.literal_paths(bytes(G)) if p.split("/")[0] not in used_folders)
        if missing:
            raise SystemExit(f"{gid}: the program reads {len(missing)} files that aren't on the disc: "
                             f"{missing[:8]}")
        r["literal_paths"] = len(cdpaths.literal_paths(bytes(G)))
        if foreign:
            r["unplaced_paths"] = foreign[:20]
        menu.append((title, "/cdrom/" + img_g, "/cdrom/" + img_c if card_spec else None))
        report.append(r)
    return menu, files, report


def same_bytes(a, b):
    """True if two isowrite sources hold the same bytes (compared by size, then content key)."""
    if a == b:
        return True
    if _size(a) != _size(b):
        return False
    k = isowrite._content_keys({"a": a, "b": b}, {"a": _size(a), "b": _size(b)})
    return k["a"] == k["b"]


def _size(src):
    """Byte size of an isowrite source: ("iso", path, lba, size), ("file", path) or ("bytes", data)."""
    return src[3] if src[0] == "iso" else os.path.getsize(src[1]) if src[0] == "file" else len(src[1])


def menu_exe(menu, style="graphical", header="DDR FIX", game_ids=(), video=None):
    """The installer PSX.EXE with our menu written in.

    menu: [(title, onboard path, card path)]; style: "graphical" or "text"; header: the
    graphical menu's header line; game_ids: for each entry's banner colour and info lines;
    video: background video file/folder, "none", or None for the default (cached in
    Source/work/menu-video-<budget>.bin). Returns the program bytes."""
    exe = bytearray(superdisc_exe())
    exe = installer.write_menu(exe, menu)
    # the installer opens its default image (/cdrom/IN/8G) at start-up and stops with ERROR 113
    # if it isn't there; point it at our first entry's image instead
    o = installer._o(DEFAULT_IMAGE)
    if bytes(exe[o:o + 13]) != b"/cdrom/IN/8G\0":
        raise SystemExit(f"unexpected default image path in PSX.EXE: {bytes(exe[o:o + 16])!r}")
    exe[o:o + 16] = menu[0][1].encode().ljust(16, b"\0")
    if style == "graphical":
        import fancymenu
        import mdecvid
        fancymenu.set_header(header, "INSTALLER")
        ents = []
        for (title, _, _), gid in zip(menu, game_ids):
            g = GAMES[gid]
            ents.append({"title": title, "banner": fancymenu.plain_banner(title, BANNER_RGB.get(gid, (40, 60, 140))),
                         "info": [("engine", g["engine"]), ("ver", g["version"])]})
        table = fancymenu.table_address(exe)
        room = fancymenu.DATA_MAX - len(fancymenu.data_block(table, ents)) - 4096
        vid = None
        if video != "none":
            budget = min(room, 600 * 1024)
            cache = os.path.join(WORK, f"menu-video-{budget}.bin")
            if video is None and os.path.exists(cache):
                vid = open(cache, "rb").read()
            else:
                frames = mdecvid.default_frames(32) if video is None else mdecvid.frames_from(video)
                vid = mdecvid.encode_frames(frames, budget)
                if video is None:
                    os.makedirs(WORK, exist_ok=True)
                    open(cache, "wb").write(vid)
        exe = bytearray(fancymenu.install(bytes(exe), fancymenu.data_block(table, ents, vid)))
    return bytes(exe)


def build(out_iso, game_ids, over, style="graphical", chd=True, volume="DDRFIX", header="DDR FIX",
          video=None):
    """Build the disc: plan(), the installer under its four boot names, then the ISO (identical
    files stored once), the CHD (chd=True; needs chdman) and the .json.

    out_iso: output path; game_ids, over: as for plan(); style: menu style; volume: ISO volume id;
    header: menu header; video: as for menu_exe(). Returns the dict written to the .json."""
    menu, files, report = plan(game_ids, over)
    exe = menu_exe(menu, style, header, game_ids, video)
    for n in BOOT_NAMES:
        files[n] = ("bytes", exe)
    if any(c is None for _, _, c in menu):
        # an entry without a card image: the installer then falls back to /cdrom/CARD.DAT
        # (ERROR 151 "File not found" without it); an empty one writes nothing, as on the DVD
        files["CARD.DAT"] = ("bytes", b"")

    def key(p):         # root files, then the game folders, then the images
        top = p.split("/")[0] if "/" in p else ""
        return (0 if not top else 2 if top == "IN" else 1, p)
    ordered = {p: files[p] for p in sorted(files, key=key)}
    os.makedirs(os.path.dirname(os.path.abspath(out_iso)), exist_ok=True)
    sectors = isowrite.write(out_iso + ".part", ordered, volume_id=volume, dedup=True)
    os.replace(out_iso + ".part", out_iso)
    result = {"iso": os.path.abspath(out_iso), "sectors": sectors, "bytes": sectors * SECTOR,
              "menu": [{"title": t, "onboard": g, "card": c} for t, g, c in menu],
              "menu_style": style, "games": report, "fits": fits(sectors)}
    if chd:
        out_chd = os.path.splitext(out_iso)[0] + ".chd"
        if os.path.exists(out_chd):
            os.remove(out_chd)
        subprocess.run([os.path.join(MAME_DIR, "chdman.exe"), "createcd", "-i", out_iso, "-o", out_chd],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        result["chd"] = os.path.abspath(out_chd)
    json.dump(result, open(os.path.splitext(out_iso)[0] + ".json", "w"), indent=1)
    return result


def fits(sectors):
    """{media name: True if a disc of this many 2048-byte sectors fits} for each MEDIA entry."""
    return {name: sectors <= cap for name, cap in MEDIA}


def size_report(game_ids, over):
    """Print the space each top-level folder takes and an estimated total against each MEDIA size
    (an estimate: identical files are counted twice here, unlike in the real build)."""
    menu, files, report = plan(game_ids, over)
    exe_sz = 330 * 1024 + 0xE0000      # PSX.EXE plus the graphical menu's 0xE0000-byte prefix
    per = {}
    for p, src in files.items():
        top = p.split("/")[0]
        per[top] = per.get(top, 0) + (_size(src) + SECTOR - 1) // SECTOR
    total = sum(per.values()) + (exe_sz + SECTOR - 1) // SECTOR + 400   # + PSX.EXE (shared), dirs, pad
    for k, v in sorted(per.items()):
        print(f"  {k:4} {v * SECTOR / 1e6:8.1f} MB")
    print(f"  total about {total * SECTOR / 1e6:.1f} MB ({total} sectors)")
    for name, cap in MEDIA:
        print(f"    {name:28} {'fits' if total <= cap else 'TOO BIG'} ({(cap - total) * SECTOR / 1e6:+.1f} MB)")


def selftest():
    """Korea2 from DDR3RDKV2.ISO with our patches must equal the SuperDisc DVD's IN/3KG.

    Renames /DAT/ to /3KV/ and names the images IN/3KG / IN/3KC on the stock Korea 2 image, then
    compares with the DVD's IN/3KG. Needs the DVD *image* (an .iso among DVD_CANDIDATES; a bare
    PSX.EXE isn't enough: then the next() below raises StopIteration). Prints the result and
    returns True if equal (or if the Korea 2 disc is missing, which skips the test)."""
    if not os.path.exists(source_path(K2_ISO)):
        print("selftest needs", K2_ISO, "in Source/ (the 3rd-mix repo); skipped")
        return True
    dvd = next(c for c in DVD_CANDIDATES if c and c.lower().endswith(".iso") and os.path.exists(c))
    G = bytearray(read_image(GAMES["k2"]["onboard"]))
    cdpaths.rename_folder(G, "DAT", "3KV")
    cdpaths.name_images(G, "IN/3KG", "IN/3KC")
    ref = Iso(dvd).read_file("IN/3KG")
    print("k2 patched == DVD IN/3KG:", bytes(G) == ref)
    return bytes(G) == ref


def main():
    """Command line: build, size or selftest (see the module docstring)."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "size"):
        b = sub.add_parser(name)
        b.add_argument("--preset", choices=sorted(PRESETS), default=None)
        b.add_argument("--game", action="append", choices=sorted(GAMES), help="games in menu order")
        for opt in ("onboard", "card", "cd", "cd-add", "cd-extra", "title", "folder"):
            b.add_argument("--" + opt, action="append", metavar="GAME=VALUE")
        if name == "build":
            b.add_argument("--out", required=True)
            b.add_argument("--text-menu", action="store_true")
            b.add_argument("--video", help="background video file / PNG folder, or none")
            b.add_argument("--no-chd", action="store_true")
    sub.add_parser("selftest")
    a = ap.parse_args()
    if a.cmd == "selftest":
        sys.exit(0 if selftest() else 1)
    preset = PRESETS.get(a.preset or "", {})
    games = a.game or preset.get("games")
    if not games:
        raise SystemExit("give --preset or --game")
    over = {k: _kv(getattr(a, k.replace("-", "_")), games) for k in ("onboard", "card", "cd", "title", "folder")}
    over["cd_add"] = _kv(a.cd_add, games)
    over["cd_extra"] = _kv(a.cd_extra, games)
    if a.cmd == "size":
        size_report(games, over)
        return
    r = build(a.out, games, over, "text" if a.text_menu else "graphical", not a.no_chd,
              preset.get("volume", "DDRFIX"), preset.get("header", "DDR FIX"), a.video)
    for i, m in enumerate(r["menu"]):
        print(f"{i:2} {m['title']:28} {m['onboard']} {m['card'] or '-'}")
    for g in r["games"]:
        print(f"   {g['game']}: folders {g['folders']}; {'; '.join(g['patches'])}; "
              f"{g['literal_paths']} literal CD paths, all on the disc")
    print(f"wrote {r['iso']} ({r['bytes'] / 1e6:.1f} MB)" + (f" and {r['chd']}" if r.get("chd") else ""))
    print("fits: " + ", ".join(k for k, v in r["fits"].items() if v))


if __name__ == "__main__":
    main()
