// test_strona.py puts this into the page: it asks while the search data fails, reloads, asks before the data comes, then opens an entry twice, and at last comes by a link.
(() => {
  const bledy = JSON.parse(sessionStorage.getItem("bledy") ?? "[]");
  const zapisz = (error) => {
    bledy.push(String(error));
    sessionStorage.setItem("bledy", JSON.stringify(bledy));
  };
  addEventListener("error", (event) => event.message && zapisz(event.message));
  addEventListener("unhandledrejection", (event) => zapisz(event.reason));

  const pause = (ms) => new Promise((done) => setTimeout(done, ms));
  const until = async (what, ready) => {
    for (let tries = 0; tries < 150; tries++) {
      if (ready()) return;
      await pause(100);
    }
    throw new Error(`${what} never appeared`);
  };
  const field = (id) => document.getElementById(id);
  const answers = () => document.querySelectorAll("#wyniki details");
  const question = () => ["pytanie", "typ", "od", "do"].map((id) => field(id).value);
  const parts = (details) => [...details.querySelectorAll(":scope > :not(summary)")].map((part) => part.textContent);

  const status = () => field("stan").textContent;
  const typed = () => field("pytanie").dispatchEvent(new Event("input", { bubbles: true }));

  // The search data comes only after release().
  const first = sessionStorage.getItem("seen") === null;
  const linked = location.search && location.hash;
  let searchLoads = false;
  const realFetch = window.fetch;
  let release, searchAsked;
  let failures = 0;
  let late;
  const held = new Promise((done) => (release = done));
  const inParallel = new Promise((done) => (searchAsked = done));
  window.fetch = async (name, ...rest) => {
    if (name === "dane/wpisy.json") {
      searchLoads = true;
      searchAsked();
      await held;
    }
    if (name === "dane/wies-1887/199.json") await new Promise((done) => (late = done));
    const answer = await realFetch(name, ...rest);
    if (!answer.ok) failures++;
    if (first || linked || name !== "dane/ksiegi.json" || rest[0]) return answer;
    await inParallel; // with a question in the address the search data does not wait for the books
    return Response.json([{ id: "inna-1880", parafia: "Inna", lata: "1880", rok: 1880, pomijamy: "" }, ...(await answer.json()).map((book) => ({ ...book, osob: undefined }))]); // the file of an older build, until asked for past the cache
  };

  // Counts how often preparing the search lets the page answer, when every look at the clock takes that long.
  const countTurns = (hidden, ms) => {
    let clock = 0;
    let turns = 0;
    performance.now = () => (clock += ms);
    Object.defineProperty(document, "hidden", { get: () => hidden });
    const Channel = MessageChannel;
    window.MessageChannel = function () {
      turns++;
      return new Channel();
    };
    return () => turns;
  };

  const ask = async () => {
    await until("the totals", () => status().startsWith("W zbiorze"));
    const seen = { bez_wyszukiwarki: [status(), document.querySelectorAll("#ksiegi h3").length] };
    const turns = countTurns(false, 1);
    release();
    await until("the first failure", () => failures);
    await pause(200);
    seen.bez_wyszukiwarki.push(status());
    for (const [id, value] of Object.entries({ pytanie: "Słobodzian", typ: "u", od: "1880", do: "1890" })) field(id).value = value;
    typed();
    await until("the message of a failure", () => status().startsWith("Nie udało się"));
    seen.blad_wyszukiwarki = status();
    typed();
    await until("the answer", () => answers().length);
    sessionStorage.setItem("seen", JSON.stringify({ ...seen, tury: { szybka: turns() }, adres: location.search }));
    location.reload();
  };

  const look = async () => {
    const seen = JSON.parse(sessionStorage.getItem("seen"));
    await until("the list of books", () => document.querySelector("#ksiegi h3"));
    seen.czekanie = { pytanie: status() };
    location.hash = "wies-1887/u133-1";
    await pause(200);
    seen.czekanie.link = status();
    history.back();
    await until("the question again", () => !location.hash);
    await pause(200);
    seen.czekanie.wstecz = status();
    const fields = ["pytanie", "typ", "od", "do"];
    const values = question();
    for (const id of fields) field(id).value = "";
    typed();
    await until("the totals without a number the older file does not have", () => status().startsWith("W zbiorze"));
    seen.stare_ksiegi = status();
    fields.forEach((id, index) => (field(id).value = values[index]));
    field("do").value = "1800";
    typed();
    await until("another question", () => location.search.endsWith("1800"));
    field("do").value = "1890"; // the answer is to what stands in the fields when the data comes
    const changes = [];
    const turns = countTurns(true, 1000);
    new MutationObserver(() => changes.push(status())).observe(field("stan"), { childList: true });
    release();
    await until("the answer after a reload", () => !status().startsWith("Wczytuję"));
    await pause(400);
    seen.odpowiedzi = [...changes];
    seen.tury.ukryta = turns();
    typed();
    await until("the address of the answer", () => location.search.endsWith("1890"));
    await pause(100);
    seen.po_odswiezeniu = { pytanie: question(), wynikow: answers().length, parafia: document.querySelector("#wyniki .gdzie")?.textContent.includes("Wieś, rzymskokatolicka"), ksiag: document.querySelectorAll("#ksiegi h3").length };
    if (!answers().length) return seen;
    const [details] = answers();
    seen.po_bledzie = [];
    for (const _ of ["no file", "no entry in it"]) {
      details.open = true;
      await pause(200); // the message of the try before goes away
      await until("the message of a failed try", () => parts(details).some((text) => text.startsWith("Nie udało się")));
      seen.po_bledzie.push(parts(details));
      details.open = false;
      await pause(200);
    }
    details.open = true;
    await until("the entry", () => parts(details).some((text) => text.includes("Tekst aktu")));
    seen.po_ponowieniu = parts(details);
    location.hash = "wies-1887/u133-1";
    await until("the entry from a link", () => field("stan").textContent === "Jeden wpis z linku");
    typed();
    await until("the answer after an entry", () => !location.hash);
    seen.adres_po_wpisie = location.search;
    sessionStorage.setItem("seen", JSON.stringify(seen));
    location.href = "/?q=Słobodzian#wies-1887/u133-1";
  };

  const comeByLink = async () => {
    const seen = JSON.parse(sessionStorage.getItem("seen"));
    release();
    await until("the linked entry", () => document.querySelector("#wyniki blockquote"));
    const wpis = document.querySelector("#wyniki summary").textContent;
    location.hash = "wies-1887/abc";
    await until("the message about a bad key", () => status().startsWith("Nie ma"));
    await pause(300);
    seen.link = { wpis, wyszukiwarka: searchLoads, zly_klucz: [status().slice(0, 21), answers().length, field("zbior").hidden] };
    const turns = countTurns(false, 1000);
    field("pytanie").dispatchEvent(new Event("focusin", { bubbles: true }));
    await until("the search data", () => searchLoads);
    typed();
    await until("the answer after a link", () => answers().length);
    seen.po_linku = [status(), location.search];
    seen.tury.widoczna = turns();
    location.hash = "wies-1887/u999-1"; // a slow link, and a question before it comes
    await until("the wait for the entry", () => status() === "Wczytuję wpis…");
    typed();
    await until("the answer instead of the entry", () => answers().length);
    late();
    await pause(300);
    seen.spozniony_wpis = [status(), answers().length];
    return seen;
  };

  const send = (seen) => fetch("/wynik", { method: "POST", body: JSON.stringify({ ...seen, bledy }) });
  addEventListener("load", () => {
    const step = first ? ask : linked ? comeByLink : look;
    step().then(
      (seen) => seen && send(seen),
      (error) => {
        zapisz(error);
        send({});
      },
    );
  });
})();
