"""Skeletal model writer for OpenMoHAA (.skd meshes / .skc animations).

The binary layouts follow the loaders in the engine source:
  * SKD  -> code/tiki/tiki_skel.cpp     (TIKI_LoadSKD / TIKI_CacheFileSkel)
            structs in code/tiki/tiki_shared.h and
            code/skeletor/skeletor_model_file_format.h (boneFileData_t)
  * SKC  -> code/skeletor/skeletor_loadanimation.cpp (ConvertSkelFileToGame),
            structs in code/skeletor/skeletor_animation_file_format.h

Conventions (verified against skeletorbones.cpp / tr_model.cpp):
  * matrices are row-vector style:  world = local * parent
  * a weight offset is expressed in the bone's frame
  * QuatToMat(q) is used directly as the row matrix, so the quaternion stored
    in a "rot" channel is the CONJUGATE of the usual (column-convention) one.

Everything here is authored in "model space": X forward, Y left, Z up,
origin on the floor between the feet.
"""
import math
import struct

import numpy as np

SKD_IDENT = b"SKMD"
SKD_VERSION = 5  # TIKI_SKD_HEADER_OLD_VERSION, no trailing scale field
SKC_IDENT = b"SKAN"
SKC_VERSION = 13  # TIKI_SKC_HEADER_OLD_VERSION, raw (unprocessed) frames
SKELBONE_ROTATION = 0
SKELBONE_POSROT = 1

# The engine refuses "pos" channels for these Biped bones (bogusNameTable in
# code/skeletor/bonetable.cpp): they must be rotation-only bones whose
# translation comes from the base offset stored in the .skd.
ROTATION_ONLY = {
    "Bip01 Spine", "Bip01 Spine1", "Bip01 Spine2", "Bip01 Neck", "Bip01 Head",
    "Bip01 L Clavicle", "Bip01 L UpperArm", "Bip01 L Forearm", "Bip01 L Hand",
    "Bip01 R Clavicle", "Bip01 R UpperArm", "Bip01 R Forearm", "Bip01 R Hand",
    "Bip01 L Toe0", "Bip01 R Toe0",
}


# --------------------------------------------------------------------- math
def rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=float)


def rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=float)


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float)


def euler(pitch=0.0, yaw=0.0, roll=0.0):
    """Rotation (column convention). pitch: about Y (positive tips +X down),
    yaw: about Z (positive turns +X towards +Y), roll: about X."""
    return rot_z(yaw) @ rot_y(pitch) @ rot_x(roll)


def mat_to_quat(m):
    """standard column-convention matrix -> (x, y, z, w)"""
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        w = 0.25 * s
        x = (m[2, 1] - m[1, 2]) / s
        y = (m[0, 2] - m[2, 0]) / s
        z = (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        w = (m[2, 1] - m[1, 2]) / s
        x = 0.25 * s
        y = (m[0, 1] + m[1, 0]) / s
        z = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        w = (m[0, 2] - m[2, 0]) / s
        x = (m[0, 1] + m[1, 0]) / s
        y = 0.25 * s
        z = (m[1, 2] + m[2, 1]) / s
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        w = (m[1, 0] - m[0, 1]) / s
        x = (m[0, 2] + m[2, 0]) / s
        y = (m[1, 2] + m[2, 1]) / s
        z = 0.25 * s
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q)


# ---------------------------------------------------------------- skeleton
class Bone:
    def __init__(self, name, parent, pos):
        self.name = name
        self.parent = parent  # index or -1
        self.pos = np.array(pos, dtype=float)  # bind pose, model space


class Skeleton:
    """Bind pose: every bone axis-aligned with model space (identity rotation)."""

    def __init__(self):
        self.bones = []
        self.index = {}

    def add(self, name, parent, pos):
        pidx = -1 if parent is None else self.index[parent]
        self.index[name] = len(self.bones)
        self.bones.append(Bone(name, pidx, pos))
        return self

    def bind_local_offsets(self):
        out = []
        for b in self.bones:
            p = self.bones[b.parent].pos if b.parent >= 0 else np.zeros(3)
            out.append(b.pos - p)
        return out


