"""Procedural character / first-person arms / pistol for the free asset kit.

Everything is generated from code - no third-party meshes.  Shading is baked
into the texture atlas: each material owns a vertical gradient strip and the
vertex V coordinate is chosen from N.L, so the low-poly figure reads well even
with the flat ambient lighting a map without a light grid gets.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from skel import (Pose, Skeleton, Surface, add_box, add_sphere, add_tube, euler,
                  lerp_pose, rot_x, rot_y, rot_z, write_skc, write_skd)

LIGHT = np.array([0.45, 0.35, 0.82])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

# material name -> (column index in atlas, base rgb)
MATERIALS = {
    "uniform": (0, (92, 98, 62)),     # olive drab
    "uniform_dark": (1, (70, 74, 48)),
    "skin": (2, (214, 170, 138)),
    "helmet": (3, (78, 86, 56)),
    "boots": (4, (52, 40, 30)),
    "belt": (5, (120, 98, 64)),
    "metal": (6, (58, 60, 64)),
    "metal_dark": (7, (34, 35, 38)),
    "wood": (8, (112, 72, 40)),
    "eyes": (9, (30, 30, 30)),
    "olive": (10, (88, 98, 58)),      # ammo tins
    "brass": (11, (196, 160, 82)),
    "kit": (12, (176, 168, 138)),     # canvas medkit
    "red": (13, (176, 34, 30)),
}
ATLAS_COLS = 16
ATLAS_SIZE = 256


AXIS_COLORS = {
    "uniform": (98, 104, 106),        # field grey
    "uniform_dark": (72, 76, 78),
    "helmet": (84, 90, 92),
}


def make_atlas(path, overrides=None):
    """16 vertical strips; top = lit, bottom = shadow. Mild fabric noise."""
    rng = np.random.default_rng(7)
    img = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 3), dtype=float)
    colw = ATLAS_SIZE // ATLAS_COLS
    for name, (col, rgb) in MATERIALS.items():
        rgb = (overrides or {}).get(name, rgb)
        base = np.array(rgb, dtype=float)
        for y in range(ATLAS_SIZE):
            lit = 1.0 - y / (ATLAS_SIZE - 1)  # 1 at top
            shade = 0.38 + 0.82 * lit
            img[y, col * colw:(col + 1) * colw] = base * shade
        noise = rng.normal(0, 5 if name.startswith(("uniform", "helmet")) else 2.5, (ATLAS_SIZE, colw, 1))
        img[:, col * colw:(col + 1) * colw] += noise
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path)


def mat_uv(material):
    col = MATERIALS[material][0]
    colw = 1.0 / ATLAS_COLS
    # keep half a texel away from the strip borders
    return (col * colw + colw * 0.25, 0.02, col * colw + colw * 0.75, 0.98)


class ShadedSurface(Surface):
    """Surface whose V coordinate is replaced by baked N.L shading."""

    def add_vert(self, pos, normal, uv, weights):
        n = np.asarray(normal, float)
        n = n / (np.linalg.norm(n) + 1e-9)
        lit = 0.5 + 0.5 * float(np.dot(n, LIGHT))
        v = 0.03 + (1.0 - lit) * 0.94
        return super().add_vert(pos, n, (uv[0], v), weights)


# ------------------------------------------------------------- skeleton
ARM_Y = 10.5
SHOULDER_Z = 69.0
UPPER_LEN = 13.0
FORE_LEN = 11.5
TAG_OFS = np.array([1.5, 0.0, -4.0])  # weapon tag relative to the hand bone (bind frame)
TAG_ROT = rot_y(90)                    # tag X (barrel) = hand -Z (fingers), tag Z (up) = hand X


def build_skeleton():
    s = Skeleton()
    s.add("Bip01", None, (0, 0, 41))
    s.add("Bip01 Pelvis", "Bip01", (0, 0, 41))
    s.add("Bip01 Spine", "Bip01 Pelvis", (0, 0, 46))
    s.add("Bip01 Spine1", "Bip01 Spine", (0, 0, 54))
    s.add("Bip01 Spine2", "Bip01 Spine1", (0, 0, 62))
    s.add("Bip01 Neck", "Bip01 Spine2", (0, 0, 72))
    s.add("Bip01 Head", "Bip01 Neck", (0, 0, 76))
    s.add("eyes bone", "Bip01 Head", (4, 0, 82))
    for side, y in (("L", 1), ("R", -1)):
        s.add(f"Bip01 {side} Clavicle", "Bip01 Spine2", (0, 4 * y, 70))
        s.add(f"Bip01 {side} UpperArm", f"Bip01 {side} Clavicle", (0, ARM_Y * y, SHOULDER_Z))
        s.add(f"Bip01 {side} Forearm", f"Bip01 {side} UpperArm", (0, ARM_Y * y, SHOULDER_Z - UPPER_LEN))
        s.add(f"Bip01 {side} Hand", f"Bip01 {side} Forearm", (0, ARM_Y * y, SHOULDER_Z - UPPER_LEN - FORE_LEN))
        s.add(f"tag_weapon_{'left' if side == 'L' else 'right'}", f"Bip01 {side} Hand",
              (TAG_OFS[0], ARM_Y * y, SHOULDER_Z - UPPER_LEN - FORE_LEN + TAG_OFS[2]))
    for side, y in (("L", 1), ("R", -1)):
        s.add(f"Bip01 {side} Thigh", "Bip01 Pelvis", (0, 4.5 * y, 41))
        s.add(f"Bip01 {side} Calf", f"Bip01 {side} Thigh", (0, 4.5 * y, 22))
        s.add(f"Bip01 {side} Foot", f"Bip01 {side} Calf", (0, 4.5 * y, 4))
    return s


UPPER_BODY = {
    "Bip01 Spine", "Bip01 Spine1", "Bip01 Spine2", "Bip01 Neck", "Bip01 Head", "eyes bone",
    "Bip01 L Clavicle", "Bip01 L UpperArm", "Bip01 L Forearm", "Bip01 L Hand", "tag_weapon_left",
    "Bip01 R Clavicle", "Bip01 R UpperArm", "Bip01 R Forearm", "Bip01 R Hand", "tag_weapon_right",
}


def _blend(skel, a, b, frac=0.25):
    """weight function for a tube that starts at bone `a`'s joint and belongs to `b`"""
    ia, ib = skel.index[a], skel.index[b]

    def fn(t):
        if t >= frac:
            return [(ib, 1.0)]
        w = 0.5 + 0.5 * t / frac
        return [(ib, w), (ia, 1.0 - w)]

    return fn


