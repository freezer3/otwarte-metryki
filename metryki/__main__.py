"""Odczyt starych metryk z otwartych skanów. Pomocnicy: pomoz, oddaj, sprawdz."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from metryki import buduj, commons, czytaj, katalog, ksiega, mapa, pomoc, sprawdz
from metryki.model import BadAnswer, LimitReached


def dodaj(options: argparse.Namespace) -> None:
    folder = ksiega.KSIEGI / options.id
    if folder.exists():
        raise SystemExit(
            f"{options.id} już jest. Druga księga z tego roku: dopisz rodzaj, na przykład parafia-zgony-rok"
        )
    if not sprawdz.BOOK_ID.fullmatch(options.id):
        raise SystemExit(
            f"{options.id}: potrzebna nowa nazwa w postaci parafia-rok, małymi literami, bez polskich znaków"
        )
    if options.jednostka:
        found = _z_archiwum(options)
    else:
        if not options.plik:
            raise SystemExit("podaj --plik (Wikimedia Commons) albo --jednostka (Szukaj w Archiwach)")
        found = commons.opis_pliku(options.plik) | {"plik": options.plik, "do_roku": options.do_roku}
        found.pop("adres")
    number = "jednostka" if options.jednostka else "commons_id"
    known = [book.id for book in ksiega.wszystkie() if getattr(book, number) == found[number]]
    if known:
        raise SystemExit(f"ta księga już jest: {known[0]}")
    for name in ("archiwum", "sygnatura"):
        found[name] = getattr(options, name) or found.get(name, "")
        if not found[name]:
            raise SystemExit(f"podaj --{name}, bo nie ma jej w naszym spisie")
    names = {name: getattr(options, name) for name in ("id", "parafia", "rok")}
    scans = found.pop("skany", [])
    book = ksiega.Ksiega(**names, parafia_dzis=options.dzis, pomijamy=options.pomijamy, **found)
    if scans:
        ksiega.pisz(folder / "skany.tsv", "\n".join(scans) + "\n")
    book.zapisz()
    if problems := sprawdz.bledy(folder):
        shutil.rmtree(folder)
        raise SystemExit("\n".join(problems))
    if book.grupy():
        print(f"{book.id}: gotowa do czytania, grup stron: {len(book.grupy())}")
    else:
        print(f"{book.id}: potrzebna mapa stron, uv run metryki mapa {book.id}")


def _z_archiwum(options: argparse.Namespace) -> dict:
    """The description comes from our catalogue, the names of the photographs from a file the helper saved."""
    if not options.skany:
        raise SystemExit("podaj --skany PLIK: nazwy skanów, jedna w linii (jak je zapisać: AGENTS.md)")
    row = katalog.jednostka(options.jednostka) or {}
    try:
        scans = Path(options.skany).read_text(encoding="utf-8-sig").split()
    except (OSError, ValueError) as error:
        raise SystemExit(f"nie da się wczytać {options.skany}: {error}") from None
    count = int(row.get("skanow") or options.skanow)
    if not count:
        raise SystemExit("tej księgi nie ma w naszym spisie: podaj --skanow, liczbę skanów ze strony księgi")
    if len(scans) != count:
        raise SystemExit(f"nazw skanów jest {len(scans)}, a księga ma {count}. Ponad 200 skanów: kilka stron listy")
    first, _, last = row.get("lata", f"{options.rok}-{options.do_roku}").partition("-")
    if row and options.rok != int(first):
        raise SystemExit(f"podaj --rok {first}, bo to księga z lat {row['lata']}")
    return {
        "plik": f"{row['zespol']}. {row['tytul']}" if row else options.parafia,
        "archiwum": row.get("archiwum", ""),
        "sygnatura": row.get("sygnatura", ""),
        "do_roku": int(last or 0),
        "jednostka": options.jednostka,
        "commons_id": 0,
        "sha1": "",
        "stron": len(scans),
        "licencja": "Public domain",
        "skany": scans,
    }


def zrob_mapy(options: argparse.Namespace) -> None:
    failed = []
    for book in options.id:
        try:
            mapa.zrob_mape(ksiega.wczytaj(book))
        except LimitReached as limit:
            raise SystemExit(f"LIMIT planu: {limit}. Uruchom to samo polecenie później.") from None
        except BadAnswer as error:
            failed.append(f"{book}: {error}. Uruchom to samo polecenie jeszcze raz.")
    if failed:
        raise SystemExit("\n".join(failed))


def przeczytaj(options: argparse.Namespace) -> None:
    claimed = set() if options.takze_zajete else pomoc.otwarte_zmiany()
    for name in options.id:
        book = ksiega.wczytaj(name)
        if not book.grupy():
            raise SystemExit(f"{name}: najpierw zrób mapę stron: metryki mapa {name}")
        if name in pomoc.zarezerwowane() and not options.takze_zajete:
            raise SystemExit(f"{name}: tę księgę ktoś już czyta (zajete.txt)")
        jobs = pomoc.nieprzeczytane(book, claimed)
        unread = len(pomoc.nieprzeczytane(book, set()))
        if unread and not jobs:
            raise SystemExit(
                f"{name}: {unread} grup czeka, ale są zajęte w otwartej zmianie. Twoja? Dodaj --takze-zajete"
            )
        jobs = jobs[: options.ile]
        try:
            failed = czytaj.czytaj_ksiege(
                book, jobs, options.naraz, lambda line: print(line, flush=True), czytaj.MODEL, czytaj.EFFORT
            )
        except LimitReached as limit:
            raise SystemExit(f"LIMIT planu: {limit}. Uruchom to samo później, zacznie od brakujących.") from None
        if failed == 0 and options.ile is None:
            commons.sprzataj(book)
        print(f"{name} gotowe, nieudanych grup stron: {failed}", flush=True)


def sprawdzaj(options: argparse.Namespace) -> None:
    folders = [ksiega.KSIEGI / name for name in options.id] or sorted(
        path for path in ksiega.KSIEGI.iterdir() if path.name != ".DS_Store"
    )
    problems = [problem for folder in folders for problem in sprawdz.bledy(folder)]
    if problems:
        raise SystemExit("\n".join(problems))
    books = [ksiega.wczytaj(folder.name) for folder in folders]
    if twice := sprawdz.powtorzone(books):
        raise SystemExit("\n".join(twice))
    if options.uwagi:
        print("\n".join(f"{book.id} {note}" for book in books for note in sprawdz.uwagi(book)))
    print(f"W porządku: {len(books)} ksiąg, {sum(len(book.odczyty()) for book in books)} odczytów")


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # Windows would otherwise fail on the first Polish letter
    parser = argparse.ArgumentParser(prog="metryki", description=__doc__)
    commands = parser.add_subparsers(required=True)
    add = commands.add_parser("dodaj", help="nowa księga z Szukaj w Archiwach albo Wikimedia Commons")
    for name in ("id", "parafia", "dzis"):
        add.add_argument(f"--{name}", required=True)
    for name in ("plik", "archiwum", "sygnatura", "skany"):
        add.add_argument(f"--{name}", default="")
    add.add_argument("--jednostka", type=int, default=0, help="numer z linku w Szukaj w Archiwach")
    add.add_argument("--rok", type=int, required=True)
    add.add_argument("--do-roku", type=int, default=0, help="ostatni rok księgi z kilku lat, gdy nie ma jej w spisie")
    add.add_argument("--skanow", type=int, default=0, help="liczba skanów księgi, gdy nie ma jej w spisie")
    add.add_argument("--pomijamy", default="", help="rodzaje stron, które ma już inny indeks, np. M")
    add.set_defaults(run=dodaj)
    sort = commands.add_parser("mapa", help="co jest na której stronie")
    sort.add_argument("id", nargs="+")
    sort.set_defaults(run=zrob_mapy)
    read = commands.add_parser("czytaj", help="odczyt słowo w słowo przez Claude Code")
    read.add_argument("id", nargs="+")
    read.add_argument("--naraz", type=int, default=4)
    read.add_argument("--ile", type=int, help="najwyżej tyle grup stron")
    read.add_argument("--takze-zajete", action="store_true", help="czytaj też to, co jest zajęte")
    read.set_defaults(run=przeczytaj)
    help_ = commands.add_parser("pomoz", help="weź małą paczkę wolnych stron do przeczytania")
    help_.add_argument("--ile", type=int, default=1, help="ile grup stron")
    help_.add_argument("--gdzie", default="", help="tylko ta parafia albo miejscowość")
    help_.set_defaults(run=lambda options: pomoc.pomoz(options.ile, options.gdzie))
    left = commands.add_parser("wolne", help="ile grup stron czeka na czytanie")
    left.set_defaults(run=lambda options: print(pomoc.stan_roboty()))
    find = commands.add_parser("katalog", help="znajdź księgę po nazwie miejscowości")
    find.add_argument("nazwa", nargs="+")
    find.set_defaults(run=lambda options: katalog.pokaz(" ".join(options.nazwa)))
    give = commands.add_parser("oddaj", help="sprawdź i zapisz odczyt z paczki")
    give.add_argument("nazwa")
    give.add_argument("--model", required=True, help="pełna nazwa modelu, który czytał")
    give.add_argument("--effort", default="nieznany")
    give.set_defaults(run=lambda options: pomoc.oddaj(options.nazwa, options.model, options.effort))
    check = commands.add_parser("sprawdz", help="sprawdź zapisane odczyty")
    check.add_argument("id", nargs="*")
    check.add_argument("--uwagi", action="store_true", help="pokaż też miejsca do obejrzenia")
    check.set_defaults(run=sprawdzaj)
    build = commands.add_parser("buduj", help="zrób listy, tabele i dane strony z odczytów")
    build.set_defaults(run=lambda options: print(buduj.zbuduj_wszystko()))
    options = parser.parse_args()
    options.run(options)


if __name__ == "__main__":
    main()
