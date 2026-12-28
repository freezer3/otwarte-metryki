import csv
import io
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pypdf
import pytest
from PIL import Image

from metryki import __main__, buduj, commons, czytaj, katalog, ksiega, mapa, pomoc, sprawdz
from metryki import model as caller
from metryki.model import BadAnswer, LimitReached, Odpowiedz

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
    answer(book, miejsce="Wi\u00adeś")
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    assert "odczyt wies-1887: 003" in capsys.readouterr().out
    assert sprawdz.bledy(book.folder) == [] and sprawdz.uwagi(book) == []
    assert [pages for _, pages in pomoc.wolne(set())] == [[5, 6], [7]]
    assert buduj.zbuduj_wszystko().startswith("1 wpis, 2 wzmianki o osobach, 1 księga")
    text = (book.folder / "chrzty.md").read_text(encoding="utf-8")
    assert "### 1. Jan Nowak" in text and "ur. 2.01.1887, chrzest 5.01.1887" in text
    assert "окрещено дитя Иванъ" in text and "curid=7&page=3" in text and "#wies-1887/u3-1" in text
    [found] = json.loads(Path("strona/dane/wpisy.json").read_text(encoding="utf-8"))
    assert found[:6] == [0, "u3-1", "1887-01-02", "1887-01-05", "Wieś", "Новакъ"]
    assert found[6][1] == ["matka", "Anna", "Nowak", "Lis", ""]
    [listed] = json.loads(Path("strona/dane/ksiegi.json").read_text(encoding="utf-8"))
    assert (listed["wpisow"], listed["osob"]) == (1, 2)


def test_the_key_of_an_entry_names_the_small_file_that_holds_it(book):
    data = Path("strona/dane")
    answer(book)
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    answer(book, "wies-1887-005", typ="Z", str=[5, 6], osoby=[], uwagi="Nieczytelne")
    pomoc.oddaj("wies-1887-005", "some-model", "low")
    ksiega.pisz(data / "wies-1887.json", "[]")  # left by an older build
    ksiega.pisz(data / "dawna-1850" / "7.json", "[]")
    buduj.zbuduj_wszystko()
    files = {}
    for found in json.loads((data / "wpisy.json").read_text(encoding="utf-8")):
        page = int(found[1][1:].split("-")[0])  # the rule of partName in strona/strona.js
        files[found[1]] = f"wies-1887/{page // buduj.STRON_W_PLIKU}.json"
        assert found[1] in [one["klucz"] for one in json.loads((data / files[found[1]]).read_text(encoding="utf-8"))]
    assert files == {"u3-1": "wies-1887/0.json", "z5-1": "wies-1887/1.json"}
    [named], [nobody] = [json.loads((data / file).read_text(encoding="utf-8")) for file in files.values()]
    assert "margines" not in named and nobody["margines"] == "Новакъ"
    assert {path.name for path in data.iterdir()} == {"ksiegi.json", "wpisy.json", "wies-1887"}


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
        {"uwagi": "https&#58;&#47;&#47;example.com"},
        {"uwagi": "jan@moja-poczta.pl"},
        {"nr": "9999999999"},
        {"osoby": [["dziecko", "", "", "", "", "", ""]]},
        {"nr": "99[9]999"},
        {"miejsce": "a\n\n    b"},
        {"osoby": [["dziecko", "Jan", "a\n\n- b", "", "", "", ""]]},
        {"uwagi": "[x](https\\:\\/\\/example.com)"},
        {"tekst": ["htt-|ps://example.com"]},
        {"tekst": ["[skan]: //example.com"]},
        {"uwagi": "a\u202eb"},
        {"tekst": ["  "]},
        {"data": "1887-02-29"},
        {"data": "\u0661\u0668\u0668\u0667-01-02"},
        {"uwagi": "zobacz WWW.example.com"},
        {"tekst": ["w-|w=|w.example.com"]},
        {"uwagi": "\ud800"},
        {"str": [3.0]},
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
    assert len(sprawdz.bledy(book.folder)) == 5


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
    assert sprawdz.bledy_formatu({"wpisy": [entry()], "inne": ""}, [3, 4]) == []


@pytest.mark.parametrize(
    "changes",
    [
        {"id": "../../uciekla"},
        {"rok": 1950},
        {"rok": "1887"},
        {"licencja": "CC BY-SA 4.0"},
        {"parafia": "<img src=x>"},
        {"parafia": "Wieś\n# Nagłówek"},
        {"stron": 10**12},
        {"nowe": "pole"},
        {"pomijamy": "MX"},
    ],
)
def test_a_wrong_book_description_is_refused(book, changes):
    ksiega.pisz(book.folder / "ksiega.json", json.dumps(BOOK | changes))
    assert sprawdz.bledy(book.folder)


def test_a_wrong_map_or_a_strange_file_is_refused(book):
    assert sprawdz.bledy(book.folder) == []
    ksiega.pisz(book.folder / "program.py", "")
    assert len(sprawdz.bledy(book.folder)) == 1
    ksiega.pisz(book.folder / "mapa.tsv", "strona\trodzaj\n999\tQ\n")
    assert sprawdz.bledy(book.folder) and sprawdz.bledy(Path("ksiegi/bez-opisu-1887"))


def test_nothing_is_read_before_the_map_is_complete_nor_when_another_index_has_it(book):
    book.pomijamy = "M"
    assert book.grupy() == [[3, 4], [5, 6]]
    book.zapisz_mape({1: "T", 3: "UL"})
    assert book.grupy() == []


def model(monkeypatch, *steps):
    """A fake model: each step is an answer or an error, the last one repeats."""
    calls = []

    def ask(instruction, pictures, name, effort):
        step = steps[min(len(calls), len(steps) - 1)]
        calls.append(pictures)
        if isinstance(step, Exception):
            raise step
        return Odpowiedz(step, name, 1, 1, 0.1, 1.0)

    monkeypatch.setattr(czytaj, "zapytaj", ask)
    monkeypatch.setattr(mapa, "zapytaj", ask)
    monkeypatch.setattr(commons, "pobierz", lambda book: None)
    monkeypatch.setattr(commons, "powiekszona", lambda book, page: page)
    monkeypatch.setattr(commons, "miniatura", lambda book, page: page)
    return calls


