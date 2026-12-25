"""Lists of registers that wait for a reader: one table per archive in katalog/, made by its maintainers."""

from __future__ import annotations

import csv
import difflib
import functools
import re
import unicodedata
from collections.abc import Iterator
from pathlib import Path

from metryki import ksiega

FOLDER = Path("katalog")
SHOWN, FEW = 60, 10
UKRAINE = "Księgi z dzisiejszej Ukrainy mają tu nazwy ukraińskie, na przykład Сатанів."
INCOMPLETE = "Lista jeszcze rośnie, więc sprawdź też na szukajwarchiwach.gov.pl."
YEAR = re.compile(r"\b1[5-9]\d\d\b")
# "Babice" stands in the tables as "w Babicach": the end of the usual name, and what stands there in other cases.
# Written without Polish accents, like everything that is compared here.
ENDINGS = {
    "": "a i y u iu ie zie em owi m ch mi",
    "a": "y i ie e ze zie ej iej",
    "ia": "i",
    "ka": "ce ki",
    "ga": "dze gi",
    "ta": "cie",
    "cha": "sze",
    "o": "u a ie e ze zie",
    "to": "cie",
    "ie": "ich im iu",
    "e": "a u ach iach ich ym ego ych",
    "i": "ach iach ow iego ich",
    "y": "ach ow ego ej ych",
    "el": "lu la",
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
    "rzec": "rcu rca",
    "ur": "urze",
    "bez": "bzie",
    "sien": "snie",
    "ystok": "ymstoku",
    "ystaw": "ymstawie ymstawu",
    "azd": "ezdzie",
    "azda": "ezdzie",
    "eja": "ei",
    "at": "acie",
    "zanka": "ziance",
    "iew": "wi",
    "ybor": "ymborze",
    "ien": "niu",
}


# Words people ask with, whole, so that the towns Słubice and Żydowo stay towns, and how the archives' words begin.
KINDS = {
    r"ur|(u|na)rodz(iny|in|en|enia|eni|enie|onych)|chrz(est|ty|tu|tow|ciny)": (
        *("urodz", "chrzt", "chrzc", "chrzest", "nator", "natus", "bapti", "gebur", "tauf", "rozd", "urozd", "rodivs"),
        *("narodz",),
    ),
    r"malzenstw(o|a)?|slub(y|u|ow)?|zaslubin(y)?": (
        *("malz", "slub", "zaslub", "copul", "heirat", "trau", "getraut", "brakos"),
    ),
    r"zm|zgon(y|u|ow)|smierc(i)?|pogrzeb(y|u|ow)?|pochow(ek|ki|kow)|zmarl(i|ych)|zejsc(ia|ie)?": (
        *("zgon", "zejsc", "zeysc", "zmar", "pogrz", "umar", "umer", "smert", "mortu", "sterb", "gestorb", "tod"),
        *("begrab", "defunct", "pochow", "smierc"),
    ),
}
CONFESSIONS = {
    r"zydowsk\w+|zydzi|zydow|izraelick\w+|mojzeszow\w+": ("zydow", "izrael", "mojzesz", "bozni"),
    r"(rzymsko)?katolick\w+|katolicy": ("rzymskokatol", "katol"),
    r"grec?ko\w*|unic(k\w+|i)": ("grecko", "greko", "unic"),
    r"prawoslawn\w+|prawoslawie": ("prawosl",),
    r"mariawi\w+": ("mariawi",),
    r"reformowan\w+|kalwin\w*": ("reform", "helwec", "kalwin"),
    r"ewangelic\w+|lutera\w+|protestan\w+": ("ewang", "luter", "protest"),
}
# Words that say nothing about the place: "parafia Turek" is Turek.
GENERIC = re.compile(
    r"parafi\w*|gmin(a|y|ie)|ksieg(a|i|e|ach)?|ksiag|metryk\w*|akt\w*|rejestr\w*|spis(y|ow)?|duplikat\w*|miejscowosc\w*|stanu?|cywiln\w*|rzymsko"
    r"|wyznani\w*|(archi)?diecezj\w*|obwod\w*|cerk(iew|wi)|odpis(y|u)?|archiwum|okolic(a|e|y|ach)|kosciol(a|y)?|powiat(u|y)?|powiecie|usc"
    r"|rok(u|iem)?|lat(a|ach)?|we|ze|od|do|po|przed|sprzed|okolo|ok|nad|pod|par|pow|gm|woj|dla|skan(y|ow)?"
    r"|[^\W\d]"  # "r." after a year
)
SAINT = r"sw|swiet(y|a|ego|ej|ych)|swieci"
# Said of many places: alone they do not say which one is meant.
VAGUE = re.compile(r"(now|star|wielk|mal|gorn|doln)(y|a|e|i|ie|ego|ej|ym)|katedr\w*|kolegiat\w*|koscieln\w*")
# Words of the names of parishes and offices that are not the name of a town.
_OFFICES = r"urzad|okreg\w*|bozni\w*|augsbur\w*|zbior\w*|zbor(u)?|nmp"
_PATRONS = r"wniebowzieci\w*|najswietsz\w*|chrystus\w*|malgorzat\w*|niepokalan\w*|narodzeni\w*"
OFFICE = re.compile("|".join([GENERIC.pattern, *CONFESSIONS, _OFFICES, _PATRONS, SAINT]))
_ANY_KIND = tuple(start for starts in KINDS.values() for start in starts)


