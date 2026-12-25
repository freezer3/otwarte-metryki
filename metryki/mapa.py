"""First pass: what is on each page. A cheap model looks at small pictures, twelve at a time."""

from __future__ import annotations

import subprocess
from concurrent.futures import CancelledError, ThreadPoolExecutor, as_completed

from metryki import commons
from metryki.ksiega import PAGE_KINDS, Ksiega
from metryki.model import BadAnswer, LimitReached, zapytaj

MODEL, EFFORT, BATCH = "claude-sonnet-5-6", "low", 12
INSTRUCTION = """You sort photographs of pages of a Russian Empire Catholic parish register. A page number is given
before each picture. Many baptism pages are photographed one side at a time.
For every page give one code:
UL left baptism page: narrow columns with entry number, male/female count, days of birth and baptism, then one wide text
UP right baptism page: wide columns on parents and on godparents, no entry numbers at the left edge
U  baptism page where the whole entry, numbers and parents, stands on one page
M  marriage page (о бракосочетавшихся): two or three big entries with much printed text inside
Z  death page (о умершихъ): entry number, day, columns when and where died, who died, where buried
K  page without entries: a closing note with signatures and stamps, an inspection, an index of names
T  cover or title page
P  empty page or an empty printed table
A page with at least one entry gets the code of the entry, also when a closing note stands below it.
Return ONLY JSON: {"strony":{"12":"UL","13":"UP"}}"""


def zrob_mape(book: Ksiega, workers: int = 8) -> dict[int, str]:
    kinds = book.mapa()
    missing = [page for page in range(1, book.stron + 1) if page not in kinds]
    batches = [missing[start : start + BATCH] for start in range(0, len(missing), BATCH)]

    def sort(pages: list[int]) -> dict[int, str]:
        pictures = [(page, commons.miniatura(book, page)) for page in pages]
        for _ in range(3):
            try:
                answer = zapytaj(INSTRUCTION, pictures, MODEL, EFFORT).tresc["strony"]
                found = {int(page): kind for page, kind in answer.items() if kind in PAGE_KINDS}
            except (BadAnswer, KeyError, ValueError, TypeError, AttributeError, subprocess.TimeoutExpired):
                continue
            if set(found) == set(pages):
                return found
        raise BadAnswer(f"no map for pages {pages}")

    commons.pobierz(book)
    problem = None
    with ThreadPoolExecutor(workers) as pool:
        running = [pool.submit(sort, pages) for pages in batches]
        for future in as_completed(running):
            try:
                kinds |= future.result()
                book.zapisz_mape(kinds)
            except CancelledError:
                continue
            except LimitReached as error:
                problem = error
                pool.shutdown(wait=False, cancel_futures=True)
            except Exception as error:  # one bad page never costs the others
                problem = problem or BadAnswer(f"{type(error).__name__} {error}")
    if problem:
        raise problem
    return kinds
