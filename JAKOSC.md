# Jak dobrze czytają modele

Przed masowym czytaniem sprawdziliśmy, który model daje najlepszy odczyt za swoją cenę. Próba z 24 grudnia 2026.

## Próba

- 8 grup stron z ksiąg Gródka Podolskiego (chrzty, śluby, zgony, różne ręce), razem 332 imiona i nazwiska.
- Każdy model dostał te same zdjęcia i tę samą [instrukcję](metryki/instrukcja.md).
- Błąd to imię lub nazwisko, które w odczycie brzmi inaczej niż w kluczu albo go nie ma.
- Koszt to cena z cennika API za jedną grupę stron. W abonamencie płaci się limitem planu.

**Słaby punkt próby:** klucz odpowiedzi ułożył z powiększonych zdjęć Claude Opus 5.6, a nie człowiek. Model z tej samej rodziny może powtarzać te same pomyłki, więc prawdziwy błąd Opusa jest zapewne większy niż 3%. Porównanie między modelami i ustawieniami jest pewniejsze niż sama liczba. Klucz sprawdzony przez paleografa bardzo by pomógł: [zgłoś się](https://github.com/freezer3/otwarte-metryki/issues/new).

## Wynik

„Powiększone” znaczy: zdjęcie szerokości około 840 pikseli powiększone do 1350 przed wysłaniem. To zwykłe powiększenie, bez poprawiania obrazu.

| Model | Wysiłek | Zdjęcie | Błędne imiona i nazwiska | Tokeny na grupę (wejście / wyjście) | Koszt grupy |
|---|---|---|--:|--:|--:|
| **claude-opus-5-6** | **low** | **powiększone** | **3,0%** | **6956 / 3018** | **0,067 $** |
| claude-opus-5-6 | medium | powiększone | 3,9% | | 0,107 $ |
| claude-opus-5-6 | low | powiększone 2,2 raza | 3,9% | | 0,114 $ |
| claude-opus-5-6 | high | zwykłe | 8,1% | | 0,150 $ |
| claude-opus-5-6 | medium | zwykłe | 8,7% | | 0,072 $ |
| claude-sonnet-5-6 | low | powiększone | 9,3% | | 0,078 $ |
| claude-opus-5-6 | low | zwykłe | 10,2% | | 0,093 $ |
| claude-sonnet-5-6 | low | zwykłe | 13,9% | | 0,065 $ |
| claude-sonnet-5-6 | high | zwykłe | 13,9% | | 0,107 $ |
| claude-sonnet-5-6 | medium | zwykłe | 14,2% | | 0,063 $ |
| claude-fable-5-2 | low | zwykłe | 24,4% | | 0,265 $ |
| claude-sonnet-5-5 | medium | zwykłe | 41,9% | | 0,046 $ |
| claude-sonnet-5-5 | low | zwykłe | 57,9% | | |
| claude-haiku-5-5 | high | zwykłe | 81,9% | | 0,006 $ |
| claude-haiku-5-5 | low | zwykłe | 90,7% | | 0,003 $ |

Wniosek: powiększenie zdjęcia daje więcej niż droższe ustawienie modelu. Dlatego czyta Opus 5.6 na najniższym wysiłku z powiększonych zdjęć.