@functools.cache  # one question compares every name in the lists many times
def bez_ogonkow(text: str) -> str:
    plain = unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
    return "".join(letter for letter in plain if not unicodedata.combining(letter))


@functools.cache
def odmiany(name: str) -> frozenset[str]:
    """The name itself and the forms it can take in the tables."""
    forms = {name, name[:-1]} if name.endswith(("e", "i", "y")) and len(name) > 4 else {name}
    for ending, others in ENDINGS.items():
        stem = name[: len(name) - len(ending)]
        if name.endswith(ending) and stem:
            forms |= {stem + other for other in others.split()}
    return frozenset(forms)


def _lata_pasuja(first: int, last: int, years: str) -> bool:
    """True when the asked years and the years of the register overlap."""
    found = [int(number) for number in YEAR.findall(years)]
    return bool(found) and min(found) <= last and first <= max(found)


def _slowa(text: str) -> list[str]:
    return re.findall(r"\w+", bez_ogonkow(text))


def _pytanie(asked: str) -> list[str]:
    """Words of a question that say what is looked for; years come as one range."""
    asked = re.sub(
        r"\b(1[5-9])(\d\d) ?[-\u2013\u2014/] ?(\d\d)\b",  # 1840-45
        lambda span: f"{span[1]}{span[2]}-{span[1]}{span[3]}" if span[3] > span[2] else span[0],
        asked,
    )
    words = re.findall(r"\b1[5-9]\d\d ?[-\u2013\u2014] ?1[5-9]\d\d\b|\w+", bez_ogonkow(asked))
    words = [word for word in words if not GENERIC.fullmatch(word)] or words
    if len(words) > 1 and words[0] in ("miasto", "wies"):  # "wieś Piaski"
        words = words[1:]
    years = sorted(year for word in words if YEAR.match(word) for year in YEAR.findall(word))
    if len(years) == 1 and (
        side := re.search(rf"\b(po|od|przed|sprzed|do) (rok(u|iem) )?{years[0]}\b", bez_ogonkow(asked))
    ):
        years = [years[0], "1999"] if side[1] in ("po", "od") else ["1500", years[0]]
    if len(years) < 2:
        return words
    return [*(word for word in words if not YEAR.match(word)), f"{years[0]}-{years[-1]}"]


def _miejsca(words: list[str]) -> list[str]:
    """The words of a question that are neither years nor a kind nor a confession."""
    known = [*KINDS, *CONFESSIONS]
    return [word for word in words if not YEAR.match(word) and not any(re.fullmatch(one, word) for one in known)]


def _krocej(words: list[str]) -> list[str]:
    """The question without what archives often leave out: "Piotrków Trybunalski" is "Piotrków" there."""
    places = _miejsca(words)[1:]  # the first one is the town itself, also when it is "Końskie"
    kept = [word for word in words if not re.fullmatch(".*([sc]|dz)k(i|a|ie)", word) or word not in places]
    return kept if _miejsca(kept) else words


