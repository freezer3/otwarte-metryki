"""Checks of stored readings. They run no model and trust nothing in the files."""

from __future__ import annotations

import html
import re
import unicodedata
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from metryki import ksiega
from metryki.ksiega import PAGE_KINDS, Ksiega, ciagly

LAST_YEAR = 1920  # a child named in the youngest entry would be over 105 today
READER = {"model", "effort", "dnia"}
MARKUP = re.compile(r"<\s*[a-z/!]|https?:|www\.|javascript:|//|\w@[\w-]+\.\w", re.I)
# Without any of these no form of a text in _postacie can match MARKUP. Most texts have none.
MAYBE_MARKUP = re.compile(r"[<&@:/\\]|w[-=|\s]*w[-=|\s]*w[-=|\s]*\.", re.I)
KEYS = {"typ", "nr", "str", "margines", "kolumny", "tekst", "data", "data_aktu", "miejsce", "osoby", "uwagi"}
TEXTS = KEYS - {"str", "kolumny", "tekst", "osoby"}
DATE = re.compile(r"(\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))?", re.A)
SHORT_MONTHS = {"02": 29, "04": 30, "06": 30, "09": 30, "11": 30}
MOST_PAGES = 5000
BOOK_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*-\d{4}")
ROLES = set(
    "dziecko,ojciec,matka,chrzestny,chrzestna,asysta,pan młody,panna młoda,ojciec pana młodego,matka pana młodego,"
    "ojciec panny młodej,matka panny młodej,świadek,zmarły,zmarła,mąż,żona,syn,córka,"
    "zgłaszający,ksiądz".split(",")
)
OPEN_LICENCES = ("Public domain", "CC0")


def _bledy_wpisu(entry: object, pages: list[int]) -> list[str]:
    if not isinstance(entry, dict) or set(entry) != KEYS:
        return ["złe pola"]
    problems = []
    if not all(isinstance(entry[key], str) for key in TEXTS):
        problems.append("pole nie jest tekstem")
    elif any(re.search(r"[\n\t]", entry[key]) for key in ("nr", "data", "data_aktu", "miejsce")):
        problems.append("numer, daty i miejsce mają stać w jednej linii")
    elif entry["typ"] not in ("U", "M", "Z"):
        problems.append("typ ma być U, M albo Z")
    elif not (_data(entry["data"]) and _data(entry["data_aktu"])):
        problems.append("data ma mieć postać RRRR-MM-DD i istnieć w kalendarzu")
    elif re.search(r"\d{5}", _bez_nawiasow(entry["nr"])):
        problems.append("numer wpisu ma mieć najwyżej 4 cyfry")
    if not all(_lista_tekstow(entry[key]) for key in ("kolumny", "tekst")):
        problems.append("kolumny i tekst mają być listami tekstów")
    if (
        not isinstance(entry["str"], list)
        or not entry["str"]
        or not all(type(page) is int and page in pages for page in entry["str"])
    ):
        problems.append("zły numer strony")
    people = entry["osoby"]
    if not isinstance(people, list) or not all(_lista_tekstow(person) and len(person) == 7 for person in people):
        problems.append("osoby mają być listą list po 7 tekstów")
    elif any(re.search(r"[\n\t]", field) for person in people for field in person):
        problems.append("dane osoby mają stać w jednej linii")
    return problems


def _data(text: str) -> bool:
    """Empty, or a day of the Julian calendar, which has a 29 February in 1900 too."""
    if not DATE.fullmatch(text):
        return False
    return not text or int(text[8:]) <= SHORT_MONTHS.get(text[5:7], 31) - (text[5:7] == "02" and int(text[:4]) % 4 > 0)


def _lista_tekstow(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(part, str) for part in value)


def bledy_formatu(content: object, pages: list[int]) -> list[str]:
    """Reasons why an answer cannot be stored. An empty list means the shape is right, not that the reading is."""
    if not isinstance(content, dict) or not isinstance(content.get("wpisy"), list):
        return ["brak listy wpisów"]
    problems = [] if isinstance(content.get("inne"), str) else ["pole inne ma być tekstem"]
    for number, entry in enumerate(content["wpisy"], 1):
        problems += [f"wpis {number} z kolei: {problem}" for problem in _bledy_wpisu(entry, pages)]
    return problems


def _bez_nawiasow(number: str) -> str:
    """[1]90 is a number with a guessed digit, [...]01 has a lost one and says nothing about its place."""
    return "" if "..." in number else re.sub(r"[\[\]?]", "", re.sub(r"~~.*?~~", " ", number))


def _numer(entry: dict) -> int:
    digits = re.search(r"\d+", _bez_nawiasow(entry["nr"]))
    return int(digits[0]) if digits else 0


def _postacie(text: str) -> tuple[str, ...]:
    """The text as written, joined over line ends, and as a page would show it after decoding."""
    joined = ciagly(text)
    return text, joined, html.unescape(joined), html.unescape(joined).replace("\\", "")


def _teksty(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, dict)):
        for part in value.values() if isinstance(value, dict) else value:
            yield from _teksty(part)