def test_every_finished_reading_is_kept_when_a_later_page_fails(book, monkeypatch):
    good, told = {"wpisy": [], "inne": ""}, []
    calls = model(monkeypatch, {"wpisy": [entry(osoby=[])], "inne": ""}, good, OSError("uszkodzone zdjęcie"), good)
    failed = czytaj.czytaj_ksiege(book, book.grupy(), 1, told.append, "m", "low")
    stored = sorted(path.name for path in (book.folder / "odczyt").iterdir())
    assert failed == 1 and stored == ["003.json", "007.json"] and len(calls) == 4
    assert "OSError" in " ".join(told)


def test_a_plan_limit_stops_without_losing_what_is_done(book, monkeypatch):
    calls = model(monkeypatch, {"wpisy": [], "inne": ""}, LimitReached("5h"))
    with pytest.raises(LimitReached):
        czytaj.czytaj_ksiege(book, book.grupy(), 1, print, "m", "low")
    assert len(calls) == 2 and [p.name for p in (book.folder / "odczyt").iterdir()] == ["003.json"]


def test_a_map_continues_after_a_limit(book, monkeypatch):
    (book.folder / "mapa.tsv").unlink()
    monkeypatch.setattr(mapa, "BATCH", 4)
    kinds = [{"strony": {str(p): "Z" for p in pages}} for pages in ((1, 2, 3, 4), (5, 6, 7, 8))]
    model(monkeypatch, kinds[0], LimitReached("5h"))
    with pytest.raises(LimitReached):
        mapa.zrob_mape(book, 1)
    assert sorted(book.mapa()) == [1, 2, 3, 4]
    model(monkeypatch, kinds[1])
    assert len(mapa.zrob_mape(book, 1)) == 8


def test_a_reading_already_in_the_collection_is_not_given_again(book, monkeypatch):
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    monkeypatch.setattr(pomoc, "_juz_przyjety", lambda book, pages: True)
    with pytest.raises(SystemExit):
        pomoc.pomoz(1)


def test_a_whole_book_can_be_claimed(book):
    assert pomoc.wolne(pomoc.zajete_w_tytulach(["odczyt wies-1887: całość"])) == []


def test_help_works_in_a_windows_pipe(book, monkeypatch):
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "argv", ["metryki", "pomoz"])
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    monkeypatch.setattr(pomoc, "_juz_przyjety", lambda book, pages: False)
    monkeypatch.setattr(commons, "zdjecie_gotowe", lambda book, page, target: target)
    __main__.main()
    out.flush()
    assert "Słobodzian" in out.buffer.getvalue().decode("utf-8")


def test_an_entry_cut_off_by_the_page_is_kept_with_a_note(book):
    answer(book, osoby=[], uwagi="widać tylko brzeg wpisu")
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    assert any("nie dało się odczytać osób" in note for note in sprawdz.uwagi(book))
    buduj.zbuduj_wszystko()
    assert "osoby nieczytelne" in (book.folder / "chrzty.md").read_text(encoding="utf-8")


def test_links_in_place_of_our_files_are_refused(book):
    (book.folder / "README.md").symlink_to("/etc/hosts")
    assert sprawdz.bledy(book.folder)
    (book.folder / "README.md").unlink()
    answer(book)
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    reading = book.folder / "odczyt" / "003.json"
    reading.symlink_to(reading.rename("ukryte.json").resolve())
    assert sprawdz.bledy(book.folder)


@pytest.mark.parametrize("model", ["[GPT](x)", "a\n# Nagłówek", "", "x" * 100])
def test_the_name_of_the_model_is_plain(book, model):
    answer(book)
    with pytest.raises(SystemExit):
        pomoc.oddaj("wies-1887-003", model, "low")


def test_brackets_from_a_reading_never_become_a_link(book):
    answer(book, tekst=["[Skan] Новакъ[?](вдова)"])
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    buduj.zbuduj_wszystko()
    text = (book.folder / "chrzty.md").read_text(encoding="utf-8")
    assert "\\[Skan\\] Новакъ\\[?\\](вдова)" in text


def test_a_spreadsheet_gets_no_formulas_and_no_open_quotes(book):
    people = [["dziecko", "=1+1", '"Nowak', "", "", "", ""], ["ojciec", "Jan", "Nowak", "", "", "", ""]]
    answer(book, osoby=people)
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    buduj.zbuduj_wszystko()
    with (book.folder / "osoby.tsv").open(encoding="utf-8-sig", newline="") as table:
        rows = list(csv.reader(table, delimiter="\t"))
    assert len(rows) == 3 and rows[1][4:6] == ["'=1+1", '"Nowak']


def test_a_hidden_folder_is_refused_and_never_built(book, monkeypatch):
    ksiega.pisz(Path("ksiegi/.ukryta-1887/ksiega.json"), json.dumps(BOOK | {"id": "../uciekla"}))
    monkeypatch.setattr(sys, "argv", ["metryki", "sprawdz"])
    with pytest.raises(SystemExit) as refused:
        __main__.main()
    assert ".ukryta" in str(refused.value)
    buduj.zbuduj_wszystko()
    assert not Path("uciekla").exists()


@pytest.mark.parametrize("name", ["", "wies-1887", "Wies-1888", "wies-1887/odczyt", "../inne-1888"])
def test_adding_a_book_never_touches_another_one(book, monkeypatch, name):
    ksiega.pisz(book.folder / "odczyt" / "003.json", "{}")
    monkeypatch.setattr(commons, "opis_pliku", lambda title: pytest.fail("asked Commons before checking the name"))
    words = ["dodaj", "--id", name, "--plik", "a.pdf", "--rok", "1888", "--parafia", "W", "--dzis", "W"]
    monkeypatch.setattr(sys, "argv", ["metryki", *words, "--archiwum", "A", "--sygnatura", "1"])
    with pytest.raises(SystemExit):
        __main__.main()
    assert (book.folder / "odczyt" / "003.json").exists()


def test_the_owner_of_a_claim_is_told_how_to_go_on(book, monkeypatch):
    calls = model(monkeypatch, {"wpisy": [], "inne": ""})
    monkeypatch.setattr(pomoc, "otwarte_zmiany", lambda: {("wies-1887", pomoc.WHOLE)})
    monkeypatch.setattr(sys, "argv", ["metryki", "czytaj", "wies-1887"])
    with pytest.raises(SystemExit) as told:
        __main__.main()
    assert "--takze-zajete" in str(told.value) and not calls
    monkeypatch.setattr(sys, "argv", ["metryki", "czytaj", "wies-1887", "--takze-zajete", "--ile", "2"])
    __main__.main()
    assert len(calls) == 2


