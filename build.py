"""Free Base - builds a complete, 100% free data set for the unmodified
OpenMoHAA engine.

    python build.py                  full build (assets + maps + pk3 + game folder)
    python build.py --nomap          skip the ommap compile (reuse the previous BSPs)
    python build.py --map freebase2  only recompile that map
    python build.py --version 1.2 --zip FreeBase-1.2-win64.zip
                                     also write build/<zip> (the release archive)

Steps
  1. stage hand-written files from src/main          -> build/main
  2. generate fonts, textures, UI/HUD art, sounds,
     skeletal models + animations                     -> build/main
  3. write maps/freebase.map + maps/freebase2.map, compile them with ommap
     (bsp, vis, light) and bake the light grid ommap leaves out
  4. zip build/main into freebase0.pk3
  5. assemble build/game/ = engine binaries + MSVC runtime + main/freebase0.pk3
  6. optionally zip the game folder as FreeBase/... for a release

Prerequisites: tools/fetch_deps.py, tools/build_engine.bat and
tools/build_tools.bat have been run (build_all.bat does everything).
"""
import argparse
import datetime
import glob
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools", "gen"))

import fonts  # noqa: E402
import fx  # noqa: E402
import images  # noqa: E402
import lightgrid  # noqa: E402
import mapgen  # noqa: E402
import models  # noqa: E402
import sounds  # noqa: E402

SRC = os.path.join(HERE, "src", "main")
BUILD = os.path.join(HERE, "build")
STAGE = os.path.join(BUILD, "main")      # ommap needs a ".../build/<gamedir>/" layout
GAME = os.path.join(BUILD, "game")
DEPS = os.path.join(HERE, "deps")
OMMAP = os.path.join(HERE, "tools", "bin", "ommap.exe")
ENGINE_BIN = os.environ.get("FREEBASE_ENGINE_BIN", os.path.join(BUILD, "engine", "install"))
PAK_NAME = "freebase0.pk3"
GAME_BINARIES = ["openmohaa.exe", "omohaaded.exe", "game.dll", "cgame.dll", "renderer_opengl1.dll"]
VC_RUNTIME = ["msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"]


def engine_src():
    """the OpenMoHAA source tree: $OPENMOHAA_SRC, the submodule, or the parent folder"""
    for cand in (os.environ.get("OPENMOHAA_SRC"), os.path.join(HERE, "openmohaa"), os.path.join(HERE, "..")):
        if cand and os.path.isdir(os.path.join(cand, "code", "qcommon")):
            return os.path.normpath(cand)
    return None


