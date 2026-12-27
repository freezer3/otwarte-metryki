"""Book folder: metadata, page map, raw readings."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path

KSIEGI = Path(os.environ.get("METRYKI_KSIEGI", "ksiegi"))
SHORT_LIST = re.compile(r'\[(?:\n\s+(?:"(?:[^"\\]|\\.)*"|-?\d+),?)+\n\s+\]')
ARCHIVES = "https://www.szukajwarchiwach.gov.pl"
PAGE_KINDS = {
    "UL": "chrzty, lewa strona",
    "UP": "chrzty, prawa strona",
    "U": "chrzty, cały wpis na jednej stronie",
    "M": "śluby",
    "Z": "zgony",
    "K": "zamknięcie księgi albo adnotacja",
    "T": "okładka lub karta tytułowa",
    "P": "strona pusta",
}


@dataclass
class Ksiega:
    id: str
    parafia: str
    parafia_dzis: str
    rok: int
    archiwum: str
    sygnatura: str
    plik: str
    commons_id: int
    sha1: str
    stron: int
    licencja: str
    pomijamy: str = ""  # page kinds that another free index already has
    do_roku: int = 0  # last year of a register of several years
    jednostka: int = 0  # number of the unit in szukajwarchiwach.gov.pl; its photographs are listed in skany.tsv
    rozkladowki: bool = False  # a file from Wikimedia Commons with two facing pages in every photograph

    @property
    def folder(self) -> Path:
        return KSIEGI / self.id

    @property
    def lata(self) -> str:
        return f"{self.rok}-{self.do_roku}" if self.do_roku else str(self.rok)

    @property
    def dwie_strony(self) -> bool:
        """One photograph shows two facing pages: it is read alone and at a bigger size."""
        return self.jednostka > 0 or self.rozkladowki

    @property
    def miejscowosc(self) -> str:
        """The town in its usual name, then as it is called today."""
        return f"{self.parafia.split(',')[0]} {self.parafia_dzis.split(',')[0]}"

    @property
    def nazwa_miejsca(self) -> str:
        """Everything a helper may ask for: the id, the parish and today's town, without the voivodeship."""
        return f"{self.id} {self.parafia} {self.parafia_dzis.split(',')[0]}"

    @property
    def zespol(self) -> str:
        """The name of the fond in 'plik', the same as in the lists; empty for Wikimedia Commons."""
        return self.plik[: -len(self.tytul) - 2] if self.jednostka else ""

    @property
    def tytul(self) -> str:
        """The title of the register in 'plik', without the name of the fond before it."""
        short = "".join(rf"(?<!\b{'[a-zśł]' * letters})" for letters in (1, 2, 3))  # "św.", "pow.", "k."
        return re.split(rf"{short}(?<!\bŚw)\. ", self.plik, maxsplit=1)[-1]

    @property
    def link(self) -> str:
        """Address by file number, so it survives a rename of the file."""
        if self.jednostka:
            return f"{ARCHIVES}/jednostka/-/jednostka/{self.jednostka}"
        return f"https://commons.wikimedia.org/entity/M{self.commons_id}"

    def link_strony(self, strona: int) -> str:
        if self.jednostka:
            return f"{ARCHIVES}/skan/-/skan/{self.skany()[strona - 1]}"
        return f"https://commons.wikimedia.org/w/index.php?curid={self.commons_id}&page={strona}"

    def skany(self) -> list[str]:
        """Names of the photographs of a Polish archive, in the order of the book."""
        if not self.jednostka:
            return []
        return (self.folder / "skany.tsv").read_text(encoding="utf-8").split()

    def zapisz(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        write_json(self.folder / "ksiega.json", asdict(self))

    def mapa(self) -> dict[int, str]:
        path = self.folder / "mapa.tsv"
        if not path.exists():
            return {}
        rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
        return {int(page): kind for page, kind, *_ in rows}

    def zapisz_mape(self, kinds: dict[int, str]) -> None:
        rows = [f"{page}\t{kind}\t{PAGE_KINDS[kind]}" for page, kind in sorted(kinds.items())]
        pisz(self.folder / "mapa.tsv", "strona\trodzaj\topis\n" + "\n".join(rows) + "\n")

    def grupy(self) -> list[list[int]]:
        """Pages to read together. Empty until every page has its kind, unless one photograph shows two."""
        kinds = self.mapa()
        if self.dwie_strony and not kinds and not self.pomijamy:
            return [[page] for page in range(1, self.stron + 1)]
        if len(kinds) < self.stron:
            return []
        kinds = {page: "P" if kind[0] in self.pomijamy else kind for page, kind in kinds.items()}
        if self.dwie_strony:
            return [[page] for page, kind in sorted(kinds.items()) if kind not in UNREAD]
        return zadania(kinds)

    @staticmethod
    def odczyt(path: Path) -> dict | None:
        """One stored reading, or None when the file is not a JSON object with a reader."""
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            return None
        return content if isinstance(content, dict) and isinstance(content.get("czytal"), dict) else None

    def odczyty(self) -> list[dict]:
        paths = sorted((self.folder / "odczyt").glob("*.json"), key=lambda path: (len(path.stem), path.stem))
        return [reading for path in paths if (reading := self.odczyt(path))]


def odczytaj_json(text: str) -> object:
    """JSON from a model, without soft hyphens and zero-width signs, which models sometimes put inside words."""
    return json.loads(re.sub("[\u00ad\u200b\u2060\ufeff]", "", json.dumps(json.loads(text), ensure_ascii=False)))


def ciagly(cell: str) -> str:
    """A text column as running text: words split over two lines are joined, the line ends disappear."""
    return re.sub(r"\s*\|\s*", " ", re.sub(r"[-=]\s*\|\s*", "", cell)).strip()


def pisz(path: Path, text: str) -> None:
    """The same bytes on every system, Windows included."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(text.encode())
    os.replace(part, path)


def wczytaj(book_id: str) -> Ksiega:
    return Ksiega(**json.loads((KSIEGI / book_id / "ksiega.json").read_text(encoding="utf-8")))


def wszystkie() -> list[Ksiega]:
    return [wczytaj(path.parent.name) for path in sorted(KSIEGI.glob("[!.]*/ksiega.json"))]


def write_json(path: Path, content: object) -> None:
    """One key per line and one person per line, so that a corrected word is a one-line diff."""
    text = json.dumps(content, ensure_ascii=False, indent=1)
    text = SHORT_LIST.sub(lambda found: "[" + re.sub(r"\n\s+", " ", found[0][1:-1]).strip() + "]", text)
    pisz(path, text + "\n")


UNREAD = "TPK"  # kinds of pages without entries


def zadania(kinds: dict[int, str]) -> list[list[int]]:
    """Pages to read together: a left and right baptism page, or two pages of marriages or deaths."""
    jobs: list[list[int]] = []
    for page, kind in sorted(kinds.items()):
        if kind in UNREAD:
            continue
        previous = jobs[-1] if jobs else []
        neighbour = len(previous) == 1 and previous[0] == page - 1
        joins = (kinds[page - 1], kind) == ("UL", "UP") if neighbour else False
        same_table = neighbour and kind in ("M", "Z", "U") and kinds[page - 1] == kind
        if joins or same_table:
            previous.append(page)
        else:
            jobs.append([page])
    return jobs
