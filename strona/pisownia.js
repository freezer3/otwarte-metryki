// One simplified spelling for names written in Polish, Russian, Ukrainian or English letters.
// It is only for comparing. The page always shows names as they were read.

const CYRILLIC = {
  а: "a", б: "b", в: "w", г: "g", ґ: "g", д: "d", е: "e", ё: "e", є: "e", ж: "z", з: "z", и: "i", і: "i", ї: "i",
  й: "i", к: "k", л: "l", м: "m", н: "n", о: "o", п: "p", р: "r", с: "s", т: "t", у: "u", ф: "f", х: "c", ц: "c",
  ч: "c", ш: "s", щ: "s", ъ: "", ы: "i", ь: "", э: "e", ю: "iu", я: "ia", ѣ: "e", ѳ: "f", ѵ: "i",
}; // prettier-ignore
const LATIN = [
  [/szcz|shch|sch|sz|sh/g, "s"],
  [/tch|cz|ch|kh|ts|tz/g, "c"],
  [/rz|zh/g, "z"],
  [/h/g, "g"],
  [/x/g, "ks"],
  [/v/g, "w"],
  [/[yj]/g, "i"],
];
// Other forms of the same name, already simplified, and the Polish form used in our lists.
const SAME_NAME = {
  iwan: "ian", iogn: "ian", iosif: "iozef", osip: "iozef", iosep: "iozef", iosepg: "iozef", petr: "piotr", peter: "piotr",
  micail: "mical", micael: "mical", andrei: "andzei", andrew: "andzei", grigori: "gzegoz", gregori: "gzegoz",
  nikolai: "mikolai", nicolas: "mikolai", iakow: "iakub", iacob: "iakub", stepan: "sepan", stefan: "sepan",
  ekaterina: "katazina", katerina: "katazina", gelena: "elena", gelen: "elena", elisaweta: "elzbeta", elizabet: "elzbeta",
  anton: "antoni", wikenti: "wincenti", wincent: "wincenti", gosper: "kasper", kaspar: "kasper", franc: "francisek",
  mariana: "maria", mari: "maria", wasili: "wasil", gorodok: "grodek", gorodek: "grodek",
}; // prettier-ignore

// The registers name a family in the genitive: "Слободзяновъ", "of the Słobodzians".
const OLD_GENITIVE = /(?<=.{3})(?:ов|ев|ых|их)ъ$/;

/** Small letters, no Polish signs, Cyrillic turned into Latin. Close to what was typed, so beginnings still fit. */
export function litery(word) {
  const latin = [...word.toLowerCase()].map((letter) => CYRILLIC[letter] ?? letter).join("");
  return latin.normalize("NFD").replace(/\p{M}/gu, "").replace(/ł/g, "l");
}

/** One letter for one sound: rz, ж and zh are the same, so are w and v, ch and х. */
function dzwieki(word) {
  let text = word;
  for (const [pattern, letter] of LATIN) text = text.replace(pattern, letter);
  text = text.replace(/ie/g, "e").replace(/li([aou])/g, "l$1").replace(/(.)\1+/g, "$1");
  // Piotrowska, Piotrowskich, Піотровского and Piotrovsky are one family.
  return text.replace(/(.{2}[scz]k)(?:i|a|aia|oi|ei|ic|ego|ogo)$/, "$1");
}

/** All simplified forms of one word: as typed, by sound, with nasal vowels spelled out, and its Polish namesake. */
export function formy(word) {
  const lower = word.toLowerCase().replace(OLD_GENITIVE, "");
  const nasal = lower.replace(/ą(?=[bp])/g, "om").replace(/ę(?=[bp])/g, "em").replace(/ą/g, "on").replace(/ę/g, "en");
  const spelled = litery(lower);
  const sounds = new Set([dzwieki(spelled), dzwieki(litery(nasal))]);
  for (const sound of [...sounds]) if (SAME_NAME[sound]) sounds.add(SAME_NAME[sound]);
  return { litery: spelled, dzwieki: [...sounds] };
}

export function slowa(text) {
  return text
    .toLowerCase()
    .split(/[^\p{L}\p{M}\p{N}]+/u)
    .filter(Boolean);
}