def git_rev(path):
    try:
        return subprocess.run(["git", "-C", path, "rev-parse", "--short=10", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def vc_runtime_dir():
    """newest x64 MSVC runtime (app-local redistributable) of any Visual Studio install"""
    vswhere = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                           "Microsoft Visual Studio", "Installer", "vswhere.exe")
    roots = []
    if os.path.exists(vswhere):
        r = subprocess.run([vswhere, "-all", "-products", "*", "-property", "installationPath"],
                           capture_output=True, text=True)
        roots = [l.strip() for l in r.stdout.splitlines() if l.strip()]
    best = None
    for root in roots:
        for crt in glob.glob(os.path.join(root, "VC", "Redist", "MSVC", "*", "x64", "Microsoft.VC14*.CRT")):
            ver = os.path.basename(os.path.dirname(os.path.dirname(crt)))
            try:
                key = tuple(int(x) for x in ver.split("."))
            except ValueError:
                continue
            if all(os.path.exists(os.path.join(crt, d)) for d in VC_RUNTIME) and (best is None or key > best[0]):
                best = (key, crt)
    return best[1] if best else None


# never shipped in the pk3 (compiler intermediates)
SKIP_EXT = {".prt", ".lin", ".srf", ".lit", ".tmp"}


def log(msg):
    print(f"[freebase] {msg}", flush=True)


def stage_sources():
    """empty the staging folder (keeping previously compiled BSPs for --nomap)"""
    keep = {os.path.normcase(os.path.join(STAGE, "maps", m + ".bsp")) for m in mapgen.MAPS}
    if os.path.isdir(STAGE):
        for root, dirs, files in os.walk(STAGE, topdown=False):
            for f in files:
                p = os.path.join(root, f)
                if os.path.normcase(p) not in keep:
                    os.remove(p)
            for d in dirs:
                try:
                    os.rmdir(os.path.join(root, d))
                except OSError:
                    pass  # not empty (kept BSP) or in use
    shutil.copytree(SRC, STAGE, dirs_exist_ok=True)
    log(f"staged {SRC} -> {STAGE}")


def generate():
    log("fonts")
    fonts.build_fonts(STAGE, os.path.join(DEPS, "fonts"))
    log("map textures + sky")
    images.build_map_textures(STAGE, os.path.join(DEPS, "textures"))
    images.build_sky(STAGE)
    log("menu + HUD art")
    images.build_menu_art(STAGE, os.path.join(DEPS, "fonts"))
    images.build_hud(STAGE, os.path.join(DEPS, "fonts"))
    images.build_engine_extras(STAGE)
    log("sounds")
    sounds.build_sounds(STAGE)
    log("models + animations")
    models.export_all(STAGE)
    log("impact effects")
    fx.build_fx(STAGE)


def compile_map(name):
    mapfile = os.path.join(STAGE, "maps", name + ".map")
    writer = mapgen.MAPS[name](mapfile)
    log(f"wrote {mapfile} ({len(writer.boxes)} brushes, {len(writer.entities)} entities)")
    rel = f"maps/{name}.map"
    for args in ([mapfile], ["-vis", mapfile], ["-light", "-extra", mapfile]):
        log("ommap " + " ".join(a if a != mapfile else rel for a in args))
        r = subprocess.run([OMMAP] + args, cwd=STAGE, capture_output=True, text=True)
        tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-4:])
        print(tail)
        if r.returncode != 0:
            raise SystemExit(f"ommap failed ({r.returncode})")
        if "LEAKED" in r.stdout:
            raise SystemExit(f"map leaked - see maps/{name}.lin")
    log(f"light grid for {name}")
    lightgrid.bake(writer, os.path.join(STAGE, "maps", name + ".bsp"))


