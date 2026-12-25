"""Lists of registers that wait for a reader: one table per archive in katalog/, made by its maintainers."""

from __future__ import annotations

import csv
import unicodedata
from collections.abc import Iterator
from pathlib import Path

from metryki import ksiega

FOLDER = Path("katalog")
COMMONS = FOLDER / "wikimedia-commons.tsv"
SHOWN = 60


def bez_ogonkow(text: str) -> str:
    plain = unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
    return "".join(letter for letter in plain if not unicodedata.combining(letter))


def wiersze() -> Iterator[dict[str, str]]:
    for path in sorted(FOLDER.glob("*.tsv")):
        with path.open(encoding="utf-8", newline="") as table:
            for row in csv.DictReader(table, delimiter="\t", quoting=csv.QUOTE_NONE):
                yield {"tabela": path.stem, **row}


def jednostka(number: int) -> dict[str, str] | None:
    return next((row for row in wiersze() if (row.get("link") or "").endswith(f"/jednostka/{number}")), None)


def pokaz(words: str) -> None:
    """Prints registers whose parish, title or file name has all the words, in any case and without Polish accents."""
    wanted = bez_ogonkow(words).split()
    found = []
    for row in wiersze():
        text = bez_ogonkow(" ".join(row.get(name) or "" for name in ("zespol", "tytul", "lata", "plik")))
        if all(word in text for word in wanted):
            found.append(row)
    if not found:
        raise SystemExit(f"Nic nie pasuje do: {words}. Sprawdź inną pisownię albo nazwę parafii zamiast wsi.")
    for row in found[:SHOWN]:
        print("  ".join(value for name, value in row.items() if name != "licencja" and value))
    if len(found) > SHOWN:
        print(f"Pokazuję {SHOWN} z {len(found)}. Dopisz drugie słowo, na przykład rok.")


def skresl(file: str = "", link: str = "") -> None:
    """Takes one register off the lists, because the collection has it now."""
    for path in FOLDER.glob("*.tsv"):
        rows = path.read_text(encoding="utf-8").splitlines(keepends=True)
        left = [row for row in rows if not {file, link} - {""} & set(row.rstrip("\n").split("\t"))]
        if len(left) < len(rows):
            ksiega.pisz(path, "".join(left))