def _rigid(skel, bone):
    i = skel.index[bone]
    return [(i, 1.0)]


def build_soldier(skel):
    body = ShadedSurface("body")
    legs = ShadedSurface("legs")
    head = ShadedSurface("head")
    gear = ShadedSurface("gear")
    W = lambda b: _rigid(skel, b)
    U, UD, SK, HL, BT, BE = (mat_uv(m) for m in ("uniform", "uniform_dark", "skin", "helmet", "boots", "belt"))

    # legs (trousers) + boots
    for side, y in (("L", 4.5), ("R", -4.5)):
        add_tube(legs, (0, y, 42), (0, y, 22.5), 4.6, 3.9, UD, _blend(skel, "Bip01 Pelvis", f"Bip01 {side} Thigh"))
        add_tube(legs, (0, y, 23.5), (0, y, 7), 3.9, 3.3, UD, _blend(skel, f"Bip01 {side} Thigh", f"Bip01 {side} Calf"))
        add_sphere(legs, (0, y, 22.8), (4.0, 4.0, 4.0), UD, W(f"Bip01 {side} Calf"), seg=8, rings=4)
        add_tube(gear, (0, y, 11), (0, y, 3.5), 3.6, 3.6, BT, lambda t, s=side: _rigid(skel, f"Bip01 {s} Calf"), sides=8, rings=1)
        add_box(gear, (2.2, y, 1.8), (10, 6.2, 3.6), BT, W(f"Bip01 {side} Foot"))

    # hips, torso, chest
    add_box(body, (0, 0, 42.5), (9.5, 14, 7), UD, W("Bip01 Pelvis"))
    add_tube(body, (0, 0, 45), (0, 0, 55), 7.2, 7.6, U, _blend(skel, "Bip01 Pelvis", "Bip01 Spine"), sides=10)
    add_tube(body, (0, 0, 54), (0, 0, 63), 7.6, 8.4, U, _blend(skel, "Bip01 Spine", "Bip01 Spine1"), sides=10)
    add_tube(body, (0, 0, 62), (0, 0, 71), 8.4, 7.0, U, _blend(skel, "Bip01 Spine1", "Bip01 Spine2"), sides=10)
    add_box(body, (0, 0, 69.5), (9, 17, 4), U, W("Bip01 Spine2"))  # shoulders
    # belt + pouches
    add_tube(gear, (0, 0, 44.2), (0, 0, 47.2), 7.6, 7.7, BE, lambda t: _rigid(skel, "Bip01 Spine"), sides=10, rings=1)
    for y in (-4.5, 0, 4.5):
        add_box(gear, (6.8, y, 46.5), (2.4, 3.6, 4.2), BE, W("Bip01 Spine"))
    # backpack
    add_box(gear, (-8.6, 0, 61), (5, 12, 13), mat_uv("uniform_dark"), W("Bip01 Spine1"))

    # arms (straight chain along Z in the bind pose)
    for side, y in (("L", 1), ("R", -1)):
        ay, sz, ez, wz = ARM_Y * y, SHOULDER_Z, SHOULDER_Z - UPPER_LEN, SHOULDER_Z - UPPER_LEN - FORE_LEN
        add_sphere(body, (0, ay, sz), (3.6, 3.6, 3.6), U, W(f"Bip01 {side} UpperArm"), seg=8, rings=4)
        add_tube(body, (0, ay, sz), (0, ay, ez - 0.5), 3.3, 2.9, U, _blend(skel, f"Bip01 {side} Clavicle", f"Bip01 {side} UpperArm"))
        add_sphere(body, (0, ay, ez), (3.0, 3.0, 3.0), U, W(f"Bip01 {side} Forearm"), seg=8, rings=4)
        add_tube(body, (0, ay, ez + 0.5), (0, ay, wz + 0.8), 2.9, 2.4, U, _blend(skel, f"Bip01 {side} UpperArm", f"Bip01 {side} Forearm"))
        _hand(head, skel, side)

    # neck, head, helmet
    add_tube(head, (0, 0, 70), (0, 0, 76.5), 2.6, 2.6, SK, lambda t: _rigid(skel, "Bip01 Neck"), sides=8, rings=1)
    add_sphere(head, (0.8, 0, 79.5), (4.6, 4.2, 5.4), SK, W("Bip01 Head"), seg=10, rings=6)
    add_box(head, (4.6, 0, 79.2), (1.4, 1.6, 2.6), SK, W("Bip01 Head"))  # nose
    for y in (1.7, -1.7):
        add_box(head, (4.75, y, 81.0), (0.6, 1.2, 0.8), mat_uv("eyes"), W("Bip01 Head"))
    add_sphere(gear, (0.2, 0, 82.4), (6.6, 6.2, 5.0), HL, W("Bip01 Head"), seg=12, rings=5, zmin=0.0)
    add_tube(gear, (0.2, 0, 82.0), (0.2, 0, 82.9), 7.4, 7.0, HL, lambda t: _rigid(skel, "Bip01 Head"), sides=12, rings=1)
    return [body, legs, head, gear]


