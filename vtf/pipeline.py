"""Generation with a verification gate, variation/determinism metrics, export, and evaluation."""
from __future__ import annotations

import io
import json
import math
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from . import families  # noqa: F401  (registers families)
from .core import DIFFICULTIES, REGISTRY, Task, make_rng, task_seed
from .families import RejectSample
from .scoring import correct, parse

MAX_ATTEMPTS = 25


def _gate_tolerance(answer_type: str, tolerance: float) -> float:
    if answer_type == "float":
        return tolerance / 2  # the rendered pixels must be at least twice as precise as we ask the model to be
    if answer_type == "time":
        return 1
    return 0


def gate_check(t: Task) -> tuple[bool, object, dict]:
    """The verification gate: the family's pixel verifier must reproduce the stated answer."""
    derived, details = REGISTRY[t.family].verify(t.image, t.params, t)
    ok = derived is not None and correct(
        parse(str(derived), t.answer_type, t.choices), t.answer, t.answer_type, _gate_tolerance(t.answer_type, t.tolerance)
    )
    return ok, derived, details


def build_task(family: str, difficulty: str, index: int, master_seed: int, stats: dict | None = None,
               seen: set | None = None, overrides: dict | None = None, salt: str = "") -> Task:
    """Build one verified task. `overrides` pins the difficulty-driving parameter (used by sweeps); `salt`
    separates the seed stream of a sweep point from the main dataset without changing default seeds."""
    fam = REGISTRY[family]
    for attempt in range(MAX_ATTEMPTS):
        seed = task_seed(master_seed, family, difficulty + salt, index, attempt)
        rng = make_rng(seed)
        try:
            spec = fam.generate(rng, difficulty, overrides or {})
        except RejectSample as e:
            if stats is not None:
                stats["rejected_at_generation"][f"{family}: {e}"] += 1
            continue
        t = Task(task_id=f"{family}-{difficulty}{salt}-{index:04d}", family=family, difficulty=difficulty, seed=seed, **spec)
        ok, derived, details = gate_check(t)
        if ok and seen is not None:
            h = t.image_hash()
            if h in seen:
                if stats is not None:
                    stats["rejected_as_duplicate"][family] += 1
                continue
            seen.add(h)
        if ok:
            t.verified = True
            t.verification = {"verifier_answer": derived, "attempt": attempt, **details}
            return t
        if stats is not None:
            stats["rejected_by_verifier"][f"{family}: {details.get('reason', f'verifier said {derived!r}, generator said {t.answer!r}')}"] += 1
    raise RuntimeError(f"could not build a verified {family}/{difficulty} task #{index}")


def generate(per_cell: int, families_: list[str] | None = None, difficulties: list[str] | None = None,
             master_seed: int = 7) -> tuple[list[Task], dict]:
    families_ = families_ or list(REGISTRY)
    difficulties = difficulties or list(DIFFICULTIES)
    stats = {"rejected_at_generation": Counter(), "rejected_by_verifier": Counter(), "rejected_as_duplicate": Counter()}
    seen: set = set()
    tasks = [build_task(f, d, i, master_seed, stats, seen) for f in families_ for d in difficulties for i in range(per_cell)]
    return tasks, stats


def _entropy(counter: Counter) -> float:
    n = sum(counter.values())
    return -sum(c / n * math.log2(c / n) for c in counter.values()) if n else 0.0


def variation_report(tasks: list[Task], master_seed: int) -> dict:
    hashes = [t.image_hash() for t in tasks]
    by_fam = defaultdict(list)
    for t in tasks:
        by_fam[t.family].append(t)
    fam_rows = {}
    for f, ts in by_fam.items():
        answers = Counter(t.answer for t in ts)
        fam_rows[f] = {
            "tasks": len(ts),
            "unique_images": len({t.image_hash() for t in ts}),
            "unique_questions": len({t.question for t in ts}),
            "distinct_answers": len(answers),
            "answer_entropy_bits": round(_entropy(answers), 2),
            "most_common_answer_share": round(answers.most_common(1)[0][1] / len(ts), 2),
        }
    # Determinism: rebuild the whole dataset from scratch with the same seed and compare every image hash.
    fams = list(dict.fromkeys(t.family for t in tasks))
    diffs = list(dict.fromkeys(t.difficulty for t in tasks))
    per_cell = len(tasks) // (len(fams) * len(diffs)) if tasks else 0
    rebuilt, _ = generate(per_cell, fams, diffs, master_seed)
    same = sum(a.image_hash() == b.image_hash() for a, b in zip(tasks, rebuilt))
    sample = tasks
    return {
        "total_tasks": len(tasks),
        "unique_image_rate": round(len(set(hashes)) / len(hashes), 4) if hashes else 0,
        "verified_rate": round(sum(t.verified for t in tasks) / len(tasks), 4) if tasks else 0,
        "determinism": f"{same}/{len(sample)} tasks byte-identical on rebuild",
        "per_family": fam_rows,
    }


def export_zip(tasks: list[Task], extra: dict | None = None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("tasks.jsonl", "\n".join(json.dumps(t.to_record()) for t in tasks))
        for t in tasks:
            z.writestr(f"images/{t.task_id}.png", t.png_bytes())
        for name, obj in (extra or {}).items():
            z.writestr(name, json.dumps(obj, indent=2, default=str))
    return buf.getvalue()


# --------------------------------------------------------------------------- evaluation

def evaluate(tasks: list[Task], model, workers: int = 4, progress=None) -> list[dict]:
    def one(t: Task):
        t0 = time.time()
        try:
            raw = model.ask(t.png_bytes(), t.prompt(), task=t) if getattr(model, "wants_task", False) else model.ask(t.png_bytes(), t.prompt())
            err = None
        except Exception as e:  # noqa: BLE001 - recorded per task, never aborts the run
            raw, err = None, f"{type(e).__name__}: {e}"[:300]
        p = parse(raw, t.answer_type, t.choices)
        return {
            "task_id": t.task_id, "family": t.family, "difficulty": t.difficulty, "question": t.question,
            "answer": t.answer, "raw_response": raw, "parsed": p,
            "correct": correct(p, t.answer, t.answer_type, t.tolerance),
            "parse_failed": raw is not None and p is None, "error": err,
            "latency_s": round(time.time() - t0, 2),
        }

    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i, r in enumerate(ex.map(one, tasks), 1):
            results.append(r)
            if progress:
                progress(i, len(tasks))
    return results


def summarize(results: list[dict]) -> dict:
    def acc(rows):
        valid = [r for r in rows if r["error"] is None]
        return {"n": len(rows), "errors": len(rows) - len(valid),
                "accuracy": round(sum(r["correct"] for r in valid) / len(valid), 3) if valid else None,
                "parse_failures": sum(r["parse_failed"] for r in valid)}

    by_fd = defaultdict(list)
    by_f = defaultdict(list)
    by_d = defaultdict(list)
    for r in results:
        by_fd[(r["family"], r["difficulty"])].append(r)
        by_f[r["family"]].append(r)
        by_d[r["difficulty"]].append(r)
    return {
        "overall": acc(results),
        "by_family": {f: acc(v) for f, v in by_f.items()},
        "by_difficulty": {d: acc(v) for d, v in by_d.items()},
        "matrix": {f"{f}|{d}": acc(v) for (f, d), v in by_fd.items()},
    }
