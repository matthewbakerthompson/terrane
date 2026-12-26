// On a team server, does the canvas keep what was not saved, and leave alone
// what others saved?
//
//   node 80_APP/tools/dev/team_probe.mjs out/ URL REMOTE [case ...]
//
// URL is a team server (`terrane serve`), REMOTE the bare repository it
// clones, both throwaway: this commits to the working branch, through the
// app and by hand. The sign-in header is TEAM_HEADER, X-Test-User when not
// set. Slow and failing answers are made in the browser; what is called
// saved is read back from the server and from the repository.
//
// A line per check, pass or FAIL, and exit 1 when any failed.
import { execFileSync } from "node:child_process";
import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { launch } from "../capture.mjs";

const [OUT, url, REMOTE, ...only] = process.argv.slice(2);
if (!REMOTE) {
  console.error("usage: node team_probe.mjs out/ URL REMOTE [case ...]");
  process.exit(2);
}
const HEADER = process.env.TEAM_HEADER || "X-Test-User";
const WAIT = 120000;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
await mkdir(OUT, { recursive: true });
const browser = await launch();
const errors = [];
let failed = 0;

function check(name, ok, saw) {
  if (!ok) failed += 1;
  console.log((ok ? "pass  " : "FAIL  ") + name + (ok ? "" : "\n        saw: " + JSON.stringify(saw)));
}

async function until(what, test, ms = WAIT) {
  const end = Date.now() + ms;
  for (;;) {
    const got = await test();
    if (got) return got;
    if (Date.now() > end) throw new Error("waited too long for " + what);
    await wait(100);
  }
}

// ---- a page, and what its requests meet -----------------------------------

