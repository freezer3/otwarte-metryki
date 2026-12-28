// Pure search logic: no page, no network. Tested by testy/szukaj.test.mjs.

import { formy, litery, mianownik, slowa } from "./pisownia.js";

// One entry in dane/wpisy.json: [book number, key, date, date of the record, place, surname in the margin, people]
export const WPIS = { ksiega: 0, klucz: 1, data: 2, dataAktu: 3, miejsce: 4, margines: 5, osoby: 6 };
export const OSOBA = { rola: 0, imie: 1, nazwisko: 2, panienskie: 3, miejsce: 4, krewny: 5 }; // krewny: "żona Stanisława", often missing
export const GLOWNI = ["dziecko", "pan młody", "panna młoda", "zmarły", "zmarła"];
const RODZINA = [...GLOWNI, "ojciec", "matka"];
export const TA_SAMA = 0;
export const POCZATEK = 1;
export const MIEJSCE = 2; // nobody in the entry has that name, but the village does
export const KREWNY = 3; // the person is named only in the description of a wife, widow or child: "żona Stanisława"
export const PARAFIA = 4; // the person fits, but the asked place is only the parish, the entry comes from another village
export const RAZEM = 5; // the words fit several people of one entry, for example both parents
export const PODOBNA = 6;
export const PODOBNE_MIEJSCE = 7;

/** Number of single-letter changes between two words, or limit + 1 when there are more. */
export function roznica(a, b, limit) {
  if (Math.abs(a.length - b.length) > limit) return limit + 1;
  let previous = Array.from({ length: b.length + 1 }, (_, index) => index);
  for (let row = 1; row <= a.length; row++) {
    const current = [row];
    for (let column = 1; column <= b.length; column++) {
      const change = previous[column - 1] + (a[row - 1] === b[column - 1] ? 0 : 1);
      current.push(Math.min(change, previous[column] + 1, current[column - 1] + 1));
    }
    if (Math.min(...current) > limit) return limit + 1;
    previous = current;
  }
  return previous[b.length];
}

/** How well a known word fits an asked one, null when it does not. Both sides come from formy(). */
export function ocena(asked, word) {
  if (asked.dzwieki.some((sound) => word.dzwieki.includes(sound))) return TA_SAMA;
  if (word.litery.startsWith(asked.litery) || word.dzwieki.includes(asked.rodzina)) return POCZATEK;
  const sound = asked.dzwieki[0];
  if (sound.length >= 3 && word.dzwieki.some((other) => other.startsWith(sound))) return POCZATEK;
  const limit = sound.length >= 8 ? 2 : sound.length >= 5 ? 1 : 0;
  const changes = limit ? Math.min(...word.dzwieki.map((other) => roznica(sound, other, limit))) : 1;
  return changes <= limit ? PODOBNA + (changes - 1) / 10 : null; // one changed letter comes before two
}

/** Do the entries belong to these books? They name a book by its place in the list, so both must come from one build. */
export function tenSamZbior(entries, books) {
  const counts = books.map(() => 0);
  for (const wpis of entries) counts[wpis[WPIS.ksiega]] = (counts[wpis[WPIS.ksiega]] ?? 0) + 1;
  return counts.length === books.length && books.every(({ wpisow }, index) => counts[index] === wpisow);
}

/** Prepares entries once: words of every person and the simplified forms of every different word. */
export function przygotuj(entries, books) {
  const vocabulary = new Map();
  const named = new Set();
  const firstNames = new Set();
  const words = (text) => {
    const found = slowa(text ?? "");
    for (const word of found) if (!vocabulary.has(word)) vocabulary.set(word, formy(word));
    return found;
  };
  const parishes = books.map((book) => words(book.parafia.split(",")[0]));
  const prepared = entries.map((wpis) => {
    const place = words(wpis[WPIS.miejsce]);
    const parish = parishes[wpis[WPIS.ksiega]];
    const margin = words(wpis[WPIS.margines]);
    // An entry with no person that could be read is still found by the margin and the village.
    const listed = wpis[WPIS.osoby].length ? wpis[WPIS.osoby] : [["", "", "", "", ""]];
    const people = listed.map((osoba) => {
      const first = words(osoba[OSOBA.imie]);
      const names = [...first, ...words(osoba[OSOBA.nazwisko]), ...words(osoba[OSOBA.panienskie])];
      for (const name of names) named.add(name);
      for (const name of first) firstNames.add(name);
      const family = !osoba[OSOBA.rola] || RODZINA.includes(osoba[OSOBA.rola]) ? margin : [];
      return { osoba, first, names, family, places: [...words(osoba[OSOBA.miejsce]), ...place], parish, relative: slowa(osoba[OSOBA.krewny] ?? "").slice(1).flatMap((word) => words(mianownik(word).join(" "))) };
    });
    return { wpis, typ: wpis[WPIS.klucz][0], people };
  });
  return { entries: prepared, vocabulary, named, firstNames, towns: new Set(parishes.map(([town]) => town)) };
}