class Pose:
    """Local transforms per bone: rotation (3x3, column convention, relative to
    the parent's frame) and translation (in the parent's frame)."""

    def __init__(self, skel):
        self.skel = skel
        self.rot = [np.eye(3) for _ in skel.bones]
        self.trans = [o.copy() for o in skel.bind_local_offsets()]

    def copy(self):
        p = Pose.__new__(Pose)
        p.skel = self.skel
        p.rot = [r.copy() for r in self.rot]
        p.trans = [t.copy() for t in self.trans]
        return p

    def rotate(self, bone, m):
        """post-multiply a local rotation (in the bone's own frame)"""
        i = self.skel.index[bone]
        self.rot[i] = self.rot[i] @ m
        return self

    def move(self, bone, delta):
        i = self.skel.index[bone]
        self.trans[i] = self.trans[i] + np.asarray(delta, dtype=float)
        return self

    def set_trans(self, bone, t):
        self.trans[self.skel.index[bone]] = np.asarray(t, dtype=float)
        return self

    def world(self):
        """-> list of (R_world, t_world) in column convention"""
        out = []
        for i, b in enumerate(self.skel.bones):
            if b.parent < 0:
                out.append((self.rot[i], self.trans[i]))
            else:
                pr, pt = out[b.parent]
                out.append((pr @ self.rot[i], pt + pr @ self.trans[i]))
        return out


def lerp_pose(a, b, t):
    p = a.copy()
    for i in range(len(p.rot)):
        qa, qb = mat_to_quat(a.rot[i]), mat_to_quat(b.rot[i])
        if np.dot(qa, qb) < 0:
            qb = -qb
        q = qa * (1 - t) + qb * t
        q /= np.linalg.norm(q)
        x, y, z, w = q
        p.rot[i] = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ])
        p.trans[i] = a.trans[i] * (1 - t) + b.trans[i] * t
    return p


# --------------------------------------------------------------------- mesh
class Surface:
    def __init__(self, name):
        self.name = name
        self.verts = []  # (pos, normal, uv, [(bone, weight), ...])
        self.tris = []

    def add_vert(self, pos, normal, uv, weights):
        self.verts.append((np.asarray(pos, float), np.asarray(normal, float), uv, weights))
        return len(self.verts) - 1


def _pad(n):
    return (4 - n % 4) % 4


# Q3/MoHAA renderers cull GL front faces by default, so a visible triangle must
# be clockwise seen from outside: (v1 - v0) x (v2 - v0) points INTO the mesh.
WINDING_SIGN = -1.0


def fix_winding(surf):
    fixed = []
    for a, b, c in surf.tris:
        pa, pb, pc = surf.verts[a][0], surf.verts[b][0], surf.verts[c][0]
        n = surf.verts[a][1] + surf.verts[b][1] + surf.verts[c][1]
        g = np.cross(pb - pa, pc - pa)
        if np.dot(g, n) * WINDING_SIGN < 0:
            b, c = c, b
        fixed.append((a, b, c))
    surf.tris = fixed


def write_skd(path, skel, surfaces, name="model", offsets_pose=None):
    """surfaces: list of Surface (bind-pose model-space positions).
    offsets_pose: Pose whose local translations become the base offsets of the
    rotation-only bones (defaults to the bind pose)."""
    bind = Pose(skel).world()
    offs = (offsets_pose or Pose(skel)).trans
    for s in surfaces:
        fix_winding(s)

    # ---- bones
    bone_blob = b""
    for i, b in enumerate(skel.bones):
        parent = skel.bones[b.parent].name if b.parent >= 0 else "worldbone"
        hdr = 32 + 32 + 4 * 5
        if b.name in ROTATION_ONLY:
            base_data = struct.pack("<3f", *offs[i])
            chans = (b.name + " rot").encode() + b"\0"
            btype = SKELBONE_ROTATION
        else:
            base_data = b""
            chans = (b.name + " rot").encode() + b"\0" + (b.name + " pos").encode() + b"\0"
            btype = SKELBONE_POSROT
        chans += b"\0" * _pad(len(chans))
        ofs_base = hdr
        ofs_chan = hdr + len(base_data)
        ofs_names = ofs_chan + len(chans)
        ofs_end = ofs_names
        bone_blob += struct.pack("<32s32si4i", b.name.encode(), parent.encode(), btype,
                                 ofs_base, ofs_chan, ofs_names, ofs_end) + base_data + chans

    # ---- surfaces
    surf_blob = b""
    for s in surfaces:
        nv, nt = len(s.verts), len(s.tris)
        assert nv <= 1000 and nt <= 2000, (s.name, nv, nt)
        hdr_size = 4 + 64 + 4 * 8
        tri_data = b"".join(struct.pack("<3i", *t) for t in s.tris)
        vert_data = b""
        for pos, nrm, uv, weights in s.verts:
            vert_data += struct.pack("<3f2fii", *nrm, uv[0], uv[1], len(weights), 0)
            for bi, w in weights:
                R, t = bind[bi]
                off = R.T @ (pos - t)
                vert_data += struct.pack("<if3f", bi, w, *off)
        collapse = b"".join(struct.pack("<i", i) for i in range(nv))
        collapse_idx = b"".join(struct.pack("<i", 0) for _ in range(nv))
        ofs_tris = hdr_size
        ofs_verts = ofs_tris + len(tri_data)
        ofs_collapse = ofs_verts + len(vert_data)
        ofs_cindex = ofs_collapse + len(collapse)
        ofs_end = ofs_cindex + len(collapse_idx)
        surf_blob += struct.pack("<4s64s8i", b"SKLS", s.name.encode(), nt, nv, 0,
                                 ofs_tris, ofs_verts, ofs_collapse, ofs_end, ofs_cindex)
        surf_blob += tri_data + vert_data + collapse + collapse_idx

    header_size = 4 + 4 + 64 + 4 * 5 + 4 * 10 + 4 * 4
    ofs_bones = header_size
    ofs_surfs = ofs_bones + len(bone_blob)
    ofs_end = ofs_surfs + len(surf_blob)
    lod = [0] * 10
    header = struct.pack("<4si64s5i10i4i", SKD_IDENT, SKD_VERSION, name.encode()[:63],
                         len(surfaces), len(skel.bones), ofs_bones, ofs_surfs, ofs_end,
                         *lod, 0, ofs_end, 0, ofs_end)
    assert len(header) == header_size
    with open(path, "wb") as f:
        f.write(header + bone_blob + surf_blob)


