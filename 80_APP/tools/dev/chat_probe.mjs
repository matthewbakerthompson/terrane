// Does an open diagram follow what an assistant writes to its file? The probe
// plays the assistant: it rewrites a draft's file with the engine's own
// writer, under a page that has it open. A new shape and `rev` + 1: on the
// sheet within five seconds, the zoom and the place kept. The same on a draft
// of records. Nothing loaded while a press is held or words are being typed.
// With a box dragged as the assistant writes: nothing saved over the file and
// nothing loaded over the sheet, one line with Reload and Keep mine, each
// doing what it says, also over a text still waiting, and leaving saving
// nothing. An edit saved before the page has looked, or already on its way,
// refused and asked about. Work under way loaded over by nothing. A person's own save loading nothing. The second
// page kept. An empty sheet fitting what arrives. A page not looked at
// asking nothing, and a diagram of the estate never. A draft that is gone
// asked about once. A draft whose text is waiting for a person (`pending`)
// opening drawn and saved, and one still being drawn (`waiting`) left alone.
// A box moved while the assistant draws: held at once with one line and
// nothing to press, nothing kept in the estate meanwhile, then Reload and Keep
// mine once the drawing is there, or the save sent again where it was refused.
//
//   node 80_APP/tools/dev/chat_probe.mjs out/ URL drafts/
//
// URL is an app started with `--drafts drafts/`. It writes drafts and saves
// them: run it on a copy. `TERRANE_PYTHON` names another python. Exits 1 if a
// step does not do what it says.
import { execFileSync } from "node:child_process";
import { mkdir, unlink } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { launch } from "../capture.mjs";

const OUT = process.argv[2];
const URL = process.argv[3];
const DRAFTS = process.argv[4];
if (!OUT || !URL || !DRAFTS) {
  console.error("usage: node chat_probe.mjs OUT URL DRAFTS");
  process.exit(2);
}
await mkdir(OUT, { recursive: true });

const ENGINE = resolve(dirname(fileURLToPath(import.meta.url)), "../../../50_ENGINE");
// The engine's writer and reader, so a file here is one a tool would write.
// Put in place whole: the app must not read half a file.
const WRITE = "import json,os,sys\nfrom terrane.sketch import yaml_text\n"
  + "p=sys.argv[1]\nopen(p+'.new','w',encoding='utf-8').write(yaml_text(json.loads(sys.stdin.read())))\n"
  + "os.replace(p+'.new',p)\n";
const READ = "import json,sys\nfrom pathlib import Path\nfrom terrane.loader import read_data_file\n"
  + "print(json.dumps(read_data_file(Path(sys.argv[1]))))\n";
const python = (code, path, input) => execFileSync(process.env.TERRANE_PYTHON || "python", ["-c", code, path],
  { input, encoding: "utf-8", env: { ...process.env, PYTHONPATH: ENGINE } });
const pathOf = (id) => resolve(DRAFTS, id + ".view.yaml");
const writeDraft = (data) => python(WRITE, pathOf(data.view_id), JSON.stringify(data));
const readDraft = (id) => JSON.parse(python(READ, pathOf(id)));
// What the assistant is told of a draft, by the tool it asks with. The model
// read is this repository's; the drafts' folder is the one the app was given.
// The tool keeps its drafts in `diagrams/` of the folder it is given: it is
// pointed at this one, whatever it is called.
const ASK = "import json,sys\nfrom pathlib import Path\nfrom terrane import agent_diagram\n"
  + "agent_diagram._folder=lambda out:Path(out)\nroot,id=json.loads(sys.stdin.read())\n"
  + "got=agent_diagram.read_diagram(Path(root),Path(sys.argv[1]),id)\n"
  + "print(json.dumps({'edited':got.get('edited'),'text':got.get('text')}))\n";
const asked = (id) => JSON.parse(python(ASK, resolve(DRAFTS), JSON.stringify([resolve(ENGINE, ".."), id])));

