"""Checks of stored readings. They run no model and trust nothing in the files."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator

from metryki.czytaj import bledy_formatu
from metryki.ksiega import Ksiega, zadania

LAST_YEAR = 1920  # a child named in the youngest entry would be over 105 today
READER = {"model", "effort", "dnia"}
MARKUP = re.compile(r"<\s*[a-zA-Z/!]|https?:|javascript:|\[[^\]]*\]\(")


def _numer(entry: dict) -> int:
    digits = re.match(r"\s*(\d+)", entry["nr"])
    return int(digits[1]) if digits else 0


def _teksty(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, dict)):
        for part in value.values() if isinstance(value, dict) else value:
            yield from _teksty(part)


def bledy_odczytu(book: Ksiega, pages: list[int], reading: dict) -> list[str]:
    """What keeps one reading out of the collection."""
    if set(reading) != {"strony", "czytal", "wpisy", "inne"} or reading["strony"] != pages:
        return ["pola główne albo numery stron inne niż w mapie księgi"]
    reader = reading["czytal"]
    if set(reader) != READER or not all(isinstance(value, str) and value for value in reader.values()):
        return ["pole czytal ma mieć niepuste teksty model, effort, dnia"]
    wrong = bledy_formatu({"wpisy": reading["wpisy"], "inne": reading["inne"]}, pages)
    if wrong:
        return wrong
    if any(MARKUP.search(text) for text in _teksty(reading)):
        wrong.append("w tekście jest link albo znacznik HTML, a księga ich nie zawiera")
    for entry in reading["wpisy"]:
        if not any(entry["tekst"]):
            wrong.append(f"wpis {entry['nr']}: brak tekstu z księgi")
        if not entry["osoby"]:
            wrong.append(f"wpis {entry['nr']}: brak osób")
        years = [int(date[:4]) for date in (entry["data"], entry["data_aktu"]) if date]
        if max(years, default=book.rok) > LAST_YEAR:
            wrong.append(f"wpis {entry['nr']}: bierzemy wpisy najpóźniej z {LAST_YEAR} roku")
    return wrong


def bledy(book: Ksiega) -> list[str]:
    problems = []
    groups = {f"{pages[0]:03}.json": pages for pages in zadania(book.mapa())}
    for path in sorted((book.folder / "odczyt").glob("*")):
        reading = book.odczyt(path)
        if path.name not in groups or reading is None:
            wrong = ["nazwa pliku spoza mapy księgi albo niepoprawny JSON"]
        else:
            wrong = bledy_odczytu(book, groups[path.name], reading)
        problems += [f"{book.id}/{path.name}: {problem}" for problem in wrong]
    return problems


def _dzien(cell: str) -> int:
    digits = re.search(r"\d+", cell)
    return int(digits[0]) if digits else 0


def uwagi_wpisow(book: Ksiega, entries: list[dict]) -> list[str]:
    """The book gives a date twice, in a narrow column and in words. Places where the two readings differ."""
    notes = []
    for entry in entries:
        name = f"{entry['typ']} {entry['nr']} (str. {entry['str'][0]})"
        cells, pairs = entry["kolumny"], []
        if entry["typ"] == "U" and len(cells) >= 4:
            pairs = [("urodzenia", cells[-2], entry["data"]), ("chrztu", cells[-1], entry["data_aktu"])]
        elif entry["typ"] == "Z" and cells:
            pairs = [("zgonu", cells[0], entry["data"])]
        for what, cell, date in pairs:
            if date and _dzien(cell) and _dzien(cell) != int(date[8:]):
                notes.append(f"{name}: dzień {what} w kolumnie {cell}, w tekście {date}")
        if entry["data"] and entry["data_aktu"] and entry["data"] > entry["data_aktu"]:
            notes.append(f"{name}: data aktu {entry['data_aktu']} przed zdarzeniem {entry['data']}")
        if entry["data"] and not book.rok - 3 <= int(entry["data"][:4]) <= book.rok + 1:
            notes.append(f"{name}: data {entry['data']} poza rokiem księgi {book.rok}")
    return notes


def uwagi(book: Ksiega) -> list[str]:
    """Places worth a second look in the whole book, with gaps in the numbers of entries."""
    readings = book.odczyty()
    entries = [entry for reading in readings for entry in reading["wpisy"]]
    notes = uwagi_wpisow(book, entries)
    if len(readings) < len(zadania(book.mapa())):
        return notes  # an unfinished book has gaps for a plain reason
    for kind in "UMZ":
        numbers = Counter(_numer(entry) for entry in entries if entry["typ"] == kind)
        numbers.pop(0, None)
        if numbers:
            missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
            twice = sorted(number for number, count in numbers.items() if count > 1)
            if missing:
                notes.append(f"{kind}: brak numerów {', '.join(map(str, missing[:30]))}")
            if twice:
                notes.append(f"{kind}: numery użyte więcej niż raz {', '.join(map(str, twice[:30]))}")
    return notes
