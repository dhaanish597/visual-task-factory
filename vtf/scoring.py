"""Answer parsing and scoring. Shared by the verifier gate and model evaluation."""
from __future__ import annotations

import re

NUM = re.compile(r"-?\d+(?:\.\d+)?")


def parse(response: str | None, answer_type: str, choices: list | None = None):
    if response is None:
        return None
    text = str(response).strip().lower().replace(",", "")
    if answer_type == "label":
        hits = [c for c in (choices or []) if re.search(rf"\b{re.escape(c.lower())}\b", text)]
        if len(hits) == 1:
            return hits[0]
        exact = [c for c in (choices or []) if c.lower() == text.strip(" .\"'*")]
        return exact[0] if exact else None
    if answer_type in ("int", "float"):
        m = NUM.search(text)
        if not m:
            words = {"zero": 0, "none": 0, "no": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                     "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
            for w, v in words.items():
                if re.search(rf"\b{w}\b", text):
                    return float(v)
            return None
        return float(m.group())
    if answer_type == "yesno":
        m = re.search(r"\b(yes|no)\b", text)
        return m.group(1) if m else None
    if answer_type == "time":
        m = re.search(r"(\d{1,2})\s*[:.]\s*(\d{2})", text)
        if not m:
            return None
        h, mi = int(m.group(1)), int(m.group(2))
        if mi > 59:
            return None
        h = h % 12 or 12
        return f"{h}:{mi:02d}"
    raise ValueError(answer_type)


def _minutes(t: str) -> int:
    h, m = t.split(":")
    return (int(h) % 12) * 60 + int(m)


def correct(parsed, answer: str, answer_type: str, tolerance: float = 0) -> bool:
    if parsed is None:
        return False
    if answer_type in ("int", "float"):
        return abs(float(parsed) - float(answer)) <= tolerance + 1e-9
    if answer_type == "time":
        diff = abs(_minutes(parsed) - _minutes(answer)) % 720
        return min(diff, 720 - diff) <= tolerance
    return str(parsed).lower() == str(answer).lower()
