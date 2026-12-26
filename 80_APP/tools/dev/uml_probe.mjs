// Can a UML class be built with the keyboard, as a person who knows UML
// expects? On a new diagram, UML class diagram chosen from its kinds: the
// toolbar's Class in place of Shapes; Class pressed and Account typed as its
// name; `- accountId: UUID`, `+ openedOn: Date` and `+ close(reason: Text):
// void` added with the keyboard alone, and the diagram's file holding them
// as fields; Backspace in an empty row taking it away, Alt+Down moving one,
// one Ctrl+Z undoing one change; the class copied and pasted, the copy
// edited and the first left as it was; Enumeration asked for, and Cancel
// keeping the rows; at 1366 by 620 and 1100 by 800 nothing in the panel
// past its right edge and the Class menu inside the sheet; reloaded, the
// same class in the same box; a double-click names it on the sheet; a
// business object picked names a class still called Class, and only it;
// Change it, Static and Abstract, an enumeration's values; and on a
// diagram of no kind, Delete and an arrow after a fill swatch still act
// on the shape. Then a relationship of a class to itself, its end words
// long enough to reach past the class and its loop: they sit where they did
// at two zooms and after a pan, the drawing's extent holds them, the
// exported picture shows them whole in its white margin, and a class moved
// carries them.
// Then relationships with the pointer: Relationship where Line was, the six
// drawn and read back from the file, the refusals, a loop, the panel's
// roles, multiplicities, Swap and Undo, a kind changed under a line, and a
// class deleted with its lines.
// Then a class never turned: picked, no turn handle where a note has one;
// grouped with a note and turned 30, the note turned and the class carried
// round upright, the file saved without `rotate` on the class, and loading.
// Then a table's columns as rows: an entity diagram made before opened,
// each entity picked and the diagram closed, the file the same byte for
// byte; one type changed and one line of it different; Ctrl+Z from the
// panel keeping the entity picked; a column added with Enter; a column
// named in two words marked, its line kept until it reads back; a line the
// columns cannot say shown whole; a double-click still editing the lines;
// and nothing past the panel's edge at 1366 by 620 and 1100 by 800.
// Then From text on a UML diagram: Mermaid's sample offered, drawn as
// classes and relationships with parents above children, a line it cannot
// read named and nothing drawn, the text changed and drawn again in place
// of what it drew with a class drawn by hand left, one Undo, and a drawn
// class renamed in its panel.
//
//   node 80_APP/tools/dev/uml_probe.mjs out/ URL [tables [VIEW] | text | turn]
//
// `tables` walks the table's steps alone; VIEW, an entity diagram already
// in the copy, is opened in place of the one the walk saves for itself.
// `text` walks From text's steps alone, `turn` the class never turned.
// It makes a diagram: run it on a copy. Exits 1 if a step does not do what
// it says.
import { mkdir, writeFile } from "node:fs/promises";
import { launch } from "../capture.mjs";

const OUT = process.argv[2];
const URL = process.argv[3];
if (!OUT || !URL) {
  console.error("usage: node uml_probe.mjs OUT URL");
  process.exit(2);
}
await mkdir(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await launch();
const errors = [];
let failed = false;
function check(what, ok, said) {
  console.log((ok ? "ok   " : "FAIL ") + what + (said !== undefined ? ": " + said : ""));
  if (!ok) failed = true;
}
// Past the first failure the rest would only say the same thing again.
async function stop() {
  await browser.close();
  process.exit(1);
}

const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900 });
page.on("pageerror", (e) => errors.push(String(e)));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
await page.evaluateOnNewDocument(() => {
  localStorage.setItem("aac.rail.shut", "1");
  localStorage.setItem("aac.insp.shut", "0");
  localStorage.setItem("aac.tour", "taken");
});
await page.goto(URL + "/#draw", { waitUntil: "networkidle0", timeout: 60000 });
await page.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
await pause(400);

const focused = () => page.evaluate(() => {
  const n = document.activeElement;
  return n ? n.getAttribute("data-uml-focus") || n.tagName + ":" + (n.getAttribute("aria-label") || "") : "";
});
const press = async (key, times = 1) => { for (let i = 0; i < times; i += 1) await page.keyboard.press(key); };
async function chord(mod, key) {
  await page.keyboard.down(mod);
  await page.keyboard.press(key);
  await page.keyboard.up(mod);
}
// Tab, as a person would, until the field named has the focus.
async function tabTo(id, most = 14) {
  for (let i = 0; i < most; i += 1) {
    if ((await focused()) === id) return true;
    await press("Tab");
  }
  return (await focused()) === id;
}
const own = () => page.evaluate(() => (window.TerraneApp.Canvas.cv.data.annotations || []).map((a) => JSON.parse(JSON.stringify(a))));
// The diagram's file, as the server reads it back, once the save is done.
async function file() {
  await pause(400);
  await page.waitForFunction(() => /^(saved|failed)$/.test(window.TerraneApp.Canvas.cv.status) && window.TerraneApp.Canvas.cv.id,
    { timeout: 15000 });
  return page.evaluate(() => fetch("/api/view?id=" + encodeURIComponent(window.TerraneApp.Canvas.cv.id))
    .then((r) => r.json()).then((d) => d.data));
}
const classes = (data) => (data.annotations || []).filter((a) => a.shape === "class");
// A class's words and rows, each mapping's keys in order: the file keeps
// a member's keys in the order they were said.
const sorted = (v) => Array.isArray(v) ? v.map(sorted) : v && typeof v === "object"
  ? Object.keys(v).sort().reduce((o, k) => { o[k] = sorted(v[k]); return o; }, {}) : v;
const members = (a) => JSON.stringify(sorted({ label: a.label, attributes: a.attributes || [], operations: a.operations || [] }));
// Anything inside the panel past its right edge, by its tag and words.
const overflow = () => page.evaluate(() => {
  const box = document.getElementById("cvDetails"), right = box.getBoundingClientRect().right;
  const out = [];
  box.querySelectorAll("*").forEach((n) => {
    const r = n.getBoundingClientRect();
    if (r.width && r.right > right + 0.5) out.push(n.tagName + " " + (n.getAttribute("aria-label") || n.textContent.slice(0, 24)));
  });
  if (box.scrollWidth > box.clientWidth + 1) out.push("the panel scrolls sideways");
  return out;
});
async function clickOn(selector) {
  const r = await page.$eval(selector, (n) => { const b = n.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; });
  await page.mouse.click(r.x, r.y);
}
// A class on the sheet, near its top left corner, clear of the copy
// pasted a little below and to the right of it; and its panel says so.
async function clickClass(key) {
  const b = await page.evaluate((k) => {
    const s = document.querySelector(".mg-surface").getBoundingClientRect();
    const o = window.TerraneApp.Canvas.engine.ownBoxes()[k];
    return o && { x: s.left + o.x + 10, y: s.top + o.y + 10 };
  }, key);
  await page.mouse.click(b.x, b.y);
  await pause(250);
  const picked = await page.evaluate(() => (window.TerraneApp.Canvas.cv.sel || {}).keys || []);
  if (picked.join() !== key) check("the click picks " + key, false, JSON.stringify(picked));
}

if (process.argv[4] === "tables") {
  await tableSteps(process.argv[5]);
  check("no page errors", errors.length === 0, errors.join(" / "));
  await browser.close();
  process.exit(failed ? 1 : 0);
}
if (process.argv[4] === "turn") {
  await turnSteps();
  check("no page errors", errors.length === 0, errors.join(" / "));
  await browser.close();
  process.exit(failed ? 1 : 0);
}
if (process.argv[4] === "text") {
  await textSteps();
  check("no page errors", errors.length === 0, errors.join(" / "));
  await browser.close();
  process.exit(failed ? 1 : 0);
}

// ---- the kind
const kinds = await page.$$eval("#cvKinds .cv-kind", (bs) => bs.map((b) => b.innerText.replace(/\s+/g, " ").trim()));
check("New diagram offers UML class diagram after Entity relationship", kinds.indexOf("UML class diagram Classes with their "
  + "attributes and operations, and how they relate.") === kinds.findIndex((k) => /^Entity relationship/.test(k)) + 1,
  JSON.stringify(kinds));
await page.screenshot({ path: OUT + "/kinds.png" });
const umlKind = (await page.$$("#cvKinds .cv-kind"))[kinds.findIndex((k) => /^UML class diagram/.test(k))];
if (!umlKind) await stop();
await umlKind.click();
await pause(500);
const add = await page.$$eval("#cvPicker .cv-pick-n, #cvPicker [class*=name]", (ns) => ns.map((n) => n.textContent.trim()).filter(Boolean));
check("Add leads with the four kinds of class", ["Class", "Interface", "Abstract class", "Enumeration"].every((w, i) => add[i] === w),
  JSON.stringify(add.slice(0, 6)));
await page.screenshot({ path: OUT + "/add.png" });
await press("Escape");
await pause(200);
const tools = await page.evaluate(() => ({ cls: !document.getElementById("cvClass").hidden && document.getElementById("cvClass").offsetWidth > 0,
  shapes: document.getElementById("cvShapes").offsetWidth > 0, word: document.querySelector("#cvClass span").offsetWidth > 0,
  text: !!document.getElementById("cvTypeIt").offsetWidth }));
check("the toolbar has Class, named, where Shapes was, and From text still", tools.cls && !tools.shapes && tools.word && tools.text,
  JSON.stringify(tools));

// ---- Account, with the keyboard
await clickOn("#cvClass");
await page.waitForSelector("#cvShapeMenu:not([hidden])");
const menu = await page.$$eval("#cvShapeMenu .cv-shape-item", (bs) => bs.map((b) => b.textContent.trim()));
check("the Class menu has the four", JSON.stringify(menu) === JSON.stringify(["Class", "Interface", "Abstract class", "Enumeration"]),
  JSON.stringify(menu));
await press("Enter");
await page.waitForFunction(() => document.activeElement && document.activeElement.getAttribute("data-uml-focus") === "name", { timeout: 5000 })
  .catch(() => {});
const ready = await page.evaluate(() => { const n = document.activeElement; return { id: n.getAttribute("data-uml-focus"), value: n.value,
  all: n.selectionStart === 0 && n.selectionEnd === n.value.length }; });
check("a class is put on the sheet named Class, its name ready to type over", ready.id === "name" && ready.value === "Class" && ready.all,
  JSON.stringify(ready));
if (ready.id !== "name") await stop();
await page.keyboard.type("Account");
await press("Enter");
check("Tab goes to + Add attribute", await tabTo("attributes:add"), await focused());
await press("Enter");
check("+ Add attribute puts the cursor in the new row's name", (await focused()) === "attributes:0:name", await focused());
await chord("Shift", "Tab");
await page.keyboard.type("-");
await press("Tab");
await page.keyboard.type("accountId");
await press("Tab");
await page.keyboard.type("UUID");
await press("Enter");
check("Enter adds the next row and puts the cursor in its name", (await focused()) === "attributes:1:name", await focused());
await page.keyboard.type("openedOn");
await press("Tab");
await page.keyboard.type("Date");
check("Tab goes on to + Add operation", await tabTo("operations:add"), await focused());
await press("Enter");
await page.keyboard.type("close");
await press("Tab");
check("an operation's return type comes after its name", (await focused()) === "operations:0:type", await focused());
await page.keyboard.type("void");
await press("Tab");
check("and its parameters on the line under them", (await focused()) === "operations:0:params" &&
  await page.$eval('[data-uml-focus="operations:0:params"]', (n) => n.getAttribute("aria-label")) === "Operation 1, parameters",
  await focused());
