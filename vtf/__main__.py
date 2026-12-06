"""CLI.

  python -m vtf generate --per-cell 20 --seed 7 --out dataset.zip
  python -m vtf eval --per-cell 10 --provider gemini --model gemini-2.5-flash --out results.json
  python -m vtf families
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .core import DIFFICULTIES, REGISTRY
from .models import make_model
from .pipeline import evaluate, export_zip, generate, summarize, variation_report

KEY_ENV = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}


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
            p.add_argument("--provider", choices=["gemini", "openai", "anthropic", "baseline"], default="baseline")
            p.add_argument("--model", default="")
            p.add_argument("--base-url", default="")
            p.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)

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

    key = os.environ.get(KEY_ENV.get(a.provider, ""), "")
    if a.provider != "baseline" and not key:
        sys.exit(f"set {KEY_ENV[a.provider]} first")
    model = make_model(a.provider, key, a.model, a.base_url)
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
