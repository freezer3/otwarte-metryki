// test_strona.py puts this into the page: it asks, reloads the page, then opens an entry twice.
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

  const ask = async () => {
    await until("the collection", () => field("stan").textContent.startsWith("W zbiorze"));
    for (const [id, value] of Object.entries({ pytanie: "Słobodzian", typ: "u", od: "1880", do: "1890" })) field(id).value = value;
    field("pytanie").dispatchEvent(new Event("input", { bubbles: true }));
    await until("the answer", () => answers().length);
    sessionStorage.setItem("adres", location.search);
    location.reload();
  };

  const look = async () => {
    await until("the collection after a reload", () => !field("stan").textContent.startsWith("Wczytuję"));
    const seen = { adres: sessionStorage.getItem("adres") };
    seen.po_odswiezeniu = { pytanie: question(), wynikow: answers().length };
    if (!answers().length) return seen;
    const [details] = answers();
    details.open = true;
    await until("the message of a failed try", () => parts(details).some((text) => text.startsWith("Nie udało się")));
    seen.po_bledzie = parts(details);
    details.open = false;
    await pause(200);
    details.open = true;
    await until("the entry", () => parts(details).some((text) => text.includes("Tekst aktu")));
    seen.po_ponowieniu = parts(details);
    location.hash = "wies-1887/u133-1";
    await until("the entry from a link", () => field("stan").textContent === "Jeden wpis z linku");
    field("pytanie").dispatchEvent(new Event("input", { bubbles: true }));
    await until("the answer after an entry", () => !location.hash);
    seen.adres_po_wpisie = location.search;
    return seen;
  };

  const send = (seen) => fetch("/wynik", { method: "POST", body: JSON.stringify({ ...seen, bledy }) });
  addEventListener("load", () => {
    const step = sessionStorage.getItem("adres") === null ? ask : look;
    step().then(
      (seen) => seen && send(seen),
      (error) => {
        zapisz(error);
        send({});
      },
    );
  });
})();