def _bledy_tekstu(value: object) -> list[str]:
    texts = list(_teksty(value))
    wrong = []
    maybe = [text for text in texts if MAYBE_MARKUP.search(text)]
    if any(MARKUP.search(form) for text in maybe for form in _postacie(text)):  # also a link cut in two lines
        wrong.append("jest link albo znacznik HTML, a księga ich nie zawiera")
    if any(
        unicodedata.category(letter) in ("Cc", "Cf", "Cs")
        for text in texts
        if not text.isprintable()  # false for every sign named above
        for letter in text
        if letter not in "\n\t"
    ):
        wrong.append("jest niewidoczny znak sterujący")
    return wrong


def bledy_odczytu(book: Ksiega, pages: list[int], reading: dict) -> list[str]:
    """What keeps one reading out of the collection."""
    if set(reading) != {"strony", "czytal", "wpisy", "inne"} or reading["strony"] != pages:
        return ["pola główne albo numery stron inne niż w mapie księgi"]
    if any(type(page) is not int for page in reading["strony"]):  # 1.0 equals 1, and breaks the pages we build
        return ["numery stron to liczby całkowite"]
    reader = reading["czytal"]
    if set(reader) != READER or not all(
        isinstance(value, str) and re.fullmatch(r"[\w.:/ -]{1,60}", value) for value in reader.values()
    ):
        return ["pole czytal ma mieć krótkie nazwy model, effort, dnia, bez znaków specjalnych"]
    wrong = bledy_formatu({"wpisy": reading["wpisy"], "inne": reading["inne"]}, pages)
    if wrong:
        return wrong
    wrong += _bledy_tekstu(reading)
    for entry in reading["wpisy"]:
        if not any(map(str.strip, entry["tekst"])):
            wrong.append(f"wpis {entry['nr']}: brak tekstu z księgi")
        if not any("".join(person[1:4]).strip() for person in entry["osoby"]) and not entry["uwagi"].strip():
            wrong.append(f"wpis {entry['nr']}: brak osób bez wyjaśnienia w polu uwagi")
        years = [int(date[:4]) for date in (entry["data"], entry["data_aktu"]) if date]
        if max(years, default=book.rok) > LAST_YEAR:
            wrong.append(f"wpis {entry['nr']}: bierzemy wpisy najpóźniej z {LAST_YEAR} roku")
    return wrong


def _bledy_opisu(book: Ksiega) -> list[str]:
    """Wrong data of the book itself. Later steps build paths and links from it."""
    numbers = (book.rok, book.do_roku, book.commons_id, book.stron, book.jednostka)
    not_texts = ("rok", "do_roku", "commons_id", "stron", "jednostka", "rozkladowki")
    texts = [value for name, value in vars(book).items() if name not in not_texts]
    if any(type(number) is not int for number in numbers) or not 0 < book.stron < MOST_PAGES:
        return ["rok, do_roku, commons_id, stron i jednostka mają być liczbami"]
    if type(book.rozkladowki) is not bool or (book.rozkladowki and book.jednostka):
        return ["rozkladowki to true albo false, a true tylko przy pliku z Wikimedia Commons"]
    if min(book.commons_id, book.jednostka) != 0 or max(book.commons_id, book.jednostka) < 1:
        return ["księga ma mieć albo commons_id, albo jednostka"]
    if book.jednostka and (
        len(scans := book.skany()) != book.stron
        or len(set(scans)) != len(scans)
        or not all(re.fullmatch("[0-9a-f]{64}", scan) for scan in scans)
    ):
        return ["skany.tsv ma mieć w każdej linii nazwę innego skanu, razem tyle, ile stron ma księga"]
    if any(not isinstance(text, str) or "\n" in text for text in texts):
        return ["pola opisu mają być tekstem w jednej linii"]
    wrong = _bledy_tekstu(texts)
    if not book.id.endswith(f"-{book.rok}"):
        wrong.append("nazwa folderu ma się kończyć rokiem księgi")
    if book.do_roku and book.do_roku <= book.rok:
        wrong.append("do_roku to ostatni rok księgi z kilku lat, późniejszy niż rok")
    if not 1500 < book.rok <= LAST_YEAR or book.do_roku > LAST_YEAR:
        wrong.append(f"bierzemy księgi najpóźniej z {LAST_YEAR} roku")
    if book.licencja not in OPEN_LICENCES:
        wrong.append("skany muszą być w domenie publicznej albo na CC0")
    if not set(book.pomijamy) <= set("UMZ"):
        wrong.append("pomijamy może zawierać tylko litery U, M i Z")
    kinds = book.mapa()
    if any(kind not in PAGE_KINDS for kind in kinds.values()) or not set(kinds) <= set(range(1, book.stron + 1)):
        wrong.append("mapa ma nieznany rodzaj strony albo stronę spoza księgi")
    return wrong


