import assert from "node:assert/strict";
import { test } from "node:test";
import { formy } from "../strona/pisownia.js";
import { ocena, przygotuj, roznica, szukaj } from "../strona/szukaj.js";

const rows = [
  ["Słobodzian", "", "Kasper", "ojciec", 1887, "Gródek", 0, "u39-109", "Слободзянъ"],
  ["Słobodzian", "Gorecka", "Anna", "matka", 1887, "Gródek", 0, "u39-109", "Слободзянъ"],
  ["Slobodzian", "", "Jan", "zmarły", 1890, "Leśniowa", 1, "z12-4", "Слободзянъ"],
  ["Piotrowska", "", "Anna", "chrzestna", 1887, "Gródek", 0, "u3-2", "Бачинскихъ"],
  ["Słobodian", "", "Piotr", "świadek", 1880, "Satanów", 1, "m7-1", "Гулька"],
];
const collection = przygotuj(rows);
const keys = (query, filters) => szukaj(collection, query, filters).map((item) => item.osoby[0][7]);

const same = (...forms) => {
  const [first, ...others] = forms.map(formy);
  for (const [index, other] of others.entries()) assert.equal(ocena(other, first), 0, `${forms[0]} ${forms[index + 1]}`);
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
  same("Zając", "Zajonc", "Заіонцовъ");
  same("Dąbrowski", "Dombrowski", "Домбровскихъ");
});
test("a question in Cyrillic finds godparents and maiden names too", () => {
  assert.deepEqual(keys("Слободзян").sort(), ["m7-1", "u39-109", "z12-4"]);
  assert.deepEqual(keys("Горецкая"), ["u39-109"]);
  assert.deepEqual(keys("Каспер Слободзян")[0], "u39-109");
});
test("a surname finds both the husband's and the wife's form", () => assert.deepEqual(keys("Piotrowski"), ["u3-2"]));
test("similar spelling comes after exact", () => assert.deepEqual(keys("Słobodzian"), ["u39-109", "z12-4", "m7-1"]));
test("all words must fit one person", () => {
  assert.deepEqual(keys("Kasper Słobodzian"), ["u39-109"]);
  assert.deepEqual(keys("Kasper Gorecka"), []);
  assert.deepEqual(keys("Slobodzian Leśniowa"), ["z12-4"]);
});
test("filters", () => {
  assert.deepEqual(keys("Słobodzian", { typ: "z" }), ["z12-4"]);
  assert.deepEqual(keys("Słobodzian", { od: 1888 }), ["z12-4"]);
});
test("distance stops at the limit, short words need the exact beginning", () => {
  assert.equal(roznica("kowal", "kowel", 1), 1);
  assert.equal(roznica("kowal", "nowak", 1), 2);
  assert.equal(ocena(formy("jan"), formy("jen")), null);
  assert.equal(ocena(formy("s"), formy("slobodzian")), null);
});
test("filters alone list every fitting entry once", () => {
  assert.deepEqual(keys("", { typ: "z" }), ["z12-4"]);
  assert.equal(keys("").length, 4);
});
test("every beginning of a name finds it", () => {
  const names = ["Wojciechowski", "Julia", "Wiśniewska", "Zakrzewski", "Leszczyński", "Czerniecki", "Jastrzębski", "Grzegorz"];
  for (const name of names) {
    for (let length = 3; length <= name.length; length++) {
      assert.ok(ocena(formy(name.slice(0, length)), formy(name)) <= 1, name.slice(0, length));
    }
  }
});
test("the exact name comes first, a year and small words do not spoil the question", () => {
  const people = [["Sobkowicz", 1880], ["Sobko", 1890]].map(([name, year], index) =>
    [name, "Banas", "Jan", "ojciec", year, "Gródek", 0, `u${index}-1`, ""]);
  const small = przygotuj(people);
  const found = (query) => szukaj(small, query).map((item) => item.osoby[0][0]);
  assert.deepEqual(found("Sobko"), ["Sobko", "Sobkowicz"]);
  assert.deepEqual(found("Jan Sobko z d. Banas 1890"), ["Sobko"]);
});
