"""One question to a Claude model, with page photographs, through the Claude Code command line."""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from metryki.ksiega import odczytaj_json


class LimitReached(RuntimeError):
    """The plan has no room left; the run stops and can be started again later."""


class BadAnswer(ValueError):
    """The model answered with something that is not the asked JSON."""


@dataclass
class Odpowiedz:
    tresc: dict
    model: str
    tokeny_wejscia: int
    tokeny_wyjscia: int
    koszt_usd: float
    sekundy: float


def _content(pages: list[tuple[int, Path]]) -> list[dict]:
    blocks: list[dict] = []
    for number, path in pages:
        data = base64.b64encode(path.read_bytes()).decode()
        blocks.append({"type": "text", "text": f"Page {number}:"})
        blocks.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data}})
    return blocks


def _parse(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise BadAnswer(text[:300])
    try:
        return odczytaj_json(match[0])
    except json.JSONDecodeError as error:
        raise BadAnswer(f"{error}: {text[:200]}") from error


def zapytaj(instruction: str, pages: list[tuple[int, Path]], model: str, effort: str) -> Odpowiedz:
    command = ["claude", "-p", "--model", model, "--effort", effort, "--tools", "", "--setting-sources", ""]
    command += ["--strict-mcp-config", "--no-session-persistence", "--system-prompt", instruction]
    command += ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
    question = json.dumps({"type": "user", "message": {"role": "user", "content": _content(pages)}}) + "\n"
    start = time.time()
    # Claude Code lists every file of its folder at start, so it gets an empty one
    empty = tempfile.mkdtemp(prefix="metryki-")
    try:
        done = subprocess.run(
            command,
            input=question,
            capture_output=True,
            encoding="utf-8",
            cwd=empty,
            env=os.environ | {"DISABLE_PROMPT_CACHING": "1"},  # every page is sent once, a cache would only cost
            timeout=1200,
        )
    finally:
        shutil.rmtree(empty, ignore_errors=True)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    results = [event for event in events if event.get("type") == "result"]
    text = results[-1].get("result", "") if results else done.stdout[-500:] + done.stderr[-500:]
    if not results or results[-1].get("is_error"):
        if re.search(r"limit|quota|429|credit", text, re.I):
            raise LimitReached(text[:300])
        raise BadAnswer(text[:300])
    used = results[-1]["modelUsage"]
    answered = model
    if model not in used:
        raise BadAnswer(f"{model} did not answer, only {list(used)}: {text[:300]}")
    spent = used[answered]
    tokens_in = spent["inputTokens"] + spent["cacheReadInputTokens"] + spent["cacheCreationInputTokens"]
    return Odpowiedz(_parse(text), answered, tokens_in, spent["outputTokens"], spent["costUSD"], time.time() - start)
