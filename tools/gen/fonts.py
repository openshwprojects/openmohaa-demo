"""RitualFont generator.

Format (see code/renderergl1/tr_font.cpp, R_LoadFont_sgl):
    RitFont
    height <h>              glyph cell height in "256 units"
    aspect <texW/texH>
    indirections { 256 ints }        char code -> location index (-1 = none)
    locations { 256 x { x y w h } }  in units where the texture is 256 wide
The glyph texture is gfx/fonts/<name>.tga (white glyphs, coverage in alpha).
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX_W = 256


def _pack(cells, tex_w):
    """cells: list of (char, w, h) -> positions, texture height"""
    x = y = 0
    row_h = 0
    pos = {}
    for ch, w, h in cells:
        if x + w > tex_w:
            x = 0
            y += row_h + 1
            row_h = 0
        pos[ch] = (x, y)
        x += w + 1
        row_h = max(row_h, h)
    total = y + row_h + 1
    tex_h = 1
    while tex_h < total:
        tex_h *= 2
    return pos, tex_h


def write_ritualfont(out_root, name, glyphs, cell_h):
    """glyphs: dict code -> RGBA PIL image (all cell_h tall)"""
    cells = [(c, g.width, g.height) for c, g in sorted(glyphs.items())]
    pos, tex_h = _pack(cells, TEX_W)
    atlas = Image.new("RGBA", (TEX_W, tex_h), (255, 255, 255, 0))
    for c, g in glyphs.items():
        atlas.paste(g, pos[c])
    os.makedirs(os.path.join(out_root, "gfx", "fonts"), exist_ok=True)
    os.makedirs(os.path.join(out_root, "fonts"), exist_ok=True)
    atlas.save(os.path.join(out_root, "gfx", "fonts", name + ".tga"))

    aspect = TEX_W / tex_h
    codes = sorted(glyphs)
    index = {c: i for i, c in enumerate(codes)}
    lines = ["RitFont", f"height {cell_h}", f"aspect {aspect:.6f}", "indirections", "{"]
    ind = [str(index.get(c, -1)) for c in range(256)]
    for i in range(0, 256, 16):
        lines.append("  " + " ".join(ind[i:i + 16]))
    lines += ["}", "locations", "{"]
    for i in range(256):
        if i < len(codes):
            c = codes[i]
            x, y = pos[c]
            g = glyphs[c]
            # loader: v = y * aspect / 256 = y / tex_h  ->  plain pixels for a 256 wide atlas
            lines.append(f"  {{ {x} {y} {g.width} {g.height} }}")
        else:
            lines.append("  { 0 0 0 0 }")
    lines.append("}")
    with open(os.path.join(out_root, "fonts", name + ".RitualFont"), "w", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def ttf_glyphs(ttf, px, cell_h, baseline, tracking=0, codes=None):
    font = ImageFont.truetype(ttf, px)
    codes = codes or list(range(32, 127)) + list(range(160, 256))
    out = {}
    for c in codes:
        ch = bytes([c]).decode("latin-1")
        adv = font.getlength(ch)
        w = max(1, int(round(adv)) + tracking)
        img = Image.new("L", (w + 2, cell_h), 0)
        d = ImageDraw.Draw(img)
        d.text((1, baseline), ch, font=font, fill=255, anchor="ls")
        rgba = Image.new("RGBA", img.size, (255, 255, 255, 0))
        rgba.putalpha(img)
        out[c] = rgba
    return out


def marlett_glyphs(cell_h=16):
    """Synthesised UI symbol font (replacement for Windows' Marlett)."""
    S = cell_h
    shapes = {}

    def canvas():
        img = Image.new("L", (S, S), 0)
        return img, ImageDraw.Draw(img)

    m = S * 0.25
    tri = {
        "3": [(S - m, m), (S - m, S - m), (m, S / 2)],      # left
        "4": [(m, m), (m, S - m), (S - m, S / 2)],          # right
        "5": [(m, S - m), (S - m, S - m), (S / 2, m)],      # up
        "6": [(m, m), (S - m, m), (S / 2, S - m)],          # down
    }
    for k, pts in tri.items():
        img, d = canvas()
        d.polygon(pts, fill=255)
        shapes[k] = img
    img, d = canvas()  # close
    d.line([(m, m), (S - m, S - m)], fill=255, width=2)
    d.line([(m, S - m), (S - m, m)], fill=255, width=2)
    shapes["r"] = img
    img, d = canvas()  # minimise
    d.rectangle([m, S - m - 2, S - m, S - m], fill=255)
    shapes["0"] = img
    img, d = canvas()  # maximise
    d.rectangle([m, m, S - m, S - m], outline=255, width=1)
    d.rectangle([m, m, S - m, m + 2], fill=255)
    shapes["1"] = img
    shapes["2"] = img
    img, d = canvas()  # check mark
    d.line([(m, S * 0.55), (S * 0.42, S - m), (S - m, m)], fill=255, width=2)
    shapes["a"] = img
    img, d = canvas()  # resize grip
    for i in range(3):
        o = S - m - i * 3
        d.line([(o, S - m), (S - m, o)], fill=255, width=1)
    shapes["o"] = img
    shapes["p"] = img
    img, d = canvas()  # bullet / radio
    d.ellipse([S * 0.35, S * 0.35, S * 0.65, S * 0.65], fill=255)
    shapes["h"] = img
    shapes["i"] = img
    shapes["n"] = img
    img, d = canvas()
    shapes[" "] = img
    out = {}
    for k, img in shapes.items():
        rgba = Image.new("RGBA", img.size, (255, 255, 255, 0))
        rgba.putalpha(img)
        out[ord(k)] = rgba
    return out


def build_fonts(out_root, font_dir):
    sans = os.path.join(font_dir, "ptsans_PT_Sans-Web-Regular.ttf")
    sans_bold = os.path.join(font_dir, "ptsans_PT_Sans-Web-Bold.ttf")
    stencil = os.path.join(font_dir, "blackopsone_BlackOpsOne-Regular.ttf")
    # verdana-12 / verdana-14: the engine's default UI/console fonts
    write_ritualfont(out_root, "verdana-12", ttf_glyphs(sans, 13, 16, 12), 16)
    write_ritualfont(out_root, "verdana-14", ttf_glyphs(sans_bold, 14, 18, 14), 18)
    # facfont-20: titles, HUD and menu buttons
    write_ritualfont(out_root, "facfont-20", ttf_glyphs(stencil, 17, 22, 17, tracking=1), 22)
    write_ritualfont(out_root, "courier-16", ttf_glyphs(sans, 15, 20, 15), 20)
    # big title font used by our own menus
    write_ritualfont(out_root, "freetitle-48", ttf_glyphs(stencil, 44, 54, 44, tracking=2,
                                                          codes=list(range(32, 127))), 54)
    write_ritualfont(out_root, "marlett", marlett_glyphs(16), 16)
    return ["verdana-12", "verdana-14", "facfont-20", "courier-16", "freetitle-48", "marlett"]
