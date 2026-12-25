# Otwarte metryki (Open Registers)

[Polski](README.md)

![A strip of a register scan from 1887 and the same entry in print](przyklad.jpg)

**An archive of old Polish parish registers that supports genealogy research.** Baptisms, marriages and deaths, transcribed word for word by AI. Every entry links to its scan, so you can check the reading on the spot.

### [Search for an ancestor: surname or village](https://freezer3.github.io/otwarte-metryki/)

In the collection: <!-- licznik -->23550 entries, 110424 mentions of people, 43 registers, years 1881-1916<!-- /licznik -->. Full list: [STAN.md](STAN.md).

## Help with your tokens

Do you have Claude Code, Codex or another agent that can see images? Tell it:

```
Help transcribe old parish registers: https://github.com/freezer3/otwarte-metryki
Start with the file AGENTS.md.
```

The agent finds free pages, reads them, checks them and prepares a change to send. The smallest portion is one or two pages, about 100 thousand tokens. Several people can help at once. The whole instruction for the agent: [AGENTS.md](AGENTS.md). We tried it in Claude Code, not in Codex yet.

## Help without an agent

Can you read old handwriting? Open an entry on the [site](https://freezer3.github.io/otwarte-metryki/), compare it with the scan and press "Zgłoś błąd" (report a mistake, needs a free GitHub account). One such correction is worth more than another machine reading.

## What is here

We start with the registers of two Roman Catholic parishes in Podolia, today in the Khmelnytskyi region of Ukraine: Gródek Podolski (Городок) and Satanów (Сатанів), 1881-1916. The scans of the State Archive of Khmelnytskyi Region are on Wikimedia Commons in the public domain.

We do not repeat other people's work. Geneteka already has an index of Gródek for 1895-1905, so those books are not here. For Satanów it has the marriages of these years, so we read only the baptisms and deaths, which it does not have. Checked on 25 December 2026 in [its register](https://geneteka.genealodzy.pl/rejestry.php?lang=pol&w=21uk).

[Almost 2000 more registers](katalog.tsv) from Podolia, Volhynia, the Kyiv region and Galicia wait in the queue, also from open scans.

Each book has its folder in [ksiegi/](ksiegi/): `README.md` (the book, the archive, the scans), `chrzty.md`, `sluby.md`, `zgony.md` (baptisms, marriages, deaths to read), `osoby.tsv` (all people in one table for Excel) and `odczyt/*.json` (the raw reading).

The texts keep the language and spelling of the book, here Russian. Names in the lists are given in their Polish form.

## Before you trust it

- An AI model reads, and no person has checked these texts yet. In our test it got about 3 in 100 names wrong. How we measured it: [JAKOSC.md](JAKOSC.md) (in Polish).
- `[?]` follows a word the model was not sure of, `[...]` stands for what cannot be read, `…` for the printed text of the form, `~~word~~` is a word crossed out in the book.
- Copy facts to your family tree from the scan, not from our text.
- Dates are as in the book. In the Russian Empire that is the Julian calendar.
- The youngest entries may come from 1920. We take nothing newer, because of living people.

Do you think an entry should not be here? [Tell us](https://github.com/freezer3/otwarte-metryki/issues/new) and we will remove it. The report is public, so give only the link to the entry.

## Where the idea comes from

Many places. We owe most to [matriky-index](https://github.com/pe-pan/matriky-index) (a Czech index read by many people's agents), [rodokmen-skill](https://github.com/sarsonj/rodokmen-skill), [Читальня «Містка»](https://github.com/mistok-wiki/chytalnia), [By the People](https://crowd.loc.gov/), [Geneteka](https://geneteka.genealodzy.pl/) (a Polish index with tens of millions of entries, start your search there), and the Ukrainian archives and people who put their scans on [Wikimedia Commons](https://commons.wikimedia.org/).

## Licence

Texts and tables: [CC0](LICENSE-DANE), take them without asking. Program: [MIT](LICENSE). Scans: public domain, as stated on each file's page on Wikimedia Commons.
