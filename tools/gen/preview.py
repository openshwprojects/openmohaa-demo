"""Tiny software preview (painter's algorithm) for the generated meshes.
Used during development to eyeball poses without starting the engine."""
import numpy as np
from PIL import Image, ImageDraw

from skel import Pose


def skinned_tris(skel, surfaces, pose, extra=None):
    bind = Pose(skel).world()
    world = pose.world()
    tris = []
    for s in surfaces:
        pts = []
        for pos, _n, uv, weights in s.verts:
            p = np.zeros(3)
            for bi, w in weights:
                R, t = bind[bi]
                Rw, tw = world[bi]
                p += (Rw @ (R.T @ (pos - t)) + tw) * w
            pts.append((p, uv))
        for a, b, c in s.tris:
            tris.append((pts[a], pts[b], pts[c]))
    if extra:
        tris.extend(extra)
    return tris


def render(tris, atlas, view_rot, center, scale, size=(360, 480), eye=None, fov=None):
    """view_rot maps model space -> camera space (x right, y up, z towards viewer).
    With eye/fov set, a perspective projection from `eye` is used."""
    img = Image.new("RGB", size, (40, 44, 52))
    draw = ImageDraw.Draw(img)
    tex = np.asarray(atlas.convert("RGB"), dtype=float)
    th, tw = tex.shape[:2]
    light = np.array([0.3, 0.5, 0.8])
    light /= np.linalg.norm(light)
    items = []
    for tri in tris:
        P = [view_rot @ (v[0] - (eye if eye is not None else center)) for v in tri]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) < 1e-9:
            continue
        n /= np.linalg.norm(n)
        uv = np.mean([v[1] for v in tri], axis=0)
        col = tex[int(np.clip(uv[1], 0, 0.999) * th), int(np.clip(uv[0], 0, 0.999) * tw)]
        col = col * (0.55 + 0.45 * abs(np.dot(n, light)))
        if eye is not None:
            if any(p[2] > -1 for p in P):
                continue
            f = (size[1] / 2) / np.tan(np.radians(fov / 2))
            pts2 = [(size[0] / 2 + f * p[0] / -p[2], size[1] / 2 - f * p[1] / -p[2]) for p in P]
        else:
            pts2 = [(size[0] / 2 + p[0] * scale, size[1] * 0.5 - p[1] * scale) for p in P]
        items.append((np.mean([p[2] for p in P]), pts2, tuple(int(c) for c in col)))
    items.sort(key=lambda x: x[0])
    for _z, pts2, col in items:
        draw.polygon(pts2, fill=col)
    return img


# camera rotations: rows are camera axes expressed in model space
FRONT = np.array([[0, -1, 0], [0, 0, 1], [1, 0, 0]], dtype=float)   # looking at the face (-X)
SIDE = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], dtype=float)    # looking along +Y... from the right
FPS = np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]], dtype=float)    # looking down +X from the eye
