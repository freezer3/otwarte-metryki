"""Files for people and for search, made only from the stored readings: lists, tables, website data."""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

from metryki import katalog, ksiega, parafie, pomoc, sprawdz
from metryki.ksiega import Ksiega, ciagly

SECTIONS = {"U": ("chrzty", "Chrzty"), "M": ("sluby", "Śluby"), "Z": ("zgony", "Zgony")}
EVENTS = {"U": ("ur.", "chrzest"), "M": ("ślub", ""), "Z": ("zm.", "pogrzeb")}
MAIN_ROLES = {"U": ("dziecko",), "M": ("pan młody", "panna młoda"), "Z": ("zmarły", "zmarła")}
COLUMNS = ["id", "typ", "data", "rola", "imie", "nazwisko", "panienskie", "wiek", "stan", "miejsce_osoby", "miejsce"]
COLUMNS += ["skan"]
SITE = Path("strona")
WWW = "https://freezer3.github.io/otwarte-metryki/"
STRON_W_PLIKU = 5  # pages of a book in one strona/dane/BOOK/N.json, the same number as in strona/strona.js
PART = 150  # entries in one file: GitHub does not show texts over 512 KB


def data_pl(date: str) -> str:
    return f"{int(date[8:])}.{date[5:7]}.{date[:4]}" if date else "?"


def wpisy(book: Ksiega) -> list[dict]:
    """Entries in the order of the book, each with a stable id and its reader."""
    entries, used = [], set()
    for reading in book.odczyty():
        for entry in reading["wpisy"]:
            number = re.sub(r"\W+", "", entry["nr"]) or "x"
            key = base = f"{entry['typ'].lower()}{entry['str'][0]}-{number}"
            suffix = 1
            while key in used:
                suffix += 1
                key = f"{base}-{suffix}"
            used.add(key)
            entries.append(entry | {"klucz": key, "czytal": reading["czytal"]["model"]})
    return entries


def glowni(entry: dict) -> list[list[str]]:
    found = [person for person in entry["osoby"] if person[0] in MAIN_ROLES[entry["typ"]]]
    return found or entry["osoby"][:1]


def nazwa(person: list[str]) -> str:
    _, first, last, maiden, *_ = person
    return " ".join(filter(None, [first, last, f"z d. {maiden}" if maiden else ""])) or "bez nazwiska"


def _osoba(person: list[str]) -> str:
    details = ", ".join(filter(None, person[4:]))
    return f"{person[0]}: {nazwa(person)}" + (f" ({details})" if details else "")


def _bez_znacznikow(text: str) -> str:
    """One line of text. ~~Crossed out~~ stays, three tildes would open a block of code."""
    return re.sub(r"([\\`*_<>#\[\]|&]|(?<=~~)~|~(?=~~))", r"\\\1", re.sub(r"\s+", " ", text))


def _wpis_md(book: Ksiega, entry: dict) -> str:
    main = glowni(entry)
    first, second = EVENTS[entry["typ"]]
    if book.jednostka and second:
        second = "akt"
    dates = f"{first} {data_pl(entry['data'])}"
    if second and entry["data_aktu"]:
        dates += f", {second} {data_pl(entry['data_aktu'])}"
    place = entry["miejsce"] or "bez miejscowości"
    scans = " ".join(f"[skan, str. {page}]({book.link_strony(page)})" for page in entry["str"])
    link = f"[na stronie]({WWW}#{book.id}/{entry['klucz']})"
    details = "; ".join(filter(None, (", ".join(filter(None, person[4:])) for person in main)))
    names = " i ".join(nazwa(person) for person in main) or "osoby nieczytelne"
    title = f"{entry['nr'].rstrip('.') or 'bez numeru'}. {names}"
    others = "; ".join(_osoba(person) for person in entry["osoby"] if person not in main)
    texts = [ciagly(text) for text in [entry["margines"], *entry["tekst"]]]
    parts = [f"### {_bez_znacznikow(title)}"]
    parts += [" · ".join(filter(None, [_bez_znacznikow(place), dates, _bez_znacznikow(details), scans, link]))]
    parts += [_bez_znacznikow(others)] if others else []
    parts += [f"*Uwaga: {_bez_znacznikow(entry['uwagi'])}*"] if entry["uwagi"] else []
    parts += [f"> {_bez_znacznikow(' ¶ '.join(filter(None, texts)))}"]
    return "\n\n".join(parts) + "\n"


