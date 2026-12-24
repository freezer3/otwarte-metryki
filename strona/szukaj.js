// Pure search logic: no page, no network. Tested by testy/szukaj.test.mjs.

export const POLA = { nazwisko: 0, panienskie: 1, imie: 2, rola: 3, rok: 4, miejsce: 5, ksiega: 6, klucz: 7, margines: 8 };
const OLD_CYRILLIC = { ѣ: "е", і: "и", ї: "и", ѳ: "ф", ъ: "", ь: "", ы: "и" };

/** One spelling for letters people type in different ways: Słobódzki, slobodzki, Слободзкій. */
export function prosto(text) {
  return text
    .toLowerCase()
    .replace(/[ѣіїѳъьы]/g, (letter) => OLD_CYRILLIC[letter])
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .replace(/ł/g, "l")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim();
}

/** Surnames in -ski and -ska, -cki and -cka are one family. */
export function rdzen(word) {
  return word.replace(/(sk|ck|dzk)(i|a|ich|iej|iego)$/, "$1");
}

export function slowa(text) {
  return prosto(text).split(" ").filter(Boolean).map(rdzen);
}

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

/** 0 the same word, 1 its beginning, 2 a similar spelling, null no match. */
export function ocena(asked, word) {
  if (word === asked) return 0;
  if (asked.length >= 2 && word.startsWith(asked)) return 1;
  const limit = asked.length >= 8 ? 2 : asked.length >= 5 ? 1 : 0;
  return limit && roznica(asked, word, limit) <= limit ? 2 : null;
}

/** Prepares rows once: words of every person and the list of all different words. */
export function przygotuj(rows) {
  const people = [];
  const vocabulary = new Set();
  for (const row of rows) {
    const names = [POLA.nazwisko, POLA.panienskie, POLA.imie].flatMap((field) => slowa(row[field]));
    const rest = [POLA.miejsce, POLA.margines].flatMap((field) => slowa(row[field]));
    for (const word of [...names, ...rest]) vocabulary.add(word);
    people.push({ row, names, rest });
  }
  return { people, vocabulary };
}

/**
 * Every asked word must fit the same person: a name, a maiden name, the place or the surname in the margin.
 * Returns one result per entry, best match first, then by year.
 */
export function szukaj({ people, vocabulary }, query, { typ = "", od = 0, doRoku = 9999 } = {}) {
  const asked = slowa(query);
  if (!asked.length) return [];
  const scores = asked.map((token) => {
    const fitting = new Map();
    for (const word of vocabulary) {
      const score = ocena(token, word);
      if (score !== null) fitting.set(word, score);
    }
    return fitting;
  });
  const found = new Map();
  for (const { row, names, rest } of people) {
    if (typ && !row[POLA.klucz].startsWith(typ)) continue;
    if (row[POLA.rok] < od || row[POLA.rok] > doRoku) continue;
    let total = 0;
    for (const fitting of scores) {
      let best = null;
      for (const word of names) if (fitting.has(word)) best = Math.min(best ?? 9, fitting.get(word));
      if (best === null) for (const word of rest) if (fitting.has(word)) best = Math.min(best ?? 9, fitting.get(word));
      if (best === null) {
        total = null;
        break;
      }
      total = Math.max(total, best);
    }
    if (total === null) continue;
    const key = `${row[POLA.ksiega]}/${row[POLA.klucz]}`;
    const known = found.get(key);
    if (!known) found.set(key, { ocena: total, osoby: [row] });
    else if (total < known.ocena) found.set(key, { ocena: total, osoby: [row] });
    else if (total === known.ocena) known.osoby.push(row);
  }
  return [...found.values()].sort(
    (a, b) => (a.ocena === 2) - (b.ocena === 2) || a.osoby[0][POLA.rok] - b.osoby[0][POLA.rok],
  );
}
