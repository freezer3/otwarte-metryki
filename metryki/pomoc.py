"""One small batch for a helper: free pages, their pictures, and the way back to the collection."""

from __future__ import annotations

import json
import random
import re
import urllib.request
from collections.abc import Iterator
from datetime import date
from pathlib import Path

from metryki import commons, ksiega, sprawdz
from metryki.czytaj import INSTRUCTION, sciezka
from metryki.katalog import pasuje
from metryki.ksiega import Ksiega

REPO = "freezer3/otwarte-metryki"
BATCH = Path("paczka")
RESERVED = Path("zajete.txt")
MANY = 500  # below this the last Polish groups would go to many helpers at the same time
EACH = 100  # and a big batch needs that many groups to choose from for each one it takes
CHANGE_PAGES = 10  # a hundred open pull requests each
CLAIM = re.compile(r"([a-z0-9-]+-\d{4}):\s*(całość|\d{3,}(?:\s*,\s*\d{3,})*)")
WHOLE = 0  # stands for every page group of a book


def zajete_w_tytulach(titles: list[str]) -> set[tuple[str, int]]:
    """Groups named in titles of open pull requests: 'odczyt wies-1887: 041, 043' or 'odczyt wies-1887: całość'."""
    claims = set()
    for title in titles:
        for book, pages in CLAIM.findall(title):
            claims |= {(book, int(page)) for page in re.findall(r"\d+", pages)} or {(book, WHOLE)}
    return claims


def _pobierz(address: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(address, headers=commons.CLIENT), timeout=30) as answer:
        return answer.read()


def _tytuly() -> Iterator[str]:
    """Titles of the open pull requests."""
    for page in range(1, CHANGE_PAGES + 1):
        address = f"https://api.github.com/repos/{REPO}/pulls?state=open&per_page=100&page={page}"
        found = json.loads(_pobierz(address))
        yield from (change["title"] for change in found)
        if len(found) < 100:
            break


def otwarte_zmiany() -> set[tuple[str, int]]:
    titles: list[str] = []
    try:
        titles.extend(_tytuly())
    except (OSError, ValueError) as error:
        print(f"Note: could not read open pull requests ({error}). Someone may already be reading the same pages.")
    return zajete_w_tytulach(titles)


def _juz_przyjety(book: Ksiega, pages: list[int]) -> bool:
    """True when the collection got this reading after this copy of it was downloaded."""
    try:
        _pobierz(f"https://raw.githubusercontent.com/{REPO}/main/{sciezka(book, pages).as_posix()}")
    except OSError:
        return False
    return True


def nieprzeczytane(book: Ksiega, claimed: set[tuple[str, int]]) -> list[list[int]]:
    if (book.id, WHOLE) in claimed:
        return []
    return [p for p in book.grupy() if not sciezka(book, p).exists() and (book.id, p[0]) not in claimed]


def zarezerwowane() -> list[str]:
    return RESERVED.read_text(encoding="utf-8").split() if RESERVED.exists() else []


def wolne(claimed: set[tuple[str, int]]) -> list[tuple[Ksiega, list[int]]]:
    books = [book for book in ksiega.wszystkie() if book.id not in zarezerwowane()]
    return [(book, pages) for book in books for pages in nieprzeczytane(book, claimed)]


def stan_roboty() -> str:
    """How much is left to read, so that new registers are added before it runs out."""
    unread = wolne(set())
    try:
        free = wolne(zajete_w_tytulach(list(_tytuly())))
        claimed = str(len(unread) - len(free))
    except (OSError, ValueError) as error:
        free, claimed = unread, f"nie wiadomo, GitHub nie odpowiada ({error})"
    polish = sum(book.jednostka > 0 for book, _ in free)
    return (
        f"Wolne grupy stron: {len(free)}, księgi: {len({book.id for book, _ in free})}\n"
        f"Z polskich archiwów: {polish}, z Wikimedia Commons: {len(free) - polish}\n"
        f"Zajęte w otwartych zmianach: {claimed}"
    )


def pomoz(count: int, where: str = "") -> None:
    """Prints everything an agent needs. The random choice keeps two helpers apart without any reservation."""
    free = wolne(otwarte_zmiany())
    if where:  # "Leszno" is the town first, and only then the parish "na Lesznie" in Warsaw
        exact = [pair for pair in free if pair[0].id == where]
        town = [pair for pair in free if pasuje(where, pair[0].miejscowosc, pair[0].lata, pair[0].tytul)]
        free = (
            exact
            or town
            or [pair for pair in free if pasuje(where, pair[0].nazwa_miejsca, pair[0].lata, pair[0].tytul)]
        )
    if not where:  # the registers from Polish archives come first
        polish = [(book, pages) for book, pages in free if book.jednostka]
        free = polish if len(polish) >= max(MANY, EACH * count) else free
    random.shuffle(free)
    chosen: list[tuple[Ksiega, list[int]]] = []
    while free and len(chosen) < count:
        candidate = free.pop()
        if not _juz_przyjety(*candidate):
            chosen.append(candidate)
    if not chosen:
        if where:
            raise SystemExit(f"No free pages of '{where}'. Look in the catalogue: python3 -m metryki katalog {where}")
        raise SystemExit("No free pages here. Run 'git pull' and try again, or see 'Adding a book' in AGENTS.md.")
    print("Read this instruction first, it holds for every page group below.\n\n" + INSTRUCTION)
    for book, pages in chosen:
        name = f"{book.id}-{pages[0]:03}"
        print(f"\n=== {name}: {book.parafia}, year {book.lata} ===")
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
    pages = next((group for group in book.grupy() if group[0] == int(first)), None)
    if pages is None:
        raise SystemExit(f"{name}: no such page group. Use the name printed by 'pomoz'.")
    source, target = BATCH / f"{name}.json", sciezka(book, pages)
    try:
        answer = ksiega.odczytaj_json(source.read_text(encoding="utf-8-sig"))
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
