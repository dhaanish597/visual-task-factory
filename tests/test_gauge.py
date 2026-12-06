from vtf.core import REGISTRY
from vtf.gauge import FACE, NEEDLE, draw_needle, value_to_angle
from vtf.pipeline import _gate_tolerance, build_task
from vtf.scoring import correct, parse


def test_gauge_tolerance_is_tied_to_minor_tick():
    for d, frac in (("easy", 0.5), ("medium", 0.5), ("hard", 0.3)):
        t = build_task("gauge", d, 0, 11)
        assert abs(t.tolerance - t.params["minor_step"] * frac) < 1e-6


def test_hard_gauge_has_nonzero_minimum_and_reading_between_ticks():
    for i in range(6):
        p = build_task("gauge", "hard", i, 11).params
        assert p["min"] != 0
        ticks_from_min = (p["value"] - p["min"]) / p["minor_step"]
        assert abs(ticks_from_min - round(ticks_from_min)) > 0.2


def test_gauge_verifier_reads_the_needle_not_the_answer():
    t = build_task("gauge", "medium", 3, 11)
    p = t.params
    img = t.image.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if px[x, y] == NEEDLE:
                px[x, y] = FACE
    moved = min(p["max"], p["value"] + 3 * p["minor_step"]) if p["value"] + 3 * p["minor_step"] <= p["max"] else p["value"] - 3 * p["minor_step"]
    draw_needle(img, value_to_angle(moved, p["min"], p["max"]))
    derived, _ = REGISTRY["gauge"].verify(img, p, t)
    assert not correct(parse(str(derived), "float"), t.answer, "float", _gate_tolerance("float", t.tolerance))
    assert abs(derived - moved) < p["minor_step"]


def test_gauge_minor_tick_override():
    t = build_task("gauge", "hard", 0, 11, overrides={"minor_per_major": 10}, salt="|m10")
    assert t.params["minor_per_major"] == 10 and t.verified
