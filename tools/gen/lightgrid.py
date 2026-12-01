"""Bakes the MoHAA light grid that ommap does not produce.

Models drawn with `rgbGen lightingGrid` read the light grid lumps of the BSP
(renderergl1/tr_bsp.c R_LoadLightGrid, tr_light.c R_GetLightingGridValue).
Without them every model gets a flat grey; with them a soldier standing in
the sun is bright, one indoors is dim and picks up the colour of the lamps.

Format (BSP version 19, 32x32x32 cells, bounds from the world model):
  palette  256 RGB entries, index 0 = "no data" (point is inside a brush)
  offsets  bounds_x high words, then bounds_x*bounds_y low words; the data
           offset of column (x, y) is low[bx + y + by*x] + (high[x] << 8)
  data     one RLE column per (x, y) along z: a control byte c < 0 is a
           literal run of -c indices, c >= 0 repeats the next index c+2 times

The lighting itself is a small ray caster over the axis aligned boxes the map
generator emitted: ambient + sky visibility + sun + point lights.
"""
import math
import struct

import numpy as np
from PIL import Image

from bspfile import LUMP, Bsp

GRID = 32.0


def grid_layout(world_mins, world_maxs):
    """Replicates R_LoadLightGrid's float math exactly."""
    g = np.float32(GRID)
    mins = np.empty(3, np.float32)
    bounds = np.empty(3, np.int64)
    for i in range(3):
        mins[i] = g * np.float32(math.ceil(np.float32(world_mins[i]) / g))
        mx = g * np.float32(math.floor(np.float32(world_maxs[i]) / g))
        bounds[i] = int((mx - mins[i]) / g) + 1
    return mins, bounds


def _hemisphere(n):
    """n roughly uniform directions in the upper hemisphere (none axis aligned)."""
    out = []
    golden = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 0.12 + 0.88 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        a = golden * i + 0.173
        out.append((r * math.cos(a), r * math.sin(a), z))
    return np.array(out, np.float32)


class Occluders:
    def __init__(self, boxes):
        self.mins = np.array([b[0] for b in boxes], np.float32)
        self.maxs = np.array([b[1] for b in boxes], np.float32)
        self.sky = np.array([b[2] for b in boxes], bool)

    def inside(self, pts, eps=0.5):
        res = np.zeros(len(pts), bool)
        for lo, hi in zip(self.mins, self.maxs):
            res |= np.all((pts > lo + eps) & (pts < hi - eps), axis=1)
        return res

    def nearest(self, org, dirs, maxlen):
        """nearest hit distance and whether that surface is sky, per ray"""
        best = np.full(len(org), np.float32(maxlen), np.float32)
        best_sky = np.zeros(len(org), bool)
        with np.errstate(divide="ignore", invalid="ignore"):
            inv = np.float32(1.0) / dirs
            for lo, hi, sky in zip(self.mins, self.maxs, self.sky):
                t1 = (lo - org) * inv
                t2 = (hi - org) * inv
                tmin = np.max(np.minimum(t1, t2), axis=1)
                tmax = np.min(np.maximum(t1, t2), axis=1)
                hit = (tmax >= np.maximum(tmin, 0.01)) & (tmin < best)
                if hit.any():
                    tn = np.maximum(tmin[hit], 0)
                    best[hit] = tn
                    best_sky[hit] = sky
        return best, best_sky


