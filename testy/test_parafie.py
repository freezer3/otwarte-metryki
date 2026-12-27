"""The plain pages of parishes, over a small made-up collection."""

import re
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

import pytest

from metryki import buduj, parafie

WWW = "https://example.org/zbior/"
SPIS = re.compile(r'<li><a rel="nofollow" href="([^"]*)">([^<]*)</a> <span>(\d+)</span></li>')


def _ksiega(name, year, parish="Wieś, rzymskokatolicka"):
    return SimpleNamespace(
        id=f"{name}-{year}",
        rok=year,
        do_roku=year,
        lata=str(year),
        parafia=parish,
        parafia_dzis="Wieś <b>",
        archiwum="Archiwum",
    )


def _wpis(*surnames, place="Wieś"):
    return {"miejsce": place, "osoby": [["dziecko", "Jan", surname, "", ""] for surname in surnames]}


def _zbuduj(folder, collection):
    parafie.zbuduj(folder, WWW, collection, buduj.odmiana, buduj._alfabet)


@pytest.fixture
def mala(tmp_path, monkeypatch):
    monkeypatch.setattr(parafie, "ENTRIES", 10)
    entries = [_wpis("Łoś", "Zając", "Lis") for _ in range(6)]
    odd = [_wpis("Rzadki", "Lis[?]", "", "~~Lis~~", "[...]", "<script>", place="Wólka Mała") for _ in range(4)]
    _zbuduj(
        tmp_path,
        [
            (_ksiega("wies", 1890), [*entries[3:], *odd]),
            (_ksiega("wies", 1885), entries[:3]),
            (_ksiega("osada", 1850, "Osada, rzymskokatolicka"), entries),
        ],
    )
    return tmp_path


def test_a_parish_lists_its_sure_and_frequent_surnames_in_polish_order(mala):
    page = (mala / "parafia" / "wies" / "index.html").read_text(encoding="utf-8")
    assert SPIS.findall(page) == [
        ("../../?q=Lis", "Lis", "6"),
        ("../../?q=%C5%81o%C5%9B", "Łoś", "6"),
        ("../../?q=Zaj%C4%85c", "Zając", "6"),
        ("../../?q=Wie%C5%9B", "Wieś", "6"),
    ]
    assert "<title>Wieś: stare metryki i nazwiska z lat 1885-1890</title>" in page
    assert page.index("wies-1885") < page.index("wies-1890")
    assert "<b>" not in page and "<script" not in page


def test_the_sitemap_names_the_pages_that_exist(mala):
    addresses = re.findall("<loc>(.*?)</loc>", (mala / "sitemap.xml").read_text(encoding="utf-8"))
    assert addresses == [WWW, f"{WWW}parafia/wies/"]
    page = (mala / "parafia" / "wies" / "index.html").read_text(encoding="utf-8")
    assert f'rel="canonical" href="{WWW}parafia/wies/"' in page


def test_a_page_of_a_parish_that_left_the_collection_is_gone(mala):
    _zbuduj(mala, [])
    assert not list(mala.glob("parafia/*/index.html"))


def test_the_home_page_links_only_to_parishes_with_a_page():
    class Linki(HTMLParser):
        parishes: list = []

        def handle_starttag(self, tag, attrs):
            address = dict(attrs).get("href", "")
            if tag == "a" and address.startswith("parafia/"):
                self.parishes.append(address.split("/")[1])

    links = Linki()
    links.feed(Path("strona/index.html").read_text(encoding="utf-8"))
    ids = [folder.name for folder in Path("ksiegi").iterdir() if (folder / "odczyt").is_dir()]
    assert links.parishes
    assert all(any(re.fullmatch(rf"{name}-\d{{4}}.*", book) for book in ids) for name in links.parishes)
