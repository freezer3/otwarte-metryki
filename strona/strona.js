import { GLOWNI, KREWNY, MIEJSCE, OSOBA, PARAFIA, PODOBNA, PODOBNE_MIEJSCE, POCZATEK, przygotujPoKolei, RAZEM, tenSamZbior, szukaj, TA_SAMA, WPIS } from "./szukaj.js";

const REPO = "https://github.com/freezer3/otwarte-metryki";
const PAGE = 50;
const STRON_W_PLIKU = 5; // pages of a book in one dane/BOOK/N.json, the same number as in metryki/buduj.py
const KINDS = { U: "chrzest", M: "ślub", Z: "zgon" };
const EVENTS = { U: ["ur.", "chrzest"], M: ["ślub", ""], Z: ["zm.", "pogrzeb"] };
const element = (id) => document.getElementById(id);
const state = { ksiegi: [], zbior: null, wczytywany: null, czeka: false, wyniki: [], pokazane: 0, dane: new Map(), nieudane: new Set() };

/** Builds a node from text only: readings come from strangers, so nothing in them becomes markup. */
function node(tag, attributes = {}, ...children) {
  const made = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) made.setAttribute(name, value);
  made.append(...children.filter((child) => child !== null && child !== ""));
  return made;
}

async function load(name, options) {
  const answer = await fetch(`dane/${name}.json`, options);
  if (!answer.ok) throw Object.assign(new Error(`${name}: ${answer.status}`), { status: answer.status });
  return answer.json();
}

const books = load("ksiegi"); // small, enough for the totals and the list

const PIECE = 30; // ms

/** Lets the page answer a tap or a key. Not setTimeout, which waits longer, in a hidden tab even a second. */
const turn = () => new Promise((done) => {
  const { port1, port2 } = new MessageChannel();
  port1.onmessage = () => done(port1.close());
  port2.postMessage(null);
}); // prettier-ignore

/** Preparing the search takes long, on a phone seconds, so it goes in pieces. In a hidden tab nobody taps and turns come rarely: there in one. */
async function prepare(entries, books) {
  const steps = przygotujPoKolei(entries, books);
  for (;;) {
    await turn();
    const end = performance.now() + PIECE;
    do {
      const { done, value } = steps.next();
      if (done) return value;
    } while (document.hidden || performance.now() < end);
  }
}

/** The search data is big and a link to one entry does without it. It loads once, or again after a failure, and then answers if somebody is waiting. */
function loadSearch() {
  state.wczytywany ??= Promise.all([load("wpisy"), books])
    // the site may have changed since the page was opened: then both files again, not from the browser cache
    .then((files) => (tenSamZbior(...files) ? files : Promise.all(["wpisy", "ksiegi"].map((name) => load(name, { cache: "reload" })))))
    .then(async (files) => {
      if (!tenSamZbior(...files)) throw new Error("wpisy.json and ksiegi.json come from two builds");
      state.zbior = await prepare(...files);
      if (state.ksiegi === files[1]) return;
      state.ksiegi = files[1];
      listBooks();
      if (!state.czeka && !location.hash) summary(); // no question was answered yet, so the totals are on the page
    })
    .then(
      () => {
        if (!state.czeka) return;
        fromAddress();
        element("stan").scrollIntoView({ block: "nearest" }); // somebody may have scrolled down the list, which is gone now
      },
      () => {
        state.wczytywany = null;
        if (!state.czeka) return;
        element("stan").textContent = "Nie udało się wczytać zbioru. Zapytaj jeszcze raz albo odśwież stronę.";
      },
    );
}

/** Is the search data here? If not, says so on the page and loads it. */
function searchReady() {
  state.czeka = !state.zbior;
  if (state.czeka) {
    element("wyniki").replaceChildren();
    element("wiecej").hidden = true;
    element("zbior").hidden = false; // something to read in the meantime
    element("stan").textContent = "Wczytuję zbiór…";
    loadSearch();
  }
  return !state.czeka;
}

