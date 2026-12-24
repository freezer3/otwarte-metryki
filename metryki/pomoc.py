"""One small batch for a helper: free pages, their pictures, and the way back to the collection."""

from __future__ import annotations

import json
import random
import re
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

from metryki import commons, ksiega, sprawdz
from metryki.czytaj import INSTRUCTION, sciezka
from metryki.ksiega import Ksiega

REPO = "freezer3/otwarte-metryki"
BATCH = Path("paczka")
RESERVED = Path("zajete.txt")
NEAREST = 60
CLAIM = re.compile(r"([a-z0-9-]+-\d{4}):\s*(\d{3}(?:\s*,\s*\d{3})*)")


def zajete_w_tytulach(titles: list[str]) -> set[tuple[str, int]]:
    """Page groups named in titles of open pull requests: 'odczyt grodek-podolski-1887: 041, 043'."""
    claims = set()
    for title in titles:
        for book, pages in CLAIM.findall(title):
            claims |= {(book, int(page)) for page in re.findall(r"\d+", pages)}
    return claims


def _otwarte_zmiany() -> list[str]:
    address = f"https://api.github.com/repos/{REPO}/pulls?state=open&per_page=100"
    try:
        with urllib.request.urlopen(urllib.request.Request(address, headers=commons.CLIENT), timeout=30) as answer:
            return [change["title"] for change in json.load(answer)]
    except (OSError, ValueError) as error:
        print(f"Note: could not read open pull requests ({error}). Someone may already be reading the same pages.")
        return []


def wolne(claimed: set[tuple[str, int]]) -> list[tuple[Ksiega, list[int]]]:
    reserved = RESERVED.read_text(encoding="utf-8").split() if RESERVED.exists() else []
    return [
        (book, pages)
        for book in ksiega.wszystkie()
        if book.id not in reserved
        for pages in ksiega.zadania(book.mapa())
        if not sciezka(book, pages).exists() and (book.id, pages[0]) not in claimed
    ]


def pomoz(count: int) -> None:
    """Prints everything an agent needs. The random choice keeps two helpers apart without any reservation."""
    free = wolne(zajete_w_tytulach(_otwarte_zmiany()))[:NEAREST]
    if not free:
        raise SystemExit("No free pages now. See 'Adding a book' in AGENTS.md.")
    chosen = random.sample(free, min(count, len(free)))
    print("Read this instruction first, it holds for every page group below.\n\n" + INSTRUCTION)
    for book, pages in chosen:
        name = f"{book.id}-{pages[0]:03}"
        print(f"\n=== {name}: {book.parafia}, year {book.rok} ===")
        for page in pages:
            picture = commons.zdjecie_gotowe(book, page, BATCH / f"{name}-page{page}.jpg")
            print(f"Page {page}: {picture.resolve()}")
        print(f"Write the JSON answer to: {(BATCH / f'{name}.json').resolve()}")
        print(f"Then run: python3 -m metryki oddaj {name} --model YOUR-EXACT-MODEL-ID")


def oddaj(name: str, model: str, effort: str) -> None:
    """Checks an answer, stores it in the collection and says how to send it."""
    book_id, _, first = name.rpartition("-")
    if not (ksiega.KSIEGI / book_id / "ksiega.json").exists() or not first.isdigit():
        raise SystemExit(f"{name}: no such page group. Use the name printed by 'pomoz'.")
    book = ksiega.wczytaj(book_id)
    pages = next((group for group in ksiega.zadania(book.mapa()) if group[0] == int(first)), None)
    if pages is None:
        raise SystemExit(f"{name}: no such page group. Use the name printed by 'pomoz'.")
    source, target = BATCH / f"{name}.json", sciezka(book, pages)
    try:
        answer = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"{source}: {error}") from None
    if not isinstance(answer, dict) or set(answer) != {"wpisy", "inne"}:
        raise SystemExit(f'{source}: the file must hold exactly {{"wpisy": [...], "inne": "..."}}')
    reading = {"strony": pages, "czytal": {"model": model, "effort": effort, "dnia": date.today().isoformat()}}
    reading |= answer
    if problems := sprawdz.bledy_odczytu(book, pages, reading):
        raise SystemExit("Not stored. Fix and run again:\n" + "\n".join(problems))
    ksiega.write_json(target, reading)
    print(f"Stored {len(answer['wpisy'])} entries in {target}")
    if notes := sprawdz.uwagi_wpisow(book, answer["wpisy"]):
        print("Look at these places in the picture again:\n" + "\n".join(notes))
    title = f"odczyt {book_id}: {pages[0]:03}"
    print(f'Next: section "Send it" in AGENTS.md. Pull request title: {title}')