def _hand(surf, skel, side):
    y = 1 if side == "L" else -1
    ay, wz = ARM_Y * y, SHOULDER_Z - UPPER_LEN - FORE_LEN
    SK = mat_uv("skin")
    W = _rigid(skel, f"Bip01 {side} Hand")
    add_tube(surf, (0, ay, wz + 1.6), (0, ay, wz), 2.3, 2.1, SK, lambda t: W, sides=10, rings=1)
    add_box(surf, (0.3, ay, wz - 2.8), (3.4, 2.4, 5.4), SK, W)          # palm + fingers
    add_box(surf, (2.1, ay - 0.2 * y, wz - 1.4), (1.2, 1.8, 3.4), SK, W)  # thumb


def build_fps_arms(skel):
    """Only sleeves + hands; the same skeleton as the soldier."""
    arms = ShadedSurface("arms")
    U = mat_uv("uniform")
    for side, y in (("L", 1), ("R", -1)):
        ay, sz, ez, wz = ARM_Y * y, SHOULDER_Z, SHOULDER_Z - UPPER_LEN, SHOULDER_Z - UPPER_LEN - FORE_LEN
        add_tube(arms, (0, ay, sz), (0, ay, ez - 0.5), 3.3, 2.9, U, lambda t, s=side: _rigid(skel, f"Bip01 {s} UpperArm"), sides=10)
        add_sphere(arms, (0, ay, ez), (3.0, 3.0, 3.0), U, _rigid(skel, f"Bip01 {side} Forearm"), seg=10, rings=4)
        add_tube(arms, (0, ay, ez + 0.5), (0, ay, wz + 0.8), 2.9, 2.4, U, _blend(skel, f"Bip01 {side} UpperArm", f"Bip01 {side} Forearm"), sides=10)
        add_tube(arms, (0, ay, wz + 2.4), (0, ay, wz + 0.6), 2.6, 2.6, mat_uv("uniform_dark"), lambda t, s=side: _rigid(skel, f"Bip01 {s} Forearm"), sides=10, rings=1)  # cuff
        _hand(arms, skel, side)
    return [arms]


