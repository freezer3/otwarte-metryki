"""Second pass: word-for-word reading of every page with entries."""

from __future__ import annotations

import subprocess
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

from metryki import commons, sprawdz
from metryki.ksiega import Ksiega, write_json
from metryki.model import BadAnswer, LimitReached, Odpowiedz, zapytaj

MODEL, EFFORT = "claude-opus-5-6", "low"
ATTEMPTS = 3
INSTRUCTION = Path(__file__).with_name("instrukcja.md").read_text(encoding="utf-8")


def przeczytaj(book: Ksiega, pages: list[int], model: str, effort: str) -> tuple[dict, Odpowiedz]:
    """One page group as a reading ready to store. It passes the same check as a stranger's contribution."""
    heading = f"{INSTRUCTION}\nThis book: {book.parafia}, year {book.lata}.\n"
    pictures = [(page, commons.powiekszona(book, page)) for page in pages]
    problem = ""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            answer = zapytaj(heading, pictures, model, effort)
        except (BadAnswer, subprocess.TimeoutExpired) as error:
            problem = f"próba {attempt}: {str(error)[:300]}"
            continue
        reader = {"model": answer.model, "effort": effort, "dnia": date.today().isoformat()}
        reading = {**answer.tresc, "strony": pages, "czytal": reader}
        problems = sprawdz.bledy_odczytu(book, pages, reading)
        if not problems:
            return {key: reading[key] for key in ("strony", "czytal", "wpisy", "inne")}, answer
        problem = f"próba {attempt}: {'; '.join(problems[:3])}"
    raise BadAnswer(problem)


def sciezka(book: Ksiega, pages: list[int]) -> Path:
    return book.folder / "odczyt" / f"{pages[0]:03}.json"


def czytaj_ksiege(
    book: Ksiega, jobs: list[list[int]], workers: int, report: Callable[[str], None], model: str, effort: str
) -> int:
    """Reads page groups and stores each one at once. Returns how many failed. A plan limit stops the rest."""
    if not jobs:
        return 0
    commons.pobierz(book)
    limit = threading.Event()

    def read(pages: list[int]) -> str:
        if limit.is_set():
            return ""
        try:
            reading, answer = przeczytaj(book, pages, model, effort)
        except LimitReached:
            limit.set()
            raise
        write_json(sciezka(book, pages), reading)
        return f"wpisów {len(reading['wpisy'])} ${answer.koszt_usd:.3f}"

    failed, stopped = 0, None
    with ThreadPoolExecutor(workers) as pool:
        running = {pool.submit(read, pages): pages for pages in jobs}
        try:
            for done, future in enumerate(as_completed(running), 1):
                name = f"{book.id} {done}/{len(jobs)} str. {running[future]}"
                try:
                    if told := future.result():
                        report(f"{name} {told}")
                except LimitReached as error:
                    stopped = error
                except Exception as error:  # one bad page never costs the others
                    failed += 1
                    report(f"NIEUDANE {name}: {type(error).__name__} {error}")
        finally:
            pool.shutdown(cancel_futures=True)
    if stopped:
        raise stopped
    return failed
