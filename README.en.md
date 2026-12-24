# Otwarte metryki (Open Registers)

[Polski](README.md)

![A strip of a register scan from 1887 and the same entry in print](przyklad.jpg)

Old Polish parish registers (baptisms, marriages, deaths), transcribed word for word by AI. Every entry links to its scan, so you can check the reading on the spot.

### [Search for an ancestor: surname or village](https://freezer3.github.io/otwarte-metryki/)

In the collection: <!-- licznik -->584 entries, 2832 people, 1 registers, years 1887-1887<!-- /licznik -->. Full list: [STAN.md](STAN.md).

## Help with your tokens

Do you have Claude Code, Codex or another agent that can see images? Tell it:

```
here is a link https://github.com/freezer3/otwarte-metryki help there with my tokens
```

The agent finds free pages, reads them, checks them and prepares a change to send. The smallest portion is one or two pages, about 50 thousand tokens. Several people can help at once. The whole instruction for the agent: [AGENTS.md](AGENTS.md).

## Help without an agent

Can you read old handwriting? Open an entry on the [site](https://freezer3.github.io/otwarte-metryki/), compare it with the scan and press "Zgłoś błąd" (report a mistake). One such correction is worth more than another machine reading.

## What is here

We start with one large set: the registers of the Roman Catholic parish of Gródek Podolski (today Городок, Khmelnytskyi region, Ukraine), 1881-1915. The scans of the State Archive of Khmelnytskyi Region are on Wikimedia Commons in the public domain. We found no full transcription of these books anywhere. [Over 2000 more registers](katalog.tsv) from Podolia, Volhynia and the Kyiv region wait in the queue, also from open scans.

Each book has its folder in [ksiegi/](ksiegi/): `README.md` (the book, the archive, the scans), `chrzty.md`, `sluby.md`, `zgony.md` (baptisms, marriages, deaths to read), `osoby.tsv` (all people in one table for Excel) and `odczyt/*.json` (the raw reading).

The texts keep the language and spelling of the book, here Russian. Names in the lists are given in their Polish form.

## Before you trust it

- An AI model reads, and no person has checked these texts yet. In our test it got about 3 in 100 names wrong. How we measured it: [JAKOSC.md](JAKOSC.md) (in Polish).
- `[?]` follows a word the model was not sure of, `[...]` stands for what cannot be read.
- Copy facts to your family tree from the scan, not from our text.
- Dates are as in the book. In the Russian Empire that is the Julian calendar.
- Nobody here can be alive: baptisms up to 1925, marriages and deaths up to 1945.

Do you think someone should not be listed here? [Tell us](https://github.com/freezer3/otwarte-metryki/issues/new) and we will remove the entry.

## Where the idea comes from

Many places. We owe most to [matriky-index](https://github.com/pe-pan/matriky-index) (a Czech index read by many people's agents), [rodokmen-skill](https://github.com/sarsonj/rodokmen-skill), [Читальня «Містка»](https://github.com/mistok-wiki/chytalnia), [By the People](https://crowd.loc.gov/), [Geneteka](https://geneteka.genealodzy.pl/) (the largest Polish index, start your search there), and the Ukrainian archives and people who put their scans on [Wikimedia Commons](https://commons.wikimedia.org/).

## Licence

Texts and tables: [CC0](LICENSE-DANE), take them without asking. Program: [MIT](LICENSE). Scans: public domain, as stated on each file's page on Wikimedia Commons.
