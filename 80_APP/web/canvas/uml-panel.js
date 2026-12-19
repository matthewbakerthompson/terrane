/* A UML class edited in the canvas's panel: its name, its kind, and its
 * members as rows, each field a cell of its own rather than a line of text
 * to be punctuated right. A class was a block of typed lines before, and
 * its kind and visibility were guessed back out of the punctuation.
 *
 * Loaded before canvas.js, which hands it the few helpers it shares
 * (`TerraneUmlPanel.use`) so nothing of the panel's look is written twice.
 * `rows` is the editor, kept free of classes so an entity's columns can use
 * it; `classPanel` is a class's Name, Kind, rows and business object, and
 * `tablePanel` an entity's name and columns.
 *
 * Every field is committed whole, on leaving it or on Enter, as one change
 * through the caller, which is one step for Undo. The caller draws the
 * panel again after each, so the field that had the focus is found again
 * by its name (`data-uml-focus`) and given it back.
 */

(function () {
  "use strict";

  var h = null;

  // What canvas.js shares: el, svgIcon, section, records (the estate's
  // index) and openRecord.
  function use(helpers) { h = helpers; }

  /* ---- the focus, across the panel being drawn again ---- */

  // The field to give the focus to when the panel is next drawn: its name,
  // and whether its words are to be selected (a new class's name, to type
  // over) or the caret put at their end.
  var wanted = null;

  function want(id, select) { wanted = id ? { id: id, select: !!select } : null; }

  function giveBack() {
    if (!wanted) return;
    var at = wanted;
    // After the panel is in the page, and drawn for the last time: the
    // canvas may draw it twice for one change, once as the change is heard
    // and once as the panel asked, and puts it in the page as this returns.
    // Not on a timer: a page in the background runs those a second late,
    // and the next key had gone to the field the focus was leaving.
    Promise.resolve().then(function () {
      var node = document.querySelector('[data-uml-focus="' + at.id.replace(/"/g, '\\"') + '"]');
      // A new class's name waits for its panel, which its pick may draw
      // a moment later; anything else is given back now or not at all.
      if (wanted === at && (node || !at.once)) wanted = null;
      if (!node || node === document.activeElement) return;
      node.focus();
      if (node.tagName === "INPUT" && node.type === "text") {
        if (at.select) node.select();
        else node.setSelectionRange(node.value.length, node.value.length);
      }
    });
  }

  // A class just put on the sheet: its name, to type over, whenever its
  // panel is drawn; the pick that draws it may come a moment later.
  function focusName(key) {
    wanted = { id: "name", select: true, once: true, key: key };
    giveBack();
  }

  /* Ctrl+Z, Ctrl+Shift+Z and Ctrl+Y in one of the panel's fields: the
   * diagram's Undo and Redo when the field holds what it was drawn with,
   * the browser's own when there is typing in it not yet kept. From a
   * field the browser took the keys, and the row just moved stayed moved. */
  function undoKeys(e) {
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return false;
    var k = e.key.toLowerCase();
    if (k !== "z" && k !== "y") return false;
    var node = e.target;
    if (node.type === "text" && node.value !== node.umlDrawn) return false;
    e.preventDefault();
    // A table's column added and not yet typed in is no step of the
    // diagram's (tablePanel): Undo from its panel takes it away, and
    // nothing before it.
    if (waiting && k === "z" && !e.shiftKey && node.closest && node.closest(".cv-table")) {
      var w = waiting;
      waiting = null;
      w.drop();
      return true;
    }
    want(focusedId() || "");
    h.undo(k === "z" && !e.shiftKey);
    return true;
  }
  // The words a text field was drawn with, for undoKeys.
  function drawn(node) { node.umlDrawn = node.value; return node; }

  function capital(words) { return words.charAt(0).toUpperCase() + words.slice(1); }

  function focusedId() {
    var node = document.activeElement;
    return node && node.getAttribute ? node.getAttribute("data-uml-focus") : null;
  }

  /* ---- the row editor ----
   * options = {label, add, rows, columns, change, mark, scope, more}
   *   label    what one row is ("Attribute"), for each field's name
   *   add      the words of the link that adds a row ("+ Add attribute")
   *   rows     the rows, mappings keyed by the columns' keys
   *   columns  [{key, kind: "text"|"choice"|"flag", choices: [[value, words, title]],
   *              placeholder, width, rare, below, wide, say}]: `rare` ones show
   *            when the row is opened; `below` ones on a line of their own
   *            under the row, as wide as it; a `wide` one alone across a
   *            row that says `wide: true`, in place of the rest; `width` is
   *            its grid track; `say` its name in a field's label, its key
   *            when left out
   *   more     optional, what opening a row shows, for its button's name;
   *            the rare columns' names when left out
   *   change   (rows) with each text column's words trimmed and each flag
   *            true or false; keys no column names are kept as they were
   *   mark     optional (row, index, rows): what is wrong with a row, or ""
   *   scope    optional, a name unique in the panel; the label's when left out
   */
  //: Which rows are open, by scope and place, kept while the panel is drawn
  //: again.
  var opened = {};

  function rows(host, o) {
    var scope = o.scope || o.label.toLowerCase();
    var list = (o.rows || []).map(function (r) { return Object.assign({}, r); });
    var main = o.columns.filter(function (c) { return !c.rare && !c.below && !c.wide; });
    var below = o.columns.filter(function (c) { return c.below; });
    var rare = o.columns.filter(function (c) { return c.rare; });
    var wide = o.columns.filter(function (c) { return c.wide; })[0];
    // Where the cursor goes in a row: its first words, its name, not its
    // visibility.
    var lead = main.filter(function (c) { return c.kind === "text"; })[0] || main[0];
    var open = opened[scope] = opened[scope] || {};
    var box = h.el("div", { class: "cv-uml-rows" });
    var tracks = main.map(function (c) { return c.width || "1fr"; }).concat(rare.length ? ["24px"] : [], ["24px"]).join(" ");

    function id(i, key) { return scope + ":" + i + ":" + key; }
    function said(i, c) { return o.label + " " + (i + 1) + ", " + (c.say || c.key); }

    // The rows with what is typed in the page now, the field being left
    // included, since its change may not have been heard yet.
    function read() {
      return list.map(function (r, i) {
        var out = Object.assign({}, r);
        o.columns.forEach(function (c) {
          var node = box.querySelector('[data-uml-focus="' + id(i, c.key) + '"]');
          if (c.kind === "flag") out[c.key] = node ? node.checked : !!r[c.key];
          else out[c.key] = String(node ? node.value : r[c.key] == null ? "" : r[c.key]).trim();
        });
        return out;
      });
    }

    // Once these rows are committed the panel is drawn again, and they are
    // spent: a field of theirs blurred as it is taken out of the page, by
    // Enter or a row moved, wrote its rows back over the change just made.
    var spent = false;
    function commit(next, focus, select) {
      if (spent) return;
      spent = true;
      want(focus || focusedId() || "", select);
      o.change(next);
    }

    /* Words changed are committed as the field is left, and the focus
     * given back where the person sent it, which the blur names: committed
     * on the change, which comes first, the Tab out of it was undone. And
     * not from a panel drawn again already, by Enter or a row moved: its
     * fields are old. A choice or a tick changes in place, and is
     * committed at once. */
    function changed(e) {
      if (e.target.type === "text") e.target.umlChanged = true;
      else commit(read());
    }
    function left(e) {
      if (!e.target.umlChanged) return;
      var to = e.relatedTarget && e.relatedTarget.getAttribute && e.relatedTarget.getAttribute("data-uml-focus");
      commit(read(), to || null);
    }

    function blank(r) {
      return o.columns.every(function (c) {
        return c.kind === "flag" ? !r[c.key] : c.kind === "choice" || !String(r[c.key] || "").trim();
      });
    }

    function addAt(at) {
      var next = read(), fresh = {};
      o.columns.forEach(function (c) {
        fresh[c.key] = c.kind === "flag" ? false : c.kind === "choice" ? c.choices[0][0] : "";
      });
      next.splice(at, 0, fresh);
      // The open rows keep their places below the new one.
      shift(at, 1);
      commit(next, id(at, lead.key));
    }

    function shift(from, by) {
      var was = Object.assign({}, open);
      Object.keys(open).forEach(function (k) { delete open[k]; });
      Object.keys(was).forEach(function (k) {
        var n = Number(k);
        if (n < from) open[n] = was[k];
        else if (n + by >= from) open[n + by] = was[k];
      });
    }

    function move(i, by, key) {
      var to = i + by;
      if (to < 0 || to >= list.length) return;
      // Moved to an end, its button there is off and cannot hold the
      // focus: the other one takes it.
      if (key === "down" && to === list.length - 1) key = "up";
      else if (key === "up" && to === 0) key = "down";
      var next = read(), row = next.splice(i, 1)[0];
      next.splice(to, 0, row);
      var a = open[i], b = open[to];
      delete open[i];
      delete open[to];
      if (a) open[to] = a;
      if (b) open[i] = b;
      commit(next, id(to, key));
    }

    function removeAt(i, focusBack) {
      var next = read();
      next.splice(i, 1);
      delete open[i];
      shift(i + 1, -1);
      var to = !focusBack ? scope + ":add" : i > 0 ? id(i - 1, lead.key) : next.length ? id(0, lead.key) : scope + ":add";
      commit(next, to);
    }

    // The keys a field answers to, besides typing: Enter adds the next row,
    // Backspace in an empty row takes it away, Alt and an arrow moves it.
    function keys(i, c) {
      return function (e) {
        if (undoKeys(e)) return;
        if (e.altKey && (e.key === "ArrowUp" || e.key === "ArrowDown")) {
          e.preventDefault();
          move(i, e.key === "ArrowUp" ? -1 : 1, c.key);
        } else if (e.key === "Enter" && c.kind === "text") {
          e.preventDefault();
          addAt(i + 1);
        } else if (e.key === "Backspace" && c.kind === "text" && !e.target.value && blank(read()[i])) {
          e.preventDefault();
          removeAt(i, true);
        }
      };
    }

    function field(r, i, c) {
      var node;
      if (c.kind === "choice") {
        node = h.el("select", { class: "cv-input cv-uml-in", "aria-label": said(i, c), "data-uml-focus": id(i, c.key) });
        c.choices.forEach(function (ch) {
          node.appendChild(h.el("option", { value: ch[0], text: ch[1], title: ch[2] || null }));
        });
        node.value = r[c.key] || c.choices[0][0];
        var now = c.choices.filter(function (ch) { return ch[0] === node.value; })[0];
        if (now && now[2]) node.title = now[2];
      } else if (c.kind === "flag") {
        var tick = h.el("input", { type: "checkbox", "aria-label": said(i, c), "data-uml-focus": id(i, c.key) });
        tick.checked = !!r[c.key];
        tick.addEventListener("change", changed);
        tick.addEventListener("keydown", keys(i, c));
        return h.el("label", { class: "cv-uml-flag" }, [tick, h.el("span", { text: capital(c.say || c.key) })]);
      } else {
        node = h.el("input", { type: "text", class: "cv-input cv-uml-in", "aria-label": said(i, c), maxlength: "200",
          placeholder: c.placeholder || null, spellcheck: "false", autocomplete: "off", "data-uml-focus": id(i, c.key) });
        node.value = r[c.key] == null ? "" : String(r[c.key]);
        drawn(node);
      }
      node.addEventListener("change", changed);
      node.addEventListener("blur", left);
      node.addEventListener("keydown", keys(i, c));
      return node;
    }

    list.forEach(function (r, i) {
      var line = h.el("div", { class: "cv-uml-row", style: "grid-template-columns:" + tracks });
      // A line the columns cannot say, one field across them, as it is.
      var whole = wide && r.wide;
      if (whole) {
        var across = field(r, i, wide);
        across.style.gridColumn = "1 / " + (main.length + 1);
        line.appendChild(across);
      } else main.forEach(function (c) { line.appendChild(field(r, i, c)); });
      // A second line under the first, from the name to the row's end, and
      // before its buttons in the order Tab goes: an operation's parameters,
      // which were cut short in a column of their own.
      if (!whole) below.forEach(function (c) {
        var node = field(r, i, c);
        node.style.gridRow = "2";
        node.style.gridColumn = "2 / -1";
        line.appendChild(node);
      });
      var more = null, at = main.length;
      if (rare.length) {
        more = h.el("div", { class: "cv-uml-more", id: "uml-more-" + id(i, "more").replace(/[^\w-]/g, "-") });
        if (!whole) rare.forEach(function (c) {
          if (c.kind === "flag") more.appendChild(field(r, i, c));
          else more.appendChild(h.el("label", { class: "cv-uml-rare" }, [h.el("span", { text: capital(c.say || c.key) }),
            field(r, i, c)]));
        });
        // Moved with the pointer from here, as Alt and an arrow moves it.
        var shifts = h.el("span", { class: "cv-uml-shifts" });
        [["up", "Move up", -1], ["down", "Move down", 1]].forEach(function (s) {
          var end = s[2] < 0 ? i === 0 : i === list.length - 1;
          var b = h.el("button", { type: "button", class: "btn small", "data-uml-focus": id(i, s[0]),
            "aria-label": o.label + " " + (i + 1) + ", " + s[1].toLowerCase(), disabled: end ? "" : null,
            onclick: function () { move(i, s[2], s[0]); } }, [h.el("span", { text: s[1] })]);
          shifts.appendChild(b);
        });
        more.appendChild(shifts);
        more.hidden = !open[i];
        var opens = whole ? "move up or down" : o.more || "its " + rare.map(function (c) { return c.say || c.key; }).join(" and ");
        var toggle = h.el("button", { type: "button", class: "cv-uml-b" + (open[i] ? " is-open" : ""),
          "aria-label": o.label + " " + (i + 1) + ", " + opens.replace(/^its /, ""), title: capital(opens),
          "aria-expanded": String(!!open[i]), "aria-controls": more.id, "data-uml-focus": id(i, "more"),
          onclick: function () {
            open[i] = !open[i];
            more.hidden = !open[i];
            toggle.setAttribute("aria-expanded", String(open[i]));
            toggle.classList.toggle("is-open", open[i]);
          } }, [h.svgIcon("i-chevron-down")]);
        toggle.addEventListener("keydown", keys(i, { key: "more", kind: "button" }));
        at += 1;
        toggle.style.gridRow = "1";
        toggle.style.gridColumn = String(at);
        line.appendChild(toggle);
      }
      var gone = h.el("button", { type: "button", class: "cv-uml-b", "aria-label": o.label + " " + (i + 1) + ", remove",
        title: "Remove it", "data-uml-focus": id(i, "remove"), onclick: function () { removeAt(i, false); } },
        [h.svgIcon("i-x")]);
      gone.addEventListener("keydown", keys(i, { key: "remove", kind: "button" }));
      gone.style.gridRow = "1";
      gone.style.gridColumn = String(at + 1);
      line.appendChild(gone);
      box.appendChild(line);
      if (more) box.appendChild(more);
      var wrong = o.mark ? o.mark(r, i, list) : "";
      if (wrong) box.appendChild(h.el("p", { class: "cv-uml-mark", text: wrong }));
    });
    box.appendChild(h.el("button", { type: "button", class: "cv-link-b cv-uml-add", text: o.add, "data-uml-focus": scope + ":add",
      onclick: function () { addAt(list.length); } }));
    host.appendChild(box);
    giveBack();
    return box;
  }

  /* ---- a class ---- */

  var KIND_WORDS = [["class", "Class"], ["interface", "Interface"], ["abstract", "Abstract class"], ["enum", "Enumeration"]];
  var VISIBLE = [["public", "+", "public"], ["private", "-", "private"], ["protected", "#", "protected"],
    ["package", "~", "package"]];

  var ATTRIBUTE_COLUMNS = [
    { key: "visibility", kind: "choice", choices: VISIBLE, width: "44px" },
    { key: "name", kind: "text", placeholder: "name" },
    { key: "type", kind: "text", placeholder: "type" },
    { key: "default", kind: "text", say: "default value", rare: true },
    { key: "static", kind: "flag", say: "static", rare: true },
  ];
  var OPERATION_COLUMNS = [
    { key: "visibility", kind: "choice", choices: VISIBLE, width: "44px" },
    { key: "name", kind: "text", placeholder: "name" },
    { key: "type", kind: "text", placeholder: "returns", say: "return type" },
    { key: "params", kind: "text", placeholder: "name: Type, ...", say: "parameters", below: true },
    { key: "static", kind: "flag", say: "static", rare: true },
    { key: "abstract", kind: "flag", say: "abstract", rare: true },
  ];

  // A member as the file keeps it: its name always, the rest only where
  // said, public and false being what saying nothing means.
  function member(r, columns) {
    var out = { name: r.name || "" };
    columns.forEach(function (c) {
      var v = r[c.key];
      if (c.key === "name") return;
      if (c.kind === "flag") { if (v) out[c.key] = true; }
      else if (c.key === "visibility") { if (v && v !== "public") out[c.key] = v; }
      else if (v) out[c.key] = v;
    });
    return out;
  }

  // What is wrong with a row of a class, said under it: the class's file
  // keeps it as typed all the same.
  function memberMark(operation) {
    return function (r, i, all) {
      var name = String(r.name || "").trim();
      if (!name) {
        // A row just added, with nothing in it yet, is waiting to be typed in.
        var said = ["type", "params", "default"].some(function (k) { return String(r[k] || "").trim(); });
        return said ? "Needs a name" : "";
      }
      var twin = all.some(function (o, j) {
        return j !== i && String(o.name || "").trim() === name &&
          (!operation || String(o.params || "").replace(/\s+/g, "") === String(r.params || "").replace(/\s+/g, ""));
      });
      return twin ? (operation ? "Written twice" : "Named twice") : "";
    };
  }

  function valueMark(r, i, all) {
    var name = String(r.name || "").trim();
    if (!name) return "";
    return all.some(function (o, j) { return j !== i && String(o.name || "").trim() === name; }) ? "Named twice" : "";
  }

  /* A name's field, `was` in it, `keep(words)` called with what is typed:
   * kept as a row's field is, on Enter or as it is left, the focus given
   * back where it went. Only when typed in: the field is blurred too as the
   * panel is drawn again, and kept then it wrote its old words back. */
  function nameField(was, said, keep) {
    var name = h.el("input", { type: "text", class: "cv-input", maxlength: "120", "aria-label": said,
      spellcheck: "false", autocomplete: "off", "data-uml-focus": "name" });
    name.value = was;
    var typed = false;
    var put = function (focus) {
      var v = name.value.trim();
      if (!typed || v === was) return;
      typed = false;
      want(focus);
      keep(v);
    };
    name.addEventListener("input", function () { typed = true; });
    name.addEventListener("blur", function (e) {
      put(e.relatedTarget && e.relatedTarget.getAttribute && e.relatedTarget.getAttribute("data-uml-focus"));
    });
    name.addEventListener("keydown", function (e) {
      if (undoKeys(e)) return;
      if (e.key === "Enter") { e.preventDefault(); put("name"); }
    });
    return drawn(name);
  }

  /* A class's panel: Name and Kind, its rows (attributes and operations,
   * or an enumeration's values) and the business object it stands for.
   * `change(patch)` is engine.update's patch, the caller drawing the panel
   * again after it. */
  //: The kind asked about and not yet answered, {key, to}: the panel may be
  //: drawn again before the answer, and the question went with it while
  //: the select still showed the kind asked for.
  var asking = null;

  function classPanel(a, key, change) {
    var out = h.el("div", { class: "cv-uml" });
    var kind = a.kind || "class";
    // Another class's panel: what was waiting for the last one is not this one's.
    if (wanted && wanted.once && wanted.key !== key) wanted = null;
    if (asking && asking.key !== key) asking = null;

    var name = nameField(String(a.label || ""), "The class's name", function (v) { change({ label: v }); });

    var kinds = h.el("select", { class: "cv-input", "aria-label": "Kind", "data-uml-focus": "kind" });
    KIND_WORDS.forEach(function (k) { kinds.appendChild(h.el("option", { value: k[0], text: k[1] })); });
    kinds.value = kind;
    var ask = h.el("div", { class: "cv-uml-ask", role: "alertdialog", "aria-label": "Change the kind", hidden: "" });
    var cancel = function () { asking = null; kinds.value = kind; ask.hidden = true; kinds.focus(); };
    kinds.addEventListener("keydown", undoKeys);
    ask.addEventListener("keydown", function (e) { if (e.key === "Escape") { e.preventDefault(); cancel(); } });

    // A kind changed clears, in the same change, the rows the new kind
    // cannot hold: the file of an enumeration with attributes does not read.
    function setKind(to) {
      asking = null;
      var patch = { kind: to };
      if (to === "enum") { patch.attributes = null; patch.operations = null; } else patch.values = null;
      want("kind");
      change(patch);
    }
    function askFor(to, losing) {
      asking = { key: key, to: to };
      kinds.value = to;
      ask.textContent = "";
      ask.appendChild(h.el("p", { class: "cv-small", text: (to === "enum" ? "An enumeration has no attributes or operations."
        : "Only an enumeration has values.") + " The " + losing + " here will be removed." }));
      ask.appendChild(h.el("div", { class: "cv-acts" }, [
        h.el("button", { type: "button", class: "btn small primary", onclick: function () { setKind(to); } },
          [h.el("span", { text: "Change it" })]),
        h.el("button", { type: "button", class: "btn small", onclick: cancel }, [h.el("span", { text: "Cancel" })]),
      ]));
      ask.hidden = false;
    }
    function losingFor(to) {
      return to === "enum" ? (a.attributes || []).length + (a.operations || []).length
        : kind === "enum" ? (a.values || []).length : 0;
    }
    kinds.addEventListener("change", function () {
      var to = kinds.value, losing = losingFor(to);
      if (!losing) { setKind(to); return; }
      askFor(to, losing);
      ask.querySelector("button").focus();
    });
    if (asking && asking.to !== kind && losingFor(asking.to)) askFor(asking.to, losingFor(asking.to));
    else asking = null;

    out.appendChild(h.el("div", { class: "cv-pair" }, [
      h.el("label", { class: "cv-field" }, [h.el("span", { class: "cv-label", text: "Name" }), name]),
      h.el("label", { class: "cv-field" }, [h.el("span", { class: "cv-label", text: "Kind" }), kinds]),
    ]));
    if (!String(a.label || "").trim()) out.appendChild(h.el("p", { class: "cv-uml-mark", text: "Needs a name" }));
    out.appendChild(ask);

    if (kind === "enum") {
      var values = h.section("Values", null);
      rows(values, { label: "Value", add: "+ Add value", scope: "values",
        rows: (a.values || []).map(function (v) { return { name: v }; }),
        columns: [{ key: "name", kind: "text", placeholder: "value", say: "name" }], mark: valueMark,
        change: function (next) { change({ values: next.map(function (r) { return r.name; }) }); } });
      out.appendChild(values);
    } else {
      [["Attributes", "Attribute", "+ Add attribute", "attributes", ATTRIBUTE_COLUMNS, false],
        ["Operations", "Operation", "+ Add operation", "operations", OPERATION_COLUMNS, true]].forEach(function (p) {
        var sec = h.section(p[0], null);
        rows(sec, { label: p[1], add: p[2], scope: p[3], rows: a[p[3]] || [], columns: p[4], mark: memberMark(p[5]),
          change: function (next) {
            var patch = {};
            patch[p[3]] = next.map(function (r) { return member(r, p[4]); });
            change(patch);
          } });
        out.appendChild(sec);
      });
    }
    out.appendChild(businessObject(a, change));
    giveBack();
    return out;
  }

  /* The business object a class is the model of, if any: found by name
   * among the estate's, and opened from here. Picked, it names a class not
   * yet named; after that the two names are each their own. */
  function businessObject(a, change) {
    var sec = h.section("Business object", null);
    var rec = a.stands_for ? (h.records() || []).filter(function (i) { return i.id === a.stands_for; })[0] : null;
    if (a.stands_for) {
      sec.appendChild(h.el("div", { class: "cv-stands" }, [
        h.svgIcon("i-file-text"),
        h.el("div", { class: "cv-stands-what" }, [
          h.el("span", { class: "cv-stands-n", text: rec ? rec.name || rec.id : a.stands_for }),
          h.el("span", { class: "cv-stands-id", text: a.stands_for })]),
      ]));
      sec.appendChild(h.el("div", { class: "cv-acts" }, [
        h.el("button", { type: "button", class: "cv-link-b", text: "Open it",
          onclick: function () { h.openRecord(a.stands_for); } }),
        h.el("button", { type: "button", class: "cv-link-b", text: "Link to nothing", "data-uml-focus": "stands",
          onclick: function () { want("find"); change({ stands_for: null }); } }),
      ]));
      return sec;
    }
    var find = h.el("input", { type: "search", class: "cv-input", placeholder: "Find a business object",
      "aria-label": "Find a business object", autocomplete: "off", "data-uml-focus": "find" });
    var found = h.el("div", { class: "cv-picks cv-stands-list", hidden: "" });
    function list() {
      var q = find.value.trim().toLowerCase();
      found.textContent = "";
      var all = (h.records() || []).filter(function (i) { return i.type === "business_objects"; });
      all.filter(function (i) {
        return !q || String(i.name || "").toLowerCase().indexOf(q) !== -1 || i.id.toLowerCase().indexOf(q) !== -1;
      }).slice(0, 6).forEach(function (i) {
        found.appendChild(h.el("button", { type: "button", class: "cv-pick", onclick: function () {
          var patch = { stands_for: i.id };
          if (String(a.label || "").trim() === "Class" || !String(a.label || "").trim()) patch.label = i.name || i.id;
          want("stands");
          change(patch);
        } }, [h.el("span", { class: "cv-pick-dot", "aria-hidden": "true" }), h.el("span", { class: "cv-pick-n", text: i.name || i.id }),
          h.el("span", { class: "cv-pick-id", text: i.id })]));
      });
      if (!found.childNodes.length) {
        found.appendChild(h.el("p", { class: "cv-small", text: all.length ? "No business object by that name."
          : "The estate has no business objects yet." }));
      }
      found.hidden = false;
    }
    find.addEventListener("input", list);
    find.addEventListener("focus", list);
    sec.appendChild(find);
    sec.appendChild(found);
    sec.appendChild(h.el("p", { class: "cv-small", text: "Optional. The class stays on this diagram; the link opens the record." }));
    return sec;
  }

  /* ---- a table ---- */

  //: A column added and not yet typed in, {key, at, drop}: a line of
  //: nothing is no column, so it waits in the panel, not in the label,
  //: until something is typed in it; `drop` draws the panel without it.
  var waiting = null;
  //: The rows as typed, {label, rows} by the table's key, while one of
  //: them would not read back as its line (TerraneUml.columnWrong): the
  //: label keeps that line as it was, so the panel, drawn again from the
  //: label, would lose what was typed and the sentence saying what to
  //: change. Kept for each table while its label is the one they were
  //: written into, so Undo, or a change made elsewhere, lets them go. One
  //: slot for the whole canvas lost them on a click on another shape, and
  //: on the table's own rename.
  var held = Object.create(null);

  var COLUMN_COLUMNS = [
    { key: "name", kind: "text", placeholder: "name" },
    { key: "type", kind: "text", placeholder: "type" },
    { key: "key", kind: "choice", choices: [["", "none"], ["pk", "pk"], ["fk", "fk"]], width: "64px" },
    { key: "rest", kind: "text", say: "also", placeholder: "not null", rare: true },
    { key: "whole", kind: "text", say: "line", wide: true },
  ];

  function emptyColumn(r) {
    return r.wide ? !String(r.whole || "").trim()
      : ["name", "type", "key", "rest"].every(function (k) { return !String(r[k] || "").trim(); });
  }

  /* An entity's panel: its name and its columns as rows. Its label is
   * still the lines it was, which a double-click edits as text: each row is
   * written back into its own line (TerraneUml.tableLabel), and a row not
   * changed is its line as it was. `change(patch)` is engine.update's patch,
   * as for a class. */
  function tablePanel(a, key, change) {
    var U = window.TerraneUml, out = h.el("div", { class: "cv-uml cv-table" });
    if (wanted && wanted.once && wanted.key !== key) wanted = null;
    if (waiting && waiting.key !== key) waiting = null;
    if (held[key] && held[key].label !== String(a.label || "")) delete held[key];
    var mine = held[key];
    var list = mine ? mine.rows.map(function (r) { return Object.assign({}, r); }) : U.tableRows(a.label);
    if (mine) waiting = null;
    else if (waiting && waiting.at <= list.length) list.splice(waiting.at, 0, { name: "", type: "", key: "", rest: "" });
    else waiting = null;
    var name = nameField(String(a.label || "").split("\n")[0].trim(), "The table's name", function (v) {
      var renamed = U.tableLabel(a.label, v, U.tableRows(a.label));
      // The rows held are this table's still: they follow its new name.
      if (held[key]) held[key].label = renamed;
      change({ label: renamed });
    });
    out.appendChild(h.el("label", { class: "cv-field" }, [h.el("span", { class: "cv-label", text: "Name" }), name]));
    var columns = h.section("Columns", null);
    rows(columns, { label: "Column", add: "+ Add column", scope: "columns", more: "the rest of its line",
      rows: list, columns: COLUMN_COLUMNS, mark: function (r) { return U.columnWrong(r); },
      change: function (next) {
        var at = -1;
        next.forEach(function (r, i) { if (at === -1 && emptyColumn(r)) at = i; });
        var label = U.tableLabel(a.label, null, next.filter(function (r) { return !emptyColumn(r); }));
        if (next.some(function (r) { return U.columnWrong(r); })) held[key] = { label: label, rows: next };
        else delete held[key];
        waiting = held[key] || at === -1 ? null : { key: key, at: at, drop: function () { change({}); } };
        // Nothing changed in the lines is no step, and the panel is only
        // drawn again, the row added there to be typed in.
        change({ label: label });
      } });
    columns.appendChild(h.el("p", { class: "cv-small", text: "Double-click the table on the sheet to edit its lines as text." }));
    out.appendChild(columns);
    giveBack();
    return out;
  }

  /* ---- a relationship ---- */

  var RELATION_WORDS = [["association", "Association"], ["aggregation", "Aggregation"], ["composition", "Composition"],
    ["inheritance", "Inheritance"], ["realization", "Realization"], ["dependency", "Dependency"]];
  //: The multiplicities offered; any other is typed (`2..4`), and none is
  //: the field left blank.
  var MULTIPLICITIES = ["1", "0..1", "0..*", "1..*"];

  /* A relationship's panel: which one it is, Swap direction, its name,
   * and for those that have them a role and a multiplicity at each end,
   * each end named by its class, and Navigable for an association. No
   * heads and no dash: the relation says those. What UML has no such
   * relationship for, since a class's kind was changed under it, is said
   * here, and the line kept. `change(patch)` is engine.update's patch, as
   * for a class. */
  function relationPanel(a, key, change) {
    var U = window.TerraneUml, out = h.el("div", { class: "cv-uml cv-uml-rel" });
    if (wanted && wanted.once && wanted.key !== key) wanted = null;
    var relation = a.relation, loop = a.from === a.to;
    var ends = { start: h.item(a.from) || {}, end: h.item(a.to) || {} };
    // An end named by its class, and on a class's relationship to itself
    // by which end of it.
    function endName(place) {
      var name = String(ends[place].label || "").split("\n")[0].trim() || "the class";
      return loop ? name + (place === "start" ? ", where it starts" : ", where it ends") : name;
    }
    // Once a change is sent the panel is drawn again, and these fields are
    // spent: one blurred as it is taken out of the page wrote its words
    // back over the change.
    var spent = false;
    function send(patch, focus) {
      if (spent) return;
      spent = true;
      want(focus || "");
      change(patch);
    }
    // Words kept as a class's name is: on Enter, or as the field is left,
    // the focus given back where it went; only when typed in.
    function words(node, keep) {
      node.addEventListener("input", function () { node.umlTyped = true; });
      node.addEventListener("blur", function (e) {
        if (!node.umlTyped) return;
        keep(e.relatedTarget && e.relatedTarget.getAttribute && e.relatedTarget.getAttribute("data-uml-focus"));
      });
      node.addEventListener("keydown", function (e) {
        if (undoKeys(e)) return;
        if (e.key === "Enter" && node.umlTyped) { e.preventDefault(); keep(node.getAttribute("data-uml-focus")); }
      });
      drawn(node);
      return node;
    }
    function text(id, said, value, most, placeholder) {
      var node = h.el("input", { type: "text", class: "cv-input", maxlength: String(most), "aria-label": said,
        placeholder: placeholder || null, spellcheck: "false", autocomplete: "off", "data-uml-focus": id });
      node.value = value == null ? "" : String(value);
      return node;
    }

    var kinds = h.el("select", { class: "cv-input", "aria-label": "Relationship", "data-uml-focus": "relation" });
    RELATION_WORDS.forEach(function (r) { kinds.appendChild(h.el("option", { value: r[0], text: r[1] })); });
    kinds.value = relation;
    kinds.addEventListener("keydown", undoKeys);
    kinds.addEventListener("change", function () { send({ relation: kinds.value }, "relation"); });
    var swap = h.el("button", { type: "button", class: "btn small cv-uml-swap", "data-uml-focus": "swap",
      title: "Turn it round: its ends, and the words at each", onclick: function () { send({ swap: true }, "swap"); } },
      [h.svgIcon("i-arrows"), h.el("span", { text: "Swap direction" })]);
    swap.addEventListener("keydown", undoKeys);
    out.appendChild(h.el("div", { class: "cv-uml-relrow" }, [
      h.el("label", { class: "cv-field" }, [h.el("span", { class: "cv-label", text: "Relationship" }), kinds]), swap]));
    var wrong = U.misfit(relation, ends.start.kind || "class", ends.end.kind || "class", loop);
    if (wrong) out.appendChild(h.el("p", { class: "cv-uml-mark", text: capital(wrong) + "." }));

    var name = words(text("label", "Name of the relationship", a.label, 200, "None"), function (focus) {
      var v = name.value.trim();
      if (v !== String(a.label || "")) send({ label: v }, focus);
    });
    out.appendChild(h.el("label", { class: "cv-field" }, [h.el("span", { class: "cv-label", text: "Name" }), name]));

    if (U.ENDED.indexOf(relation) !== -1) {
      var list = h.el("datalist", { id: "cv-uml-many" });
      MULTIPLICITIES.forEach(function (m) { list.appendChild(h.el("option", { value: m })); });
      out.appendChild(list);
      var fields = {};
      // Both ends' words, as the file keeps them: a blank one left out, and
      // none at all no key.
      var keep = function (focus) {
        var patch = {};
        ["roles", "multiplicity"].forEach(function (k) {
          var said = {};
          ["start", "end"].forEach(function (place) {
            var v = fields[k + place].value.trim();
            if (v) said[place] = v;
          });
          var was = a[k] || {};
          if (was.start !== said.start || was.end !== said.end) patch[k] = Object.keys(said).length ? said : null;
        });
        if (Object.keys(patch).length) send(patch, focus);
      };
      ["start", "end"].forEach(function (place) {
        var at = endName(place);
        var role = words(text("role:" + place, "Role at " + at, (a.roles || {})[place], 120, "None"), keep);
        var many = words(text("mult:" + place, "Multiplicity at " + at, (a.multiplicity || {})[place], 120, "None"), keep);
        many.setAttribute("list", "cv-uml-many");
        fields["roles" + place] = role;
        fields["multiplicity" + place] = many;
        out.appendChild(h.section("At " + at, null, [h.el("div", { class: "cv-pair" }, [
          h.el("label", { class: "cv-field" }, [h.el("span", { class: "cv-label", text: "Role" }), role]),
          h.el("label", { class: "cv-field" }, [h.el("span", { class: "cv-label", text: "Multiplicity" }), many])])]));
      });
    }
    if (relation === "association") {
      var toward = "Navigable toward " + endName("end");
      var tick = h.el("input", { type: "checkbox", "aria-label": toward, "data-uml-focus": "navigable" });
      tick.checked = a.navigable === true;
      tick.addEventListener("keydown", undoKeys);
      tick.addEventListener("change", function () { send({ navigable: tick.checked ? true : null }, "navigable"); });
      out.appendChild(h.el("label", { class: "cv-uml-flag" }, [tick, h.el("span", { text: toward })]));
    }
    giveBack();
    return out;
  }

  window.TerraneUmlPanel = { use: use, rows: rows, classPanel: classPanel, relationPanel: relationPanel,
    tablePanel: tablePanel, focusName: focusName,
    KIND_WORDS: KIND_WORDS, RELATION_WORDS: RELATION_WORDS };
})();