const stamp = Date.now() % 1000000;
function draft(name, more = {}) {
  const data = { view_id: "draft-probe-" + name + "-" + stamp, title: "Probe " + name, category: "Application",
    kind: "diagram", edges: [{ via: "interfaces" }], ...more };
  writeDraft(data);
  return data;
}
const note = (key, x, y) => ({ key, role: "note", label: key, at: [x, y], size: [160, 60] });
// What a tool's write does: the new shapes and the revision raised.
function assistant(data, more) {
  const next = { ...data, ...more, rev: (data.rev || 0) + 1 };
  writeDraft(next);
  return next;
}

const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await launch();
const errors = [];
let failed = false;
function check(what, ok, said) {
  console.log((ok ? "ok   " : "FAIL ") + what + (said !== undefined ? ": " + said : ""));
  if (!ok) failed = true;
}

// A page on a diagram, with what it asked for counted and its saves refusable.
async function open(id) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });
  const seen = { loads: 0, revs: 0, hold: null, held: null };
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => {
    // The draft taken away is the probe's own doing.
    if (m.type() === "error" && !/Failed to load resource/.test(m.text())) errors.push(m.text());
  });
  await page.setRequestInterception(true);
  page.on("request", (r) => {
    const url = r.url();
    if (/\/api\/view\?id=/.test(url)) seen.loads += 1;
    if (/\/api\/canvas\/rev/.test(url)) seen.revs += 1;
    if (seen.hold && seen.hold.test(url) && !seen.held) { seen.held = r; return; }
    r.continue();
  });
  await page.evaluateOnNewDocument(() => {
    localStorage.setItem("aac.rail.shut", "1");
    localStorage.setItem("aac.insp.shut", "0");
    localStorage.setItem("aac.tour", "taken");
  });
  await page.goto(URL + "/#draw=" + encodeURIComponent(id), { waitUntil: "networkidle0", timeout: 60000 });
  await page.waitForFunction(() => !!window.TerraneCanvasReady, { timeout: 30000 });
  await page.evaluate(() => window.TerraneCanvasReady);
  await pause(800);
  return { page, seen };
}

// Whether something comes true in time, without stopping the walk.
const within = (page, ms, fn, ...args) => page.waitForFunction(fn, { timeout: ms, polling: 100 }, ...args)
  .then(() => true, () => false);
const has = (key) => !!(window.TerraneApp.Canvas.cv && window.TerraneApp.Canvas.engine.item(key));
const view = (page) => page.evaluate(() => {
  const cy = document.getElementById("cy")._cyreg.cy;
  return JSON.stringify([+cy.zoom().toFixed(4), Math.round(cy.pan().x), Math.round(cy.pan().y)]);
});
const lookFrom = (page, zoom, x, y) => page.evaluate((z, px, py) => {
  const cy = document.getElementById("cy")._cyreg.cy;
  cy.viewport({ zoom: z, pan: { x: px, y: py } });
}, zoom, x, y);
const notice = (page) => page.evaluate(() => {
  const n = document.getElementById("cvChanged");
  return n ? n.textContent : "";
});
const where = (page, key) => page.evaluate((k) => window.TerraneApp.Canvas.engine.where(k), key);

// ---- a change arrives ----
{
  let data = draft("follows", { annotations: [note("note-1", 40, 50)] });
  const { page } = await open(data.view_id);
  await lookFrom(page, 0.8, 130, 90);
  await pause(300);
  const before = await view(page);
  data = assistant(data, { annotations: [note("note-1", 40, 50), note("note-2", 300, 50)] });
  check("a new shape in the file is on the sheet within five seconds", await within(page, 5000, has, "note-2"));
  await pause(800);
  check("the zoom and the place are kept", (await view(page)) === before, before + " -> " + (await view(page)));
  check("no line is shown", (await notice(page)) === "");
  check("Undo starts again", await page.evaluate(() => document.getElementById("cvUndo").disabled));

  // A press held.
  await page.mouse.move(900, 600);
  await page.mouse.down();
  data = assistant(data, { annotations: data.annotations.concat(note("note-3", 40, 200)) });
  await pause(4500);
  check("nothing is loaded while a press is held", !(await page.evaluate(has, "note-3")));
  await page.mouse.up();
  check("and it arrives once the press is let go", await within(page, 5000, has, "note-3"));
  await pause(800);

  // Words being typed, on the sheet.
  const at = await where(page, "note-1");
  await page.mouse.click(at.x, at.y, { count: 2 });
  const editing = await within(page, 3000, () => !!document.querySelector("textarea.mg-edit"));
  data = assistant(data, { annotations: data.annotations.concat(note("note-4", 300, 200)) });
  await pause(4500);
  check("nothing is loaded while words are being typed", editing && !(await page.evaluate(has, "note-4"))
    && await page.evaluate(() => !!document.querySelector("textarea.mg-edit")), editing ? "editing" : "no editor opened");
  await page.keyboard.press("Escape");
  await page.evaluate(() => document.activeElement && document.activeElement.blur());
  check("and it arrives once they are done", await within(page, 5000, has, "note-4"));
  await page.close();
}

