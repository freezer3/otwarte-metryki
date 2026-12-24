import assert from "node:assert/strict";
import { test } from "node:test";
import { slowa } from "../strona/pisownia.js";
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

const same = (...forms) => assert.equal(new Set(forms.map((form) => slowa(form).join(" "))).size, 1, forms.map(slowa).join(" | "));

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
  assert.equal(ocena("jan", "jen"), null);
  assert.equal(ocena("s", "slobodzian"), null);
});
test("filters alone list every fitting entry once", () => {
  assert.deepEqual(keys("", { typ: "z" }), ["z12-4"]);
  assert.equal(keys("").length, 4);
});