/** The key names the file with the entry: u133-16 begins on page 133, so it is in BOOK/26.json. No file, no such entry. */
async function loadEntry(book, key) {
  const part = `${book.id}/${Math.floor(parseInt(key.slice(1), 10) / STRON_W_PLIKU)}`;
  if (!state.dane.has(part)) state.dane.set(part, load(part, state.nieudane.has(part) ? { cache: "reload" } : {}));
  let found;
  try {
    found = (await state.dane.get(part)).find((entry) => entry.klucz === key);
    return found;
  } catch (error) {
    if (error.status !== 404) throw error;
  } finally {
    if (!found) {
      state.dane.delete(part); // the next try asks again, and not the browser cache, which may keep a file of another build
      state.nieudane.add(part);
    }
  }
}

/** Words crossed out in the book are stored between ~~ and shown crossed out. */
const crossed = (text) => text.split("~~").map((part, index) => (index % 2 ? node("s", {}, part) : part));

const date = (iso) => (iso ? `${Number(iso.slice(8))}.${iso.slice(5, 7)}.${iso.slice(0, 4)}` : "?");
const fullName = ([, first, last, maiden]) =>
  [first, last, maiden && `z d. ${maiden}`].filter(Boolean).join(" ") || "bez nazwiska";
const ARCHIVES = "Szukaj w Archiwach";
const scanPage = (book, page, name) => name ? `https://www.szukajwarchiwach.gov.pl/skan/-/skan/${name}`
  : `https://commons.wikimedia.org/w/index.php?curid=${book.commons}&page=${page}`;
const picture = (book, page, name, width = 1280) => name ? `https://photos.szukajwarchiwach.gov.pl/${name}_max`
  : `https://commons.wikimedia.org/w/thumb.php?f=${encodeURIComponent(book.plik)}&page=${page}&w=${width}`;

/** The photograph loads only when somebody opens it, next to the text it is compared with. */
function scan(book, page, name) {
  const home = name ? ARCHIVES : "Wikimedia Commons";
  const link = node("a", { href: scanPage(book, page, name) }, `Ta strona w ${name ? "serwisie " : ""}${home}`);
  const details = node("details", { class: "skan" }, node("summary", {}, `Pokaż skan, str. ${page}`));
  details.addEventListener("toggle", () => {
    if (!details.open || details.querySelector("img")) return;
    const image = node("img", { src: picture(book, page, name), alt: `Skan strony ${page} księgi ${book.sygnatura}`, width: "1280" });
    image.addEventListener("error", () => image.replaceWith(node("p", {}, `Skan się nie wczytał. Otwórz go w ${name ? "serwisie " : ""}${home}.`)));
    details.append(node("a", { href: picture(book, page, name, book.rozkladowki ? 3840 : 1280), class: "powieksz" }, image), node("p", {}, link));
  });
  return details;
}

function wholeEntry(book, entry) {
  const [first, church] = EVENTS[entry.typ];
  const second = church && entry.skany ? "akt" : church;
  const dates = `${first} ${date(entry.data)}${second && entry.data_aktu ? `, ${second} ${date(entry.data_aktu)}` : ""}`;
  const people = entry.osoby.map((person) => {
    const details = person.slice(4).filter(Boolean).join(", ");
    return node("li", {}, node("span", { class: "rola" }, person[0]), " ", fullName(person), details ? `, ${details}` : "");
  });
  const issue = new URL(`${REPO}/issues/new`);
  issue.searchParams.set("title", `Błąd: ${book.id}/${entry.klucz}`);
  issue.searchParams.set("body", `Wpis: ${location.origin}${location.pathname}#${book.id}/${entry.klucz}\n\nJest:\nPowinno być:\n`);
  return node("div", { class: "wpis" },
    node("p", {}, [entry.miejsce, dates, `wpis ${entry.nr || "bez numeru"}`].filter(Boolean).join(" · ")),
    node("ul", { class: "osoby" }, ...people),
    entry.uwagi ? node("p", { class: "uwaga" }, `Uwaga czytającego: ${entry.uwagi}`) : null,
    node("blockquote", /[а-я]/i.test(entry.tekst.join(" ")) ? { lang: "ru" } : {}, ...entry.tekst.map((text) => node("p", {}, ...crossed(text)))),
    ...entry.str.map((page, index) => scan(book, page, entry.skany?.[index])),
    node("p", { class: "cicho" }, `Księga ${book.sygnatura}, ${book.archiwum}`),
    node("p", { class: "linki" },
      node("a", { href: `#${book.id}/${entry.klucz}` }, "Link do wpisu"),
      node("a", { href: issue.href }, "Zgłoś błąd (konto GitHub)")));
}