# ---------------------------------------------------------------- poses
def _norm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def look_rot(down_dir, x_hint):
    """world rotation whose -Z axis points along down_dir and X axis ~ x_hint"""
    z = -_norm(down_dir)
    x = np.asarray(x_hint, float)
    x = x - z * np.dot(x, z)
    if np.linalg.norm(x) < 1e-4:
        x = np.array([1.0, 0, 0]) - z * z[0]
    x = _norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def solve_arm(p, skel, side, tag_target, aim, up, pole, shoulder=None):
    """Two-bone IK: put tag_weapon_<side> at tag_target (model space) with the
    barrel (tag X) along `aim` and the gun's up (tag Z) towards `up`."""
    world = p.world()
    ic = skel.index[f"Bip01 {side} Clavicle"]
    iu = skel.index[f"Bip01 {side} UpperArm"]
    i_f = skel.index[f"Bip01 {side} Forearm"]
    ih = skel.index[f"Bip01 {side} Hand"]
    it = skel.index[f"tag_weapon_{'left' if side == 'L' else 'right'}"]
    Rc, tc = world[ic]
    if shoulder is not None:
        S = np.asarray(shoulder, float)
        p.trans[iu] = Rc.T @ (S - tc)
    else:
        S = tc + Rc @ p.trans[iu]
    R_hand = look_rot(aim, up)
    wrist = np.asarray(tag_target, float) - R_hand @ TAG_OFS
    dv = wrist - S
    d = min(np.linalg.norm(dv), UPPER_LEN + FORE_LEN - 0.05)
    dirv = _norm(dv)
    a = (UPPER_LEN ** 2 - FORE_LEN ** 2 + d * d) / (2 * d)
    h = math.sqrt(max(UPPER_LEN ** 2 - a * a, 0.0))
    pole = np.asarray(pole, float)
    pp = _norm(pole - dirv * np.dot(pole, dirv))
    E = S + dirv * a + pp * h
    W = S + dirv * d
    R_up = look_rot(E - S, (1, 0, 0.3))
    R_fore = look_rot(W - E, up)
    p.rot[iu] = Rc.T @ R_up
    p.rot[i_f] = R_up.T @ R_fore
    p.rot[ih] = R_fore.T @ R_hand
    p.rot[it] = TAG_ROT.copy()
    p.trans[i_f] = np.array([0, 0, -UPPER_LEN])
    p.trans[ih] = np.array([0, 0, -FORE_LEN])
    return p


def stand_pose(skel):
    p = Pose(skel)
    for side, s in (("L", 1), ("R", -1)):
        p.rotate(f"Bip01 {side} UpperArm", rot_x(8 * s))
        p.rotate(f"Bip01 {side} Forearm", rot_y(-12))
    for tag in ("tag_weapon_left", "tag_weapon_right"):
        p.rot[skel.index[tag]] = TAG_ROT.copy()
    return p


