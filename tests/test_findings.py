import json

from vtf.findings import write_findings
from vtf.models import RandomBaseline
from vtf.pipeline import evaluate, generate, summarize


def _write(path, model, results):
    path.write_text(json.dumps({"model": model, "summary": summarize(results), "results": results}))


def test_template_when_only_baseline(tmp_path):
    tasks, _ = generate(1, ["gauge"], ["easy"], 3)
    _write(tmp_path / "baseline_random.json", "baseline:random", evaluate(tasks, RandomBaseline(), 1))
    text = write_findings(str(tmp_path), str(tmp_path / "F.md"))
    assert "No model results yet" in text and "run_findings.sh" in text


def test_numbers_come_from_files(tmp_path):
    tasks, _ = generate(1, ["shape_count", "gauge"], ["easy"], 3)
    res = evaluate(tasks, RandomBaseline(5), 1)
    for r in res:
        r["correct"] = r["family"] == "gauge"
    _write(tmp_path / "eval_fake.json", "fake:model", res)
    text = write_findings(str(tmp_path), str(tmp_path / "F.md"))
    assert "No model results yet" not in text
    assert "| gauge | 100.0% |" in text and "| shape_count | 0.0% |" in text
    assert "images/shape_count-easy-0000.png" in text
