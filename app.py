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
from vtf.robustness import run_consistency
from vtf.sweep import SWEEPABLE, parse_values, run_sweep

MAX_UI_TASKS = 150  # keeps a live run in the demo under a few minutes

st.set_page_config(page_title="VeriVis: Visual Task Factory", layout="wide")


@st.cache_resource(show_spinner=False)
def cached_generate(per_cell, fams, diffs, seed):
    tasks, stats = generate(per_cell, list(fams), list(diffs), seed)
    return tasks, {k: dict(v) for k, v in stats.items()}, variation_report(tasks, seed)


def secret(name):
    try:
        return st.secrets.get(name, "") or os.environ.get(name, "")
    except Exception:  # noqa: BLE001 - no secrets file
        return os.environ.get(name, "")


st.title("VeriVis: Visual Task Factory")
st.caption("Chart and gauge reading tasks with independently verified answers, for testing how well AI assistants "
           "read dashboards, reports and instrument dials. Shape scenes are a controlled perception probe.")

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

tab_browse, tab_eval, tab_results, tab_sweep, tab_cons, tab_how = st.tabs(
    ["Browse tasks", "Evaluate a model", "Benchmark results", "Breaking points", "Consistency", "How it works"])


def model_picker(prefix):
    provider = st.selectbox("Provider", ["baseline", "gemini", "openai", "anthropic"], key=f"{prefix}_prov",
                            format_func=lambda p: {"baseline": "random baseline (no key)"}.get(p, p))
    default_model = {"gemini": "gemini-2.5-flash", "openai": "gpt-4o-mini", "anthropic": "claude-haiku-4-5", "baseline": ""}[provider]
    model_name = st.text_input("Model", value=default_model, disabled=provider == "baseline", key=f"{prefix}_model")
    env = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY"}.get(provider)
    key = ""
    if env:
        key = st.text_input("API key (used for this session only, never stored)", type="password",
                            key=f"{prefix}_key") or secret(env)
    return provider, model_name, env, key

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
    if len(tasks) > MAX_UI_TASKS:
        st.warning(f"The demo caps live runs at {MAX_UI_TASKS} tasks. Lower the tasks-per-cell slider, or use the CLI.")
    if st.button("Run evaluation", type="primary", disabled=len(tasks) > MAX_UI_TASKS):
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
    files = [f for f in sorted(glob.glob("results/*.json"))
             if not os.path.basename(f).startswith(("sweep_", "consistency_"))]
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

with tab_sweep:
    st.write("Hold everything fixed except one difficulty parameter and find where accuracy falls to the midpoint "
             "between the model's best accuracy and chance.")
    for f in sorted(glob.glob("results/sweep_*.json")):
        sw = json.load(open(f))
        bp = sw.get("breaking_point") or {}
        st.markdown(f"**{sw['family']} / {sw['param']}** · {sw['model']} · breaking point: "
                    f"`{bp.get('value')}`" + (f" ({bp['note']})" if bp.get("note") else ""))
        png = os.path.splitext(f)[0] + ".png"
        if os.path.exists(png):
            st.image(png, width=520)
        st.dataframe(pd.DataFrame(sw["points"])[["value", "n", "accuracy", "chance", "unrenderable"]], hide_index=True)
    with st.expander("Run a new sweep", expanded=not glob.glob("results/sweep_*.json")):
        fam = st.selectbox("Family", list(SWEEPABLE), key="sw_fam")
        param, _, defaults = SWEEPABLE[fam]
        st.caption(f"Parameter: `{param}`. List values from easiest to hardest.")
        vals = st.text_input("Values", ",".join(str(v) for v in defaults), key=f"sw_vals_{fam}")
        per_value = st.slider("Tasks per value", 2, 20, 6, key="sw_n")
        provider, model_name, env, key = model_picker("sw")
        values = parse_values(vals)
        total = len(values) * per_value
        st.caption(f"{total} tasks will be sent.")
        if st.button("Run sweep", disabled=total > MAX_UI_TASKS or not values):
            if env and not key:
                st.error("Enter an API key, or pick the random baseline.")
            else:
                bar = st.progress(0.0)
                with st.spinner("Generating, verifying and scoring..."):
                    sw = run_sweep(fam, param, values, per_value, make_model(provider, key, model_name), int(seed),
                                   progress=lambda i, n: bar.progress(i / n))
                st.session_state["sweep"] = sw
        sw = st.session_state.get("sweep")
        if sw:
            st.markdown(f"Breaking point: `{(sw['breaking_point'] or {}).get('value')}` · chance {sw['chance']}")
            st.line_chart(pd.DataFrame(sw["points"]).set_index("value")[["accuracy", "chance"]])
            st.download_button("Download sweep JSON", json.dumps(sw, indent=2, default=str), "sweep.json")

def consistency_table(res):
    rows = [{"family": f, **{k: v for k, v in r.items() if k != "accuracy_by_variant"}} for f, r in res["per_family"].items()]
    return pd.DataFrame(rows).set_index("family")


with tab_cons:
    st.write("Each verified task is asked again with two other wordings and shown through three photometric "
             "distortions (JPEG quality 35, 60% downscale and back, Gaussian blur 0.8). The answer was verified on "
             "the clean render; the distortions do not move any mark. The flip rate is the share of tasks where the "
             "model's parsed answer changes between versions.")
    for f in sorted(glob.glob("results/consistency_*.json")):
        res = json.load(open(f))
        st.markdown(f"**{res['model']}** · overall: original {res['overall']['accuracy_original']}, "
                    f"variants {res['overall']['accuracy_variants']}, flip rate {res['overall']['flip_rate']}")
        st.dataframe(consistency_table(res))
    with st.expander("Run consistency on the current dataset", expanded=not glob.glob("results/consistency_*.json")):
        provider, model_name, env, key = model_picker("co")
        n_calls = len(tasks) * 6
        st.caption(f"{n_calls} model calls ({len(tasks)} tasks x 6 versions).")
        if st.button("Run consistency check", disabled=n_calls > MAX_UI_TASKS * 2):
            if env and not key:
                st.error("Enter an API key, or pick the random baseline.")
            else:
                bar = st.progress(0.0)
                st.session_state["cons"] = run_consistency(tasks, make_model(provider, key, model_name),
                                                           progress=lambda i, n: bar.progress(i / n))
        res = st.session_state.get("cons")
        if res:
            st.json(res["overall"])
            st.dataframe(consistency_table(res))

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
- gauges: samples a ring around the dial centre for the needle colour, then maps the angle onto the scale

A task ships only if both answers agree (numeric reads must agree within half the scoring tolerance). Ambiguous
draws, such as two bars within 2 px or a referent that isn't unique, get rejected and redrawn. The rejection log is
part of the export.

**3. Evaluation.** Models get the image plus a strict answer-format instruction. Responses are parsed per answer type
(label, integer, number with tolerance, yes/no, clock time with circular tolerance), and results are broken down by
family × difficulty with every failure listed. A random baseline shows the chance level.
""")
    st.table(pd.DataFrame([{"family": f.name, "description": f.description} for f in REGISTRY.values()]).set_index("family"))