def pistol_ready_pose(skel, p=None, kick=0.0, lower=0.0, reload_t=0.0):
    """3rd person: pistol held forward at chest height with both hands.
    (The game pitches Spine1 by view pitch + 8 degrees, so aim 8 degrees up.)"""
    p = (p or stand_pose(skel)).copy()
    up8 = euler(pitch=-8 - kick * 12 + lower * 55 - reload_t * 30)
    aim = up8 @ np.array([1.0, 0.04, 0])
    rt = np.array([17.5 - kick * 1.5 - lower * 4, -4.5, 64.5 - lower * 12 + kick * 0.8])
    solve_arm(p, skel, "R", rt, aim, up8 @ np.array([0, 0.1, 1.0]), (0, -0.7, -1))
    lt = rt + np.array([-1.6, 2.0, -2.2]) + reload_t * np.array([-5, 3, -9])
    solve_arm(p, skel, "L", lt, up8 @ np.array([1.0, -0.5, 0.1]), up8 @ np.array([0, -0.6, 0.8]), (0, 0.7, -1))
    return p


def walk_cycle(skel, base, nframes, stride, bob, arm_swing=18.0, lean=0.0):
    frames = []
    for f in range(nframes):
        ph = 2 * math.pi * f / nframes
        p = base.copy()
        s = math.sin(ph)
        p.rotate("Bip01 L Thigh", rot_y(-stride * s))
        p.rotate("Bip01 R Thigh", rot_y(stride * s))
        p.rotate("Bip01 L Calf", rot_y(stride * 0.9 * max(0.0, math.sin(ph + math.pi / 2))))
        p.rotate("Bip01 R Calf", rot_y(stride * 0.9 * max(0.0, -math.sin(ph + math.pi / 2))))
        p.move("Bip01", (0, 0, -bob * abs(math.cos(ph))))
        p.rotate("Bip01 Spine", rot_y(lean))
        p.rotate("Bip01 L UpperArm", rot_y(arm_swing * s))
        p.rotate("Bip01 R UpperArm", rot_y(-arm_swing * s))
        frames.append(p)
    frames.append(frames[0])
    return frames


def strafe_cycle(skel, base, nframes, side_sign):
    frames = []
    for f in range(nframes):
        ph = 2 * math.pi * f / nframes
        s = math.sin(ph)
        p = base.copy()
        p.rotate("Bip01 L Thigh", rot_x(-14 * s * side_sign) @ rot_y(-10 * s))
        p.rotate("Bip01 R Thigh", rot_x(14 * s * side_sign) @ rot_y(10 * s))
        p.rotate("Bip01 L Calf", rot_y(16 * max(0.0, s)))
        p.rotate("Bip01 R Calf", rot_y(16 * max(0.0, -s)))
        p.move("Bip01", (0, 0, -1.2 * abs(math.cos(ph))))
        frames.append(p)
    frames.append(frames[0])
    return frames


def crouch_pose(skel, base):
    p = base.copy()
    p.move("Bip01", (0, 0, -16))
    for side in ("L", "R"):
        p.rotate(f"Bip01 {side} Thigh", rot_y(-75))
        p.rotate(f"Bip01 {side} Calf", rot_y(110))
        p.rotate(f"Bip01 {side} Foot", rot_y(-35))
    p.rotate("Bip01 Spine", rot_y(18))
    return p


def hold(pose, n=2):
    return [pose.copy() for _ in range(n)]


def interp(a, b, n):
    return [lerp_pose(a, b, i / (n - 1)) for i in range(n)]


# ------------------------------------------------------- first person anims
def fps_base(skel):
    """Spine1 pivots exactly at the eye (see cg_view.c: the ARMS controller
    rotates Spine1 by the view pitch), everything above collapses onto it."""
    p = stand_pose(skel)
    p.set_trans("Bip01 Spine1", (0, 0, EYE_Z - 46))
    for b in ("Bip01 Spine2", "Bip01 Neck", "Bip01 Head", "eyes bone",
              "Bip01 L Clavicle", "Bip01 R Clavicle"):
        p.set_trans(b, (0, 0, 0))
    return p


EYE_Z = 82.0


