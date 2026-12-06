"""Write docs/FINDINGS.md from the result files in results/. Every number in the output is read from a file;
nothing is typed in by hand. With no model results present, it writes a template that says how to produce them."""
from __future__ import annotations

import glob
import json
import os

RUN_ALL = "GEMINI_API_KEY=... bash scripts/run_findings.sh"


def _load(path):
    with open(path) as f:
        return json.load(f)


def _pct(x):
    return "n/a" if x is None else f"{x:.1%}"


def _evals(results_dir):
    out = []
    for f in sorted(glob.glob(os.path.join(results_dir, "*.json"))):
        name = os.path.basename(f)
        if name.startswith(("sweep_", "consistency_")):
            continue
        d = _load(f)
        if "summary" in d:
            out.append((f, d))
    return out


def _eval_section(evals, baseline):
    models = [(f, d) for f, d in evals if not d["model"].startswith("baseline")]
    lines = ["## Accuracy against the random baseline", ""]
    cols = [(f, d) for f, d in models] + ([baseline] if baseline else [])
    fams = list(dict.fromkeys(fam for _, d in cols for fam in d["summary"]["by_family"]))
    lines.append("| family | " + " | ".join(d["model"] for _, d in cols) + " |")
    lines.append("|---|" + "---|" * len(cols))
    lines.append("| **overall** | " + " | ".join(_pct(d["summary"]["overall"]["accuracy"]) for _, d in cols) + " |")
    for fam in fams:
        lines.append(f"| {fam} | " + " | ".join(_pct(d["summary"]["by_family"].get(fam, {}).get("accuracy")) for _, d in cols) + " |")
    for _, d in cols:
        lines.append("")
        bd = d["summary"]["by_difficulty"]
        lines.append(f"{d['model']} by difficulty: " + ", ".join(f"{k} {_pct(v['accuracy'])} (n={v['n']})" for k, v in bd.items())
                     + f"; API errors excluded: {d['summary']['overall']['errors']}.")
    lines += ["", "Sources: " + ", ".join(f"`{f}`" for f, _ in cols), ""]
    return lines, models


def _sweep_section(results_dir):
    files = sorted(glob.glob(os.path.join(results_dir, "sweep_*.json")))
    if not files:
        return []
    lines = ["## Breaking points", "",
             "The breaking point is the first value, ordered from easiest to hardest, where accuracy falls below the "
             "midpoint between the model's best accuracy in the sweep and chance.", "",
             "| family | parameter | model | breaking point | accuracy there | best | chance | source |",
             "|---|---|---|---|---|---|---|---|"]
    for f in files:
        s = _load(f)
        bp = s.get("breaking_point") or {}
        val = bp.get("value") if bp.get("value") is not None else (bp.get("note") or "none")
        lines.append(f"| {s['family']} | {s['param']} | {s['model']} | {val} | {_pct(bp.get('accuracy'))} | "
                     f"{_pct(bp.get('best'))} | {_pct(s.get('chance'))} | `{f}` |")
    lines.append("")
    for f in files:
        s = _load(f)
        pts = ", ".join(f"{p['value']}: {_pct(p['accuracy'])}" for p in s["points"])
        lines.append(f"- {s['family']} / {s['param']} ({s['per_value']} tasks per value): {pts}")
    lines.append("")
    return lines


def _consistency_section(results_dir):
    files = sorted(glob.glob(os.path.join(results_dir, "consistency_*.json")))
    if not files:
        return []
    lines = ["## Consistency", ""]
    for f in files:
        c = _load(f)
        o = c["overall"]
        lines.append(f"{c['model']} (`{f}`): accuracy {_pct(o['accuracy_original'])} on originals, "
                     f"{_pct(o['accuracy_variants'])} on paraphrased or distorted versions, flip rate {_pct(o['flip_rate'])} "
                     f"over {o['tasks']} tasks.")
        lines += ["", "| family | original | variants | flip rate |", "|---|---|---|---|"]
        rows = sorted(c["per_family"].items(), key=lambda kv: -(kv[1]["flip_rate"] or 0))
        lines += [f"| {k} | {_pct(v['accuracy_original'])} | {_pct(v['accuracy_variants'])} | {_pct(v['flip_rate'])} |"
                  for k, v in rows]
        lines.append("")
    return lines


def _failures(models, n=6):
    picked, seen_fam = [], set()
    for f, d in models:
        for r in d["results"]:
            if r["correct"] or r["error"] or r["family"] in seen_fam:
                continue
            seen_fam.add(r["family"])
            picked.append((f, d["model"], r))
            if len(picked) >= n:
                break
    if not picked:
        return []
    lines = ["## Failure examples", "",
             "Image paths are inside `results/eval_dataset_seed7.zip`, which `scripts/run_findings.sh` builds with the "
             "same seed and per-cell count as the eval.", "",
             "| image | question | truth | model answer (raw) | source |", "|---|---|---|---|---|"]
    for f, model, r in picked:
        raw = str(r["raw_response"]).replace("|", "/").replace("\n", " ")[:80]
        lines.append(f"| images/{r['task_id']}.png | {r['question']} | {r['answer']} | {raw} | `{f}` ({model}) |")
    lines.append("")
    return lines


def write_findings(results_dir="results", out="docs/FINDINGS.md") -> str:
    evals = _evals(results_dir)
    baseline = next(((f, d) for f, d in evals if d["model"].startswith("baseline")), None)
    lines = ["# Findings", "",
             "This file is generated by `python -m vtf findings` from the JSON files in `results/`. "
             "Every number below is read from those files.", ""]
    eval_lines, models = _eval_section(evals, baseline) if evals else ([], [])
    if not models:
        lines += ["**No model results yet.** Only the random baseline has been run, so there are no findings on model "
                  "strengths or weaknesses in this file.", "",
                  "To produce them, set an API key and run:", "", "```bash", RUN_ALL, "```", "",
                  "That runs `vtf eval --per-cell 6` on gemini-2.5-flash, sweeps on shape_count (n_objects) and bar_max "
                  "(gap_pct), and one consistency run, then rewrites this file. Set `OPENAI_API_KEY` or "
                  "`ANTHROPIC_API_KEY` as well to add a second model.", ""]
    lines += eval_lines
    lines += _sweep_section(results_dir)
    lines += _consistency_section(results_dir)
    lines += _failures(models)
    text = "\n".join(lines)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write(text)
    return text