// ---- a diagram of records, which the layout draws ----
{
  let data = draft("records", { scope: { pin: ["SYS-GL"] } });
  const { page } = await open(data.view_id);
  await pause(1200);
  await lookFrom(page, 0.7, 260, 140);
  await pause(400);
  const before = await view(page);
  data = assistant(data, { scope: { pin: ["SYS-GL"] }, annotations: [note("note-1", 0, 260)] });
  check("a note beside a record arrives", await within(page, 6000, has, "note-1"));
  await pause(1500);
  check("and the drawing of records keeps its zoom and place", (await view(page)) === before,
    before + " -> " + (await view(page)));
  await page.close();
}

// ---- work in hand ----
// A box carried when the assistant writes, and let go after the page has seen
// it: the save the drop would make is the one that must not go.
async function inHand(name, theirs = {}) {
  let data = draft(name, { annotations: [note("note-1", 40, 50)] });
  const { page, seen } = await open(data.view_id);
  const from = await where(page, "note-1");
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(from.x + 30, from.y + 60, { steps: 4 });
  await page.mouse.move(from.x + 80, from.y + 160, { steps: 6 });
  data = assistant(data, { annotations: [note("note-1", 40, 50), note("note-2", 300, 50)], ...theirs });
  await pause(3000);
  await page.mouse.up();
  const shown = await within(page, 5000, () => !!document.getElementById("cvChanged"));
  return { data, page, seen, shown };
}
// Where the file has each box, and its revision.
const onFile = (id) => {
  const d = readDraft(id);
  return JSON.stringify([d.rev, d.annotations.map((a) => [a.key, a.at])]);
};
// What the file holds if nothing has been saved over the assistant's write.
const written = (data) => JSON.stringify([data.rev, data.annotations.map((a) => [a.key, a.at])]);
const heldOne = async (seen) => { for (let i = 0; i < 50 && !seen.held; i += 1) await pause(100); return !!seen.held; };
const letGo = (seen) => { const r = seen.held; seen.hold = null; seen.held = null; r.continue(); };
// The page as a tab behind another, and in front again.
const shown = (page, yes) => page.evaluate((on) => {
  if (on) delete document.visibilityState;
  else Object.defineProperty(document, "visibilityState", { get: () => "hidden", configurable: true });
  document.dispatchEvent(new Event("visibilitychange"));
}, yes);
const boxAt = (page) => page.evaluate(() => JSON.stringify(window.TerraneApp.Canvas.cv.data.annotations[0].at));
const header = (page) => page.evaluate(() => document.querySelector("#viewMeta .cv-status").textContent);

