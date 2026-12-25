// Pure search logic: no page, no network. Tested by testy/szukaj.test.mjs.

import { formy, slowa } from "./pisownia.js";

export const POLA = { nazwisko: 0, panienskie: 1, imie: 2, rola: 3, rok: 4, miejsce: 5, ksiega: 6, klucz: 7, margines: 8 };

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

/** 0 the same word, 1 its beginning, 2 a similar spelling, null no match. Both sides come from formy(). */
export function ocena(asked, word) {
  if (asked.dzwieki.some((sound) => word.dzwieki.includes(sound))) return 0;
  if (asked.litery.length >= 2 && word.litery.startsWith(asked.litery)) return 1;
  const sound = asked.dzwieki[0];
  if (sound.length >= 3 && word.dzwieki.some((other) => other.startsWith(sound))) return 1;
  const limit = sound.length >= 8 ? 2 : sound.length >= 5 ? 1 : 0;
  return limit && word.dzwieki.some((other) => roznica(sound, other, limit) <= limit) ? 2 : null;
}

/** Prepares rows once: words of every person and the simplified forms of every different word. */
export function przygotuj(rows) {
  const vocabulary = new Map();
  const words = (text) => {
    const found = slowa(text);
    for (const word of found) if (!vocabulary.has(word)) vocabulary.set(word, formy(word));
    return found;
  };
  const people = rows.map((row) => ({
    row,
    names: [POLA.nazwisko, POLA.panienskie, POLA.imie].flatMap((field) => words(row[field])),
    rest: [POLA.miejsce, POLA.margines].flatMap((field) => words(row[field])),
  }));
  return { people, vocabulary };
}

const LINKING = new Set(["z", "d", "zd", "de", "née", "nee"]);

/** Best score of one asked word among the words of one person, null when none fits. */
function najlepsza(fitting, words) {
  const scores = words.filter((word) => fitting.has(word)).map((word) => fitting.get(word));
  return scores.length ? Math.min(...scores) : null;
}

/**
 * Every asked word must fit the same person: a name, a maiden name, the place or the family surname in the margin.
 * A year in the question works like the year filter. Without words it lists everything the filters let through.
 * Returns one result per entry, best match first, then by year.
 */
export function szukaj({ people, vocabulary }, query, { typ = "", od = 0, doRoku = 9999 } = {}) {
  const asked = slowa(query).filter((word) => !LINKING.has(word));
  const years = asked.filter((word) => /^\d{4}$/.test(word)).map(Number);
  const scores = asked
    .filter((word) => !/^\d{4}$/.test(word))
    .map((word) => {
      const token = formy(word);
      const fitting = new Map();
      for (const [known, forms] of vocabulary) {
        const score = ocena(token, forms);
        if (score !== null) fitting.set(known, score);
      }
      return fitting;
    });
  const found = new Map();
  for (const { row, names, rest } of people) {
    if (typ && !row[POLA.klucz].startsWith(typ)) continue;
    if (row[POLA.rok] < od || row[POLA.rok] > doRoku) continue;
    if (years.length && !years.includes(row[POLA.rok])) continue;
    const each = scores.map((fitting) => najlepsza(fitting, names) ?? najlepsza(fitting, rest));
    if (each.includes(null)) continue;
    const total = Math.max(0, ...each);
    const key = `${row[POLA.ksiega]}/${row[POLA.klucz]}`;
    const known = found.get(key);
    if (!known || total < known.ocena) found.set(key, { ocena: total, osoby: [row] });
    else if (total === known.ocena) known.osoby.push(row);
  }
  return [...found.values()].sort((a, b) => a.ocena - b.ocena || a.osoby[0][POLA.rok] - b.osoby[0][POLA.rok]);
}
