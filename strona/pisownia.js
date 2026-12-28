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
// Forms of one first name. The first one is the Polish form used in our lists.
const SAME_NAMES = [
  ["Jan", "Иван", "Іоаннъ", "John", "Johann"], ["Józef", "Осип", "Іосиф", "Joseph"], ["Józefa", "Осипа", "Іосифа"],
  ["Piotr", "Петр", "Peter"], ["Paweł", "Павел", "Paul"], ["Michał", "Михаил", "Michael"], ["Jakub", "Яков", "Jacob", "James"],
  ["Andrzej", "Андрей", "Andrew"], ["Grzegorz", "Григорий", "Gregory"], ["Mikołaj", "Николай", "Nicholas", "Nicolas"],
  ["Szczepan", "Степан", "Stefan", "Stephen", "Steven"], ["Mateusz", "Матвей", "Маттей", "Matthew"], ["Maciej", "Матвій", "Матяш", "Matthias"],
  ["Bartłomiej", "Варфоломей", "Bartholomew"], ["Tomasz", "Фома", "Thomas"], ["Wawrzyniec", "Лаврентий", "Lawrence"],
  ["Błażej", "Влас", "Власий", "Blaise"], ["Bazyli", "Василий", "Basil"], ["Wojciech", "Войцѣх", "Адальберт", "Adalbert", "Albert"],
  ["Kasper", "Каспер", "Госпер", "Гаспар", "Casper"], ["Franciszek", "Франц", "Франциск", "Francis", "Frank"], ["Franciszka", "Франциска", "Frances"],
  ["Antoni", "Антон", "Антоній", "Anthony"], ["Wincenty", "Викентий", "Vincent"], ["Ignacy", "Игнатій", "Ignatius"], ["Szymon", "Семен", "Симеон", "Simon"],
  ["Kazimierz", "Казимір", "Casimir"], ["Karol", "Карл", "Charles"], ["Łukasz", "Лука", "Luke"], ["Marek", "Марк", "Mark"], ["Jerzy", "Георгій", "Юрій", "George"],
  ["Teodor", "Федор", "Theodore"], ["Filip", "Филипп", "Philip"], ["Aleksander", "Александр", "Alexander"], ["Ludwik", "Людовик", "Louis"], ["Stanisław", "Станіслав", "Stanley"],
  ["Dymitr", "Дмитрій"], ["Eliasz", "Илья"], ["Tymoteusz", "Тимофей"], ["Hieronim", "Іеронимъ", "Jerome"], ["Krzysztof", "Христофор", "Christopher"],
  ["Anna", "Ганна", "Анна", "Ann", "Hannah"], ["Katarzyna", "Екатерина", "Катерина", "Catherine", "Katherine"], ["Maria", "Марія", "Mary"],
  ["Marianna", "Маріанна", "Marianne"], ["Elżbieta", "Елисавета", "Elizabeth"], ["Helena", "Елена", "Гелена", "Helen", "Ellen"], ["Barbara", "Варвара"],
  ["Agnieszka", "Агнія", "Agnes"], ["Małgorzata", "Маргарита", "Margaret"], ["Zofia", "Софія", "Sophie", "Sophia"], ["Ewa", "Eve"], ["Agata", "Агафія"],
  ["Tekla", "Фекла", "Thecla"], ["Teofila", "Феофила"], ["Dorota", "Дорофея", "Dorothy"], ["Justyna", "Устина", "Justine"], ["Weronika", "Veronica"],
  ["Zając", "Заєць", "Заяц"],
  ["Marcin", "Martin", "Мартинъ"], ["Wiktoria", "Victoria"], ["Teresa", "Theresa"], ["Karolina", "Caroline"], ["Kacper", "Kasper"],
  ["Satanów", "Сатанів"], ["Gródek", "Gródku", "Gródka", "Городок", "Городку", "Horodok"], ["Księdzowa", "Księża", "Ксендзова"], ["Krzemienna", "Кремінна", "Кременная", "Кременной"], ["Porzecze", "Поріччя", "Порѣчье"],
  ["Żyszczyńce", "Жищинці"], ["Zawadyńce", "Завадинці"], ["Bedrychowce", "Bedrykowce", "Бедриківці"], ["Ludwipol", "Людвипіль"],
  ["Nowosiółka", "Nowosiółki", "Новосілка"], ["Papiernia", "Папірня"], ["Czarnowody", "Чорноводи"], ["Łysowody", "Лисоводи"],
]; // prettier-ignore

