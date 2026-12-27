"""One plain page for each parish we have read: years, surnames and places as text a search engine can show."""

from __future__ import annotations

import re
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

from metryki import ksiega
from metryki.ksiega import Ksiega

ENTRIES = 1000  # a parish with fewer has too little to stand alone
MENTIONS = 5  # below that a surname is often a misreading
REPO = "https://github.com/freezer3/otwarte-metryki/tree/main/ksiegi/"

PAGE = """<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{place}: stare metryki i nazwiska z lat {years}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{address}">
<meta property="og:title" content="{place}: stare metryki i nazwiska">
<meta property="og:description" content="{description}">
<link rel="stylesheet" href="../../styl.css">
</head>
<body>
<header>
  <p><a href="../../">Otwarte metryki</a></p>
  <h1>{parish}</h1>
  <p>{count} z ksiąg z&nbsp;lat {years}, słowo w&nbsp;słowo, przy każdym link do&nbsp;skanu.</p>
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
    <ul class="lata">{books}</ul>
  </section>
  <section>
    <h2>Nazwiska</h2>
    <p>{surnames_count}, każde wymienione co&nbsp;najmniej {mentions}&nbsp;razy.
    Liczba mówi, ile razy pada w&nbsp;księgach, także przy rodzicach i&nbsp;chrzestnych.
    Rzadszych szukaj w&nbsp;polu wyżej.</p>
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


def _spis(names: Counter[str], alphabet) -> str:
    def item(name: str, count: int) -> str:
        return f'<li><a rel="nofollow" href="../../?q={quote(name)}">{escape(name)}</a> <span>{count}</span></li>'

    chosen = [(name, count) for name, count in names.items() if count >= MENTIONS]
    return "".join(item(name, count) for name, count in sorted(chosen, key=lambda row: alphabet(row[0])))


def _pewne(names) -> Counter[str]:
    """Counts names written in full letters: a doubt [?], a gap [...] or a crossed out word is not a name to list."""
    return Counter(name for name in names if re.fullmatch(r"[^\W\d_]+(?:[ '-][^\W\d_]+)*", name) and name[0].isupper())


def _strona(address: str, books: list[tuple[Ksiega, list[dict]]], odmiana, alphabet) -> str:
    book, everything = books[0][0], [entry for _, entries in books for entry in entries]
    surnames = _pewne(person[2] for entry in everything for person in entry["osoby"])
    places = _pewne(entry["miejsce"] for entry in everything)
    frequent = sum(count >= MENTIONS for count in surnames.values())
    years = f"{books[0][0].rok}-{max(max(one.rok, one.do_roku) for one, _ in books)}"
    place = book.parafia.split(",")[0]
    count = odmiana(len(everything), "wpis", "wpisy", "wpisów")
    common = ", ".join(name for name, _ in surnames.most_common(5))
    texts = {
        "place": place,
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
        "books": "".join(
            f'<li><a href="{REPO}{one.id}">{escape(one.lata)}</a> '
            f"<span>{odmiana(len(entries), 'wpis', 'wpisy', 'wpisów')}</span></li>"
            for one, entries in books
        ),
        "surnames": _spis(surnames, alphabet),
        "places": _spis(places, alphabet),
    }
    return PAGE.format(**{key: escape(text) for key, text in texts.items()}, **lists)


def zbuduj(site: Path, www: str, collection: list[tuple[Ksiega, list[dict]]], odmiana, alphabet) -> None:
    """Writes parafia/<parish>/index.html for every parish with enough entries, and sitemap.xml with all the pages."""
    folder = site / "parafia"
    for old in folder.glob("*/index.html"):
        old.unlink()
    parishes: dict[str, list[tuple[Ksiega, list[dict]]]] = {}
    for book, entries in collection:
        if entries:
            parishes.setdefault(book.parafia, []).append((book, entries))
    addresses = [www]
    for books in parishes.values():
        if sum(len(entries) for _, entries in books) < ENTRIES:
            continue
        books.sort(key=lambda pair: pair[0].rok)
        name = re.sub(r"-\d{4}.*$", "", books[0][0].id)
        addresses.append(f"{www}parafia/{name}/")
        ksiega.pisz(folder / name / "index.html", _strona(addresses[-1], books, odmiana, alphabet))
    urls = "".join(f"  <url><loc>{address}</loc></url>\n" for address in addresses)
    ksiega.pisz(
        site / "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n',
    )
