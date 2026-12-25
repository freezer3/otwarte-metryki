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
    "ab": "ebie ebu",
    "asto": "escie",
    "ystok": "ymstoku",
    "ystaw": "ymstawie ymstawu",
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
        or (podobne and any(other.startswith(word) for other in words))
        for word in re.findall(r"\w+", bez_ogonkow(asked))
    )


def wiersze() -> Iterator[dict[str, str]]:
    for path in sorted(FOLDER.glob("*.tsv")):
        with path.open(encoding="utf-8", newline="") as table:
            for row in csv.DictReader(table, delimiter="\t", quoting=csv.QUOTE_NONE):
                yield {name: value or "" for name, value in row.items() if name}


def ile_ksiag() -> int:
    """Registers of Polish archives in the lists, without the list of whole fonds."""
    return sum("/jednostka/" in row.get("link", "") for row in wiersze())


def jednostka(number: int) -> dict[str, str] | None:
    return next((row for row in wiersze() if row.get("link", "").endswith(f"/jednostka/{number}")), None)


def _nazwy(row: dict[str, str]) -> str:
    return " ".join(row.get(name, "") for name in ("zespol", "tytul", "plik"))


def _lata(row: dict[str, str]) -> str:
    return " ".join(row.get(name, "") for name in ("lata", "od_roku", "do_roku"))


def pokaz(asked: str) -> None:
    """Prints waiting registers of a place. Registers the collection already has are left out."""
    ours = {key for book in ksiega.wszystkie() for key in (book.link, book.plik if not book.jednostka else "")} - {""}
    rows = [row for row in wiersze() if not ours & {row.get("link"), row.get("plik")}]
    found = [row for row in rows if pasuje(asked, _nazwy(row), _lata(row))]
    if not found and (found := [row for row in rows if pasuje(asked, _nazwy(row), _lata(row), podobne=True)]):
        print(f"Nie ma tu dokładnie takiej nazwy: {asked}. Podobne:")
    if not found:
        known = {word for row in rows for word in re.findall(r"[a-z]{4,}", bez_ogonkow(_nazwy(row)))}
        near = [close for word in bez_ogonkow(asked).split() for close in difflib.get_close_matches(word, known, 6)]
        hint = f" Podobne słowa w spisie: {', '.join(near)}." if near else ""
        raise SystemExit(
            f"Nic nie pasuje do: {asked}.{hint} Spróbuj też nazwy parafii zamiast wsi. "
            "Księgi z dzisiejszej Ukrainy mają tu nazwy ukraińskie, na przykład Сатанів."
        )
    for row in found[:SHOWN]:
        print("  ".join(value for name, value in row.items() if name != "licencja" and value))
    if len(found) > SHOWN:
        print(f"Pokazuję {SHOWN} z {len(found)}. Dopisz drugie słowo, na przykład rok.")