def fps_pistol_pose(skel, kick=0.0, lower=0.0, reload_t=0.0):
    """Right hand ~17 units ahead of the eye, low and to the right, barrel
    converging on the crosshair 100 units out."""
    p = fps_base(skel)
    eye = np.array([0, 0, EYE_Z])
    tilt = euler(pitch=-kick * 9 + lower * 45 - reload_t * 22, yaw=reload_t * 28, roll=-reload_t * 25)
    rt = eye + np.array([18.5 - kick * 1.6 - lower * 3 - reload_t * 2.0,
                         -6.8 + reload_t * 2.5,
                         -7.4 - lower * 9 + kick * 0.7 - reload_t * 1.0])
    # converge on the crosshair ~400 units out (nearly parallel to the view)
    aim = tilt @ _norm(np.array([400.0, 0, 0]) + (eye - rt) * np.array([0, 1, 1]))
    solve_arm(p, skel, "R", rt, aim, tilt @ np.array([0, 0.15, 1.0]), (0, -0.6, -1),
              shoulder=eye + np.array([-3.0, -9.5, -13.0]))
    lt = rt + np.array([-1.7, 2.6, -2.6]) + reload_t * np.array([-2.0, 1.5, -6.5]) + lower * np.array([0, 0, -5])
    solve_arm(p, skel, "L", lt, tilt @ np.array([1.0, -0.55, 0.15]), tilt @ np.array([0, -0.6, 0.8]), (0, 0.6, -1),
              shoulder=eye + np.array([-3.0, 9.5, -13.0]))
    # the client always pitches Spine1 by (view pitch + 8) degrees through the
    # ARMS controller (PmoveAdjustAngleSettings_Client); cancel the constant 8
    i = skel.index["Bip01 Spine1"]
    p.rot[i] = euler(pitch=-8) @ p.rot[i]
    return p


def build_animations(skel):
    st = stand_pose(skel)
    ready = pistol_ready_pose(skel)
    crouch = crouch_pose(skel, st)
    anims = {}
    # ---- legs / full body (movement slots)
    anims["stand_idle"] = (interp(st, st.copy().move("Bip01", (0, 0, -0.6)), 6) +
                           interp(st.copy().move("Bip01", (0, 0, -0.6)), st, 6), 6, None)
    anims["crouch_idle"] = (hold(crouch, 4), 4, None)
    anims["run_forward"] = (walk_cycle(skel, st, 16, 34, 2.2, lean=8), 24, None)
    anims["run_backward"] = (list(reversed(walk_cycle(skel, st, 16, 26, 1.6))), 22, None)
    anims["walk_forward"] = (walk_cycle(skel, st, 16, 20, 1.0), 14, None)
    anims["walk_backward"] = (list(reversed(walk_cycle(skel, st, 16, 18, 0.8))), 14, None)
    anims["strafe_left"] = (strafe_cycle(skel, st, 12, 1), 18, None)
    anims["strafe_right"] = (strafe_cycle(skel, st, 12, -1), 18, None)
    anims["crouch_walk"] = (walk_cycle(skel, crouch, 16, 16, 0.6), 14, None)
    jump = st.copy()
    for side in ("L", "R"):
        jump.rotate(f"Bip01 {side} Thigh", rot_y(-30)).rotate(f"Bip01 {side} Calf", rot_y(45))
    anims["jump"] = (interp(st, jump, 6), 20, None)
    anims["fall"] = (hold(jump), 4, None)
    land = crouch_pose(skel, st)
    anims["land"] = (interp(land, st, 6), 18, None)
    death = st.copy().move("Bip01", (0, 0, -36)).rotate("Bip01", rot_y(-85))
    anims["death"] = (interp(st, death, 10) + hold(death, 2), 15, None)
    # ---- torso (action slots: upper body channels only)
    anims["pistol_idle"] = (hold(ready, 3), 4, UPPER_BODY)
    anims["pistol_fire"] = ([pistol_ready_pose(skel, kick=k) for k in (0, 1, 0.7, 0.4, 0.15, 0)], 24, UPPER_BODY)
    anims["pistol_raise"] = ([pistol_ready_pose(skel, lower=1 - i / 7) for i in range(8)], 20, UPPER_BODY)
    anims["pistol_lower"] = ([pistol_ready_pose(skel, lower=i / 7) for i in range(8)], 20, UPPER_BODY)
    anims["pistol_reload"] = ([pistol_ready_pose(skel, reload_t=i / 6) for i in range(7)] +
                              [pistol_ready_pose(skel, reload_t=1.0) for _ in range(8)] +
                              [pistol_ready_pose(skel, reload_t=1 - i / 6) for i in range(7)], 14, UPPER_BODY)
    anims["unarmed_idle"] = (hold(st, 3), 4, UPPER_BODY)
    # full body version of the ready pose for script_model mannequins
    anims["pose_ready"] = (hold(ready, 3), 4, None)
    return anims


