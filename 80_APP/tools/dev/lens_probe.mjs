// The capability map as it opens, on the framework its view names, and
// under each of the others: frame V22's as-built capture, and the check
// that a pressed pill rewrites every tile's line and puts it back.
//
//   node 80_APP/tools/dev/lens_probe.mjs out/ http://127.0.0.1:8790 FW-ITIL
//
// Writes lens-open.png, lens-<other>.png and lens-all.png, and prints the
// line under a few tiles in each state.
import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { launch } from "../capture.mjs";

const [OUT, url, other = "FW-ITIL"] = process.argv.slice(2);
await mkdir(OUT, { recursive: true });
const browser = await launch();
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.goto(url + "/#view=capability-map", { waitUntil: "networkidle0" });
  await page.waitForSelector(".tile[data-id]");
  const read = () => page.evaluate(() => {
    const tiles = [...document.querySelectorAll("#tiles .tile[data-id]")];
    const pressed = document.querySelector("#subjectBar .lens-pill[aria-pressed=true]");
    return {
      pressed: pressed ? pressed.getAttribute("data-lens") : "",
      lines: tiles.filter(t => t.querySelector(".tile-sub")).length,
      places: tiles.filter(t => t.querySelector(".tile-sub.is-place")).length,
      faded: tiles.filter(t => t.classList.contains("is-lens-off")).length,
      sample: ["CAP-ACQ-02", "CAP-TECH-01", "CAP-DATA-01"].map(id => {
        const t = document.querySelector(`#tiles .tile[data-id="${id}"]`);
        const s = t && t.querySelector(".tile-sub");
        return id + ": " + (s ? s.textContent : "-") + (t && t.classList.contains("is-lens-off") ? " (faded)" : "");
      }),
    };
  });
  const press = async key => {
    await page.click(`#subjectBar .lens-pill[data-lens="${key}"]`);
    await new Promise(r => setTimeout(r, 300));
  };
  console.log("open", JSON.stringify(await read()));
  await writeFile(resolve(OUT, "lens-open.png"), await page.screenshot({ type: "png" }));
  await press(other);
  console.log(other, JSON.stringify(await read()));
  await writeFile(resolve(OUT, "lens-" + other + ".png"), await page.screenshot({ type: "png" }));
  await press("all");
  console.log("all", JSON.stringify(await read()));
  await writeFile(resolve(OUT, "lens-all.png"), await page.screenshot({ type: "png" }));
  console.log(errors.length ? "ERRORS: " + errors.join(" | ") : "ok");
} finally { await browser.close(); }
