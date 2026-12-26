"""The diagram as a panel in the chat: the page an MCP client that shows
"apps" puts beside a diagram tool's reply.

A link to the canvas is a second window. This is the diagram where the
conversation is, and it is the canvas: the page frames the app's own
canvas on the draft (`?embed=1`, the canvas without its sidebar), so
every drawing tool the app has is here and there is no second, lesser
editor to keep up with it. The owner, of the first panel, which could
only select, take off and add a box: "the sketch area should have the
same functionality as our actual drawing tools".

A client lets such a page frame only the addresses the server names
(`_meta.ui.csp.frameDomains`), and the app is on the machine the server
is on, so the canvas shows where the client is on that machine too and
allows the frame. Where it does not show within a few seconds, the page
says so and falls back to a simpler view of its own, which holds
everything it needs, since a client gives such a page no network: the
drawing from the server's own tools, called through the client
(`diagram_panel`, `change_diagram`), dragged about and zoomed, a record
taken off or a sketch box put on, and the full canvas one press away.

The page speaks the MCP Apps protocol to the client by `postMessage`:
`ui/initialize`, then the tool's result arrives, and it asks for what it
needs with `tools/call`. It says what a person did here to the model
(`ui/update-model-context`), so the next thing asked in the chat is
answered about the diagram as it now is.
"""

from __future__ import annotations

#: The address of the page, as a tool's `_meta.ui.resourceUri` names it.
URI = "ui://terrane/diagram.html"

HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Diagram</title>
<style>
  :root {
    --bg: var(--color-background-primary, #ffffff);
    --panel: var(--color-background-secondary, #f6f5f1);
    --ink: var(--color-text-primary, #16181d);
    --soft: var(--color-text-secondary, #5b6170);
    --line: var(--color-border-primary, #dcdad3);
    --accent: #2f6f5e;
    --warn: #8a5a00;
    font-family: var(--font-sans, system-ui, -apple-system, "Segoe UI", sans-serif);
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; background: var(--bg); color: var(--ink); font-size: 14px; }
  .wrap { display: flex; flex-direction: column; height: 640px; border: 1px solid var(--line); border-radius: 10px;
    overflow: hidden; }
  .wrap.canvas header, .wrap.canvas footer { display: none; }
  .full { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; background: var(--bg); z-index: 2; }
  header { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border-bottom: 1px solid var(--line);
    background: var(--panel); flex-wrap: wrap; }
  header h1 { font-size: 15px; font-weight: 600; margin: 0 6px 0 0; flex: 1 1 160px; min-width: 0;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  button { font: inherit; color: var(--ink); background: var(--bg); border: 1px solid var(--line);
    border-radius: 7px; padding: 5px 10px; cursor: pointer; }
  button:hover { border-color: var(--soft); }
  button.main { background: var(--ink); color: var(--bg); border-color: var(--ink); }
  button:disabled { opacity: .5; cursor: default; }
  .stage { position: relative; flex: 1 1 auto; overflow: hidden; background: var(--bg); cursor: grab;
    touch-action: none; }
  .stage.dragging { cursor: grabbing; }
  .stage svg { position: absolute; left: 0; top: 0; transform-origin: 0 0; user-select: none; }
  .stage svg .node, .stage svg .own { cursor: pointer; }
  .stage svg .picked { outline: 3px solid var(--accent); outline-offset: 3px; }
  .zoom { position: absolute; right: 10px; bottom: 10px; display: flex; gap: 4px; }
  .zoom button { padding: 3px 9px; }
  .empty { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
    color: var(--soft); padding: 20px; text-align: center; }
  .empty[hidden] { display: none; }
  footer { border-top: 1px solid var(--line); background: var(--panel); padding: 8px 10px; min-height: 44px;
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  footer .what { flex: 1 1 200px; min-width: 0; color: var(--soft); }
  footer .what b { color: var(--ink); font-weight: 600; }
  .tag { font-size: 12px; color: var(--warn); border: 1px solid currentColor; border-radius: 999px;
    padding: 1px 8px; margin-left: 6px; white-space: nowrap; }
  .form { display: flex; gap: 6px; flex: 1 1 260px; }
  input { font: inherit; flex: 1 1 auto; min-width: 0; padding: 5px 8px; border: 1px solid var(--line);
    border-radius: 7px; background: var(--bg); color: var(--ink); }
  .said { color: var(--warn); }
</style>
</head>
<body>
<div class="wrap" id="wrap">
  <header>
    <h1 id="title">Diagram</h1>
    <button id="sketch" type="button">Add a sketch box</button>
    <button id="open" type="button" class="main">Open on the canvas</button>
  </header>
  <div class="stage" id="stage">
    <div class="empty" id="empty">Waiting for the diagram.</div>
    <div class="zoom">
      <button id="out" type="button" aria-label="Zoom out">&minus;</button>
      <button id="fit" type="button">Fit</button>
      <button id="in" type="button" aria-label="Zoom in">+</button>
    </div>
  </div>
  <footer id="foot"><span class="what" id="what">Press a box to see what it is.</span></footer>
</div>
<script>
(function () {
  "use strict";
  var next = 1, waiting = {}, state = null, picked = null, view = { x: 0, y: 0, k: 1 }, size = { w: 1, h: 1 };
  var $ = function (id) { return document.getElementById(id); };

  // --- the client, by message --------------------------------------------
  function send(method, params) {
    var id = next++;
    window.parent.postMessage({ jsonrpc: "2.0", id: id, method: method, params: params || {} }, "*");
    return new Promise(function (ok, no) { waiting[id] = { ok: ok, no: no }; });
  }
  function tell(method, params) {
    window.parent.postMessage({ jsonrpc: "2.0", method: method, params: params || {} }, "*");
  }
  window.addEventListener("message", function (event) {
    var m = event.data;
    if (m && m.terrane && canvas && event.source === canvas.frame.contentWindow) { fromCanvas(m); return; }
    if (!m || m.jsonrpc !== "2.0") return;
    if (m.id !== undefined && !m.method) {
      var w = waiting[m.id];
      if (!w) return;
      delete waiting[m.id];
      if (m.error) w.no(new Error(m.error.message || "the client refused")); else w.ok(m.result);
      return;
    }
    if (m.method === "ui/notifications/tool-result") fromResult(m.params);
    else if (m.method === "ui/notifications/host-context-changed") themed(m.params);
    else if (m.method === "ui/resource-teardown" && m.id !== undefined) {
      window.parent.postMessage({ jsonrpc: "2.0", id: m.id, result: {} }, "*");
    }
  });
  function themed(context) {
    var vars = context && context.styles && context.styles.variables;
    if (vars) Object.keys(vars).forEach(function (k) { document.documentElement.style.setProperty(k, vars[k]); });
  }

  // --- what a tool said ---------------------------------------------------
  function parsed(result) {
    if (!result) return null;
    if (result.structuredContent && result.structuredContent.diagram) return result.structuredContent;
    var parts = result.content || [];
    for (var i = 0; i < parts.length; i++) {
      if (parts[i].type === "text") {
        try { var d = JSON.parse(parts[i].text); if (d && typeof d === "object") return d; } catch (e) { /* not it */ }
      }
    }
    return null;
  }
  function fromResult(result) {
    var said = parsed(result);
    if (!said) return;
    if (said.state === "drawn" && said.diagram) { load(said.diagram, said.edit); return; }
    if (said.diagram && state) { note(sentence(said)); load(said.diagram, state.edit); return; }
    note(sentence(said));
  }
  function sentence(said) {
    if (said.said) return said.said;
    if (said.problems && said.problems.length) return said.problems[0];
    return "";
  }
  function call(name, args) {
    return send("tools/call", { name: name, arguments: args }).then(function (result) {
      var said = parsed(result);
      if (!said) throw new Error("the server sent nothing to read");
      if (said.state === "refused") throw new Error(said.said || "refused");
      return said;
    });
  }
  function load(diagram, edit) {
    return call("diagram_panel", { diagram: diagram }).then(function (got) {
      got.edit = edit || got.edit || (state && state.edit) || "";
      state = got;
      picked = null;
      draw(true);
      showCanvas();
    }).catch(function (e) { note(e.message); });
  }

  // --- the canvas itself, framed -----------------------------------------
  var canvas = null, noCanvas = false, turn = 0, toldTimer = null;
  function showCanvas() {
    if (noCanvas || !state || !state.edit || state.framed === false) return;
    var at = state.edit.split("/#");
    if (at.length !== 2) return;
    turn += 1;
    var address = at[0] + "/?embed=1&turn=" + turn + "#" + at[1];
    if (canvas) { canvas.frame.src = address; return; }     // changed in the chat: drawn again
    var frame = document.createElement("iframe");
    frame.className = "full";
    frame.title = "The diagram on the Terrane canvas";
    frame.hidden = true;                                    // the simpler view shows until the canvas is up
    frame.src = address;
    canvas = { frame: frame, up: false };
    $("stage").appendChild(frame);
    setTimeout(function () {
      if (canvas && !canvas.up) {
        canvas.frame.remove();
        canvas = null;
        noCanvas = true;
        note("The full canvas could not be shown here, so this is a simpler view. "
          + "Open on the canvas has every drawing tool.");
      }
    }, 8000);
  }
  function fromCanvas(m) {
    if (m.terrane === "ready") {
      canvas.up = true;
      canvas.frame.hidden = false;
      $("wrap").classList.add("canvas");
      return;
    }
    if (m.terrane !== "saved" && m.terrane !== "kept") return;
    var kept = m.terrane === "kept";
    clearTimeout(toldTimer);
    toldTimer = setTimeout(function () {
      // So what is asked next in the chat is answered about the diagram as it is.
      send("ui/update-model-context", { content: [{ type: "text", text: kept
        ? "The person kept diagram " + state.diagram + " in the estate, on the canvas in the chat. It is now the "
          + "estate's own diagram " + m.id + ", and no longer a draft you can change."
        : "The person changed diagram " + state.diagram + " by hand, on the canvas in the chat. Call read_diagram "
          + "before you describe it or change it." }] }).catch(function () {});
    }, kept ? 0 : 1500);
  }

  // --- the drawing --------------------------------------------------------
  function draw(refit) {
    $("title").textContent = state.title || "Diagram";
    $("open").disabled = !state.edit;
    $("open").title = state.edit ? "Open this diagram on the Terrane canvas, in the browser"
      : "This server was started without the canvas";
    var stage = $("stage"), old = stage.querySelector("svg");
    if (old) old.remove();
    $("empty").hidden = true;
    var box = document.createElement("div");
    box.innerHTML = state.svg;                      // the server's own drawing
    var svg = box.querySelector("svg");
    if (!svg) { $("empty").hidden = false; $("empty").textContent = "The diagram could not be shown."; return; }
    var vb = (svg.getAttribute("viewBox") || "0 0 1000 600").split(/[\s,]+/).map(Number);
    size = { w: vb[2] || 1000, h: vb[3] || 600 };
    svg.setAttribute("width", size.w);
    svg.setAttribute("height", size.h);
    stage.insertBefore(svg, stage.firstChild);
    if (refit) fit(); else place();
    select(null);
  }
  function place() {
    var svg = $("stage").querySelector("svg");
    if (svg) svg.style.transform = "translate(" + view.x + "px," + view.y + "px) scale(" + view.k + ")";
  }
  function fit() {
    var r = $("stage").getBoundingClientRect();
    view.k = Math.min(r.width / size.w, r.height / size.h, 1.5) * 0.96;
    view.x = (r.width - size.w * view.k) / 2;
    view.y = (r.height - size.h * view.k) / 2;
    place();
  }
  function zoom(by, cx, cy) {
    var r = $("stage").getBoundingClientRect();
    cx = cx === undefined ? r.width / 2 : cx;
    cy = cy === undefined ? r.height / 2 : cy;
    var k = Math.max(0.08, Math.min(4, view.k * by));
    view.x = cx - (cx - view.x) * (k / view.k);
    view.y = cy - (cy - view.y) * (k / view.k);
    view.k = k;
    place();
  }

  // --- what is selected, and what can be done with it ----------------------
  function label(node) {
    var texts = node.querySelectorAll("text"), out = [];
    for (var i = 0; i < texts.length && out.length < 3; i++) out.push(texts[i].textContent.trim());
    return out.join(" ").replace(/\s+/g, " ").trim();
  }
  function select(node) {
    var was = $("stage").querySelector(".picked");
    if (was) was.classList.remove("picked");
    picked = null;
    var foot = $("foot");
    foot.textContent = "";
    var what = document.createElement("span");
    what.className = "what";
    what.id = "what";
    foot.appendChild(what);
    if (!node) {
      var n = state ? state.records.length : 0, s = state ? state.sketch.length : 0;
      what.textContent = state ? n + " record" + (n === 1 ? "" : "s") + " from the catalog"
        + (s ? ", and " + s + " sketch box" + (s === 1 ? "" : "es") + " that " + (s === 1 ? "is" : "are")
          + " only drawing" : "") + ". Press a box to see what it is." : "Press a box to see what it is.";
      return;
    }
    node.classList.add("picked");
    var name = document.createElement("b");
    if (node.classList.contains("own")) {
      var key = node.getAttribute("data-key");
      var box = (state.sketch || []).filter(function (b) { return b.key === key; })[0];
      picked = { sketch: key };
      name.textContent = (box && box.label) || label(node) || "A line";
      what.appendChild(name);
      var tag = document.createElement("span");
      tag.className = "tag";
      tag.textContent = box && box.proposal ? "Proposed, waiting for approval" : "Only drawing, not in the catalog";
      what.appendChild(tag);
      if (box && !box.proposal) button(foot, "Propose for the catalog", function () {
        tell("ui/message", { role: "user", content: { type: "text", text: "Propose the sketch box \""
          + box.label + "\" (" + key + ") on diagram " + state.diagram + " for the catalog." } });
        note("Asked in the chat. The assistant will ask who owns it.");
      });
      button(foot, "Remove", function () { change({ remove_sketch: [key] }, "Removed the sketch " + key); });
    } else {
      var id = node.getAttribute("data-id");
      picked = { record: id };
      name.textContent = label(node) || id;
      what.appendChild(name);
      what.appendChild(document.createTextNode("  " + id + ", in the catalog"));
      if (state.records.indexOf(id) !== -1) {
        button(foot, "Take off this diagram", function () {
          change({ remove: [id] }, "Took " + id + " off the diagram");
        });
      }
    }
  }
  function button(into, text, act) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = text;
    b.addEventListener("click", act);
    into.appendChild(b);
    return b;
  }
  function note(text) {
    if (!text) return;
    var what = $("what");
    if (what) { what.textContent = text; what.className = "what said"; }
  }
  function change(args, did) {
    if (!state) return;
    args.diagram = state.diagram;
    var edit = state.edit;
    call("change_diagram", args).then(function () { return load(state.diagram, edit); }).then(function () {
      // So what is asked next in the chat is answered about the diagram as it is.
      send("ui/update-model-context", { content: [{ type: "text", text: "On the diagram panel the person just did "
        + "this to diagram " + state.diagram + ": " + did + ". It now has " + state.records.length
        + " records and " + state.sketch.length + " sketch boxes. Call read_diagram before describing it." }] })
        .catch(function () {});
    }).catch(function (e) { note(e.message); });
  }

  // --- the buttons ----------------------------------------------------------
  $("open").addEventListener("click", function () {
    if (state && state.edit) send("ui/open-link", { url: state.edit }).catch(function (e) { note(e.message); });
  });
  $("sketch").addEventListener("click", function () {
    if (!state) return;
    var foot = $("foot");
    foot.textContent = "";
    // Not a form: a client frames this page without leave to submit one,
    // and Enter did nothing.
    var form = document.createElement("div"), input = document.createElement("input");
    form.className = "form";
    input.placeholder = "What is it? A name for the box";
    input.setAttribute("aria-label", "A name for the sketch box");
    form.appendChild(input);
    function add() {
      var name = input.value.trim();
      if (name) change({ sketch: [{ label: name }] }, "Added a sketch box called " + name);
    }
    button(form, "Add", add).className = "main";
    button(form, "Cancel", function () { select(null); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { e.preventDefault(); add(); }
      if (e.key === "Escape") select(null);
    });
    foot.appendChild(form);
    input.focus();
  });
  $("in").addEventListener("click", function () { zoom(1.25); });
  $("out").addEventListener("click", function () { zoom(0.8); });
  $("fit").addEventListener("click", fit);

  // --- dragging about, and pressing a box -----------------------------------
  var drag = null;
  $("stage").addEventListener("pointerdown", function (e) {
    if (e.target.closest("button")) return;
    drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false, target: e.target };
    $("stage").setPointerCapture(e.pointerId);
  });
  $("stage").addEventListener("pointermove", function (e) {
    if (!drag) return;
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) { drag.moved = true; $("stage").classList.add("dragging"); }
    if (drag.moved) { view.x = drag.vx + dx; view.y = drag.vy + dy; place(); }
  });
  $("stage").addEventListener("pointerup", function () {
    if (!drag) return;
    $("stage").classList.remove("dragging");
    if (!drag.moved && state) {
      var el = drag.target.closest ? drag.target.closest(".node, .own") : null;
      select(el && $("stage").contains(el) ? el : null);
    }
    drag = null;
  });
  $("stage").addEventListener("wheel", function (e) {
    e.preventDefault();
    var r = $("stage").getBoundingClientRect();
    zoom(e.deltaY < 0 ? 1.12 : 0.89, e.clientX - r.left, e.clientY - r.top);
  }, { passive: false });

  // --- start ------------------------------------------------------------------
  send("ui/initialize", {
    protocolVersion: "2025-06-18",
    appInfo: { name: "terrane-diagram", version: "1" },
    appCapabilities: { availableDisplayModes: ["inline", "fullscreen"] },
  }).then(function (host) {
    themed(host && host.hostContext);
    tell("ui/notifications/initialized", {});
    tell("ui/notifications/size-changed", { width: document.documentElement.scrollWidth, height: 642 });
  }).catch(function () {
    $("empty").textContent = "This page is shown by an assistant's client, beside a diagram.";
  });
})();
</script>
</body>
</html>
"""
