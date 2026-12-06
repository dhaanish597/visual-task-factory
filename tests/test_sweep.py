import json

from vtf.__main__ import main
from vtf.models import RandomBaseline
from vtf.sweep import breaking_point, parse_values, run_sweep


def test_breaking_point_is_first_value_below_midpoint():
    pts = [{"value": 4, "accuracy": 1.0}, {"value": 8, "accuracy": 0.9}, {"value": 16, "accuracy": 0.5},
           {"value": 32, "accuracy": 0.8}]
    bp = breaking_point(pts, chance=0.2)
    assert bp["value"] == 16 and bp["threshold"] == 0.6


def test_breaking_point_reports_never_beating_chance():
    assert breaking_point([{"value": 1, "accuracy": 0.1}], chance=0.3)["value"] is None


def test_parse_values():
    assert parse_values("1, 2.5,30") == [1, 2.5, 30]


def test_sweep_overrides_reach_the_tasks():
    res = run_sweep("shape_count", "n_objects", [5, 20], 3, RandomBaseline(), seed=3, refine=2)
    assert [p["value"] for p in res["points"]] == [5, 20]
    assert all(p["n"] == 3 for p in res["points"])
    assert res["chance"] is not None


def test_sweep_cli_writes_json_and_png(tmp_path):
    out = tmp_path / "s.json"
    main(["sweep", "--family", "gauge", "--values", "2,10", "--per-value", "2", "--out", str(out)])
    data = json.loads(out.read_text())
    assert data["param"] == "minor_per_major" and (tmp_path / "s.png").exists()