async function open(details, book, key) {
  if (details.dataset.loaded) return;
  details.dataset.loaded = "1";
  for (const old of details.querySelectorAll(":scope > :not(summary)")) old.remove(); // the message of a failed try
  const waiting = node("p", {}, "Wczytuję wpis…");
  details.append(waiting);
  try {
    const entry = await loadEntry(book, key);
    if (!entry) throw new Error(`${book.id}/${key} is on the list but not in its file`);
    waiting.replaceWith(wholeEntry(book, entry));
  } catch {
    delete details.dataset.loaded;
    waiting.replaceWith(node("p", {}, "Nie udało się wczytać wpisu. Zamknij i otwórz ponownie albo odśwież stronę."));
  }
}

const personName = (person) => fullName([null, person[OSOBA.imie], person[OSOBA.nazwisko], person[OSOBA.panienskie]]);

/** The entry as in dane/wpisy.json. Its people have other fields after the names, but result() reads only the names. */
const row = (book, entry) =>
  [null, entry.klucz, entry.data || entry.data_aktu || String(book.rok), entry.data_aktu, entry.miejsce, entry.margines, entry.osoby]; // prettier-ignore

/** One found entry: whose it is, then the people who answer the question when they are somebody else. */
function result({ wpis, osoby }, book = state.ksiegi[wpis[WPIS.ksiega]]) {
  const key = wpis[WPIS.klucz];
  const people = wpis[WPIS.osoby];
  const main = people.filter((person) => GLOWNI.includes(person[OSOBA.rola]));
  const others = osoby.filter((person) => !main.includes(person));
  const when = wpis[WPIS.data].length > 4 ? date(wpis[WPIS.data]) : wpis[WPIS.data];
  const born = key[0] === "u" && when !== wpis[WPIS.data] && wpis[WPIS.data] !== wpis[WPIS.dataAktu]; // else the day of baptism
  const civil = key[0] === "u" && book.jednostka; // a civil act of birth, of any confession
  const homes = new Set([wpis[WPIS.miejsce], ...osoby.map((person) => person[OSOBA.miejsce])].filter(Boolean));
  const about = [`${civil ? "urodzenie" : KINDS[key[0].toUpperCase()]}${born && !civil ? ", ur." : ""} ${when}`, [...homes].join(", "), book.parafia].filter(Boolean).join(" · ");
  const details = node("details", {},
    node("summary", {},
      node("span", { class: "kto" }, (main.length ? main : people.slice(0, 1)).map(personName).join(" i ") || wpis[WPIS.margines] || "bez nazwiska"),
      others.length ? node("span", {}, others.map((person) => [`${person[OSOBA.rola]}: ${personName(person)}`, person[OSOBA.krewny]].filter(Boolean).join(", ")).join("; ")) : null,
      node("span", { class: "gdzie" }, about)));
  details.addEventListener("toggle", () => details.open && open(details, book, key));
  return node("li", {}, details);
}

const FIELDS = { q: "pytanie", typ: "typ", od: "od", do: "do" }; // name in the address: field on the page
const HEADINGS = { [KREWNY]: "Wymieniony przy żonie albo dziecku", [MIEJSCE]: "Miejscowość o takiej nazwie", [PODOBNE_MIEJSCE]: "Miejscowość o podobnej nazwie", [PARAFIA]: "Inne miejscowości tej parafii", [RAZEM]: "Słowa pasują do różnych osób z jednego wpisu", [PODOBNA]: "Podobna pisownia" };

function more() {
  const next = state.wyniki.slice(state.pokazane, state.pokazane + PAGE);
  for (const item of next) {
    const heading = HEADINGS[item.ocena];
    if (heading && !element("wyniki").querySelector(`[data-grupa="${item.ocena}"]`)) {
      element("wyniki").append(node("li", { class: "grupa", "data-grupa": item.ocena }, heading));
    }
    element("wyniki").append(result(item));
  }
  state.pokazane += next.length;
  if (!location.hash) history.replaceState({ pokazane: state.pokazane }, ""); // Back from one entry shows as many again
  element("wiecej").hidden = state.pokazane >= state.wyniki.length;
}