def build_fps_animations(skel):
    idle = fps_pistol_pose(skel)
    breathe = [fps_pistol_pose(skel, kick=0.04 * math.sin(2 * math.pi * i / 20) + 0.04) for i in range(21)]
    fire = [fps_pistol_pose(skel, kick=k) for k in (0, 1.0, 0.8, 0.55, 0.3, 0.12, 0.04, 0)]
    pull = [fps_pistol_pose(skel, lower=1 - i / 9) for i in range(10)]
    put = [fps_pistol_pose(skel, lower=i / 9) for i in range(10)]
    reload = ([fps_pistol_pose(skel, reload_t=i / 6) for i in range(7)] +
              [fps_pistol_pose(skel, reload_t=1.0) for _ in range(10)] +
              [fps_pistol_pose(skel, reload_t=1 - i / 6) for i in range(7)])
    return {
        "idle": (hold(idle, 2), 4),
        "colt45_idle": (breathe, 10),
        "colt45_fire": (fire, 30),
        "colt45_pullout": (pull, 20),
        "colt45_putaway": (put, 20),
        "colt45_reload": (reload, 12),
        "unarmed_idle": (hold(idle, 2), 4),
    }


# --------------------------------------------------------------- pistol
def pistol_skeleton():
    s = Skeleton()
    s.add("weapon", None, (0, 0, 0))
    s.add("slide", "weapon", (0, 0, 2.2))
    s.add("magazine", "weapon", (-1.2, 0, -1.0))
    s.add("tag_barrel", "weapon", (7.4, 0, 2.3))
    return s


def build_pistol(skel):
    gun = ShadedSurface("pistol")
    M, MD, WD = mat_uv("metal"), mat_uv("metal_dark"), mat_uv("wood")
    W = lambda b: [(skel.index[b], 1.0)]
    # grip origin at (0,0,0): the hand tag sits in the middle of the grip
    add_box(gun, (2.6, 0, 2.3), (9.6, 1.6, 1.7), M, W("slide"))           # slide
    add_box(gun, (7.5, 0, 2.3), (0.4, 0.9, 0.9), MD, W("slide"))          # muzzle
    add_box(gun, (-1.6, 0, 3.4), (0.8, 0.6, 0.6), MD, W("slide"))         # rear sight
    add_box(gun, (6.9, 0, 3.3), (0.5, 0.3, 0.5), MD, W("slide"))          # front sight
    add_box(gun, (2.8, 0, 1.15), (8.0, 1.4, 0.9), MD, W("weapon"))        # frame
    add_box(gun, (-0.6, 0, -1.8), (2.3, 1.5, 5.4), WD, W("weapon"),
            rot=rot_y(-14))                                                # grip
    add_box(gun, (-1.2, 0, -1.5), (1.6, 1.0, 4.4), M, W("magazine"),
            rot=rot_y(-14))                                                # magazine
    add_box(gun, (1.7, 0, 0.1), (2.6, 0.5, 0.35), MD, W("weapon"))        # trigger guard
    add_box(gun, (1.3, 0, 0.35), (0.35, 0.3, 1.0), MD, W("weapon"))       # trigger
    return [gun]


def build_pistol_animations(skel):
    base = Pose(skel)
    back = base.copy().move("slide", (-2.0, 0, 0))
    out = base.copy().move("magazine", (0.8, 0, -7.0))
    return {
        "idle": (hold(base, 2), 4),
        "fire": (interp(base, back, 2) + interp(back, base, 4) + hold(base, 2), 30),
        "reload": (interp(base, out, 6) + hold(out, 6) + interp(out, base, 6) + hold(base, 2), 12),
        "raise": (hold(base, 2), 10),
        "putaway": (hold(base, 2), 10),
    }


# ----------------------------------------------------------------- pickups
def item_skeleton():
    s = Skeleton()
    s.add("item", None, (0, 0, 0))
    return s


def build_ammo_box(skel):
    """two stacked olive tins with a brass band; origin at the bottom centre"""
    surf = ShadedSurface("ammo")
    W = [(0, 1.0)]
    O, B, MD = mat_uv("olive"), mat_uv("brass"), mat_uv("metal_dark")
    add_box(surf, (0, 0, 2.0), (7.0, 4.0, 4.0), O, W)
    add_box(surf, (0, 0, 2.6), (7.2, 4.2, 0.8), B, W)
    add_box(surf, (0, 0, 4.25), (5.0, 1.0, 0.5), MD, W)          # handle
    add_box(surf, (1.0, 0.4, 5.5), (5.0, 3.0, 3.0), O, W, rot=rot_z(18))
    add_box(surf, (1.0, 0.4, 5.9), (5.2, 3.2, 0.6), B, W, rot=rot_z(18))
    return [surf]