{
  let { data, page, seen, shown } = await inHand("unsaved");
  const theirs = written(data);
  const moved = await boxAt(page);
  check("with a box dragged, one line says the assistant changed it, with both choices", shown
    && moved !== "[40,50]", JSON.stringify(await notice(page)) + " box at " + moved);
  await pause(3000);
  check("and the page saves nothing over the file", onFile(data.view_id) === theirs, onFile(data.view_id));
  check("and loads nothing over the work", !(await page.evaluate(has, "note-2")) && (await boxAt(page)) === moved);
  check("the header says it is not saved", (await header(page)) === "Not saved", await header(page));
  await page.screenshot({ path: resolve(OUT, "chat-notice.png") });

  // More work, and a further write, with the line up.
  await page.evaluate(() => window.TerraneApp.Canvas.engine.nudge(["note-1"], 20, 0));
  data = assistant(data, { annotations: data.annotations.concat(note("note-3", 300, 200)) });
  const again2 = written(data);
  await pause(3000);
  check("more work and a further write change nothing", onFile(data.view_id) === again2
    && await page.evaluate(() => document.querySelectorAll(".cv-changed").length === 1), onFile(data.view_id));

  if (shown) await page.click("#cvReload");
  check("Reload brings the assistant's shapes", await within(page, 6000, has, "note-3"));
  await pause(1500);
  check("and drops the person's: the box is where the file has it, the line gone, the file as it was",
    (await notice(page)) === "" && (await boxAt(page)) === "[40,50]" && onFile(data.view_id) === again2,
    onFile(data.view_id));

  // A person's own save.
  const loads = seen.loads;
  const again = await where(page, "note-1");
  await page.mouse.move(again.x, again.y);
  await page.mouse.down();
  await page.mouse.move(again.x + 20, again.y + 80, { steps: 4 });
  await page.mouse.move(again.x + 40, again.y + 120, { steps: 4 });
  await page.mouse.up();
  await within(page, 5000, () => window.TerraneApp.Canvas.cv.status === "saved");
  await pause(6000);
  const kept = readDraft(data.view_id);
  check("a person's own save loads nothing again", seen.loads === loads && JSON.stringify(kept.annotations[0].at) !== "[40,50]",
    (seen.loads - loads) + " loads, box at " + JSON.stringify(kept.annotations[0].at));
  check("and leaves the revision as the assistant left it", kept.rev === data.rev, kept.rev);

  // A page not looked at.
  await page.evaluate(() => Object.defineProperty(document, "visibilityState", { get: () => "hidden", configurable: true }));
  await pause(2500);
  const asked = seen.revs;
  await pause(5000);
  check("a page not looked at asks nothing", seen.revs === asked, seen.revs - asked);
  await page.evaluate(() => delete document.visibilityState);
  await pause(2500);
  check("and asks again once it is", seen.revs > asked, seen.revs - asked);

  // The draft gone.
  await unlink(pathOf(data.view_id));
  await pause(2500);
  const gone = seen.revs;
  await pause(5000);
  check("a draft that is gone is not asked about again", seen.revs === gone, seen.revs - gone);
  await page.close();
}

// ---- Keep mine ----
{
  const { data, page, seen, shown: up } = await inHand("mine",
    { from_text: { text: "Order > Payment", kind: "flow", keys: [], pending: true } });
  const moved = await boxAt(page);
  const loads = seen.loads;
  if (up) await page.click("#cvMine");
  await within(page, 5000, () => window.TerraneApp.Canvas.cv.status === "saved");
  await pause(5000);
  const kept = readDraft(data.view_id);
  check("Keep mine leaves the person's box in the file", kept.annotations.length === 1
    && JSON.stringify(kept.annotations[0].at) === moved && kept.rev === data.rev, onFile(data.view_id));
  check("the line is gone and the next looks load nothing", (await notice(page)) === "" && seen.loads === loads
    && !(await page.evaluate(has, "note-2")), (seen.loads - loads) + " loads");
  await page.close();
  check("a text the sheet never had goes with what was waiting", !("from_text" in kept));
  const later = await open(data.view_id);
  await pause(4000);
  check("and opening it again draws nothing over it", onFile(data.view_id) === JSON.stringify([data.rev,
    [["note-1", JSON.parse(moved)]]]), onFile(data.view_id));
  await later.page.close();
}