const LINKING = new Set(["z", "d", "zd", "dom", "domu", "de", "née", "nee", "i", "ur", "ok", "około", "rodzina", "vel", "family",
  "od", "do", "from", "and", "the", "village", "record", "records", "żona", "mąż", "świadek", "chrzestny", "chrzestna", "ojciec", "matka",
  "ukraina", "pan", "młody", "panna", "młoda", "ksiądz", "dziecko", "ukraine", "wife", "husband", "father", "mother", "witness", "godfather", "godmother",
  "wieś", "parafia", "par", "w", "we", "rok", "roku", "akt", "metryka", "metryki", "świadectwo",
  "lata", "latach", "syn", "córka", "son", "daughter", "of", "in"].map(litery)); // prettier-ignore
const KIND_WORDS = {
  u: /^(chrz(est|ty|tu|tow|ciny)|urodz(ony|ona|eni|enie|enia|en|iny)|baptisms?|christening|births?|born)$/,
  m: /^(slub(y|u|ow)?|malzenstw(o|a|)|wesele|marriages?|married|weddings?)$/,
  z: /^(zgon(y|u|ow)?|zm|zmar(l|la|li|ly)|smierc|pogrzeb(y|u)?|deaths?|died|burials?)$/,
};
/** Kind of entry named by a word, or undefined. "ur." asks for baptisms only next to a year, else it starts a maiden name. */
function rodzaj(word, dated) {
  const plain = litery(word);
  if (plain === "ur") return dated ? "u" : undefined;
  return Object.keys(KIND_WORDS).find((kind) => KIND_WORDS[kind].test(plain));
}
const ABOUT = 3; // years on each side of "about 1885"
// ok. 1885, 1880-1890, od 1880 do 1890, 1880-90, 1885/86, 1880s, przed 1885, 1887 r., 1887 г. The letter after a year must stand alone: "1887 Różycki" is a surname.
const YEARS =
  /(?:(?<!\p{L})(ok\.?|około|okolo|circa|ca?\.?|abt\.?|about)\s*(?:roku\s*)?|(?<!\p{L})(przed(?:\s+rokiem)?|before|do|until|till?|to)\s+(?:roku\s+)?|(?<!\p{L})(po|after|od|from|since)\s+(?:roku\s+)?|(?<!\p{L})(?:między|miedzy|between)\s+)?(?<!\d)(\d{4})(s)?(?:\s*(?:[-\u2013\u2014/]|(?<!\p{L})(?:do|to|a|and|i)(?!\p{L}))\s*(?:(\d{4})|(\d{2}))(?!\d))?(?!\d)(?:\s*(?:r|г|р|год|года|году|року)(?![\p{L}\p{M}])\.?)?/giu;
const two = (number) => number.padStart(2, "0");

// Month names in Polish, English, Russian and Ukrainian, as they stand after litery().
const MONTHS = [
  /^(stycz(en|nia)|jan(uary)?|ianwar(ia)?|sicn(ia)?|sicen)$/, /^(lut(y|ego)|feb(ruary)?|fewral(ia)?|liut(ii|ogo))$/,
  /^(marz(ec|ca)|marca|mar(ch)?|mart(a)?|berez(en|nia))$/, /^(kwie(cien|tnia)|apr(il)?|aprel(ia)?|kwit(en|nia))$/,
  /^(maj(a)?|may|mai|maia|traw(en|nia))$/, /^(czerw(iec|ca)|june?|iiun(ia)?|iiuni|cerw(en|nia))$/,
  /^(lip(iec|ca)|july?|iiul(ia)?|iiuli|lip(en|nia))$/, /^(sierp(ien|nia)|aug(ust)?|awgust(a)?|serp(en|nia))$/,
  /^(wrze(sien|snia)|sept?(ember)?|sentiabr(ia)?|weres(en|nia))$/, /^(pazdziernik(a)?|oct(ober)?|oktiabr(ia)?|zowt(en|nia))$/,
  /^(listopad(a)?|nov(ember)?|noiabr(ia)?)$/, /^(grud(zien|nia)|gruden|dec(ember)?|dekabr(ia)?)$/,
]; // prettier-ignore
/** Number of a month as text, or "" when the word is no month. */
const miesiac = (word) => String(MONTHS.findIndex((names) => names.test(litery(word))) + 1 || "");
const DAY_FIRST = /(?<!\d)(\d{1,2})(?:\.|st|nd|rd|th)?\s+(\p{L}+)\.?,?\s+(\d{4})(?!\d)/gu;
const MONTH_FIRST = /(?<!\p{L})(\p{L}+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})(?!\d)/gu;
const MONTH_ONLY = /(?<!\p{L})(\p{L}+)\s+(\d{4})(?!\d|\s*[-\u2013\u2014/]\s*\d)/gu;
// "Baran Jan 1882" is a man, "Baran jan 1882" too. Marzec with a capital letter is a surname, "marzec 1882" is a month.
const FIRST_NAMES = /^(jan|marta?|maja|august|jul)$/;
const SURNAMES = /^(Stycze|Lut|Marz|Kwie|Maj|Czerw|Lip|Sierp|Wrze|Pa[zź]dz|Listop|Grudz)/;

