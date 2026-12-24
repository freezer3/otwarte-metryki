import json
from pathlib import Path

import pytest

from metryki import buduj, czytaj, ksiega, pomoc, sprawdz

BOOK = {
    "id": "wies-1887", "parafia": "Wieś, rzymskokatolicka", "parafia_dzis": "Wieś", "rok": 1887, "archiwum": "Archiwum",
    "sygnatura": "1", "plik": "Wieś.pdf", "commons_id": 7, "sha1": "0", "stron": 8, "licencja": "CC0",
}  # fmt: skip
KINDS = {1: "T", 2: "P", 3: "UL", 4: "UP", 5: "Z", 6: "Z", 7: "M", 8: "K"}


def entry(**changes):
    return {
        "typ": "U", "nr": "1", "str": [3, 4], "margines": "Новакъ", "kolumny": ["1", "", "2", "5"],
        "tekst": ["окрещено ди-|тя Иванъ"], "data": "1887-01-02", "data_aktu": "1887-01-05", "miejsce": "Wieś",
        "osoby": [["dziecko", "Jan", "Nowak", "", "", "", ""], ["matka", "Anna", "Nowak", "Lis", "", "", ""]],
        "uwagi": "",
    } | changes  # fmt: skip


@pytest.fixture
def book(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    made = ksiega.Ksiega(**BOOK)
    made.zapisz()
    made.zapisz_mape(KINDS)
    return made


def answer(book, name="wies-1887-003", **changes):
    ksiega.pisz(Path("paczka") / f"{name}.json", json.dumps({"wpisy": [entry(**changes)], "inne": ""}))


def test_pages_are_grouped_by_what_stands_on_them():
    assert ksiega.zadania(KINDS) == [[3, 4], [5, 6], [7]]
    assert ksiega.zadania({3: "UP", 4: "UL", 5: "UP", 6: "U", 7: "Z", 9: "Z"}) == [[3], [4, 5], [6], [7], [9]]


def test_a_helper_gives_an_answer_and_the_lists_follow(book, capsys):
    answer(book)
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    assert "odczyt wies-1887: 003" in capsys.readouterr().out
    assert sprawdz.bledy(book) == [] and sprawdz.uwagi(book) == []
    assert [pages for _, pages in pomoc.wolne(set())] == [[5, 6], [7]]
    assert buduj.zbuduj_wszystko().startswith("1 wpis, 2 wzmianki o osobach, 1 księga")
    text = (book.folder / "chrzty.md").read_text(encoding="utf-8")
    assert "### 1. Jan Nowak" in text and "ur. 2.01.1887, chrzest 5.01.1887" in text
    assert "окрещено дитя Иванъ" in text and "curid=7&page=3" in text and "#wies-1887/u3-1" in text
    people = json.loads(Path("strona/dane/osoby.json").read_text(encoding="utf-8"))
    assert people[1] == ["Nowak", "Lis", "Anna", "matka", 1887, "Wieś", 0, "u3-1", "Новакъ"]


@pytest.mark.parametrize(
    "changes",
    [
        {"data": "1921-01-01"},
        {"data": "2 stycznia 1887"},
        {"str": [5]},
        {"typ": "X"},
        {"osoby": []},
        {"osoby": [["dziecko", "Jan"]]},
        {"tekst": [""]},
        {"uwagi": "<script>alert(1)</script>"},
        {"uwagi": "[zobacz](https://example.com)"},
        {"nr": 1},
        {"kolumny": None},
        {"str": 3},
        {"typ": ["U"]},
        {"data": "1887-13-45"},
    ],
)
def test_wrong_answers_are_not_stored(book, changes):
    answer(book, **changes)
    with pytest.raises(SystemExit):
        pomoc.oddaj("wies-1887-003", "some-model", "low")
    assert not (book.folder / "odczyt").exists()


@pytest.mark.parametrize("name", ["wies-1887-004", "inna-1887-003", "../../etc-003", "wies-1887"])
def test_unknown_groups_are_refused(book, name):
    with pytest.raises(SystemExit):
        pomoc.oddaj(name, "some-model", "low")


def test_a_file_from_a_stranger_never_breaks_the_check(book):
    folder = book.folder / "odczyt"
    for name, text in {"003.json": "[", "005.json": "[]", "007.json": '{"czytal": {}}', "x.json": "{}"}.items():
        ksiega.pisz(folder / name, text)
    ksiega.pisz(folder / "900.json", json.dumps({"czytal": {"model": "m"}}))
    assert len(sprawdz.bledy(book)) == 5


def test_groups_claimed_in_open_pull_requests_are_skipped(book):
    claimed = pomoc.zajete_w_tytulach(["odczyt wies-1887: 003, 005", "poprawka README", "odczyt inna-1900: 007"])
    assert claimed == {("wies-1887", 3), ("wies-1887", 5), ("inna-1900", 7)}
    assert [pages for _, pages in pomoc.wolne(claimed)] == [[7]]
    ksiega.pisz(pomoc.RESERVED, "wies-1887\n")
    assert pomoc.wolne(set()) == []


def test_dates_that_differ_in_the_two_places_are_pointed_out(book):
    notes = sprawdz.uwagi_wpisow(book, [entry(kolumny=["1", "", "3", "5"]), entry(data="1887-01-06")])
    assert len(notes) == 3 and "urodzenia" in notes[0]


def test_text_columns_join_words_split_between_lines():
    assert buduj.ciagly("въ При-|ходскомъ|Костелѣ") == "въ Приходскомъ Костелѣ"


def test_a_young_book_without_dates_is_refused(book):
    book.rok = 1944
    reading = {"strony": [3, 4], "czytal": {"model": "m", "effort": "e", "dnia": "d"}, "inne": ""}
    assert sprawdz.bledy_odczytu(book, [3, 4], reading | {"wpisy": [entry(data="", data_aktu="")]})


def test_format_check_accepts_the_example():
    assert czytaj.bledy_formatu({"wpisy": [entry()], "inne": ""}, [3, 4]) == []
