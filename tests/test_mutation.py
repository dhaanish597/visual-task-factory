import pytest

from vtf.core import REGISTRY
from vtf.mutation import IMAGE_MUTATIONS, report_markdown, run_mutation, swap_answer
from vtf.pipeline import build_task, gate_check


def test_every_family_has_an_image_mutation():
    assert set(IMAGE_MUTATIONS) == set(REGISTRY)


@pytest.mark.parametrize("family", list(REGISTRY))
def test_gate_kills_both_mutations(family):
    for d in ("easy", "hard"):
        t = build_task(family, d, 1, 31)
        assert gate_check(t)[0]
        assert not gate_check(swap_answer(t))[0]
        m = IMAGE_MUTATIONS[family][1](t)
        if m is not None:
            assert not gate_check(m)[0]
            assert m.png_bytes() != t.png_bytes()


def test_mutations_do_not_touch_the_original_task():
    t = build_task("gauge", "medium", 0, 31)
    before = t.png_bytes()
    IMAGE_MUTATIONS["gauge"][1](t)
    swap_answer(t)
    assert t.png_bytes() == before and gate_check(t)[0]


def test_report_has_kill_rates_and_survivor_section():
    r = run_mutation(per_cell=1, seed=4, families=["bar_max", "clock"])
    md = report_markdown(r)
    assert r["control_identity"]["accepted"] == r["control_identity"]["applied"] == 6
    assert "Surviving mutants" in md and "| bar_max | kill rate" not in md
    assert r["per_family"]["clock"]["applied"] == 6