// The registers name a family in the genitive: "Слободзяновъ", "of the Słobodzians".
const OLD_GENITIVE = /(?<=.{3})(?:ов|ев|ых|их)ъ$/;

/** Small letters, no Polish signs, Cyrillic turned into Latin. Close to what was typed, so beginnings still fit. */
export function litery(word) {
  if (/^[a-z]*$/.test(word)) return word;
  const latin = [...word.toLowerCase()].map((letter) => CYRILLIC[letter] ?? letter).join("");
  return latin.normalize("NFD").replace(/\p{M}/gu, "").replace(/ł/g, "l");
}

/** One letter for one sound: rz, ж and zh are the same, so are w and v, ch and х. */
function dzwieki(word) {
  let text = word.replace(/(.{2}[sc])cy$/, "$1ki"); // Rudniccy, Żyłowscy
  for (const [pattern, letter] of LATIN) text = text.replace(pattern, letter);
  text = text.replace(/(.)\1+/g, "$1").replace(/ie/g, "e").replace(/li([aou])/g, "l$1").replace(/(.)\1+/g, "$1");
  // Piotrowska, Piotrowskich, Піотровского and Piotrovsky are one family.
  return text.replace(/(.{2}[scz]k)(?:i|a|aia|oi|ei|ic|ego|ogo)$/, "$1");
}

const POLISH = new Map(SAME_NAMES.flatMap(([first, ...others]) => others.map((form) => [dzwieki(litery(form)), dzwieki(litery(first))])));

/** All simplified forms of one word: as typed, by sound, with nasal vowels spelled out, and its Polish namesake. */
export function formy(word) {
  const lower = word.toLowerCase().replace(OLD_GENITIVE, "");
  const nasal = lower.replace(/ą(?=[bp])/g, "om").replace(/ę(?=[bp])/g, "em").replace(/ą/g, "on").replace(/ę/g, "en");
  const spelled = litery(lower);
  const spellings = new Set([spelled, litery(nasal), litery(lower.replace(/ó/g, "u"))]);
  const sounds = new Set(Array.from(spellings, dzwieki));
  for (const sound of [...sounds]) if (POLISH.has(sound)) sounds.add(POLISH.get(sound));
  // Baranówna, Baranowa, Baranowie and Баранова belong to the Baran family, which the lists give as Baran.
  const family = spelled.match(/^(.{3,}?)(?:owna|ownej|owa|owej|owie|ow)$/);
  return { litery: spelled, dzwieki: [...sounds], rodzina: family ? dzwieki(family[1]) : null };
}

/** What a Polish name in the genitive may be in the nominative: Pawła gives Paweł, Franciszka gives Franciszek. */
export function mianownik(word) {
  const endings = [[/ego$/, "y"], [/ego$/, "i"], [/ego$/, ""], [/ńca$/, "niec"], [/ca$/, "iec"], [/ka$/, "ek"], [/ła$/, "eł"], [/ra$/, "er"], [/a$/, ""],
    [/ii$/, "ia"], [/y$/, "a"], [/i$/, "a"]]; // prettier-ignore
  const found = endings.filter(([ending]) => ending.test(word)).map(([ending, instead]) => word.replace(ending, instead));
  return found.length ? found : [word];
}

export function slowa(text) {
  return text
    .toLowerCase()
    .split(/[^\p{L}\p{M}\p{N}]+/u)
    .filter(Boolean);
}