@pytest.mark.parametrize(
    "bad",
    [
        {"strony": ["U"]},
        {"strony": {"page 1": "U"}},
        subprocess.TimeoutExpired("claude", 1),
    ],
)
def test_a_strange_answer_costs_one_batch_of_the_map(book, monkeypatch, bad):
    (book.folder / "mapa.tsv").unlink()
    monkeypatch.setattr(mapa, "BATCH", 4)
    model(monkeypatch, bad, bad, bad, {"strony": {str(page): "Z" for page in (5, 6, 7, 8)}})
    with pytest.raises(BadAnswer):
        mapa.zrob_mape(book, 1)
    assert sorted(book.mapa()) == [5, 6, 7, 8]


def test_a_broken_picture_costs_one_batch_of_the_map(book, monkeypatch):
    (book.folder / "mapa.tsv").unlink()
    monkeypatch.setattr(mapa, "BATCH", 4)
    model(monkeypatch, OSError("broken picture"), {"strony": {str(page): "Z" for page in (5, 6, 7, 8)}})
    with pytest.raises(BadAnswer, match="broken picture"):
        mapa.zrob_mape(book, 1)
    assert sorted(book.mapa()) == [5, 6, 7, 8]


def test_guessed_digits_leave_no_gap_in_the_numbers(book):
    numbers = ("1", "[2]", "3.", "[...]4", "~~5~~ 6", "109/1887", "1 2 3 4 5 6 7 8", "12~~x~~34~~y~~567")
    entries = [entry(nr=number) for number in numbers]
    assert [sprawdz._numer(one) for one in entries] == [1, 2, 3, 0, 6, 109, 1, 12]
    assert not any(sprawdz.bledy_formatu({"wpisy": [one], "inne": ""}, [3, 4]) for one in entries)


def test_a_husband_named_beside_his_wife_goes_to_the_search(book):
    wife = ["chrzestna", "Anna", "Lis", "", "", "włościanka, żona Jana Lisa, wdowa", ""]
    answer(book, osoby=[["dziecko", "Jan", "Nowak", "", "", "", ""], wife])
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    buduj.zbuduj_wszystko()
    [found] = json.loads(Path("strona/dane/wpisy.json").read_text(encoding="utf-8"))
    assert [person[5:] for person in found[6]] == [[], ["żona Jana Lisa"]]


def test_brackets_in_a_text_are_stored_as_written(book):
    texts = ["слово [ ...] и [ ] конецъ"]
    answer(book, tekst=texts)
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    [stored] = book.odczyty()
    assert stored["wpisy"][0]["tekst"] == texts


def test_a_line_of_tildes_opens_no_code_block(book):
    answer(book, miejsce="~~~")
    pomoc.oddaj("wies-1887-003", "some-model", "low")
    buduj.zbuduj_wszystko()
    assert "\n~~~" not in (book.folder / "chrzty.md").read_text(encoding="utf-8")


def test_claude_starts_in_an_empty_folder_that_disappears(monkeypatch):
    seen = []

    def run(command, cwd, **options):
        seen.append((Path(cwd), list(Path(cwd).iterdir())))
        (Path(cwd) / "left-behind").write_text("x")
        raise subprocess.TimeoutExpired("claude", 1)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(subprocess.TimeoutExpired):
        caller.zapytaj("", [], "model", "low")
    folder, content = seen[0]
    assert content == [] and not folder.exists()


SCANS = [letter * 64 for letter in "abc"]
CATALOGUE = (
    "zespol\ttytul\tlata\tskanow\tsygnatura\tarchiwum\tlink\n"
    "Parafia w Łęgu\tAkta urodzeń\t1850\t3\t1/2/0/-/5\tArchiwum\thttps://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/77\n"
    "Parafia w Dębie\tAkta zgonów\t1851-1854\t9\t1/3/0/-/6\tArchiwum\thttps://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/78\n"
)


@pytest.fixture
def polish(book, monkeypatch):
    """A register of a Polish archive, added the way a helper adds it."""
    ksiega.pisz(Path("katalog/lodz.tsv"), CATALOGUE)
    ksiega.pisz(Path("nazwy.txt"), "\n".join(SCANS))
    words = ["dodaj", "--id", "leg-1850", "--rok", "1850", "--parafia", "Łęg, rzymskokatolicka", "--dzis", "Łęg"]
    monkeypatch.setattr(sys, "argv", ["metryki", *words, "--jednostka", "77", "--skany", "nazwy.txt"])
    __main__.main()
    return ksiega.wczytaj("leg-1850")


def test_a_register_of_a_polish_archive_is_ready_without_a_map(polish):
    assert polish.sygnatura == "1/2/0/-/5" and polish.grupy() == [[1], [2], [3]]
    assert polish.link_strony(2).endswith("/skan/-/skan/" + "b" * 64)
    assert not sprawdz.bledy(polish.folder)


def test_a_page_of_a_polish_archive_goes_all_the_way_to_the_website(polish):
    ksiega.pisz(pomoc.BATCH / "leg-1850-002.json", json.dumps({"wpisy": [entry(str=[2])], "inne": ""}))
    pomoc.oddaj("leg-1850-002", "some-model", "low")
    ksiega.pisz(pomoc.BATCH / "leg-1850-001.json", json.dumps({"wpisy": [], "inne": "Akta urodzeń 1850"}))
    pomoc.oddaj("leg-1850-001", "some-model", "low")
    buduj.zbuduj_wszystko()
    assert json.loads(Path("strona/dane/leg-1850/0.json").read_text(encoding="utf-8"))[0]["skany"] == ["b" * 64]
    assert "b" * 64 in (polish.folder / "osoby.tsv").read_text(encoding="utf-8")
    assert not any("brak wpisów" in note for note in sprawdz.uwagi(polish))


@pytest.mark.parametrize("names", ["", "a" * 64, "\n".join([*SCANS[:2], "../../obcy"])])
def test_wrong_names_of_photographs_are_refused(polish, names):
    ksiega.pisz(polish.folder / "skany.tsv", names)
    assert sprawdz.bledy(polish.folder)


def test_a_photograph_comes_from_the_archive_only_as_a_photograph(polish, monkeypatch):
    asked, sent = [], [b"<html>", b"\xff\xd8photo"]
    monkeypatch.setattr(commons, "_open", lambda address: asked.append(address) or io.BytesIO(sent.pop(0)))
    with pytest.raises(OSError):
        commons.zdjecie_gotowe(polish, 3, Path("paczka/3.jpg"))
    assert commons.zdjecie_gotowe(polish, 3, Path("paczka/3.jpg")).read_bytes().endswith(b"photo")
    assert asked == ["https://photos.szukajwarchiwach.gov.pl/" + "c" * 64 + "_max"] * 2