{
  let data = draft("pending-mine", { drawing: "flow",
    from_text: { text: "Order > Payment", kind: "flow", keys: [], pending: true } });
  const { page } = await open(data.view_id);
  await within(page, 15000, () => window.TerraneApp.Canvas.cv.status === "saved"
    && (window.TerraneApp.Canvas.cv.data.annotations || []).length === 3 && !window.TerraneApp.Canvas.cv.textChanged);
  await pause(1000);
  data = readDraft(data.view_id);
  const key = data.annotations[0].key;
  const from = await where(page, key);
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(from.x + 20, from.y + 60, { steps: 4 });
  await page.mouse.move(from.x + 40, from.y + 140, { steps: 6 });
  // As a machine with no browser writes a new text: the old keys, and waiting.
  data = assistant(data, { from_text: { ...data.from_text, text: "Refund > Ledger", pending: true } });
  await pause(3000);
  await page.mouse.up();
  await within(page, 5000, () => !!document.getElementById("cvMine"));
  await page.click("#cvMine");
  await within(page, 5000, () => window.TerraneApp.Canvas.cv.status === "saved");
  await pause(1000);
  const kept = readDraft(data.view_id);
  check("Keep mine over a waiting text keeps the sheet's own text", kept.from_text.text === "Order > Payment"
    && !("pending" in kept.from_text), JSON.stringify(kept.from_text.text) + " pending " + !!kept.from_text.pending);
  await page.close();
  const told = asked(data.view_id);
  check("and the assistant is told the person has changed it", told.edited === true, JSON.stringify(told));
  const later = await open(data.view_id);
  await pause(4000);
  const after = readDraft(data.view_id);
  check("and opening it again leaves the person's sheet", JSON.stringify(after.annotations) === JSON.stringify(kept.annotations)
    && after.from_text.text === "Order > Payment", after.annotations.map((a) => a.label).join(","));
  await later.page.close();
}

// ---- Keep mine held, a text drawn, Keep mine again ----
{
  const { data, page, seen, shown: up } = await inHand("twice");
  // The first choice's save meets a later write, so it is held and asked again.
  seen.hold = /\/api\/canvas\/save/;
  if (up) await page.click("#cvMine");
  await heldOne(seen);
  const next = assistant(data, { annotations: data.annotations.concat(note("note-3", 300, 200)) });
  if (seen.held) letGo(seen);
  await within(page, 5000, () => !!document.getElementById("cvMine"));
  await page.evaluate(() => window.TerraneApp.Canvas.drawTextAndSave("Order > Payment"));
  await page.click("#cvMine");
  await within(page, 5000, () => window.TerraneApp.Canvas.cv.status === "saved");
  await pause(1000);
  const kept = readDraft(next.view_id);
  check("a text drawn after a held Keep mine is kept by the next", !!kept.from_text
    && kept.from_text.text === "Order > Payment" && kept.rev === next.rev,
    JSON.stringify(kept.from_text && kept.from_text.text));
  await page.close();
}

// ---- an edit the page makes before it has looked ----
{
  let data = draft("hidden", { annotations: [note("note-1", 40, 50)] });
  const { page, seen } = await open(data.view_id);
  await shown(page, false);
  data = assistant(data, { annotations: [note("note-1", 40, 50), note("note-2", 300, 50)] });
  const asked = seen.revs;
  await page.evaluate(() => window.TerraneApp.Canvas.engine.nudge(["note-1"], 0, 100));
  const up = await within(page, 4000, () => !!document.getElementById("cvChanged"));
  await pause(1000);
  check("a save from a page that has not looked is refused, and asks", up && seen.revs === asked
    && onFile(data.view_id) === written(data), onFile(data.view_id));
  await page.close();
}
{
  let data = draft("back", { annotations: [note("note-1", 40, 50)] });
  const { page } = await open(data.view_id);
  await shown(page, false);
  await pause(2500);
  data = assistant(data, { annotations: [note("note-1", 40, 50), note("note-2", 300, 50)] });
  const from = await where(page, "note-1");
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await shown(page, true);
  await page.mouse.move(from.x + 40, from.y + 100, { steps: 6 });
  await page.mouse.up();
  const up = await within(page, 4000, () => !!document.getElementById("cvChanged"));
  await pause(1000);
  check("back from another tab, a box dragged at once is not saved over the write", up
    && onFile(data.view_id) === written(data), onFile(data.view_id));
  await page.close();

  let next = draft("at-once", { annotations: [note("note-1", 40, 50)] });
  const two = await open(next.view_id);
  await shown(two.page, false);
  await pause(2500);
  next = assistant(next, { annotations: [note("note-1", 40, 50), note("note-2", 300, 50)] });
  await shown(two.page, true);
  check("and a tab brought to the front looks at once", await within(two.page, 1200, has, "note-2"));
  await two.page.close();
}