async function open(hash, user) {
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  await page.setExtraHTTPHeaders({ [HEADER]: user });
  await page.evaluateOnNewDocument(() => { localStorage.setItem("aac.tour", "taken"); });
  page.on("pageerror", (e) => errors.push(e.stack || e.message));
  // `rules` are asked in turn; the first that takes a request deals with it.
  const net = { rules: [], sent: [], flying: 0 };
  await page.setRequestInterception(true);
  page.on("request", async (req) => {
    const path = req.url().replace(url, "").split("?")[0];
    const body = req.method() === "POST" ? req.postData() || "" : "";
    if (req.method() === "POST") net.sent.push({ path, body });
    const rule = net.rules.find((r) => r.path === path && (!r.test || r.test(body)) && r.left !== 0);
    if (/^\/api\//.test(path)) net.flying += 1;
    try {
      if (!rule) return await req.continue();
      if (rule.left) rule.left -= 1;
      rule.met = (rule.met || 0) + 1;
      if (rule.late || rule.act === "lose") {
        // Answered with what the server says now, and handed over later, or never.
        const got = await fetch(req.url(), body ? { method: "POST", body, headers: { [HEADER]: user, "Content-Type": "application/json" } }
          : { headers: { [HEADER]: user } });
        const text = await got.text();
        if (rule.act === "lose") { rule.said = got.status; return await req.abort("connectionreset"); }
        await wait(rule.late);
        return await req.respond({ status: got.status, contentType: "application/json", body: text });
      }
      if (rule.ms) await wait(rule.ms);
      if (rule.act === "drop") return await req.abort("connectionreset");
      if (rule.act) return await req.respond(rule.act);
      return await req.continue();
    } catch (e) { return undefined; /* the page has gone */ }
  });
  const down = (req) => { if (/\/api\//.test(req.url())) net.flying -= 1; };
  page.on("requestfinished", down);
  page.on("requestfailed", down);
  await page.goto(url + "/#" + hash, { waitUntil: "networkidle0", timeout: WAIT });
  await wait(800);
  page.net = net;
  return page;
}

const refusal = (status, said) => ({ status, contentType: "application/json", body: JSON.stringify(said) });
const NOT_SENT = refusal(503, { error: "not saved: git push took longer than 30 seconds", saved: false });
const BAD_GATEWAY = { status: 502, contentType: "text/html", body: "<html><body>Bad gateway</body></html>" };

const head = (page) => page.evaluate(() => document.getElementById("viewMeta").innerText.trim());
const toasts = (page) => page.evaluate(() => [...document.querySelectorAll(".toast")].map((t) => t.innerText).join(" | "));
const asked = (page) => page.evaluate(() => { const b = document.getElementById("cvChanged"); return b ? b.innerText.replace(/\s+/g, " ") : ""; });
const described = (page) => page.evaluate(() => window.TerraneApp.Canvas.cv.data.description || "");
const shot = async (page, name) => writeFile(resolve(OUT, name + ".png"), await page.screenshot({ type: "png" }));

// No request out and none begun for a while, the canvas's timers included.
async function quiet(page, ms = 2500) {
  let since = Date.now(), seen = page.net.sent.length;
  await until("the page to be quiet", () => {
    if (page.net.flying > 0 || page.net.sent.length !== seen) { since = Date.now(); seen = page.net.sent.length; }
    return Date.now() - since > ms;
  });
}

async function saved(page) {
  await until("the head to say it is saved", async () => /^Saved as/.test(await head(page)));
}

// ---- the server and the repository, asked past any rule --------------------

async function ask(path, body) {
  const res = await fetch(url + path, { method: body ? "POST" : "GET",
    headers: Object.assign({ [HEADER]: "Probe" }, body ? { "Content-Type": "application/json" } : {}),
    body: body ? JSON.stringify(body) : undefined });
  const said = await res.json();
  if (!res.ok) throw new Error(path + ": " + said.error);
  return said;
}
const nameOf = async (id) => (await ask("/api/entity?id=" + id)).record.name;
const fileOf = async (id) => (await ask("/api/view?id=" + id)).data;

const git = (args, input) => execFileSync("git", ["-C", REMOTE, ...args], { input, encoding: "utf8", maxBuffer: 1 << 28 });
const BRANCH = "terrane/working";
// Read once more when it fails: git finds no branch at the moment a push replaces it.
function committed(path) {
  try { return git(["show", BRANCH + ":" + path]); } catch (e) { return git(["show", BRANCH + ":" + path]); }
}

// A push by hand: a commit made in the repository itself, with no clone.
function byHand(path, text) {
  const data = Buffer.from(text, "utf8");
  git(["fast-import", "--quiet"], "commit refs/heads/" + BRANCH + "\ncommitter By Hand <hand@example.com> now\n"
    .replace(" now\n", " " + Math.floor(Date.now() / 1000) + " +0000\n")
    + "data 7\nby hand\nfrom refs/heads/" + BRANCH + "^0\nM 100644 inline " + path + "\ndata " + data.length + "\n" + text + "\n");
}

const systems = (await ask("/api/list")).items.filter((i) => i.type === "systems").map((i) => i.id);
const overview = await ask("/api/overview");
if (!overview.team) throw new Error(url + " is not a team server");
console.log("model:", overview.modelName, "| systems:", systems.length);

let made = 0;
async function diagram(scope) {
  made += 1;
  const got = await ask("/api/canvas/save", { id: null, mark: "", data: { title: "Team probe " + Date.now() + " " + made, category: "Application",
    kind: "diagram", status: "Draft", description: "As it was made", edges: [{ via: "interfaces" }], scope: scope || { pin: systems.slice(0, 2) } } });
  return { id: got.id, path: got.path };
}

// ---- what a person does ----------------------------------------------------

// Typed into the panel with the keyboard, over what is there.
async function typeInto(page, sel, words) {
  await page.focus(sel);
  await page.evaluate((s) => document.querySelector(s).select(), sel);
  await page.keyboard.type(words);
}
async function pick(page, id) {
  await page.evaluate((i) => window.TerraneApp.Canvas.select({ kind: "record", id: i }), id);
  const known = await nameOf(id);
  await until("the record's name in the panel", () => page.evaluate((k) => {
    const box = [...document.querySelectorAll("#cvDetails input")].find((n) => n.value === k);
    if (box) box.id = "probeName";
    return !!box;
  }, known));
}
const DESCRIBE = "#cvDetails textarea";
async function describe(page, words) {
  await page.evaluate(() => window.TerraneApp.Canvas.select(null));
  await page.waitForSelector(DESCRIBE);
  await typeInto(page, DESCRIBE, words);
}
const blur = (page) => page.evaluate(() => document.activeElement && document.activeElement.blur());
// A box moved, a shape drawn: anything that has the sheet save itself.
const saveSheet = (page) => page.evaluate(() => { window.TerraneApp.Canvas.save().catch(() => {}); });
const sheets = (page) => page.net.sent.filter((s) => s.path === "/api/canvas/save").length;
const getLatest = (page) => page.click("#btnLatest");
const gotLatest = (page) => until("Get latest to finish", () => page.evaluate(() => !document.getElementById("btnLatest").disabled));

// ---- the cases -------------------------------------------------------------

const cases = {
  // A slow push that fails after a newer value was typed.
  async a() {
    const d = await diagram(), id = systems[0], page = await open("draw=" + d.id, "Ada");
    const older = "Older " + Date.now(), newer = "Newer " + Date.now();
    page.net.rules.push({ path: "/api/save", test: (b) => b.includes(older), ms: 4000, act: NOT_SENT, left: 1 });
    await pick(page, id);
    await typeInto(page, "#probeName", older);
    await until("the older name to be sent", () => page.net.sent.some((s) => s.body.includes(older)));
    await typeInto(page, "#probeName", newer);
    await quiet(page, 5000);
    await saveSheet(page);
    await quiet(page);
    await saved(page);
    check("a: the newer name is the one kept", (await nameOf(id)) === newer, await nameOf(id));
    const path = (await ask("/api/entity?id=" + id)).home;
    check("a: and the one in the repository", !path || !path.file || committed(path.file.replace(/\\/g, "/")).includes(newer), path);
    await page.close();
  },

  // A field's save that never got an answer it could read.
  async b() {
    for (const [how, act] of [["a dropped connection", "drop"], ["a 502 page", BAD_GATEWAY],
      ["a refusal of the value", refusal(409, { error: "that name is taken" })]]) {
      const d = await diagram(), id = systems[1], page = await open("draw=" + d.id, "Ada");
      const name = "Vault " + Date.now(), was = await nameOf(id);
      const rule = { path: "/api/save", act };
      page.net.rules.push(rule);
      await pick(page, id);
      await page.evaluate(() => {
        window.heads = [];
        new MutationObserver(() => window.heads.push(document.getElementById("viewMeta").innerText.trim()))
          .observe(document.getElementById("viewMeta"), { childList: true, subtree: true });
      });
      await typeInto(page, "#probeName", name);
      await until("the save to fail", () => rule.met);
      await until("the head to say so", async () => (await head(page)) === "Not saved", 10000).catch(() => {});
      check("b: " + how + ": the head says Not saved", (await head(page)) === "Not saved", await head(page));
      const said = await toasts(page);
      check("b: " + how + ": the toast is of the record", /The record's name was not saved/.test(said) && !/The diagram was not saved/.test(said), said);
      await saveSheet(page);
      await quiet(page);
      const heads = await page.evaluate(() => window.heads);
      check("b: " + how + ": never shown as saved, the sheet saved after it", !heads.some((h) => /^Saved/.test(h)) && (await head(page)) === "Not saved", heads);
      check("b: " + how + ": the server has the old name", (await nameOf(id)) === was, await nameOf(id));
      rule.left = 0;
      const before = page.net.sent.filter((s) => s.path === "/api/save").length;
      await saveSheet(page);
      await quiet(page);
      if (how === "a refusal of the value") {
        check("b: " + how + ": not sent again by itself", page.net.sent.filter((s) => s.path === "/api/save").length === before, page.net.sent.length);
        await typeInto(page, "#probeName", name + " II");
        await saved(page);
        check("b: " + how + ": typed again, it is saved", (await nameOf(id)) === name + " II", await nameOf(id));
      } else {
        await saved(page);
        check("b: " + how + ": sent with the next save that lands", (await nameOf(id)) === name, await nameOf(id));
      }
      await page.close();
    }
  },

  // An edit made while Get latest is on its way, and while what it brought loads.
  async c() {
    let d = await diagram(), page = await open("draw=" + d.id, "Ada");
    page.net.rules.push({ path: "/api/team/latest", ms: 3000, left: 1 });
    await getLatest(page);
    await until("Get latest to be sent", () => page.net.sent.some((s) => s.path === "/api/team/latest"));
    await describe(page, "Typed while it was asked for");
    await blur(page);
    await gotLatest(page);
    await quiet(page, 4000);
    await saved(page);
    check("c: typed while Get latest was out, on the sheet", (await described(page)) === "Typed while it was asked for", await described(page));
    check("c: typed while Get latest was out, in the file", (await fileOf(d.id)).description === "Typed while it was asked for", (await fileOf(d.id)).description);
    await page.close();

    d = await diagram();
    page = await open("draw=" + d.id, "Ada");
    const load = { path: "/api/view", late: 4000, left: 1 };
    page.net.rules.push(load);
    await getLatest(page);
    await until("the diagram to be loading again", () => load.met);
    await describe(page, "Typed while it loaded");
    await quiet(page, 5000);
    check("c: typed while it loaded, on the sheet", (await described(page)) === "Typed while it loaded", await described(page));
    await blur(page);
    await quiet(page, 5000);
    await saved(page);
    check("c: typed while it loaded, in the file", (await fileOf(d.id)).description === "Typed while it loaded", (await fileOf(d.id)).description);
    await page.close();
  },

  // Two pages on one diagram, the second's save having failed.
  async d() {
    for (const answer of ["cvMine", "cvReload"]) {
      const d = await diagram();
      const one = await open("draw=" + d.id, "Ada");
      const two = await open("draw=" + d.id, "Grace");
      const away = { path: "/api/canvas/save", act: NOT_SENT };
      two.net.rules.push(away);
      await describe(two, "Grace's");
      await blur(two);
      await until("the second page's save to fail", async () => (await head(two)) === "Not saved");
      await one.bringToFront();
      await describe(one, "Ada's");
      await blur(one);
      await until("the first page's save", async () => (await fileOf(d.id)).description === "Ada's");
      away.left = 0;
      await two.bringToFront();
      const before = sheets(two);
      await getLatest(two);
      await gotLatest(two);
      await until("the choice", () => asked(two), 15000).catch(() => {});
      await quiet(two, 4000);
      check("d: the choice is asked", /Someone else changed this diagram/.test(await asked(two)), await asked(two));
      // The sheet that failed goes before Get latest, once, and the server refuses it.
      check("d: refused once, and nothing written before the answer", sheets(two) === before + 1 && (await fileOf(d.id)).description === "Ada's",
        [sheets(two) - before, (await fileOf(d.id)).description]);
      check("d: the head says Not saved", (await head(two)) === "Not saved", await head(two));
      await shot(two, "team-choice");
      if (await asked(two)) {
        await two.click("#" + answer);
        await quiet(two, 3000);
        await saved(two);
        const want = answer === "cvMine" ? "Grace's" : "Ada's";
        check("d: " + (answer === "cvMine" ? "Keep mine" : "Reload") + " does what it says",
          (await fileOf(d.id)).description === want && (await described(two)) === want && !(await asked(two)),
          [(await fileOf(d.id)).description, await described(two), await asked(two)]);
      }
      await one.close();
      await two.close();
    }
  },

  // Two pages on one diagram and nothing failing: no save lost, no Get latest.
  async i() {
    for (const answer of ["cvMine", "cvReload"]) {
      const how = answer === "cvMine" ? "Keep mine" : "Reload";
      const d = await diagram();
      const one = await open("draw=" + d.id, "Ada");
      const two = await open("draw=" + d.id, "Grace");
      await one.bringToFront();
      await describe(one, "Ada's");
      await blur(one);
      await until("the first page's save", async () => (await fileOf(d.id)).description === "Ada's");
      await quiet(one);
      check("i: the first is not asked about its own save", (await asked(one)) === "" && /^Saved as/.test(await head(one)), await asked(one));
      await two.bringToFront();
      const before = sheets(two);
      await describe(two, "Grace's");
      await blur(two);
      await until("the choice", () => asked(two), 15000).catch(() => {});
      await quiet(two, 4000);
      check("i: the second is asked", /Someone else changed this diagram/.test(await asked(two)), await asked(two));
      check("i: the repository still holds the first's drawing", committed(d.path).includes("Ada's") && !committed(d.path).includes("Grace's"),
        committed(d.path).slice(0, 300));
      const held = sheets(two);
      check("i: sent once and refused", held === before + 1, held - before);
      // Drawn on while the choice waits: kept on the sheet, and not sent.
      await describe(two, "Grace's own");
      await blur(two);
      await quiet(two, 3000);
      check("i: nothing more is sent before the answer", sheets(two) === held, sheets(two) - held);
      await two.click("#" + answer);
      await quiet(two, 3000);
      await saved(two);
      const want = answer === "cvMine" ? "Grace's own" : "Ada's";
      check("i: " + how + " does what it says", committed(d.path).includes(want) && (await described(two)) === want && !(await asked(two)),
        [committed(d.path).slice(0, 300), await described(two), await asked(two)]);
      await describe(two, "Grace, after " + how);
      await blur(two);
      await quiet(two, 3000);
      check("i: after " + how + ", the next save lands unasked", committed(d.path).includes("Grace, after " + how) && !(await asked(two)),
        [await head(two), await asked(two)]);
      await one.close();
      await two.close();
    }
  },

  // The page's own save landed and its answer was lost: nobody else wrote.
  async j() {
    const d = await diagram(), page = await open("draw=" + d.id, "Ada");
    const lost = { path: "/api/canvas/save", act: "lose", left: 1 };
    page.net.rules.push(lost);
    await describe(page, "Landed, not heard of");
    await blur(page);
    await until("the save to be called failed", async () => (await head(page)) === "Not saved");
    check("j: the save landed", lost.said === 200 && committed(d.path).includes("Landed, not heard of"), lost.said);
    await describe(page, "Typed after it");
    await blur(page);
    await quiet(page, 4000);
    check("j: not asked", (await asked(page)) === "", await asked(page));
    check("j: the next save lands", /^Saved as/.test(await head(page)) && committed(d.path).includes("Typed after it"), await head(page));

    // The same, and then somebody else does write.
    page.net.rules.push({ path: "/api/canvas/save", act: "lose", left: 1 });
    await describe(page, "Lost again");
    await blur(page);
    await until("the save to be called failed", async () => (await head(page)) === "Not saved");
    const now = await ask("/api/view?id=" + d.id);
    await ask("/api/canvas/save", { id: d.id, mark: now.mark, data: Object.assign(now.data, { description: "Grace's" }) });
    await describe(page, "Over Grace's");
    await blur(page);
    await until("the choice", () => asked(page), 15000).catch(() => {});
    check("j: asked when somebody did write", /Someone else changed this diagram/.test(await asked(page)) && committed(d.path).includes("Grace's"), await asked(page));
    // A text drawn goes past the hold an assistant's drawing puts on a save, and not past this one.
    const drew = await page.evaluate(() => window.TerraneApp.Canvas.drawTextAndSave("Till > Ledger"));
    await quiet(page, 3000);
    check("j: a text drawn while the choice waits is not written either", /changed while it was drawn/.test(drew.error || "")
      && committed(d.path).includes("Grace's") && !!(await asked(page)), [drew, committed(d.path).slice(0, 300)]);
    await page.close();
  },

  // The diagram removed by someone else while it is open.
  async k() {
    for (const answer of ["cvMine", "cvReload"]) {
      const d = await diagram(), page = await open("draw=" + d.id, "Ada");
      await ask("/api/view/delete", { id: d.id, mark: (await ask("/api/view?id=" + d.id)).mark });
      await describe(page, "Ada's");
      await blur(page);
      await until("the choice", () => asked(page), 15000).catch(() => {});
      check("k: the bar says it was removed", /Someone else removed this diagram/.test(await asked(page)), await asked(page));
      const there = () => git(["ls-tree", "-r", "--name-only", BRANCH]).split("\n").includes(d.path);
      check("k: it is not written again before the answer", !there(), d.path);
      if (answer === "cvMine") await shot(page, "team-removed");
      await page.click("#" + answer);
      await quiet(page, 3000);
      if (answer === "cvMine") {
        await saved(page);
        check("k: Keep mine writes it again under its id", there() && (await fileOf(d.id)).description === "Ada's", await head(page));
      } else {
        const at = await page.evaluate(() => ({ canvas: !!window.TerraneApp.Canvas.cv, view: window.TerraneApp.state.viewId, hash: location.hash }));
        check("k: Reload leaves the canvas for a view that is there", !at.canvas && !!at.view && at.view !== d.id && !there(), at);
      }
      await page.close();
    }
  },

  // The other direction: a panel opened before the canvas's save.
  async l() {
    const scope = { include: [{ type: "systems", where: { id_in: systems.slice(0, 2) } }] };
    const said = (page) => page.evaluate(() => { const b = document.getElementById("drawerSaid"); return b ? b.innerText.replace(/\s+/g, " ") : ""; });
    const press = (page, words) => page.evaluate((w) => [...document.querySelectorAll("#drawer button")].find((b) => b.innerText.trim() === w).click(), words);
    const ABOUT = '#drawerBody textarea[aria-label="Description"]', TEXT = '#drawerBody textarea[aria-label="View source"]';
    for (const panel of ["the parts", "the file"]) {
      const d = await diagram(scope);
      const page = await open("view=" + d.id, "Grace");
      await page.click("#btnEditView");
      await page.waitForSelector(ABOUT);
      await quiet(page, 1500);
      const ada = await open("draw=" + d.id, "Ada");
      await describe(ada, "Ada's");
      await blur(ada);
      await until("the canvas's save", async () => (await fileOf(d.id)).description === "Ada's");
      await ada.close();
      await page.bringToFront();
      let box = ABOUT;
      const typed = () => page.evaluate((s) => document.querySelector(s).value, box);
      await typeInto(page, ABOUT, "Grace's");
      await quiet(page, 1500);
      // Handed to the text editor after Ada's save, it is still the older text.
      if (panel === "the file") { await press(page, "Edit the file instead"); await page.waitForSelector(TEXT); box = TEXT; }
      await press(page, "Save");
      await until("the panel to say so", () => said(page), 15000).catch(() => {});
      check("l: " + panel + ": the panel says someone else changed it", /Someone else changed this diagram/.test(await said(page)), await said(page));
      check("l: " + panel + ": what was typed is still there", (await typed()).includes("Grace's"), await typed());
      check("l: " + panel + ": the canvas's save is not lost", committed(d.path).includes("Ada's"), committed(d.path).slice(0, 300));
      await shot(page, panel === "the file" ? "team-panel-file" : "team-panel-parts");
      await press(page, "Load it as it is now");
      await until("the panel on the file as it is", async () => (await typed().catch(() => "")).includes("Ada's"), 15000).catch(() => {});
      check("l: " + panel + ": loaded as it is now", (await typed()).includes("Ada's") && !(await said(page)), await typed());
      await typeInto(page, box, panel === "the file" ? (await typed()).replace("Ada's", "Grace, after") : "Grace, after");
      await quiet(page, 1500);
      await press(page, "Save");
      await until("the panel to close", () => page.evaluate(() => document.getElementById("drawer").hidden), 30000).catch(() => {});
      check("l: " + panel + ": and then it is saved", committed(d.path).includes("Grace, after"), await said(page));
      await page.close();
    }
  },

  // The panel closed while its save is out, and then the save is refused: said
  // in the panel it was hidden, or it was about the wrong one.
  async n() {
    const scope = { include: [{ type: "systems", where: { id_in: systems.slice(0, 2) } }] };
    const d = await diagram(scope), other = await diagram(scope);
    for (const then of ["closed", "another opened"]) {
      const page = await open("view=" + d.id, "Grace");
      await page.click("#btnEditView");
      await page.waitForSelector('#drawerBody textarea[aria-label="Description"]');
      await quiet(page, 1500);
      const now = await ask("/api/view?id=" + d.id);
      await ask("/api/view/compose", { id: d.id, mark: now.mark, data: Object.assign({}, now.data, { description: "Ada's, " + then }) });
      await typeInto(page, '#drawerBody textarea[aria-label="Description"]', "Grace's");
      page.net.rules.push({ path: "/api/view/compose", ms: 3000, left: 1 });
      await page.click("#drawerSave");
      await page.click("#drawerCancel");
      if (then !== "closed") {
        await page.evaluate((id) => { location.hash = "view=" + id; }, other.id);
        await page.evaluate(() => document.getElementById("btnEditView").click());
        await page.waitForSelector('#drawerBody textarea[aria-label="Description"]');
      }
      await until("the refusal", async () => /Its panel is closed/.test(await toasts(page)), 20000).catch(() => {});
      check("n: " + then + ": a toast says it was not saved", /Not saved.*\s*Someone else changed this diagram/.test(await toasts(page)), await toasts(page));
      check("n: " + then + ": no panel says it", !(await page.evaluate(() => !!document.getElementById("drawerSaid"))), "said in a panel");
      check("n: " + then + ": the other's save is not lost", committed(d.path).includes("Ada's, " + then), committed(d.path).slice(0, 300));
      await page.close();
    }
  },

  // A thing hidden from the diagram, and the diagram then drawn on, by one person.
  async m() {
    const d = await diagram(), page = await open("view=" + d.id, "Ada");
    await page.evaluate((id) => {
      window.TerraneApp.state.selectedId = id;
      document.getElementById("cy").dispatchEvent(new KeyboardEvent("keydown", { key: "Delete", bubbles: true }));
    }, systems[0]);
    await until("it to be hidden", () => !committed(d.path).includes(systems[0]));
    await quiet(page);
    await page.click("#btnEditView");
    await until("the canvas", () => page.evaluate(() => !!window.TerraneApp.Canvas.cv));
    await quiet(page);
    await describe(page, "Drawn on after");
    await blur(page);
    await quiet(page, 3000);
    check("m: not asked about the person's own change", (await asked(page)) === "" && /^Saved as/.test(await head(page)), [await asked(page), await head(page)]);
    check("m: both changes are in the file", committed(d.path).includes("Drawn on after") && !committed(d.path).includes(systems[0]), committed(d.path));
    await page.close();
  },

  // The branch moved by hand: the save is refused and Get latest pressed.
  async e() {
    const d = await diagram(), page = await open("draw=" + d.id, "Ada");
    byHand(d.path, committed(d.path).replace("As it was made", "By hand"));
    await describe(page, "Ada's");
    await blur(page);
    await until("the save to be refused", async () => (await head(page)) === "Not saved");
    await getLatest(page);
    await gotLatest(page);
    await until("the choice", () => asked(page), 15000).catch(() => {});
    await quiet(page, 4000);
    check("e: this diagram changed by hand: asked", /Someone else changed this diagram/.test(await asked(page)), await asked(page));
    check("e: this diagram changed by hand: left as it came in", committed(d.path).includes("By hand"), committed(d.path).slice(0, 300));
    await page.close();

    // Another file moved: nobody's work is in the way, so nobody is asked.
    const own = await diagram(), other = await diagram(), next = await open("draw=" + own.id, "Ada");
    byHand(other.path, committed(other.path).replace("As it was made", "By hand"));
    await describe(next, "Ada's own");
    await blur(next);
    await until("the save to be refused", async () => (await head(next)) === "Not saved");
    await getLatest(next);
    await gotLatest(next);
    await quiet(next, 4000);
    check("e: another file changed: not asked", (await asked(next)) === "", await asked(next));
    await saved(next);
    check("e: another file changed: sent again and in the repository", committed(own.path).includes("Ada's own"), await head(next));
    await next.close();
  },

  // A fuller file, saved by this page: what the server wrote is not taken
  // for somebody else's change.
  async g() {
    const d = await diagram(), page = await open("draw=" + d.id, "Ada");
    const sheet = await page.evaluate(() => { const b = document.getElementById("cy").getBoundingClientRect(); return [b.left, b.top]; });
    await page.click("#cvNote");
    await page.mouse.click(sheet[0] + 140, sheet[1] + 200);
    await page.keyboard.type("A note of the diagram's own  ");
    await page.keyboard.press("Escape");
    await describe(page, "Two lines\nof it, with a colon: and a # mark \n");
    await blur(page);
    // A record carried across the sheet, which gives the file positions.
    const at = await page.evaluate((id) => {
      const cy = window.TerraneApp.state.cy, p = cy.getElementById(id).renderedPosition(), b = document.getElementById("cy").getBoundingClientRect();
      return [b.left + p.x, b.top + p.y];
    }, systems[0]);
    await page.mouse.move(at[0], at[1]);
    await page.mouse.down();
    await page.mouse.move(at[0] + 90, at[1] - 70, { steps: 8 });
    await page.mouse.up();
    await quiet(page);
    await saved(page);
    const file = await fileOf(d.id);
    check("g: the file has a note and positions", !!(file.annotations || []).length && !!file.positions, file);
    page.net.rules.push({ path: "/api/canvas/save", act: NOT_SENT, left: 1 });
    await saveSheet(page);
    await until("the save to fail", async () => (await head(page)) === "Not saved");
    const before = sheets(page);
    await getLatest(page);
    await gotLatest(page);
    await quiet(page, 4000);
    check("g: not asked", (await asked(page)) === "", await asked(page));
    check("g: the sheet that failed was sent again before Get latest",
      sheets(page) > before && page.net.sent.findIndex((s) => s.path === "/api/team/latest")
        > page.net.sent.map((s) => s.path).lastIndexOf("/api/canvas/save"), page.net.sent.map((s) => s.path));
    await saved(page);
    await page.close();
  },

  // A name kept unsaved on the canvas, and the record then saved another way.
  async h() {
    const id = systems[0];
    // The name typed on the canvas and lost on its way, kept there.
    async function keptUnsaved(older) {
      const d = await diagram(), page = await open("draw=" + d.id, "Ada");
      page.net.rules.push({ path: "/api/save", test: (b) => b.includes(older), act: "drop", left: 1 });
      await pick(page, id);
      await typeInto(page, "#probeName", older);
      await until("the older name to fail", async () => (await head(page)) === "Not saved");
      return page;
    }
    async function throughTheForm(page, newer) {
      await page.evaluate(() => [...document.querySelectorAll("#cvDetails button")].find((b) => b.innerText.trim() === "Every field").click());
      await page.waitForSelector("#f_name");
      await typeInto(page, "#f_name", newer);
      // By the keyboard: the toast of the name is over the button for its nine seconds.
      await page.focus("#drawerSave");
      await page.keyboard.press("Enter");
    }
    const inRepository = async () => committed((await ask("/api/entity?id=" + id)).home.file.replace(/\\/g, "/"));
    const ends = async (page, how, name) => {
      await quiet(page);
      await saveSheet(page);
      await quiet(page);
      await until("the head to settle", async () => /^Saved as/.test(await head(page)), 15000).catch(() => {});
      check("h: " + how, (await nameOf(id)) === name && (await inRepository()).includes(name), await nameOf(id));
      check("h: " + how + ": the head says saved", /^Saved as/.test(await head(page)), await head(page));
      await page.close();
    };

    let older = "Older " + Date.now(), newer = "Form " + Date.now(), page = await keptUnsaved(older);
    await throughTheForm(page, newer);
    await until("the form to close", () => page.evaluate(() => document.getElementById("drawer").hidden));
    await ends(page, "saved in Every field, the newer name stays", newer);

    // The sheet lands while the form's save is still out.
    older = "Older " + Date.now(); newer = "Form " + Date.now(); page = await keptUnsaved(older);
    page.net.rules.push({ path: "/api/save", test: (b) => b.includes(newer), late: 4000, left: 1 });
    await throughTheForm(page, newer);
    await until("the form to be sent", () => page.net.sent.some((s) => s.body.includes(newer)));
    await saveSheet(page);
    await until("the form to close", () => page.evaluate(() => document.getElementById("drawer").hidden));
    await ends(page, "the sheet saved while the form's save is out, the newer name stays", newer);

    // Another field written elsewhere, as moving a box does: the name is still owed.
    older = "Older " + Date.now(); page = await keptUnsaved(older);
    await page.evaluate((i) => window.TerraneApp.api("/api/save", { type: "systems", id: i, patch: true, values: { criticality: "High" } }), id);
    check("h: another field saved elsewhere: the name still says Not saved", (await head(page)) === "Not saved", await head(page));
    await ends(page, "another field saved elsewhere, the name is still sent", older);
  },

  // A form opened while Get latest is out, which then finds a conflict.
  async f() {
    const page = await open("home", "Ada"), id = systems[0];
    page.net.rules.push({ path: "/api/team/latest", ms: 3000, left: 1,
      act: refusal(409, { error: "not taken in", files: ["10_MODEL/systems/SYS-X.yaml"] }) });
    const record = (await ask("/api/entity?id=" + id)).record;
    await getLatest(page);
    await until("Get latest to be sent", () => page.net.sent.some((s) => s.path === "/api/team/latest"));
    await page.evaluate((i, r) => window.TerraneApp.openEntityEditor("systems", i, r), id, record);
    await page.waitForSelector("#f_name");
    await typeInto(page, "#f_name", "Typed in the form");
    await gotLatest(page);
    await wait(500);
    const kept = await page.evaluate(() => { const f = document.getElementById("f_name"); return f && f.value; });
    check("f: the form and what was typed in it stay", kept === "Typed in the form", kept);
    check("f: the conflict is said all the same", /SYS-X\.yaml/.test(await toasts(page)), await toasts(page));
    await page.close();
  },
};

try {
  for (const name of only.length ? only : Object.keys(cases)) {
    try { await cases[name](); } catch (e) { check(name + ": ran to its end", false, e.message); }
  }
} finally {
  await browser.close();
}
check("no page errors", !errors.length, errors);
console.log(failed ? failed + " failed" : "all passed");
process.exitCode = failed ? 1 : 0;
