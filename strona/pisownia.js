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
  nikolai: "mikolai", nicolas: "mikolai", iakow: "iakub", iacob: "iakub", stepan: "scepan", stefan: "scepan",
  ekaterina: "katazina", katerina: "katazina", gelena: "elena", gelen: "elena", elisaweta: "elzbeta", elizabet: "elzbeta",
  anton: "antoni", wikenti: "wincenti", wincent: "wincenti", gosper: "kasper", kaspar: "kasper", franc: "franciska",
  mariana: "maria", mari: "maria", wasili: "wasil", gorodok: "grodek", gorodek: "grodek",
}; // prettier-ignore

// The registers name a family in the genitive: "Слободзяновъ", "of the Słobodzians".
const OLD_GENITIVE = /(?<=.{3})(?:ов|ев|ых|их)ъ$/;

/** Letters only: small, without Polish or Cyrillic signs, one letter for one sound. */
export function prosto(word) {
  const nominative = word.toLowerCase().replace(OLD_GENITIVE, "");
  let text = [...nominative].map((letter) => CYRILLIC[letter] ?? letter).join("");
  text = text.normalize("NFD").replace(/\p{M}/gu, "").replace(/ł/g, "l");
  for (const [pattern, letter] of LATIN) text = text.replace(pattern, letter);
  text = text.replace(/ie/g, "e").replace(/li([aou])/g, "l$1").replace(/(.)\1+/g, "$1");
  return SAME_NAME[text] ?? text;
}

/** Endings of -ski and -cki surnames: Piotrowska, Piotrowskich, Піотровского, Piotrovsky are one family. */
const rdzen = (word) => word.replace(/(.{2}[scz]k)(?:i|a|aia|oi|ei|ic|ego|ogo)$/, "$1");

export function slowa(text) {
  return text
    .split(/[^\p{L}\p{M}\p{N}]+/u)
    .filter(Boolean)
    .map((word) => rdzen(prosto(word)))
    .filter(Boolean);
}
