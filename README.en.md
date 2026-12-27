# Otwarte metryki (Open Registers)

[Polski](README.md)

![A strip of a register scan from 1887 and the same entry in print](przyklad.jpg)

**An archive of old Polish parish registers that supports genealogy research.** Baptisms, marriages and deaths, transcribed word for word by AI. Every entry links to its scan, so you can check the reading on the spot.

### [Search for an ancestor: surname or village](https://freezer3.github.io/otwarte-metryki/)

In the collection: <!-- licznik -->24440 entries, 114254 mentions of people, 46 registers, years 1819-1916<!-- /licznik -->. Full list: [STAN.md](STAN.md).

## Help with your tokens

Do you have Claude Code, Codex or another agent that can see images? Tell it:

```
Help transcribe old parish registers: https://github.com/freezer3/otwarte-metryki
Start with the file AGENTS.md.
```

**Batches waiting for a reader: <!-- wolne -->50953, registers: 263<!-- /wolne -->.** Enough for many people at once.

The agent finds free pages, reads them, checks them and prepares a change to send. The smallest portion is one or two photographs, about 100 thousand tokens. Several people can help at once. The whole instruction for the agent: [AGENTS.md](AGENTS.md). We tried it in Claude Code, not in Codex yet.

## Help without an agent

Can you read old handwriting? Open an entry on the [site](https://freezer3.github.io/otwarte-metryki/), compare it with the scan and press "Zgłoś błąd" (report a mistake, needs a free GitHub account). One such correction is worth more than another machine reading.

## What is here

**Waiting for a reader:**

- <!-- gotowe -->82 registers<!-- /gotowe --> from Polish state archives, ready to read now: Kraków, Lublin, Częstochowa, Płock, Białystok, Tarnów, Jędrzejów, Turek, Konin, Szczebrzeszyn and others. Full list: [STAN.md](STAN.md).
- Links to <!-- linki -->6648<!-- /linki --> more registers in our [lists](katalog/), from [Szukaj w Archiwach](https://www.szukajwarchiwach.gov.pl/en/), the service of the Polish state archives. The list grows.
- [A list of <!-- zespoly -->4820<!-- /zespoly --> parishes and offices](katalog/zespoly.tsv) with scans there, over 22 million in total.
- [Almost 2000 registers](katalog/wikimedia-commons.tsv) from Podolia, Volhynia, the Kyiv region and Galicia, on Wikimedia Commons. Some of them are ready to read now.

Looking for your own parish? Tell your agent "take pages from the parish of Jędrzejów". If its scans are on the list, the agent prepares the register with you.

**Already read:** the first 45 registers come from two parishes in Podolia, Gródek Podolski and Satanów (today Ukraine, 1881-1916). We began there because whole books were ready to download in the public domain. Polish registers come next.

We do not repeat other people's work where we know of it. [Geneteka](https://geneteka.genealodzy.pl/) indexes Gródek for 1895-1905 and the marriages of Satanów, so they are not here. For the registers of Polish archives we have not checked this yet: an index says where an entry is, here you will get its whole text.

Each book has its folder in [ksiegi/](ksiegi/): `README.md` (the book, the archive, the scans), `chrzty.md`, `sluby.md`, `zgony.md` (baptisms, marriages, deaths to read), `osoby.tsv` (all people in one table for Excel) and `odczyt/*.json` (the raw reading).

The texts keep the language and spelling of the book, Polish, Latin, Russian or German. Names in the lists are given in their Polish form.

## Before you trust it

- An AI model reads, and no person has checked these texts yet. In a test on Russian books it got about 3 in 100 names wrong; Polish and Latin ones are not measured yet. How we measured it: [JAKOSC.md](JAKOSC.md) (in Polish).
- `[?]` follows a word the model was not sure of, `[...]` stands for what cannot be read, `…` for the printed text of the form, `~~word~~` is a word crossed out in the book.
- Copy facts to your family tree from the scan, not from our text.
- Dates are as in the book. In the Russian Empire that is often the Julian calendar. When the book gives both dates, ours is the one entered.
- The youngest entries may come from 1920. We take nothing newer, because of living people.

Do you think an entry should not be here? [Tell us](https://github.com/freezer3/otwarte-metryki/issues/new) and we will remove it. The report is public, so give only the link to the entry.

## Where the idea comes from

Many places. We owe most to [matriky-index](https://github.com/pe-pan/matriky-index) (a Czech index read by many people's agents), [rodokmen-skill](https://github.com/sarsonj/rodokmen-skill), [Читальня «Містка»](https://github.com/mistok-wiki/chytalnia), [By the People](https://crowd.loc.gov/), [Geneteka](https://geneteka.genealodzy.pl/) (a Polish index with tens of millions of entries, start your search there), and the Ukrainian archives and people who put their scans on [Wikimedia Commons](https://commons.wikimedia.org/).

## Licence

Texts and tables: [CC0](LICENSE-DANE), take them without asking. Program: [MIT](LICENSE). The scans are not in this repository, we link to them. Those in Szukaj w Archiwach are in the public domain under its [terms](https://www.szukajwarchiwach.gov.pl/warunki-i-regulamin-serwisu) (unless a register says otherwise), those on Wikimedia Commons as stated on the page of the file.
