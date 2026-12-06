"""Task families. Each family has a seeded generator and an independent pixel-level verifier.

Generators know the ground truth because they choose the data. Verifiers never read the
answer: they re-measure the rendered pixels (bar heights, pixel areas, connected components,
hand angles) and derive an answer of their own. A task is admitted only if both agree.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from .core import register


class RejectSample(Exception):
    """Raised when a random draw would produce an ambiguous task; the pipeline redraws."""


def _phrase(rng, templates, **kw):
    """Pick one paraphrase by seed. Called last in each generator so earlier draws (and images) are unaffected."""
    variants = [t.format(**kw) for t in templates]
    return variants[rng.randrange(len(variants))], variants


def font(size: int):
    return ImageFont.load_default(size=size)


BLACK = (0, 0, 0)
GRID = (221, 221, 221)
TEXT = (30, 30, 30)

CHART_COLORS = {
    "steel": (70, 110, 170),
    "coral": (226, 96, 76),
    "teal": (32, 150, 140),
    "plum": (140, 80, 160),
    "amber": (230, 160, 30),
    "olive": (120, 140, 50),
    "rose": (210, 90, 140),
    "slate": (90, 100, 120),
}

CATEGORY_POOLS = [
    ["Apples", "Bananas", "Cherries", "Dates", "Figs", "Grapes", "Kiwis", "Lemons", "Mangoes", "Pears"],
    ["Delhi", "Mumbai", "Chennai", "Kolkata", "Pune", "Jaipur", "Surat", "Indore", "Kochi", "Patna"],
    ["Alpha", "Bravo", "Delta", "Echo", "Kilo", "Lima", "Omega", "Sigma", "Tango", "Zulu"],
    ["Laptops", "Phones", "Tablets", "Cameras", "Drones", "Watches", "Speakers", "Monitors", "Routers", "Consoles"],
]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Chart geometry (shared by renderer and verifier as axis calibration, never the answer).
W, H = 640, 420
X0, X1, Y0, Y1 = 70, 620, 50, 350
PLOT_H = Y1 - Y0


def _nice_axis(vmax: float) -> tuple[int, int]:
    for step in (5, 10, 20, 25, 50, 100, 200, 250, 500):
        if vmax / step <= 8:
            return int(math.ceil(vmax / step) * step), step
    return int(math.ceil(vmax / 1000) * 1000), 1000


def _axes(d: ImageDraw.ImageDraw, ymax: int, step: int, gridlines: bool, title: str):
    for v in range(0, ymax + 1, step):
        y = round(Y1 - v / ymax * PLOT_H)
        if gridlines and v > 0:
            d.line([(X0, y), (X1, y)], fill=GRID, width=1)
        d.text((X0 - 8, y), str(v), fill=TEXT, font=font(13), anchor="rm")
    d.text((W // 2, 20), title, fill=TEXT, font=font(18), anchor="mm")


def _finish_axes(d):
    d.line([(X0, Y1), (X1, Y1)], fill=BLACK, width=2)
    d.line([(X0, Y0 - 10), (X0, Y1)], fill=BLACK, width=2)


def _mask(img: Image.Image, color) -> np.ndarray:
    arr = np.asarray(img.convert("RGB"))
    return np.all(arr == np.array(color, dtype=np.uint8), axis=-1)


# --------------------------------------------------------------------------- bar charts

def _bar_values(rng, difficulty, gap_pct=None):
    if gap_pct is not None:
        # sweep mode: the leader beats the runner-up by gap_pct percent; all other bars sit clearly lower
        n = {"easy": 4, "medium": 6, "hard": 8}[difficulty]
        top = rng.randint(150, 250)
        second = round(top * (1 - float(gap_pct) / 100))
        if second >= top or second < 20:
            raise RejectSample("gap not renderable")
        rest = [rng.randint(10, max(11, round(second * 0.92))) for _ in range(n - 2)]
        vals = rest + [top, second]
        rng.shuffle(vals)
        return vals
    n = {"easy": 4, "medium": rng.randint(5, 7), "hard": rng.randint(8, 10)}[difficulty]
    if difficulty == "easy":
        vals = rng.sample(range(2, 20), n)
        vals = [v * 5 for v in vals]
    elif difficulty == "medium":
        vals = [rng.randint(8, 95) for _ in range(n)]
    else:
        base = rng.randint(60, 140)
        vals = [rng.randint(10, base) for _ in range(n)]
        # force a near-tie at the top: the runner-up is within ~2-5% of the leader
        i, j = rng.sample(range(n), 2)
        vals[i] = base + rng.randint(4, 9)
        vals[j] = vals[i] - rng.randint(2, 4)
    return vals


def _render_bars(labels, values, color, gridlines, title):
    ymax, step = _nice_axis(max(values) * 1.08)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    _axes(d, ymax, step, gridlines, title)
    n = len(values)
    slot = (X1 - X0) / n
    for i, (lab, v) in enumerate(zip(labels, values)):
        xl = round(X0 + i * slot + slot * 0.2)
        xr = round(X0 + i * slot + slot * 0.8)
        h = round(v / ymax * PLOT_H)
        d.rectangle([xl, Y1 - h, xr, Y1 - 1], fill=color)
        d.text(((xl + xr) / 2, Y1 + 14), lab, fill=TEXT, font=font(12 if n > 7 else 13), anchor="mm")
    _finish_axes(d)
    return img, ymax, step


def _measure_bars(img, color):
    m = _mask(img, color)
    row = m[Y1 - 3]
    xs = np.flatnonzero(row)
    if xs.size == 0:
        return []
    runs, start = [], xs[0]
    for a, b in zip(xs[:-1], xs[1:]):
        if b != a + 1:
            runs.append((start, a))
            start = b
    runs.append((start, xs[-1]))
    heights = []
    for s, e in runs:
        c = (s + e) // 2
        heights.append(int(m[Y0 - 10 : Y1, c].sum()))
    return heights


def _verify_bar_max(img, p, task):
    h = _measure_bars(img, tuple(p["color"]))
    if len(h) != len(p["labels"]):
        return None, {"reason": f"found {len(h)} bars, expected {len(p['labels'])}"}
    order = sorted(range(len(h)), key=lambda i: -h[i])
    margin = h[order[0]] - h[order[1]]
    if margin < 2:
        return None, {"reason": f"top-2 bars differ by {margin}px (ambiguous)", "heights_px": h}
    return p["labels"][order[0]], {"heights_px": h, "margin_px": margin}


BAR_MAX_Q = ["Which category has the tallest bar in this chart?",
             "Which category has the highest value in this bar chart?",
             "Looking at the bars, which category is the largest?"]


@register("bar_max", "Bar chart: which category has the tallest bar (near-ties at hard).", _verify_bar_max)
def gen_bar_max(rng, difficulty, overrides=None):
    overrides = overrides or {}
    vals = _bar_values(rng, difficulty, overrides.get("gap_pct"))
    labels = rng.sample(rng.choice(CATEGORY_POOLS), len(vals))
    cname, color = rng.choice(list(CHART_COLORS.items()))
    title = rng.choice(["Quarterly sales", "Survey responses", "Units shipped", "Monthly visitors"])
    img, ymax, step = _render_bars(labels, vals, color, gridlines=difficulty != "hard", title=title)
    best = max(range(len(vals)), key=lambda i: vals[i])
    top2 = sorted(vals)[-2:]
    if top2[0] == top2[1]:
        raise RejectSample("tie")
    q, variants = _phrase(rng, BAR_MAX_Q)
    return dict(
        image=img,
        question=q,
        answer=labels[best], answer_type="label", choices=labels, tolerance=0,
        params=dict(labels=labels, values=vals, color=color, color_name=cname, ymax=ymax, step=step,
                    gap_pct=round((top2[1] - top2[0]) / top2[1] * 100, 2), paraphrases=variants),
    )


def _verify_bar_value(img, p, task):
    h = _measure_bars(img, tuple(p["color"]))
    if len(h) != len(p["labels"]):
        return None, {"reason": "bar count mismatch"}
    k = p["labels"].index(p["target"])
    est = h[k] / PLOT_H * p["ymax"]
    return round(est, 2), {"height_px": h[k], "estimate": round(est, 2)}


@register("bar_value", "Bar chart: read the value of a named bar (no gridlines at hard).", _verify_bar_value)
def gen_bar_value(rng, difficulty, overrides=None):
    vals = _bar_values(rng, difficulty)
    labels = rng.sample(rng.choice(CATEGORY_POOLS), len(vals))
    cname, color = rng.choice(list(CHART_COLORS.items()))
    img, ymax, step = _render_bars(labels, vals, color, gridlines=difficulty != "hard", title="Recorded values")
    k = rng.randrange(len(vals))
    tol = {"easy": 0.02, "medium": 0.04, "hard": 0.05}[difficulty] * ymax
    q, variants = _phrase(rng, ["What is the value of the '{lab}' bar?", "Read the value shown by the '{lab}' bar.",
                                "According to the chart, what value does '{lab}' have?"], lab=labels[k])
    return dict(
        image=img,
        question=q,
        answer=str(vals[k]), answer_type="float", choices=None, tolerance=round(tol, 2),
        params=dict(labels=labels, values=vals, color=color, ymax=ymax, step=step, target=labels[k],
                    paraphrases=variants),
    )


# --------------------------------------------------------------------------- line chart

def _verify_line_peak(img, p, task):
    m = _mask(img, tuple(p["color"]))
    n = len(p["months"])
    slot = (X1 - X0) / n
    ys = []
    for i in range(n):
        x = round(X0 + (i + 0.5) * slot)
        col = np.flatnonzero(m[:, x])
        if col.size == 0:
            return None, {"reason": f"no line pixels at point {i}"}
        ys.append(float(np.median(col)))
    order = sorted(range(n), key=lambda i: ys[i])
    margin = ys[order[1]] - ys[order[0]]
    if margin < 3:
        return None, {"reason": f"peak margin {margin}px (ambiguous)"}
    return p["months"][order[0]], {"point_y_px": ys, "margin_px": margin}


@register("line_peak", "Line chart: in which month was the value highest.", _verify_line_peak)
def gen_line_peak(rng, difficulty, overrides=None):
    n = {"easy": 6, "medium": 9, "hard": 12}[difficulty]
    start = rng.randrange(0, 12 - n + 1)
    months = MONTHS[start : start + n]
    level = rng.randint(30, 80)
    vals, v = [], level
    for _ in range(n):
        v = max(5, v + rng.randint(-15, 15))
        vals.append(v)
    peak = max(range(n), key=lambda i: vals[i])
    if difficulty == "hard":
        j = rng.choice([i for i in range(n) if i != peak])
        vals[j] = vals[peak] - rng.randint(2, 4)
    if sorted(vals)[-1] == sorted(vals)[-2]:
        raise RejectSample("tie")
    peak = max(range(n), key=lambda i: vals[i])
    ymax, step = _nice_axis(max(vals) * 1.15)
    cname, color = rng.choice(list(CHART_COLORS.items()))
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    _axes(d, ymax, step, gridlines=difficulty != "hard", title="Monthly active users (thousands)")
    slot = (X1 - X0) / n
    pts = [(round(X0 + (i + 0.5) * slot), round(Y1 - vals[i] / ymax * PLOT_H)) for i in range(n)]
    d.line(pts, fill=color, width=3)
    for x, y in pts:
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=color)
    for (x, _), mth in zip(pts, months):
        d.text((x, Y1 + 14), mth, fill=TEXT, font=font(13), anchor="mm")
    _finish_axes(d)
    q, variants = _phrase(rng, ["In which month was the value highest?", "Which month shows the peak of this line?",
                                "At which month does the line reach its highest point?"])
    return dict(
        image=img,
        question=q,
        answer=months[peak], answer_type="label", choices=months, tolerance=0,
        params=dict(months=months, values=vals, color=color, ymax=ymax, paraphrases=variants),
    )


# --------------------------------------------------------------------------- pie chart

PIE_C, PIE_R = (220, 220), 170


def _verify_pie_largest(img, p, task):
    cx, cy = PIE_C
    crop = img.crop((cx - PIE_R, cy - PIE_R, cx + PIE_R + 1, cy + PIE_R + 1))
    counts = [int(_mask(crop, tuple(c)).sum()) for c in p["colors"]]
    order = sorted(range(len(counts)), key=lambda i: -counts[i])
    total = sum(counts)
    margin = (counts[order[0]] - counts[order[1]]) / max(total, 1)
    if margin < 0.005:
        return None, {"reason": "slice areas too close", "pixel_counts": counts}
    return p["labels"][order[0]], {"pixel_counts": counts, "margin_frac": round(margin, 4)}


@register("pie_largest", "Pie chart with legend: which category has the largest share.", _verify_pie_largest)
def gen_pie_largest(rng, difficulty, overrides=None):
    n = {"easy": 3, "medium": 5, "hard": 7}[difficulty]
    labels = rng.sample(rng.choice(CATEGORY_POOLS), n)
    if difficulty == "hard":
        top = rng.randint(18, 24)
        shares = [top, top - rng.randint(1, 2)]
        rest = 100 - sum(shares)
        others = [rng.random() + 0.3 for _ in range(n - 2)]
        s = sum(others)
        others = [max(1, round(o / s * rest)) for o in others]
        if max(others) >= shares[1]:
            raise RejectSample("tail too large")
        shares += others
        rng.shuffle(shares)
    else:
        raw = [rng.random() + 0.2 for _ in range(n)]
        s = sum(raw)
        shares = [round(r / s * 100) for r in raw]
    if sorted(shares)[-1] == sorted(shares)[-2]:
        raise RejectSample("tie")
    colors = rng.sample(list(CHART_COLORS.values()), n)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    total = sum(shares)
    ang = -90.0
    cx, cy = PIE_C
    for sh, c in zip(shares, colors):
        sweep = sh / total * 360
        d.pieslice([cx - PIE_R, cy - PIE_R, cx + PIE_R, cy + PIE_R], ang, ang + sweep, fill=c)
        ang += sweep
    for i, (lab, c) in enumerate(zip(labels, colors)):
        y = 90 + i * 34
        d.rectangle([430, y, 452, y + 22], fill=c)
        d.text((462, y + 11), lab, fill=TEXT, font=font(15), anchor="lm")
    best = max(range(n), key=lambda i: shares[i])
    q, variants = _phrase(rng, ["According to the pie chart and its legend, which category has the largest share?",
                                "Using the legend, which category takes up the biggest slice of the pie?",
                                "Which category accounts for the largest portion of this pie chart?"])
    return dict(
        image=img,
        question=q,
        answer=labels[best], answer_type="label", choices=labels, tolerance=0,
        params=dict(labels=labels, shares=shares, colors=colors, paraphrases=variants),
    )


# --------------------------------------------------------------------------- shape scenes

SHAPE_COLORS = {
    "red": (215, 48, 39),
    "blue": (40, 90, 200),
    "green": (40, 160, 70),
    "yellow": (235, 200, 40),
    "orange": (244, 140, 30),
    "purple": (120, 60, 180),
}
SHAPES = ("circle", "square", "triangle")
SCENE = 512


def _scene_cfg(difficulty):
    return {
        "easy": dict(n=(5, 9), size=(44, 64), colors=["red", "blue", "green", "yellow"]),
        "medium": dict(n=(12, 18), size=(28, 50), colors=list(SHAPE_COLORS)),
        "hard": dict(n=(24, 34), size=(18, 34), colors=list(SHAPE_COLORS)),
    }[difficulty]


def _place(rng, n, size_rng):
    objs, tries = [], 0
    while len(objs) < n and tries < 4000:
        tries += 1
        s = rng.randint(*size_rng)
        x, y = rng.randint(8, SCENE - s - 8), rng.randint(8, SCENE - s - 8)
        if all(x + s + 6 < o["x"] or o["x"] + o["s"] + 6 < x or y + s + 6 < o["y"] or o["y"] + o["s"] + 6 < y for o in objs):
            objs.append(dict(x=x, y=y, s=s))
    if len(objs) < n:
        raise RejectSample("could not place shapes")
    return objs


def _draw_scene(objs, bg):
    img = Image.new("RGB", (SCENE, SCENE), bg)
    d = ImageDraw.Draw(img)
    for o in objs:
        x, y, s, c = o["x"], o["y"], o["s"], SHAPE_COLORS[o["color"]]
        if o["shape"] == "circle":
            d.ellipse([x, y, x + s, y + s], fill=c)
        elif o["shape"] == "square":
            d.rectangle([x, y, x + s, y + s], fill=c)
        else:
            d.polygon([(x + s / 2, y), (x + s, y + s), (x, y + s)], fill=c)
    return img


def _components(img, color):
    """Connected components of an exact colour, classified by fill ratio of their bounding box."""
    m = _mask(img, color)
    lab, k = ndimage.label(m)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        area = int((lab[sl] == i).sum())
        if area < 30:
            continue
        hgt, wid = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        ratio = area / (hgt * wid)
        shape = "square" if ratio > 0.93 else "circle" if ratio > 0.66 else "triangle"
        cy, cx = ndimage.center_of_mass(lab[sl] == i)
        out.append(dict(shape=shape, cx=sl[1].start + cx, cy=sl[0].start + cy, ratio=round(ratio, 3)))
    return out


def _verify_shape_count(img, p, task):
    comps = _components(img, SHAPE_COLORS[p["target_color"]])
    n = sum(1 for c in comps if c["shape"] == p["target_shape"])
    return str(n), {"components_of_color": len(comps), "counted": n}


def _scene(rng, difficulty, n_objects=None):
    cfg = _scene_cfg(difficulty)
    if n_objects is None:
        objs = _place(rng, rng.randint(*cfg["n"]), cfg["size"])
    else:
        n = int(n_objects)
        size = (44, 64) if n <= 9 else (28, 50) if n <= 18 else (18, 34)
        objs = _place(rng, n, size)
    for o in objs:
        o["color"] = rng.choice(cfg["colors"])
        o["shape"] = rng.choice(SHAPES)
    bg = (255, 255, 255) if difficulty != "hard" else (238, 236, 230)
    return objs, bg


@register("shape_count", "Scene of shapes: count objects of a given colour and shape (absent targets included).", _verify_shape_count)
def gen_shape_count(rng, difficulty, overrides=None):
    overrides = overrides or {}
    objs, bg = _scene(rng, difficulty, overrides.get("n_objects"))
    present = sorted({(o["color"], o["shape"]) for o in objs})
    cfg = _scene_cfg(difficulty)
    if rng.random() < 0.85 or len(present) == len(cfg["colors"]) * 3:
        # weight by frequency so larger counts (the harder cases) are well represented
        weights = [sum(1 for o in objs if (o["color"], o["shape"]) == k) ** 2 for k in present]
        tc, ts = rng.choices(present, weights=weights)[0]
    else:
        absent = [(c, s) for c in cfg["colors"] for s in SHAPES if (c, s) not in present]
        tc, ts = rng.choice(absent)
    n = sum(1 for o in objs if o["color"] == tc and o["shape"] == ts)
    img = _draw_scene(objs, bg)
    q, variants = _phrase(rng, ["How many {c} {s}s are in the image?", "Count the {c} {s}s in this picture. How many are there?",
                                "What is the number of {c} {s}s shown?"], c=tc, s=ts)
    return dict(
        image=img,
        question=q,
        answer=str(n), answer_type="int", choices=None, tolerance=0,
        params=dict(objects=objs, target_color=tc, target_shape=ts, n_objects=len(objs), paraphrases=variants),
    )


def _verify_spatial(img, p, task):
    a = [c for c in _components(img, SHAPE_COLORS[p["a"][0]]) if c["shape"] == p["a"][1]]
    b = [c for c in _components(img, SHAPE_COLORS[p["b"][0]]) if c["shape"] == p["b"][1]]
    if len(a) != 1 or len(b) != 1:
        return None, {"reason": f"referents not unique (a={len(a)}, b={len(b)})"}
    a, b = a[0], b[0]
    rel = p["relation"]
    truth = {"left of": a["cx"] < b["cx"], "right of": a["cx"] > b["cx"],
             "above": a["cy"] < b["cy"], "below": a["cy"] > b["cy"]}[rel]
    return ("yes" if truth else "no"), {"a_centroid": (round(a["cx"]), round(a["cy"])), "b_centroid": (round(b["cx"]), round(b["cy"]))}


@register("spatial", "Scene of shapes: is object A left of / right of / above / below object B.", _verify_spatial)
def gen_spatial(rng, difficulty, overrides=None):
    overrides = overrides or {}
    objs, bg = _scene(rng, difficulty)
    combos = {}
    for o in objs:
        combos.setdefault((o["color"], o["shape"]), []).append(o)
    unique = [k for k, v in combos.items() if len(v) == 1]
    if len(unique) < 2:
        raise RejectSample("not enough unique referents")
    lo, hi = {"easy": (120, 999), "medium": (40, 999), "hard": (10, 45)}[difficulty]
    if "separation_px" in overrides:
        v = float(overrides["separation_px"])
        lo, hi = v * 0.85, v * 1.15 + 2
    rel = rng.choice(["left of", "right of", "above", "below"])
    axis = "x" if rel in ("left of", "right of") else "y"
    pairs = []
    for i, ka in enumerate(unique):
        for kb in unique[i + 1 :]:
            oa, ob = combos[ka][0], combos[kb][0]
            ca = oa[axis] + oa["s"] / 2
            cb = ob[axis] + ob["s"] / 2
            if lo <= abs(ca - cb) <= hi:
                pairs.append((ka, kb))
    if not pairs:
        raise RejectSample("no pair in separation band")
    ka, kb = rng.choice(pairs)
    if rng.random() < 0.5:
        ka, kb = kb, ka
    oa, ob = combos[ka][0], combos[kb][0]
    ca, cb = oa[axis] + oa["s"] / 2, ob[axis] + ob["s"] / 2
    truth = {"left of": ca < cb, "right of": ca > cb, "above": ca < cb, "below": ca > cb}[rel]
    img = _draw_scene(objs, bg)
    q, variants = _phrase(rng, ["Is the {a} {rel} the {b}?", "Looking at the image, is the {a} positioned {rel} the {b}?",
                                "Answer yes or no: is the {a} {rel} the {b}?"],
                          a=f"{ka[0]} {ka[1]}", b=f"{kb[0]} {kb[1]}", rel=rel)
    return dict(
        image=img,
        question=q,
        answer="yes" if truth else "no", answer_type="yesno", choices=["yes", "no"], tolerance=0,
        params=dict(objects=objs, a=list(ka), b=list(kb), relation=rel, separation_px=round(abs(ca - cb), 1),
                    paraphrases=variants),
    )


# --------------------------------------------------------------------------- analog clock

CLK, CLK_C, CLK_R = 420, (210, 210), 180
HOUR_C, MIN_C = (10, 10, 10), (45, 45, 45)


def _hand_angle(img, color, radius):
    arr = np.asarray(img.convert("RGB"))
    cx, cy = CLK_C
    hits = []
    for a10 in range(0, 3600, 5):
        a = math.radians(a10 / 10)
        x, y = round(cx + radius * math.sin(a)), round(cy - radius * math.cos(a))
        if tuple(arr[y, x]) == color:
            hits.append(a)
    if not hits:
        return None
    s, c = sum(math.sin(h) for h in hits), sum(math.cos(h) for h in hits)
    return math.degrees(math.atan2(s, c)) % 360


def _verify_clock(img, p, task):
    ma = _hand_angle(img, MIN_C, CLK_R * 0.70)
    ha = _hand_angle(img, HOUR_C, CLK_R * 0.33)
    if ma is None or ha is None:
        return None, {"reason": "hand not found"}
    minute = round(ma / 6) % 60
    hour = round((ha - minute * 0.5) / 30) % 12
    hour = 12 if hour == 0 else hour
    return f"{hour}:{minute:02d}", {"minute_angle": round(ma, 1), "hour_angle": round(ha, 1)}


@register("clock", "Analog clock: read the time (no numerals at hard).", _verify_clock)
def gen_clock(rng, difficulty, overrides=None):
    overrides = overrides or {}
    numerals = bool(int(overrides["numerals"])) if "numerals" in overrides else difficulty != "hard"
    hour = rng.randint(1, 12)
    minute = rng.randrange(0, 60, 5) if difficulty == "easy" else rng.randrange(60)
    img = Image.new("RGB", (CLK, CLK), "white")
    d = ImageDraw.Draw(img)
    cx, cy = CLK_C
    d.ellipse([cx - CLK_R, cy - CLK_R, cx + CLK_R, cy + CLK_R], outline=BLACK, width=5, fill=(252, 250, 244))
    for t in range(60):
        if difficulty == "easy" and t % 5:
            continue
        a = math.radians(t * 6)
        r0 = CLK_R * (0.86 if t % 5 == 0 else 0.92)
        d.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + CLK_R * 0.97 * math.sin(a), cy - CLK_R * 0.97 * math.cos(a))],
               fill=BLACK, width=4 if t % 5 == 0 else 1)
    if numerals:
        for h in range(1, 13):
            a = math.radians(h * 30)
            d.text((cx + CLK_R * 0.74 * math.sin(a), cy - CLK_R * 0.74 * math.cos(a)), str(h), fill=BLACK, font=font(24), anchor="mm")
    ma = math.radians(minute * 6)
    ha = math.radians((hour % 12) * 30 + minute * 0.5)
    mlen = CLK_R * (0.82 if difficulty != "hard" else 0.72)
    hlen = CLK_R * (0.50 if difficulty != "hard" else 0.58)
    d.line([(cx, cy), (cx + mlen * math.sin(ma), cy - mlen * math.cos(ma))], fill=MIN_C, width=5)
    d.line([(cx, cy), (cx + hlen * math.sin(ha), cy - hlen * math.cos(ha))], fill=HOUR_C, width=10)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=BLACK)
    tol = {"easy": 0, "medium": 1, "hard": 2}[difficulty]
    q, variants = _phrase(rng, ["What time does this analog clock show?", "Read the time on this clock.",
                                "What time is displayed on the clock face?"])
    return dict(
        image=img,
        question=q,
        answer=f"{hour}:{minute:02d}", answer_type="time", choices=None, tolerance=tol,
        params=dict(hour=hour, minute=minute, numerals=int(numerals), paraphrases=variants),
    )


from . import gauge  # noqa: E402,F401  (registers the gauge family after the shared helpers exist)