def bake(writer, bsp_path, sky_samples=16, verbose=True):
    bsp = Bsp(bsp_path)
    wmins, wmaxs = bsp.models()[0]
    gmins, bounds = grid_layout(wmins, wmaxs)
    bx, by, bz = (int(v) for v in bounds)

    xs = gmins[0] + GRID * np.arange(bx)
    ys = gmins[1] + GRID * np.arange(by)
    zs = gmins[2] + GRID * np.arange(bz)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")          # [x][y][z]
    pts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    # sample just off the lattice so rays never start exactly on a brush face
    pts_s = pts + np.array([0.31, 0.27, 1.13], np.float32)

    occ = Occluders(writer.boxes)
    imin, imax = (np.array(v, np.float32) for v in writer.interior)
    valid = np.all((pts_s > imin) & (pts_s < imax), axis=1) & ~occ.inside(pts_s)
    P = pts_s[valid]
    n = len(P)
    light = np.tile(np.array(writer.ambient, np.float32) * 1.3, (n, 1))

    # sky dome
    sky_col = np.array([0.82, 0.88, 1.0], np.float32) * (70.0 * writer.sky_light / 75.0)
    dirs = _hemisphere(sky_samples)
    vis = np.zeros(n, np.float32)
    for d in dirs:
        far, sky = occ.nearest(P, np.broadcast_to(d, P.shape), 8192)
        vis += sky | (far >= 8191)
    light += (vis / sky_samples)[:, None] * sky_col

    # sun
    s = writer.sun
    yaw, el = math.radians(s["yaw"]), math.radians(s["elevation"])
    sd = np.array([math.cos(el) * math.cos(yaw), math.cos(el) * math.sin(yaw), math.sin(el)], np.float32)
    far, sky = occ.nearest(P, np.broadcast_to(sd, P.shape), 8192)
    sunlit = sky | (far >= 8191)
    light += sunlit[:, None] * (np.array(s["color"], np.float32) * s["intensity"] * 0.55)

    # point lights (inverse square, shadowed)
    for org, intensity, col in writer.lights:
        delta = org.astype(np.float32) - P
        dist = np.linalg.norm(delta, axis=1)
        near = dist < intensity * 3
        if not near.any():
            continue
        dn = delta[near] / dist[near, None]
        hit, _ = occ.nearest(P[near], dn, 8192)
        seen = hit >= dist[near] - 1
        add = intensity * 3000.0 / np.maximum(dist[near], 64.0) ** 2
        contrib = np.zeros(n, np.float32)
        contrib[np.flatnonzero(near)[seen]] = add[seen]
        light += contrib[:, None] * col.astype(np.float32)

    # keep the hue when clipping
    peak = light.max(axis=1, keepdims=True)
    light = np.where(peak > 255, light * (255.0 / np.maximum(peak, 1)), light)

    # palette: 255 colours, index 0 reserved for "no data"
    img = Image.fromarray(np.clip(light, 0, 255).astype(np.uint8)[None, :, :], "RGB")
    q = img.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    idx = np.asarray(q, np.uint8)[0].astype(np.int32) + 1
    pal = np.zeros((256, 3), np.uint8)
    qpal = np.array(q.getpalette()[:255 * 3], np.uint8).reshape(-1, 3)
    pal[1:1 + len(qpal)] = qpal

    grid = np.zeros(len(pts), np.uint8)
    grid[valid] = idx
    grid = grid.reshape(bx, by, bz)

    data = bytearray()
    high = []
    low = []
    for x in range(bx):
        row_start = len(data)
        high.append(row_start >> 8)
        for y in range(by):
            lo = len(data) - (high[-1] << 8)
            assert 0 <= lo <= 0xFFFF, "light grid row too large"
            low.append(lo)
            data += _rle(grid[x, y])
    offsets = struct.pack(f"<{bx}H", *high) + struct.pack(f"<{bx * by}H", *low)

    bsp.lumps[LUMP["lightgridpalette"]] = pal.tobytes()
    bsp.lumps[LUMP["lightgridoffsets"]] = offsets
    bsp.lumps[LUMP["lightgriddata"]] = bytes(data)
    bsp.save(bsp_path)
    if verbose:
        print(f"  light grid {bx}x{by}x{bz}, {n} lit points, {len(data)} bytes, "
              f"sunlit {sunlit.mean() * 100:.0f}%, mean {light.mean(0).round(0)}")


def _rle(col):
    out = bytearray()
    i, n = 0, len(col)
    lit = []

    def flush():
        while lit:
            chunk = lit[:128]
            del lit[:128]
            out.append((256 - len(chunk)) & 0xFF)
            out.extend(chunk)

    while i < n:
        j = i
        while j + 1 < n and col[j + 1] == col[i] and j + 1 - i < 128:
            j += 1
        run = j - i + 1
        if run >= 2:
            flush()
            out.append(run - 2)
            out.append(int(col[i]))
        else:
            lit.append(int(col[i]))
        i = j + 1
    flush()
    return bytes(out)


def decode_column(data, start, bz):
    """reference decoder used by the self test"""
    vals = []
    i = start
    while len(vals) < bz:
        c = data[i] - 256 if data[i] > 127 else data[i]
        i += 1
        if c < 0:
            vals.extend(data[i:i - c])
            i += -c
        else:
            vals.extend([data[i]] * (c + 2))
            i += 1
    return vals[:bz]


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    for _ in range(2000):
        col = rng.integers(0, 4, rng.integers(2, 40)).astype(np.uint8)
        col[rng.random(len(col)) < 0.5] = 7
        enc = _rle(col)
        assert decode_column(enc, 0, len(col)) == list(col), (list(col), list(enc))
    print("rle ok")
