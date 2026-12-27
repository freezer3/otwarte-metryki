"""One plain page for each parish we have read: years, surnames and places as text a search engine can show."""

from __future__ import annotations

import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

from metryki import katalog, ksiega
from metryki.ksiega import Ksiega

ENTRIES = 1000  # a parish with fewer has too little to stand alone
MENTIONS = 5  # below that a surname is often a misreading
REPO = "https://github.com/freezer3/otwarte-metryki/tree/main/ksiegi/"

PAGE = """<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{parish}: stare metryki i nazwiska</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{address}">
<meta property="og:title" content="{parish}: stare metryki i nazwiska">
<meta property="og:description" content="{description}">
<link rel="stylesheet" href="../../styl.css">
</head>
<body>
<header>
  <p><a href="../../">Otwarte metryki</a></p>
  <h1>{parish}</h1>
  <p>{count}, lata {years}, słowo w&nbsp;słowo, przy każdym link do&nbsp;skanu.</p>
  <p class="cicho">Dziś: {today}. Księgi: {archives}.</p>
</header>
<main>
  <form action="../../" role="search">
    <label for="q">Szukaj w&nbsp;całym zbiorze</label>
    <div class="wiersz">
      <input id="q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="np. {common_first}">
      <button type="submit">Szukaj</button>
    </div>
  </form>
  <section>
    <h2>Księgi</h2>
    {without}<ul class="lata">{books}</ul>
  </section>
  <section>
    <h2>Nazwiska</h2>
    <p>{surnames_count}, każde co&nbsp;najmniej {mentions}&nbsp;razy. Liczba mówi, przy ilu osobach we&nbsp;wpisach
    pada nazwisko, także panieńskie. Bez odczytów niepewnych, oznaczonych&nbsp;[?].
    Pozostałych szukaj w&nbsp;polu wyżej.</p>
    <ul class="spis">{surnames}</ul>
  </section>
  <section>
    <h2>Miejscowości</h2>
    <ul class="spis">{places}</ul>
  </section>
  <section>
    <h2>Zanim zaufasz</h2>
    <p>Teksty czytał model AI i&nbsp;nikt ich jeszcze nie sprawdził, więc nazwiska mogą mieć błędy.
    Do drzewa przepisuj dane ze&nbsp;skanu.</p>
  </section>
</main>
</body>
</html>
"""


WITHOUT_MARRIAGES = """<p class="cicho">Bez ślubów, bo są już w&nbsp;<a href="https://geneteka.genealodzy.pl/">Genetece</a>.</p>
    """


def _spis(names: Counter[str], alphabet) -> str:
    def item(name: str, count: int) -> str:
        return f'<li><a rel="nofollow" href="../../?q={quote(name)}">{escape(name)}</a> <span>{count}</span></li>'

    chosen = [(name, count) for name, count in names.items() if count >= MENTIONS]
    return "".join(item(name, count) for name, count in sorted(chosen, key=lambda row: alphabet(row[0])))


def _pewne(names) -> Counter[str]:
    """Counts names read in full: a doubt [?], a gap [...] or a crossed out word is not a name to list."""
    return Counter(name for name in names if re.fullmatch(r"[^\W\d_][^\[\]~<>*?_\d]*", name))


def _lata(books: list[Ksiega]) -> str:
    """The years the books cover, so that a gap shows: 1841, 1849, 1856 or 1876-1894, 1906."""
    ranges: list[list[int]] = []
    for year in sorted({year for book in books for year in range(book.rok, max(book.rok, book.do_roku) + 1)}):
        if ranges and year == ranges[-1][1] + 1:
            ranges[-1][1] = year
        else:
            ranges.append([year, year])
    return ", ".join("-".join(map(str, dict.fromkeys(pair))) for pair in ranges)


def _strona(address: str, books: list[tuple[Ksiega, list[dict]]], odmiana, alphabet) -> str:
    book, everything = books[0][0], [entry for _, entries in books for entry in entries]
    surnames = _pewne(name for entry in everything for person in entry["osoby"] for name in dict.fromkeys(person[2:4]))
    places = _pewne(entry["miejsce"] for entry in everything)
    frequent = sum(count >= MENTIONS for count in surnames.values())
    years = _lata([one for one, _ in books])
    count = odmiana(len(everything), "wpis", "wpisy", "wpisów")
    common = ", ".join(name for name, _ in surnames.most_common(5))
    texts = {
        "common_first": common.split(",")[0],
        "parish": book.parafia,
        "years": years,
        "address": address,
        "description": f"{count} z ksiąg parafii {book.parafia}, lata {years}. Najczęstsze nazwiska: {common}. "
        "Pełne teksty z linkiem do skanu.",
        "today": book.parafia_dzis,
        "archives": "; ".join(sorted({one.archiwum for one, _ in books})),
        "surnames_count": odmiana(frequent, "nazwisko", "nazwiska", "nazwisk"),
    }
    lists = {
        "count": count.replace(" ", "&nbsp;"),
        "mentions": MENTIONS,
        "without": WITHOUT_MARRIAGES if any("M" in one.pomijamy for one, _ in books) else "",
        "books": "".join(
            f'<li><a href="{REPO}{one.id}">{escape(one.lata)}</a> '
            f"<span>{odmiana(len(entries), 'wpis', 'wpisy', 'wpisów')}</span></li>"
            for one, entries in books
        ),
        "surnames": _spis(surnames, alphabet),
        "places": _spis(places, alphabet),
    }
    return PAGE.format(**{key: escape(text) for key, text in texts.items()}, **lists)


def _adres(parish: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", katalog.bez_ogonkow(parish)).strip("-")


def zbuduj(site: Path, www: str, collection: list[tuple[Ksiega, list[dict]]], odmiana, alphabet) -> None:
    """Writes a page for every parish with enough entries, links to them on the home page, and sitemap.xml.

    The address comes from the name of the parish, so a new book never moves a page people already link to.
    """
    folder = site / "parafia"
    for old in folder.glob("*/index.html"):
        old.unlink()
    parishes: dict[str, list[tuple[Ksiega, list[dict]]]] = {}
    for book, entries in collection:
        if entries:
            parishes.setdefault(_adres(book.parafia), []).append((book, entries))
    links = []
    for name, books in sorted(parishes.items()):
        if sum(len(entries) for _, entries in books) < ENTRIES:
            continue
        books.sort(key=lambda pair: pair[0].rok)
        links.append((f"parafia/{name}/", books[0][0].parafia))
        ksiega.pisz(folder / name / "index.html", _strona(www + links[-1][0], books, odmiana, alphabet))
    home = site / "index.html"
    if home.exists():
        items = "".join(f'<li><a href="{address}">{escape(parish)}</a></li>' for address, parish in links)
        text = home.read_text(encoding="utf-8")
        ksiega.pisz(home, re.sub("(<!-- parafie -->).*?(<!-- /parafie -->)", rf"\g<1>{items}\g<2>", text, flags=re.S))
    urls = "".join(f"  <url><loc>{www}{address}</loc></url>\n" for address in ["", *(link[0] for link in links)])
    ksiega.pisz(
        site / "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n',
    )
