import pytest

from vtf.core import DIFFICULTIES, REGISTRY
from vtf.pipeline import build_task, generate
from vtf.robustness import DISTORTIONS, distort, run_consistency, variants


class Oracle:
    """Answers with the verified truth, so it must never flip."""
    name = "oracle"
    wants_task = True

    def ask(self, png, prompt, task=None):
        return task.answer


@pytest.mark.parametrize("family", list(REGISTRY))
def test_each_family_has_three_paraphrases_with_same_answer(family):
    t = build_task(family, "medium", 0, 21)
    assert len(set(t.params["paraphrases"])) >= 3 and t.question in t.params["paraphrases"]
    again = build_task(family, "medium", 0, 21)
    assert again.question == t.question  # chosen by seed


def test_paraphrase_choice_varies_across_seeds():
    qs = {build_task("clock", d, i, 21).question for d in DIFFICULTIES for i in range(6)}
    assert len(qs) >= 2


def test_distortions_keep_size_change_pixels_and_record_provenance():
    t = build_task("bar_max", "easy", 0, 21)
    for k in DISTORTIONS:
        v = distort(t, k)
        assert v.image.size == t.image.size and v.answer == t.answer
        assert v.png_bytes() != t.png_bytes()
        assert v.verification["answer_verified_on"] == "clean render" and v.verification["photometric_only"]


def test_distortion_refuses_unverified_task():
    t = build_task("bar_max", "easy", 0, 21)
    t.verified = False
    with pytest.raises(ValueError):
        distort(t, "jpeg_q35")


def test_oracle_never_flips():
    tasks, _ = generate(1, ["shape_count", "gauge"], ["easy"], 5)
    res = run_consistency(tasks, Oracle(), workers=1)
    assert res["overall"]["flip_rate"] == 0 and res["overall"]["accuracy_variants"] == 1
    assert len(variants(tasks[0])) == 1 + 2 + len(DISTORTIONS)
