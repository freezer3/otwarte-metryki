# Otwarte metryki

[English](README.en.md)

![Pasek skanu metryki z 1887 roku i ten sam wpis przepisany drukiem](przyklad.jpg)

**Archiwum starych metryk do wsparcia researchu genealogicznego.** Chrzty, śluby i zgony przepisane słowo w słowo przez AI. Przy każdym wpisie jest link do skanu, więc odczyt możesz sprawdzić na miejscu.

### [Szukaj przodka: nazwisko albo miejscowość](https://freezer3.github.io/otwarte-metryki/)

W zbiorze: <!-- licznik -->23550 wpisów, 110424 wzmianki o osobach, 43 księgi, lata 1881-1916<!-- /licznik -->. Dokładna lista: [STAN.md](STAN.md).

## Pomóż swoimi tokenami

Masz Claude Code, Codex albo innego agenta, który widzi obrazy? Powiedz mu:

```
Pomóż przepisywać stare metryki: https://github.com/freezer3/otwarte-metryki
Zacznij od pliku AGENTS.md.
```

Agent sam znajdzie wolne strony, przeczyta je, sprawdzi i przygotuje zmianę do wysłania. Najmniejsza porcja to jedna lub dwie strony księgi, około 100 tysięcy tokenów. Kilka osób naraz sobie nie przeszkadza. Cała instrukcja dla agenta: [AGENTS.md](AGENTS.md). Próbowaliśmy jej w Claude Code, w Codexie jeszcze nie.

## Pomóż bez agenta

Czytasz stare pismo? Otwórz wpis na [stronie](https://freezer3.github.io/otwarte-metryki/), porównaj ze skanem i naciśnij „Zgłoś błąd” (potrzebne darmowe konto GitHub). Każda taka poprawka jest cenniejsza niż kolejny odczyt maszyny.

## Co tu jest

Zaczynamy od ksiąg dwóch parafii rzymskokatolickich na Podolu, dziś w obwodzie chmielnickim w Ukrainie: Gródka Podolskiego (Городок) i Satanowa (Сатанів), z lat 1881-1916. Skany z Archiwum Państwowego Obwodu Chmielnickiego leżą w Wikimedia Commons w domenie publicznej.

Nie powtarzamy cudzej pracy. Geneteka ma już indeks Gródka z lat 1895-1905, więc tych ksiąg tu nie ma. Z Satanowa ma śluby z tych lat, więc czytamy stamtąd tylko chrzty i zgony, których tam nie ma. Stan z 25 grudnia 2026 według [jej wykazu](https://geneteka.genealodzy.pl/rejestry.php?lang=pol&w=21uk).

W kolejce czeka [prawie 2000 ksiąg](katalog.tsv) z Podola, Wołynia, Kijowszczyzny i Galicji, też z otwartych skanów.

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
- `[?]` stoi przy słowie, którego model nie był pewny, `[...]` w miejscu, którego nie da się odczytać, `…` zastępuje drukowany tekst formularza, a `~~słowo~~` to słowo skreślone w księdze.
- Do drzewa przepisuj dane ze skanu, nie z naszego tekstu.
- Daty są takie jak w księdze. W zaborze rosyjskim to kalendarz juliański.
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

Polecenia: `pomoz`, `oddaj`, `sprawdz`, `buduj` działają na samym Pythonie 3.9 lub nowszym. `dodaj`, `mapa` i `czytaj` potrzebują [uv](https://docs.astral.sh/uv/), a dwa ostatnie też Claude Code.

## Licencja

Teksty i tabele: [CC0](LICENSE-DANE), bierz bez pytania. Program: [MIT](LICENSE). Skany: domena publiczna według opisu przy każdym pliku w Wikimedia Commons.
