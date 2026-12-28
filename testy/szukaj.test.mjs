import assert from "node:assert/strict";
import { test } from "node:test";
import { formy, mianownik } from "../strona/pisownia.js";
import { daty, ocena, PODOBNA, KREWNY, MIEJSCE, POCZATEK, PARAFIA, PODOBNE_MIEJSCE, przygotuj, przygotujPoKolei, RAZEM, tenSamZbior, roznica, szukaj, TA_SAMA } from "../strona/szukaj.js";

const books = [{ parafia: "Gródek Podolski, rzymskokatolicka" }, { parafia: "Satanów, rzymskokatolicka" }];
const entries = [
  [0, "u39-109", "1887-03-25", "1887-03-29", "Gródek", "Слободзянъ", [
    ["dziecko", "Wincenty", "Słobodzian", "", ""], ["ojciec", "Kasper", "Słobodzian", "", ""],
    ["matka", "Anna", "Słobodzian", "Gorecka", ""], ["chrzestna", "Tekla", "Baran", "", "Ludwipol"]]],
  [1, "z12-4", "1890-05-01", "1890-05-03", "Leśniowa", "Слободзянъ", [["zmarły", "Jan", "Slobodzian", "", ""]]],
  [0, "u3-2", "1887-01-01", "", "Gródek", "Бачинскихъ", [
    ["dziecko", "Marianna", "Baczyńska", "", ""], ["chrzestna", "Anna", "Piotrowska", "", ""]]],
  [1, "m7-1", "1880", "", "Satanów", "Гулька", [
    ["pan młody", "Piotr", "Gulka", "", "Kupin"], ["świadek", "Piotr", "Słobodian", "", ""]]],
]; // prettier-ignore
const collection = przygotuj(entries, books);
const answers = (query, filters) => szukaj(collection, query, filters);
const keys = (query, filters) => answers(query, filters).map(({ wpis }) => wpis[1]);
const same = (...forms) => {
  const [first, ...others] = forms.map(formy);
  for (const [index, other] of others.entries()) assert.equal(ocena(other, first), TA_SAMA, `${forms[0]} ${forms[index + 1]}`);
};

