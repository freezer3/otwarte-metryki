"""Opens the page in headless Chrome over a small made-up collection and asks it one question."""

import functools
import http.server
import json
import os
import queue
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

from metryki import buduj

STRONA = Path(__file__).resolve().parent.parent / "strona"
UZYJ = Path(__file__).with_name("uzyj_strony.js")
MAC = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CHROME = shutil.which("google-chrome") or (MAC if Path(MAC).exists() else None)

OSOBY = [["dziecko", "Wincenty", "Słobodzian", "", ""], ["ojciec", "Kasper", "Słobodzian", "", ""]]
KSIEGA = {
    "id": "wies-1887",
    "parafia": "Wieś, rzymskokatolicka",
    "sygnatura": "1/2/3",
    "archiwum": "Archiwum",
    "lata": "1887",
    "rok": 1887,
    "wpisow": 1,
    "osob": 2,
    "gotowe": 1,
    "grup": 1,
    "pomijamy": "",
    "commons": 1,
    "plik": "a.pdf",
}
WPIS = {
    "klucz": "u133-1",
    "typ": "U",
    "nr": "1",
    "miejsce": "Wieś",
    "data": "1887-03-25",
    "data_aktu": "1887-03-29",
    "osoby": OSOBY,
    "uwagi": "",
    "tekst": ["Tekst aktu"],
    "str": [133],
}
PLIK = f"/dane/wies-1887/{133 // buduj.STRON_W_PLIKU}.json"
DANE = {
    "/dane/ksiegi.json": [KSIEGA],
    "/dane/wpisy.json": [[0, "u133-1", "1887-03-25", "1887-03-29", "Wieś", "", OSOBY]],
    PLIK: [WPIS],
}


class Serwer(http.server.SimpleHTTPRequestHandler):
    """Some files answer with an error at first, so the page has to recover from a failed try."""

    def __init__(self, *args, wynik, odmowy, **kwargs):
        self.wynik, self.odmowy = wynik, odmowy
        super().__init__(*args, directory=str(STRONA), **kwargs)

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path == "/":
            page = (STRONA / "index.html").read_text(encoding="utf-8")
            script = f"<script>{UZYJ.read_text(encoding='utf-8')}</script>"
            return self.odpowiedz("text/html", page.replace("<head>", f"<head>{script}", 1))
        if self.odmowy.get(path):
            status = self.odmowy[path].pop(0)
            return self.send_error(status) if status != 200 else self.odpowiedz("application/json", "[]")
        if path in DANE:
            return self.odpowiedz("application/json", json.dumps(DANE[path]))
        return super().do_GET()

    def do_POST(self):
        self.wynik.put(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.odpowiedz("text/plain", "")

    def odpowiedz(self, content_type, text):
        body = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=600")  # as on GitHub Pages
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        pass


@pytest.fixture(scope="module")
def uzyta(tmp_path_factory):
    if not CHROME:
        assert not os.environ.get("CI"), "the CI runner has no Google Chrome"
        pytest.skip("needs Google Chrome")
    wynik = queue.Queue()
    serwer = functools.partial(Serwer, wynik=wynik, odmowy={PLIK: [503, 404, 200], "/dane/wpisy.json": [503, 503]})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), serwer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log = tmp_path_factory.mktemp("log") / "chrome.txt"
    chrome = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--no-first-run",
            "--mute-audio",
            "--use-mock-keychain",
            f"--user-data-dir={tmp_path_factory.mktemp('chrome')}",
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
            f"http://127.0.0.1:{server.server_port}/",
        ],
        stdout=subprocess.DEVNULL,
        stderr=log.open("w"),
    )
    try:
        seen = wynik.get(timeout=60)
    except queue.Empty:
        pytest.fail(f"the page did not finish in 60 s, Chrome said: {log.read_text(errors='replace')[-600:]}")
    finally:
        chrome.terminate()
        chrome.wait(timeout=20)
        server.shutdown()
    assert seen["bledy"] == []
    return seen


def test_the_address_keeps_the_question(uzyta):
    assert uzyta["adres"] == "?q=S%C5%82obodzian&typ=u&od=1880&do=1890"
    assert uzyta["adres_po_wpisie"] == uzyta["adres"]
    assert uzyta["po_odswiezeniu"] == {
        "pytanie": ["Słobodzian", "u", "1880", "1890"],
        "wynikow": 1,
        "parafia": True,
        "ksiag": 1,
    }


def test_the_totals_do_not_wait_for_the_search_data(uzyta):
    totals = "W zbiorze: 1 wpis i 2 wzmianki o osobach, 1 księga."
    assert uzyta["bez_wyszukiwarki"] == [totals, 1, totals]  # also after the search data failed with nobody waiting
    assert uzyta["blad_wyszukiwarki"] == "Nie udało się wczytać zbioru. Zapytaj jeszcze raz albo odśwież stronę."
    assert uzyta["stare_ksiegi"] == "W zbiorze: 1 wpis, 1 księga."


def test_a_question_waits_for_the_search_data(uzyta):
    waiting = "Wczytuję zbiór…"
    failed = "Nie udało się wczytać wpisu. Odśwież stronę."
    assert uzyta["czekanie"] == {"pytanie": waiting, "link": failed, "wstecz": waiting}
    assert uzyta["odpowiedzi"] == ["Znaleziono 1 wpis."]


def test_an_entry_that_failed_to_load_opens_the_second_time(uzyta):
    failed = ["Nie udało się wczytać wpisu. Zamknij i otwórz ponownie albo odśwież stronę."]
    assert uzyta["po_bledzie"] == [failed, failed]  # no file, then a file without the entry
    (entry,) = uzyta["po_ponowieniu"]  # nothing left of the failed try
    assert "Tekst aktu" in entry


def test_a_link_shows_its_entry_without_the_search_data(uzyta):
    summary = "Wincenty Słobodzianchrzest, ur. 25.03.1887 · Wieś · Wieś, rzymskokatolicka"
    assert uzyta["link"] == {"wpis": summary, "wyszukiwarka": False, "zly_klucz": ["Nie ma takiego wpisu.", 0, False]}
    assert uzyta["spozniony_wpis"] == ["Znaleziono 1 wpis.", 1]
    assert uzyta["po_linku"] == ["Znaleziono 1 wpis.", "?q=S%C5%82obodzian"]


def test_preparing_the_search_lets_a_visible_page_answer(uzyta):
    # one entry: a turn before it, and after it only when it took long
    assert uzyta["tury"] == {"szybka": 1, "ukryta": 1, "widoczna": 2}
