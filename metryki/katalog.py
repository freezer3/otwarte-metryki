"""Lists of registers that wait for a reader: one table per archive in katalog/, made by its maintainers."""

from __future__ import annotations

import csv
import difflib
import re
import unicodedata
from collections.abc import Iterator
from pathlib import Path

from metryki import ksiega

FOLDER = Path("katalog")
SHOWN = 60
YEAR = re.compile(r"\b1[5-9]\d\d\b")
# "Babice" stands in the tables as "w Babicach": the end of the usual name, and what stands there in other cases.
# Written without Polish accents, like everything that is compared here.
ENDINGS = {
    "": "a i u iu ie zie em owi m ch mi",
    "a": "y i ie e ze zie ej iej",
    "ia": "i",
    "ka": "ce ki",
    "ga": "dze gi",
    "ta": "cie",
    "cha": "sze",
    "o": "u a ie e ze zie",
    "to": "cie",
    "ie": "ich",
    "e": "a u ach iach ich ym ego ych",
    "i": "ach iach ow iego ich",
    "y": "ach ow ego ej ych",
    "ek": "ku ka",
    "iek": "ku ka",
    "ec": "cu ca",
    "iec": "cu ca",
    "ies": "si",
    "ab": "ebie ebu ebiu",
    "asto": "escie",
    "en": "niu",
    "ew": "wi",
    "or": "orze",
    "ol": "ele",
    "ost": "oscie",
    "iele": "ieli",
    "ystok": "ymstoku",
    "ystaw": "ymstawie ymstawu",
}


# How people ask for a confession, and the words the archives use.
CONFESSIONS = {
    "katol": ("rzymskokatol", "katol"),
    "zydow": ("zydow", "izrael", "mojzesz", "bozni"),
    "zydzi": ("zydow", "izrael", "mojzesz", "bozni"),
    "ewang": ("ewang", "luter", "protest"),
    "luter": ("ewang", "luter"),
    "grecko": ("grecko", "greko", "unic"),
}


def bez_ogonkow(text: str) -> str:
    plain = unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
    return "".join(letter for letter in plain if not unicodedata.combining(letter))


def odmiany(name: str) -> set[str]:
    """The name itself and the forms it can take in the tables."""
    forms = {name, name[:-1]} if name.endswith(("e", "i", "y")) and len(name) > 4 else {name}
    for ending, others in ENDINGS.items():
        stem = name[: len(name) - len(ending)]
        if name.endswith(ending) and stem:
            forms |= {stem + other for other in others.split()}
    return forms


def _rok_pasuje(year: int, years: str) -> bool:
    found = [int(number) for number in YEAR.findall(years)]
    return bool(found) and min(found) <= year <= max(found)


def pasuje(asked: str, text: str, years: str = "", podobne: bool = False) -> bool:
    """True when every asked word is in the text, in any case ending; a year may lie inside a range of years.

    With 'podobne' the beginning of a longer word is enough.
    """
    words = set(re.findall(r"\w+", bez_ogonkow(text)))
    return all(
        (YEAR.fullmatch(word) and _rok_pasuje(int(word), years))
        or not words.isdisjoint(odmiany(word))
        or any(other.startswith(CONFESSIONS.get(word[:5], CONFESSIONS.get(word[:6], ()))) for other in words)
        or (podobne and any(other.startswith(word) for other in words))
        for word in re.findall(r"\w+", bez_ogonkow(asked))
    )


def wiersze() -> Iterator[dict[str, str]]:
    for path in sorted(FOLDER.glob("*.tsv")):
        with path.open(encoding="utf-8", newline="") as table:
            for row in csv.DictReader(table, delimiter="\t", quoting=csv.QUOTE_NONE):
                yield {name: value or "" for name, value in row.items() if name}


def _nasze() -> dict[str, str]:
    """What the lists call the registers of the collection: link or file name, with the id of the book."""
    return {book.link if book.jednostka else book.plik: book.id for book in ksiega.wszystkie()}


def ile_ksiag() -> int:
    """Waiting registers of Polish archives in the lists, without the list of whole fonds."""
    ours = _nasze()
    return sum("/jednostka/" in row.get("link", "") and row["link"] not in ours for row in wiersze())


def jednostka(number: int) -> dict[str, str] | None:
    return next((row for row in wiersze() if row.get("link", "").endswith(f"/jednostka/{number}")), None)


def _nazwy(row: dict[str, str]) -> str:
    return " ".join(row.get(name, "") for name in ("zespol", "tytul", "plik"))


def _lata(row: dict[str, str]) -> str:
    return " ".join(row.get(name, "") for name in ("lata", "od_roku", "do_roku"))


def _zespoly(rows: list[dict[str, str]]) -> list[str]:
    """One line per parish or office: name, how many registers, years."""
    lines = []
    for name in dict.fromkeys(row.get("zespol", "") for row in rows if row.get("zespol")):
        same = [row for row in rows if row.get("zespol") == name]
        units = sum("/jednostka/" in row.get("link", "") for row in same)
        years = [int(year) for row in same for year in YEAR.findall(_lata(row))]
        span = f", lata {min(years)}-{max(years)}" if years else ""
        lines.append(f"{name}, ksiąg: {units}{span}" if units else f"{name}, lista w serwisie{span}")
    return lines


def pokaz(asked: str) -> None:
    """Prints waiting registers of a place, and names the registers the collection already has."""
    here = [book for book in ksiega.wszystkie() if pasuje(asked, book.nazwa_miejsca, book.lata)]
    if here:
        print(f"W zbiorze już są: {', '.join(book.id for book in here)}. Wolne strony: pomoz --gdzie NAZWA")
    ours = _nasze()
    rows = [row for row in wiersze() if not ours.keys() & {row.get("link"), row.get("plik")}]
    found = [row for row in rows if pasuje(asked, _nazwy(row), _lata(row))]
    if not found and (found := [row for row in rows if pasuje(asked, _nazwy(row), _lata(row), podobne=True)]):
        print(f"Nie ma tu dokładnie takiej nazwy: {asked}. Podobne:")
    if not found:
        if here:
            print("Na listach nie ma więcej.")
            return
        known = {word for row in rows for word in re.findall(r"[a-z]{4,}", bez_ogonkow(_nazwy(row)))}
        near = [close for word in bez_ogonkow(asked).split() for close in difflib.get_close_matches(word, known, 6)]
        hint = f" Podobne słowa w spisie: {', '.join(near)}." if near else ""
        raise SystemExit(
            f"Nic nie pasuje do: {asked}.{hint} Spróbuj też nazwy parafii zamiast wsi. "
            "Księgi z dzisiejszej Ukrainy mają tu nazwy ukraińskie, na przykład Сатанів."
        )
    if len(found) > SHOWN:
        print("\n".join([f"Pasuje {len(found)} ksiąg i zespołów:", *_zespoly(found), ""]))
        print(f"Pierwsze {SHOWN}. Dopisz słowo z nazwy powyżej, wyznanie albo rok, a lista będzie krótsza.")
    for row in found[:SHOWN]:
        print("  ".join(value for name, value in row.items() if name != "licencja" and value))