def _komorka(field: str) -> str:
    """A table cell that a spreadsheet will never run as a formula."""
    plain = re.sub(r"\s+", " ", field)
    return f"'{plain}" if plain.startswith(("=", "+", "-", "@")) else plain


def _tabela(rows: list[list[str]]) -> str:
    out = io.StringIO()
    csv.writer(out, delimiter="\t", lineterminator="\n").writerows([[_komorka(field) for field in row] for row in rows])
    return out.getvalue()


def _slowa(text: str) -> bool:
    """True for real notes, false for the page and register numbers at the edge of nearly every page."""
    return len(re.findall(r"[^\W\d_]{3,}", text)) > 1


def _opis_ksiegi(book: Ksiega, entries: list[dict], files: list[tuple[str, str]]) -> str:
    groups, readings = book.grupy(), book.odczyty()
    readers = ", ".join(sorted({reading["czytal"]["model"] for reading in readings}))
    parish, today, archive, unit, file = map(
        _bez_znacznikow, (book.parafia, book.parafia_dzis, book.archiwum, book.sygnatura, book.plik)
    )
    lines = [f"# {parish}, {book.lata}", ""]
    if entries:
        lines += [
            *(f"- [{_bez_znacznikow(title)}]({name})" for name, title in files),
            "- [Wszystkie osoby w tabeli](osoby.tsv?raw=1), do otwarcia w arkuszu",
            "",
        ]
    lines += [f"- Parafia dziś: {today}", f"- Archiwum: {archive}, sygnatura {unit}"]
    lines += [f"- Skany: [{file}]({book.link}), {book.stron} stron, {book.licencja}"]
    lines += [f"- Przeczytane: {len(readings)} z {len(groups)} grup stron" if groups else "- Czeka na mapę stron"]
    if "M" in book.pomijamy:
        lines += [
            "- Śluby z tej księgi są już w indeksie [Geneteki](https://geneteka.genealodzy.pl/), więc ich nie czytamy"
        ]
    if readers:
        lines += [f"- Czytał model: {_bez_znacznikow(readers)}. Człowiek tego nie sprawdził, więc zajrzyj do skanu."]
    if book.dwie_strony:
        lines += ["- Numer strony to numer skanu. Na jednym skanie są zwykle dwie strony księgi."]
    if book.jednostka:
        lines += ["- Daty są takie jak w księdze. Gdy podaje dwie, według obu kalendarzy, wpisana jest nasza."]
    elif book.rok <= 1800:
        lines += ["- Daty są takie jak w księdze. Do rozbiorów z lat 1793-1795 obowiązywał tu nasz kalendarz,"]
        lines += ["  potem juliański: nasza data jest późniejsza o 11 dni, od marca 1800 o 12, od marca 1900 o 13."]
    else:
        lines += ["- Daty są takie jak w księdze, według kalendarza juliańskiego: nasza data jest późniejsza"]
        lines += ["  o 12 dni, a od marca 1900 roku o 13 dni."]
    if not book.jednostka and max(book.rok, book.do_roku) >= 1918:
        lines += ["- Od wiosny 1918 roku daty są zwykle według naszego kalendarza i nic się do nich nie dodaje."]
    if notes := sprawdz.uwagi(book):
        lines += ["", "## Do sprawdzenia ze skanem", "", *(f"- {_bez_znacznikow(note)}" for note in notes)]
    other = [(reading["strony"][0], ciagly(reading["inne"])) for reading in readings if _slowa(reading["inne"])]
    if other:
        lines += ["", "## Inne zapiski w księdze", ""]
        lines += [f"- [str. {page}]({book.link_strony(page)}): {_bez_znacznikow(text)}" for page, text in other]
    return "\n".join(lines) + "\n"


def _wiersze_osob(book: Ksiega, entries: list[dict]) -> list[list[str]]:
    rows = []
    for entry in entries:
        common = [f"{book.id}#{entry['klucz']}", entry["typ"], entry["data"] or entry["data_aktu"]]
        rows += [[*common, *person, entry["miejsce"], book.link_strony(entry["str"][0])] for person in entry["osoby"]]
    return rows