await page.keyboard.type("reason: Text, on: Date");
await press("Tab");
await pause(300);
let data = await file();
let made = classes(data);
const ACCOUNT = { label: "Account", attributes: [{ name: "accountId", type: "UUID", visibility: "private" },
  { name: "openedOn", type: "Date" }], operations: [{ name: "close", params: "reason: Text, on: Date", type: "void" }] };
check("the file holds Account's fields", made.length === 1 && members(made[0]) === members(ACCOUNT), made[0] && members(made[0]));
// A diagram is written once something is on it, and says its kind then.
check("the diagram says it is a UML one", data.drawing === "uml", data.drawing);
const key = made[0] && made[0].key;
await page.screenshot({ path: OUT + "/account.png" });
check("nothing in the panel past its edge at 1440 by 900", !(await overflow()).length, JSON.stringify(await overflow()));

// ---- Backspace, Alt+Down, one Undo
await clickOn('[data-uml-focus="attributes:add"]');
await pause(200);
check("the add link puts the cursor in a third row", (await focused()) === "attributes:2:name", await focused());
await press("Backspace");
await pause(300);
data = await file();
check("Backspace in the empty row takes it away", (await focused()) === "attributes:1:name" &&
  (classes(data)[0].attributes || []).length === 2 && !(await page.$('[data-uml-focus="attributes:2:name"]')), await focused());
await clickOn('[data-uml-focus="attributes:0:name"]');
await chord("Alt", "ArrowDown");
await pause(300);
data = await file();
check("Alt+Down moves the row, the cursor with it", (await focused()) === "attributes:1:name" &&
  classes(data)[0].attributes.map((m) => m.name).join() === "openedOn,accountId", (await focused()) + " " + JSON.stringify(classes(data)[0].attributes));
// Straight from the field, its words as they were drawn: the diagram's Undo.
await chord("Control", "z");
await pause(300);
data = await file();
check("one Ctrl+Z from the row's field undoes that move and nothing more", members(classes(data)[0]) === members(ACCOUNT), members(classes(data)[0]));
// And with the pointer, from the row opened: Move down, then Move up.
await clickClass(key);
await clickOn('[data-uml-focus="attributes:0:more"]');
await pause(150);
const ends = await page.evaluate(() => [document.querySelector('[data-uml-focus="attributes:0:up"]').disabled,
  document.querySelector('[data-uml-focus="attributes:0:down"]').disabled]);
check("the first row's Move up is off and its Move down on", ends[0] === true && ends[1] === false, JSON.stringify(ends));
await clickOn('[data-uml-focus="attributes:0:down"]');
await pause(300);
data = await file();
check("Move down moves it, the focus on the moved row", classes(data)[0].attributes.map((m) => m.name).join() === "openedOn,accountId" &&
  (await focused()) === "attributes:1:up", (await focused()) + " " + JSON.stringify(classes(data)[0].attributes));
await clickOn('[data-uml-focus="attributes:1:up"]');
await pause(300);
data = await file();
check("Move up puts it back", members(classes(data)[0]) === members(ACCOUNT) && (await focused()) === "attributes:0:down",
  (await focused()) + " " + members(classes(data)[0]));
await clickOn('[data-uml-focus="attributes:0:more"]');

// ---- copied and pasted, the copy edited
await clickClass(key);
await chord("Control", "c");
await chord("Control", "v");
await pause(500);
let list = await own();
const copy = list.filter((a) => a.shape === "class" && a.key !== key)[0];
check("the class pasted is a second class with the same rows", !!copy && members(copy) === members(ACCOUNT), copy && members(copy));
if (!copy) await stop();
await clickOn('[data-uml-focus="attributes:0:name"]');
await chord("Control", "a");
await page.keyboard.type("copyId");
await press("Tab");
await pause(300);
data = await file();
const first = classes(data).filter((a) => a.key === key)[0], second = classes(data).filter((a) => a.key === copy.key)[0];
check("editing the copy leaves the first alone", members(first) === members(ACCOUNT) && second.attributes[0].name === "copyId",
  JSON.stringify([first.attributes, second.attributes]));

// ---- Enumeration asks first
await clickClass(key);
await clickOn('[data-uml-focus="name"]');
await press("Tab");
check("Tab goes from the name to Kind", (await focused()) === "kind", await focused());
await page.keyboard.type("E");
await pause(200);
const asked = await page.evaluate(() => { const a = document.querySelector(".cv-uml-ask"); return a && !a.hidden ? a.innerText : ""; });
check("Enumeration asks first", /An enumeration has no attributes or operations\. The 3 here will be removed\./.test(asked) &&
  /Change it/.test(asked) && /Cancel/.test(asked), asked);
await page.screenshot({ path: OUT + "/enum-ask.png" });
const cancel = await page.evaluateHandle(() => Array.from(document.querySelectorAll(".cv-uml-ask button")).find((b) => b.innerText.trim() === "Cancel"));
await cancel.click();
await pause(300);
data = await file();
check("Cancel keeps the rows and the kind", members(classes(data).filter((a) => a.key === key)[0]) === members(ACCOUNT) &&
  !classes(data).filter((a) => a.key === key)[0].kind && (await page.$eval('[data-uml-focus="kind"]', (s) => s.value)) === "class");
await clickOn('[data-uml-focus="kind"]');
await press("Escape");
await page.keyboard.type("E");
await pause(200);
const change = await page.evaluateHandle(() => Array.from(document.querySelectorAll(".cv-uml-ask button")).find((b) => b.innerText.trim() === "Change it"));
await change.asElement().click();
await pause(300);
data = await file();
let asEnum = classes(data).filter((a) => a.key === key)[0];
check("Change it makes it an enumeration with no attributes or operations", asEnum.kind === "enum" && !asEnum.attributes &&
  !asEnum.operations, JSON.stringify(asEnum));
await chord("Control", "z");
await pause(300);
data = await file();
asEnum = classes(data).filter((a) => a.key === key)[0];
check("one Ctrl+Z brings the kind and the rows all back", !asEnum.kind && members(asEnum) === members(ACCOUNT), members(asEnum));
await clickClass(key);

// ---- a row opened for what is rarer
await clickOn('[data-uml-focus="attributes:1:more"]');
await pause(150);
const rare = await page.evaluate(() => { const m = document.querySelector('[data-uml-focus="attributes:1:default"]');
  return m && m.offsetWidth > 0 ? m.getAttribute("aria-label") : ""; });
check("a row opened shows its default value and static", rare === "Attribute 2, default value" &&
  !!(await page.$('[data-uml-focus="attributes:1:static"]')), rare);
await page.screenshot({ path: OUT + "/row-opened.png" });

// ---- a short window, and a narrow one
await page.setViewport({ width: 1366, height: 620 });
await pause(500);
check("nothing in the panel past its edge at 1366 by 620", !(await overflow()).length, JSON.stringify(await overflow()));
const paramsFit = await page.$eval('[data-uml-focus="operations:0:params"]', (n) => ({ scroll: n.scrollWidth, client: n.clientWidth }));
check("the parameters are shown whole at 1366 by 620", paramsFit.scroll <= paramsFit.client, JSON.stringify(paramsFit));
await clickOn("#cvClass");
await page.waitForSelector("#cvShapeMenu:not([hidden])");
const inside = await page.evaluate(() => {
  const items = document.querySelectorAll("#cvShapeMenu .cv-shape-item"), last = items[items.length - 1];
  const r = last.getBoundingClientRect(), s = document.getElementById("mapSheet").getBoundingClientRect();
  return { ok: r.bottom <= s.bottom && r.top >= s.top && r.right <= s.right, last: last.textContent.trim(), bottom: r.bottom, sheet: s.bottom };
});
check("the Class menu's last item is inside the sheet at 1366 by 620", inside.ok, JSON.stringify(inside));
await page.screenshot({ path: OUT + "/class-menu-1366x620.png" });
await press("Escape");
await clickClass(key);
await page.screenshot({ path: OUT + "/panel-1366x620.png" });
await page.setViewport({ width: 1100, height: 800 });
await pause(500);
// Narrower than 1240 the panel is a sheet over the stage, opened by the
// Inspector toggle.
await clickClass(key);
await clickOn("#btnInsp");
await pause(300);
check("the panel is open over the stage at 1100 by 800", await page.evaluate(() => document.getElementById("cvDetails").offsetWidth > 300));
check("nothing in the panel past its edge at 1100 by 800", !(await overflow()).length, JSON.stringify(await overflow()));
const paramsFit2 = await page.$eval('[data-uml-focus="operations:0:params"]', (n) => ({ scroll: n.scrollWidth, client: n.clientWidth }));
check("the parameters are shown whole at 1100 by 800", paramsFit2.scroll <= paramsFit2.client, JSON.stringify(paramsFit2));
await page.screenshot({ path: OUT + "/panel-1100x800.png" });

// ---- read again
await page.setViewport({ width: 1440, height: 900 });
await pause(300);
const before = { file: classes(await file()).filter((a) => a.key === key)[0], box: await page.evaluate((k) => window.TerraneApp.Canvas.engine.ownBoxes()[k], key) };
await page.reload({ waitUntil: "networkidle0" });
await page.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
await pause(600);
const after = { file: classes(await file()).filter((a) => a.key === key)[0], box: await page.evaluate((k) => window.TerraneApp.Canvas.engine.ownBoxes()[k], key) };
check("read again, the same class in the same box", JSON.stringify(before.file) === JSON.stringify(after.file) &&
  !!after.box && before.box.w === after.box.w && before.box.h === after.box.h, JSON.stringify([before, after]));
check("the toolbar still has Class on the diagram read again", await page.evaluate(() => !document.getElementById("cvClass").hidden));

// ---- named on the sheet, and nothing more
const band = await page.evaluate((k) => {
  const s = document.querySelector(".mg-surface").getBoundingClientRect(), o = window.TerraneApp.Canvas.engine.ownBoxes()[k];
  return { x: s.left + o.x + 12, y: s.top + o.y + 12 };
}, key);
await page.mouse.click(band.x, band.y, { count: 2 });
await page.waitForSelector(".mg-edit", { timeout: 5000 }).catch(() => {});
const editor = await page.evaluate(() => { const e = document.querySelector(".mg-edit"); return e && { label: e.getAttribute("aria-label"), h: e.offsetHeight, value: e.value }; });
check("a double-click opens the class's name alone, over its band", !!editor && editor.label === "The class's name" &&
  editor.value === "Account" && editor.h <= 32, JSON.stringify(editor));
await chord("Control", "a");
await page.keyboard.type("Ledger");
await press("Enter");
await pause(300);
const renamed = classes(await file()).filter((a) => a.key === key)[0];
check("Enter keeps the new name and the rows stay", !!renamed && renamed.label === "Ledger" &&
  members(Object.assign({}, renamed, { label: "Account" })) === members(ACCOUNT), renamed && members(renamed));