// ---- work under way that no save has reached ----
{
  let data = draft("taking-off", { scope: { pin: ["SYS-GL", "SYS-CORE-LEDGER"] } });
  const { page, seen } = await open(data.view_id);
  await pause(1500);
  seen.hold = /\/api\/view\/preview/;
  await page.evaluate(() => window.TerraneApp.Canvas.select({ kind: "record", id: "SYS-GL" }));
  await page.keyboard.press("Delete");
  const out = await heldOne(seen);
  data = assistant(data, { scope: { pin: ["SYS-GL", "SYS-CORE-LEDGER"] }, annotations: [note("note-1", 0, 260)] });
  const loads = seen.loads;
  await pause(3000);
  check("nothing is loaded while a box is being taken off", out && seen.loads === loads
    && !!(await page.evaluate(() => document.getElementById("cvChanged"))), (seen.loads - loads) + " loads");
  if (out) letGo(seen);
  await pause(2000);
  check("and the save it ends in waits for the choice", onFile(data.view_id).indexOf("note-1") !== -1
    && readDraft(data.view_id).scope.pin.length === 2 && (await header(page)) === "Not saved", await header(page));
  await page.close();
}
{
  let data = draft("naming", { scope: { pin: ["SYS-GL"] } });
  const { page, seen } = await open(data.view_id);
  await pause(1500);
  // The record's own save held back, so the scratch estate keeps its names.
  seen.hold = /\/api\/save/;
  await page.evaluate(() => window.TerraneApp.Canvas.select({ kind: "record", id: "SYS-GL" }));
  await page.waitForFunction(() => !!document.querySelector("#cvDetails input[type=text], #cvDetails input:not([type])"),
    { timeout: 10000 });
  await page.type("#cvDetails input:not([type=checkbox])", " x");
  await page.evaluate(() => document.activeElement.blur());
  const loads = seen.loads;
  data = assistant(data, { scope: { pin: ["SYS-GL"] }, annotations: [note("note-1", 0, 260)] });
  const out = await heldOne(seen);
  await pause(3000);
  check("nothing is loaded while a record's name is on its way", out && seen.loads === loads
    && !(await page.evaluate(has, "note-1")), (seen.loads - loads) + " loads");
  if (out) letGo(seen);
  await pause(1500);
  check("and its saving does not say the diagram is saved", (await header(page)) === "Not saved", await header(page));
  await page.close();
}

// ---- left with the line up ----
{
  const { data, page, shown } = await inHand("left");
  const theirs = written(data);
  await page.evaluate(() => { window.location.hash = "#home"; });
  await pause(2500);
  const stayed = onFile(data.view_id) === theirs;
  await page.close();
  await pause(1000);
  check("leaving and closing with the line up save nothing", shown && stayed && onFile(data.view_id) === theirs,
    onFile(data.view_id));
}

// ---- a save already on its way when the write is made ----
{
  let data = draft("flight", { annotations: [note("note-1", 40, 50)] });
  const { page, seen } = await open(data.view_id);
  seen.hold = /\/api\/canvas\/save/;
  await page.evaluate(() => window.TerraneApp.Canvas.engine.nudge(["note-1"], 0, 100));
  await heldOne(seen);
  data = assistant(data, { annotations: [note("note-1", 40, 50), note("note-2", 300, 50)] });
  await pause(3000);
  const early = await notice(page);
  letGo(seen);
  await pause(3000);
  check("a save that lands after the write is refused, and asks", early === "" && (await notice(page)) !== ""
    && !(await page.evaluate(has, "note-2")) && onFile(data.view_id) === written(data), onFile(data.view_id));
  await page.close();
}

