"""Core types: Task record, family registry, deterministic RNG helpers."""
from __future__ import annotations

import hashlib
import io
import random
from dataclasses import dataclass, field
from typing import Callable

from PIL import Image

DIFFICULTIES = ("easy", "medium", "hard")


@dataclass
class Task:
    task_id: str
    family: str
    difficulty: str
    seed: int
    question: str
    answer: str
    answer_type: str  # label | int | float | yesno | time
    choices: list | None
    tolerance: float
    params: dict
    image: Image.Image = field(repr=False)
    verified: bool = False
    verification: dict = field(default_factory=dict)

    def png_bytes(self) -> bytes:
        buf = io.BytesIO()
        self.image.save(buf, format="PNG", optimize=False)
        return buf.getvalue()

    def image_hash(self) -> str:
        return hashlib.sha256(self.png_bytes()).hexdigest()[:16]

    def prompt(self) -> str:
        fmt = {
            "label": "Answer with only the category name, exactly as written in the image.",
            "int": "Answer with only a single integer.",
            "float": "Answer with only a single number.",
            "yesno": "Answer with only yes or no.",
            "time": "Answer with only the time in H:MM format (12-hour clock, no AM/PM).",
        }[self.answer_type]
        return f"{self.question}\n{fmt}"

    def to_record(self) -> dict:
        return {
            "task_id": self.task_id,
            "family": self.family,
            "difficulty": self.difficulty,
            "seed": self.seed,
            "question": self.question,
            "prompt": self.prompt(),
            "answer": self.answer,
            "answer_type": self.answer_type,
            "choices": self.choices,
            "tolerance": self.tolerance,
            "params": self.params,
            "verified": self.verified,
            "verification": self.verification,
            "image_hash": self.image_hash(),
            "image_file": f"images/{self.task_id}.png",
        }


@dataclass
class Family:
    name: str
    description: str
    generate: Callable  # (rng, difficulty) -> dict of task fields + image
    verify: Callable  # (image, params, question_refs) -> (ok, details)


REGISTRY: dict[str, Family] = {}


def register(name: str, description: str, verify: Callable):
    def deco(fn):
        REGISTRY[name] = Family(name, description, fn, verify)
        return fn

    return deco


def task_seed(master_seed: int, family: str, difficulty: str, index: int, attempt: int = 0) -> int:
    """Stable per-task seed derived from the master seed (independent of Python hash randomisation)."""
    key = f"{master_seed}|{family}|{difficulty}|{index}|{attempt}".encode()
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def make_rng(seed: int) -> random.Random:
    return random.Random(seed)