// ---- a business object, found by its name
async function pickBusinessObject() {
  await clickOn('[data-uml-focus="find"]');
  await page.keyboard.type("Custom");
  await pause(200);
  const pick = await page.evaluateHandle(() => Array.from(document.querySelectorAll("#cvDetails .cv-pick"))
    .find((b) => b.querySelector(".cv-pick-n").textContent === "Customer"));
  if (!pick.asElement()) { check("the search finds Customer", false); return; }
  await pick.asElement().click();
  await pause(300);
}
await pickBusinessObject();
let linked = classes(await file()).filter((a) => a.key === key)[0];
check("on a class named by hand, a business object picked keeps its name", linked.stands_for === "BO-CUSTOMER" &&
  linked.label === "Ledger", JSON.stringify([linked.label, linked.stands_for]));
check("its panel names it, with Open it and Link to nothing", await page.evaluate(() => {
  const t = document.getElementById("cvDetails").innerText;
  return /Customer/.test(t) && /BO-CUSTOMER/.test(t) && /Open it/.test(t) && /Link to nothing/.test(t);
}));
const unlink = await page.evaluateHandle(() => Array.from(document.querySelectorAll("#cvDetails button")).find((b) => b.innerText.trim() === "Link to nothing"));
await unlink.asElement().click();
await pause(300);
linked = classes(await file()).filter((a) => a.key === key)[0];
check("Link to nothing takes it away", !("stands_for" in linked) && linked.label === "Ledger", JSON.stringify(linked.stands_for));

// ---- static and abstract, from the rows opened
async function openRow(id) {
  if (await page.$eval('[data-uml-focus="' + id + ':more"]', (b) => b.getAttribute("aria-expanded")) !== "true") {
    await clickOn('[data-uml-focus="' + id + ':more"]');
    await pause(150);
  }
}
await openRow("attributes:1");
check("a tick says which row it is", await page.$eval('[data-uml-focus="attributes:1:static"]', (n) => n.getAttribute("aria-label")) ===
  "Attribute 2, static");
await clickOn('[data-uml-focus="attributes:1:static"]');
await pause(300);
await openRow("operations:0");
await clickOn('[data-uml-focus="operations:0:abstract"]');
await pause(300);
const ticked = classes(await file()).filter((a) => a.key === key)[0];
check("Static and Abstract ticked are static: true and abstract: true in the file", ticked.attributes[1].static === true &&
  ticked.operations[0].abstract === true && !("static" in ticked.attributes[0]), JSON.stringify([ticked.attributes, ticked.operations]));
await clickOn("#cvClass");
await page.waitForSelector("#cvShapeMenu:not([hidden])");
await press("Enter");
await pause(500);
const fresh = (await own()).filter((a) => a.shape === "class" && a.label === "Class")[0];
check("a second class is put on the sheet, named Class", !!fresh, JSON.stringify((await own()).map((x) => x.label)) + " " + await focused());
await pickBusinessObject();
const named = fresh && classes(await file()).filter((a) => a.key === fresh.key)[0];
check("on a class still named Class, the business object names it", !!named && named.label === "Customer" &&
  named.stands_for === "BO-CUSTOMER", named && JSON.stringify([named.label, named.stands_for]));

// ---- an enumeration's values
await clickOn('[data-uml-focus="name"]');
await press("Tab");
await page.keyboard.type("E");
await pause(300);
const values = async () => (classes(await file()).filter((a) => a.key === fresh.key)[0] || {});
check("a class with no rows becomes an enumeration without asking", (await values()).kind === "enum" &&
  !!(await page.$('[data-uml-focus="values:add"]')));
await clickOn('[data-uml-focus="values:add"]');
await page.keyboard.type("OPEN");
await press("Enter");
await page.keyboard.type("HELD");
await press("Tab");
await pause(300);
check("values added", JSON.stringify((await values()).values) === '["OPEN","HELD"]', JSON.stringify((await values()).values));
await clickOn('[data-uml-focus="values:0:name"]');
await chord("Control", "a");
await page.keyboard.type("OPENED");
await press("Tab");
await pause(300);
check("a value edited", JSON.stringify((await values()).values) === '["OPENED","HELD"]', JSON.stringify((await values()).values));
await clickOn('[data-uml-focus="values:1:remove"]');
await pause(300);
check("a value removed", JSON.stringify((await values()).values) === '["OPENED"]', JSON.stringify((await values()).values));

// ---- a relationship's end words, at any zoom and in the picture
const rel = await browser.newPage();
await rel.setViewport({ width: 1440, height: 900 });
rel.on("pageerror", (e) => errors.push(String(e)));
rel.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
await rel.evaluateOnNewDocument(() => {
  localStorage.setItem("aac.rail.shut", "1");
  localStorage.setItem("aac.insp.shut", "1");
  localStorage.setItem("aac.tour", "taken");
});
await rel.goto(URL + "/#draw", { waitUntil: "networkidle0", timeout: 60000 });
await rel.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
await pause(400);
const relKinds = await rel.$$eval("#cvKinds .cv-kind", (bs) => bs.map((b) => b.innerText));
await (await rel.$$("#cvKinds .cv-kind"))[relKinds.findIndex((k) => /^UML class diagram/.test(k))].click();
await pause(500);
await rel.keyboard.press("Escape");
await pause(200);
const SAID = ["whole order 1..*", "every part of the order 0..*", "1", "here"];
await rel.evaluate(() => {
  const e = window.TerraneApp.Canvas.engine, at = e.origin();
  const order = e.add({ role: "shape", shape: "class", label: "Order", box: { x: at.x, y: at.y, w: 120, h: 50 } });
  const line = e.add({ role: "line", from: order, to: order, relation: "composition",
    roles: { start: "whole order", end: "every part of the order" }, multiplicity: { start: "1..*", end: "0..*" } });
  const far = e.add({ role: "shape", shape: "class", label: "Line", box: { x: at.x + 360, y: at.y + 200, w: 120, h: 50 } });
  e.add({ role: "line", from: order, to: far, relation: "association", multiplicity: { start: "1", end: "here" } });
  window.__umlKeys = { order: order, line: line, far: far };
});
await pause(800);
// Each of the words in the drawing's units, from the page's own SVG:
// maxGraph puts a point of the drawing at (point + translate) * scale,
// which is where Cytoscape's zoom and pan put it.
const wordsOn = () => rel.evaluate((said) => {
  const cy = document.getElementById("cy")._cyreg.cy, z = cy.zoom(), p = cy.pan();
  const svg = document.querySelector(".mg-surface svg"), r = svg.getBoundingClientRect(), out = {};
  svg.querySelectorAll("text").forEach((t) => {
    if (said.indexOf(t.textContent) === -1) return;
    const b = t.getBoundingClientRect();
    out[t.textContent] = [(b.left - r.left - p.x) / z, (b.top - r.top - p.y) / z, (b.right - r.left - p.x) / z,
      (b.bottom - r.top - p.y) / z];
  });
  return out;
}, SAID);
const near = (a, b) => !!a && !!b && Math.abs(a[0] - b[0]) <= 1.5 && Math.abs(a[1] - b[1]) <= 1.5;
const atFirst = await wordsOn();
check("a relationship's end words are drawn", SAID.every((w) => atFirst[w]), JSON.stringify(atFirst));
for (const [name, level, pan] of [["60%", 0.6, null], ["150%", 1.5, null], ["150% and panned", 1.5, { x: -120, y: 80 }]]) {
  await rel.evaluate((level, pan) => {
    const cy = document.getElementById("cy")._cyreg.cy;
    cy.zoom(level);
    if (pan) cy.panBy(pan);
  }, level, pan);
  await pause(500);
  const now = await wordsOn();
  check("at " + name + " the end words sit where they did", SAID.every((w) => near(atFirst[w], now[w])),
    JSON.stringify(SAID.map((w) => [w, atFirst[w], now[w]])));
}
await rel.screenshot({ path: OUT + "/end-words-150.png" });
const extentNow = await rel.evaluate(() => window.TerraneApp.Canvas.engine.extent());
check("the drawing's extent, which Fit fits, holds the end words", SAID.every((w) => atFirst[w][0] >= extentNow.x1 - 1 &&
  atFirst[w][1] >= extentNow.y1 - 1 && atFirst[w][2] <= extentNow.x2 + 1 && atFirst[w][3] <= extentNow.y2 + 1), JSON.stringify([extentNow, atFirst]));
// The picture's white margin, sixteen units at two pixels to the unit, is
// still white all round: words cut at the drawing's edge would touch it.
const edge = await rel.evaluate(async () => {
  const url = await window.__aacDrawingPng(2);
  const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
  const c = document.createElement("canvas");
  c.width = img.width;
  c.height = img.height;
  const ctx = c.getContext("2d");
  ctx.drawImage(img, 0, 0);
  const d = ctx.getImageData(0, 0, img.width, img.height).data, band = 24;
  let inked = 0;
  for (let y = 0; y < img.height; y += 1) {
    for (let x = 0; x < img.width; x += 1) {
      if (x >= band && x < img.width - band && y >= band && y < img.height - band) continue;
      const i = (y * img.width + x) * 4;
      if (d[i] < 235 || d[i + 1] < 235 || d[i + 2] < 235) inked += 1;
    }
  }
  return { inked: inked, w: img.width, h: img.height, url: url };
});
await writeFile(OUT + "/end-words-picture.png", Buffer.from(edge.url.split(",")[1], "base64"));
check("the exported picture shows the end words whole, inside its margin", edge.inked === 0,
  JSON.stringify([edge.inked, edge.w, edge.h]));
// The far class moved alone: the words at Order's end of the association
// follow the line's new slant.
const wasAt = (await wordsOn())["1"];
await rel.evaluate(() => {
  const e = window.TerraneApp.Canvas.engine, k = window.__umlKeys.far;
  e.moveEach([{ key: k, dx: 0, dy: -260 }]);
});
await pause(500);
const farBox = await rel.evaluate(() => window.TerraneApp.Canvas.engine.ownBoxes()[window.__umlKeys.far]);
const nowAt = (await wordsOn())["1"];
check("the far class moved, the words at the other end are drawn again", !!farBox && !near(wasAt, nowAt),
  JSON.stringify([wasAt, nowAt, farBox]));
await rel.close();

// ---- relationships, picked by name and dragged with the pointer
const rp = await browser.newPage();
await rp.setViewport({ width: 1440, height: 900 });
rp.on("pageerror", (e) => errors.push(String(e)));
rp.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
await rp.evaluateOnNewDocument(() => {
  localStorage.setItem("aac.rail.shut", "1");
  localStorage.setItem("aac.insp.shut", "0");
  localStorage.setItem("aac.tour", "taken");
});
await rp.goto(URL + "/#draw", { waitUntil: "networkidle0", timeout: 60000 });
await rp.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
await pause(400);
const rpKinds = await rp.$$eval("#cvKinds .cv-kind", (bs) => bs.map((b) => b.innerText));
await (await rp.$$("#cvKinds .cv-kind"))[rpKinds.findIndex((k) => /^UML class diagram/.test(k))].click();
await pause(500);
await rp.keyboard.press("Escape");
await pause(200);
const rpTools = await rp.evaluate(() => {
  const r = document.getElementById("cvRelation"), l = document.getElementById("cvLine");
  return { relation: !!r && r.offsetWidth > 0 && !!r.querySelector("span") && r.querySelector("span").offsetWidth > 0 &&
    r.querySelector("span").textContent, line: !!l && l.offsetWidth > 0 };
});
check("on a UML diagram Relationship stands where Line did, named", rpTools.relation === "Relationship" && !rpTools.line,
  JSON.stringify(rpTools));