def build_medkit(skel):
    """canvas satchel with a red cross on the lid"""
    surf = ShadedSurface("medkit")
    W = [(0, 1.0)]
    K, R, BL = mat_uv("kit"), mat_uv("red"), mat_uv("belt")
    add_box(surf, (0, 0, 2.5), (10.0, 7.0, 5.0), K, W)
    add_box(surf, (0, 0, 5.1), (10.4, 7.4, 0.3), K, W)            # lid
    add_box(surf, (0, 0, 5.35), (5.0, 1.5, 0.25), R, W)
    add_box(surf, (0, 0, 5.35), (1.5, 5.0, 0.25), R, W)
    add_box(surf, (0, 3.55, 2.5), (6.0, 0.2, 1.4), R, W)          # side crosses
    add_box(surf, (0, -3.55, 2.5), (6.0, 0.2, 1.4), R, W)
    add_box(surf, (-3.2, 0, 5.4), (0.8, 7.6, 0.5), BL, W)         # strap
    add_box(surf, (3.2, 0, 5.4), (0.8, 7.6, 0.5), BL, W)
    return [surf]


# ----------------------------------------------------------------- export
LOOPING = {"stand_idle", "crouch_idle", "run_forward", "run_backward", "walk_forward", "walk_backward",
           "strafe_left", "strafe_right", "crouch_walk", "fall", "pistol_idle", "unarmed_idle",
           "pose_ready"}


def export_all(out_root):
    pdir = os.path.join(out_root, "models", "player", "freesoldier")
    wdir = os.path.join(out_root, "models", "weapons", "service_pistol")
    os.makedirs(pdir, exist_ok=True)
    os.makedirs(wdir, exist_ok=True)

    make_atlas(os.path.join(pdir, "atlas.tga"))
    make_atlas(os.path.join(pdir, "atlas_axis.tga"), AXIS_COLORS)
    make_atlas(os.path.join(wdir, "atlas.tga"))

    skel = build_skeleton()
    soldier = build_soldier(skel)
    write_skd(os.path.join(pdir, "soldier.skd"), skel, soldier, "freesoldier")
    for name, (frames, fps, bones) in build_animations(skel).items():
        write_skc(os.path.join(pdir, name + ".skc"), skel, frames, fps, soldier, bones, loop=name in LOOPING)

    arms = build_fps_arms(skel)
    # rotation-only bones get their offsets from the skd: the first person
    # skeleton pivots Spine1 at the eye and carries the shoulder placement
    write_skd(os.path.join(pdir, "fps_arms.skd"), skel, arms, "freesoldier_fps",
              offsets_pose=fps_pistol_pose(skel))
    for name, (frames, fps) in build_fps_animations(skel).items():
        write_skc(os.path.join(pdir, "fps_" + name + ".skc"), skel, frames, fps, arms, loop=name.endswith("idle"))

    pskel = pistol_skeleton()
    pistol = build_pistol(pskel)
    write_skd(os.path.join(wdir, "service_pistol.skd"), pskel, pistol, "service_pistol")
    for name, (frames, fps) in build_pistol_animations(pskel).items():
        write_skc(os.path.join(wdir, name + ".skc"), pskel, frames, fps, pistol, loop=name == "idle")

    idir = os.path.join(out_root, "models", "items")
    os.makedirs(idir, exist_ok=True)
    make_atlas(os.path.join(idir, "atlas.tga"))
    iskel = item_skeleton()
    for name, builder in (("pistol_ammo", build_ammo_box), ("health_kit", build_medkit)):
        mesh = builder(iskel)
        write_skd(os.path.join(idir, name + ".skd"), iskel, mesh, name)
        write_skc(os.path.join(idir, name + "_idle.skc"), iskel, hold(Pose(iskel), 2), 4, mesh, loop=True)


if __name__ == "__main__":
    import sys
    export_all(sys.argv[1])
