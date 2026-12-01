"""Downloads the third-party inputs of the Free Base kit into deps/.

Everything fetched here is free to use and redistribute:
  * winflexbison 2.5.25 (GPL-3, build tool only)       - lexxmark/winflexbison
  * OpenAL Soft 1.24.3 Windows binaries (LGPL-2)        - kcat/openal-soft
  * Black Ops One, PT Sans fonts (SIL OFL 1.1)          - google/fonts
  * 10 photo textures (CC0 1.0)                         - ambientcg.com

usage: python tools/fetch_deps.py
"""
import os
import shutil
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DEPS = os.path.join(HERE, "..", "deps")

FONTS = {
    "blackopsone_BlackOpsOne-Regular.ttf": "ofl/blackopsone/BlackOpsOne-Regular.ttf",
    "blackopsone_OFL.txt": "ofl/blackopsone/OFL.txt",
    "ptsans_PT_Sans-Web-Regular.ttf": "ofl/ptsans/PT_Sans-Web-Regular.ttf",
    "ptsans_PT_Sans-Web-Bold.ttf": "ofl/ptsans/PT_Sans-Web-Bold.ttf",
    "ptsans_OFL.txt": "ofl/ptsans/OFL.txt",
}
TEXTURES = ["Bricks059", "Concrete034", "PavingStones070", "Planks012", "WoodFloor041",
            "Metal032", "Ground037", "Plaster001", "Wood049", "Rock030"]


def fetch(url, dst):
    if os.path.exists(dst):
        return dst
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    print("download", url, flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "freebase-fetch/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(dst + ".part", "wb") as f:
                shutil.copyfileobj(r, f)
            break
        except OSError as e:   # URLError, HTTPError, timeouts
            if attempt == 4:
                raise
            print(f"  retry ({e})", flush=True)
            time.sleep(5 * (attempt + 1))
    os.replace(dst + ".part", dst)
    return dst


def main():
    # build tool for the engine's script parser
    z = fetch("https://github.com/lexxmark/winflexbison/releases/download/v2.5.25/win_flex_bison-2.5.25.zip",
              os.path.join(DEPS, "winflexbison", "wfb.zip"))
    zipfile.ZipFile(z).extractall(os.path.join(DEPS, "winflexbison"))

    # runtime audio library (renamed as the engine expects)
    z = fetch("https://github.com/kcat/openal-soft/releases/download/1.24.3/openal-soft-1.24.3-bin.zip",
              os.path.join(DEPS, "openal", "openal-soft-bin.zip"))
    with zipfile.ZipFile(z) as zf:
        with open(os.path.join(DEPS, "openal", "OpenAL64.dll"), "wb") as f:
            f.write(zf.read("openal-soft-1.24.3-bin/bin/Win64/soft_oal.dll"))
        with open(os.path.join(DEPS, "openal", "OPENAL-COPYING.txt"), "wb") as f:
            f.write(zf.read("openal-soft-1.24.3-bin/COPYING"))

    for name, path in FONTS.items():
        fetch("https://github.com/google/fonts/raw/main/" + path, os.path.join(DEPS, "fonts", name))

    for tex in TEXTURES:
        z = fetch(f"https://ambientcg.com/get?file={tex}_1K-JPG.zip", os.path.join(DEPS, "textures", tex + ".zip"))
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                if n.endswith("_Color.jpg"):
                    out = os.path.join(DEPS, "textures", tex, os.path.basename(n))
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    with open(out, "wb") as f:
                        f.write(zf.read(n))
    print("deps ready in", os.path.normpath(DEPS))


if __name__ == "__main__":
    main()
