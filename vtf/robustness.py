"""Consistency checks: the same verified task asked with different wording, and shown through answer-preserving
photometric distortions. A reliable model gives the same answer every time."""
from __future__ import annotations

import io
from collections import defaultdict
from dataclasses import replace

from PIL import Image, ImageFilter

from .core import Task
from .pipeline import evaluate


def _jpeg(img: Image.Image) -> Image.Image:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=35)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def _downscale(img: Image.Image) -> Image.Image:
    w, h = img.size
    small = img.resize((round(w * 0.6), round(h * 0.6)), Image.Resampling.BILINEAR)
    return small.resize((w, h), Image.Resampling.BILINEAR)


def _blur(img: Image.Image) -> Image.Image:
    return img.filter(ImageFilter.GaussianBlur(radius=0.8))


DISTORTIONS = {"jpeg_q35": _jpeg, "downscale_60pct": _downscale, "gaussian_blur_0.8": _blur}


def distort(task: Task, kind: str) -> Task:
    """Photometric variant of a verified task. The answer was verified on the clean render; the distortion does not
    move, add or remove any mark, so the verified answer still holds."""
    if not task.verified:
        raise ValueError("distortions are only applied on top of a verified clean render")
    return replace(task, task_id=f"{task.task_id}~{kind}", image=DISTORTIONS[kind](task.image),
                   verification={**task.verification, "answer_verified_on": "clean render",
                                 "distortion": kind, "photometric_only": True})


def paraphrases(task: Task) -> list[Task]:
    out = []
    for k, q in enumerate(task.params.get("paraphrases", [])):
        if q != task.question:
            out.append(replace(task, task_id=f"{task.task_id}~para{k}", question=q))
    return out


def variants(task: Task) -> list[tuple[str, Task]]:
    rows = [("original", task)]
    rows += [(f"paraphrase:{t.task_id.rsplit('~', 1)[1]}", t) for t in paraphrases(task)]
    rows += [(f"distortion:{k}", distort(task, k)) for k in DISTORTIONS]
    return rows


def _same(a, b, answer_type: str, tolerance: float) -> bool:
    if a is None or b is None:
        return a is b
    if answer_type in ("int", "float"):
        return abs(float(a) - float(b)) <= tolerance + 1e-9
    return str(a).lower() == str(b).lower()


def run_consistency(tasks: list[Task], model, workers: int = 4, progress=None) -> dict:
    items = [(t, name, v) for t in tasks for name, v in variants(t)]
    results = evaluate([v for _, _, v in items], model, workers, progress)
    by_task = defaultdict(list)
    for (t, name, _), r in zip(items, results):
        r["variant"] = name
        r["base_task_id"] = t.task_id
        by_task[t.task_id].append((t, r))
    fam = defaultdict(lambda: {"tasks": 0, "orig_ok": 0, "orig_n": 0, "var_ok": 0, "var_n": 0, "flips": 0,
                               "by_variant": defaultdict(lambda: [0, 0])})
    for rows in by_task.values():
        t = rows[0][0]
        valid = [r for _, r in rows if r["error"] is None]
        if not valid:
            continue
        f = fam[t.family]
        f["tasks"] += 1
        for r in valid:
            key = "orig" if r["variant"] == "original" else "var"
            f[f"{key}_ok"] += r["correct"]
            f[f"{key}_n"] += 1
            bv = f["by_variant"][r["variant"].split(":")[0] if r["variant"].startswith("paraphrase") else r["variant"]]
            bv[0] += r["correct"]
            bv[1] += 1
        first = valid[0]["parsed"]
        if any(not _same(first, r["parsed"], t.answer_type, t.tolerance) for r in valid[1:]):
            f["flips"] += 1

    def ratio(a, b):
        return round(a / b, 3) if b else None

    per_family = {
        name: {"tasks": f["tasks"], "accuracy_original": ratio(f["orig_ok"], f["orig_n"]),
               "accuracy_variants": ratio(f["var_ok"], f["var_n"]), "flip_rate": ratio(f["flips"], f["tasks"]),
               "accuracy_by_variant": {k: ratio(*v) for k, v in f["by_variant"].items()}}
        for name, f in fam.items()
    }
    tot = {k: sum(f[k] for f in fam.values()) for k in ("tasks", "orig_ok", "orig_n", "var_ok", "var_n", "flips")}
    overall = {"tasks": tot["tasks"], "accuracy_original": ratio(tot["orig_ok"], tot["orig_n"]),
               "accuracy_variants": ratio(tot["var_ok"], tot["var_n"]), "flip_rate": ratio(tot["flips"], tot["tasks"])}
    return {"model": model.name, "overall": overall, "per_family": per_family,
            "flip_definition": "a task flips when any variant's parsed answer differs from another's "
                               "(numeric answers: by more than the task's scoring tolerance)",
            "results": results}
