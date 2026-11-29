// A capability's form with its Maturity section, as frame V21 draws it: a
// capability on the map pressed, Edit pressed, and the level and what it
// rests on filled without saving. Point it at an estate whose capabilities
// are its own files (the card issuer's are the business layer's import,
// which the form does not edit), as the third estate's are.
//
//   node 80_APP/tools/dev/rating_probe.mjs out/ http://127.0.0.1:8020 CAP-QUOTE
//
// Writes rating-form.png, the section filled, and rating-options.png, the
// list's words read off the select (a native list draws outside the page).
import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { launch } from "../capture.mjs";

const [OUT, url, id = "CAP-QUOTE"] = process.argv.slice(2);
await mkdir(OUT, { recursive: true });
const browser = await launch();
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.goto(url + "/#view=capability-map", { waitUntil: "networkidle0" });
  await page.waitForSelector(".tile[data-id]");
  await page.click(`.tile[data-id="${id}"]`);
  await new Promise(r => setTimeout(r, 900));
  const edit = await page.evaluateHandle(() => [...document.querySelectorAll("button")]
    .find(b => b.textContent.trim() === "Edit" && b.closest("#inspBody, aside")));
  await edit.click();
  await page.waitForSelector("#f_maturity_level");
  const options = await page.$$eval("#f_maturity_level option", os => os.map(o => o.textContent));
  await page.evaluate(() => {
    document.querySelector("#f_maturity_level").value = "3";
    document.querySelector("#f_maturity_basis").value =
      "One documented quoting procedure, followed in every region; time to quote is measured and reported monthly.";
  });
  await new Promise(r => setTimeout(r, 300));
  await writeFile(resolve(OUT, "rating-form.png"), await page.screenshot({ type: "png" }));
  console.log(options.join("\n"));
  console.log(errors.length ? "ERRORS: " + errors.join(" | ") : "ok");
} finally { await browser.close(); }
