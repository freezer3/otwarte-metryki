"""The plain pages of parishes, over a small made-up collection."""

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from metryki import buduj, parafie

WWW = "https://example.org/zbior/"
RZYMSKA = "parafia/wies-rzymskokatolicka"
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
        pomijamy="M" if "zgony" in name else "",
    )


def _wpis(*surnames, place="Wieś", maiden=""):
    return {"miejsce": place, "osoby": [["dziecko", "Jan", surname, maiden, ""] for surname in surnames]}


def _zbuduj(folder, collection):
    parafie.zbuduj(folder, WWW, collection, buduj.odmiana, buduj._alfabet)


@pytest.fixture
def mala(tmp_path, monkeypatch):
    monkeypatch.setattr(parafie, "ENTRIES", 10)
    entries = [_wpis("Łoś", "Zając", "Lis", "von Öhm", maiden="von Öhm") for _ in range(6)]
    (tmp_path / "index.html").write_text("<ul><!-- parafie -->stare<!-- /parafie --></ul>", encoding="utf-8")
    odd = [_wpis("Rzadki", "Lis[?]", "", "~~Lis~~", "[...]", "<script>", place="Wólka Mała") for _ in range(4)]
    _zbuduj(
        tmp_path,
        [
            (_ksiega("wies", 1890), [*entries[3:], *odd]),
            (_ksiega("wies", 1885), entries[:3]),
            (_ksiega("wies-zgony", 1880), entries[:1]),
            (_ksiega("wies", 1886, "Wieś, żydowska"), [*entries, *entries]),
            (_ksiega("osada", 1850, "Osada, rzymskokatolicka"), entries),
        ],
    )
    return tmp_path


def test_a_parish_lists_its_sure_and_frequent_surnames_in_polish_order(mala):
    page = (mala / RZYMSKA / "index.html").read_text(encoding="utf-8")
    assert SPIS.findall(page) == [
        ("../../?q=Lis", "Lis", "7"),
        ("../../?q=%C5%81o%C5%9B", "Łoś", "7"),
        ("../../?q=von%20%C3%96hm", "von Öhm", "28"),
        ("../../?q=Zaj%C4%85c", "Zając", "7"),
        ("../../?q=Wie%C5%9B", "Wieś", "7"),
    ]
    assert "<title>Wieś, rzymskokatolicka: stare metryki i nazwiska</title>" in page
    assert "lata 1880, 1885, 1890, słowo" in page
    assert page.index("wies-1885") < page.index("wies-1890")
    assert "Bez ślubów" in page and "Bez ślubów" not in (mala / "parafia/wies-zydowska/index.html").read_text("utf-8")
    assert "<b>" not in page and "<script" not in page


def test_the_sitemap_and_the_home_page_name_the_pages_that_exist(mala):
    addresses = re.findall("<loc>(.*?)</loc>", (mala / "sitemap.xml").read_text(encoding="utf-8"))
    assert addresses == [WWW, f"{WWW}{RZYMSKA}/", f"{WWW}parafia/wies-zydowska/"]
    assert {f"{WWW}{page.parent.relative_to(mala).as_posix()}/" for page in mala.glob("parafia/*/*")} == {
        *addresses[1:]
    }
    page = (mala / RZYMSKA / "index.html").read_text(encoding="utf-8")
    assert f'rel="canonical" href="{WWW}{RZYMSKA}/"' in page
    home = (mala / "index.html").read_text(encoding="utf-8")
    assert re.findall('href="(.*?)">(.*?)<', home) == [
        (f"{RZYMSKA}/", "Wieś, rzymskokatolicka"),
        ("parafia/wies-zydowska/", "Wieś, żydowska"),
    ]
    assert "stare" not in home


def test_the_home_page_has_a_place_for_the_parishes():
    assert "<!-- parafie -->" in Path("strona/index.html").read_text(encoding="utf-8")


def test_years_show_the_gaps():
    years = [SimpleNamespace(rok=start, do_roku=end) for start, end in ((1841, 1841), (1876, 1878), (1879, 0))]
    assert parafie._lata(years) == "1841, 1876-1879"


def test_a_page_of_a_parish_that_left_the_collection_is_gone(mala):
    _zbuduj(mala, [])
    assert not list(mala.glob("parafia/*/index.html"))