def _listy(book: Ksiega, entries: list[dict]) -> list[tuple[str, str]]:
    """Writes the readable lists and returns their file names with titles."""
    for name, _ in SECTIONS.values():
        for old in book.folder.glob(f"{name}*.md"):
            old.unlink()
    files = []
    for kind, (name, title) in SECTIONS.items():
        chosen = [entry for entry in entries if entry["typ"] == kind]
        for start in range(0, len(chosen), PART):
            part = chosen[start : start + PART]
            file = f"{name}.md" if start == 0 else f"{name}-{start // PART + 1}.md"
            title = "Urodzenia" if kind == "U" and book.jednostka else title  # civil acts, also Jewish ones
            label = f"{title} {part[0]['nr']}-{part[-1]['nr']}"
            heading = f"# {_bez_znacznikow(f'{label}: {book.parafia}')}, {book.lata}\n\n[Opis księgi](README.md)\n\n"
            ksiega.pisz(book.folder / file, heading + "\n".join(_wpis_md(book, entry) for entry in part))
            files.append((file, label))
    return files


def zbuduj_ksiege(book: Ksiega) -> list[dict]:
    entries = wpisy(book)
    files = _listy(book, entries)
    table = book.folder / "osoby.tsv"
    table.unlink(missing_ok=True)
    if entries:
        ksiega.pisz(table, "\ufeff" + _tabela([COLUMNS, *_wiersze_osob(book, entries)]))
    ksiega.pisz(book.folder / "README.md", _opis_ksiegi(book, entries, files))
    return entries


def _na_strone(book: Ksiega, entries: list[dict]) -> list[dict]:
    keys = ("klucz", "typ", "nr", "str", "data", "data_aktu", "miejsce", "osoby", "uwagi")
    scans = book.skany()
    return [
        {key: entry[key] for key in keys}
        | ({"skany": [scans[page - 1] for page in entry["str"]]} if scans else {})
        | {"tekst": [ciagly(text) for text in [entry["margines"], *entry["tekst"]] if text]}
        | ({} if entry["osoby"] else {"margines": ciagly(entry["margines"])})  # the page names the entry by it
        for entry in entries
    ]


# "żona Stanisława Rudnickiego": the only place where Stanisław himself is named
RELATIVE = re.compile(r"\b(?:żona|wdowa po|wdowa|mąż|wdowiec po|syn|córka) [A-ZŁŚŻŹĆ]\w+(?:-?\w+)?(?: [A-ZŁŚŻŹĆ]\w+)?")


def _do_wyszukiwarki(number: int, book: Ksiega, entry: dict) -> list:
    """One entry of dane/wpisy.json. The order of fields is described in strona/szukaj.js."""
    first = entry["data"] or entry["data_aktu"] or str(book.rok)
    people = [
        [role, name, last, maiden, home] + ([found[0]] if (found := RELATIVE.search(status)) else [])
        for role, name, last, maiden, _, status, home in entry["osoby"]
    ]
    return [number, entry["klucz"], first, entry["data_aktu"], entry["miejsce"], ciagly(entry["margines"]), people]