def skin_positions(skel, surfaces, pose):
    """CPU skinning, used for per-frame bounds."""
    bind = Pose(skel).world()
    world = pose.world()
    pts = []
    for s in surfaces:
        for pos, _n, _uv, weights in s.verts:
            p = np.zeros(3)
            for bi, w in weights:
                R, t = bind[bi]
                off = R.T @ (pos - t)
                Rw, tw = world[bi]
                p += (Rw @ off + tw) * w
            pts.append(p)
    return np.array(pts) if pts else np.zeros((1, 3))


ANIM_LOOP = 32  # code/fgame/animate.h, read from the SKC header flags


def write_skc(path, skel, frames, fps, surfaces=None, bones=None, loop=False):
    """frames: list of Pose.  bones: optional subset of bone names to export
    (torso 'action' animations only carry upper-body channels)."""
    sel = [i for i, b in enumerate(skel.bones) if bones is None or b.name in bones]
    channels = []
    for i in sel:
        channels.append((i, "rot"))
        if skel.bones[i].name not in ROTATION_ONLY:
            channels.append((i, "pos"))
    nframes = len(frames)

    frame_hdrs = b""
    data = b""
    for fi, pose in enumerate(frames):
        if surfaces:
            pts = skin_positions(skel, surfaces, pose)
            mins, maxs = pts.min(axis=0), pts.max(axis=0)
        else:
            mins, maxs = np.array([-16.0, -16, 0]), np.array([16.0, 16, 96])
        radius = float(np.linalg.norm(np.maximum(abs(mins), abs(maxs))))
        # iOfsChannels: file offset of this frame's channel block (ignored by the
        # engine, but read by tools such as md5_2_skX)
        ofs_frame = 48 + 48 * nframes + 16 * len(channels) * fi
        frame_hdrs += struct.pack("<3f3ff3ffi", *mins, *maxs, radius, 0, 0, 0, 0, ofs_frame)
        for bi, kind in channels:
            if kind == "rot":
                q = mat_to_quat(pose.rot[bi])
                q = np.array([-q[0], -q[1], -q[2], q[3]])  # conjugate (row-matrix convention)
                data += struct.pack("<4f", *q)
            else:
                data += struct.pack("<4f", *pose.trans[bi], 0.0)

    names = b"".join(struct.pack("<32s", f"{skel.bones[bi].name} {kind}".encode()) for bi, kind in channels)
    header_size = 48
    ofs_data = header_size + 48 * nframes
    ofs_names = ofs_data + len(data)
    total = ofs_names + len(names)
    header = struct.pack("<4siii f3ff iii", SKC_IDENT, SKC_VERSION, ANIM_LOOP if loop else 0, total,
                         1.0 / fps, 0, 0, 0, 0, len(channels), ofs_names, nframes)
    assert len(header) == header_size
    with open(path, "wb") as f:
        f.write(header + frame_hdrs + data + names)


