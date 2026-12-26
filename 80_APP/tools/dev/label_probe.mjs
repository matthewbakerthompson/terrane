// Are the words on a canvas words, whatever they hold? maxGraph is run with
// HTML labels on, so a label its caller does not escape is live markup: a
// line's words at its start and its end were, and a link in one could be
// laid over the whole page of whoever opened the diagram.
//
//   node 80_APP/tools/dev/label_probe.mjs out/ URL
//
// On a new diagram, one of every kind of thing that carries words, each
// saying a tag, saved and opened again from its file, in both looks: no
// link, image or anything else those words name is in the drawing, each
// shows as typed, and a press far from them lands on no link.
//
// It makes a diagram, so run it on a copy of the repository. Exits 1 if a
// step does not do what it says.
import { mkdir } from "node:fs/promises";
import { launch, settled } from "../capture.mjs";

const OUT = process.argv[2];
const URL = process.argv[3];
if (!OUT || !URL) {
  console.error("usage: node label_probe.mjs OUT URL");
  process.exit(2);
}
await mkdir(OUT, { recursive: true });
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await launch();
const errors = [];
let failed = false;
function check(what, ok, said) {
  console.log((ok ? "ok   " : "FAIL ") + what + (ok || said === undefined ? "" : ": " + said));
  if (!ok) failed = true;
}
const LINK = '<a href=//evil.example style="position:fixed;inset:0;pointer-events:auto">x</a>';
const IMG = "<img src=//evil.example/x onerror=alert(1)>";
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900 });
page.on("pageerror", (e) => errors.push(String(e)));
await page.evaluateOnNewDocument(() => {
  localStorage.setItem("aac.rail.shut", "1");
  localStorage.setItem("aac.tour", "taken");
});
const ready = () => page.waitForFunction(() => window.TerraneApp && window.TerraneApp.Canvas.engine &&
  window.TerraneApp.Canvas.engine.live(), { timeout: 30000 });
await page.goto(URL + "/#draw", { waitUntil: "networkidle0", timeout: 60000 });
await ready();
await settled(page);
await pause(700);

const id = await page.evaluate((LINK, IMG) => {
  const e = window.TerraneApp.Canvas.engine;
  const at = (x, y, w, h) => ({ x, y, w: w || 260, h: h || 90 });
  const a = e.add({ role: "shape", shape: "rounded", label: "shape " + IMG + "\ncaption " + IMG, box: at(60, 80) });
  const b = e.add({ role: "shape", shape: "rounded", label: "B", box: at(760, 80) });
  e.add({ role: "line", from: a, to: b, label: "middle " + IMG, labels: { start: LINK, end: IMG } });
  e.add({ role: "note", label: "note " + IMG, box: at(60, 260) });
  e.add({ role: "text", label: "text " + IMG, box: at(400, 260) });
  e.add({ role: "note", label: "list " + IMG, box: at(760, 260), look: { list: true } });
  e.add({ role: "frame", label: "frame " + IMG, box: at(60, 420, 420, 160) });
  e.add({ role: "shape", shape: "entity", label: "entity " + IMG + "\nid " + IMG, box: at(560, 420, 420, 110) });
  e.add({ role: "shape", shape: "lifeline", label: "lifeline " + IMG, box: at(1020, 420, 420, 160) });
  e.add({ role: "shape", shape: "gateway", label: "gateway " + IMG, box: at(200, 640, 40, 40) });
  const c = e.add({ role: "shape", shape: "class", label: "class " + IMG, attributes: [{ name: "kept", type: "List<Order>" }],
    box: at(560, 640, 420, 110) });
  const d = e.add({ role: "shape", shape: "class", label: "D", box: at(1100, 640, 160, 110) });
  e.add({ role: "line", relation: "association", from: c, to: d, label: "relation " + IMG, roles: { start: "role " + IMG } });
  const pool = e.addSwimlane(at(60, 800, 700, 340));
  e.update(pool, { label: "pool " + IMG });
  e.update(e.lanes(pool)[0].key, { label: "lane " + IMG });
  return window.TerraneApp.Canvas.cv.id;
}, LINK, IMG);
await pause(800);
await page.waitForFunction(() => /^(saved|failed)$/.test(window.TerraneApp.Canvas.cv.status), { timeout: 20000 });
const kept = await page.evaluate(() => window.TerraneApp.Canvas.cv.status + " " + window.TerraneApp.Canvas.cv.id);
check("the diagram is saved", /^saved/.test(kept), kept);
if (failed) { await browser.close(); process.exit(1); }
const saved = kept.split(" ")[1] || id;
const file = await page.evaluate((v) => fetch("/api/view?id=" + v).then((r) => r.json()), saved);
const line = ((file.data || {}).annotations || []).find((x) => (x.labels || {}).start === LINK);
check("the file has the line's words as typed", !!line, JSON.stringify(file).slice(0, 300));

// Opened from its file, as somebody else would.
await page.evaluate((v) => window.history.replaceState(null, "", "#draw=" + encodeURIComponent(v)), saved);
await page.reload({ waitUntil: "networkidle0", timeout: 60000 });
await ready();
await settled(page);
await pause(700);
for (const look of ["illustrated", "tiles"]) {
  await page.evaluate((l) => window.TerraneApp.Canvas.engine.setLook(l), look);
  await pause(500);
  const saw = await page.evaluate(() => {
    const surface = document.querySelector(".mg-surface");
    const hit = document.elementFromPoint(700, 780);
    return {
      live: Array.from(surface.querySelectorAll("a, img, script, iframe, order")).map((n) => n.outerHTML.slice(0, 90)),
      text: surface.textContent.replace(/\s+/g, " "),
      over: hit && hit.closest("a") ? hit.closest("a").outerHTML.slice(0, 90) : "",
    };
  });
  check(look + ": nothing the words name is in the drawing", saw.live.length === 0, saw.live.join(" | "));
  check(look + ": a press elsewhere lands on no link", !saw.over, saw.over);
  for (const words of [LINK, IMG, "middle " + IMG, "shape " + IMG, "caption " + IMG, "note " + IMG, "text " + IMG, "list " + IMG,
    "frame " + IMG, "entity " + IMG, "lifeline " + IMG, "gateway " + IMG, "class " + IMG, "List<Order>",
    "relation " + IMG, "role " + IMG, "pool " + IMG, "lane " + IMG]) {
    // An entity's row is its first word and the rest, set apart.
    check(look + ": as typed: " + words, saw.text.replace(/\s/g, "").includes(words.replace(/\s/g, "")), saw.text.slice(0, 200));
  }
  await page.screenshot({ path: OUT + "/labels-" + look + ".png" });
}
check("no page errors", errors.length === 0, errors.join(" / "));
await browser.close();
process.exit(failed ? 1 : 0);
