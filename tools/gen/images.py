"""Textures and 2D art: CC0 photo textures for the map (ambientCG) plus
procedurally generated sky, menus, HUD and UI widgets."""
import glob
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ACCENT = (214, 168, 74)      # brass
ACCENT_HI = (255, 214, 120)
INK = (232, 226, 210)


def _save(img, out_root, rel):
    path = os.path.join(out_root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return rel


def _font(font_dir, name, px):
    files = {
        "stencil": "blackopsone_BlackOpsOne-Regular.ttf",
        "sans": "ptsans_PT_Sans-Web-Regular.ttf",
        "bold": "ptsans_PT_Sans-Web-Bold.ttf",
    }
    return ImageFont.truetype(os.path.join(font_dir, files[name]), px)


# ----------------------------------------------------------- map textures
MAP_TEXTURES = {
    # target name      ambientCG id       size  brightness
    "brick": ("Bricks059", 512, 1.0),
    "concrete": ("Concrete034", 512, 1.05),
    "paving": ("PavingStones070", 512, 1.0),
    "planks": ("Planks012", 512, 1.0),
    "woodfloor": ("WoodFloor041", 512, 1.0),
    "metal": ("Metal032", 256, 1.0),
    "ground": ("Ground037", 512, 1.0),
    "plaster": ("Plaster001", 512, 0.95),
    "crate": ("Wood049", 256, 1.0),
    "rock": ("Rock030", 512, 1.0),
}


def build_map_textures(out_root, tex_dir):
    made = []
    for name, (cg_id, size, gain) in MAP_TEXTURES.items():
        src = glob.glob(os.path.join(tex_dir, cg_id, "*_Color.jpg"))[0]
        img = Image.open(src).convert("RGB").resize((size, size), Image.LANCZOS)
        if gain != 1.0:
            img = ImageEnhance.Brightness(img).enhance(gain)
        made.append(_save(img, out_root, f"textures/freebase/{name}.tga"))
    # trim texture: darker version of the planks for door/window frames
    trim = Image.open(os.path.join(out_root, "textures/freebase/planks.tga"))
    _save(ImageEnhance.Brightness(trim).enhance(0.6), out_root, "textures/freebase/trim.tga")
    # caulk / clip editor images (never drawn)
    _save(Image.new("RGB", (64, 64), (200, 60, 200)), out_root, "textures/common/caulk.tga")
    _save(Image.new("RGB", (64, 64), (120, 200, 120)), out_root, "textures/common/clip.tga")
    _save(Image.new("RGB", (64, 64), (230, 120, 40)), out_root, "textures/common/origin.tga")
    _save(Image.new("RGB", (64, 64), (240, 150, 40)), out_root, "textures/common/trigger.tga")
    # posts/beams: the crate wood turned so the grain runs vertically, darker
    wood = Image.open(os.path.join(out_root, "textures/freebase/crate.tga")).rotate(90)
    _save(ImageEnhance.Brightness(wood).enhance(0.75), out_root, "textures/freebase/wood.tga")
    return made


def _fbm(shape, octaves, rng, tile=True):
    h, w = shape
    out = np.zeros(shape)
    amp = 1.0
    for o in range(octaves):
        n = 4 * 2 ** o
        grid = rng.random((n, n))
        img = Image.fromarray((grid * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        if tile:  # make it wrap: blend with rolled copy
            a = np.asarray(img, float) / 255
            img_arr = a
        out += img_arr * amp
        amp *= 0.5
    return out / out.max()


def build_sky(out_root):
    rng = np.random.default_rng(3)
    size = 512
    # tileable value noise: sum of wrapped sinusoids + jittered octaves
    yy, xx = np.mgrid[0:size, 0:size] / size
    n = np.zeros((size, size))
    amp = 1.0
    for o in range(6):
        f = 2 ** (o + 1)
        for _ in range(4):
            a, b = rng.integers(-f, f + 1, 2)
            ph = rng.random() * 2 * math.pi
            n += amp * np.sin(2 * math.pi * (a * xx + b * yy) + ph)
        amp *= 0.55
    n = (n - n.min()) / (n.max() - n.min())
    cloud = np.clip((n - 0.45) * 2.4, 0, 1) ** 1.3
    sky_top = np.array([78, 118, 168], float)
    sky_low = np.array([150, 176, 204], float)
    base = sky_low * 0.5 + sky_top * 0.5
    white = np.array([238, 236, 230], float)
    shade = np.array([168, 170, 180], float)
    cl = cloud[..., None]
    col = base * (1 - cl) + (white * (0.6 + 0.4 * n[..., None]) + shade * 0.4 * (1 - n[..., None])) * cl
    _save(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)), out_root, "textures/freebase/sky_clouds.tga")
    # editor image
    _save(Image.new("RGB", (64, 64), tuple(int(c) for c in base)), out_root, "textures/freebase/sky.tga")
    # dusk variant for map 2: violet sky, clouds lit orange from below
    dusk_base = np.array([92, 72, 112], float)
    lit = np.array([250, 168, 96], float)
    dark = np.array([118, 84, 104], float)
    col = dusk_base * (1 - cl) + (lit * (0.45 + 0.55 * n[..., None]) + dark * 0.5 * (1 - n[..., None])) * cl
    _save(Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)), out_root, "textures/freebase/sky_dusk_clouds.tga")
    _save(Image.new("RGB", (64, 64), tuple(int(c) for c in dusk_base)), out_root, "textures/freebase/sky_dusk.tga")


