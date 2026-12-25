# Jak dobrze czytają modele

Przed masowym czytaniem sprawdziliśmy, który model daje najlepszy odczyt za swoją cenę. Próba z 24 grudnia 2026.

## Próba

- 8 grup stron z ksiąg Gródka Podolskiego (chrzty, śluby, zgony, różne ręce), razem 332 imiona i nazwiska.
- Każdy model dostał te same zdjęcia i tę samą [instrukcję](metryki/instrukcja.md).
- Błąd to imię lub nazwisko, które w odczycie brzmi inaczej niż w kluczu albo go nie ma.
- Koszt to średnia liczba tokenów na grupę stron razy [cennik API](https://platform.claude.com/docs/en/about-claude/pricing) z 25 grudnia 2026. W abonamencie płaci się limitem planu.

**Słaby punkt próby:** klucz odpowiedzi ułożył z powiększonych zdjęć Claude Opus 5.6, a nie człowiek. Model z tej samej rodziny może powtarzać te same pomyłki, więc prawdziwy błąd Opusa jest zapewne większy niż 3%. Próba ma też trzy inne ograniczenia: nie liczyliśmy nazw, których nie dało się rozstrzygnąć na zdjęciu, przy kilku nazwach uznawaliśmy więcej niż jedną pisownię, a ocenialiśmy tekst rosyjski, nie polskie formy imion i nazwisk ze spisów. Porównanie między modelami i ustawieniami jest pewniejsze niż sama liczba. Klucz sprawdzony przez paleografa bardzo by pomógł: [zgłoś się](https://github.com/freezer3/otwarte-metryki/issues/new).

## Wynik

„Powiększone” znaczy: zdjęcie szerokości od 840 do 1230 pikseli powiększone do 1350 przed wysłaniem. To zwykłe powiększenie, bez poprawiania obrazu.

| Model | Wysiłek | Zdjęcie | Błędne imiona i nazwiska | Tokeny na grupę (wejście / wyjście) | Koszt grupy |
|---|---|---|--:|--:|--:|
| **claude-opus-5-6** | **low** | **powiększone** | **3,0%** | **6957 / 3019** | **0,088 $** |
| claude-opus-5-6 | medium | powiększone | 3,9% | 6957 / 3107 | 0,090 $ |
| claude-opus-5-6 | low | powiększone 2,2 raza | 3,9% | 8077 / 3012 | 0,093 $ |
| claude-opus-5-6 | high | zwykłe | 8,1% | 4086 / 6392 | 0,144 $ |
| claude-opus-5-6 | medium | zwykłe | 8,7% | 4605 / 3293 | 0,084 $ |
| claude-sonnet-5-6 | low | powiększone | 9,3% | 6960 / 5586 | 0,070 $ |
| claude-opus-5-6 | low | zwykłe | 10,2% | 4607 / 3074 | 0,080 $ |
| claude-sonnet-5-6 | low | zwykłe | 13,9% | 4607 / 4958 | 0,059 $ |
| claude-sonnet-5-6 | high | zwykłe | 13,9% | 4607 / 9889 | 0,108 $ |
| claude-sonnet-5-6 | medium | zwykłe | 14,2% | 4608 / 6025 | 0,069 $ |
| claude-fable-5-2 | low | zwykłe | 24,4% | 4638 / 4891 | 0,233 $ |
| claude-sonnet-5-5 | medium | zwykłe | 41,9% | 4642 / 3863 | 0,048 $ |
| claude-sonnet-5-5 | low | powiększone | 49,1% | 6996 / 2279 | 0,037 $ |
| claude-sonnet-5-5 (7 grup, 304 nazwy) | low | zwykłe | 57,9% | 4611 / 2320 | 0,032 $ |
| claude-haiku-5-5 | high | zwykłe | 81,9% | 5246 / 10798 | 0,006 $ |
| claude-haiku-5-5 | low | zwykłe | 90,7% | 5247 / 4063 | 0,003 $ |

Wniosek: powiększenie zdjęcia daje więcej niż droższe ustawienie modelu. Dlatego czyta Opus 5.6 na najniższym wysiłku z powiększonych zdjęć.

W prawdziwym czytaniu grupy są większe niż w próbie: cała księga z 1887 roku (91 grup, 584 wpisy) kosztowała średnio 0,144 $ za grupę. W tej księdze żaden numer wpisu nie zginął ani się nie powtórzył, a data wpisana cyframi zgadzała się wszędzie z datą wpisaną słowami.
