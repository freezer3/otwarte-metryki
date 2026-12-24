"""Second pass: word-for-word reading of every page with entries."""

from __future__ import annotations

import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

from metryki import commons
from metryki.ksiega import Ksiega, write_json, zadania
from metryki.model import BadAnswer, LimitReached, Odpowiedz, zapytaj

MODEL, EFFORT = "claude-opus-5-6", "low"
ATTEMPTS = 3
INSTRUCTION = Path(__file__).with_name("instrukcja.md").read_text(encoding="utf-8")
KEYS = {"typ", "nr", "str", "margines", "kolumny", "tekst", "data", "data_aktu", "miejsce", "osoby", "uwagi"}
TEXTS = KEYS - {"str", "kolumny", "tekst", "osoby"}
DATE = re.compile(r"(\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))?")


def _bledy_wpisu(entry: object, pages: list[int]) -> list[str]:
    if not isinstance(entry, dict) or set(entry) != KEYS:
        return ["złe pola"]
    problems = []
    if not all(isinstance(entry[key], str) for key in TEXTS):
        problems.append("pole nie jest tekstem")
    elif entry["typ"] not in ("U", "M", "Z"):
        problems.append("typ ma być U, M albo Z")
    elif not (DATE.fullmatch(entry["data"]) and DATE.fullmatch(entry["data_aktu"])):
        problems.append("data ma mieć postać RRRR-MM-DD")
    if not all(_teksty(entry[key]) for key in ("kolumny", "tekst")):
        problems.append("kolumny i tekst mają być listami tekstów")
    if not isinstance(entry["str"], list) or not entry["str"] or not all(page in pages for page in entry["str"]):
        problems.append("zły numer strony")
    people = entry["osoby"]
    if not isinstance(people, list) or not all(_teksty(person) and len(person) == 7 for person in people):
        problems.append("osoby mają być listą list po 7 tekstów")
    return problems


def _teksty(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(part, str) for part in value)


def bledy_formatu(content: object, pages: list[int]) -> list[str]:
    """Reasons why an answer cannot be stored. An empty list means the shape is right, not that the reading is."""
    if not isinstance(content, dict) or not isinstance(content.get("wpisy"), list):
        return ["brak listy wpisów"]
    problems = [] if isinstance(content.get("inne"), str) else ["pole inne ma być tekstem"]
    for number, entry in enumerate(content["wpisy"], 1):
        problems += [f"wpis {number} z kolei: {problem}" for problem in _bledy_wpisu(entry, pages)]
    return problems


def przeczytaj(book: Ksiega, pages: list[int], model: str = MODEL, effort: str = EFFORT) -> Odpowiedz:
    heading = f"{INSTRUCTION}\nThis book: {book.parafia}, year {book.rok}.\n"
    pictures = [(page, commons.powiekszona(book, page)) for page in pages]
    for attempt in range(ATTEMPTS):
        try:
            answer = zapytaj(heading, pictures, model, effort)
        except BadAnswer as error:
            problem = str(error)
            continue
        problems = bledy_formatu(answer.tresc, pages)
        if not problems:
            return answer
        problem = f"próba {attempt + 1}: {'; '.join(problems[:3])}"
    raise BadAnswer(f"{book.id} {pages}: {problem}")


def sciezka(book: Ksiega, pages: list[int]) -> Path:
    return book.folder / "odczyt" / f"{pages[0]:03}.json"


def czytaj_ksiege(
    book: Ksiega, workers: int, report: Callable[[str], None], model: str = MODEL, effort: str = EFFORT
) -> int:
    """Reads what is missing. Returns the number of page groups that failed three times."""
    jobs = [pages for pages in zadania(book.mapa()) if not sciezka(book, pages).exists()]
    if not jobs:
        return 0
    commons.pobierz(book)
    failed = 0
    with ThreadPoolExecutor(workers) as pool:
        running = {pool.submit(przeczytaj, book, pages, model, effort): pages for pages in jobs}
        for done, future in enumerate(as_completed(running), 1):
            pages = running[future]
            try:
                answer = future.result()
            except LimitReached:
                pool.shutdown(cancel_futures=True)
                raise
            except BadAnswer as error:
                failed += 1
                report(f"NIEUDANE {error}")
                continue
            reader = {"model": answer.model, "effort": effort, "dnia": date.today().isoformat()}
            write_json(sciezka(book, pages), {"strony": pages, "czytal": reader, **answer.tresc})
            report(
                f"{book.id} {done}/{len(jobs)} str. {pages} wpisów {len(answer.tresc['wpisy'])} ${answer.koszt_usd:.3f}"
            )
    return failed