def package():
    pak = os.path.join(BUILD, PAK_NAME)
    with zipfile.ZipFile(pak, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _dirs, files in os.walk(STAGE):
            for f in sorted(files):
                if os.path.splitext(f)[1].lower() in SKIP_EXT:
                    continue
                full = os.path.join(root, f)
                rel = os.path.relpath(full, STAGE).replace("\\", "/")
                z.write(full, rel)
    log(f"packed {pak} ({os.path.getsize(pak) // 1024} KiB)")
    return pak


def assemble_game(pak, version):
    """build/game = engine + runtime libraries + data; returns the shipped files (relative paths)"""
    shipped = []

    def put(src, rel, required=False):
        if not os.path.exists(src):
            if required:
                raise SystemExit(f"missing {src} - run tools/build_engine.bat (or build_all.bat) first")
            log(f"  (not found, skipped: {src})")
            return
        dst = os.path.join(GAME, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        shipped.append(rel)

    def write(rel, text, newline="\r\n"):
        dst = os.path.join(GAME, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8", newline=newline) as f:
            f.write(text)
        shipped.append(rel)

    put(pak, os.path.join("main", PAK_NAME), required=True)
    for name in GAME_BINARIES:
        put(os.path.join(ENGINE_BIN, "bin", name), name, required=True)
    put(os.path.join(ENGINE_BIN, "SDL2.dll"), "SDL2.dll", required=True)
    # the engine is built with the dynamic MSVC runtime; ship it app-locally so
    # the game also starts on PCs without the Visual C++ redistributable
    crt = vc_runtime_dir()
    if crt:
        for d in VC_RUNTIME:
            put(os.path.join(crt, d), d)
        log(f"  MSVC runtime from {crt}")
    else:
        log("  MSVC runtime not found - players will need the Visual C++ redistributable")
    put(os.path.join(DEPS, "openal", "OpenAL64.dll"), "OpenAL64.dll", required=True)
    put(os.path.join(DEPS, "openal", "OPENAL-COPYING.txt"), os.path.join("licenses", "OPENAL-COPYING.txt"))
    put(os.path.join(SRC, "FREEBASE-LICENSES.txt"), "FREEBASE-LICENSES.txt")
    for f in ("blackopsone_OFL.txt", "ptsans_OFL.txt"):
        put(os.path.join(DEPS, "fonts", f), os.path.join("licenses", f))
    src = engine_src()
    engine_rev = git_rev(src) if src else "unknown"
    if src:
        put(os.path.join(src, "COPYING.txt"), os.path.join("licenses", "OPENMOHAA-GPL2.txt"))
    write("play_freebase.bat", '@echo off\ncd /d "%~dp0"\nstart "" openmohaa.exe %*\n')
    write("README.txt", PLAYER_README.format(
        version=version, date=datetime.date.today().isoformat(), engine_rev=engine_rev,
        kit_rev=git_rev(HERE)))
    log(f"game folder ready: {GAME} ({len(shipped)} files, engine {engine_rev})")
    return shipped


PLAYER_README = """Free Base {version} ({date})
========================================

A small, 100% free single-player demo for the OpenMoHAA engine. No files from
the original Medal of Honor: Allied Assault are needed or included.

Start:  play_freebase.bat  (or openmohaa.exe)

  NEW GAME     mission select: Training Yard, Outpost, or free roam (cheats)
  QUICK START  loads the Training Yard
  Walk over the pistol on the pallet to pick it up.
  LMB fire, R reload, H holster, 1 draw, SPACE jump, C/CTRL crouch,
  SHIFT walk, Q/E lean, ESC pause menu, ~ console.
  The gate in the north wall of the yard leads to the Outpost.

Windows Firewall may ask about network access on the first start (the engine
opens a network socket); the demo is single-player and works without it.

Built from
  demo:    https://github.com/openshwprojects/openmohaa-demo ({kit_rev})
  engine:  https://github.com/openmoh/openmohaa (commit {engine_rev}, GPL-2.0,
           unmodified; complete source at that commit)

Licenses: FREEBASE-LICENSES.txt and licenses/.
"""


def zip_release(shipped, name):
    """build/<name>: the shipped files under a FreeBase/ folder"""
    out = os.path.join(BUILD, name)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in sorted(shipped):
            z.write(os.path.join(GAME, rel), "FreeBase/" + rel.replace("\\", "/"))
    log(f"release archive {out} ({os.path.getsize(out) // 1024} KiB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nomap", action="store_true", help="do not recompile the BSPs")
    ap.add_argument("--map", action="append", choices=sorted(mapgen.MAPS), help="only recompile these maps")
    ap.add_argument("--version", default="dev", help="version written to the game's README.txt")
    ap.add_argument("--zip", metavar="NAME", help="also write build/NAME, the release archive")
    args = ap.parse_args()
    stage_sources()
    generate()
    for name in mapgen.MAPS:
        bsp = os.path.join(STAGE, "maps", name + ".bsp")
        skip = args.nomap or (args.map and name not in args.map)
        if skip and os.path.exists(bsp):
            mapgen.MAPS[name](os.path.join(STAGE, "maps", name + ".map"))   # keep the source next to the BSP
            log(f"keeping compiled {name}.bsp")
        else:
            compile_map(name)
    shipped = assemble_game(package(), args.version)
    if args.zip:
        zip_release(shipped, args.zip)


if __name__ == "__main__":
    main()