def test_the_catalogue_is_searched_without_polish_accents(polish, capsys):
    katalog.pokaz("debie zgonow 1853")
    assert "jednostka/78" in capsys.readouterr().out
    katalog.pokaz("Dębie 1860")
    assert "Nic nie pasuje dokładnie" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        katalog.pokaz("Nibylandia")


@pytest.mark.parametrize(
    "name, written",
    [
        ("Babice", "Babicach"), ("Warszawa", "Warszawie"), ("Kielce", "Kielcach"), ("Jędrzejów", "Jędrzejowie"),
        ("Rawa", "Rawie"), ("Lublin", "Lublinie"), ("Częstochowa", "Częstochowie"), ("Żabno", "Żabnie"),
        ("Zakopane", "Zakopanem"), ("Biała", "Białej"), ("Czarnca", "Czarncy"), ("Sieradz", "Sieradzu"),
        ("Białystok", "Białymstoku"), ("Krasnystaw", "Krasnymstawie"), ("Wieliczka", "Wieliczce"), ("Rabka", "Rabce"),
        ("Rawa Mazowiecka", "Rawie Mazowieckiej"), ("Mińsk Mazowiecki", "Mińsku Mazowieckim"), ("Turek", "Turku"),
        ("Jelenia Góra", "Jeleniej Górze"), ("Nowe Miasto", "Nowym Mieście"), ("Nowa Wieś", "Nowej Wsi"),
        ("Mielec", "Mielcu"), ("Suwałki", "Suwałkach"), ("Tarnowskie Góry", "Tarnowskich Górach"), ("Dąb", "Dębie"),
        ("Zamość", "Zamościu"), ("Końskie", "Końskich"), ("Gniezno", "Gnieźnie"), ("Ełk", "Ełku"), ("Łódź", "Łodzi"),
        ("Gołąb", "Gołębiu"), ("Narew", "Narwi"), ("Kodeń", "Kodniu"), ("Kamienny Most", "Kamiennym Moście"),
        ("Biały Kościół", "Białym Kościele"), ("Kobiele", "Kobieli"), ("Opole Lubelskie", "Opolu Lubelskim"),
        ("Zator", "Zatorze"), ("Skórzec", "Skórcu"), ("Nur", "Nurze"), ("Chodel", "Chodlu"),
        ("Łobez", "Łobzie"), ("Bydgoszcz", "Bydgoszczy"),
    ],
)  # fmt: skip
def test_a_place_is_found_under_its_usual_name(name, written):
    assert katalog.pasuje(name, f"Akta stanu cywilnego Parafii Rzymskokatolickiej w {written}")
    assert not katalog.pasuje(name, "Akta stanu cywilnego Parafii Rzymskokatolickiej w Rawiczu i Warcie")


@pytest.mark.parametrize(
    "name, other", [("Rzeszów", "Ostrzeszowie"), ("Chełm", "Chełmnie"), ("Ełk", "Wielkich"), ("Łódź", "Łódzkim")]
)
def test_a_longer_name_is_only_a_similar_one(name, other):
    assert not katalog.pasuje(name, f"Parafia w {other}")


@pytest.mark.parametrize("name", ["Białystok", "Rzeszów", "Chełm", "Rawa Mazowiecka", "Łódź", "Krasnystaw"])
def test_the_lists_in_the_repo_have_this_place(name, monkeypatch):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    assert any(katalog.pasuje(name, row.get("zespol", "")) for row in katalog.wiersze())