function plural(count, one, few, many) {
  if (count === 1) return `1 ${one}`;
  const last = count % 10;
  const teen = count % 100 >= 12 && count % 100 <= 14;
  return `${count.toLocaleString("pl")} ${last >= 2 && last <= 4 && !teen ? few : many}`;
}

/** "ile": how many answers to show at once, more than a page after Back. */
function search(ile = PAGE) {
  const query = element("pytanie").value.trim();
  element("wyniki").replaceChildren();
  state.pokazane = 0;
  const typ = element("typ").value;
  const od = Number(element("od").value) || 0;
  const doRoku = Number(element("do").value) || 9999;
  const everything = !query && !typ && !od && doRoku === 9999;
  if (everything) {
    element("zbior").hidden = false;
    state.czeka = false;
    state.wyniki = [];
    element("wiecej").hidden = true;
    return summary();
  }
  if (!searchReady()) return;
  element("zbior").hidden = true;
  state.wyniki = szukaj(state.zbior, query, { typ, od, doRoku });
  const count = (...ranks) => state.wyniki.filter((item) => ranks.includes(item.ocena)).length;
  const parts = [
    [count(TA_SAMA, POCZATEK), ""], [count(MIEJSCE), " z\u00a0miejscowości o\u00a0tej nazwie"], [count(KREWNY), " z\u00a0imieniem przy żonie albo dziecku"],
    [count(PARAFIA), " z\u00a0innych miejscowości parafii"], [count(RAZEM), " ze\u00a0słowami u\u00a0różnych osób"],
    [count(PODOBNA, PODOBNE_MIEJSCE), " o\u00a0podobnej pisowni"],
  ].filter(([many]) => many).map(([many, about], index) => (index ? String(many) : plural(many, "wpis", "wpisy", "wpisów")) + about); // prettier-ignore
  const left = state.wyniki.pominiete.join(", ");
  element("stan").textContent = state.wyniki.length
    ? `Znaleziono ${parts.join(", ")}.` + (left ? ` Bez słów, których nie ma w zbiorze: ${left}.` : "")
    : `${query ? `Nie ma „${query}”` : "Nie ma takich wpisów"} w tym, co już przeczytane. Spróbuj samego nazwiska, krótszego jego początku albo usuń lata. Lista niżej pokazuje, które księgi są gotowe. (Nothing found. Try the surname alone.)`;
  if (!state.wyniki.length) element("zbior").hidden = false;
  do more();
  while (state.pokazane < Math.min(ile, state.wyniki.length));
}

function summary() {
  const read = state.ksiegi.filter((book) => book.wpisow);
  const entries = read.reduce((sum, book) => sum + book.wpisow, 0);
  const people = read.reduce((sum, book) => sum + book.osob, 0); // not a number when the browser kept an older ksiegi.json
  const mentions = people ? ` i ${plural(people, "wzmianka", "wzmianki", "wzmianek")} o osobach` : "";
  element("stan").textContent =
    `W zbiorze: ${plural(entries, "wpis", "wpisy", "wpisów")}${mentions}, ${plural(read.length, "księga", "księgi", "ksiąg")}.`;
}

const bookState = (book) =>
  !book.gotowe ? "czeka"
  : book.gotowe < book.grup ? `${plural(book.wpisow, "wpis", "wpisy", "wpisów")}, przeczytane ${Math.floor((100 * book.gotowe) / book.grup)}%`
  : plural(book.wpisow, "wpis", "wpisy", "wpisów"); // prettier-ignore

/** Every year of a register: "1853-1855" is 1853, 1854 and 1855. */
function latami(book) {
  const [first, last = first] = book.lata.split("-").map(Number);
  return Array.from({ length: last - first + 1 }, (_, index) => first + index);
}

/** Years without a book between the first and the last one: "1885, 1889, 1895-1905". */
function luki(years) {
  const spans = [];
  for (let year = Math.min(...years); year < Math.max(...years); year++) {
    if (years.includes(year)) continue;
    const last = spans.at(-1);
    if (last?.[1] === year - 1) last[1] = year;
    else spans.push([year, year]);
  }
  return spans.map(([from, to]) => (from === to ? from : `${from}-${to}`)).join(", ");
}

