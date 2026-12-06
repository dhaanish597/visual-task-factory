"""Breaking-point sweeps: hold everything fixed except the parameter that drives difficulty, and find where
accuracy drops toward chance."""
from __future__ import annotations

from .models import RandomBaseline
from .pipeline import build_task, evaluate

# family -> (override key, difficulty used for the other settings, default values ordered easy -> hard).
# The breaking point is the first value in the given order, so pass values from easiest to hardest.
SWEEPABLE = {
    "shape_count": ("n_objects", "medium", [4, 8, 12, 16, 24, 32]),
    "bar_max": ("gap_pct", "medium", [30, 20, 12, 8, 5, 3, 2, 1]),
    "spatial": ("separation_px", "medium", [150, 80, 40, 25, 15, 8]),
    "gauge": ("minor_per_major", "medium", [2, 4, 5, 10]),
    "clock": ("numerals", "medium", [1, 0]),
}


def parse_values(raw: str) -> list[float]:
    out = []
    for v in raw.split(","):
        v = v.strip()
        if v:
            out.append(int(v) if v.lstrip("-").isdigit() else float(v))
    return out


def _tasks_at(family, param, difficulty, value, n, seed, offset=0):
    tasks, failed = [], 0
    for i in range(offset, offset + n):
        try:
            tasks.append(build_task(family, difficulty, i, seed, overrides={param: value}, salt=f"|{param}={value}"))
        except RuntimeError:
            failed += 1  # the parameter value could not be rendered unambiguously
    return tasks, failed


def _acc(results):
    valid = [r for r in results if r["error"] is None]
    return round(sum(r["correct"] for r in valid) / len(valid), 3) if valid else None


def breaking_point(points: list[dict], chance: float | None) -> dict | None:
    """First value (in sweep order) where accuracy falls below the midpoint between best accuracy and chance."""
    scored = [p for p in points if p["accuracy"] is not None]
    if not scored or chance is None:
        return None
    best = max(p["accuracy"] for p in scored)
    if best <= chance:
        return {"value": None, "best": best, "chance": chance, "threshold": None,
                "note": "the model never beat chance in this range"}
    threshold = round((best + chance) / 2, 3)
    for p in scored:
        if p["accuracy"] < threshold:
            return {"value": p["value"], "accuracy": p["accuracy"], "threshold": threshold, "best": best,
                    "chance": chance}
    return {"value": None, "threshold": threshold, "best": best, "chance": chance,
            "note": "accuracy never fell below the threshold in this range"}


def _refine_values(values, bp_value):
    """Midpoints on both sides of the breaking point."""
    i = values.index(bp_value)
    out = []
    for j in (i - 1, i + 1):
        if 0 <= j < len(values):
            mid = (values[j] + bp_value) / 2
            if isinstance(bp_value, int) and isinstance(values[j], int):
                mid = round(mid)
            if mid not in values and mid not in out:
                out.append(mid)
    return out


def run_sweep(family, param, values, per_value, model, seed=7, difficulty=None, refine=0, workers=4,
              progress=None) -> dict:
    default_param, default_diff, _ = SWEEPABLE.get(family, (param, "medium", []))
    difficulty = difficulty or default_diff
    baseline = RandomBaseline(seed)
    points, all_rows = [], []

    def measure(value, n, offset=0):
        tasks, failed = _tasks_at(family, param, difficulty, value, n, seed, offset)
        rows = evaluate(tasks, model, workers) if tasks else []
        base = evaluate(tasks, baseline, 1) if tasks else []
        for r in rows:
            r["sweep_value"] = value
        all_rows.extend(rows)
        return {"value": value, "n": len(tasks), "unrenderable": failed, "accuracy": _acc(rows),
                "chance": _acc(base)}

    for k, v in enumerate(values, 1):
        points.append(measure(v, per_value))
        if progress:
            progress(k, len(values))
    chance_vals = [p["chance"] for p in points if p["chance"] is not None]
    chance = round(sum(chance_vals) / len(chance_vals), 3) if chance_vals else None
    bp = breaking_point(points, chance)
    refined = []
    if refine and bp and bp.get("value") is not None:
        for v in _refine_values(values, bp["value"]):
            refined.append(measure(v, refine, offset=10_000))
        # re-measure the breaking point itself with fresh tasks too
        refined.append(measure(bp["value"], refine, offset=20_000))
    return {"family": family, "param": param, "difficulty": difficulty, "model": model.name, "seed": seed,
            "per_value": per_value, "points": points, "chance": chance, "breaking_point": bp,
            "refined": refined, "results": all_rows}


def plot_sweep(sweep: dict, path: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pts = [p for p in sweep["points"] if p["accuracy"] is not None]
    fig, ax = plt.subplots(figsize=(6, 3.6), dpi=120)
    xs = list(range(len(pts)))
    ax.plot(xs, [p["accuracy"] for p in pts], marker="o", color="#2a6fb0", label=sweep["model"])
    if sweep["chance"] is not None:
        ax.axhline(sweep["chance"], color="#999", linestyle="--", label=f"chance ({sweep['chance']:.0%})")
    bp = sweep.get("breaking_point") or {}
    if bp.get("threshold") is not None:
        ax.axhline(bp["threshold"], color="#d0812a", linestyle=":", label="midpoint threshold")
    if bp.get("value") is not None:
        i = [p["value"] for p in pts].index(bp["value"])
        ax.axvline(i, color="#c0392b", alpha=0.4, label=f"breaking point = {bp['value']}")
    ax.set_xticks(xs, [str(p["value"]) for p in pts])
    ax.set_ylim(-0.02, 1.02)
    ax.set_xlabel(sweep["param"])
    ax.set_ylabel("accuracy")
    ax.set_title(f"{sweep['family']}: accuracy vs {sweep['param']}")
    ax.legend(fontsize=7, loc="best")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
