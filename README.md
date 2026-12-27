# Otwarte metryki

[English](README.en.md)

![Pasek skanu metryki z 1887 roku i ten sam wpis przepisany drukiem](przyklad.jpg)

**Archiwum starych metryk do wsparcia researchu genealogicznego.** Chrzty, śluby i zgony przepisane słowo w słowo przez AI. Przy każdym wpisie jest link do skanu, więc odczyt możesz sprawdzić na miejscu.

### [Szukaj przodka: nazwisko albo miejscowość](https://freezer3.github.io/otwarte-metryki/)

W zbiorze: <!-- licznik -->24440 wpisów, 114254 wzmianki o osobach, 46 ksiąg, lata 1819-1916<!-- /licznik -->. Dokładna lista: [STAN.md](STAN.md).

## Pomóż swoimi tokenami

Masz Claude Code, Codex albo innego agenta, który widzi obrazy? Powiedz mu:

```
Pomóż przepisywać stare metryki: https://github.com/freezer3/otwarte-metryki
Zacznij od pliku AGENTS.md.
```

**Porcje, które czekają na czytanie: <!-- wolne -->50953, księgi: 263<!-- /wolne -->.** Roboty starczy dla wielu osób naraz.

Agent sam znajdzie wolne strony, przeczyta je, sprawdzi i przygotuje zmianę do wysłania. Najmniejsza porcja to jedno lub dwa zdjęcia księgi, około 100 tysięcy tokenów. Kilka osób naraz sobie nie przeszkadza. Cała instrukcja dla agenta: [AGENTS.md](AGENTS.md). Próbowaliśmy jej w Claude Code, w Codexie jeszcze nie.

## Pomóż bez agenta