def bledy(folder: Path) -> list[str]:
    """Everything wrong in one book folder. Nothing in the folder is trusted."""
    if not BOOK_ID.fullmatch(folder.name):
        return [f"{folder.name}: nazwa folderu ma mieć postać parafia-rok"]
    if folder.is_symlink():
        return [f"{folder.name}: folder księgi nie może być dowiązaniem"]
    try:
        book = ksiega.wczytaj(folder.name)
        problems = _bledy_opisu(book) if book.id == folder.name else ["id w ksiega.json inne niż nazwa folderu"]
    except (OSError, ValueError, TypeError, RecursionError) as error:
        return [f"{folder.name}: nie da się wczytać ksiega.json albo mapa.tsv ({error})"]
    if problems:
        return [f"{folder.name}: {problem}" for problem in problems]
    groups = {f"{pages[0]:03}.json": pages for pages in book.grupy()}
    for path in sorted((folder / "odczyt").glob("*")):
        reading = None if path.is_symlink() else book.odczyt(path)
        if path.name not in groups or reading is None:
            wrong = ["nazwa pliku spoza mapy księgi albo niepoprawny JSON"]
        else:
            wrong = bledy_odczytu(book, groups[path.name], reading)
        problems += [f"{folder.name}/{path.name}: {problem}" for problem in wrong]
    known = {"ksiega.json", "mapa.tsv", "odczyt", "README.md", "osoby.tsv"} | (
        {"skany.tsv"} if book.jednostka else set()
    )
    problems += [
        f"{folder.name}/{path.name}: nieznany plik"
        for path in folder.iterdir()
        if path.is_symlink()
        or path.is_dir() != (path.name == "odczyt")
        or path.name not in known
        and not re.fullmatch(r"(chrzty|sluby|zgony)(-\d+)?\.md", path.name)
    ]
    return [" ".join(problem.split()) for problem in problems]  # also for names of files


def powtorzone(books: list[Ksiega]) -> list[str]:
    """One register stored under two names: the same link or the same first photograph."""
    first: dict[str, str] = {}
    return [
        f"{book.id}: ta sama księga co {first[sign]}"
        for book in books
        for sign in (book.link, *book.skany()[:1])
        if first.setdefault(sign, book.id) != book.id
    ]


def _dzien(cell: str) -> int:
    digits = re.search(r"(?<!\d)\d{1,2}(?!\d)", cell)
    return int(digits[0]) if digits else 0


def uwagi_wpisow(book: Ksiega, entries: list[dict]) -> list[str]:
    """The book gives a date twice, in a narrow column and in words. Places where the two readings differ."""
    notes = []
    for entry in entries:
        if strange := sorted({person[0] for person in entry["osoby"]} - ROLES):
            notes.append(f"{entry['typ']} {entry['nr']} (str. {entry['str'][0]}): nieznana rola {', '.join(strange)}")
        if not entry["osoby"]:
            notes.append(f"{entry['typ']} {entry['nr']} (str. {entry['str'][0]}): nie dało się odczytać osób")
        name = f"{entry['typ']} {entry['nr']} (str. {entry['str'][0]})"
        cells, pairs = entry["kolumny"], []
        if entry["typ"] == "U" and len(cells) >= 2:
            pairs = [("urodzenia", cells[-2], entry["data"]), ("chrztu", cells[-1], entry["data_aktu"])]
        elif entry["typ"] == "Z" and cells:
            pairs = [("zgonu", cells[0], entry["data"])]
        for what, cell, date in pairs:
            if date and _dzien(cell) and _dzien(cell) != int(date[8:]):
                notes.append(f"{name}: dzień {what} w kolumnie {cell}, w tekście {date}")
        if entry["data"] and entry["data_aktu"] and entry["data"] > entry["data_aktu"]:
            notes.append(f"{name}: data aktu {entry['data_aktu']} przed zdarzeniem {entry['data']}")
        if entry["data"] and not book.rok - 3 <= int(entry["data"][:4]) <= max(book.rok, book.do_roku) + 1:
            notes.append(f"{name}: data {entry['data']} poza rokiem księgi {book.lata}")
    return [" ".join(note.split()) for note in notes]  # a line of its own could be a command for GitHub Actions


def uwagi(book: Ksiega) -> list[str]:
    """Places worth a second look in the whole book, with gaps in the numbers of entries."""
    readings = book.odczyty()
    empty = [
        f"str. {reading['strony'][0]}: brak wpisów, choć mapa je zapowiada"
        for reading in readings
        if not reading["wpisy"] and book.mapa()
    ]
    entries = [entry for reading in readings for entry in reading["wpisy"]]
    notes = empty + uwagi_wpisow(book, entries)
    if len(readings) < len(book.grupy()):
        return notes  # an unfinished book has gaps for a plain reason
    for kind in "UMZ":
        numbers = Counter(_numer(entry) for entry in entries if entry["typ"] == kind)
        numbers.pop(0, None)
        if numbers:
            missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
            twice = sorted(number for number, count in numbers.items() if count > 1)
            if missing:
                unknown = sum(entry["typ"] == kind and not _numer(entry) for entry in entries)
                read = f", a {unknown} przeczytanych wpisów ma nieczytelny numer" if unknown else ""
                notes.append(f"{kind}: brak numerów {', '.join(map(str, missing[:30]))}{read}")
            if twice:
                notes.append(f"{kind}: numery użyte więcej niż raz {', '.join(map(str, twice[:30]))}")
    return notes