# --------------------------------------------------------------- primitives
def _orthonormal(axis):
    axis = axis / np.linalg.norm(axis)
    helper = np.array([0, 0, 1.0]) if abs(axis[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(axis, helper)
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    return axis, u, v


def add_box(surf, center, size, uvrect, weights, rot=None):
    """axis-aligned (optionally rotated) box with per-face normals"""
    c = np.asarray(center, float)
    hx, hy, hz = np.asarray(size, float) / 2
    R = np.eye(3) if rot is None else rot
    faces = [
        ((1, 0, 0), (0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
        ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
        ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
    ]
    u0, v0, u1, v1 = uvrect
    h = np.array([hx, hy, hz])
    for n, a, b in faces:
        n, a, b = np.array(n, float), np.array(a, float), np.array(b, float)
        base = c + R @ (n * h)
        ea, eb = R @ (a * h), R @ (b * h)
        nn = R @ n
        idx = []
        for sa, sb, uv in ((-1, -1, (u0, v1)), (1, -1, (u1, v1)), (1, 1, (u1, v0)), (-1, 1, (u0, v0))):
            idx.append(surf.add_vert(base + ea * sa + eb * sb, nn, uv, weights))
        surf.tris.append((idx[0], idx[2], idx[1]))
        surf.tris.append((idx[0], idx[3], idx[2]))


def add_tube(surf, p0, p1, r0, r1, uvrect, weight_fn, sides=8, rings=4, caps=True):
    """tapered cylinder from p0 to p1. weight_fn(t) -> [(bone, w)] for t in [0,1]"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    axis, u, v = _orthonormal(p1 - p0)
    u0, v0, u1, v1 = uvrect
    ring_idx = []
    for ri in range(rings + 1):
        t = ri / rings
        c = p0 + (p1 - p0) * t
        r = r0 + (r1 - r0) * t
        row = []
        for si in range(sides + 1):
            a = 2 * math.pi * si / sides
            d = u * math.cos(a) + v * math.sin(a)
            n = d - axis * ((r1 - r0) / max(np.linalg.norm(p1 - p0), 1e-3))
            n /= np.linalg.norm(n)
            uv = (u0 + (u1 - u0) * si / sides, v0 + (v1 - v0) * t)
            row.append(surf.add_vert(c + d * r, n, uv, weight_fn(t)))
        ring_idx.append(row)
    for ri in range(rings):
        for si in range(sides):
            a, b = ring_idx[ri][si], ring_idx[ri][si + 1]
            c_, d = ring_idx[ri + 1][si], ring_idx[ri + 1][si + 1]
            surf.tris.append((a, c_, b))
            surf.tris.append((b, c_, d))
    if caps:
        for end, t, sign in ((p0, 0.0, -1), (p1, 1.0, 1)):
            r = r0 if t == 0 else r1
            cuv = ((u0 + u1) / 2, (v0 + v1) / 2)
            ci = surf.add_vert(end, axis * sign, cuv, weight_fn(t))
            ring = []
            for si in range(sides):
                a = 2 * math.pi * si / sides
                d = u * math.cos(a) + v * math.sin(a)
                ring.append(surf.add_vert(end + d * r, axis * sign, cuv, weight_fn(t)))
            for si in range(sides):
                a, b = ring[si], ring[(si + 1) % sides]
                surf.tris.append((ci, a, b) if sign > 0 else (ci, b, a))


def add_sphere(surf, center, radii, uvrect, weights, seg=10, rings=7, zmin=-1.0):
    """ellipsoid; zmin in [-1, 1] cuts the bottom (for helmets/domes)"""
    c = np.asarray(center, float)
    rx, ry, rz = radii
    u0, v0, u1, v1 = uvrect
    rows = []
    phi_min = math.asin(max(-1.0, min(1.0, zmin)))
    for ri in range(rings + 1):
        phi = phi_min + (math.pi / 2 - phi_min) * ri / rings
        row = []
        for si in range(seg + 1):
            th = 2 * math.pi * si / seg
            d = np.array([math.cos(phi) * math.cos(th), math.cos(phi) * math.sin(th), math.sin(phi)])
            p = c + d * np.array([rx, ry, rz])
            n = d / np.array([rx, ry, rz])
            n /= np.linalg.norm(n)
            row.append(surf.add_vert(p, n, (u0 + (u1 - u0) * si / seg, v1 - (v1 - v0) * ri / rings), weights))
        rows.append(row)
    for ri in range(rings):
        for si in range(seg):
            a, b = rows[ri][si], rows[ri][si + 1]
            c_, d = rows[ri + 1][si], rows[ri + 1][si + 1]
            surf.tris.append((a, b, c_))
            surf.tris.append((b, d, c_))
    if zmin > -1.0:  # close the bottom
        ring = rows[0]
        bc = c + np.array([0, 0, math.sin(phi_min) * rz])
        ci = surf.add_vert(bc, (0, 0, -1), ((u0 + u1) / 2, (v0 + v1) / 2), weights)
        for si in range(seg):
            surf.tris.append((ci, ring[si + 1], ring[si]))
