import assert from "node:assert/strict";
import { test } from "node:test";
import { ocena, prosto, przygotuj, roznica, slowa, szukaj } from "../strona/szukaj.js";

const rows = [
  ["Słobodzian", "", "Kasper", "ojciec", 1887, "Gródek", 0, "u39-109", "Слободзянъ"],
  ["Słobodzian", "Gorecka", "Anna", "matka", 1887, "Gródek", 0, "u39-109", "Слободзянъ"],
  ["Slobodzian", "", "Jan", "zmarły", 1890, "Leśniowa", 1, "z12-4", "Слободзянъ"],
  ["Piotrowska", "", "Anna", "chrzestna", 1887, "Gródek", 0, "u3-2", "Бачинскихъ"],
  ["Słobodian", "", "Piotr", "świadek", 1880, "Satanów", 1, "m7-1", "Гулька"],
];
const collection = przygotuj(rows);
const keys = (query, filters) => szukaj(collection, query, filters).map((item) => item.osoby[0][7]);

test("spelling, letter case, Polish letters and old Cyrillic do not matter", () => {
  assert.equal(prosto("SŁOBÓDZKI-Ruś"), "slobodzki rus");
  assert.deepEqual(keys("слободзян").sort(), ["u39-109", "z12-4"]);
  assert.equal(keys("slobodzian")[0], "u39-109");
});
test("a surname finds both the husband's and the wife's form", () => {
  assert.deepEqual(slowa("Piotrowski Piotrowska"), ["piotrowsk", "piotrowsk"]);
  assert.deepEqual(keys("Piotrowski"), ["u3-2"]);
});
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
test("an empty question finds nothing", () => assert.deepEqual(keys("  "), []));
