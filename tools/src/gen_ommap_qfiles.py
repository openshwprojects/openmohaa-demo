"""Extract the MoHAA .BSP format section from the engine's qcommon/qfiles.h.

ommap's common/bspfile.h includes ../../../qcommon/qfiles.h, which nowadays
pulls in the full engine q_shared.h and clashes with q3map's cmdlib.h.  The
build force-includes ommap_force.h instead, which defines __QFILES_H__ (so the
engine header body is skipped) and includes the file produced here.  This
keeps the compiler in sync with the engine's on-disk structures without
modifying any engine source file.

usage: python gen_ommap_qfiles.py <engine qfiles.h> <output header>
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
lines = open(src, encoding="latin-1").read().splitlines()

# everything after the q_shared.h include (md3/mdr/bsp definitions)
start = next(i for i, l in enumerate(lines) if l.startswith("#include") and "q_shared.h" in l) + 1
end = max(i for i, l in enumerate(lines) if l.strip().startswith("#endif"))

body = lines[start:end]


def drop_struct(body, closing):
    """remove a 'typedef struct ... } <closing>;' block (q3map's imagelib has its own)"""
    close = next(i for i, l in enumerate(body) if l.strip().startswith("}") and closing in l)
    open_ = max(i for i in range(close) if body[i].lstrip().startswith("typedef struct"))
    return body[:open_] + body[close + 1:]


body = drop_struct(body, "pcx_t;")
body = drop_struct(body, "TargaHeader;")

out = ["/* generated from %s - do not edit */" % src.replace("\\", "/"), "#pragma once"]
out += body
with open(dst, "w", encoding="latin-1") as f:
    f.write("\n".join(out) + "\n")