def pasuje(asked: str, text: str, years: str = "", title: str = "", podobne: bool = False) -> bool:
    """True when every asked word is in the text, in any case ending; a year may lie inside a range of years.

    A kind of record is looked for only in the title of the register, never in the name of a parish. A title that names
    no kind may hold any of them. With 'podobne' the beginning of a longer word is enough.
    """
    words, titled = set(_slowa(text)), _slowa(title)
    no_kind = not any(word.startswith(_ANY_KIND) for word in titled)

    def fits(word: str) -> bool:
        if span := YEAR.findall(word):
            return _lata_pasuja(int(span[0]), int(span[-1]), years) or word in words
        if re.fullmatch(SAINT, word) and any(re.fullmatch(SAINT, other) for other in words):
            return True
        if not words.isdisjoint(odmiany(word)):
            return True
        for pattern, starts in KINDS.items():
            if re.fullmatch(pattern, word):
                return no_kind or any(other.startswith(starts) for other in titled)
        for pattern, starts in CONFESSIONS.items():
            if re.fullmatch(pattern, word):
                return any(other.startswith(starts) for other in words)
        return podobne and len(word) > 2 and any(other.startswith(word) for other in words)

    return all(fits(word) for word in _pytanie(asked))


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


def ile_zespolow() -> int:
    """Parishes and offices in the list of whole fonds."""
    return sum("/zespol/-/" in row.get("link", "") for row in wiersze())


def jednostka(number: int) -> dict[str, str] | None:
    return next((row for row in wiersze() if row.get("link", "").endswith(f"/jednostka/{number}")), None)


def _nazwy(row: dict[str, str]) -> str:
    return " ".join(row.get(name, "") for name in ("zespol", "tytul", "plik"))


def _lata(row: dict[str, str]) -> str:
    return " ".join(row.get(name, "") for name in ("lata", "od_roku", "do_roku"))


def _nazwy_miejsc(rows: list[dict[str, str]]) -> tuple[set[str], set[str]]:
    """First and second words of the names of towns, as they stand in the names of parishes and offices.

    A town stands after "w", or it is the own name of the office. A patron is never a town: "św. Marii Magdaleny".
    """
    first: set[str] = set()
    second: set[str] = set()
    for fond in {row.get("zespol", "") for row in rows}:
        name = re.sub(r"[(/].*?[)/]|,? pow(\.|iat).*| - (obw|par|gmi).*", " ", fond)
        if not (towns := re.findall(r"\b[wW]e? (\w+)(?:[ -](\w+))?", name)):
            own = [word for word in re.findall(r"\w+", name) if word[0].isupper()]
            own = [word for word in own if not OFFICE.fullmatch(bez_ogonkow(word))]
            own = own[-1:] if re.search(r"\b[śŚ]w\.|Święt", name) else own
            towns = [(own[0], own[1] if len(own) > 1 else "")] if own else []
        for one, two in towns:
            one, two = bez_ogonkow(one), bez_ogonkow(two)
            first.add(one)
            (first if VAGUE.fullmatch(one) else second).add(two)
    return first - {""}, second - {""}


def _miejscowosci(words: list[str], rows: list[dict[str, str]]) -> list[list[str]]:
    """Towns named in a question, each as one or two words, in the order of the question."""
    first, second = _nazwy_miejsc(rows)
    towns: list[list[str]] = []
    patrons: list[list[str]] = []  # "św. Jana", but also "Wszystkich Świętych Kielce": towns when there is no other
    before = ""  # the word before, when it may still belong to the name of a town
    for word in words:
        kind_of_place = word in ("miasto", "wies")
        if word == "kolo" and towns:  # "near"
            before = ""
        elif re.fullmatch(SAINT, word) or word in ("trojca", "trojcy"):
            before = word
        elif re.fullmatch(SAINT, before):
            patrons += [[word]] if first & odmiany(word) else []
            before = ""
        elif towns and [before] == towns[-1] and not kind_of_place and second & odmiany(word):
            towns[-1].append(word)
            before = ""
        elif VAGUE.fullmatch(before) and first & odmiany(word):
            towns.append([before, word])
            before = ""
        else:
            if not VAGUE.fullmatch(word) and not OFFICE.fullmatch(word) and not kind_of_place and first & odmiany(word):
                towns.append([word])
            before = word
    return towns or patrons


def _zespoly(rows: list[dict[str, str]]) -> list[str]:
    """One line per parish or office: name, how many registers, years."""
    lines = []
    for name in dict.fromkeys(row.get("zespol", "") for row in rows if row.get("zespol")):
        same = [row for row in rows if row.get("zespol") == name]
        units = sum("/jednostka/" in row.get("link", "") for row in same)
        years = [int(year) for row in same for year in YEAR.findall(_lata(row))]
        span = f", lata {min(years)}-{max(years)}" if years else ""
        lines.append(f"{name}, ksiąg: {units}{span}" if units else f"{name}, lista w serwisie{span}")
    return lines if len(lines) <= SHOWN else [*lines[:SHOWN], f"i {len(lines) - SHOWN} innych"]


