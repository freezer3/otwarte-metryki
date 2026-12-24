"""Odczyt starych metryk z otwartych skanów. Pomocnicy: pomoz, oddaj, sprawdz."""

from __future__ import annotations

import argparse

from metryki import buduj, commons, czytaj, ksiega, mapa, pomoc, sprawdz
from metryki.model import LimitReached


def dodaj(options: argparse.Namespace) -> None:
    found = commons.opis_pliku(options.plik)
    if found["licencja"] not in commons.OPEN_LICENCES:
        raise SystemExit(f"licencja {found['licencja']}: bierzemy tylko domenę publiczną i CC0")
    if options.rok > sprawdz.LAST_YEAR:
        raise SystemExit(f"rok {options.rok}: bierzemy księgi najpóźniej z {sprawdz.LAST_YEAR} roku")
    found.pop("adres")
    ksiega.Ksiega(
        id=options.id,
        parafia=options.parafia,
        parafia_dzis=options.dzis,
        rok=options.rok,
        archiwum=options.archiwum,
        sygnatura=options.sygnatura,
        plik=options.plik,
        **found,
    ).zapisz()


def przeczytaj(options: argparse.Namespace) -> None:
    for book in options.id:
        try:
            failed = czytaj.czytaj_ksiege(ksiega.wczytaj(book), options.naraz, lambda line: print(line, flush=True))
        except LimitReached as limit:
            raise SystemExit(
                f"LIMIT planu: {limit}. Uruchom to samo polecenie później, zacznie od brakujących."
            ) from None
        print(f"{book} gotowe, nieudanych grup stron: {failed}", flush=True)


def sprawdzaj(options: argparse.Namespace) -> None:
    books = [ksiega.wczytaj(book) for book in options.id] or ksiega.wszystkie()
    problems = [problem for book in books for problem in sprawdz.bledy(book)]
    if options.uwagi:
        print("\n".join(f"{book.id} {note}" for book in books for note in sprawdz.uwagi(book)))
    if problems:
        raise SystemExit("\n".join(problems))
    print(f"W porządku: {len(books)} ksiąg, {sum(len(book.odczyty()) for book in books)} odczytów")


def main() -> None:
    parser = argparse.ArgumentParser(prog="metryki", description=__doc__)
    commands = parser.add_subparsers(required=True)
    add = commands.add_parser("dodaj", help="nowa księga z pliku PDF na Wikimedia Commons")
    for name in ("id", "plik", "parafia", "dzis", "archiwum", "sygnatura"):
        add.add_argument(f"--{name}", required=True)
    add.add_argument("--rok", type=int, required=True)
    add.set_defaults(run=dodaj)
    sort = commands.add_parser("mapa", help="co jest na której stronie")
    sort.add_argument("id", nargs="+")
    sort.set_defaults(run=lambda options: [mapa.zrob_mape(ksiega.wczytaj(book)) for book in options.id])
    read = commands.add_parser("czytaj", help="odczyt słowo w słowo przez Claude Code")
    read.add_argument("id", nargs="+")
    read.add_argument("--naraz", type=int, default=4)
    read.set_defaults(run=przeczytaj)
    help_ = commands.add_parser("pomoz", help="weź małą paczkę wolnych stron do przeczytania")
    help_.add_argument("--ile", type=int, default=1, help="ile grup stron")
    help_.set_defaults(run=lambda options: pomoc.pomoz(options.ile))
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