/** Takes dates and years out of a question: 25.03.1887, 1887-03-25, 1887, 1880-1890, 1880-90, about 1885. */
export function daty(query) {
  const spans = [];
  const day = (year, month, date) => {
    const iso = `${year}-${two(month)}-${two(date)}`;
    spans.push([iso, iso]);
    return " ";
  };
  const text = query
    .replace(DAY_FIRST, (whole, date, name, year) => (miesiac(name) ? day(year, miesiac(name), date) : whole))
    .replace(MONTH_FIRST, (whole, name, date, year) => (miesiac(name) ? day(year, miesiac(name), date) : whole))
    .replace(MONTH_ONLY, (whole, name, year, offset, all) => {
      const others = all.slice(0, offset) + all.slice(offset + whole.length);
      if (name.length < 3 || !miesiac(name) || FIRST_NAMES.test(litery(name)) || SURNAMES.test(name) || !/\p{L}{3}/u.test(others)) return whole;
      const month = `${year}-${two(miesiac(name))}`;
      spans.push([month, `${month}-99`]);
      return " ";
    })
    .replace(/\b(\d{4})-(\d{1,2})-(\d{1,2})\b/g, (_, year, month, date) => day(year, month, date))
    .replace(/\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b/g, (_, date, month, year) => day(year, month, date))
    .replace(YEARS, (whole, about, before, after, start, decade, end, short) => {
      const from = Number(start);
      const second = decade ? from + 9 : Number(end ?? (short > start.slice(2) ? start.slice(0, 2) + short : start));
      const margin = about ? ABOUT : 0;
      const oneSided = !end && !short; // "od 1882 do 1886" is a range
      const first = before && oneSided ? "0000" : String(Math.min(from, second) - margin);
      spans.push([first, `${after && oneSided ? 9999 : Math.max(from, second) + margin}-99`]);
      return " ";
    });
  return { text, spans };
}

/** Best score of one asked word among some words, null when none fits. */
function najlepsza(fitting, words) {
  let best = null;
  for (const word of words) {
    const score = fitting.get(word);
    if (score !== undefined && (best === null || score < best)) best = score;
  }
  return best;
}

/** Asked word -> scores of all known words. A single letter is an initial, so it fits first names only. */
function pasujace(asked, vocabulary, named, towns) {
  const tokens = asked.map((word) => {
    const token = formy(word);
    const fitting = new Map();
    for (const [known, forms] of vocabulary) {
      const score = ocena(token, forms);
      if (score !== null) fitting.set(known, score);
    }
    // Grodzki and Gudek look like people we have, so a likeness alone never makes them the town the parish is named after.
    const isName = [...fitting.keys()].some((known) => named.has(known));
    return { word, fitting, initial: word.length === 1, isName };
  });
  // Podolski alone is a surname. Only next to Gródek is it a part of the parish name.
  const parish = tokens.some(({ fitting }) => [...towns].some((town) => fitting.get(town) <= POCZATEK));
  return tokens.map((token) => ({ ...token, parish }));
}

function zOsoby({ fitting, initial, isName, parish: asked }, { first, names, family, places, parish, relative }) {
  if (initial) return najlepsza(fitting, first);
  const name = najlepsza(fitting, names) ?? najlepsza(fitting, family);
  if (name !== null && name <= POCZATEK) return name;
  const place = najlepsza(fitting, isName ? places.filter((word) => !parish.includes(word) || fitting.get(word) <= POCZATEK) : places);
  if (place !== null && place <= POCZATEK) return place;
  if ((najlepsza(fitting, relative) ?? PODOBNA) <= POCZATEK) return KREWNY;
  if ((najlepsza(fitting, asked ? parish : []) ?? PODOBNA) <= POCZATEK) return PARAFIA;
  return name ?? place;
}