def _pokaz_nasze(asked: str) -> bool:
    here = [book for book in ksiega.wszystkie() if pasuje(asked, book.nazwa_miejsca, book.lata, book.tytul)]
    if here:
        print(f"W zbiorze już są: {', '.join(book.id for book in here)}")
        if waiting := [book.id for book in here if len(book.odczyty()) < len(book.grupy())]:
            print(f"Są w nich wolne strony: python3 -m metryki pomoz --gdzie {waiting[0]}")
    return bool(here)


def pokaz(asked: str) -> None:
    """Prints waiting registers of a place, and names the registers the collection already has."""
    here = _pokaz_nasze(asked)
    ours = _nasze()
    rows = [row for row in wiersze() if not ours.keys() & {row.get("link"), row.get("plik")}]

    def szukaj(words: str, podobne: bool = False) -> list[dict[str, str]]:
        title = [row.get("tytul") or row.get("plik", "") for row in rows]
        return [row for row, name in zip(rows, title) if pasuje(words, _nazwy(row), _lata(row), name, podobne)]

    found = szukaj(asked)
    if not found and here:  # the other registers of the same parish, whatever the archive calls the town
        words = _pytanie(asked)
        places = _miejsca(words)
        rest = " ".join(word for word in words if word not in places)
        fonds = {book.zespol for book in ksiega.wszystkie() if pasuje(asked, book.nazwa_miejsca)}
        found = [row for row in (szukaj(rest) if rest else rows) if row.get("zespol") in fonds]
        if found and places:
            town = next(book.parafia.split(",")[0] for book in ksiega.wszystkie() if book.zespol in fonds)
            town = " ".join(_krocej(_slowa(town)))
            print(f"Niżej ta sama parafia. Inne w tej miejscowości: python3 -m metryki katalog {town}")
    if not found:
        words = _pytanie(asked)
        places = _miejsca(words)
        known = {word for row in rows for word in re.findall(r"[a-z]{4,}", bez_ogonkow(_nazwy(row)))}
        near = [close for word in places for close in difflib.get_close_matches(word, known, 6)]
        hint = f"Nic nie pasuje dokładnie do: {asked}." + (
            f" Podobne słowa w spisie: {', '.join(near)}." if near else ""
        )
        found, others = szukaj(asked, podobne=True), []
        if not found:  # "Biała Podlaska" may stand in the tables as "w Białej"
            years = [word for word in words if YEAR.match(word)]
            kinds = [word for word in words if word not in years and word not in places]
            towns = _miejscowosci(places, rows)
            for town in towns:
                short = [word for word in town if not VAGUE.fullmatch(word) and word not in ("miasto", "wies")][:1]
                names = [town, short] if short else [town]
                tries = [[*name, *kind, *year] for kind in (kinds, []) for name in names for year in (years, [])]
                if question := next((one for one in map(" ".join, tries) if szukaj(one)), ""):
                    asked, found = question, szukaj(question)
                    others = [" ".join([*other, *years]) for other in towns if other != town]
                    break
        if not found and here:
            print(f"Na listach nie ma więcej pod tą nazwą. {UKRAINE}")
            return
        if not found:
            raise SystemExit(f"{hint} Spróbuj też nazwy parafii zamiast wsi. {INCOMPLETE} {UKRAINE}")
        used = {*_pytanie(asked), *" ".join(others).split()}
        left = ", ".join(word for word in words if word not in used)
        left_out = f" (bez: {left})" if left else ""
        print(f"{hint} Najbliższe, {asked}{left_out}:")
        for word in others:
            print(f"Osobno: python3 -m metryki katalog {word}")
        if not here:
            _pokaz_nasze(asked)
    if len(found) <= FEW and not any(row.get("plik") for row in found):
        print(UKRAINE)
    shorter = " ".join(_krocej(_pytanie(asked)))
    if shorter != " ".join(_pytanie(asked)) and (more := len(szukaj(shorter))) > len(found):
        print(f"Pod krótszą nazwą jest więcej ({more}): python3 -m metryki katalog {shorter}")
    if len(found) > SHOWN:
        print("\n".join([f"Pasuje {len(found)} ksiąg i zespołów:", *_zespoly(found), ""]))
        print(f"Pierwsze {SHOWN}. Dopisz słowo z nazwy powyżej, wyznanie albo rok, a lista będzie krótsza.")
    for row in found[:SHOWN]:
        print("  ".join(value for name, value in row.items() if name != "licencja" and value))
