"""Industrial analog gauge: read a pressure or temperature dial.

The generator picks a scale (min, major step, minor ticks per major) and a value, then draws a 270 degree dial.
The verifier finds the needle by ring sampling on its exact colour, recovers the needle angle, and maps the angle
to a value with the scale calibration in params. It never reads the stated answer.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .core import register
from .families import BLACK, TEXT, _phrase, font

GAUGE, G_C, G_R = 440, (220, 220), 180
NEEDLE = (196, 18, 18)
FACE = (250, 249, 244)
ZONE = (240, 175, 160)
START, SWEEP = -135.0, 270.0  # compass degrees, clockwise from 12 o'clock
RING = 0.45  # needle sampling radius as a fraction of G_R; inside the labels, outside the hub
KINDS = {"pressure": ("bar", "PRESSURE"), "temperature": ("°C", "TEMPERATURE")}
TOL_FRAC = {"easy": 0.5, "medium": 0.5, "hard": 0.3}  # scoring tolerance as a fraction of one minor tick


def _pt(r: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    return G_C[0] + r * math.sin(a), G_C[1] - r * math.cos(a)


def value_to_angle(v: float, lo: float, hi: float) -> float:
    return START + SWEEP * (v - lo) / (hi - lo)


def draw_needle(img: Image.Image, angle: float) -> None:
    d = ImageDraw.Draw(img)
    d.line([G_C, _pt(G_R * 0.78, angle)], fill=NEEDLE, width=5)
    cx, cy = G_C
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=BLACK)


def needle_angle(img: Image.Image) -> float | None:
    arr = np.asarray(img.convert("RGB"))
    hits = []
    for a10 in range(0, 3600):
        a = a10 / 10
        x, y = _pt(G_R * RING, a)
        if tuple(arr[round(y), round(x)]) == NEEDLE:
            hits.append(math.radians(a))
    if not hits:
        return None
    s, c = sum(math.sin(h) for h in hits), sum(math.cos(h) for h in hits)
    return math.degrees(math.atan2(s, c)) % 360


def _verify_gauge(img, p, task):
    a = needle_angle(img)
    if a is None:
        return None, {"reason": "needle not found"}
    rel = (a - START) % 360
    if rel > SWEEP + 2:
        return None, {"reason": f"needle outside the scale ({rel:.1f} deg)"}
    rel = min(rel, SWEEP)
    v = p["min"] + rel / SWEEP * (p["max"] - p["min"])
    return round(v, 3), {"needle_angle": round(a, 2), "estimate": round(v, 3)}


def _scale(rng, difficulty, kind):
    step = rng.choice([1, 2, 5, 10, 20])
    n_major = rng.randint(4, 6) if difficulty == "easy" else rng.randint(6, 10)
    if difficulty == "hard":
        k = rng.choice([-4, -2, 1, 2, 3, 5]) if kind == "temperature" else rng.randint(1, 4)
        lo = step * k
    else:
        lo = 0
    return lo, lo + step * n_major, step, n_major


def _value(rng, difficulty, lo, minor, n_minor):
    if difficulty == "easy":
        return lo + rng.randint(1, n_minor - 1) * minor
    if difficulty == "medium":
        return lo + rng.randint(1, n_minor * 10 - 1) * minor / 10
    return lo + (rng.randint(0, n_minor - 1) + rng.choice([0.3, 0.4, 0.6, 0.7])) * minor


def _render(lo, hi, step, mpm, value, unit, title, sparse):
    img = Image.new("RGB", (GAUGE, GAUGE), "white")
    d = ImageDraw.Draw(img)
    cx, cy = G_C
    d.ellipse([cx - G_R, cy - G_R, cx + G_R, cy + G_R], fill=FACE, outline=BLACK, width=5)
    zr = G_R * 0.91
    a0 = value_to_angle(lo + 0.85 * (hi - lo), lo, hi)
    d.arc([cx - zr, cy - zr, cx + zr, cy + zr], a0 - 90, START + SWEEP - 90, fill=ZONE, width=9)
    n_major = round((hi - lo) / step)
    n_minor = n_major * mpm
    for i in range(n_minor + 1):
        ang = START + SWEEP * i / n_minor
        major = i % mpm == 0
        d.line([_pt(G_R * (0.79 if major else 0.86), ang), _pt(G_R * 0.95, ang)], fill=BLACK, width=3 if major else 1)
    for j in range(n_major + 1):
        if sparse and j % 2 and j != n_major:
            continue
        ang = START + SWEEP * j / n_major
        d.text(_pt(G_R * 0.66, ang), f"{lo + j * step:g}", fill=TEXT, font=font(17), anchor="mm")
    d.text((cx, cy + G_R * 0.38), unit, fill=TEXT, font=font(20), anchor="mm")
    d.text((cx, cy + G_R * 0.62), title, fill=TEXT, font=font(15), anchor="mm")
    draw_needle(img, value_to_angle(value, lo, hi))
    return img


@register("gauge", "Industrial analog gauge (pressure or temperature): read the needle value.", _verify_gauge)
def gen_gauge(rng, difficulty, overrides=None):
    overrides = overrides or {}
    kind = rng.choice(list(KINDS))
    unit, title = KINDS[kind]
    mpm = {"easy": 2, "medium": 5, "hard": rng.choice([4, 5])}[difficulty]
    if "minor_per_major" in overrides:
        mpm = int(overrides["minor_per_major"])
    lo, hi, step, n_major = _scale(rng, difficulty, kind)
    minor = step / mpm
    value = round(_value(rng, difficulty, lo, minor, n_major * mpm), 4)
    img = _render(lo, hi, step, mpm, value, unit, title, sparse=difficulty == "hard")
    q, variants = _phrase(rng, ["What value does the gauge read?",
                                "What is the current reading on this {kind} gauge?",
                                "Read the value the needle points to on this dial."], kind=kind)
    return dict(
        image=img,
        question=q,
        answer=f"{value:g}", answer_type="float", choices=None,
        tolerance=round(minor * TOL_FRAC[difficulty], 4),
        params=dict(kind=kind, unit=unit, min=lo, max=hi, major_step=step, minor_per_major=mpm,
                    minor_step=round(minor, 4), value=value, sweep_deg=SWEEP, start_deg=START, paraphrases=variants),
    )