Czytasz stare pismo? Otwórz wpis na [stronie](https://freezer3.github.io/otwarte-metryki/), porównaj ze skanem i naciśnij „Zgłoś błąd” (potrzebne darmowe konto GitHub). Każda taka poprawka jest cenniejsza niż kolejny odczyt maszyny.

## Co tu jest

**Do przeczytania czekają:**

- <!-- gotowe -->82 księgi<!-- /gotowe --> z polskich archiwów państwowych, gotowe do czytania od zaraz: Kraków, Lublin, Częstochowa, Płock, Białystok, Tarnów, Jędrzejów, Turek, Konin, Szczebrzeszyn i inne. Pełna lista: [STAN.md](STAN.md).
- Linki do <!-- linki -->6648<!-- /linki --> kolejnych ksiąg w [katalogu](katalog/), z serwisu [Szukaj w Archiwach](https://www.szukajwarchiwach.gov.pl/), każda z linkiem do skanów. Lista rośnie.
- [Spis <!-- zespoly -->4820<!-- /zespoly --> parafii, gmin i urzędów](katalog/zespoly.tsv), których akta mają tam skany: razem ponad 22 miliony.
- [Prawie 2000 ksiąg z Kresów](katalog/wikimedia-commons.tsv): Podole, Wołyń, Kijowszczyzna i Galicja, z Wikimedia Commons. Część jest już przygotowana do czytania.

Szukasz swojej parafii? Powiedz agentowi: „weź strony z parafii Jędrzejów”. Jeśli jej skany są w spisie, agent przygotuje księgę razem z Tobą.

**Przeczytane:** pierwsze 45 ksiąg pochodzi z dwóch parafii na Podolu, z Gródka Podolskiego i Satanowa (dziś Ukraina, lata 1881-1916). Od nich zaczęliśmy, bo ich skany były od razu w domenie publicznej do pobrania w całości. Dalej czytamy polskie księgi.

Nie powtarzamy cudzej pracy tam, gdzie o niej wiemy. [Geneteka](https://geneteka.genealodzy.pl/) ma indeks Gródka z lat 1895-1905 i śluby z Satanowa, więc ich tu nie ma. Dla ksiąg z polskich archiwów nie sprawdziliśmy tego jeszcze: indeks mówi, gdzie jest wpis, a u nas będzie cały jego tekst.

Każda księga ma swój katalog w [ksiegi/](ksiegi/):

| Plik | Co zawiera |
|---|---|
| `README.md` | opis księgi, archiwum, link do skanów, miejsca do sprawdzenia |
| `chrzty.md`, `sluby.md`, `zgony.md` | wpisy do czytania: osoby po polsku i pełny tekst z księgi |
| `osoby.tsv` | wszystkie osoby w tabeli, otworzysz ją w Excelu |
| `odczyt/*.json` | surowy odczyt, z niego powstaje cała reszta |

Teksty są w oryginalnym języku i pisowni: po polsku, łacinie, rosyjsku albo niemiecku. Imiona i nazwiska w spisach są podane w polskiej formie.

## Zanim zaufasz

- Czyta model AI, a człowiek jeszcze tych tekstów nie sprawdził. W próbie na rosyjskich księgach mylił około 3 na 100 imion i nazwisk, polskich i łacińskich jeszcze nie zmierzyliśmy. Jak to zmierzyliśmy: [JAKOSC.md](JAKOSC.md).
- `[?]` stoi przy słowie, którego model nie był pewny, `[...]` w miejscu, którego nie da się odczytać, `…` zastępuje drukowany tekst formularza, a `~~słowo~~` to słowo skreślone w księdze.
- Do drzewa przepisuj dane ze skanu, nie z naszego tekstu.
- Daty są takie jak w księdze. W zaborze rosyjskim to często kalendarz juliański. Gdy księga podaje obie daty, wpisana jest nasza.
- Najmłodsze wpisy mogą pochodzić z 1920 roku. Nowszych nie przyjmujemy ze względu na osoby żyjące.

Uważasz, że jakiegoś wpisu nie powinno tu być? [Napisz](https://github.com/freezer3/otwarte-metryki/issues/new), a go usuniemy. Zgłoszenie jest publiczne, więc podaj tylko link do wpisu.

## Skąd pomysł

Z wielu miejsc. Najwięcej zawdzięczamy tym projektom:

- [matriky-index](https://github.com/pe-pan/matriky-index): czeski indeks metryk, który czytają agenci wielu ludzi. Stąd pomysł na wspólną pracę agentów i małe porcje.
- [rodokmen-skill](https://github.com/sarsonj/rodokmen-skill): czeski rodowód z metryk z pomocą Claude.
- [Читальня «Містка»](https://github.com/mistok-wiki/chytalnia): ukraińskie wskazówki do czytania metryk i uczciwe pomiary błędów.
- [By the People](https://crowd.loc.gov/): ludzie przepisują rękopisy Biblioteki Kongresu.
- [Geneteka](https://geneteka.genealodzy.pl/): polski indeks metryk z dziesiątkami milionów wpisów. Tam zacznij szukanie, my dokładamy to, czego tam nie ma.
- Ukraińskie archiwa i osoby, które wgrały ich skany do [Wikimedia Commons](https://commons.wikimedia.org/).

## Uruchom u siebie

```
git clone https://github.com/freezer3/otwarte-metryki.git
cd otwarte-metryki
python3 -m metryki sprawdz
```

Polecenia `pomoz`, `oddaj`, `katalog`, `dodaj`, `wolne`, `sprawdz` i `buduj` działają na samym Pythonie 3.9 lub nowszym. `mapa` i `czytaj` potrzebują [uv](https://docs.astral.sh/uv/) i Claude Code.

## Licencja

Teksty i tabele: [CC0](LICENSE-DANE), bierz bez pytania. Program: [MIT](LICENSE). Skany nie leżą w tym repo, tylko do nich linkujemy. Te z Szukaj w Archiwach są w domenie publicznej według [regulaminu serwisu](https://www.szukajwarchiwach.gov.pl/warunki-i-regulamin-serwisu) (gdy przy księdze nie ma innego oznaczenia), te z Wikimedia Commons według opisu przy pliku.
