"""Lists of registers that wait for a reader: one table per archive in katalog/, made by its maintainers."""

from __future__ import annotations

import csv
import difflib
import os
import re
import unicodedata
from collections.abc import Iterator
from pathlib import Path

from metryki import ksiega

FOLDER = Path("katalog")
SHOWN = 60
YEAR = re.compile(r"\b1[5-9]\d\d\b")
# "Babice" stands in the tables as "w Babicach": what may follow the common beginning of the two forms
PLACE = re.compile(r"(?:[aeyioó]|ow[aeo]|[sc]k[aio])?")
IN_PLACE = re.compile(
    r"(?:i?e|i?u|y|i|i?ach|[eo]?wie|owach|[eo]?wej|[yi]m|ej|ich|ych|cach|cy|ce|rze|dzie|dzi|cie|le|nie|[sc]ku|[sc]kie[jm]?|[sc]kim)?"
)


def bez_ogonkow(text: str) -> str:
    plain = unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
    return "".join(letter for letter in plain if not unicodedata.combining(letter))


def _ta_sama_nazwa(asked: str, written: str) -> bool:
    if asked in written:
        return True
    common = len(os.path.commonprefix([asked, written]))
    return common >= 3 and bool(PLACE.fullmatch(asked[common:]) and IN_PLACE.fullmatch(written[common:]))


def _rok_pasuje(year: int, years: str) -> bool:
    found = [int(number) for number in YEAR.findall(years)]
    return bool(found) and min(found) <= year <= max(found)


def pasuje(asked: str, text: str, years: str = "") -> bool:
    """True when every asked word is in the text, in any case ending; a year may lie inside a range of years."""
    words = re.findall(r"\w+", bez_ogonkow(text))
    return all(
        (YEAR.fullmatch(word) and _rok_pasuje(int(word), years)) or any(_ta_sama_nazwa(word, other) for other in words)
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
    if not found:
        known = {word for row in rows for word in re.findall(r"[a-z]{4,}", bez_ogonkow(_nazwy(row)))}
        near = [close for word in bez_ogonkow(asked).split() for close in difflib.get_close_matches(word, known, 6)]
        hint = f" Podobne słowa w spisie: {', '.join(near)}." if near else ""
        raise SystemExit(f"Nic nie pasuje do: {asked}.{hint} Spróbuj też nazwy parafii zamiast wsi.")
    for row in found[:SHOWN]:
        print("  ".join(value for name, value in row.items() if name != "licencja" and value))
    if len(found) > SHOWN:
        print(f"Pokazuję {SHOWN} z {len(found)}. Dopisz drugie słowo, na przykład rok.")