def test_a_big_town_shows_its_parishes_first(book, monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    katalog.pokaz("Nowy Sącz")
    assert "Małgorzaty" in capsys.readouterr().out
    for asked in ("Nowy Sącz katolicka", "Lublin żydowska"):
        katalog.pokaz(asked)
        assert "szukajwarchiwach" in capsys.readouterr().out


def test_a_register_of_several_years_is_offered_and_shown_with_all_of_them(polish, monkeypatch, capsys):
    polish.do_roku = 1854
    polish.zapisz()
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    monkeypatch.setattr(pomoc, "_juz_przyjety", lambda book, pages: False)
    monkeypatch.setattr(commons, "zdjecie_gotowe", lambda book, page, target: target)
    pomoc.pomoz(1, "Łęg 1853")
    assert "year 1850-1854" in capsys.readouterr().out
    buduj.zbuduj_wszystko()
    assert "Łęg, rzymskokatolicka, 1850-1854" in Path("STAN.md").read_text(encoding="utf-8")


def test_a_town_goes_before_a_street_of_the_same_name(polish, monkeypatch, capsys):
    street = ksiega.wczytaj("wies-1887")
    street.parafia = "Warszawa, NMP na Łęgu"
    street.zapisz()
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    monkeypatch.setattr(pomoc, "_juz_przyjety", lambda book, pages: False)
    monkeypatch.setattr(commons, "zdjecie_gotowe", lambda book, page, target: target)
    pomoc.pomoz(9, "Łęg")
    assert "wies-1887" not in capsys.readouterr().out


@pytest.mark.parametrize(
    "asked, title, other",
    [
        ("urodzenia", "Akta urodzeń", "Akta zgonów"),
        ("małżeństwa", "Księga małżeństw", "Akta zejść"),
        ("śluby", "Akta zaślubionych", "Kniga ob˝ Umerših˝"),
        ("zgony", "Akt zeyścia", "Taufbuch"),
        ("zgony", "Kniga ob˝ Umerših˝", "Akta małżeństw"),
    ],
)
def test_a_kind_of_record_is_found_in_the_words_of_the_archive(asked, title, other):
    fond = "Parafia św. Jana Chrzciciela w Turku"
    assert katalog.pasuje(f"Turek {asked}", fond, "", title)
    assert not katalog.pasuje(f"Turek {asked}", fond, "", other)
    assert katalog.pasuje(f"Turek {asked}", fond), "a row without a title may hold every kind"


def test_a_town_that_sounds_like_a_kind_or_a_confession_stays_a_town(polish, monkeypatch):
    for town in ("Słubice", "Żydowo", "Zgoń", "Pogrzebień"):
        assert not katalog.pasuje(town, "Okręg Bożniczy w Tarnowie", "", "Akta małżeństw i zgonów")
        assert katalog.pasuje(town, f"Parafia {town}", "", "Akta urodzeń")
    assert katalog.pasuje("Łomża izraelicka", "Akta Okręgu Bożniczego w Łomży")
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    with pytest.raises(SystemExit):
        pomoc.pomoz(1, "Słubice")


def test_a_longer_name_of_a_town_leads_to_its_short_one(polish, capsys):
    katalog.pokaz("Dąb Podlaski")
    out = capsys.readouterr().out
    assert "Najbliższe" in out and "jednostka/78" in out


def test_general_words_do_not_change_the_place(polish, monkeypatch, capsys):
    assert katalog.pasuje("parafia Łęg", polish.nazwa_miejsca, polish.lata, polish.tytul)
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    for asked, place in (("parafia Kamienna Góra", "Kamienna Góra"), ("metryki Jędrzejów 1850", "Jędrzejowie")):
        katalog.pokaz(asked)
        out = capsys.readouterr().out
        assert place in out and "dokładnie" not in out
    katalog.pokaz("Biała Podlaska 1837")
    assert "w Białej" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        katalog.pokaz("parafia Nibylandia")


@pytest.mark.parametrize("asked", ["Aleksandrów Łódzki", "Lublin, katedra św. Jana", "Aleksandrów Łódzki urodzenia"])
def test_other_registers_of_our_parish_are_shown(asked, monkeypatch, capsys):
    root = Path(__file__).parents[1]
    monkeypatch.setattr(katalog, "FOLDER", root / "katalog")
    monkeypatch.setattr(ksiega, "KSIEGI", root / "ksiegi")
    if not any(book.jednostka for book in ksiega.wszystkie()):
        pytest.skip("no registers of Polish archives here")
    katalog.pokaz(asked)
    out = capsys.readouterr().out
    assert "W zbiorze już są" in out and "/jednostka/" in out


@pytest.mark.parametrize("asked", ["Turek z lat 1840-1845", "kościół Turek 1840 \u2013 1845"])
def test_a_question_in_plain_words_finds_the_town(asked):
    assert katalog.pasuje(asked, "Parafia Turek", "1844")
    assert not katalog.pasuje("Księginice 1880", "Parafia Turek", "1880")


@pytest.mark.parametrize("asked, short", [("Piotrków Trybunalski", "piotrkow"), ("Biała Rawska", "biala")])
def test_a_full_name_tells_about_the_short_one(asked, short, monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    katalog.pokaz(asked)
    assert f"katalog {short}\n" in capsys.readouterr().out


@pytest.mark.parametrize(
    "asked, town",
    [
        ("parafia św. Mikołaja w Tarnowie", "w Tarnowie"),
        ("Nowe Skalmierzyce", "Skalmierzyce"),
        ("Świętochłowice Lipiny", "Świętochłowicach"),
        ("USC Skalmierzyce miasto", "Skalmierzyce"),
        ("Nowy Dwór Mazowiecki", "Nowym Dworze"),
        ("Jan Kowalski Turek", "Parafii Rzymskokatolickiej Turek"),
        ("Tarnów katedra", "Tarn"),
        ("Kraków św. Piotra i Pawła", "Krak"),
        ("Warszawa katedra św. Jana", "Warsz"),
        ("Szczecin Dąbie", "Szczecin"),
        ("Nekla powiat Września", "Nekla"),
        ("Swarzędz koło Poznania", "Swarzędz"),
        ("Kłecko powiat Gniezno 1880", "Kłecko"),
        ("akt zgonu Jan Nowak Szamocin 1880", "Szamocin"),
        ("Koło Nowak", "Koło"),
        ("Końskie koło Radomia 1850", "Końskich"),
        ("Końskie Kielce 1850", "Końskich"),
        ("żydowska Koło", "Koło"),
        ("Radom miasto 1880", "1880"),
        ("Kowalski Końskie 1850", "Końskich"),
        ("Wniebowzięcia NMP Pułtusk", "Pułtusk"),
        ("Najświętszego Serca Kielce", "Kielc"),
        ("Małgorzata Nowak Radom 1880", "Radom"),
        ("parafia Wszystkich Świętych Kielce 1880", "Kielc"),
        ("Ducha Świętego Toruń 1880", "Toru"),
        ("Trójcy Świętej Lublin 1880", "Lublin"),
        ("Święta Anna Kraków 1880", "Krak"),
        ("Święta Barbara Częstochowa 1880", "Częstoch"),
        ("akt urodzenia w powiecie Kielce 1880", "Kielc"),
        ("Opole Lubelskie żydowska 1850", "Bożniczego w Opolu"),
        ("Tomaszów Lubelski greckokatolicka 1850", "Greckokatolickiej"),
        ("Paweł Nowak Radom 1880", "Radom"),
        ("Magdalena Kowalska Końskie 1880", "Końskich"),
        ("akt zgonu Jan Nowak Piaski 1880", "Piask"),
        ("akta zgonów Jan Nowak wieś Piaski 1880", "Piask"),
        ("księgi kościelne Turek", "Parafii Rzymskokatolickiej Turek"),
        ("cerkiew Bielsk Podlaski", "Biels"),
        ("Kamienna Góra 1850", "Kamienna Góra"),
    ],
)
def test_the_nearest_answer_is_about_the_town(asked, town, monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    katalog.pokaz(asked)
    rows = [line for line in capsys.readouterr().out.splitlines() if "https://" in line]
    assert any(town in row for row in rows) and len(rows) <= katalog.SHOWN


def test_a_place_with_few_rows_tells_about_ukrainian_names(monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    katalog.pokaz("Kamieniec Podolski")
    assert katalog.UKRAINE in capsys.readouterr().out


def test_years_from_to_find_every_register_that_overlaps():
    assert katalog.pasuje("Turek 1840-1845", "Turek", "1844")
    assert katalog.pasuje("Turek 1840-1845", "Turek", "1830-1841")
    assert not katalog.pasuje("Turek 1840-1845", "Turek", "1846-1850")


@pytest.mark.parametrize(
    "asked",
    [
        "Maków Mazowiecki",
        "parafia Wniebowzięcia Olkusz 1880",
        "Święta Nibylandia 1880",
        "Mała Wieś 1880",
        "Jan Nowak Nibylandia",
        "Pruszcz Gdański",
    ],
)
def test_a_place_the_lists_lack_is_not_replaced_by_another(asked, monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    with pytest.raises(SystemExit):
        katalog.pokaz(asked)


def test_the_answer_names_the_words_it_left_out(monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    katalog.pokaz("Zduńska Wola 1880")
    assert "wola 1880 (bez: zdunska):" in capsys.readouterr().out
    katalog.pokaz("Kraków żydowska")
    assert "krakow (bez: zydowska):" in capsys.readouterr().out


def test_the_name_of_a_person_does_not_hide_registers_of_the_town(monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    katalog.pokaz("Lublin 1880")
    town = [line for line in capsys.readouterr().out.splitlines() if "https://" in line]
    katalog.pokaz("Jan Kowalski Lublin 1880")
    assert [line for line in capsys.readouterr().out.splitlines() if "https://" in line] == town


def test_a_district_with_its_own_registers_is_named_too(monkeypatch, capsys):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    katalog.pokaz("Kraków Podgórze")
    assert "Osobno: python3 -m metryki katalog podgorze\n" in capsys.readouterr().out


@pytest.mark.parametrize(
    "asked",
    [
        "Turek 1850 r.",
        "Turek po 1840",
        "wyznanie katolickie Turek",
        "diecezja, okolice Turek",
        "odpis aktu urodzenia Turek",
        "wieś Turek",
        "Turek urodzenie 1850",
        "akta stanu cywilnego Turek",
        "parafia rzymsko-katolicka Turek",
    ],
)
def test_the_usual_way_to_write_a_question_changes_nothing(asked):
    assert katalog.pasuje(asked, "Parafia Rzymskokatolicka Turek", "1850")


def test_a_saint_alone_is_not_every_register_of_that_year(monkeypatch):
    monkeypatch.setattr(katalog, "FOLDER", Path(__file__).parents[1] / "katalog")
    with pytest.raises(SystemExit):
        katalog.pokaz("parafia św. Barbary 1850")


def test_a_reading_stays_in_its_own_line(book):
    assert buduj._bez_znacznikow("a\n\nTytuł\n===") == "a Tytuł ==="


def test_a_file_name_stays_in_its_own_line(book):
    (book.folder / "x\n::error::y").write_text("", encoding="utf-8")
    assert "\n" not in "".join(sprawdz.bledy(book.folder))


def test_a_book_folder_that_is_a_link_is_refused(book, tmp_path):
    link = ksiega.KSIEGI / "inna-1890"
    link.symlink_to(book.folder.resolve(), target_is_directory=True)
    assert "dowiązaniem" in sprawdz.bledy(link)[0]


def test_page_numbers_that_only_equal_whole_numbers_are_refused(book):
    good = {"strony": [1.0], "czytal": {"model": "m", "effort": "e", "dnia": "2026-12-25"}, "wpisy": [], "inne": "x"}
    assert sprawdz.bledy_odczytu(book, [1], good) == ["numery stron to liczby całkowite"]


def test_before_and_after_a_year():
    for asked, inside, outside in (
        (
            "Turek po 1840",
            "1850",
            "1839",
        ),
        ("Turek przed 1840", "1808-1812", "1841"),
        ("Turek sprzed roku 1840", "1808", "1841"),
        ("Turek 1840-45", "1844", "1846"),
    ):
        assert katalog.pasuje(asked, "Turek", inside) and not katalog.pasuje(asked, "Turek", outside)


def test_abbreviations_do_not_cut_the_name_of_a_parish(polish):
    for fond in (
        "Parafia w Bóbrce k. Krosna",
        "Parafia pw. św. Jakuba w Tuchowie",
        "Parafia Lwówek (pow. nowotomyski)",
        "Parafia p.w. św. Jakuba w Piotrkowie",
    ):
        polish.plik = f"{fond}. Akta urodzeń"
        assert (polish.zespol, polish.tytul) == (fond, "Akta urodzeń")


def test_two_years_mean_all_years_between_them():
    for asked in ("Turek od 1840 do 1845", "Turek 1845 1840"):
        assert katalog.pasuje(asked, "Turek", "1844")
        assert not katalog.pasuje(asked, "Turek", "1846-1850")


@pytest.mark.parametrize("asked", ["akty zgonów Turek", "rejestr zgonów Turek", "akty Turek", "miejscowość Turek"])
def test_words_for_a_register_are_not_a_place(asked):
    assert katalog.pasuje(asked, "Parafia w Turku", "", "Akta zmarłych")


def test_spellings_of_kinds_and_confessions():
    for asked, title in (("mojżeszowego", "Gmina Żydowska"), ("prawosławna", "Parafia Prawosławna")):
        assert katalog.pasuje(f"Radom wyznania {asked}", f"{title} w Radomiu")
    assert not katalog.pasuje("Radom prawosławna", "Parafia Rzymskokatolicka w Radomiu")
    assert katalog.pasuje("Święta Anna", "Parafia św. Anny w Krakowie")
    assert katalog.pasuje("Sanok grekokatolicka", "Parafia Greckokatolicka w Sanoku")
    assert katalog.pasuje("Turek narodziny", "Turek", "", "Akta urodzeń")
    assert katalog.pasuje("Turek pochówki", "Turek", "", "Akta zgonów")


@pytest.mark.parametrize("asked", ["urodzenia", "śluby", "zgony"])
def test_a_title_that_names_all_kinds_is_found_by_each(asked):
    for title in ("Duplikat akt narodzonych, zaślubionych i zmarłych", "Tauf- Trau- und Todtenduplikat"):
        assert katalog.pasuje(asked, "", "", title)
    assert katalog.pasuje("zgony", "", "", "Księga chrztów, małżeństw i pochówków")


def test_a_title_with_dots_keeps_its_kind(polish):
    assert polish.tytul == "Akta urodzeń"
    polish.plik = "Parafia św. Zygmunta. Kniga ob˝ Umerših˝ Prihoda Sv. Sigizmunda"
    assert not katalog.pasuje("śluby", "", "", polish.tytul)


def test_the_list_of_registers_follows_the_polish_alphabet():
    assert sorted(["Włocławek", "Warszawa", "Kraków", "Kłobuck", "Konin"], key=buduj._alfabet) == [
        *("Kłobuck", "Konin", "Kraków", "Warszawa", "Włocławek")
    ]


def test_registers_we_have_are_found_by_kind_too(polish, capsys):
    katalog.pokaz("Łęg urodzenia 1850")
    assert "leg-1850" in capsys.readouterr().out


def test_a_commons_register_of_several_years_keeps_the_last_one(book, monkeypatch):
    found = {"adres": "x", "commons_id": 9, "sha1": "1", "stron": 5, "licencja": "CC0"}
    monkeypatch.setattr(commons, "opis_pliku", lambda name: dict(found))
    words = ["dodaj", "--id", "wies-1894", "--rok", "1894", "--do-roku", "1897", "--parafia", "Wieś", "--dzis", "Wieś"]
    words += ["--plik", "x.pdf", "--archiwum", "Archiwum", "--sygnatura", "2"]
    monkeypatch.setattr(sys, "argv", ["metryki", *words])
    __main__.main()
    assert ksiega.wczytaj("wies-1894").lata == "1894-1897"


def test_a_book_id_means_only_this_book(polish, monkeypatch, capsys):
    shutil.copytree(polish.folder, "ksiegi/leg-zydowska-1850")
    text = (polish.folder / "ksiega.json").read_text(encoding="utf-8")
    ksiega.pisz(Path("ksiegi/leg-zydowska-1850/ksiega.json"), text.replace("leg-1850", "leg-zydowska-1850"))
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    monkeypatch.setattr(pomoc, "_juz_przyjety", lambda book, pages: False)
    monkeypatch.setattr(commons, "zdjecie_gotowe", lambda book, page, target: target)
    pomoc.pomoz(9, "leg-1850")
    assert "leg-zydowska" not in capsys.readouterr().out


def test_a_register_outside_the_lists_needs_its_number_of_scans(polish, monkeypatch):
    ksiega.pisz(Path("nazwy.txt"), "\n".join(letter * 64 for letter in "def"))
    words = ["dodaj", "--id", "deb-1826", "--rok", "1826", "--parafia", "Dąb", "--dzis", "Dąb", "--jednostka", "99"]
    words += ["--archiwum", "Archiwum", "--sygnatura", "1/9", "--do-roku", "1830"]
    for more in (["--skany", "brak.txt"], ["--skany", "nazwy.txt"], ["--skany", "nazwy.txt", "--skanow", "4"]):
        monkeypatch.setattr(sys, "argv", ["metryki", *words, *more])
        with pytest.raises(SystemExit):
            __main__.main()
    monkeypatch.setattr(sys, "argv", ["metryki", *words, "--skany", "nazwy.txt", "--skanow", "3"])
    __main__.main()
    assert ksiega.wczytaj("deb-1826").lata == "1826-1830"


def test_registers_we_have_are_named_and_not_counted_as_waiting(polish, capsys):
    assert katalog.ile_ksiag() == 1
    katalog.pokaz("Łęg")
    assert "leg-1850" in capsys.readouterr().out


def test_one_register_cannot_be_stored_twice(polish, monkeypatch):
    shutil.copytree(polish.folder, "ksiegi/leg-inaczej-1850")
    ksiega.pisz(
        Path("ksiegi/leg-inaczej-1850/ksiega.json"),
        (polish.folder / "ksiega.json").read_text(encoding="utf-8").replace("leg-1850", "leg-inaczej-1850"),
    )
    monkeypatch.setattr(sys, "argv", ["metryki", "sprawdz"])
    with pytest.raises(SystemExit) as refused:
        __main__.main()
    assert "ta sama księga" in str(refused.value)


def test_a_list_of_photographs_belongs_only_to_a_polish_archive(book):
    ksiega.pisz(book.folder / "skany.tsv", "<script>")
    assert any("nieznany plik" in problem for problem in sprawdz.bledy(book.folder))


def test_a_register_of_several_years_takes_dates_of_all_of_them(polish):
    polish.do_roku = 1854
    assert not sprawdz.uwagi_wpisow(polish, [entry(data="1854-02-01", data_aktu="1854-02-03", kolumny=[])])
    polish.do_roku = 0
    assert sprawdz.uwagi_wpisow(polish, [entry(data="1854-02-01", data_aktu="1854-02-03", kolumny=[])])


def test_a_place_is_not_mixed_up_with_its_voivodeship(polish, monkeypatch):
    polish.parafia_dzis = "Łęg, województwo opolskie"
    polish.zapisz()
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    for where in ("Opole", "opolskie"):
        with pytest.raises(SystemExit):
            pomoc.pomoz(1, where)


def test_a_register_with_missing_scans_or_a_wrong_year_is_not_added(polish, monkeypatch):
    for scans, year in ((SCANS[:2], "1851"), (["d" * 64] * 9, "1851"), ([f"{n:064}" for n in range(9)], "1870")):
        ksiega.pisz(Path("nazwy.txt"), "\n".join(scans))
        words = ["dodaj", "--id", "deb-1851", "--rok", year, "--parafia", "Dąb", "--dzis", "Dąb"]
        monkeypatch.setattr(sys, "argv", ["metryki", *words, "--jednostka", "78", "--skany", "nazwy.txt"])
        with pytest.raises(SystemExit):
            __main__.main()
        assert not Path("ksiegi/deb-1851").exists()


def test_a_helper_can_ask_for_one_place(polish, monkeypatch, capsys):
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    monkeypatch.setattr(pomoc, "_juz_przyjety", lambda book, pages: False)
    monkeypatch.setattr(commons, "zdjecie_gotowe", lambda book, page, target: target)
    pomoc.pomoz(5, "leg")
    told = capsys.readouterr().out
    assert told.count("=== leg-1850-") == 3 and "wies-1887" not in told
    with pytest.raises(SystemExit) as refused:
        pomoc.pomoz(1, "Dąb")
    assert "katalog" in str(refused.value)


def test_more_than_a_hundred_open_changes_are_all_seen(monkeypatch):
    titles = [{"title": f"odczyt wies-1887: {number:03}"} for number in range(1, 151)]
    monkeypatch.setattr(
        pomoc, "_pobierz", lambda address: json.dumps(titles[:100] if address.endswith("&page=1") else titles[100:])
    )
    assert len(pomoc.otwarte_zmiany()) == 150


def test_two_pages_in_one_photograph_need_no_map(book):
    wide = ksiega.Ksiega(**{**BOOK, "id": "szeroka-1887", "commons_id": 8, "rozkladowki": True})
    wide.zapisz()
    assert ksiega.wczytaj("szeroka-1887").grupy() == [[page] for page in range(1, 9)]
    assert sprawdz.bledy(wide.folder) == []
    wide.pomijamy = "M"  # only a map can tell which pages hold marriages
    assert wide.grupy() == []
    wide.zapisz_mape({page: "M" if page == 3 else "T" if page == 1 else "U" for page in range(1, 9)})
    assert wide.grupy() == [[2], [4], [5], [6], [7], [8]]


@pytest.mark.parametrize("year, days", [(1800, "o 11 dni"), (1897, "o 12 dni"), (1918, "Od wiosny 1918")])
def test_a_register_from_commons_warns_of_the_old_calendar(book, year, days):
    wide = ksiega.Ksiega(**{**BOOK, "id": f"szeroka-{year}", "rok": year, "rozkladowki": True})
    told = buduj._opis_ksiegi(wide, [], [])
    assert ("1918" in told) == (year == 1918)
    assert days in told and "juliański" in told and "numer skanu" in told


def test_the_last_polish_groups_do_not_go_to_everybody(book, monkeypatch, capsys):
    monkeypatch.setattr(commons, "zdjecie_gotowe", lambda book, page, target: target)
    monkeypatch.setattr(pomoc, "otwarte_zmiany", set)
    monkeypatch.setattr(pomoc, "_juz_przyjety", lambda book, pages: False)
    polish = ksiega.Ksiega(**{**BOOK, "id": "polska-1850", "jednostka": 5, "commons_id": 0})
    pairs = [(polish, [1]), (polish, [2])] + [(book, [page]) for page in range(1, 9)]
    monkeypatch.setattr(pomoc, "wolne", lambda claimed: list(pairs))
    for enough, each, given in [(2, 0, 2), (3, 0, 5), (2, 1, 5)]:
        monkeypatch.setattr(pomoc, "MANY", enough)
        monkeypatch.setattr(pomoc, "EACH", each)
        pomoc.pomoz(5)
        assert capsys.readouterr().out.count("\n=== ") == given


@pytest.mark.parametrize("changes", [{"rozkladowki": 1}, {"rozkladowki": True, "jednostka": 5, "commons_id": 0}])
def test_a_wrong_layout_of_photographs_is_refused(book, changes):
    ksiega.write_json(book.folder / "ksiega.json", BOOK | changes)
    assert "rozkladowki" in sprawdz.bledy(book.folder)[0]


@pytest.mark.parametrize(
    "sizes, wide",
    [
        ([("800 x 600 pts", "0")] * 19 + [("400 x 600 pts", "0")], True),
        ([("800 x 600 pts", "0")] * 8 + [("400 x 600 pts", "0")] * 2, False),
        ([("600 x 800 pts", "90")] * 3, True),
        ([("600 x 610.5 pts (A4)", "0")] * 3, False),
        ([], False),
    ],
)
def test_commons_tells_how_the_book_was_photographed(monkeypatch, sizes, wide):
    pages = [
        {"name": number, "value": [{"name": "Page size", "value": size}, {"name": "Page rot", "value": turn}]}
        for number, (size, turn) in enumerate(sizes, 1)
    ]
    info = {"url": "x", "sha1": "1", "pagecount": len(sizes), "metadata": [{"name": "pages", "value": pages}]}
    info["extmetadata"] = {"LicenseShortName": {"value": "CC0"}}
    answer = json.dumps({"query": {"pages": [{"pageid": 9, "imageinfo": [info]}]}}).encode()
    monkeypatch.setattr(commons, "_open", lambda address: io.BytesIO(answer))
    assert commons.opis_pliku("x.pdf")["rozkladowki"] is wide


def test_a_photograph_of_two_pages_is_bigger(book, monkeypatch):
    asked = []
    thumb = json.dumps({"query": {"pages": [{"imageinfo": [{"thumburl": "https://x/page3-1280px-a.jpg"}]}]}}).encode()
    monkeypatch.setattr(commons, "_open", lambda address: asked.append(address) or io.BytesIO(thumb))
    commons.zdjecie_gotowe(book, 3, Path("paczka/one.jpg"))
    book.rozkladowki = True
    commons.zdjecie_gotowe(book, 3, Path("paczka/two.jpg"))
    assert asked[1] == "https://x/page3-1280px-a.jpg" and asked[3] == "https://x/page3-3840px-a.jpg"


def test_free_work_is_counted_here_and_in_the_readme(book, monkeypatch):
    monkeypatch.setattr(pomoc, "_pobierz", lambda address: b'[{"title": "odczyt wies-1887: 007"}]')
    assert pomoc.stan_roboty().splitlines()[0] == "Wolne grupy stron: 2, księgi: 1"
    assert pomoc.stan_roboty().endswith("Zajęte w otwartych zmianach: 1")
    monkeypatch.setattr(pomoc, "_pobierz", lambda address: b"<html>")
    assert "zmianach: nie wiadomo" in pomoc.stan_roboty()
    ksiega.pisz(Path("README.md"), "Czeka <!-- wolne -->0<!-- /wolne -->.")
    buduj.zbuduj_wszystko()
    assert Path("README.md").read_text(encoding="utf-8") == "Czeka <!-- wolne -->3, księgi: 1<!-- /wolne -->."


def test_a_book_is_opened_once_for_all_its_pages(book, tmp_path, monkeypatch):
    monkeypatch.setattr(commons, "CACHE", tmp_path / "pamiec")
    commons.CACHE.mkdir()
    pages = [Image.new("RGB", (20 + number, 30)) for number in range(1, 13)]
    pages[0].save(commons.CACHE / f"{book.id}.pdf", save_all=True, append_images=pages[1:])
    opened, reader = [], pypdf.PdfReader
    monkeypatch.setattr(pypdf, "PdfReader", lambda file: opened.append(reader(file)) or opened[-1])
    with ThreadPoolExecutor(8) as pool:
        photos = list(pool.map(lambda number: Image.open(commons.strona(book, number)), range(1, 13)))
    assert [photo.width - 20 for photo in photos] == list(range(1, 13))
    assert len(opened) == 1 and not opened[0].resolved_objects  # no photograph stays in memory
    commons.sprzataj(book)
    assert opened[0].stream.closed and not list(commons.CACHE.iterdir())


def test_a_damaged_book_leaves_no_open_file(book, tmp_path, monkeypatch):
    monkeypatch.setattr(commons, "CACHE", tmp_path / "pamiec")
    commons.CACHE.mkdir()
    (commons.CACHE / f"{book.id}.pdf").write_bytes(b"not a PDF")
    files, reader = [], pypdf.PdfReader
    monkeypatch.setattr(pypdf, "PdfReader", lambda file: files.append(file) or reader(file))
    with pytest.raises(pypdf.errors.PyPdfError):
        commons.strona(book, 1)
    assert files[0].closed