// Six classes, two rows of three, put there by code: what is tried here is
// the drawing between them.
const C = await rp.evaluate(() => {
  const e = window.TerraneApp.Canvas.engine, at = e.origin(), out = {};
  [["customer", "Customer", "class", 0, 0], ["order", "Order", "class", 300, 0], ["line", "Line", "class", 600, 0],
    ["entity", "Entity", "abstract", 0, 240], ["payable", "Payable", "interface", 300, 240], ["fee", "Fee", "class", 600, 240]]
    .forEach((c) => {
      const spec = { role: "shape", shape: "class", label: c[1], box: { x: at.x + c[3] + 60, y: at.y + c[4] + 60, w: 140, h: 50 } };
      if (c[2] !== "class") spec.kind = c[2];
      out[c[0]] = e.add(spec);
    });
  e.select([]);
  return out;
});
await pause(400);
const rpOwn = () => rp.evaluate(() => (window.TerraneApp.Canvas.cv.data.annotations || []).map((a) => JSON.parse(JSON.stringify(a))));
const lines = async () => (await rpOwn()).filter((a) => a.role === "line");
async function rpFile() {
  await pause(400);
  await rp.waitForFunction(() => /^(saved|failed)$/.test(window.TerraneApp.Canvas.cv.status) && window.TerraneApp.Canvas.cv.id,
    { timeout: 15000 });
  return rp.evaluate(() => fetch("/api/view?id=" + encodeURIComponent(window.TerraneApp.Canvas.cv.id))
    .then((r) => r.json()).then((d) => ({ data: d.data, status: window.TerraneApp.Canvas.cv.status })));
}
// A point of a class on the page: its middle, or a share across and down.
const classAt = (key, fx = 0.5, fy = 0.5) => rp.evaluate((k, fx, fy) => {
  const s = document.querySelector(".mg-surface").getBoundingClientRect(), o = window.TerraneApp.Canvas.engine.ownBoxes()[k];
  return o && { x: s.left + o.x + o.w * fx, y: s.top + o.y + o.h * fy };
}, key, fx, fy);
async function rpClick(selector) {
  const r = await rp.$eval(selector, (n) => { const b = n.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; });
  await rp.mouse.click(r.x, r.y);
  await pause(200);
}
async function pickRelation(name) {
  await rpClick("#cvRelation");
  await rp.waitForSelector("#cvShapeMenu:not([hidden])");
  const item = await rp.evaluateHandle((n) => Array.from(document.querySelectorAll("#cvShapeMenu .cv-shape-item"))
    .find((b) => b.textContent.trim() === n), name);
  if (!item.asElement()) { check("the Relationship menu has " + name, false); return false; }
  await item.asElement().click();
  await pause(150);
  return true;
}
// `shot`, a picture taken before the button is let go: the drag's line.
async function dragFrom(a, b, shot) {
  await rp.mouse.move(a.x, a.y);
  await rp.mouse.down();
  await rp.mouse.move((a.x + b.x) / 2, (a.y + b.y) / 2, { steps: 6 });
  await rp.mouse.move(b.x, b.y, { steps: 6 });
  if (shot) await rp.screenshot({ path: shot });
  await rp.mouse.up();
  await pause(400);
}
// The panel's overflow, as `overflow` reads it, for this page.
function overflowIn() {
  const box = document.getElementById("cvDetails"), right = box.getBoundingClientRect().right;
  const out = [];
  box.querySelectorAll("*").forEach((n) => {
    const r = n.getBoundingClientRect();
    if (r.width && r.right > right + 0.5) out.push(n.tagName + " " + (n.getAttribute("aria-label") || n.textContent.slice(0, 24)));
  });
  if (box.scrollWidth > box.clientWidth + 1) out.push("the panel scrolls sideways");
  return out;
}
const toastSaid = () => rp.evaluate(() => Array.from(document.querySelectorAll("#toasts .toast")).map((t) => t.innerText.trim()).join(" / "));
const clearToasts = () => rp.evaluate(() => document.querySelectorAll("#toasts .toast").forEach((t) => t.remove()));

await rpClick("#cvRelation");
await rp.waitForSelector("#cvShapeMenu:not([hidden])");
const sixNames = await rp.$$eval("#cvShapeMenu .cv-shape-item", (bs) => bs.map((b) => b.textContent.trim()));
check("the Relationship menu has the six", JSON.stringify(sixNames) === JSON.stringify(["Association", "Aggregation",
  "Composition", "Inheritance", "Realization", "Dependency"]), JSON.stringify(sixNames));
// Pressed again it puts its menu away; Esc puts the tool down.
await rpClick("#cvRelation");
await rp.keyboard.press("Escape");
await pause(150);

const HINTS = { association: "Drag from one class to the other.", aggregation: "Drag from the whole to its part.",
  composition: "Drag from the whole to its part.", inheritance: "Drag from the child to its parent.",
  realization: "Drag from the class to the interface it realizes.",
  dependency: "Drag from the class that uses to the one it uses." };
const SIX = [["association", "customer", "order"], ["aggregation", "order", "line"], ["composition", "customer", "entity"],
  ["inheritance", "line", "fee"], ["realization", "order", "payable"], ["dependency", "fee", "payable"]];
const drawnKeys = {};
for (const [relation, from, to] of SIX) {
  const word = relation[0].toUpperCase() + relation.slice(1);
  if (!(await pickRelation(word))) await stop();
  const hint = await rp.$eval("#cvHint", (n) => n.hidden ? "" : n.textContent);
  check(word + " in hand says which way to drag", hint === HINTS[relation], hint);
  const was = (await lines()).map((l) => l.key);
  await dragFrom(await classAt(C[from], 0.5, 0.7), await classAt(C[to], 0.5, 0.7),
    relation === "realization" ? OUT + "/realization-dragged.png" : null);
  const saved = (await rpFile()).data;
  const got = (saved.annotations || []).filter((a) => a.role === "line" && was.indexOf(a.key) === -1);
  const ok = got.length === 1 && got[0].relation === relation && got[0].from === C[from] && got[0].to === C[to] &&
    got[0].route === "square" && !got[0].heads && !got[0].labels && !(got[0].look || {}).line;
  check((/^[aeiou]/.test(relation) ? "an " : "a ") + relation + " is drawn from " + from + " to " + to + ", square", ok, JSON.stringify(got));
  if (!ok && relation === "association") await stop();
  if (got[0]) drawnKeys[relation] = got[0].key;
  await clearToasts();
}
await rp.evaluate(() => window.TerraneApp.Canvas.engine.select([]));
await pause(200);
await rp.screenshot({ path: OUT + "/relations-drawn.png" });

// ---- what is refused
const before6 = (await lines()).length;
await pickRelation("Realization");
await dragFrom(await classAt(C.customer, 0.3, 0.7), await classAt(C.line, 0.3, 0.7));
const refusedWords = await toastSaid();
check("a realization onto a class is refused, saying why", (await lines()).length === before6 &&
  /A realization ends at an interface\./.test(refusedWords), refusedWords);
await rp.screenshot({ path: OUT + "/refused.png" });
await clearToasts();
await pickRelation("Association");
const bare = await classAt(C.entity, 0.5, 2.6);
await dragFrom(await classAt(C.customer, 0.3, 0.7), bare);
const bareWords = await toastSaid();
check("a relationship dropped on the bare sheet draws nothing and says Drop it on a class.",
  (await lines()).length === before6 && /Drop it on a class\./.test(bareWords), bareWords);
await clearToasts();
await pickRelation("Association");
await dragFrom(bare, await classAt(C.order, 0.5, 0.7));
check("a relationship started on the bare sheet draws nothing", (await lines()).length === before6 &&
  !(await rp.$$eval(".mg-ghost", (g) => g.length)), String((await lines()).length));
await rp.keyboard.press("Escape");

// ---- a class to itself
await pickRelation("Composition");
await dragFrom(await classAt(C.order, 0.25, 0.75), await classAt(C.order, 0.75, 0.3));
const loopLine = (await lines()).filter((l) => l.from === C.order && l.to === C.order)[0];
const loopShape = loopLine && await rp.evaluate((k) => window.TerraneApp.Canvas.engine.ownBoxes()[k], loopLine.key);
const orderBox = await rp.evaluate((k) => window.TerraneApp.Canvas.engine.ownBoxes()[k], C.order);
check("a composition from a class to itself is drawn, looping over its top and out past its right",
  !!loopLine && loopLine.relation === "composition" && !!loopShape && loopShape.y < orderBox.y - 10 && loopShape.x + loopShape.w > orderBox.x + orderBox.w + 10,
  JSON.stringify([loopLine, loopShape, orderBox]));
await rp.evaluate(() => window.TerraneApp.Canvas.engine.select([]));
await pause(200);
await rp.screenshot({ path: OUT + "/loop.png" });

// ---- the association's panel
const pickLine = async (key) => {
  const b = await rp.evaluate((k) => {
    const s = document.querySelector(".mg-surface").getBoundingClientRect(), o = window.TerraneApp.Canvas.engine.ownBoxes()[k];
    return o && { x: s.left + o.x + o.w / 2, y: s.top + o.y + o.h / 2 };
  }, key);
  await rp.mouse.click(b.x, b.y);
  await pause(300);
  const picked = await rp.evaluate(() => (window.TerraneApp.Canvas.cv.sel || {}).keys || []);
  check("the click picks the line " + key, picked.join() === key, JSON.stringify(picked));
};
const assoc = drawnKeys.association;
await pickLine(assoc);
const relPanel = await rp.evaluate(() => {
  const d = document.getElementById("cvDetails"), q = (id) => d.querySelector('[data-uml-focus="' + id + '"]');
  const label = (id) => q(id) && q(id).getAttribute("aria-label");
  return { relation: q("relation") && q("relation").value, swap: !!q("swap"), name: label("label"), roles: [label("role:start"), label("role:end")],
    mult: [label("mult:start"), label("mult:end")], navigable: label("navigable"),
    choices: q("mult:start") && q("mult:start").list ? Array.from(q("mult:start").list.options).map((o) => o.value) : [],
    heads: /Ends|Solid|Dashed|Dotted|Labels|Outline/.test(Array.from(d.querySelectorAll(".cv-sec-h, .cv-seg button, h3")).map((n) => n.textContent).join(" ")),
    text: d.innerText };
});
check("its panel has the relationship, Swap, its name, a role and a multiplicity at each end named by its class, and Navigable",
  relPanel.relation === "association" && relPanel.swap && relPanel.name === "Name of the relationship" &&
  JSON.stringify(relPanel.roles) === '["Role at Customer","Role at Order"]' &&
  JSON.stringify(relPanel.mult) === '["Multiplicity at Customer","Multiplicity at Order"]' &&
  relPanel.navigable === "Navigable toward Order" && /At Customer/.test(relPanel.text) && /At Order/.test(relPanel.text),
  JSON.stringify(relPanel));
check("the multiplicity offers 1, 0..1, 0..* and 1..*", JSON.stringify(relPanel.choices) === '["1","0..1","0..*","1..*"]',
  JSON.stringify(relPanel.choices));