function listBooks() {
  element("ksiegi").replaceChildren();
  const parishes = new Map();
  for (const book of state.ksiegi) parishes.set(book.parafia, [...(parishes.get(book.parafia) ?? []), book]);
  for (const [parish, books] of parishes) {
    const links = books.sort((one, other) => one.rok - other.rok).map((book) =>
      node("li", {}, node("a", { href: `${REPO}/tree/main/ksiegi/${book.id}` }, book.lata), node("span", {}, bookState(book))));
    const without = books.some((book) => book.pomijamy.includes("M"))
      ? node("p", { class: "cicho" }, "Bez ślubów, bo są już w ", node("a", { href: "https://geneteka.genealodzy.pl/" }, "Genetece"), ".")
      : null;
    const gaps = books.some((book) => book.gotowe) ? luki(books.flatMap(latami)) : "";
    const missing = gaps
      ? node("p", { class: "cicho" }, `Nie ma tu lat ${gaps}. Część z\u00a0nich może mieć `, node("a", { href: "https://geneteka.genealodzy.pl/" }, "Geneteka"), ".")
      : null;
    element("ksiegi").append(...[node("h3", {}, parish), without, missing, node("ul", { class: "lata" }, ...links)].filter(Boolean));
  }
}

/** The book and the key of the entry named in the address, or null. */
function fromLink() {
  let address = "";
  try {
    address = decodeURIComponent(location.hash.slice(1));
  } catch {
    // a broken address is the same as none
  }
  const [id, key] = address.split("/");
  return id && key ? [id, key] : null;
}

/** Shows what the address names: one entry, or the search when there is no entry in it. */
async function fromAddress() {
  const link = fromLink();
  if (!link) return search(history.state?.pokazane);
  const [id, key] = link;
  const asked = location.hash;
  state.czeka = false;
  element("wiecej").hidden = true;
  element("wyniki").replaceChildren();
  element("stan").textContent = "Wczytuję wpis…";
  const book = state.ksiegi.find((candidate) => candidate.id === id);
  let entry;
  let missing = "Nie ma takiego wpisu. Mógł dostać nowy numer po poprawce, poszukaj go po nazwisku.";
  try {
    entry = book && (await loadEntry(book, key));
  } catch {
    missing = "Nie udało się wczytać wpisu. Odśwież stronę.";
  }
  if (location.hash !== asked) return; // somebody has gone elsewhere in the meantime
  element("zbior").hidden = Boolean(entry);
  if (!entry) {
    element("stan").textContent = missing;
    return;
  }
  element("wyniki").replaceChildren(result({ wpis: row(book, entry), osoby: [] }, book));
  element("wyniki").querySelector("details").open = true;
  element("stan").textContent = "Jeden wpis z linku";
}

/** Puts the question from the address on the page. At the start it leaves alone what somebody has already typed. */
function fillFields(start) {
  const asked = new URLSearchParams(location.search);
  for (const [name, field] of Object.entries(FIELDS)) {
    if (!start || asked.has(name)) element(field).value = asked.get(name) ?? "";
  }
}

/** A new question replaces the single entry that a link opened. The address keeps it, so it can be sent to somebody. */
function ask() {
  const asked = new URLSearchParams();
  for (const [name, field] of Object.entries(FIELDS)) if (element(field).value) asked.set(name, element(field).value);
  const address = location.pathname + (String(asked) ? `?${asked}` : "");
  if (location.hash) history.pushState(null, "", address);
  else history.replaceState(null, "", address);
  if (state.ksiegi.length) search();
}

async function start() {
  let timer = 0;
  fillFields(true); // before the data loads, so nothing typed in the meantime is lost
  element("szukaj").addEventListener("submit", (event) => {
    event.preventDefault();
    clearTimeout(timer);
    ask();
  });
  element("szukaj").addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(ask, 250);
  });
  element("szukaj").addEventListener("focusin", loadSearch);
  if (location.search && !fromLink()) loadSearch(); // somebody waits for answers, so not after the books
  try {
    state.ksiegi = await books;
  } catch {
    element("stan").textContent = "Nie udało się wczytać zbioru. Odśwież stronę.";
    return;
  }
  listBooks();
  element("wiecej").addEventListener("click", more);
  addEventListener("hashchange", fromAddress);
  addEventListener("popstate", () => {
    fillFields(false);
    fromAddress();
  });
  fromAddress();
  if (!fromLink()) requestAnimationFrame(() => setTimeout(loadSearch)); // after the list is on the screen, because reading the search data holds the page
}

start();