test("one name in Polish, Russian, Ukrainian and English letters", () => {
  same("Słobodzian", "slobodzian", "SŁOBODZIAN", "Слободзянъ", "Slobodzian");
  same("Wojtowicz", "Войтовичъ", "Voitovich", "Woitowicz");
  same("Czajkowski", "Czajkowska", "Чайковскихъ", "Чайковскій", "Chaikovsky");
  same("Rudnicki", "Rudnitsky", "Рудницкая", "Рудницкого");
  same("Siwiec", "Сивецъ", "Sivec");
  same("Żyłowski", "Zhylovsky", "Жиловскій");
  same("Jan", "Иванъ", "Іван", "Iwan", "John");
  same("Józef", "Осипъ", "Іосифъ", "Joseph");
  same("Kasper", "Каспер", "Госперъ");
  same("Gródek", "Городок", "Horodok");
  same("Szczepan", "Степанъ", "Stefan");
  same("Franciszek", "Францъ");
  same("Mateusz", "Матвѣй", "Matthew");
  same("Tomasz", "Ѳома", "Thomas");
  same("Barbara", "Варвара");
  same("Katarzyna", "Екатерина", "Catherine");
  same("Anna", "Ганна");
  same("Marcin", "Martin", "Мартинъ");
  same("Rozalia", "Розалія", "Розалия");
  same("Rudnicki", "Rudniccy");
  same("Zając", "Zajonc", "Заіонцовъ", "Заєць");
  same("Król", "Krul", "Круль");
  same("Krzemienna", "Кремінна", "Кременная");
  same("Dąbrowski", "Dombrowski", "Домбровскихъ");
});
test("every beginning of a name finds it", () => {
  const names = ["Wojciechowski", "Julia", "Wiśniewska", "Zakrzewski", "Leszczyński", "Czerniecki", "Jastrzębski", "Grzegorz"];
  for (const name of names) {
    for (let length = 3; length <= name.length; length++) {
      assert.ok(ocena(formy(name.slice(0, length)), formy(name)) <= POCZATEK, name.slice(0, length));
    }
  }
});
test("distance stops at the limit, short words need the exact beginning", () => {
  assert.equal(roznica("kowal", "kowel", 1), 1);
  assert.equal(roznica("kowal", "nowak", 1), 2);
  assert.equal(roznica("kowal", "nowak", 2), 2);
  assert.equal(roznica("wisniewski", "wiszniewsk", 2), 2);
  assert.equal(ocena(formy("jan"), formy("jen")), null);
});
test("a Cyrillic question finds names, maiden names and godparents", () => {
  assert.deepEqual(keys("Слободзян"), ["u39-109", "z12-4", "m7-1"]);
  assert.deepEqual(keys("Горецкая"), ["u39-109"]);
  assert.deepEqual(keys("Баран"), ["u39-109"]);
});
test("a surname finds both the husband's and the wife's form", () => assert.deepEqual(keys("Piotrowski"), ["u3-2"]));
test("a form with -ówna, -owa or -owie finds the family, after exact answers", () => {
  for (const asked of ["Baranówna", "Baranowa", "Baranowie", "Баранова"]) {
    assert.equal(ocena(formy(asked), formy("Baran")), POCZATEK, asked);
  }
  assert.equal(ocena(formy("Baranowa"), formy("Baranowa")), TA_SAMA);
  assert.equal(ocena(formy("Nowa"), formy("Nowak")), POCZATEK);
});
test("exact spelling first, then similar", () => {
  assert.deepEqual(answers("Słobodzian").map((answer) => answer.ocena), [TA_SAMA, TA_SAMA, PODOBNA]);
  const small = przygotuj([
    [0, "u1-1", "1880", "", "", "", [["ojciec", "Jan", "Sobkowicz", "Banas", ""]]],
    [0, "u2-1", "1890", "", "", "", [["ojciec", "Jan", "Sobko", "Banas", ""]]],
  ], books); // prettier-ignore
  const found = (query) => szukaj(small, query).map(({ wpis }) => wpis[1]);
  assert.deepEqual(found("Sobko"), ["u2-1", "u1-1"]);
  assert.deepEqual(found("Jan Sobko z d. Banas 1890"), ["u2-1"]);
});
test("a surname fits together with a first name, an initial, the parish or the person's own village", () => {
  assert.deepEqual(answers("Kasper Słobodzian")[0].osoby.map((person) => person[1]), ["Kasper"]);
  assert.deepEqual(answers("K. Słobodzian")[0].osoby.map((person) => person[1]), ["Kasper"]);
  assert.deepEqual(keys("Z. Słobodzian"), []);
  assert.deepEqual(keys("rodzina Gulka"), ["m7-1"]);
  assert.equal(keys("Słobodzian Gródek Podolski")[0], "u39-109");
  assert.equal(keys("Słobodzian Satanów")[0], "z12-4");
  assert.deepEqual(keys("Gulka Kupin"), ["m7-1"]);
});
test("words spread over people of one entry count, after one person who fits all", () => {
  const [couple] = answers("Kasper Słobodzian Gorecka");
  assert.equal(couple.wpis[1], "u39-109");
  assert.equal(couple.ocena, RAZEM);
  assert.deepEqual(couple.osoby.map((person) => person[1]), ["Wincenty", "Kasper", "Anna"]);
  assert.deepEqual(keys("Kasper Slobodzian Leśniowa"), []);
});
test("the surname in the margin belongs to the family, not to godparents", () => {
  assert.deepEqual(answers("Anna Bachynska").map((answer) => answer.ocena), [RAZEM]);
});
test("years and dates", () => {
  assert.deepEqual(keys("25.03.1887"), ["u39-109"]);
  assert.deepEqual(keys("1887-03-29"), ["u39-109"]);
  assert.deepEqual(keys("Słobodzian 1889-1891"), ["z12-4"]);
  assert.deepEqual(keys("Słobodzian 1889\u20131891"), ["z12-4"]);
  assert.deepEqual(keys("1880"), ["m7-1"]);
  assert.deepEqual(daty("Baran 5.3.1887").spans, [["1887-03-05", "1887-03-05"]]);
});
test("the village comes before the rest of its parish", () => {
  const [town, village] = ["Gródek", "Kupin"].map((place, index) =>
    [0, `z${index}-1`, `188${index}-01-01`, "", place, "", [["zmarły", "Jan", "Mazur", "", ""]]]); // prettier-ignore
  const parish = przygotuj([village, town], books);
  const found = (query) => szukaj(parish, query).map(({ wpis, ocena: rank }) => [wpis[4], rank]);
  assert.deepEqual(found("Mazur Gródek"), [["Gródek", TA_SAMA], ["Kupin", PARAFIA]]);
  assert.deepEqual(found("Mazur Gródek Podolski"), [["Gródek", TA_SAMA], ["Kupin", PARAFIA]]);
  assert.deepEqual(found("Mazur Kupin"), [["Kupin", TA_SAMA]]);
});
test("an entry without people is found by its margin and place", () => {
  const cut = przygotuj([[0, "u9-1", "1881", "", "Kupin", "Новакъ", []]], books);
  for (const query of ["Nowak", "Kupin", "Gródek"]) assert.deepEqual(szukaj(cut, query).map(({ osoby }) => osoby), [[]], query);
});
test("a surname that looks like the parish name never brings the whole parish", () => {
  const people = ["Mazur", "Grodzki", "Gudek", "Podolak"].map((name, index) =>
    [0, `z${index}-1`, `188${index}-01-01`, "", index ? "Kupin" : "Gródek", "", [["zmarły", "Jan", name, "", ""]]]); // prettier-ignore
  const parish = przygotuj(people, books);
  const found = (query) => szukaj(parish, query).map(({ wpis }) => wpis[6][0][2]);
  for (const name of ["Grodzki", "Gudek", "Podolak"]) assert.deepEqual(found(name), [name]);
  assert.deepEqual(found("Podolski"), ["Podolak"]);
  const other = przygotuj([[0, "z1-1", "1881", "", "Bedrychowce", "", [["zmarły", "Jan", "Mazur", "", ""]]],
    [0, "z2-1", "1881", "", "Kupin", "", [["zmarły", "Jan", "Bedrykowski", "", ""]]]], books); // prettier-ignore
  assert.equal(szukaj(other, "Mazur Bedrykowce").length, 1);
});
test("an entry is found by a word from every place, however long the question", () => {
  const one = przygotuj([[1, "u1-1", "1881", "", "Leśniowa", "Гулька", [["matka", "Tekla", "Baran", "Mazur", "Kupin", "żona Pawła"]]]], books);
  const places = { first: "Tekla", surname: "Baran", maiden: "Mazur", margin: "Gulka", home: "Kupin", village: "Leśniowa", parish: "Satanów", relative: "Paweł" };
  for (const [place, word] of Object.entries(places)) assert.equal(szukaj(one, word).length, 1, place);
  assert.equal(szukaj(one, "Baran ".repeat(300)).length, 1);
});
test("words for the kind of entry work as a filter", () => {
  for (const word of ["zgon", "ZGONU", "zmarł", "zmarl", "zmarła", "pogrzeb"]) assert.deepEqual(keys(`Słobodzian ${word}`), ["z12-4"], word);
  for (const word of ["ślub", "slub", "małżeństwo", "malzenstwa"]) assert.deepEqual(keys(`Gulka ${word}`), ["m7-1"], word);
  for (const words of ["Baran urodzenia", "Baran ur. 1887", "metryka chrztu Baran", "Baran w Gródku"]) assert.deepEqual(keys(words), ["u39-109"], words);
  assert.deepEqual(keys("Słobodzian zgon"), ["z12-4"]);
  assert.deepEqual(keys("Gulka ślub wieś Kupin"), ["m7-1"]);
});
test("rough years", () => {
  assert.deepEqual(daty("Baran ok. 1885").spans, [["1882", "1888-99"]]);
  assert.deepEqual(daty("Baran 1880-90").spans, [["1880", "1890-99"]]);
  assert.deepEqual(daty("Baran 1887-03-29").spans, [["1887-03-29", "1887-03-29"]]);
  for (const years of ["1887 r.", "1887r", "lata 1886-1887", "w 1887 r."]) assert.deepEqual(keys(`Baran ${years}`), ["u39-109"], years);
  assert.deepEqual(keys("Baran w. Gródek"), ["u39-109"]);
  assert.deepEqual(keys("death Słobodzian około 1889"), ["z12-4"]);
});
test("people of that name come before people of a village of that name", () => {
  const people = [["Jan", "Mazur", "Słobódka Oleksiniecka"], ["Jan", "Słobodzian", "Kupin"], ["Ewa", "Kuźmiński", "Kupin"], ["Ewa", "Baran", "Słobódka Kuźmińska"]];
  const mixed = przygotuj(people.map(([first, last, place], index) =>
    [0, `z${index}-1`, `188${index}-01-01`, "", place, "", [["zmarły", first, last, "", ""]]]), books); // prettier-ignore
  const found = (query) => szukaj(mixed, query).map(({ wpis, ocena: rank }) => [wpis[6][0][2], rank]);
  assert.deepEqual(found("Slobodian"), [["Słobodzian", PODOBNA], ["Mazur", PODOBNE_MIEJSCE], ["Baran", PODOBNE_MIEJSCE]].slice(0, found("Slobodian").length));
  assert.deepEqual(found("Kuźmiński"), [["Kuźmiński", TA_SAMA], ["Baran", MIEJSCE]]);
  assert.deepEqual(found("Słobódka Kuźmińska"), [["Baran", MIEJSCE]]);
});
test("a word nobody has here is left out and named", () => {
  const found = answers("Kasper Slobodzian Horodok, Podilia");
  assert.deepEqual(found.map(({ wpis }) => wpis[1]), ["u39-109"]);
  assert.deepEqual(found.pominiete, ["podilia"]);
  for (const query of ["Kremer", "Anna Kremer", "Kremer Gródek"]) assert.deepEqual(keys(query), [], query);
});
test("a man named only beside his wife is found", () => {
  const wife = przygotuj([[0, "u1-1", "1881", "", "Kupin", "", [
    ["dziecko", "Jan", "Mazur", "", ""], ["chrzestna", "Petronela", "Rudnicka", "", "", "żona Stanisława"]]]], books); // prettier-ignore
  const [found] = szukaj(wife, "Stanisław Rudnicki");
  assert.equal(found.ocena, KREWNY);
  assert.deepEqual(found.osoby.map((person) => person[1]), ["Petronela"]);
  assert.equal(szukaj(wife, "Rudnicki syn Jana").length, 1);
  assert.deepEqual(szukaj(wife, "Stanisława Rudnicki").pominiete, ["stanisława"]);
  const cases = {
    Franciszka: "Franciszek", Pawła: "Paweł", Wincentego: "Wincenty", Ignacego: "Ignacy", Wawrzyńca: "Wawrzyniec", Aleksandra: "Aleksander",
    Kaspra: "Kasper", Bazylego: "Bazyli", Antoniego: "Antoni", Marka: "Marek", Michała: "Michał", Andrzeja: "Andrzej", Anny: "Anna", Marii: "Maria",
  }; // prettier-ignore
  for (const [genitive, name] of Object.entries(cases)) assert.ok(mianownik(genitive).includes(name), genitive);
});
test("small words count without Polish signs too, and a village beats a likeness of a name", () => {
  assert.deepEqual(keys("Gulka wies Kupin"), ["m7-1"]);
  assert.deepEqual(keys("corka Gulka"), ["m7-1"]);
  const town = przygotuj([[0, "z1-1", "1881", "", "Gródek", "", [["zmarły", "Jan", "Godek", "", ""]]]], books);
  assert.equal(szukaj(town, "Godek Gródek")[0].ocena, TA_SAMA);
});
test("months in words", () => {
  for (const query of ["25 marca 1887", "25 Mar 1887", "March 25, 1887", "25 марта 1887", "25 березня 1887"]) {
    assert.deepEqual(daty(`Baran ${query}`).spans, [["1887-03-25", "1887-03-25"]], query);
  }
  assert.deepEqual(daty("Baran marzec 1887").spans, [["1887-03", "1887-03-99"]]);
  for (const query of ["Baran Jan 1882", "Baran jan 1882", "Baran Marta 1887", "Jan Marzec 1887", "Baran Jan 1880-1890"]) {
    assert.match(daty(query).spans[0].join(), /^\d{4},\d{4}-99$/, query);
  }
  assert.deepEqual(daty("Marzec 1887").spans, [["1887", "1887-99"]]);
  const names = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"];
  const russian = ["января", "февраля", "марта", "апрѣля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"];
  const english = ["Jan", "Feb", "Mar", "April", "May", "June", "Jul", "August", "Sept", "October", "Nov", "December"];
  const ukrainian = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"];
  for (const list of [names, russian, english, ukrainian]) {
    list.forEach((name, index) => {
      const day = `1887-${String(index + 1).padStart(2, "0")}-05`;
      assert.deepEqual(daty(`Baran 5 ${name} 1887`).spans, [[day, day]], name);
    });
  }
});
test("years in words", () => {
  const years = (query) => daty(query).spans.flat();
  for (const query of ["od 1882 do 1886", "1882 do 1886", "między 1882 a 1886", "from 1882 to 1886", "1886-1882"]) {
    assert.deepEqual(years(query), ["1882", "1886-99"], query);
  }
  for (const query of ["ok. 1885", "około roku 1885", "circa 1885", "c. 1885", "około 1885r."]) assert.deepEqual(years(query), ["1882", "1888-99"], query);
  for (const query of ["przed 1885", "przed rokiem 1885", "do 1885", "do roku 1885", "until 1885"]) {
    assert.deepEqual(years(query), ["0000", "1885-99"], query);
  }
  for (const query of ["od 1885", "od 1885 roku", "since 1885", "po 1885"]) assert.deepEqual(years(query), ["1885", "9999-99"], query);
  assert.deepEqual(years("1882\u20141886"), ["1882", "1886-99"]);
  assert.deepEqual(years("after 1885"), ["1885", "9999-99"]);
  assert.deepEqual(years("1880s"), ["1880", "1889-99"]);
  assert.deepEqual(years("1885/86"), ["1885", "1886-99"]);
});
test("a surname after a year keeps its first letter, odd ranges still work", () => {
  for (const [query, left] of [["1887 Różycki", "Różycki"], ["1881-1890 Rębacz", "Rębacz"], ["1887 г. Баран", "Баран"]]) {
    assert.equal(daty(query).text.trim(), left);
  }
  assert.deepEqual(daty("1890-1885").spans, [["1885", "1890-99"]]);
  assert.deepEqual(daty("1887-03").spans, [["1887", "1887-99"]]);
  assert.deepEqual(daty("ok. 1885-1890").spans, [["1882", "1893-99"]]);
});
test("a surname that is also a common word is searched as a name", () => {
  const born = przygotuj([[0, "z1-1", "1881", "", "Kupin", "", [["zmarły", "Jan", "Born", "", ""]]], ...entries], books);
  assert.deepEqual(szukaj(born, "Born").map(({ wpis }) => wpis[1]), ["z1-1"]);
  assert.deepEqual(keys("Son"), []);
  assert.deepEqual(keys("zgony"), ["z12-4"]);
});
test("filters, also without any word", () => {
  assert.deepEqual(keys("Słobodzian", { typ: "z" }), ["z12-4"]);
  assert.deepEqual(keys("Słobodzian", { od: 1888 }), ["z12-4"]);
  assert.deepEqual(keys("", { typ: "z" }), ["z12-4"]);
  assert.equal(keys("").length, 4);
});
test("entries of another build than the list of books are noticed", () => {
  const counted = (...counts) => counts.map((wpisow) => ({ wpisow }));
  assert.ok(tenSamZbior(entries, counted(2, 2)));
  assert.ok(!tenSamZbior(entries, counted(0, 2, 2)));
  assert.ok(!tenSamZbior(entries, counted(2, 2, 0).slice(0, 1)));
});

test("preparing stops after every entry, so the page is never held for long", () => {
  assert.equal([...przygotujPoKolei(entries, books)].length, entries.length);
});