check("and no heads, no dash, no labels", !relPanel.heads);
await rpClick('[data-uml-focus="role:start"]');
await rp.keyboard.type("buyer");
await rp.keyboard.press("Tab");
await pause(250);
check("Tab goes from the role to the multiplicity at that end", await rp.evaluate(() => document.activeElement.getAttribute("data-uml-focus")) === "mult:start");
await rp.keyboard.type("2..4");
await rp.keyboard.press("Enter");
await pause(250);
await rpClick('[data-uml-focus="mult:end"]');
await rp.keyboard.type("0..*");
await rp.keyboard.press("Tab");
await pause(300);
let assocSaved = ((await rpFile()).data.annotations || []).filter((a) => a.key === assoc)[0];
check("the role and the multiplicities are in the file", JSON.stringify(assocSaved.roles) === '{"start":"buyer"}' &&
  JSON.stringify(sorted(assocSaved.multiplicity)) === '{"end":"0..*","start":"2..4"}', JSON.stringify(assocSaved));
const endSaid = await rp.evaluate(() => Array.from(document.querySelectorAll(".mg-surface svg text")).map((t) => t.textContent));
check("and drawn beside the line, each as typed", endSaid.indexOf("buyer 2..4") !== -1 && endSaid.indexOf("0..*") !== -1,
  JSON.stringify(endSaid));
await rp.screenshot({ path: OUT + "/association-panel.png" });
check("nothing in the relationship's panel past its edge at 1440 by 900", !(await rp.evaluate(overflowIn)).length,
  JSON.stringify(await rp.evaluate(overflowIn)));
const beforeSwap = assocSaved;
await rpClick('[data-uml-focus="swap"]');
await pause(300);
assocSaved = ((await rpFile()).data.annotations || []).filter((a) => a.key === assoc)[0];
const atTurned = (was, now) => JSON.stringify(now.from_at || null) === JSON.stringify(was.to_at || null) &&
  JSON.stringify(now.to_at || null) === JSON.stringify(was.from_at || null);
check("Swap direction turns the ends, the roles and the multiplicities round together", assocSaved.from === C.order &&
  assocSaved.to === C.customer && JSON.stringify(assocSaved.roles) === '{"end":"buyer"}' &&
  JSON.stringify(sorted(assocSaved.multiplicity)) === '{"end":"2..4","start":"0..*"}' && atTurned(beforeSwap, assocSaved),
  JSON.stringify(assocSaved));
await rp.keyboard.down("Control");
await rp.keyboard.press("z");
await rp.keyboard.up("Control");
await pause(400);
assocSaved = ((await rpFile()).data.annotations || []).filter((a) => a.key === assoc)[0];
const stillPicked = await rp.evaluate(() => ((window.TerraneApp.Canvas.cv.sel || {}).keys || []).join());
check("one Ctrl+Z from the panel turns it back, the line still picked", assocSaved.from === C.customer &&
  JSON.stringify(assocSaved.roles) === '{"start":"buyer"}' && stillPicked === assoc &&
  !!(await rp.$('#cvDetails [data-uml-focus="relation"]')), JSON.stringify([assocSaved, stillPicked]));
const heldKey = await rp.evaluate((c) => window.TerraneApp.Canvas.engine.add({ role: "line", from: c.entity, to: c.payable,
  relation: "dependency", route: "square", from_at: [1, 0.25], to_at: [0, 0.75] }), C);
await pause(300);
const heldBefore = ((await rpFile()).data.annotations || []).filter((a) => a.key === heldKey)[0];
await rpClick('#cvDetails [data-uml-focus="swap"]');
await pause(300);
const heldAfter = ((await rpFile()).data.annotations || []).filter((a) => a.key === heldKey)[0];
check("Swap carries where each end is held round with it", !!heldBefore && !!heldBefore.from_at &&
  heldAfter.from === C.payable && heldAfter.to === C.entity && atTurned(heldBefore, heldAfter),
  JSON.stringify([heldBefore, heldAfter]));
await rp.evaluate((k) => window.TerraneApp.Canvas.engine.remove([k]), heldKey);
await pause(300);
await pickLine(assoc);
// Turned to one that has no roles: they go in the same step.
await rpClick('[data-uml-focus="relation"]');
await rp.keyboard.press("Escape");
await rp.keyboard.type("Inh");
await pause(400);
assocSaved = ((await rpFile()).data.annotations || []).filter((a) => a.key === assoc)[0];
check("made an inheritance, its roles and multiplicities go with it", assocSaved.relation === "inheritance" &&
  !assocSaved.roles && !assocSaved.multiplicity, JSON.stringify(assocSaved));
await rp.keyboard.down("Control");
await rp.keyboard.press("z");
await rp.keyboard.up("Control");
await pause(400);
assocSaved = ((await rpFile()).data.annotations || []).filter((a) => a.key === assoc)[0];
check("and one Ctrl+Z brings them all back", assocSaved.relation === "association" &&
  JSON.stringify(assocSaved.roles) === '{"start":"buyer"}' && !!assocSaved.multiplicity, JSON.stringify(assocSaved));

// ---- what L is called here
await rpClick("#cvKeysBtn");
const keySheet = await rp.$eval("#cvKeys", (n) => n.innerText);
await rpClick("#cvKeysBtn");
const paletteNames = await rp.evaluate(() => window.TerraneApp.Canvas.paletteActions().map((a) => a.name + " " + a.hint));
check("on a UML diagram L and the palette say Relationship", /L\s+Relationship, the last one chosen/.test(keySheet) &&
  paletteNames.indexOf("Relationship Tool \u00b7 L") !== -1 && paletteNames.indexOf("Line Tool \u00b7 L") === -1,
  JSON.stringify(paletteNames));

// ---- a short window and a narrow one
await rp.setViewport({ width: 1366, height: 620 });
await pause(500);
await pickLine(assoc);
check("nothing in the relationship's panel past its edge at 1366 by 620", !(await rp.evaluate(overflowIn)).length,
  JSON.stringify(await rp.evaluate(overflowIn)));
await rpClick("#cvRelation");
await rp.waitForSelector("#cvShapeMenu:not([hidden])");
const relInside = await rp.evaluate(() => {
  const items = document.querySelectorAll("#cvShapeMenu .cv-shape-item"), last = items[items.length - 1];
  const menu = document.getElementById("cvShapeMenu").getBoundingClientRect(), s = document.getElementById("mapSheet").getBoundingClientRect();
  return { ok: menu.bottom <= s.bottom && menu.top >= s.top && menu.right <= s.right, last: last.textContent.trim(), bottom: menu.bottom, sheet: s.bottom };
});
check("the Relationship menu is inside the sheet at 1366 by 620", relInside.ok, JSON.stringify(relInside));
await rp.screenshot({ path: OUT + "/relation-menu-1366x620.png" });
await rpClick("#cvRelation");
await rp.keyboard.press("Escape");
await rp.setViewport({ width: 1100, height: 800 });
await pause(500);
await pickLine(assoc);
await rpClick("#btnInsp");
await pause(300);
check("nothing in the relationship's panel past its edge at 1100 by 800", !(await rp.evaluate(overflowIn)).length,
  JSON.stringify(await rp.evaluate(overflowIn)));
check("and the toolbar, Relationship named, does not cover its first field", await rp.evaluate(() => {
  const n = document.querySelector('#cvDetails [data-uml-focus="relation"]'), r = n.getBoundingClientRect();
  return document.elementFromPoint(r.left + 10, r.top + r.height / 2) === n;
}));
await rp.screenshot({ path: OUT + "/association-panel-1100x800.png" });
await rpClick("#btnInsp");
await rp.setViewport({ width: 1440, height: 900 });
await pause(500);

// ---- a kind changed under a realization
const payableBox = await classAt(C.payable, 0.15, 0.2);
await rp.mouse.click(payableBox.x, payableBox.y);
await pause(300);
await rpClick('[data-uml-focus="kind"]');
await rp.keyboard.press("Escape");
await rp.keyboard.type("E");
await pause(400);
const afterKind = await rpFile();
const realized = (afterKind.data.annotations || []).filter((a) => a.key === drawnKeys.realization)[0];
check("an interface made an enumeration under its realization: the file saves, the line kept",
  afterKind.status === "saved" && !!realized && (afterKind.data.annotations || []).filter((a) => a.key === C.payable)[0].kind === "enum",
  JSON.stringify([afterKind.status, realized]));
await pickLine(drawnKeys.realization);
const warned = await rp.evaluate(() => { const m = document.querySelector("#cvDetails .cv-uml-rel > .cv-uml-mark"); return m ? m.textContent : ""; });
check("and that line's panel says what is wrong", warned === "A realization ends at an interface.", warned);
await rp.screenshot({ path: OUT + "/misfit-warning.png" });

// ---- a class deleted takes its lines, and one Undo brings them back
const allBefore = await rpOwn();
const orderLines = allBefore.filter((a) => a.role === "line" && (a.from === C.order || a.to === C.order)).length;
const orderAt = await classAt(C.order, 0.15, 0.2);
await rp.mouse.click(orderAt.x, orderAt.y);
await pause(300);
await rp.keyboard.press("Delete");
await pause(400);
const allGone = await rpOwn();
check("a class deleted takes its lines with it", !allGone.some((a) => a.key === C.order) &&
  allGone.length === allBefore.length - 1 - orderLines && orderLines >= 3, JSON.stringify([allBefore.length, allGone.length, orderLines]));
await rp.keyboard.down("Control");
await rp.keyboard.press("z");
await rp.keyboard.up("Control");
await pause(400);
check("and one Undo brings them all back", JSON.stringify(sorted(await rpOwn())) === JSON.stringify(sorted(allBefore)),
  String((await rpOwn()).length));
await rp.close();

await turnSteps();
await tableSteps();
await textSteps();

/* ---- a class is never turned
 * A class picked showed maxGraph's turn handle, and a group with a class in
 * it turned the class too: saved with `rotate`, which the reader refuses,
 * every save after it failed. Picked, a note has the handle and a class
 * has none; a class and a note grouped and turned 30, the note turns, the
 * class is carried round upright, and the file saved loads. */
