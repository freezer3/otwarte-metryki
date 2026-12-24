# Otwarte metryki

[English](README.en.md)

![Pasek skanu metryki z 1887 roku i ten sam wpis przepisany drukiem](przyklad.jpg)

Stare metryki (chrzty, śluby, zgony) przepisane słowo w słowo przez AI. Przy każdym wpisie jest link do skanu, więc odczyt możesz sprawdzić na miejscu.

### [Szukaj przodka: nazwisko albo miejscowość](https://freezer3.github.io/otwarte-metryki/)

W zbiorze: <!-- licznik -->584 wpisów, 2832 osób, 1 ksiąg z lat 1887-1887<!-- /licznik -->. Dokładna lista: [STAN.md](STAN.md).

## Pomóż swoimi tokenami

Masz Claude Code, Codex albo innego agenta, który widzi obrazy? Powiedz mu:

```
trzymaj link https://github.com/freezer3/otwarte-metryki i pomóż tam moimi tokenami
```

Agent sam znajdzie wolne strony, przeczyta je, sprawdzi i przygotuje zmianę do wysłania. Najmniejsza porcja to jedna lub dwie strony księgi, około 50 tysięcy tokenów. Kilka osób naraz sobie nie przeszkadza. Cała instrukcja dla agenta: [AGENTS.md](AGENTS.md).

## Pomóż bez agenta

Czytasz stare pismo? Otwórz wpis na [stronie](https://freezer3.github.io/otwarte-metryki/), porównaj ze skanem i naciśnij „Zgłoś błąd”. Każda taka poprawka jest cenniejsza niż kolejny odczyt maszyny.

## Co tu jest

Zaczynamy od jednego dużego zbioru: ksiąg rzymskokatolickiej parafii Gródek Podolski (dziś Городок, obwód chmielnicki, Ukraina) z lat 1881-1915. Skany z Archiwum Państwowego Obwodu Chmielnickiego leżą w Wikimedia Commons w domenie publicznej. Pełnego odczytu tych ksiąg nigdzie nie znaleźliśmy. W kolejce czeka [ponad 2000 ksiąg](katalog.tsv) z Podola, Wołynia i Kijowszczyzny, też z otwartych skanów.

Każda księga ma swój katalog w [ksiegi/](ksiegi/):

| Plik | Co zawiera |
|---|---|
| `README.md` | opis księgi, archiwum, link do skanów, miejsca do sprawdzenia |
| `chrzty.md`, `sluby.md`, `zgony.md` | wpisy do czytania: osoby po polsku i pełny tekst z księgi |
| `osoby.tsv` | wszystkie osoby w tabeli, otworzysz ją w Excelu |
| `odczyt/*.json` | surowy odczyt, z niego powstaje cała reszta |

Teksty są w oryginalnym języku i pisowni, tu po rosyjsku. Imiona i nazwiska w spisach są podane w polskiej formie.

## Zanim zaufasz

- Czyta model AI, a człowiek jeszcze tych tekstów nie sprawdził. W naszej próbie mylił około 3 na 100 imion i nazwisk. Jak to zmierzyliśmy: [JAKOSC.md](JAKOSC.md).
- `[?]` stoi przy słowie, którego model nie był pewny, a `[...]` w miejscu, którego nie da się odczytać.
- Do drzewa przepisuj dane ze skanu, nie z naszego tekstu.
- Daty są takie jak w księdze. W zaborze rosyjskim to kalendarz juliański.
- Nie ma tu osób, które mogą żyć: chrzty najpóźniej z 1925 roku, śluby i zgony z 1945.

Księga opisuje kogoś, kto Twoim zdaniem nie powinien tu być? [Napisz](https://github.com/freezer3/otwarte-metryki/issues/new), usuniemy wpis.

## Skąd pomysł

Z wielu miejsc. Najwięcej zawdzięczamy tym projektom:

- [matriky-index](https://github.com/pe-pan/matriky-index): czeski indeks metryk, który czytają agenci wielu ludzi. Stąd pomysł na wspólną pracę agentów i małe porcje.
- [rodokmen-skill](https://github.com/sarsonj/rodokmen-skill): czeski rodowód z metryk z pomocą Claude.
- [Читальня «Містка»](https://github.com/mistok-wiki/chytalnia): ukraińskie wskazówki do czytania metryk i uczciwe pomiary błędów.
- [By the People](https://crowd.loc.gov/): ludzie przepisują rękopisy Biblioteki Kongresu.
- [Geneteka](https://geneteka.genealodzy.pl/): największy polski indeks metryk. Tam zacznij szukanie. My dokładamy pełne teksty, nie drugi indeks.
- Ukraińskie archiwa i osoby, które wgrały ich skany do [Wikimedia Commons](https://commons.wikimedia.org/).

## Uruchom u siebie

```
git clone https://github.com/freezer3/otwarte-metryki.git
cd otwarte-metryki
python3 -m metryki sprawdz
```

Polecenia: `pomoz`, `oddaj`, `sprawdz`, `buduj` działają na samym Pythonie 3.9 lub nowszym. `dodaj`, `mapa` i `czytaj` potrzebują [uv](https://docs.astral.sh/uv/), a dwa ostatnie też Claude Code.

## Licencja

Teksty i tabele: [CC0](LICENSE-DANE), bierz bez pytania. Program: [MIT](LICENSE). Skany: domena publiczna według opisu przy każdym pliku w Wikimedia Commons.