/** The people of one entry who answer the question, with the rank of the answer. */
function wEntry(tokens, people) {
  let best = null;
  let who = [];
  for (const person of people) {
    const each = tokens.map((token) => zOsoby(token, person));
    if (each.includes(null)) continue;
    // Gródek Podolski is the parish of many villages: one word that fits the village itself makes the answer local.
    const local = tokens.some((token) => zOsoby(token, person) < PARAFIA && najlepsza(token.fitting, person.places) !== null);
    let total = Math.max(TA_SAMA, ...each.filter((score) => score !== PARAFIA || !local));
    const called = tokens.some(({ fitting, initial }) => initial || najlepsza(fitting, [...person.names, ...person.family, ...person.relative]) !== null);
    if (!called && total <= POCZATEK) total = MIEJSCE;
    if (!called && total >= PODOBNA) total = PODOBNE_MIEJSCE;
    if (best === null || total < best) [best, who] = [total, []];
    if (total === best) who.push(person.osoba);
  }
  if (best !== null) return { ocena: best, osoby: who.filter((osoba) => osoba[OSOBA.rola]) };
  const spread = tokens.map((token) => {
    const scores = people.map((person) => zOsoby(token, person)).filter((score) => score !== null);
    return scores.length ? Math.min(...scores) : null;
  });
  if (spread.includes(null)) return null;
  const named = people.filter((person) =>
    tokens.some(({ fitting, initial }) => najlepsza(fitting, initial ? person.first : person.names) !== null));
  return { ocena: Math.max(RAZEM, ...spread), osoby: named.map(({ osoba }) => osoba) };
}

/**
 * Finds entries. All words should fit one person: names, maiden name, home, the place or parish of the entry.
 * When no single person fits, words spread over people of one entry count too.
 * Without words it lists everything the filters let through. Best match first, then by date.
 * When nothing fits a surname with other words, the words unknown to the whole collection are left out ("pominiete").
 */
export function szukaj({ entries, vocabulary, named, firstNames, towns }, query, { typ = "", od = 0, doRoku = 9999 } = {}) {
  const { text, spans } = daty(query);
  const initials = [...text.matchAll(/(?<!\p{L})(?!w\.)(\p{L})\.(?!\s*d\.)/gu)].map(([, letter]) => letter.toLowerCase());
  const maiden = /(?<!\p{L})z\s*d\./iu.test(text) ? ["d"] : [];
  const kept = initials.filter((letter) => !maiden.includes(letter));
  // "syn Jana" asks about Jan
  const asked = slowa(text.replace(/(?<!\p{L})(syn|córka|corka)\s+(\p{L}{3,})a(?!\p{L})/giu, "$1 $2"));
  const kinds = new Set(asked.map((word) => rodzaj(word, spans.length > 0)).filter(Boolean));
  const words = asked.filter((word) => !rodzaj(word, false)).filter((word) => (word.length === 1 ? kept.includes(word) || !LINKING.has(litery(word)) : !LINKING.has(litery(word))));
  // Son or Dom alone is a surname, not a word to skip. Born too, but only when somebody here has that name.
  const isName = (word) => [...named].some((name) => ocena(formy(word), vocabulary.get(name)) === TA_SAMA);
  const nothing = asked.length > 0 && !words.length && !spans.length && (!kinds.size || asked.every(isName));
  if (nothing) kinds.clear();
  const tokens = pasujace(nothing ? asked : words, vocabulary, named, towns);
  const fitting = (chosen) => {
    const found = [];
    for (const { wpis, typ: kind, people } of entries) {
      if ((typ && kind !== typ) || (kinds.size && !kinds.has(kind))) continue;
      const dates = [wpis[WPIS.data], wpis[WPIS.dataAktu]].filter(Boolean);
      if (!dates.some((date) => Number(date.slice(0, 4)) >= od && Number(date.slice(0, 4)) <= doRoku)) continue;
      if (spans.length && !spans.some(([from, to]) => dates.some((date) => date >= from && date <= to))) continue;
      const answer = chosen.length ? wEntry(chosen, people) : { ocena: TA_SAMA, osoby: [] };
      if (answer) found.push({ wpis, ...answer });
    }
    return found;
  };
  let found = fitting(tokens);
  let left = [];
  if (!found.length) {
    const same = (token, some) => [...some].some((word) => token.fitting.get(word) === TA_SAMA);
    const known = tokens.filter((token) => token.initial || [...token.fitting.values()].some((score) => score <= POCZATEK));
    if (known.length < tokens.length && known.some((token) => same(token, named) && !same(token, firstNames))) {
      found = fitting(known);
      left = tokens.filter((token) => !known.includes(token)).map(({ word }) => word);
    }
  }
  found.pominiete = left;
  found.sort((a, b) => a.ocena - b.ocena || (a.wpis[WPIS.data] < b.wpis[WPIS.data] ? -1 : 1));
  for (const item of found) item.ocena = Math.floor(item.ocena);
  return found;
}