async function turnSteps() {
  const tn = await browser.newPage();
  await tn.setViewport({ width: 1440, height: 900 });
  tn.on("pageerror", (e) => errors.push(String(e)));
  tn.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await tn.evaluateOnNewDocument(() => {
    localStorage.setItem("aac.rail.shut", "1");
    localStorage.setItem("aac.insp.shut", "0");
    localStorage.setItem("aac.tour", "taken");
  });
  await tn.goto(URL + "/#draw", { waitUntil: "networkidle0", timeout: 60000 });
  await tn.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
  await pause(400);
  const tnKinds = await tn.$$eval("#cvKinds .cv-kind", (bs) => bs.map((b) => b.innerText));
  await (await tn.$$("#cvKinds .cv-kind"))[tnKinds.findIndex((k) => /^UML class diagram/.test(k))].click();
  await pause(500);
  await tn.keyboard.press("Escape");
  await pause(200);
  const K = await tn.evaluate(() => {
    const e = window.TerraneApp.Canvas.engine, at = e.origin();
    const out = { cls: e.add({ role: "shape", shape: "class", label: "Account", box: { x: at.x + 200, y: at.y + 200, w: 160, h: 50 },
      attributes: [{ name: "accountId", type: "UUID", visibility: "private" }] }),
      note: e.add({ role: "note", label: "Turn me", box: { x: at.x + 480, y: at.y + 200, w: 140, h: 80 } }) };
    e.select([]);
    return out;
  });
  await pause(400);
  const tnOwn = () => tn.evaluate(() => (window.TerraneApp.Canvas.cv.data.annotations || []).map((a) => JSON.parse(JSON.stringify(a))));
  const tnFile = async () => {
    await pause(400);
    await tn.waitForFunction(() => /^(saved|failed)$/.test(window.TerraneApp.Canvas.cv.status) && window.TerraneApp.Canvas.cv.id,
      { timeout: 15000 });
    return tn.evaluate(() => fetch("/api/view?id=" + encodeURIComponent(window.TerraneApp.Canvas.cv.id))
      .then((r) => r.json()).then((d) => ({ data: d.data, status: window.TerraneApp.Canvas.cv.status })));
  };
  const boxOf = (k) => tn.evaluate((key) => {
    const s = document.querySelector(".mg-surface").getBoundingClientRect(), o = window.TerraneApp.Canvas.engine.ownBoxes()[key];
    return { x: s.left + o.x, y: s.top + o.y, w: o.w, h: o.h };
  }, k);
  // maxGraph's turn handle is the one ellipse among a box's handles, off
  // its top right corner (getRotationHandlePosition).
  const handleBy = (b) => tn.evaluate((b) => Array.from(document.querySelectorAll(".mg-surface svg ellipse")).some((n) => {
    const r = n.getBoundingClientRect();
    return r.width && Math.abs(r.left + r.width / 2 - (b.x + b.w + 12)) < 6 && Math.abs(r.top + r.height / 2 - (b.y - 12)) < 6;
  }), b);
  const nb = await boxOf(K.note);
  await tn.mouse.click(nb.x + nb.w / 2, nb.y + nb.h / 2);
  await pause(300);
  const noteHandle = await handleBy(nb);
  const cb = await boxOf(K.cls);
  await tn.mouse.click(cb.x + 10, cb.y + 10);
  await pause(300);
  const picked = await tn.evaluate(() => ((window.TerraneApp.Canvas.cv.sel || {}).keys || []).join());
  check("picked, a note shows the turn handle and a class shows none", noteHandle && picked === K.cls && !(await handleBy(cb)),
    JSON.stringify([noteHandle, picked]));
  // Where the handle would be, dragged round with a real pointer: nothing
  // turns. The class's handle was hidden before, as a sizer it does not
  // show, and turned it all the same.
  await tn.mouse.move(cb.x + cb.w + 12, cb.y - 12);
  await tn.mouse.down();
  await tn.mouse.move(cb.x + cb.w + 60, cb.y + 40, { steps: 8 });
  await tn.mouse.up();
  await pause(400);
  check("dragged where a handle would be, the class is not turned", !(await tnOwn()).find((a) => a.key === K.cls).rotate);
  await tn.screenshot({ path: OUT + "/turn-class-picked.png" });

  // Grouped with the note, and the group turned right by 30.
  await tn.evaluate((k) => window.TerraneApp.Canvas.picked([], [k.cls, k.note]), K);
  await pause(300);
  const tnButton = (words) => tn.evaluateHandle((w) => Array.from(document.querySelectorAll("#cvDetails button"))
    .find((b) => b.textContent.trim() === w) || null, words);
  const group = (await tnButton("Group them")).asElement();
  if (!group) { check("a class and a note picked offer Group them", false); await tn.close(); return; }
  await group.click();
  await pause(500);
  const before = await tnOwn();
  await tn.evaluate(() => {
    const by = document.querySelector("#cvDetails .cv-turn-by");
    by.value = "30";
    by.dispatchEvent(new Event("change", { bubbles: true }));
  });
  const right = (await tnButton("Turn right")).asElement();
  if (!right) { check("the group's panel offers Turn right", false); await tn.close(); return; }
  await right.click();
  await pause(600);
  const after = await tnOwn();
  const was = (k) => before.find((a) => a.key === k), now = (k) => after.find((a) => a.key === k);
  check("the group turned 30: the note turns, the class is carried round upright", now(K.note).rotate === 30 &&
    !now(K.cls).rotate && JSON.stringify(now(K.cls).at) !== JSON.stringify(was(K.cls).at),
    JSON.stringify([now(K.note).rotate, now(K.cls).rotate, was(K.cls).at, now(K.cls).at]));
  const saved = await tnFile();
  const filed = (saved.data.annotations || []).find((a) => a.key === K.cls) || {};
  check("the file is saved, the class in it with no rotate, the note with 30", saved.status === "saved" && !("rotate" in filed) &&
    ((saved.data.annotations || []).find((a) => a.key === K.note) || {}).rotate === 30, JSON.stringify([saved.status, filed]));
  // And it loads: opened again, the same two, the note turned and the class not.
  const id = await tn.evaluate(() => window.TerraneApp.Canvas.cv.id);
  await tn.goto(URL + "/#draw=" + id, { waitUntil: "networkidle0", timeout: 60000 });
  await tn.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
  await pause(500);
  const again = await tnOwn();
  check("opened again it loads, the class upright and the note turned",
    again.length === 2 && !again.find((a) => a.key === K.cls).rotate && again.find((a) => a.key === K.note).rotate === 30,
    JSON.stringify(again.map((a) => [a.key, a.rotate])));
  await tn.screenshot({ path: OUT + "/turn-group.png" });
  await tn.close();
}

/* ---- From text, on a UML diagram
 * The box offers Mermaid's class diagram; drawn, each class is as its text
 * says and a parent stands above what comes from it. */
