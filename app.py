"""Streamlit demo for Visual Task Factory."""
from __future__ import annotations

import glob
import json
import os

import pandas as pd
import streamlit as st

from vtf.core import DIFFICULTIES, REGISTRY
from vtf.models import make_model
from vtf.pipeline import evaluate, export_zip, generate, summarize, variation_report

st.set_page_config(page_title="Visual Task Factory", layout="wide")


@st.cache_resource(show_spinner=False)
def cached_generate(per_cell, fams, diffs, seed):
    tasks, stats = generate(per_cell, list(fams), list(diffs), seed)
    return tasks, {k: dict(v) for k, v in stats.items()}, variation_report(tasks, seed)


def secret(name):
    try:
        return st.secrets.get(name, "") or os.environ.get(name, "")
    except Exception:  # noqa: BLE001 - no secrets file
        return os.environ.get(name, "")


st.title("Visual Task Factory")
st.caption("Generates synthetic visual reasoning tasks with independently verified answers, then measures where "
           "multimodal models succeed or fail.")

with st.sidebar:
    st.header("Dataset")
    fams = st.multiselect("Task families", list(REGISTRY), default=list(REGISTRY))
    diffs = st.multiselect("Difficulty", list(DIFFICULTIES), default=list(DIFFICULTIES))
    per_cell = st.slider("Tasks per family × difficulty", 1, 20, 3)
    seed = st.number_input("Master seed", value=7, step=1)
    st.caption("Same seed gives byte-identical images. Change it to get a fresh, equally verified set.")

if not fams or not diffs:
    st.warning("Pick at least one family and one difficulty.")
    st.stop()

with st.spinner("Generating and verifying tasks..."):
    tasks, rejects, var = cached_generate(per_cell, tuple(fams), tuple(diffs), int(seed))

tab_browse, tab_eval, tab_results, tab_how = st.tabs(["Browse tasks", "Evaluate a model", "Benchmark results", "How it works"])

with tab_browse:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Verified tasks", var["total_tasks"])
    c2.metric("Unique images", f"{var['unique_image_rate']:.0%}")
    c3.metric("Determinism check", var["determinism"].split(" ")[0])
    c4.metric("Draws rejected", sum(sum(v.values()) for v in rejects.values()))
    st.download_button("Download dataset (PNG + JSONL)", export_zip(tasks, {"variation.json": var, "rejections.json": rejects}),
                       file_name=f"vtf_seed{seed}.zip", mime="application/zip")
    fsel = st.selectbox("Show family", fams)
    shown = [t for t in tasks if t.family == fsel]
    cols = st.columns(3)
    for i, t in enumerate(shown[:12]):
        with cols[i % 3]:
            st.image(t.image, width="stretch")
            st.markdown(f"**{t.difficulty}** · {t.question}")
            st.markdown(f"Answer: `{t.answer}`" + (f" (±{t.tolerance})" if t.tolerance else "")
                        + f" · verifier read: `{t.verification.get('verifier_answer')}`")
    with st.expander("Variation statistics per family"):
        st.dataframe(pd.DataFrame(var["per_family"]).T)
    with st.expander("Why draws were rejected"):
        st.json(rejects)

