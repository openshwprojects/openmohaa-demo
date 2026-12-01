"""Procedurally synthesised sound effects (16-bit mono WAV)."""
import os
import wave

import numpy as np

SR = 22050


def _write(out_root, rel, sig):
    path = os.path.join(out_root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sig = np.asarray(sig, float)
    peak = np.max(np.abs(sig)) or 1.0
    data = (sig / peak * 0.92 * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return rel


def _t(dur):
    return np.arange(int(SR * dur)) / SR


def _lowpass(x, alpha):
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc)
        y[i] = acc
    return y


def _env(t, attack, decay):
    return np.minimum(t / max(attack, 1e-4), 1.0) * np.exp(-t / decay)


def gunshot(rng):
    t = _t(0.9)
    noise = rng.normal(0, 1, t.size)
    crack = noise * _env(t, 0.0005, 0.012)
    body = _lowpass(noise, 0.18) * _env(t, 0.001, 0.07) * 2.5
    thump = np.sin(2 * np.pi * (70 + 120 * np.exp(-t / 0.02)) * t) * _env(t, 0.001, 0.09) * 1.4
    tail = _lowpass(noise, 0.04) * _env(t, 0.02, 0.35) * 2.0
    return crack + body + thump + tail


def click(rng, f=2400, dur=0.06, decay=0.008):
    t = _t(dur)
    return (rng.normal(0, 1, t.size) * 0.6 + np.sin(2 * np.pi * f * t)) * _env(t, 0.0003, decay)


def seq(*parts):
    """parts: (offset_seconds, signal)"""
    end = max(int(o * SR) + len(s) for o, s in parts)
    out = np.zeros(end)
    for o, s in parts:
        i = int(o * SR)
        out[i:i + len(s)] += s
    return out


def footstep(rng, kind):
    t = _t(0.22)
    n = rng.normal(0, 1, t.size)
    if kind == "wood":
        s = _lowpass(n, 0.25) * _env(t, 0.002, 0.03) + np.sin(2 * np.pi * 180 * t) * _env(t, 0.001, 0.04) * 0.8
    elif kind == "metal":
        s = (np.sin(2 * np.pi * 820 * t) * 0.5 + np.sin(2 * np.pi * 1340 * t) * 0.3) * _env(t, 0.001, 0.06) \
            + _lowpass(n, 0.3) * _env(t, 0.001, 0.02)
    elif kind in ("dirt", "grass", "gravel"):
        grit = n * (rng.random(t.size) > (0.6 if kind == "gravel" else 0.85))
        s = _lowpass(n, 0.12) * _env(t, 0.004, 0.05) + _lowpass(grit, 0.5) * _env(t, 0.003, 0.08) * 0.7
    else:  # stone / concrete
        s = _lowpass(n, 0.35) * _env(t, 0.001, 0.025) + _lowpass(n, 0.08) * _env(t, 0.002, 0.04) * 1.2
    return s


def ambience(rng, dur=8.0):
    t = _t(dur)
    n = rng.normal(0, 1, t.size)
    wind = _lowpass(n, 0.01) * (0.6 + 0.4 * np.sin(2 * np.pi * t / dur * 2))
    # make the loop seamless: crossfade end into start
    fade = int(0.5 * SR)
    w = np.linspace(0, 1, fade)
    wind[:fade] = wind[:fade] * w + wind[-fade:] * (1 - w)
    return wind[:-fade]


def crickets(rng, dur=8.0):
    """dusk bed: low wind plus sparse cricket chirps, loopable"""
    base = ambience(rng, dur) * 0.6
    t = np.arange(base.size) / SR
    out = base.copy()
    for start in rng.uniform(0.2, dur - 1.6, 9):
        f = rng.uniform(4200, 4800)
        for k in range(int(rng.integers(3, 6))):
            s0 = int((start + k * 0.07) * SR)
            n = int(0.035 * SR)
            if s0 + n >= out.size:
                break
            tt = np.arange(n) / SR
            out[s0:s0 + n] += 0.08 * np.sin(2 * np.pi * f * tt) * np.sin(np.pi * tt / tt[-1])
    return out


def build_sounds(out_root):
    rng = np.random.default_rng(11)
    files = {}
    files["fire"] = _write(out_root, "sound/weapons/service_pistol/fire.wav", gunshot(rng))
    files["dry"] = _write(out_root, "sound/weapons/service_pistol/dryfire.wav", click(rng, 3000, 0.08, 0.01))
    files["reload"] = _write(out_root, "sound/weapons/service_pistol/reload.wav", seq(
        (0.05, click(rng, 1800, 0.1, 0.015)), (0.45, click(rng, 900, 0.12, 0.02) * 0.8),
        (0.95, click(rng, 2200, 0.1, 0.012)), (1.15, click(rng, 1500, 0.15, 0.02))))
    files["draw"] = _write(out_root, "sound/weapons/service_pistol/draw.wav", seq(
        (0.0, _lowpass(rng.normal(0, 1, int(SR * 0.18)), 0.2) * np.exp(-_t(0.18) / 0.06) * 0.5),
        (0.18, click(rng, 2600, 0.08, 0.01))))
    for kind in ("stone", "wood", "metal", "dirt", "grass", "gravel"):
        for i in range(1, 5):
            _write(out_root, f"sound/characters/step_{kind}{i}.wav", footstep(rng, kind))
    _write(out_root, "sound/characters/land.wav", footstep(rng, "stone") * 1.5)
    for kind in ("stone", "wood", "metal", "dirt"):
        for i in (1, 2):
            hit = seq((0.0, footstep(rng, kind)), (0.0, click(rng, 2600 if kind == "metal" else 1400, 0.1, 0.006) * 0.6))
            _write(out_root, f"sound/weapons/impact_{kind}{i}.wav", hit)
    _write(out_root, "sound/menu/click.wav", click(rng, 1600, 0.07, 0.012))
    _write(out_root, "sound/menu/hover.wav", click(rng, 3200, 0.03, 0.004) * 0.4)
    t = _t(0.35)
    _write(out_root, "sound/menu/apply.wav", np.sin(2 * np.pi * (440 + 220 * (t > 0.12)) * t) * _env(t, 0.005, 0.12))
    _write(out_root, "sound/environment/wind_loop.wav", ambience(rng))
    _write(out_root, "sound/environment/dusk_loop.wav", crickets(rng))
    _write(out_root, "sound/items/pickup_ammo.wav", seq((0.0, click(rng, 1200, 0.09, 0.015)),
                                                        (0.09, click(rng, 1700, 0.09, 0.012) * 0.8)))
    t = _t(0.4)
    chime = (np.sin(2 * np.pi * 660 * t) + 0.5 * np.sin(2 * np.pi * 990 * t)) * _env(t, 0.004, 0.14) * 0.35
    _write(out_root, "sound/items/pickup_health.wav", seq(
        (0.0, _lowpass(rng.normal(0, 1, int(SR * 0.15)), 0.3) * np.exp(-_t(0.15) / 0.05) * 0.4), (0.08, chime)))
    _write(out_root, "sound/items/pickup_weapon.wav", seq((0.0, click(rng, 900, 0.12, 0.02)),
                                                          (0.12, click(rng, 2400, 0.08, 0.01))))
    t = _t(0.5)
    _write(out_root, "sound/characters/pain.wav", _lowpass(rng.normal(0, 1, t.size), 0.1) * _env(t, 0.01, 0.12))
    return files
