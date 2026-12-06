"""Mutation testing of the verification gate.

Take verified tasks, break them on purpose (wrong stated answer, or an image edit that changes the true answer),
and check that the gate rejects every mutant. A mutant the gate accepts is a survivor and is reported as such.
An identity "mutation" is included as a control: the gate should accept it, so it is reported separately.
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import replace

from PIL import Image, ImageDraw

from . import gauge as g
from .core import DIFFICULTIES, REGISTRY, Task
from .families import CLK_C, CLK_R, HOUR_C, MIN_C, PLOT_H, X0, X1, Y0, Y1, BLACK, _mask
from .pipeline import build_task, gate_check

# ----------------------------------------------------------------------------- answer mutations (all families)


def swap_answer(t: Task) -> Task | None:
    a = t.answer
    if t.answer_type == "label":
        new = next(c for c in t.choices if c != a)
    elif t.answer_type == "int":
        new = str(int(a) + 1)
    elif t.answer_type == "float":
        new = f"{float(a) + max(3 * t.tolerance, 1e-3):g}"
    elif t.answer_type == "yesno":
        new = "no" if a == "yes" else "yes"
    else:
        h, m = map(int, a.split(":"))
        total = (h % 12) * 60 + m + 10
        new = f"{(total // 60) % 12 or 12}:{total % 60:02d}"
    return replace(t, answer=new)


# ----------------------------------------------------------------------------- image mutations (one per family)


def _bar_box(t: Task, k: int):
    n = len(t.params["values"])
    slot = (X1 - X0) / n
    xl, xr = round(X0 + k * slot + slot * 0.2), round(X0 + k * slot + slot * 0.8)
    h = round(t.params["values"][k] / t.params["ymax"] * PLOT_H)
    return xl, xr, h


def shorten_tallest_bar(t: Task) -> Task | None:
    vals = t.params["values"]
    order = sorted(range(len(vals)), key=lambda i: -vals[i])
    xl, xr, h = _bar_box(t, order[0])
    _, _, h2 = _bar_box(t, order[1])
    new_h = max(1, h2 - 8)  # repaint it clearly shorter than the runner-up
    img = t.image.copy()
    ImageDraw.Draw(img).rectangle([xl, Y0 - 10, xr, Y1 - 1 - new_h], fill="white")
    return replace(t, image=img)


def shorten_target_bar(t: Task) -> Task | None:
    k = t.params["labels"].index(t.params["target"])
    xl, xr, h = _bar_box(t, k)
    cut = max(round(h * 0.25), 10)
    if cut >= h:
        return None
    img = t.image.copy()
    ImageDraw.Draw(img).rectangle([xl, Y0 - 10, xr, Y1 - 1 - (h - cut)], fill="white")
    return replace(t, image=img)


def delete_peak_point(t: Task) -> Task | None:
    vals = t.params["values"]
    n = len(vals)
    peak = max(range(n), key=lambda i: vals[i])
    x = round(X0 + (peak + 0.5) * (X1 - X0) / n)
    img = t.image.copy()
    arr = img.load()
    m = _mask(img, tuple(t.params["color"]))
    for yy in range(Y0 - 10, Y1):
        for xx in range(x - 7, x + 8):
            if m[yy, xx]:
                arr[xx, yy] = (255, 255, 255)
    return replace(t, image=img)


def recolour_largest_slice(t: Task) -> Task | None:
    shares = t.params["shares"]
    k = max(range(len(shares)), key=lambda i: shares[i])
    color = tuple(t.params["colors"][k])
    img = t.image.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(0, 420):  # the pie only; the legend swatch keeps its colour
            if px[x, y] == color:
                px[x, y] = (200, 200, 200)
    return replace(t, image=img)


def delete_one_target(t: Task) -> Task | None:
    p = t.params
    targets = [o for o in p["objects"] if o["color"] == p["target_color"] and o["shape"] == p["target_shape"]]
    if not targets:
        return None
    o = targets[0]
    img = t.image.copy()
    bg = img.getpixel((0, 0))
    ImageDraw.Draw(img).rectangle([o["x"] - 1, o["y"] - 1, o["x"] + o["s"] + 1, o["y"] + o["s"] + 1], fill=bg)
    return replace(t, image=img)


def mirror_scene(t: Task) -> Task | None:
    horizontal = t.params["relation"] in ("left of", "right of")
    method = Image.Transpose.FLIP_LEFT_RIGHT if horizontal else Image.Transpose.FLIP_TOP_BOTTOM
    return replace(t, image=t.image.transpose(method))


def move_minute_hand(t: Task) -> Task | None:
    hour, minute = t.params["hour"], t.params["minute"]
    new_min = (minute + 7) % 60
    img = t.image.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if px[x, y] == MIN_C:
                px[x, y] = (252, 250, 244)
    d = ImageDraw.Draw(img)
    cx, cy = CLK_C
    hard = t.difficulty == "hard"
    mlen, hlen = CLK_R * (0.72 if hard else 0.82), CLK_R * (0.58 if hard else 0.50)
    ma, ha = math.radians(new_min * 6), math.radians((hour % 12) * 30 + minute * 0.5)
    d.line([(cx, cy), (cx + mlen * math.sin(ma), cy - mlen * math.cos(ma))], fill=MIN_C, width=5)
    d.line([(cx, cy), (cx + hlen * math.sin(ha), cy - hlen * math.cos(ha))], fill=HOUR_C, width=10)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=BLACK)
    return replace(t, image=img)


def move_needle(t: Task) -> Task | None:
    p = t.params
    shift = 3 * p["minor_step"]
    new = p["value"] + shift if p["value"] + shift <= p["max"] else p["value"] - shift
    img = t.image.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if px[x, y] == g.NEEDLE:
                px[x, y] = g.FACE
    g.draw_needle(img, g.value_to_angle(new, p["min"], p["max"]))
    return replace(t, image=img)


IMAGE_MUTATIONS = {
    "bar_max": ("repaint tallest bar shorter than runner-up", shorten_tallest_bar),
    "bar_value": ("cut target bar by 25% (at least 10 px)", shorten_target_bar),
    "line_peak": ("delete the peak point", delete_peak_point),
    "pie_largest": ("recolour the largest slice grey", recolour_largest_slice),
    "shape_count": ("delete one target shape", delete_one_target),
    "spatial": ("mirror the scene along the asked axis", mirror_scene),
    "clock": ("move the minute hand by 7 minutes", move_minute_hand),
    "gauge": ("move the needle by 3 minor ticks", move_needle),
}


def run_mutation(per_cell: int = 5, seed: int = 7, families: list[str] | None = None) -> dict:
    families = families or list(REGISTRY)
    stats = defaultdict(lambda: defaultdict(lambda: {"applied": 0, "killed": 0, "killed_unreadable": 0, "not_applicable": 0}))
    survivors, control = [], {"applied": 0, "accepted": 0}
    for fam in families:
        for diff in DIFFICULTIES:
            for i in range(per_cell):
                t = build_task(fam, diff, i, seed)
                ok, _, _ = gate_check(t)
                control["applied"] += 1
                control["accepted"] += ok
                img_name, img_fn = IMAGE_MUTATIONS[fam]
                for name, fn in (("swap stated answer", swap_answer), (img_name, img_fn)):
                    row = stats[fam][name]
                    m = fn(t)
                    if m is None:
                        row["not_applicable"] += 1
                        continue
                    row["applied"] += 1
                    ok, derived, details = gate_check(m)
                    if ok:
                        survivors.append({"task_id": t.task_id, "mutation": name, "stated_answer": m.answer,
                                          "verifier_answer": derived})
                    else:
                        row["killed"] += 1
                        row["killed_unreadable"] += derived is None
    per_family = {}
    for fam, rows in stats.items():
        applied = sum(r["applied"] for r in rows.values())
        killed = sum(r["killed"] for r in rows.values())
        per_family[fam] = {"applied": applied, "killed": killed, "kill_rate": round(killed / applied, 4) if applied else None,
                           "by_mutation": {k: dict(v) for k, v in rows.items()}}
    applied = sum(r["applied"] for r in per_family.values())
    killed = sum(r["killed"] for r in per_family.values())
    return {"seed": seed, "per_cell": per_cell, "overall": {"applied": applied, "killed": killed,
            "kill_rate": round(killed / applied, 4) if applied else None},
            "control_identity": control, "per_family": per_family, "survivors": survivors}


def report_markdown(r: dict) -> str:
    lines = [
        "# Mutation report: verification gate",
        "",
        f"Generated by `python -m vtf mutation --per-cell {r['per_cell']} --seed {r['seed']}`.",
        "",
        "Each verified task is broken on purpose in two ways: the stated answer is swapped for a wrong one, and the "
        "image is edited so the true answer changes. The gate (pixel verifier plus answer comparison) must reject "
        "every mutant. An unmodified copy of each task is run as a control and should be accepted.",
        "",
        f"**Overall kill rate: {r['overall']['killed']}/{r['overall']['applied']} "
        f"({r['overall']['kill_rate']:.1%})**. Control: {r['control_identity']['accepted']}/"
        f"{r['control_identity']['applied']} unmodified tasks accepted.",
        "",
        "`killed (unreadable)` counts mutants the verifier refused to read at all (for example a missing line point); "
        "the rest were killed because the verifier read a different answer from the pixels.",
        "",
        "| family | mutation | applied | killed | killed (unreadable) | not applicable |",
        "|---|---|---|---|---|---|",
    ]
    for fam, row in r["per_family"].items():
        for name, s in row["by_mutation"].items():
            lines.append(f"| {fam} | {name} | {s['applied']} | {s['killed']} | {s['killed_unreadable']} | {s['not_applicable']} |")
    lines += ["", "| family | kill rate |", "|---|---|"]
    lines += [f"| {fam} | {row['killed']}/{row['applied']} ({row['kill_rate']:.1%}) |" for fam, row in r["per_family"].items()]
    lines += ["", "## Surviving mutants", ""]
    if r["survivors"]:
        lines += ["| task | mutation | stated answer | verifier answer |", "|---|---|---|---|"]
        lines += [f"| {s['task_id']} | {s['mutation']} | {s['stated_answer']} | {s['verifier_answer']} |" for s in r["survivors"]]
    else:
        lines.append("None. Every mutant was rejected.")
    lines += ["", "`delete one target shape` is not applicable when the true count is 0 (absent-target tasks).", ""]
    return "\n".join(lines)