async function textSteps() {
  const tx = await browser.newPage();
  await tx.setViewport({ width: 1440, height: 900 });
  tx.on("pageerror", (e) => errors.push(String(e)));
  tx.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await tx.evaluateOnNewDocument(() => {
    localStorage.setItem("aac.rail.shut", "1");
    localStorage.setItem("aac.insp.shut", "0");
    localStorage.setItem("aac.tour", "taken");
  });
  await tx.goto(URL + "/#draw", { waitUntil: "networkidle0", timeout: 60000 });
  await tx.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
  await pause(400);
  const txKinds = await tx.$$eval("#cvKinds .cv-kind", (bs) => bs.map((b) => b.innerText));
  await (await tx.$$("#cvKinds .cv-kind"))[txKinds.findIndex((k) => /^UML class diagram/.test(k))].click();
  await pause(500);
  await tx.keyboard.press("Escape");
  await pause(200);
  const txClick = async (selector) => {
    const r = await tx.$eval(selector, (n) => { const b = n.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; });
    await tx.mouse.click(r.x, r.y);
  };
  const txOwn = () => tx.evaluate(() => (window.TerraneApp.Canvas.cv.data.annotations || []).map((a) => JSON.parse(JSON.stringify(a))));
  const boxes = () => tx.evaluate(() => window.TerraneApp.Canvas.engine.ownBoxes());
  const openBox = async () => {
    await txClick("#cvTypeIt");
    await tx.waitForSelector(".cv-text-menu textarea", { timeout: 5000 });
    await pause(200);
  };
  const drawIt = async () => {
    await txClick(".cv-text-menu .btn.primary");
    await pause(1500);
  };
  const typeIn = (value) => tx.$eval(".cv-text-menu textarea", (n, v) => { n.value = v; }, value);
  const named = (all) => all.filter((a) => a.shape === "class").reduce((o, a) => { o[a.label] = a; return o; }, {});

  await openBox();
  const offered = await tx.evaluate(() => ({ text: document.querySelector(".cv-text-menu textarea").value,
    how: document.querySelector(".cv-text-menu .cv-text-how").textContent }));
  check("on a UML diagram From text offers Mermaid's class diagram and says how", /^classDiagram\nclass Account \{/.test(offered.text) &&
    /^Mermaid's class diagram/.test(offered.how) && /Account <\|-- Savings/.test(offered.how), JSON.stringify(offered));
  await tx.screenshot({ path: OUT + "/text-box.png" });
  const sample = offered.text;
  await drawIt();
  let all = await txOwn(), cls = named(all), at = await boxes();
  const rels = all.filter((a) => a.role === "line");
  check("the sample draws four classes, each as its text says", Object.keys(cls).sort().join() === "Account,Owner,Savings,Transaction" &&
    cls.Account.kind === "abstract" && cls.Owner.kind === "interface" && cls.Account.attributes.length === 2 &&
    cls.Account.operations[0].params === "reason: Text", JSON.stringify(Object.keys(cls)));
  const ends = rels.map((r) => [all.filter((a) => a.key === r.from)[0].label, all.filter((a) => a.key === r.to)[0].label, r.relation]);
  check("and three relationships, the right way round", JSON.stringify(ends) === JSON.stringify([["Savings", "Account", "inheritance"],
    ["Savings", "Owner", "realization"], ["Account", "Transaction", "composition"]]) &&
    JSON.stringify(rels[2].multiplicity) === JSON.stringify({ start: "1", end: "0..*" }) && rels[2].label === "holds", JSON.stringify(ends));
  // Savings's triangle and Transaction's diamond both meet Account: held
  // at one point, the diamond was drawn under the triangle.
  const runs = await tx.evaluate((keys) => keys.map((k) => window.TerraneApp.Canvas.engine.route(k)), rels.map((r) => r.key));
  const triangle = runs[0][runs[0].length - 1], diamond = runs[2][0];
  check("each end is held where the layout put it, two ends on one class apart",
    rels.every((r) => (r.from_at && r.to_at) || (r.via || []).length) && Math.abs(triangle[0] - diamond[0]) > 20,
    JSON.stringify([triangle, diamond]));
  const box = (label) => at[cls[label].key];
  check("a parent and an interface stand above the class that comes from them, a whole above its part",
    box("Account").y + box("Account").h < box("Savings").y && box("Owner").y + box("Owner").h < box("Savings").y &&
    box("Account").y + box("Account").h < box("Transaction").y,
    JSON.stringify(["Account", "Owner", "Savings", "Transaction"].map((l) => [l, box(l)])));
  const overlap = (p, q) => p.x < q.x + q.w && q.x < p.x + p.w && p.y < q.y + q.h && q.y < p.y + p.h;
  const labels = Object.keys(cls);
  check("no class lies on another", labels.every((p) => labels.every((q) => p === q || !overlap(box(p), box(q)))));
  const toast = await tx.evaluate(() => (document.querySelector(".toast") || {}).textContent || "");
  check("the toast counts classes and relationships", /Drew 4 classes and 3 relationships/.test(toast), toast);
  const data = await tx.evaluate(() => window.TerraneApp.Canvas.cv.data.drawing);
  check("the diagram says it is a UML one", data === "uml", data);
  await tx.screenshot({ path: OUT + "/text-drawn.png" });

  // A line it cannot read: named, and nothing drawn.
  await openBox();
  const kept = await tx.evaluate(() => ({ text: document.querySelector(".cv-text-menu textarea").value,
    how: document.querySelector(".cv-text-menu .cv-text-how").textContent }));
  check("opened again, the box holds the text it drew and says drawing again replaces it", kept.text === sample &&
    /^Drawn from this text before/.test(kept.how), JSON.stringify(kept.how.slice(0, 80)));
  const was = JSON.stringify(await txOwn());
  await typeIn("classDiagram\nnamespace Bank {\nclass Account\n}");
  await drawIt();
  const refused = await tx.evaluate(() => ({ said: document.querySelector(".cv-text-menu .cv-text-how").textContent,
    open: !!document.querySelector(".cv-text-menu") }));
  check("a line it cannot read is named, the box left open, and nothing drawn", refused.open &&
    refused.said === "This line cannot be read as a class diagram: \u201cnamespace Bank {\u201d" && JSON.stringify(await txOwn()) === was,
    JSON.stringify(refused));
  await tx.screenshot({ path: OUT + "/text-refused.png" });
  await tx.keyboard.press("Escape");
  await pause(200);

  // A class drawn by hand, then the text changed and drawn again.
  await txClick("#cvClass");
  await tx.waitForSelector("#cvShapeMenu:not([hidden])");
  await tx.keyboard.press("Enter");
  await tx.waitForFunction(() => document.activeElement && document.activeElement.getAttribute("data-uml-focus") === "name", { timeout: 5000 });
  await tx.keyboard.type("Branch");
  await tx.keyboard.press("Enter");
  await pause(400);
  const hand = named(await txOwn()).Branch;
  check("a class drawn by hand", !!hand);
  await openBox();
  await typeIn(sample + "Savings : -List<Order> orders\n");
  const before = await txOwn();
  await drawIt();
  all = await txOwn();
  cls = named(all);
  const lines = all.filter((a) => a.role === "line");
  check("drawn again, it replaces what it drew and leaves the class drawn by hand", Object.keys(cls).sort().join() ===
    "Account,Branch,Owner,Savings,Transaction" && cls.Branch.key === hand.key && all.length === 8 &&
    JSON.stringify(cls.Savings.attributes) === JSON.stringify([{ name: "orders", type: "List<Order>", visibility: "private" }]),
    JSON.stringify(all.map((a) => a.label || a.relation)));
  const shown = await tx.evaluate(() => [].map.call(document.querySelectorAll(".mg-surface [data-row]"), (n) => n.textContent));
  check("a type that looks like markup is shown as typed", shown.indexOf("- orders: List<Order>") !== -1, JSON.stringify(shown));
  await tx.screenshot({ path: OUT + "/text-again.png" });
  await tx.mouse.click(30, 880);
  await tx.keyboard.down("Control");
  await tx.keyboard.press("z");
  await tx.keyboard.up("Control");
  await pause(600);
  const undone = await txOwn();
  const byKey = (list) => JSON.stringify(sorted(list.slice().sort((p, q) => p.key < q.key ? -1 : 1)));
  check("one Ctrl+Z takes the drawing again back whole", byKey(undone) === byKey(before) && lines.length === 3,
    JSON.stringify([undone.length, before.length, lines.length]));

  // A drawn class is a class like any other: renamed in its panel.
  at = await boxes();
  const account = named(undone).Account.key;
  const spot = await tx.evaluate((k) => {
    const s = document.querySelector(".mg-surface").getBoundingClientRect(), o = window.TerraneApp.Canvas.engine.ownBoxes()[k];
    // Its last row, clear of the toolbar over the top of the sheet.
    return { x: s.left + o.x + 12, y: s.top + o.y + o.h - 5 };
  }, account);
  await tx.mouse.click(spot.x, spot.y);
  await pause(300);
  const picked = await tx.evaluate(() => ({ sel: (window.TerraneApp.Canvas.cv.sel || {}).keys,
    panel: document.getElementById("cvDetails") && document.getElementById("cvDetails").innerText.slice(0, 120) }));
  check("a drawn class is picked with a click, its panel shown", (picked.sel || []).join() === account, JSON.stringify(picked));
  await tx.screenshot({ path: OUT + "/text-picked.png" });
  await txClick('[data-uml-focus="name"]');
  await tx.keyboard.down("Control");
  await tx.keyboard.press("a");
  await tx.keyboard.up("Control");
  await tx.keyboard.type("Ledger");
  await tx.keyboard.press("Tab");
  await pause(400);
  check("a drawn class is renamed in its panel", named(await txOwn()).Ledger && named(await txOwn()).Ledger.key === account,
    JSON.stringify(Object.keys(named(await txOwn()))));
  await tx.screenshot({ path: OUT + "/text-renamed.png" });
  await tx.close();
}

/* ---- a table's columns, as rows
 * An entity diagram as the canvas wrote one before rows (saved through the
 * canvas's own save when no VIEW is named): an odd-spaced column, a blank
 * line between two, a crow's foot line, and a line the columns cannot say. */
async function tableSteps(view) {
  const tp = await browser.newPage();
  await tp.setViewport({ width: 1440, height: 900 });
  tp.on("pageerror", (e) => errors.push(String(e)));
  tp.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await tp.evaluateOnNewDocument(() => {
    localStorage.setItem("aac.rail.shut", "1");
    localStorage.setItem("aac.insp.shut", "0");
    localStorage.setItem("aac.tour", "taken");
  });
  await tp.goto(URL + "/#home", { waitUntil: "networkidle0", timeout: 60000 });
  if (!view) {
    const made = await tp.evaluate(() => fetch("/api/canvas/save", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ data: { title: "Table rows probe", drawing: "er", annotations: [
        { key: "shape-1", role: "shape", shape: "entity", label: "customers\n  id   uuid  PK \nname text not null\n\nemail text",
          at: [0, 0], size: [220, 130] },
        { key: "shape-2", role: "shape", shape: "entity",
          label: "orders\nid uuid pk\ncustomer_id uuid fk not null\ntotal decimal(12,2)\n\"order note\" text", at: [360, 0], size: [240, 140] },
        { key: "line-1", role: "line", from: "shape-2", to: "shape-1", heads: { start: "many", end: "one" } }] } }) })
      .then((r) => r.json()));
    view = made.id;
    check("the entity diagram made before is saved", !!view, JSON.stringify(made));
  }
  const text = () => tp.evaluate((v) => fetch("/api/view?id=" + encodeURIComponent(v)).then((r) => r.json()).then((d) => d.text), view);
  const before = await text();
  const open = async () => {
    await tp.goto(URL + "/#draw=" + view, { waitUntil: "networkidle0", timeout: 60000 });
    await tp.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
    await pause(500);
  };
  const tpClick = async (selector) => {
    const r = await tp.$eval(selector, (n) => { const b = n.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; });
    await tp.mouse.click(r.x, r.y);
    await pause(200);
  };
  const at = (key, fx, fy) => tp.evaluate((k, fx, fy) => {
    const s = document.querySelector(".mg-surface").getBoundingClientRect(), o = window.TerraneApp.Canvas.engine.ownBoxes()[k];
    return o && { x: s.left + o.x + o.w * fx, y: s.top + o.y + o.h * fy };
  }, key, fx, fy);
  // Picked by its band, clear of its rows and of the line's ends.
  const pick = async (key) => {
    const b = await at(key, 0.5, 0.08);
    await tp.mouse.click(b.x, b.y);
    await pause(300);
    return tp.evaluate(() => ((window.TerraneApp.Canvas.cv.sel || {}).keys || []).join());
  };
  const panel = () => tp.evaluate(() => {
    const box = document.querySelector("#cvDetails .cv-table");
    if (!box) return null;
    return { name: box.querySelector('[data-uml-focus="name"]').value,
      rows: Array.from(box.querySelectorAll(".cv-uml-row")).map((r) => Array.from(r.querySelectorAll("input, select"))
        .map((n) => n.value)),
      words: !!document.querySelector('#cvDetails textarea[aria-label="Words"]'),
      add: (box.querySelector(".cv-uml-add") || {}).textContent };
  });

  await open();
  const entities = (await tp.evaluate(() => window.TerraneApp.Canvas.cv.data.annotations.filter((a) => a.shape === "entity")
    .map((a) => a.key)));
  const seen = [];
  for (const key of entities) {
    seen.push([await pick(key), await panel()]);
  }
  check("each entity's panel shows its name and its columns as rows, and no words box", seen.length === 2 &&
    seen[0][0] === "shape-1" && JSON.stringify(seen[0][1].rows) === JSON.stringify([["id", "uuid", "pk"],
      ["name", "text", ""], ["email", "text", ""]]) && seen[0][1].name === "customers" && !seen[0][1].words &&
    seen[0][1].add === "+ Add column" && seen[1][1].name === "orders" && seen[1][1].rows.length === 4,
    JSON.stringify(seen));
  check("a line the columns cannot say is one field, holding it whole", await tp.evaluate(() => {
    const n = document.querySelector('[data-uml-focus="columns:3:whole"]');
    return !!n && n.value === '"order note" text' && n.getAttribute("aria-label") === "Column 4, line";
  }));
  check("each field names its column and what it is", await tp.evaluate(() =>
    ["Column 2, name", "Column 2, type", "Column 2, key", "Column 2, also"].every((s) =>
      document.querySelector('#cvDetails [aria-label="' + s + '"]'))));
  await tp.screenshot({ path: OUT + "/table-panel.png" });
  await tpClick('[data-uml-focus="columns:1:more"]');
  const also = await tp.evaluate(() => { const n = document.querySelector('[data-uml-focus="columns:1:rest"]');
    return n && n.offsetWidth ? [n.value, n.placeholder, n.closest("label").textContent] : null; });
  check("a column opened shows the rest of its line under Also", JSON.stringify(also) === '["not null","not null","Also"]',
    JSON.stringify(also));
  await tp.screenshot({ path: OUT + "/table-row-opened.png" });
  // Let go of it, then away from the diagram, as a person closes it.
  await tp.keyboard.press("Escape");
  await tp.goto(URL + "/#home", { waitUntil: "networkidle0", timeout: 60000 });
  await pause(800);
  const after = await text();
  check("opened, every entity picked and closed: the file is the same byte for byte", after === before,
    JSON.stringify([before.length, after.length]));

  // One type changed: one line of the file, and only it.
  await open();
  await pick("shape-2");
  await tpClick('[data-uml-focus="columns:1:type"]');
  await tp.keyboard.down("Control");
  await tp.keyboard.press("a");
  await tp.keyboard.up("Control");
  await tp.keyboard.type("text");
  await tp.keyboard.press("Tab");
  await pause(400);
  await tp.waitForFunction(() => /^(saved|failed)$/.test(window.TerraneApp.Canvas.cv.status), { timeout: 15000 });
  await pause(300);
  const changed = await text();
  const was = before.split("\n"), now = changed.split("\n");
  const differ = now.map((l, i) => l === was[i] ? null : [was[i], l]).filter(Boolean);
  check("one type changed, one line of the file differs", was.length === now.length && differ.length === 1 &&
    differ[0][1].trim() === "customer_id text fk not null", JSON.stringify(differ));
  check("and the focus goes on to the column's key", await tp.evaluate(() =>
    document.activeElement && document.activeElement.getAttribute("data-uml-focus")) === "columns:1:key");
  await tp.keyboard.down("Control");
  await tp.keyboard.press("z");
  await tp.keyboard.up("Control");
  await pause(500);
  const undone = await text();
  const still = await tp.evaluate(() => ({ keys: ((window.TerraneApp.Canvas.cv.sel || {}).keys || []).join(),
    panel: !!document.querySelector("#cvDetails .cv-table") }));
  check("Ctrl+Z from the panel undoes it, the entity still picked", undone === before && still.keys === "shape-2" && still.panel,
    JSON.stringify(still));

  // A column added with Enter, typed with the keyboard alone.
  await tpClick('[data-uml-focus="columns:2:name"]');
  await tp.keyboard.press("End");
  await tp.keyboard.press("Enter");
  await pause(400);
  const into = await tp.evaluate(() => document.activeElement && document.activeElement.getAttribute("data-uml-focus"));
  await tp.keyboard.type("paid_on");
  await tp.keyboard.press("Tab");
  await tp.keyboard.type("date");
  await tp.keyboard.press("Tab");
  await pause(400);
  await tp.waitForFunction(() => /^(saved|failed)$/.test(window.TerraneApp.Canvas.cv.status), { timeout: 15000 });
  const label = await tp.evaluate(() => window.TerraneApp.Canvas.cv.data.annotations.filter((a) => a.key === "shape-2")[0].label);
  check("Enter adds a column under the one typed in, and it is written as a line", into === "columns:3:name" &&
    label === 'orders\nid uuid pk\ncustomer_id uuid fk not null\ntotal decimal(12,2)\npaid_on date\n"order note" text',
    JSON.stringify([into, label]));
  // A column added and not typed in is no line, and Ctrl+Z takes it away
  // with nothing before it.
  await tpClick('[data-uml-focus="columns:3:name"]');
  await tp.keyboard.press("End");
  await tp.keyboard.press("Enter");
  await pause(400);
  const waitingRows = await tp.evaluate(() => document.querySelectorAll("#cvDetails .cv-table .cv-uml-row").length);
  await tp.keyboard.down("Control");
  await tp.keyboard.press("z");
  await tp.keyboard.up("Control");
  await pause(400);
  const dropped = { rows: await tp.evaluate(() => document.querySelectorAll("#cvDetails .cv-table .cv-uml-row").length),
    label: await tp.evaluate(() => window.TerraneApp.Canvas.cv.data.annotations.filter((a) => a.key === "shape-2")[0].label) };
  check("an empty column waits in the panel, and Ctrl+Z takes it alone away", waitingRows === 6 && dropped.rows === 5 &&
    dropped.label === label, JSON.stringify([waitingRows, dropped]));

  // A name of two words would read back as another column: the row says
  // what to change, keeps what was typed, and its line stays as it was
  // until it reads back.
  const typeInto = async (id, words) => {
    await tpClick('[data-uml-focus="' + id + '"]');
    await tp.keyboard.down("Control");
    await tp.keyboard.press("a");
    await tp.keyboard.up("Control");
    await tp.keyboard.type(words);
    await tp.keyboard.press("Tab");
    await pause(500);
  };
  const labelNow = () => tp.evaluate(() => window.TerraneApp.Canvas.cv.data.annotations.filter((a) => a.key === "shape-2")[0].label);
  const markOf = () => tp.evaluate(() => {
    const row = document.querySelector('[data-uml-focus="columns:0:name"]').closest(".cv-uml-row");
    let n = row.nextElementSibling;
    while (n && !n.classList.contains("cv-uml-row") && !n.classList.contains("cv-uml-mark")) n = n.nextElementSibling;
    return { mark: n && n.classList.contains("cv-uml-mark") ? n.textContent : "",
      typed: document.querySelector('[data-uml-focus="columns:0:name"]').value };
  });
  await typeInto("columns:0:name", "order id");
  const refused = { said: await markOf(), label: await labelNow() };
  check("a column named in two words is marked, its line kept as it was", refused.said.mark === "A column's name is one word." &&
    refused.said.typed === "order id" && refused.label === label, JSON.stringify(refused));
  await tp.screenshot({ path: OUT + "/table-refused-row.png" });
  await typeInto("columns:0:type", "uuid pk");
  const keyed = { said: await markOf(), label: await labelNow() };
  check("and with pk typed in its type still marked, the line still kept", keyed.label === label &&
    keyed.said.mark === "A column's name is one word.", JSON.stringify(keyed));
  await typeInto("columns:0:type", "uuid");
  await typeInto("columns:0:name", "order_id");
  const mended = { said: await markOf(), label: await labelNow() };
  check("put right, the mark goes and the line is written", mended.said.mark === "" &&
    mended.label === label.replace("id uuid pk", "order_id uuid pk"), JSON.stringify(mended));

  // A double-click still edits the lines as text.
  const mid = await at("shape-1", 0.5, 0.6);
  await tp.mouse.click(mid.x, mid.y, { count: 2 });
  await tp.waitForSelector(".mg-edit", { timeout: 5000 }).catch(() => {});
  const editor = await tp.evaluate(() => { const e = document.querySelector(".mg-edit"); return e && (e.value !== undefined ? e.value : e.innerText); });
  check("a double-click on the table still edits its lines as text", editor === "customers\n  id   uuid  PK \nname text not null\n\nemail text",
    JSON.stringify(editor));
  await tp.keyboard.press("Escape");
  await pause(300);

  // A short window, and a narrow one, a column opened.
  await tp.setViewport({ width: 1366, height: 620 });
  await pause(500);
  await pick("shape-2");
  // Opened, whatever it was: the page is the same one, and kept it open.
  if (await tp.$eval('[data-uml-focus="columns:1:more"]', (n) => n.getAttribute("aria-expanded")) !== "true") {
    await tpClick('[data-uml-focus="columns:1:more"]');
  }
  check("nothing in the table's panel past its edge at 1366 by 620, a column opened", (await tp.evaluate(() =>
    document.querySelector('[data-uml-focus="columns:1:rest"]').offsetWidth > 0)) && !(await tp.evaluate(overflowIn)).length,
    JSON.stringify(await tp.evaluate(overflowIn)));
  await tp.screenshot({ path: OUT + "/table-panel-1366x620.png" });
  await tp.setViewport({ width: 1100, height: 800 });
  await pause(500);
  await pick("shape-2");
  if (!(await tp.evaluate(() => document.querySelector(".shell").classList.contains("insp-over")))) await tpClick("#btnInsp");
  await pause(300);
  check("nothing in the table's panel past its edge at 1100 by 800, a column opened", (await tp.evaluate(() =>
    document.querySelector('[data-uml-focus="columns:1:rest"]').offsetWidth > 0)) && !(await tp.evaluate(overflowIn)).length,
    JSON.stringify(await tp.evaluate(overflowIn)));
  await tp.screenshot({ path: OUT + "/table-panel-1100x800.png" });
  await tp.close();
}

