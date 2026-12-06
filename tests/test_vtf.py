import pytest

from vtf.core import DIFFICULTIES, REGISTRY
from vtf.models import RandomBaseline
from vtf.pipeline import build_task, evaluate, generate, summarize
from vtf.scoring import correct, parse

CELLS = [(f, d) for f in REGISTRY for d in DIFFICULTIES]


@pytest.mark.parametrize("family,difficulty", CELLS)
def test_every_task_is_verified_and_deterministic(family, difficulty):
    for i in range(5):
        a = build_task(family, difficulty, i, master_seed=123)
        b = build_task(family, difficulty, i, master_seed=123)
        assert a.verified
        assert a.image_hash() == b.image_hash()
        assert a.answer == b.answer


def test_different_seeds_give_different_images():
    a = generate(3, master_seed=1)[0]
    b = generate(3, master_seed=2)[0]
    assert {t.image_hash() for t in a}.isdisjoint({t.image_hash() for t in b})


def test_verifier_catches_a_wrong_answer():
    t = build_task("bar_max", "medium", 0, 5)
    fam = REGISTRY["bar_max"]
    derived, _ = fam.verify(t.image, t.params, t)
    wrong = next(c for c in t.choices if c != t.answer)
    assert derived == t.answer and derived != wrong


def test_verifier_detects_tampered_image():
    t = build_task("shape_count", "easy", 0, 5)
    from PIL import ImageDraw
    img = t.image.copy()
    ImageDraw.Draw(img).rectangle([0, 0, 511, 511], fill="white")  # wipe the scene
    derived, _ = REGISTRY["shape_count"].verify(img, t.params, t)
    assert int(derived) == 0 and (t.answer == "0" or derived != t.answer)


@pytest.mark.parametrize("raw,atype,choices,expected", [
    ("The answer is Mumbai.", "label", ["Delhi", "Mumbai"], "Mumbai"),
    ("Delhi or Mumbai", "label", ["Delhi", "Mumbai"], None),
    ("There are 3 red circles", "int", None, 3.0),
    ("three", "int", None, 3.0),
    ("Yes, it is.", "yesno", None, "yes"),
    ("It shows 12:05 PM", "time", None, "12:05"),
    ("0:30", "time", None, "12:30"),
])
def test_parse(raw, atype, choices, expected):
    assert parse(raw, atype, choices) == expected


def test_time_tolerance_wraps_around_twelve():
    assert correct("12:59", "1:00", "time", 1)
    assert not correct("12:57", "1:00", "time", 2)


def test_baseline_eval_runs_end_to_end():
    tasks, _ = generate(1, master_seed=9)
    res = evaluate(tasks, RandomBaseline(), workers=2)
    s = summarize(res)
    assert s["overall"]["n"] == len(tasks) and s["overall"]["errors"] == 0