def zbuduj_wszystko() -> str:
    """Rebuilds every generated file and returns the totals in words. Running it twice changes nothing."""
    data = SITE / "dane"
    for old in [*data.glob("*.json"), *data.glob("*/*.json")]:
        old.unlink()
        if old.parent != data and not any(old.parent.iterdir()):
            old.parent.rmdir()
    index: list[list] = []
    books: list[dict] = []
    collection: list[tuple[Ksiega, list[dict]]] = []
    people = 0
    for number, book in enumerate(ksiega.wszystkie()):
        entries = zbuduj_ksiege(book)
        collection.append((book, entries))
        groups, done = len(book.grupy()), len(book.odczyty())
        books.append(
            {
                "id": book.id,
                "parafia": book.parafia,
                "rok": book.rok,
                "lata": book.lata,
                "wpisow": len(entries),
                "osob": sum(len(entry["osoby"]) for entry in entries),
            }
        )
        books[-1] |= {
            "grup": groups,
            "gotowe": done,
            "commons": book.commons_id,
            "plik": book.plik,
            "jednostka": book.jednostka,
            "rozkladowki": book.rozkladowki,
        }
        books[-1] |= {"archiwum": book.archiwum, "sygnatura": book.sygnatura, "pomijamy": book.pomijamy}
        index += [_do_wyszukiwarki(number, book, entry) for entry in entries]
        people += books[-1]["osob"]
        parts: dict[int, list[dict]] = {}
        for entry in _na_strone(book, entries):
            parts.setdefault(entry["str"][0] // STRON_W_PLIKU, []).append(entry)
        for number_of_part, part in parts.items():
            ksiega.pisz(data / book.id / f"{number_of_part}.json", json.dumps(part, ensure_ascii=False))
    ksiega.pisz(data / "ksiegi.json", json.dumps(books, ensure_ascii=False))
    ksiega.pisz(data / "wpisy.json", json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    parafie.zbuduj(SITE, WWW, collection, odmiana, _alfabet)
    _stan(books)
    totals = _podsumowanie(books, people)
    ready = sum(book["jednostka"] > 0 and book["gotowe"] < book["grup"] for book in books)
    ready_words = {"README.md": odmiana(ready, "księga", "księgi", "ksiąg"), "README.en.md": f"{ready} registers"}
    left = pomoc.wolne(set())
    registers = len({book.id for book, _ in left})
    left_words = {
        "README.md": f"{len(left)}, księgi: {registers}",
        "README.en.md": f"{len(left)}, registers: {registers}",
    }
    for name, words in totals.items():
        if Path(name).exists():
            text = Path(name).read_text(encoding="utf-8")
            numbers = {
                "licznik": words,
                "gotowe": ready_words[name],
                "wolne": left_words[name],
                "linki": katalog.ile_ksiag(),
            }
            for mark, number in {**numbers, "zespoly": katalog.ile_zespolow()}.items():
                text = re.sub(rf"(<!-- {mark} -->).*?(<!-- /{mark} -->)", rf"\g<1>{number}\g<2>", text, flags=re.S)
            ksiega.pisz(Path(name), text)
    return totals["README.md"]


def odmiana(count: int, one: str, few: str, many: str) -> str:
    """Polish plural: 1 księga, 2 księgi, 5 ksiąg, 12 ksiąg, 22 księgi."""
    if count == 1:
        return f"1 {one}"
    return f"{count} {few if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14) else many}"


def _podsumowanie(books: list[dict], people: int) -> dict[str, str]:
    read = [book for book in books if book["wpisow"]]
    entries = sum(book["wpisow"] for book in read)
    years = (
        "-".join(map(str, sorted({min(book["rok"] for book in read), max(int(book["lata"][-4:]) for book in read)})))
        if read
        else "-"
    )
    polish = [
        odmiana(entries, "wpis", "wpisy", "wpisów"),
        odmiana(people, "wzmianka", "wzmianki", "wzmianek") + " o osobach",
        odmiana(len(read), "księga", "księgi", "ksiąg"),
    ]
    english = [f"{entries} entries", f"{people} mentions of people", f"{len(read)} register{'s' * (len(read) != 1)}"]
    return {
        "README.md": ", ".join([*polish, f"lata {years}"]),
        "README.en.md": ", ".join([*english, f"years {years}"]),
    }


def _stan(books: list[dict]) -> None:
    free = [book for book in books if not book["grup"] or book["gotowe"] < book["grup"]]
    rows = ["# Stan ksiąg", "", f"## Czekają na czytanie: {len(free)}", ""]
    rows += _tabela_stanu(free)
    rows += ["", f"## Przeczytane: {len(books) - len(free)}", ""]
    rows += _tabela_stanu([book for book in books if book not in free])
    ksiega.pisz(Path("STAN.md"), "\n".join(rows) + "\n")


def _alfabet(name: str) -> str:
    """Puts Polish letters where a Polish reader looks for them: ł after l, not after z. German ä stands with a."""
    polish = {ord(letter): plain + "\uffff" for letter, plain in zip("ąćęłńóśźż", "acelnoszz")}
    return name.casefold().translate(polish | str.maketrans("äöüÿ", "aouy"))


def _tabela_stanu(books: list[dict]) -> list[str]:
    rows = ["| Księga | Wpisy | Przeczytane grupy stron |", "|---|--:|--:|"]
    for book in sorted(books, key=lambda book: (not book["jednostka"], _alfabet(book["parafia"]), book["rok"])):
        name = f"[{_bez_znacznikow(book['parafia'])}, {book['lata']}](ksiegi/{book['id']}/)"
        done = f"{book['gotowe']} z {book['grup']}" if book["grup"] else "czeka na mapę stron"
        rows.append(f"| {name} | {book['wpisow']} | {done} |")
    return rows
