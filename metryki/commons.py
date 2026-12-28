"""Pages from Wikimedia Commons and Polish state archives. Pillow and pypdf load only for whole books."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from metryki.ksiega import Ksiega

CACHE = Path(os.environ.get("METRYKI_PAMIEC", ".pamiec"))
CLIENT = {"User-Agent": "OtwarteMetryki/0.1 (https://github.com/freezer3/otwarte-metryki)"}
READING_WIDTH = 1350
READY_WIDTH = 1280  # Commons keeps ready pictures only in a few widths
READY_WIDTH_TWO = 3840  # two pages in one photograph: at 1920 each would be smaller than READING_WIDTH
ARCHIVE_PHOTOS = "https://photos.szukajwarchiwach.gov.pl/"
API = "https://commons.wikimedia.org/w/api.php?"


def _open(url: str):
    for _ in range(8):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=CLIENT), timeout=120)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 502, 503, 504):
                raise
            time.sleep(int(error.headers.get("Retry-After") or 30) + 1)
    raise TimeoutError(url)


def _dwie_strony(metadata: list[dict]) -> bool:
    """True when nearly every photograph is wider than high: two facing pages of the book in one picture."""
    pages = next((item["value"] for item in metadata if item["name"] == "pages"), [])
    wide = 0
    for page in pages:
        details = {item["name"]: item["value"] for item in page["value"]}
        width, height = map(float, re.findall(r"[\d.]+", details["Page size"])[:2])
        if int(float(details.get("Page rot", 0))) % 180:
            width, height = height, width
        wide += width > height * 1.1
    return wide > 0.9 * len(pages)


def opis_pliku(title: str) -> dict:
    """Number, address, checksum, page count, licence and layout of one file."""
    query = {
        "action": "query",
        "titles": f"File:{title}",
        "prop": "imageinfo",
        "iiprop": "size|url|sha1|extmetadata|metadata",
        "iiextmetadatafilter": "LicenseShortName",
        "format": "json",
        "formatversion": "2",
    }
    with _open(API + urllib.parse.urlencode(query)) as answer:
        page = json.load(answer)["query"]["pages"][0]
    if "imageinfo" not in page:
        raise FileNotFoundError(title)
    info = page["imageinfo"][0]
    return {
        "commons_id": page["pageid"],
        "adres": info["url"],
        "sha1": info["sha1"],
        "stron": info.get("pagecount", 1),
        "licencja": info["extmetadata"]["LicenseShortName"]["value"],
        "rozkladowki": _dwie_strony(info.get("metadata") or []),
    }


def _zdjecie_z_archiwum(book: Ksiega, number: int, target: Path) -> Path:
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with _open(f"{ARCHIVE_PHOTOS}{book.skany()[number - 1]}_max") as answer:
            photo = answer.read()
        if not photo.startswith(b"\xff\xd8"):
            raise OSError(f"{book.id}, page {number}: the archive sent something that is not a JPEG photograph")
        target.write_bytes(photo)
    return target


def pobierz(book: Ksiega) -> Path:
    path = CACHE / f"{book.id}.pdf"
    if not path.exists() and not book.jednostka:
        CACHE.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        checksum = hashlib.sha1()
        with _open(opis_pliku(book.plik)["adres"]) as answer, part.open("wb") as target:
            while block := answer.read(1 << 20):
                checksum.update(block)
                target.write(block)
        if checksum.hexdigest() != book.sha1:
            raise OSError(f"{book.plik}: pobrany plik ma inną sumę kontrolną niż w ksiega.json")
        part.replace(path)
    return path


_PDF = threading.Lock()  # pypdf reads one file from one place at a time
_otwarte: dict = {}  # at most one PDF, opened once for all its pages: it has hundreds of megabytes


def _otwarty(path: Path):
    from pypdf import PdfReader

    if path not in _otwarte:
        _zamknij()
        file = path.open("rb")
        try:
            _otwarte[path] = PdfReader(file)
        except BaseException:
            file.close()  # a damaged PDF fails again for every page, and open files have a limit
            raise
    return _otwarte[path]


def _zamknij() -> None:
    while _otwarte:
        _otwarte.popitem()[1].stream.close()


def strona(book: Ksiega, number: int) -> Path:
    """The photograph of one page as JPEG at its own resolution."""
    path = CACHE / book.id / f"{number:03}.jpg"
    if book.jednostka:
        return _zdjecie_z_archiwum(book, number, path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with _PDF:
            pdf = _otwarty(pobierz(book))
            photo = max(pdf.pages[number - 1].images, key=lambda image: len(image.data))
            pdf.resolved_objects.clear()  # it would keep every photograph in memory
        if photo.image.format == "JPEG":
            path.write_bytes(photo.data)
        else:
            photo.image.convert("RGB").save(path, quality=88)
    return path


def zdjecie_gotowe(book: Ksiega, number: int, target: Path) -> Path:
    """One page enlarged by Commons itself. For a helper who reads a few pages and needs no whole book."""
    if book.jednostka:
        return _zdjecie_z_archiwum(book, number, target)
    if not target.exists():
        width = READY_WIDTH_TWO if book.rozkladowki else READY_WIDTH
        query = {"action": "query", "pageids": book.commons_id, "prop": "imageinfo", "iiprop": "url"}
        query |= {"iiurlwidth": width, "iiurlparam": f"page{number}-{width}px"}
        query |= {"format": "json", "formatversion": "2"}
        with _open(API + urllib.parse.urlencode(query)) as answer:
            address = json.load(answer)["query"]["pages"][0]["imageinfo"][0]["thumburl"]
        # for a photograph slightly narrower than asked, the API names a much smaller ready one
        address = re.sub(r"/page(\d+)-\d+px-", rf"/page\1-{width}px-", address)
        target.parent.mkdir(parents=True, exist_ok=True)
        with _open(address) as answer:
            target.write_bytes(answer.read())
    return target


def powiekszona(book: Ksiega, number: int) -> Path:
    """The page at reading width. Enlarging small photographs cut wrong names from 10% to 3% in our test (JAKOSC.md)."""
    path = CACHE / book.id / f"{number:03}d.jpg"
    if not path.exists():
        from PIL import Image

        with Image.open(strona(book, number)) as image:
            width = READING_WIDTH * 2 if book.rozkladowki else READING_WIDTH
            if image.width >= width and book.dwie_strony:
                return strona(book, number)
            height = round(image.height * width / image.width)
            image.resize((width, height), Image.Resampling.LANCZOS).save(path, quality=90)
    return path


def miniatura(book: Ksiega, number: int, height: int = 560) -> Path:
    path = CACHE / book.id / f"{number:03}m.jpg"
    if not path.exists():
        from PIL import Image

        with Image.open(strona(book, number)) as image:
            image.thumbnail((height, height))
            image.save(path, quality=80)
    return path


def sprzataj(book: Ksiega) -> None:
    with _PDF:
        _zamknij()  # Windows does not delete an open file
    (CACHE / f"{book.id}.pdf").unlink(missing_ok=True)
    shutil.rmtree(CACHE / book.id, ignore_errors=True)