// ---- the page on the sheet is kept ----
{
  const pages = [{ key: "page-2", name: "Two", annotations: [note("note-2", 40, 50)] }];
  let data = draft("pages", { annotations: [note("note-1", 40, 50)], pages });
  const { page } = await open(data.view_id);
  await page.evaluate(() => window.TerraneApp.Canvas.switchPage(1));
  await pause(800);
  data = assistant(data, { pages: [{ ...pages[0], annotations: pages[0].annotations.concat(note("note-3", 300, 50)) }] });
  check("a change arrives on the second page, which stays on the sheet", await within(page, 5000, has, "note-3")
    && await page.evaluate(() => window.TerraneApp.Canvas.cv.page === 1));
  await page.close();
}

// ---- an empty sheet ----
{
  let data = draft("empty");
  const { page } = await open(data.view_id);
  data = assistant(data, { annotations: [note("note-1", 1900, 1400), note("note-2", 2200, 1400)] });
  await within(page, 5000, has, "note-2");
  await pause(800);
  const at = await where(page, "note-2");
  check("what arrives on an empty sheet is in view", !!at && at.x > 0 && at.x < 1440 && at.y > 0 && at.y < 900,
    JSON.stringify(at));
  await page.close();
}

// ---- the estate's own are not followed ----
{
  const views = await (await fetch(URL + "/api/overview")).json();
  const id = views.views.find((v) => v.viewId === "network-topology") ? "network-topology" : views.views[0].viewId;
  const { page, seen } = await open(id);
  await pause(6000);
  check("a diagram of the estate never asks for a revision", seen.revs === 0 && await page.evaluate(
    () => !!window.TerraneApp.Canvas.cv), id + ", " + seen.revs + " asked");
  await page.close();
}

// ---- what the frame is told ----
{
  const data = draft("framed", { drawing: "flow",
    from_text: { text: "Order > Payment", kind: "flow", keys: [], pending: true } });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(URL + "/#home", { waitUntil: "networkidle0", timeout: 60000 });
  await page.evaluate((src) => {
    window.__told = [];
    window.addEventListener("message", (e) => { if (e.data && e.data.terrane) window.__told.push(e.data.terrane); });
    const f = document.createElement("iframe");
    f.style.cssText = "position:fixed;inset:0;width:100%;height:100%;z-index:999";
    f.src = src;
    document.body.appendChild(f);
  }, URL + "/?framed#draw=" + encodeURIComponent(data.view_id));
  await within(page, 30000, () => window.__told.includes("ready"));
  await pause(5000);
  const told = await page.evaluate(() => window.__told);
  check("a text drawn on open is not told to the frame as an edit", (readDraft(data.view_id).annotations || []).length === 3
    && !told.includes("saved"), JSON.stringify(told));
  await page.close();
}

// ---- a text waiting for a person ----
{
  const data = draft("pending", { drawing: "flow", rev: 2,
    from_text: { text: "Order > Payment > Ship", kind: "flow", keys: [], pending: true } });
  const { page } = await open(data.view_id);
  const drawn = await within(page, 15000, () => window.TerraneApp.Canvas.cv.status === "saved"
    && (window.TerraneApp.Canvas.cv.data.annotations || []).length > 0 && !window.TerraneApp.Canvas.cv.textChanged);
  check("a draft whose text is waiting opens drawn", drawn);
  await pause(800);
  const saved = readDraft(data.view_id);
  check("and the file has its shapes and no longer says pending", (saved.annotations || []).length === 5
    && !("pending" in saved.from_text) && saved.from_text.keys.length === 5 && saved.rev === 2,
    (saved.annotations || []).length + " shapes, " + JSON.stringify(saved.from_text.keys));
  await page.screenshot({ path: resolve(OUT, "chat-pending.png") });
  await page.close();
}
{
  const data = draft("waiting", { drawing: "flow",
    from_text: { text: "Order > Payment", kind: "flow", keys: [], waiting: true } });
  const { page } = await open(data.view_id);
  await pause(4000);
  check("a text still being drawn is left alone", !(readDraft(data.view_id).annotations || []).length
    && await page.evaluate(() => !(window.TerraneApp.Canvas.cv.data.annotations || []).length));
  await page.close();
}