# ------------------------------------------------------------------ menus
def _vignette(img, strength=0.75):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    v = np.clip(1 - strength * (d / 1.4) ** 2, 0, 1)
    arr = np.asarray(img, float) * v[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _grain(img, amount, seed=1):
    rng = np.random.default_rng(seed)
    arr = np.asarray(img, float) + rng.normal(0, amount, (img.height, img.width, 1))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _backdrop(tex_root, w=1024, h=768, seed=1):
    """moody sepia wall built from the CC0 brick + plaster photos"""
    brick = Image.open(os.path.join(tex_root, "textures/freebase/brick.tga")).convert("RGB")
    plaster = Image.open(os.path.join(tex_root, "textures/freebase/plaster.tga")).convert("RGB")
    tile = Image.new("RGB", (w, h))
    for y in range(0, h, 256):
        for x in range(0, w, 256):
            tile.paste(brick.resize((256, 256)), (x, y))
    pl = plaster.resize((w, h))
    mask = Image.fromarray((np.clip(_fbm((h, w), 4, np.random.default_rng(seed)) * 1.8 - 0.55, 0, 1) * 255).astype(np.uint8))
    mask = mask.filter(ImageFilter.GaussianBlur(6))
    wall = Image.composite(pl, tile, mask)
    gray = wall.convert("L")
    sep = Image.merge("RGB", [gray.point(lambda v: v * 0.95), gray.point(lambda v: v * 0.80), gray.point(lambda v: v * 0.62)])
    sep = ImageEnhance.Brightness(sep).enhance(0.55)
    # warm light from the upper right
    yy, xx = np.mgrid[0:h, 0:w]
    glow = np.exp(-(((xx - w * 0.78) / (w * 0.55)) ** 2 + ((yy - h * 0.12) / (h * 0.7)) ** 2))
    arr = np.asarray(sep, float) * (0.55 + 0.75 * glow[..., None])
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return _grain(_vignette(img, 0.9), 6, seed)


def _shadow_text(img, xy, text, font, fill=INK, shadow=(0, 0, 0), offset=3, blur=4, anchor="la"):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((xy[0] + offset, xy[1] + offset), text, font=font, fill=shadow + (220,), anchor=anchor)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(layer)
    ImageDraw.Draw(img).text(xy, text, font=font, fill=fill, anchor=anchor)


def _emblem(size, color):
    """generic five-pointed star in a ring (public-domain geometry)"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2
    d.ellipse([4, 4, size - 4, size - 4], outline=color, width=max(2, size // 40))
    pts = []
    for i in range(10):
        r = (size * 0.40) if i % 2 == 0 else (size * 0.16)
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=color)
    return img


def _to_pow2(img, w=1024, h=1024):
    return img.resize((w, h), Image.LANCZOS)


def build_menu_art(out_root, font_dir):
    stencil_big = _font(font_dir, "stencil", 118)
    stencil_mid = _font(font_dir, "stencil", 40)
    sans = _font(font_dir, "sans", 22)
    bold = _font(font_dir, "bold", 24)

    # main menu background (logo on the right, buttons go on the left)
    bg = _backdrop(out_root).convert("RGBA")
    em = _emblem(300, (214, 168, 74, 46))
    bg.alpha_composite(em, (650, 330))
    _shadow_text(bg, (975, 120), "FREE BASE", stencil_big, fill=(236, 226, 200), anchor="ra")
    _shadow_text(bg, (975, 250), "AN OPEN ASSET KIT FOR OPENMOHAA", _font(font_dir, "bold", 24),
                 fill=ACCENT, anchor="ra", offset=2, blur=2)
    d = ImageDraw.Draw(bg)
    d.rectangle([60, 0, 64, 768], fill=(214, 168, 74, 120))
    _save(_to_pow2(bg.convert("RGB")), out_root, "textures/menu/main_bg.tga")

    # plain backdrop for sub menus
    sub = _backdrop(out_root, seed=4).convert("RGBA")
    d = ImageDraw.Draw(sub)
    d.rectangle([60, 0, 64, 768], fill=(214, 168, 74, 120))
    _save(_to_pow2(sub.convert("RGB")), out_root, "textures/menu/sub_bg.tga")

    # title card shown by the client intro ("mohaa_title" shader)
    title = Image.new("RGBA", (1024, 768), (8, 8, 8, 255))
    title.alpha_composite(_emblem(260, (214, 168, 74, 60)), (382, 150))
    _shadow_text(title, (512, 300), "FREE BASE", _font(font_dir, "stencil", 140), fill=(236, 226, 200), anchor="mm")
    ImageDraw.Draw(title).text((512, 420), "built from scratch with 100% free assets", font=sans, fill=ACCENT, anchor="mm")
    _save(_to_pow2(title.convert("RGB")), out_root, "textures/menu/title.tga")

    # legal / credits card ("legal" shader)
    legal = Image.new("RGB", (1024, 768), (8, 8, 8))
    d = ImageDraw.Draw(legal)
    d.text((512, 110), "CREDITS & LICENSES", font=stencil_mid, fill=ACCENT, anchor="mm")
    lines = [
        "Engine: OpenMoHAA (GPL-2.0) - unmodified",
        "Fonts: Black Ops One, PT Sans - SIL Open Font License 1.1",
        "Photo textures: ambientCG.com - CC0 1.0 (public domain)",
        "Models, animations, sky, sounds, UI art, map: generated by",
        "the Free Base tool scripts - released as CC0 1.0",
        "",
        "Not affiliated with or endorsed by Electronic Arts.",
        "No original game data is used or required.",
    ]
    for i, line in enumerate(lines):
        d.text((512, 210 + i * 46), line, font=sans if i < 5 else bold, fill=INK, anchor="mm")
    _save(_to_pow2(legal), out_root, "textures/menu/legal.tga")

    # loading screen
    load = _backdrop(out_root, seed=9).convert("RGBA")
    _shadow_text(load, (512, 300), "FREE BASE", _font(font_dir, "stencil", 96), fill=(236, 226, 200), anchor="mm")
    _save(_to_pow2(load.convert("RGB")), out_root, "textures/menu/loading.tga")

    # buttons: transparent bar with a brass marker on hover
    btn = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(btn)
    for x in range(256):
        a = int(120 * (1 - x / 255) ** 1.5)
        d.line([(x, 6), (x, 57)], fill=(0, 0, 0, a))
    _save(btn, out_root, "textures/menu/button.tga")
    hov = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(hov)
    for x in range(256):
        a = int(200 * (1 - x / 255) ** 1.2)
        d.line([(x, 6), (x, 57)], fill=(120, 86, 30, a))
    d.rectangle([0, 6, 5, 57], fill=ACCENT_HI + (255,))
    _save(hov, out_root, "textures/menu/button_hover.tga")

    panel = Image.new("RGBA", (64, 64), (10, 10, 10, 190))
    ImageDraw.Draw(panel).rectangle([0, 0, 63, 63], outline=(214, 168, 74, 160))
    _save(panel, out_root, "textures/menu/panel.tga")

    # small widgets
    def arrow(direction, color):
        img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        pts = [(22, 6), (22, 26), (8, 16)] if direction == "left" else [(10, 6), (10, 26), (24, 16)]
        d.polygon(pts, fill=color)
        return img

    for dname in ("left", "right"):
        _save(arrow(dname, INK + (255,)), out_root, f"textures/menu/arrow_{dname}.tga")
        _save(arrow(dname, ACCENT_HI + (255,)), out_root, f"textures/menu/arrow_{dname}_sel.tga")
        _save(arrow(dname, INK + (255,)), out_root, f"gfx/2d/arrow_{dname}.tga")
    thumb = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
    ImageDraw.Draw(thumb).rounded_rectangle([2, 2, 13, 29], 3, fill=INK + (255,))
    _save(thumb, out_root, "textures/menu/slider_thumb.tga")
    thumb2 = Image.new("RGBA", (16, 32), (0, 0, 0, 0))
    ImageDraw.Draw(thumb2).rounded_rectangle([2, 2, 13, 29], 3, fill=ACCENT_HI + (255,))
    _save(thumb2, out_root, "textures/menu/slider_thumb_sel.tga")
    bar = Image.new("RGBA", (64, 16), (0, 0, 0, 0))
    ImageDraw.Draw(bar).rectangle([0, 6, 63, 9], fill=(200, 190, 170, 200))
    _save(bar, out_root, "textures/menu/slider_bar.tga")
    for state, fillc in (("on", ACCENT_HI), ("off", None)):
        cb = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(cb)
        d.rectangle([4, 4, 27, 27], outline=INK + (255,), width=2)
        if fillc:
            d.line([(9, 16), (14, 22), (23, 9)], fill=fillc + (255,), width=4)
        _save(cb, out_root, f"textures/menu/checkbox_{state}.tga")
    _save(Image.new("RGBA", (8, 8), (255, 255, 255, 255)), out_root, "gfx/2d/blank.tga")
    _save(Image.new("RGB", (64, 64), (24, 24, 24)), out_root, "gfx/2d/backtile.tga")

    for name, text in (("paused", "PAUSED"), ("exit", "EXIT")):
        img = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
        _shadow_text(img, (128, 32), text, _font(font_dir, "stencil", 40), fill=INK, anchor="mm", offset=2, blur=2)
        _save(img, out_root, f"textures/menu/{name}.tga")


# -------------------------------------------------------------------- HUD
def build_hud(out_root, font_dir):
    S = 256
    face = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(face)
    c = S / 2
    d.ellipse([6, 6, S - 6, S - 6], fill=(14, 14, 12, 150), outline=(214, 168, 74, 230), width=5)
    d.ellipse([28, 28, S - 28, S - 28], outline=(214, 168, 74, 90), width=2)
    for i in range(72):
        a = math.radians(i * 5)
        r0 = S / 2 - 12
        r1 = r0 - (16 if i % 18 == 0 else 9 if i % 2 == 0 else 5)
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))],
               fill=(232, 226, 210, 220), width=3 if i % 18 == 0 else 1)
    _save(face, out_root, "textures/hud/compass.tga")

    needle = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(needle)
    d.polygon([(c, 34), (c + 14, c), (c - 14, c)], fill=(205, 40, 32, 255))      # north half (red)
    d.polygon([(c, S - 34), (c + 14, c), (c - 14, c)], fill=(232, 226, 210, 255))  # south half
    d.ellipse([c - 8, c - 8, c + 8, c + 8], fill=(214, 168, 74, 255))
    fnt = _font(font_dir, "stencil", 30)
    d.text((c, 22), "N", font=fnt, fill=(232, 226, 210, 255), anchor="mm")
    _save(needle, out_root, "textures/hud/compass_needle.tga")

    cross = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(cross)
    for box in ([15, 3, 16, 11], [15, 20, 16, 28], [3, 15, 11, 16], [20, 15, 28, 16]):
        d.rectangle([box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1], fill=(0, 0, 0, 140))
        d.rectangle(box, fill=(255, 255, 255, 235))
    _save(cross, out_root, "textures/hud/crosshair.tga")

    bar = Image.new("RGBA", (256, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(bar)
    for y in range(32):
        k = 1 - abs(y - 15.5) / 16
        d.line([(0, y), (255, y)], fill=(int(150 + 70 * k), int(40 + 30 * k), int(30 + 20 * k), 235))
    _save(bar, out_root, "textures/hud/healthbar.tga")
    frame = Image.new("RGBA", (256, 32), (0, 0, 0, 0))
    ImageDraw.Draw(frame).rectangle([0, 0, 255, 31], fill=(0, 0, 0, 120), outline=(214, 168, 74, 200), width=2)
    _save(frame, out_root, "textures/hud/healthbar_bg.tga")

    hud_panel = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(hud_panel)
    for x in range(128):
        d.line([(x, 0), (x, 63)], fill=(0, 0, 0, int(150 * (x / 127) ** 0.7)))
    _save(hud_panel, out_root, "textures/hud/ammo_bg.tga")

    # muzzle flash sprite (additive)
    flash = Image.new("RGB", (64, 64), (0, 0, 0))
    arr = np.zeros((64, 64, 3))
    yy, xx = np.mgrid[0:64, 0:64] - 31.5
    r = np.sqrt(xx ** 2 + yy ** 2)
    ang = np.arctan2(yy, xx)
    star = np.clip(1 - r / (18 + 12 * np.abs(np.cos(ang * 3.5))), 0, 1) ** 1.5
    arr[..., 0] = 255 * star
    arr[..., 1] = 205 * star ** 1.2
    arr[..., 2] = 110 * star ** 2
    _save(Image.fromarray(arr.astype(np.uint8)), out_root, "textures/sprites/muzzleflash.tga")
    # smoke puff
    puff = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    a = np.clip(1 - r / 30, 0, 1) ** 2 * 160
    pa = np.dstack([np.full((64, 64), 180), np.full((64, 64), 176), np.full((64, 64), 170), a]).astype(np.uint8)
    _save(Image.fromarray(pa, "RGBA"), out_root, "textures/sprites/smokepuff.tga")
    # bullet hole decal
    hole = np.zeros((32, 32, 4))
    yy, xx = np.mgrid[0:32, 0:32] - 15.5
    r = np.sqrt(xx ** 2 + yy ** 2)
    hole[..., 3] = np.clip(1.25 - r / 15, 0, 1) * 255          # dark core + scorched ring
    hole[..., :3] = (np.clip((r - 4) / 10, 0, 1) * 70)[..., None]
    _save(Image.fromarray(hole.astype(np.uint8), "RGBA"), out_root, "textures/decals/bullethole.tga")
    # soft blob shadow (dark = shadowed, used with GL_ZERO GL_ONE_MINUS_SRC_COLOR)
    yy, xx = np.mgrid[0:64, 0:64] - 31.5
    sh = np.clip(1 - np.sqrt(xx ** 2 + yy ** 2) / 31, 0, 1) ** 1.5 * 150
    _save(Image.fromarray(np.dstack([sh] * 3).astype(np.uint8)), out_root, "textures/decals/shadow.tga")


# ------------------------------------------------- engine-requested extras
def _radial(size, profile, color):
    """RGBA sprite whose alpha follows profile(r) with r in 0..1 from the centre;
    the colour is premultiplied so additive shaders fade out at the edges"""
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.sqrt((xx - size / 2 + 0.5) ** 2 + (yy - size / 2 + 0.5) ** 2) / (size / 2)
    a = np.clip(profile(np.minimum(r, 1.0)), 0, 1) * (r < 1)
    img = np.zeros((size, size, 4), np.uint8)
    # premultiplied: works for "blendFunc add" (ignores alpha) and "blend"
    img[..., :3] = (np.array(color, float)[None, None, :] * a[..., None]).astype(np.uint8)
    img[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def build_engine_extras(out_root):
    """Images the client/renderer always register (scope overlays, objectives
    boxes, radar icons, coronas, lens flare sprites, water ripple).  Most are
    never shown in Free Base, but providing them keeps the console clean."""
    W, H = 512, 512
    # sniper scope: black with a clear circle and a thin reticle
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([16, 16, W - 16, H - 16], fill=(0, 0, 0, 0))
    d.line([(W / 2, 40), (W / 2, H - 40)], fill=(0, 0, 0, 255), width=2)
    d.line([(40, H / 2), (W - 40, H / 2)], fill=(0, 0, 0, 255), width=2)
    _save(img, out_root, "textures/hud/zoomoverlay.tga")
    top = img.crop((0, 0, W, H // 2))
    _save(top, out_root, "textures/hud/kartop.tga")
    _save(img.crop((0, H // 2, W, H)), out_root, "textures/hud/karbottom.tga")
    bino = Image.new("RGBA", (W, H // 2), (0, 0, 0, 255))
    d = ImageDraw.Draw(bino)
    for cx in (W * 0.3, W * 0.7):
        d.ellipse([cx - 150, H / 4 - 120, cx + 150, H / 4 + 120], fill=(0, 0, 0, 0))
    _save(bino, out_root, "textures/hud/binocularsoverlay.tga")
    _save(Image.new("RGBA", (64, 64), (10, 10, 8, 190)), out_root, "textures/hud/objectives_backdrop.tga")
    for name, filled in (("filledbox", True), ("emptybox", False)):
        box = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        d = ImageDraw.Draw(box)
        d.rectangle([3, 3, 28, 28], outline=ACCENT + (255,), width=3)
        if filled:
            d.line([(8, 16), (14, 23), (24, 8)], fill=ACCENT_HI + (255,), width=4)
        _save(box, out_root, f"textures/objectives/{name}.tga")
    _save(_radial(32, lambda r: 1 - r ** 4, (90, 200, 90)), out_root, "textures/hud/radar_allies.tga")
    _save(_radial(32, lambda r: 1 - r ** 4, (220, 70, 60)), out_root, "textures/hud/radar_axis.tga")
    # glows and lens flare sprites
    _save(_radial(128, lambda r: (1 - r) ** 2.2, (255, 236, 200)), out_root, "textures/sprites/flare.tga")
    _save(_radial(128, lambda r: (1 - r) ** 3, (255, 220, 170)), out_root, "textures/sprites/corona.tga")
    _save(_radial(256, lambda r: (1 - r) ** 2.5 + 0.6 * np.exp(-(r / 0.08) ** 2), (255, 240, 214)),
          out_root, "textures/sprites/sunglow.tga")
    _save(_radial(128, lambda r: 0.55 * np.exp(-((r - 0.82) / 0.06) ** 2), (200, 220, 255)),
          out_root, "textures/sprites/flarering.tga")
    _save(_radial(64, lambda r: 0.35 * (r < 0.9) + 0.25 * (1 - r), (255, 200, 140)),
          out_root, "textures/sprites/flaredisc.tga")
    _save(_radial(128, lambda r: 0.8 * np.exp(-((r - 0.75) / 0.12) ** 2), (230, 240, 255)),
          out_root, "textures/sprites/ripple.tga")