// ---- any other diagram's panel buttons: Delete and the arrows reach the sheet as before
const plain = await browser.newPage();
await plain.setViewport({ width: 1440, height: 900 });
plain.on("pageerror", (e) => errors.push(String(e)));
await plain.evaluateOnNewDocument(() => {
  localStorage.setItem("aac.rail.shut", "1");
  localStorage.setItem("aac.insp.shut", "0");
  localStorage.setItem("aac.tour", "taken");
});
await plain.goto(URL + "/#draw", { waitUntil: "networkidle0", timeout: 60000 });
await plain.waitForSelector(".mg-surface.takes-pointer svg", { timeout: 30000 });
await pause(400);
check("on a diagram of no kind Line is in the toolbar and Relationship is not", await plain.evaluate(() =>
  document.getElementById("cvLine").offsetWidth > 0 && !(document.getElementById("cvRelation") || {}).offsetWidth));
const ownOn = () => plain.evaluate(() => (window.TerraneApp.Canvas.cv.data.annotations || []).map((a) => JSON.parse(JSON.stringify(a))));
async function at(selector) {
  const r = await plain.$eval(selector, (n) => { const b = n.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; });
  await plain.mouse.click(r.x, r.y);
  await pause(200);
}
await at("#cvShapes");
await plain.waitForSelector("#cvShapeMenu:not([hidden])");
const rect = await plain.$$eval("#cvShapeMenu .cv-shape-item", (bs) => Math.max(0, bs.findIndex((b) => /Rectangle/.test(b.textContent))));
await (await plain.$$("#cvShapeMenu .cv-shape-item"))[rect].click();
const sheet = await plain.$eval(".mg-surface", (n) => { const b = n.getBoundingClientRect(); return { x: b.left + b.width * 0.85, y: b.top + b.height * 0.3 }; });
// Clear of the empty sheet's card in the middle.
await plain.mouse.click(sheet.x, sheet.y);
await pause(400);
check("a rectangle drawn on a diagram of no kind", (await ownOn()).length === 1, JSON.stringify(await ownOn()));
await at('#cvDetails .cv-swatch[aria-label="Mint"]');
await plain.keyboard.press("Delete");
await pause(300);
check("a fill swatch pressed, then Delete removes the shape", (await ownOn()).length === 0, JSON.stringify(await ownOn()));
await plain.keyboard.down("Control");
await plain.keyboard.press("z");
await plain.keyboard.up("Control");
await pause(400);
const back = await ownOn();
check("and Undo brings it back", back.length === 1, JSON.stringify(back));
await plain.mouse.click(sheet.x, sheet.y);
await pause(300);
await at('#cvDetails .cv-swatch[aria-label="Rose"]');
await plain.keyboard.press("ArrowRight");
await pause(300);
const nudged = (await ownOn())[0];
check("a fill swatch pressed, then ArrowRight moves the shape", !!nudged && nudged.at[0] === back[0].at[0] + 1,
  JSON.stringify([back[0].at, nudged && nudged.at]));
await plain.mouse.click(sheet.x + 10, sheet.y + 10);
await pause(300);
await at('#cvDetails .cv-swatch[aria-label="Lavender"]');
await plain.keyboard.down("Control");
await plain.keyboard.press("z");
await plain.keyboard.up("Control");
await pause(400);
const letGo = await plain.evaluate(() => ({ sel: window.TerraneApp.Canvas.cv.sel, picked: window.TerraneApp.Canvas.engine.selected() }));
check("on a diagram of no kind, Ctrl+Z from a swatch lets go of the shape, as before", !letGo.sel && !letGo.picked.length,
  JSON.stringify(letGo));
await at("#cvKeysBtn");
check("and L is Line there", /L\s+Line, the last route chosen/.test(await plain.$eval("#cvKeys", (n) => n.innerText)));
await at("#cvKeysBtn");
await plain.setViewport({ width: 1100, height: 800 });
await pause(400);
await plain.mouse.click(sheet.x - 300, sheet.y + 10);
await pause(300);
const shape = (await ownOn())[0];
const shapeAt = await plain.evaluate((k) => {
  const s = document.querySelector(".mg-surface").getBoundingClientRect(), o = window.TerraneApp.Canvas.engine.ownBoxes()[k];
  return { x: s.left + o.x + o.w / 2, y: s.top + o.y + o.h / 2 };
}, shape.key);
await plain.mouse.click(shapeAt.x, shapeAt.y);
await pause(300);
if (!(await plain.evaluate(() => document.querySelector(".shell").classList.contains("insp-over")))) await at("#btnInsp");
const stack = await plain.evaluate(() => ({ over: document.querySelector(".shell").classList.contains("insp-over"),
  z: getComputedStyle(document.querySelector(".inspector")).zIndex }));
check("and opened over the stage at 1100 by 800, the inspector stacks as it did", stack.over && stack.z === "10",
  JSON.stringify(stack));
check("no page errors", errors.length === 0, errors.join(" / "));
await browser.close();
process.exit(failed ? 1 : 0);
