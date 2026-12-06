"""Model adapters. Each exposes ask(png_bytes, prompt) -> str. Plain REST, no vendor SDKs."""
from __future__ import annotations

import base64
import random
import re
import time

import requests

TIMEOUT = 90


def _retry(fn, tries=6):
    for i in range(tries):
        try:
            return fn()
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else 0
            daily = code == 429 and e.response is not None and "per day" in e.response.text.lower()
            if code in (429, 500, 502, 503, 504) and not daily and i < tries - 1:
                time.sleep(min(60, 3 * 2 ** i) + random.random())  # per-minute limits need up to a minute
                continue
            body = e.response.text[:200] if e.response is not None else ""
            raise RuntimeError(f"HTTP {code}: {body}") from None


class Gemini:
    def __init__(self, api_key: str, model: str = "gemini-3.5-flash"):
        self.key, self.model, self.name = api_key, model, f"gemini:{model}"

    def _generation_config(self) -> dict:
        cfg = {"temperature": 0}
        if self.model.startswith("gemini-3"):
            # Gemini 3 models think by default; "low" keeps answers fast without hurting short visual reads
            cfg["thinkingConfig"] = {"thinkingLevel": "low"}
        return cfg

    def ask(self, png: bytes, prompt: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {
            "contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": base64.b64encode(png).decode()}},
                                    {"text": prompt}]}],
            "generationConfig": self._generation_config(),
        }

        def call():
            # key goes in a header, never the URL, so it cannot leak into logs or error messages
            r = requests.post(url, headers={"x-goog-api-key": self.key}, json=body, timeout=TIMEOUT)
            r.raise_for_status()
            parts = r.json()["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()

        return _retry(call)


class OpenAI:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini", base_url: str = "https://api.openai.com/v1"):
        self.key, self.model, self.base, self.name = api_key, model, base_url.rstrip("/"), f"openai:{model}"

    def ask(self, png: bytes, prompt: str) -> str:
        body = {
            "model": self.model, "temperature": 0,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(png).decode()}},
            ]}],
        }

        def call():
            r = requests.post(f"{self.base}/chat/completions", json=body, timeout=TIMEOUT,
                              headers={"Authorization": f"Bearer {self.key}"})
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()

        return _retry(call)


class Anthropic:
    def __init__(self, api_key: str, model: str = "claude-haiku-4-5"):
        self.key, self.model, self.name = api_key, model, f"anthropic:{model}"

    def ask(self, png: bytes, prompt: str) -> str:
        body = {
            "model": self.model, "max_tokens": 64, "temperature": 0,
            "messages": [{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(png).decode()}},
                {"type": "text", "text": prompt},
            ]}],
        }

        def call():
            r = requests.post("https://api.anthropic.com/v1/messages", json=body, timeout=TIMEOUT,
                              headers={"x-api-key": self.key, "anthropic-version": "2023-06-01"})
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json()["content"]).strip()

        return _retry(call)


class RandomBaseline:
    """Chance-level reference: guesses a valid-looking answer without looking at the image."""

    name = "baseline:random"
    wants_task = True

    def __init__(self, seed: int = 0):
        self.seed = seed
        self.rng = random.Random(seed)

    def ask(self, png: bytes, prompt: str, task=None) -> str:
        if task is not None:
            # one RNG per task, so results do not depend on thread scheduling
            self.rng = random.Random(f"{self.seed}|{task.task_id}|{task.question}")
        if task is not None and task.choices:
            return self.rng.choice(task.choices)
        if task is not None and task.answer_type == "float":
            lo = task.params.get("min", 0)
            hi = task.params.get("max", task.params.get("ymax", 120))
            return f"{self.rng.uniform(lo, hi):.2f}"
        if task is not None and task.answer_type == "int":
            return str(self.rng.randint(0, 5))
        if task is not None and task.answer_type == "time":
            return f"{self.rng.randint(1, 12)}:{self.rng.randrange(60):02d}"
        q = prompt.lower()
        if "yes or no" in q:
            return self.rng.choice(["yes", "no"])
        if "h:mm" in q:
            return f"{self.rng.randint(1, 12)}:{self.rng.randrange(60):02d}"
        if "how many" in q:
            return str(self.rng.randint(0, 5))
        if "value of" in q:
            return str(self.rng.randint(0, 120))
        m = re.findall(r"'([^']+)'", prompt)
        return m[0] if m else "unknown"


def make_model(provider: str, api_key: str = "", model: str = "", base_url: str = ""):
    if provider == "gemini":
        return Gemini(api_key, model or "gemini-3.5-flash")
    if provider == "openai":
        return OpenAI(api_key, model or "gpt-4o-mini", base_url or "https://api.openai.com/v1")
    if provider == "anthropic":
        return Anthropic(api_key, model or "claude-haiku-4-5")
    if provider == "baseline":
        return RandomBaseline()
    raise ValueError(provider)