// ---- a person at work while the assistant draws ----
{
  const shape = (label, x) => ({ key: "t-1", role: "shape", label, at: [x, 50], size: [180, 64] });
  const text = (words, more = {}) => ({ text: words, kind: "flow", keys: ["t-1"], ...more });
  const box = (id) => JSON.stringify(readDraft(id).annotations.map((a) => [a.label, a.at]));
  const start = async (name) => {
    const data = draft(name, { drawing: "flow", rev: 1, annotations: [shape("Old", 40)], from_text: text("Old") });
    const opened = await open(data.view_id);
    const marked = { ...data, from_text: text("New", { waiting: true }) };
    writeDraft(marked);
    await opened.page.evaluate(() => window.TerraneApp.Canvas.engine.nudge(["t-1"], 0, 100));
    const up = await within(opened.page, 5000, () => !!document.querySelector("#cvChanged.is-drawing"));
    return { data, marked, up, ...opened };
  };

  let { data, up, page } = await start("mid-draw");
  const id = data.view_id;
  const moved = await boxAt(page);
  check("a box moved while the assistant draws is held, and one line says so with nothing to press", up
    && await page.evaluate(() => !document.querySelector("#cvChanged button")) && box(id) === '[["Old",[40,50]]]'
    && moved !== "[40,50]", JSON.stringify(await notice(page)));
  await page.screenshot({ path: resolve(OUT, "chat-drawing.png") });
  await page.click("#cvKeep");
  await pause(1500);
  check("and Keep in the estate waits too", readDraft(id).from_text.waiting === true
    && await page.evaluate((v) => window.TerraneApp.Canvas.cv.id === v, id));
  // The headless page's save, sent as it sends it, and not refused.
  const landed = await (await fetch(URL + "/api/canvas/save", { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id, rev: 1, data: { ...data, rev: undefined, annotations: [shape("New", 300)],
      from_text: text("New") } }) })).json();
  await page.evaluate(() => window.TerraneApp.Canvas.engine.nudge(["t-1"], 0, 20));
  await pause(3500);
  check("the assistant's page saves, and nothing of the person's goes over it before its tool is done",
    !landed.held && box(id) === '[["New",[300,50]]]'
    && await page.evaluate(() => !!document.querySelector("#cvChanged.is-drawing")), box(id));
  writeDraft({ ...readDraft(id), rev: 2 });
  check("then the line asks: Reload or Keep mine", await within(page, 5000, () => !!document.getElementById("cvMine")
    && !!document.getElementById("cvReload") && !document.querySelector(".cv-changed.is-drawing")), await notice(page));
  const mine = await boxAt(page);
  if (await page.evaluate(() => !!document.getElementById("cvMine"))) await page.click("#cvMine");
  await within(page, 5000, () => window.TerraneApp.Canvas.cv.status === "saved");
  await pause(3000);
  const kept = readDraft(id);
  check("Keep mine saves the person's sheet over it, with its text", box(id) === '[["Old",' + mine + "]]"
    && kept.rev === 2 && kept.from_text.text === "Old" && (await notice(page)) === "", box(id));
  check("and the assistant is told a person has been at it", asked(id).edited === true);
  await page.close();

  ({ data, up, page } = await start("mid-refused"));
  const there = await boxAt(page);
  // Refused: the file as it was, its revision not raised.
  writeDraft(data);
  await within(page, 6000, () => !document.getElementById("cvChanged") && window.TerraneApp.Canvas.cv.status === "saved");
  await pause(500);
  check("a draw that was refused lets what was held be saved, with nothing asked", up && (await notice(page)) === ""
    && box(data.view_id) === '[["Old",' + there + "]]" && readDraft(data.view_id).rev === 1, box(data.view_id));
  await page.close();

  ({ data, up, page } = await start("mid-gone"));
  await unlink(pathOf(data.view_id));
  const freed = await within(page, 6000, () => !document.getElementById("cvChanged"));
  await pause(500);
  check("a draft gone while its page waits: the line goes, and the page says so", up && freed
    && (await header(page)) === "Not saved"
    && await page.evaluate(() => document.body.textContent.includes("no longer there")), await header(page));
  await page.close();
}

check("no errors in the pages", !errors.length, errors.join(" | ") || undefined);
await browser.close();
process.exit(failed ? 1 : 0);
