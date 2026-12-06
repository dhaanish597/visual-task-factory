"""CLI.

  python -m vtf generate --per-cell 20 --seed 7 --out dataset.zip
  python -m vtf eval --per-cell 10 --provider gemini --model gemini-2.5-flash --out results.json
  python -m vtf sweep --family bar_max --param gap_pct --values 30,12,5,2,1 --per-value 10 --provider gemini \
      --out results/sweep_bar_max.json
  python -m vtf consistency --per-cell 2 --provider gemini --out results/consistency_gemini.json
  python -m vtf mutation --per-cell 5 --out validation/mutation_report.md
  python -m vtf gate-report --per-cell 40 --out validation/generation_report.json
  python -m vtf families
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .core import DIFFICULTIES, REGISTRY
from .findings import write_findings
from .models import make_model
from .pipeline import evaluate, export_zip, generate, summarize, variation_report
from .mutation import report_markdown, run_mutation
from .robustness import run_consistency
from .sweep import SWEEPABLE, parse_values, plot_sweep, run_sweep

KEY_ENV = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}


def _model_args(p):
    p.add_argument("--provider", choices=["gemini", "openai", "anthropic", "baseline"], default="baseline")
    p.add_argument("--model", default="")
    p.add_argument("--base-url", default="")
    p.add_argument("--workers", type=int, default=4)


def _model(a):
    key = os.environ.get(KEY_ENV.get(a.provider, ""), "")
    if a.provider != "baseline" and not key:
        sys.exit(f"set {KEY_ENV[a.provider]} first")
    return make_model(a.provider, key, a.model, a.base_url)


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, default=str)


def _sweep(a):
    param, _, defaults = SWEEPABLE[a.family]
    param = a.param or param
    values = parse_values(a.values) if a.values else defaults
    model = _model(a)
    res = run_sweep(a.family, param, values, a.per_value, model, a.seed, a.difficulty, a.refine, a.workers,
                    progress=lambda i, n: print(f"\rvalue {i}/{n}", end="", file=sys.stderr))
    print(file=sys.stderr)
    _write_json(a.out, res)
    png = os.path.splitext(a.out)[0] + ".png"
    plot_sweep(res, png)
    for p in res["points"]:
        print(f"{param}={p['value']}: accuracy {p['accuracy']} (n={p['n']}, chance {p['chance']})")
    print("breaking point:", json.dumps(res["breaking_point"]))
    print(f"wrote {a.out} and {png}", file=sys.stderr)


def _consistency(a):
    model = _model(a)
    tasks, _ = generate(a.per_cell, a.families, a.difficulties, a.seed)
    res = run_consistency(tasks, model, a.workers, progress=lambda i, n: print(f"\r{i}/{n}", end="", file=sys.stderr))
    print(file=sys.stderr)
    res["seed"], res["per_cell"] = a.seed, a.per_cell
    _write_json(a.out, res)
    print(json.dumps(res["overall"]))
    for f, row in res["per_family"].items():
        print(f"{f:12s} original {row['accuracy_original']}  variants {row['accuracy_variants']}  flip rate {row['flip_rate']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vtf", description="Visual Task Factory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("families")
    for name in ("generate", "eval"):
        p = sub.add_parser(name)
        p.add_argument("--per-cell", type=int, default=10, help="tasks per family x difficulty")
        p.add_argument("--seed", type=int, default=7)
        p.add_argument("--families", nargs="*", choices=list(REGISTRY))
        p.add_argument("--difficulties", nargs="*", choices=list(DIFFICULTIES))
        p.add_argument("--out", required=True)
        if name == "eval":
            _model_args(p)
    sw = sub.add_parser("sweep", help="accuracy vs one difficulty parameter, with a breaking point")
    sw.add_argument("--family", required=True, choices=list(SWEEPABLE))
    sw.add_argument("--param", default="", help="override key (default: the family's sweep parameter)")
    sw.add_argument("--values", default="", help="comma-separated, ordered easiest to hardest")
    sw.add_argument("--per-value", type=int, default=10)
    sw.add_argument("--refine", type=int, default=0, help="extra tasks at values either side of the breaking point")
    sw.add_argument("--difficulty", choices=list(DIFFICULTIES))
    sw.add_argument("--seed", type=int, default=7)
    sw.add_argument("--out", required=True)
    _model_args(sw)
    co = sub.add_parser("consistency", help="paraphrase and distortion consistency, with flip rates")
    co.add_argument("--per-cell", type=int, default=2)
    co.add_argument("--seed", type=int, default=7)
    co.add_argument("--families", nargs="*", choices=list(REGISTRY))
    co.add_argument("--difficulties", nargs="*", choices=list(DIFFICULTIES))
    co.add_argument("--out", required=True)
    _model_args(co)
    mu = sub.add_parser("mutation", help="mutation testing of the verification gate")
    mu.add_argument("--per-cell", type=int, default=5)
    mu.add_argument("--seed", type=int, default=7)
    mu.add_argument("--out", default="validation/mutation_report.md")
    gr = sub.add_parser("gate-report", help="gate statistics (accepted, rejected, duplicates, determinism)")
    gr.add_argument("--per-cell", type=int, default=40)
    gr.add_argument("--seed", type=int, default=7)
    gr.add_argument("--out", default="validation/generation_report.json")
    fi = sub.add_parser("findings", help="write docs/FINDINGS.md from results/*.json")
    fi.add_argument("--results", default="results")
    fi.add_argument("--out", default="docs/FINDINGS.md")
    a = ap.parse_args(argv)

    if a.cmd == "findings":
        write_findings(a.results, a.out)
        print(f"wrote {a.out}", file=sys.stderr)
        return

    if a.cmd == "mutation":
        r = run_mutation(a.per_cell, a.seed)
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "w") as f:
            f.write(report_markdown(r))
        _write_json(os.path.splitext(a.out)[0] + ".json", r)
        print(json.dumps(r["overall"]), "control", json.dumps(r["control_identity"]), "survivors", len(r["survivors"]))
        return
    if a.cmd == "gate-report":
        tasks, stats = generate(a.per_cell, None, None, a.seed)
        var = variation_report(tasks, a.seed)
        rej = {k: dict(v) for k, v in stats.items()}
        report = {"seed": a.seed, "per_cell": a.per_cell, "families": len(REGISTRY), "accepted": len(tasks),
                  "rejected_at_generation": sum(rej["rejected_at_generation"].values()),
                  "rejected_by_verifier": sum(rej["rejected_by_verifier"].values()),
                  "rejected_as_duplicate": sum(rej["rejected_as_duplicate"].values()),
                  "determinism": var["determinism"], "unique_image_rate": var["unique_image_rate"],
                  "verified_rate": var["verified_rate"], "rejection_reasons": rej, "per_family": var["per_family"]}
        _write_json(a.out, report)
        print(json.dumps({k: v for k, v in report.items() if k not in ("rejection_reasons", "per_family")}))
        return

    if a.cmd == "consistency":
        return _consistency(a)

    if a.cmd == "sweep":
        return _sweep(a)

    if a.cmd == "families":
        for f in REGISTRY.values():
            print(f"{f.name:12s} {f.description}")
        return

    tasks, stats = generate(a.per_cell, a.families, a.difficulties, a.seed)
    var = variation_report(tasks, a.seed)
    print(f"generated {len(tasks)} verified tasks; {var['determinism']}; unique images {var['unique_image_rate']:.0%}",
          file=sys.stderr)
    rejects = {k: dict(v) for k, v in stats.items()}

    if a.cmd == "generate":
        with open(a.out, "wb") as f:
            f.write(export_zip(tasks, {"variation.json": var, "rejections.json": rejects}))
        print(f"wrote {a.out}", file=sys.stderr)
        return

    model = _model(a)
    results = evaluate(tasks, model, a.workers,
                       progress=lambda i, n: print(f"\r{i}/{n}", end="", file=sys.stderr))
    print(file=sys.stderr)
    summary = summarize(results)
    with open(a.out, "w") as f:
        json.dump({"model": model.name, "seed": a.seed, "summary": summary, "variation": var,
                   "rejections": rejects, "results": results}, f, indent=2)
    print(json.dumps(summary["overall"]), json.dumps({k: v["accuracy"] for k, v in summary["by_family"].items()}))


if __name__ == "__main__":
    main()
