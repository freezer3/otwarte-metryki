// Pure search logic: no page, no network. Tested by testy/szukaj.test.mjs.

import { formy, litery, slowa } from "./pisownia.js";

// One entry in dane/wpisy.json: [book number, key, date, date of the record, place, surname in the margin, people]
export const WPIS = { ksiega: 0, klucz: 1, data: 2, dataAktu: 3, miejsce: 4, margines: 5, osoby: 6 };
export const OSOBA = { rola: 0, imie: 1, nazwisko: 2, panienskie: 3, miejsce: 4 };
export const GLOWNI = ["dziecko", "pan młody", "panna młoda", "zmarły", "zmarła"];
const RODZINA = [...GLOWNI, "ojciec", "matka"];
export const TA_SAMA = 0;
export const POCZATEK = 1;
export const PARAFIA = 2; // the person fits, but the asked place is only the parish, the entry comes from another village
export const RAZEM = 3; // the words fit several people of one entry, for example both parents
export const PODOBNA = 4;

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
  return limit && word.dzwieki.some((other) => roznica(sound, other, limit) <= limit) ? PODOBNA : null;
}

/** Prepares entries once: words of every person and the simplified forms of every different word. */
export function przygotuj(entries, books) {
  const vocabulary = new Map();
  const named = new Set();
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
      const family = !osoba[OSOBA.rola] || RODZINA.includes(osoba[OSOBA.rola]) ? margin : [];
      return { osoba, first, names, family, places: [...words(osoba[OSOBA.miejsce]), ...place], parish };
    });
    return { wpis, typ: wpis[WPIS.klucz][0], people };
  });
  return { entries: prepared, vocabulary, named, towns: new Set(parishes.map(([town]) => town)) };
}

const LINKING = new Set(["z", "d", "zd", "dom", "domu", "de", "née", "nee", "i", "ur", "ok", "około", "rodzina", "vel", "family",
  "wieś", "parafia", "par", "w", "we", "rok", "roku", "akt", "metryka", "metryki", "świadectwo",
  "lata", "latach", "syn", "córka", "son", "daughter", "of", "in"]); // prettier-ignore
const KIND_WORDS = {
  u: /^(chrz(est|ty|tu|tow|ciny)|urodz(ony|ona|eni|enie|enia|en|iny)|baptisms?|births?|born)$/,
  m: /^(slub(y|u|ow)?|malzenstw(o|a|)|wesele|marriages?)$/,
  z: /^(zgon(y|u|ow)?|zm|zmar(l|la|li|ly)|smierc|pogrzeb(y|u)?|deaths?|died|burials?)$/,
};
/** Kind of entry named by a word, or undefined. "ur." asks for baptisms only next to a year, else it starts a maiden name. */
function rodzaj(word, dated) {
  const plain = litery(word);
  if (plain === "ur") return dated ? "u" : undefined;
  return Object.keys(KIND_WORDS).find((kind) => KIND_WORDS[kind].test(plain));
}
const ABOUT = 3; // years on each side of "about 1885"
// ok. 1885, 1880-1890, 1880-90, 1887 r., 1887 г. The letter after a year must stand alone: "1887 Różycki" is a surname.
const YEARS =
  /(?:(?<!\p{L})(ok\.?|około|okolo|ca\.?|about)\s*)?(?<!\d)(\d{4})(?:\s*[-\u2013]\s*(?:(\d{4})|(\d{2}))(?!\d))?(?!\d)(?:\s*(?:r|г|р|год|года|году|року)(?![\p{L}\p{M}])\.?)?/giu;
const two = (number) => number.padStart(2, "0");

/** Takes dates and years out of a question: 25.03.1887, 1887-03-25, 1887, 1880-1890, 1880-90, about 1885. */
export function daty(query) {
  const spans = [];
  const day = (year, month, date) => {
    const iso = `${year}-${two(month)}-${two(date)}`;
    spans.push([iso, iso]);
    return " ";
  };
  const text = query
    .replace(/\b(\d{4})-(\d{1,2})-(\d{1,2})\b/g, (_, year, month, date) => day(year, month, date))
    .replace(/\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b/g, (_, date, month, year) => day(year, month, date))
    .replace(YEARS, (whole, about, start, end, short) => {
      const [from, second] = [Number(start), Number(end ?? (short > start.slice(2) ? start.slice(0, 2) + short : start))];
      const margin = about ? ABOUT : 0;
      spans.push([String(Math.min(from, second) - margin), `${Math.max(from, second) + margin}-99`]);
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
    return { fitting, initial: word.length === 1, isName };
  });
  // Podolski alone is a surname. Only next to Gródek is it a part of the parish name.
  const parish = tokens.some(({ fitting }) => [...towns].some((town) => fitting.get(town) <= POCZATEK));
  return tokens.map((token) => ({ ...token, parish }));
}

function zOsoby({ fitting, initial, isName, parish: asked }, { first, names, family, places, parish }) {
  if (initial) return najlepsza(fitting, first);
  const name = najlepsza(fitting, names) ?? najlepsza(fitting, family);
  if (name !== null) return name;
  const place = najlepsza(fitting, isName ? places.filter((word) => !parish.includes(word) || fitting.get(word) <= POCZATEK) : places);
  if (place !== null && place <= POCZATEK) return place;
  if ((najlepsza(fitting, asked ? parish : []) ?? PODOBNA) <= POCZATEK) return PARAFIA;
  return place;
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
    const total = Math.max(TA_SAMA, ...each.filter((score) => score !== PARAFIA || !local));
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
 */
export function szukaj({ entries, vocabulary, named, towns }, query, { typ = "", od = 0, doRoku = 9999 } = {}) {
  const { text, spans } = daty(query);
  const initials = [...text.matchAll(/(?<!\p{L})(?!w\.)(\p{L})\.(?!\s*d\.)/gu)].map(([, letter]) => letter.toLowerCase());
  const maiden = /(?<!\p{L})z\s*d\./iu.test(text) ? ["d"] : [];
  const kept = initials.filter((letter) => !maiden.includes(letter));
  const asked = slowa(text);
  const kinds = new Set(asked.map((word) => rodzaj(word, spans.length > 0)).filter(Boolean));
  const words = asked.filter((word) => !rodzaj(word, false)).filter((word) => (word.length === 1 ? kept.includes(word) || !LINKING.has(word) : !LINKING.has(word)));
  // Son or Dom alone is a surname, not a word to skip. Born too, but only when somebody here has that name.
  const isName = (word) => [...named].some((name) => ocena(formy(word), vocabulary.get(name)) === TA_SAMA);
  const nothing = asked.length > 0 && !words.length && !spans.length && (!kinds.size || asked.every(isName));
  if (nothing) kinds.clear();
  const tokens = pasujace(nothing ? asked : words, vocabulary, named, towns);
  const found = [];
  for (const { wpis, typ: kind, people } of entries) {
    if ((typ && kind !== typ) || (kinds.size && !kinds.has(kind))) continue;
    const dates = [wpis[WPIS.data], wpis[WPIS.dataAktu]].filter(Boolean);
    if (!dates.some((date) => Number(date.slice(0, 4)) >= od && Number(date.slice(0, 4)) <= doRoku)) continue;
    if (spans.length && !spans.some(([from, to]) => dates.some((date) => date >= from && date <= to))) continue;
    const answer = tokens.length ? wEntry(tokens, people) : { ocena: TA_SAMA, osoby: [] };
    if (answer) found.push({ wpis, ...answer });
  }
  return found.sort((a, b) => a.ocena - b.ocena || (a.wpis[WPIS.data] < b.wpis[WPIS.data] ? -1 : 1));
}