with tab_eval:
    st.write("Send every task in the current dataset to a vision model and score it against the verified answers.")
    provider = st.selectbox("Provider", ["gemini", "openai", "anthropic", "baseline"],
                            format_func=lambda p: {"baseline": "random baseline (no key)"}.get(p, p))
    default_model = {"gemini": "gemini-2.5-flash", "openai": "gpt-4o-mini", "anthropic": "claude-haiku-4-5", "baseline": ""}[provider]
    model_name = st.text_input("Model", value=default_model, disabled=provider == "baseline")
    env = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}.get(provider)
    key = ""
    if env:
        key = st.text_input("API key (used for this session only, never stored)", type="password") or secret(env)
    st.caption(f"{len(tasks)} tasks will be sent.")
    if st.button("Run evaluation", type="primary"):
        if env and not key:
            st.error("Enter an API key, or pick the random baseline.")
        else:
            bar = st.progress(0.0)
            model = make_model(provider, key, model_name)
            results = evaluate(tasks, model, workers=4, progress=lambda i, n: bar.progress(i / n))
            st.session_state["run"] = {"model": model.name, "results": results, "summary": summarize(results)}
    run = st.session_state.get("run")
    if run:
        s = run["summary"]
        st.subheader(f"{run['model']}: {s['overall']['accuracy']:.0%} overall" if s["overall"]["accuracy"] is not None
                     else f"{run['model']}: all calls failed")
        if s["overall"]["errors"]:
            st.warning(f"{s['overall']['errors']} API errors (excluded from accuracy). First: "
                       + next(r["error"] for r in run["results"] if r["error"]))
        mat = pd.DataFrame([{"family": k.split("|")[0], "difficulty": k.split("|")[1], "accuracy": v["accuracy"]}
                            for k, v in s["matrix"].items()]).pivot(index="family", columns="difficulty", values="accuracy")
        st.dataframe(mat[[d for d in DIFFICULTIES if d in mat.columns]].style.format("{:.0%}", na_rep="-")
                     .background_gradient(cmap="RdYlGn", vmin=0, vmax=1))
        st.markdown("**Failures**")
        df = pd.DataFrame(run["results"]).astype({"parsed": str, "raw_response": str})
        st.dataframe(df[~df.correct][["task_id", "question", "answer", "raw_response", "parsed", "error"]],
                     width="stretch")
        st.download_button("Download results JSON", json.dumps(run, indent=2, default=str), "vtf_results.json")

with tab_results:
    files = sorted(glob.glob("results/*.json"))
    if not files:
        st.info("No committed benchmark runs yet. Run `python -m vtf eval ... --out results/<name>.json` to add one.")
    rows = []
    for f in files:
        r = json.load(open(f))
        row = {"model": r["model"], "overall": r["summary"]["overall"]["accuracy"]}
        row.update({fam: v["accuracy"] for fam, v in r["summary"]["by_family"].items()})
        row.update({f"[{d}]": v["accuracy"] for d, v in r["summary"]["by_difficulty"].items()})
        rows.append(row)
    if rows:
        st.dataframe(pd.DataFrame(rows).set_index("model").style.format("{:.0%}", na_rep="-"))

with tab_how:
    st.markdown("""
**1. Seeded generation.** Every task comes from a per-task seed derived from the master seed, so a dataset can be
rebuilt byte-for-byte. Each family has three difficulty levels that change what is hard, not only how much: more
categories, near-tie values, missing gridlines, missing clock numerals, smaller shapes, confusable colours
(red/orange, blue/purple), absent targets (true answer 0), and spatial pairs only 10-45 px apart.

**2. Independent verification gate.** The generator knows the answer because it chose the data. A separate verifier
never reads that answer. It re-measures the rendered pixels and derives its own:
- bar charts: finds each bar by colour and measures its pixel height
- line charts: locates the plotted point in each month column
- pie charts: counts pixels per slice colour inside the circle
- shape scenes: connected-component labelling, shape classified by fill ratio, centroids for spatial relations
- clocks: samples rings around the centre to recover each hand's angle

A task ships only if both answers agree (numeric reads must agree within half the scoring tolerance). Ambiguous
draws, such as two bars within 2 px or a referent that isn't unique, get rejected and redrawn. The rejection log is
part of the export.

**3. Evaluation.** Models get the image plus a strict answer-format instruction. Responses are parsed per answer type
(label, integer, number with tolerance, yes/no, clock time with circular tolerance), and results are broken down by
family × difficulty with every failure listed. A random baseline shows the chance level.
""")
    st.table(pd.DataFrame([{"family": f.name, "description": f.description} for f in REGISTRY.values()]).set_index("family"))
