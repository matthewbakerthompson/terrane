/* A UML class diagram's words and a class's layout, as the canvas needs
 * them: the same rules as terrane/uml.py, number for number, held equal by
 * test_uml.py, which runs this file whole in a page with nothing else on it.
 * So it touches no page, no canvas and nothing of app.js's: pure functions
 * on `window.TerraneUml`, loaded before canvas.js.
 *
 * A class's height follows from its rows and its text size alone, never
 * from a measured word, so the canvas and the picture reach the same number
 * however a browser sets the face. Its width is the person's; the widest it
 * grows by itself is the longest row, up to 360.
 */

(function () {
  "use strict";

  var KINDS = ["class", "interface", "abstract", "enum"];
  var VISIBILITY = { "public": "+", "private": "-", "protected": "#", "package": "~" };
  var RELATIONS = ["association", "aggregation", "composition", "inheritance", "realization", "dependency"];
  var STEREOTYPES = { "interface": "«interface»", "abstract": "«abstract»",
    "enum": "«enumeration»" };
  var NAME_BAND = 30, STEREOTYPE_BAND = 46, COMPARTMENT_PAD = 6, EMPTY_COMPARTMENT = 10, ROW_LEADING = 1.32;
  //: How far in from the box's edge a row starts, and how much smaller a
  //: row is than the name (PAD in draw/uml.py, CAPTION_STEP in the picture).
  var PAD = 10, CAPTION_STEP = 2;
  //: The narrowest and the widest a class makes itself; a person may drag
  //: it wider.
  var LEAST_WIDTH = 120, MOST_WIDTH = 360;
  //: The picture's inks and text sizes, held equal to terrane's by the test:
  //: the label is the one thing here drawn, and it must not need engine.js.
  var TEXT_SIZES = { s: 11, m: 13, l: 16 };
  var WORDS_ON = { accent: "#fffdf8", "yellow-deep": "#fffdf8", "mint-deep": "#fffdf8", "lavender-deep": "#fffdf8",
    "rose-deep": "#fffdf8", "stone-deep": "#fffdf8" };
  var INK = "#2e2a25", CAPTION_INK = "#6e655a";
  var FACE = "Geist, system-ui, sans-serif", NAME_FACE = "'Libre Franklin', Geist, system-ui, sans-serif";

  // Why UML has no such relationship between these two kinds, or "" when
  // it has (misfit in uml.py); `itself`, a class joined to itself. The line
  // is drawn either way, saying so.
  function misfit(relation, fromKind, toKind, itself) {
    if (relation === "inheritance") {
      if (fromKind === "enum" || toKind === "enum") return "an enumeration does not inherit";
      if ((fromKind === "interface") !== (toKind === "interface")) {
        return "a class realizes an interface; inheritance joins two classes or two interfaces";
      }
    } else if (relation === "realization") {
      if (toKind !== "interface") return "a realization ends at an interface";
      if (fromKind === "interface") return "an interface inherits from an interface; it does not realize one";
    }
    if (itself && relation === "inheritance") return "a class does not inherit from itself";
    if (itself && relation === "realization") return "a class does not realize itself";
    return "";
  }

  //: Each relationship's heads at its start and its end, and whether it is
  //: dashed (_DRAWN in uml.py).
  var DRAWN = { association: ["none", "none", false], aggregation: ["has", "none", false],
    composition: ["made-of", "none", false], inheritance: ["none", "inherits", false],
    realization: ["none", "inherits", true], dependency: ["none", "open-arrow", true] };
  var RELATION_KEYS = ["relation", "roles", "multiplicity", "navigable"];
  var LOOP_OUT = 36, LOOP_OVER = 30;
  //: The most words at an end of a relationship (_MOST_WORDS in uml.py).
  var MOST_WORDS = 120;
  //: Where a relationship's end words sit: along the stretch from the
  //: class, past the longest head, and off the line (END_WORDS_ALONG and
  //: END_WORDS_OFF in uml.py).
  var END_WORDS_ALONG = 16, END_WORDS_OFF = 6;

  // Whether a line is drawn as a relationship: it names one UML has.
  function isRelation(item) { return !!item && Object.prototype.hasOwnProperty.call(DRAWN, item.relation); }

  /* A relationship as the ordinary line it draws as: its heads, its dash
   * and its end words (role, then how many) said outright, the relation's
   * own keys gone (as_line in uml.py). A new object: the cell keeps the
   * relation, and the file is written from the cell. Any other line comes
   * back as it was. */
  function asLine(item) {
    // A name that is no relation is the reader's to refuse; here it is a
    // line like any other, as as_line has it.
    if (!isRelation(item)) return item;
    var drawn = DRAWN[item.relation], end = drawn[1], labels = {};
    if (item.relation === "association" && item.navigable === true) end = "open-arrow";
    ["start", "end"].forEach(function (place) {
      var words = [(item.roles || {})[place], (item.multiplicity || {})[place]].filter(Boolean).join(" ");
      if (words) labels[place] = words;
    });
    var out = {};
    Object.keys(item).forEach(function (k) { if (RELATION_KEYS.indexOf(k) === -1) out[k] = item[k]; });
    out.heads = { start: drawn[0], end: end };
    out.look = Object.assign({}, item.look || {}, { line: drawn[2] ? "dashed" : "solid" });
    out.labels = labels;
    return out;
  }

  //: The relationships that have a role and a multiplicity at each end
  //: (_ENDED in uml.py); an association alone is navigable.
  var ENDED = ["association", "aggregation", "composition"];

  /* A change to a line, as the file can take it: on a relationship, what
   * the relation draws for itself (heads, ends, labels, a dash) is never
   * written, and the reader refused the file that said them; a relation
   * changed to one without roles, multiplicity or navigability takes them
   * away in the same change, so one Undo brings all of it back; and
   * `swap` turns the end words round with the ends the engine turns. A
   * new patch; any other line's comes back as it was. */
  function relationPatch(item, patch) {
    var relation = patch.relation !== undefined ? patch.relation : item.relation;
    if (!isRelation({ relation: relation })) return patch;
    var out = {};
    Object.keys(patch).forEach(function (k) { if (k !== "heads" && k !== "ends" && k !== "labels") out[k] = patch[k]; });
    if (out.look && Object.prototype.hasOwnProperty.call(out.look, "line")) {
      out.look = Object.assign({}, out.look);
      delete out.look.line;
      if (!Object.keys(out.look).length) delete out.look;
    }
    if (ENDED.indexOf(relation) === -1) {
      if (item.roles || out.roles) out.roles = null;
      if (item.multiplicity || out.multiplicity) out.multiplicity = null;
    }
    if (relation !== "association" && (item.navigable !== undefined || out.navigable !== undefined)) out.navigable = null;
    if (out.swap) {
      ["roles", "multiplicity"].forEach(function (k) {
        var words = out[k] !== undefined ? out[k] : item[k];
        if (!words) return;
        var turned = {};
        if (words.end) turned.start = words.end;
        if (words.start) turned.end = words.start;
        out[k] = turned;
      });
    }
    return out;
  }

  // A class's relationship to itself: out of the right side a quarter
  // down, over the top, in at the top three quarters across (self_loop),
  // from a box [x1, y1, x2, y2].
  function selfLoop(box) {
    var x1 = box[0], y1 = box[1], x2 = box[2], y2 = box[3];
    var out = x2 + LOOP_OUT, over = y1 - LOOP_OVER, inside = x1 + (x2 - x1) * 0.75, down = y1 + (y2 - y1) / 4;
    return [[x2, down], [out, down], [out, over], [inside, over], [inside, y1]];
  }

  // Whether the stretch p to q passes through the box, its edge not
  // counted (_crosses in uml.py).
  function crosses(p, q, box) {
    var t0 = 0, t1 = 1, dx = q[0] - p[0], dy = q[1] - p[1];
    var sides = [[-dx, p[0] - box[0]], [dx, box[2] - p[0]], [-dy, p[1] - box[1]], [dy, box[3] - p[1]]];
    for (var i = 0; i < 4; i += 1) {
      var a = sides[i][0], b = sides[i][1];
      if (a === 0) {
        if (b <= 0) return false;
        continue;
      }
      var t = b / a;
      if (a < 0) t0 = Math.max(t0, t); else t1 = Math.min(t1, t);
      if (t0 >= t1) return false;
    }
    return true;
  }

  function overlaps(a, b) { return a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]; }

  /* Where one end's words go, [x1, y1, x2, y2]: along the stretch from the
   * class, then off it, reaching away from the class; over a stretch that
   * leaves by a side, right of one that leaves by the top or the bottom;
   * the other side where the line climbs or leans into them, or they would
   * cross the rest of the line or a class (_end_box in uml.py). */
  function endBox(pts, atEnd, box, others, w, h) {
    var p0 = atEnd ? pts[pts.length - 1] : pts[0], p1 = atEnd ? pts[pts.length - 2] : pts[1];
    var dx = p1[0] - p0[0], dy = p1[1] - p0[1], n = Math.sqrt(dx * dx + dy * dy) || 1;
    var ux = dx / n, uy = dy / n, ax = p0[0] + END_WORDS_ALONG * ux, ay = p0[1] + END_WORDS_ALONG * uy, across, tries;
    if (box) {
      var bySide = Math.min(Math.abs(p0[0] - box[0]), Math.abs(p0[0] - box[2]));
      var byTop = Math.min(Math.abs(p0[1] - box[1]), Math.abs(p0[1] - box[3]));
      across = bySide < byTop || (bySide === byTop && Math.abs(ux) >= Math.abs(uy));
    } else across = Math.abs(ux) >= Math.abs(uy);
    if (across) {
      var sx = ux >= 0 ? 1 : -1, x = sx > 0 ? ax : ax - w, farY = ux ? ay + sx * w * uy / ux : ay;
      // The gap held square to the line, so a slanting head keeps clear.
      var gapY = ux ? END_WORDS_OFF / Math.abs(ux) : END_WORDS_OFF;
      var upper = [x, Math.min(ay, farY) - gapY - h], lower = [x, Math.max(ay, farY) + gapY];
      tries = ay - farY <= END_WORDS_OFF ? [upper, lower] : [lower, upper];
    } else {
      var sy = uy >= 0 ? 1 : -1, y = sy > 0 ? ay : ay - h, farX = uy ? ax + sy * h * ux / uy : ax;
      var gapX = uy ? END_WORDS_OFF / Math.abs(uy) : END_WORDS_OFF;
      var right = [Math.max(ax, farX) + gapX, y], left = [Math.min(ax, farX) - gapX - w, y];
      tries = farX - ax <= END_WORDS_OFF ? [right, left] : [left, right];
    }
    var rest = [];
    for (var i = 0; i < pts.length - 1; i += 1) rest.push([pts[i], pts[i + 1]]);
    rest = atEnd ? rest.slice(0, -1) : rest.slice(1);
    for (var k = 0; k < tries.length; k += 1) {
      var got = [tries[k][0], tries[k][1], tries[k][0] + w, tries[k][1] + h];
      var hit = rest.some(function (s) { return crosses(s[0], s[1], got); }) ||
        others.some(function (b) { return b && overlaps(got, b); });
      if (!hit) return got;
    }
    return [tries[0][0], tries[0][1], tries[0][0] + w, tries[0][1] + h];
  }

  /* A relationship's words at its start and its end, each {place, words,
   * box}: plain words beside the line next to the class, `size` high at the
   * rows' leading. `boxes` are the two classes, null where an end is none;
   * `measure(words, size)` is the page's (end_words in uml.py). */
  function endWords(pts, boxes, labels, size, measure) {
    var out = [];
    [["start", false, boxes[0]], ["end", true, boxes[1]]].forEach(function (e) {
      var words = String((labels || {})[e[0]] || "");
      if (words) out.push({ place: e[0], words: words,
        box: endBox(pts, e[1], e[2], boxes, measure(words, size), size * ROW_LEADING) });
    });
    return out;
  }

  // `+ name: Type = default`, or `+ name(params): Type` for an operation.
  function memberText(member, operation) {
    var out = (VISIBILITY[String(member.visibility || "public")] || "+") + " " + (member.name || "");
    if (operation) out += "(" + (member.params || "") + ")";
    if (member.type) out += ": " + member.type;
    if (!operation && member["default"]) out += " = " + member["default"];
    return out;
  }

  // The words over its name and its compartments, each a list of rows
  // {text, static, abstract}, the last two only where the member is so.
  function classRows(item) {
    var kind = String(item.kind || "class");
    if (kind === "enum") {
      return { stereotype: STEREOTYPES.enum, parts: [(item.values || []).map(function (v) { return { text: String(v) }; })] };
    }
    var parts = [["attributes", false], ["operations", true]].map(function (k) {
      return (item[k[0]] || []).map(function (member) {
        var row = { text: memberText(member, k[1]) };
        if (member["static"]) row["static"] = true;
        if (member["abstract"]) row["abstract"] = true;
        return row;
      });
    });
    return { stereotype: STEREOTYPES[kind] || "", parts: parts };
  }

  function textSize(item) { return TEXT_SIZES[(item.look || {}).text] || 13; }
  function rowHeight(item) { return (textSize(item) - CAPTION_STEP) * ROW_LEADING; }
  function bandHeight(item) { return classRows(item).stereotype ? STEREOTYPE_BAND : NAME_BAND; }
  function compartmentHeights(item) {
    var row = rowHeight(item);
    return classRows(item).parts.map(function (rows) {
      return rows.length ? COMPARTMENT_PAD * 2 + rows.length * row : EMPTY_COMPARTMENT;
    });
  }
  // Summed as Python's sum is, from nothing, and taken a hair off before
  // rounding up, so the two reach the same whole number.
  function classHeight(item) {
    var all = compartmentHeights(item).reduce(function (a, b) { return a + b; }, 0);
    return Math.ceil(bandHeight(item) + all - 1e-9);
  }

  function nameOf(item) { return String(item.label || "").split("\n")[0].trim(); }

  /* As wide as its widest words with room either side: the name in the
   * display face, the kind and the rows two sizes down; never narrower than
   * 120 nor, by itself, wider than 360. `measure(text, size, weight)` is the
   * page's, so this file needs none. */
  function naturalWidth(item, measure) {
    var size = textSize(item), small = size - CAPTION_STEP, r = classRows(item);
    var widest = measure(nameOf(item), size, 700);
    if (r.stereotype) widest = Math.max(widest, measure(r.stereotype, small, 400));
    r.parts.forEach(function (rows) {
      rows.forEach(function (row) { widest = Math.max(widest, measure(row.text, small, 400)); });
    });
    return Math.min(MOST_WIDTH, Math.max(LEAST_WIDTH, Math.ceil(widest + 2 * PAD)));
  }

  // Words as typed: `List<Order>` is a type, not a tag.
  function escapeText(value) {
    return String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  var CUT = "white-space:nowrap;overflow:hidden;text-overflow:ellipsis;";

  /* Its words as the label maxGraph sets over the Class shape, `width`
   * across: the kind and the name in the middle of the band, then each
   * compartment its own height, its rows at the left, cut short with an
   * ellipsis rather than wrapped (class_svg in draw/uml.py). The shape
   * paints the band and the rules under them. */
  function classLabel(item, width) {
    var size = textSize(item), small = size - CAPTION_STEP, r = classRows(item);
    var ink = WORDS_ON[(item.look || {}).fill] || INK;
    var out = '<div style="width:' + width + 'px">';
    out += '<div style="height:' + bandHeight(item) + "px;padding:0 " + PAD + "px;box-sizing:border-box;display:flex;" +
      'flex-direction:column;justify-content:center;text-align:center;overflow:hidden">';
    if (r.stereotype) {
      out += '<div style="font-family:' + FACE + ";font-weight:400;font-size:" + small + "px;line-height:" + ROW_LEADING +
        ";color:" + CAPTION_INK + ";" + CUT + '">' + escapeText(r.stereotype) + "</div>";
    }
    var name = nameOf(item);
    if (name) {
      // In ink whatever the fill: the band is the band's own color, and a
      // deep fill's white words on it could not be read.
      out += '<div style="font-family:' + NAME_FACE + ";font-weight:700;font-size:" + size + "px;line-height:" +
        ROW_LEADING + ";color:" + INK + ";" + (item.kind === "abstract" ? "font-style:italic;" : "") + CUT + '">' +
        escapeText(name) + "</div>";
    }
    out += "</div>";
    var heights = compartmentHeights(item);
    r.parts.forEach(function (rows, i) {
      out += '<div style="height:' + heights[i] + "px;padding:" + (rows.length ? COMPARTMENT_PAD : 0) + "px " + PAD +
        'px 0;box-sizing:border-box;overflow:hidden">';
      rows.forEach(function (row) {
        out += '<div data-row style="font-family:' + FACE + ";font-weight:400;font-size:" + small + "px;line-height:" +
          ROW_LEADING + ";color:" + ink + ";" + (row["static"] ? "text-decoration:underline;" : "") +
          (row["abstract"] ? "font-style:italic;" : "") + CUT + '">' + escapeText(row.text) + "</div>";
      });
      out += "</div>";
    });
    return out + "</div>";
  }

  /* ---- an entity's columns ----
   * An entity keeps its columns as lines of its label, which the picture
   * reads by its first word and whether pk or fk is among the rest
   * (attribute in draw/annotations.py). The panel edits them as rows and
   * writes ordinary lines back, so an entity diagram made before is the
   * same file until a row of it is changed, and the picture the same. */

  // The words a column's type runs up to.
  function stopsType(words, i) {
    var w = words[i].toLowerCase();
    return w === "pk" || w === "fk" || (w === "not" && i + 1 < words.length && words[i + 1].toLowerCase() === "null");
  }

  /* A column's line as a row {name, type, key, rest, line}: its first
   * word, the words after it up to the first pk, fk or `not null`, pk or
   * fk if that is what stopped them, and what follows. A line that does
   * not read so, starting with a key or a quote, is `wide`: one field,
   * `whole`, holding all of it. `line` is the line as it was. */
  function columnOf(line) {
    var words = String(line).trim().split(/\s+/).filter(Boolean);
    var out = { name: "", type: "", key: "", rest: "", line: String(line) };
    if (!words.length) return out;
    if (stopsType(words, 0) || /^["'`]/.test(words[0])) {
      out.wide = true;
      out.whole = String(line).trim();
      return out;
    }
    var i = 1;
    while (i < words.length && !stopsType(words, i)) i += 1;
    out.name = words[0];
    out.type = words.slice(1, i).join(" ");
    if (i < words.length && /^(pk|fk)$/i.test(words[i])) {
      out.key = words[i].toLowerCase();
      i += 1;
    }
    out.rest = words.slice(i).join(" ");
    return out;
  }

  function said(v) { return String(v == null ? "" : v).trim().split(/\s+/).filter(Boolean).join(" "); }

  /* A row as its line: the line it was read from while no field differs
   * from what was read there, odd spacing and all; else its name, type,
   * key and rest a space apart, or a wide row's words as typed. */
  function columnLine(row) {
    var was = row.line != null ? columnOf(row.line) : null;
    if (row.wide) return was && said(row.whole) === said(was.whole) ? row.line : String(row.whole || "").trim();
    var fields = ["name", "type", "key", "rest"];
    if (was && !was.wide && fields.every(function (k) { return said(row[k]) === was[k]; })) return row.line;
    return fields.map(function (k) { return said(row[k]); }).filter(Boolean).join(" ");
  }

  function keyed(v) {
    return said(v).toLowerCase().split(" ").some(function (w) { return w === "pk" || w === "fk"; });
  }

  /* What is wrong with a changed column, said as what to change, or "". A
   * row is written from its fields only when its line reads back as the
   * same name, type, key and rest: `order id` with `int` read back as the
   * column `order` of type `id int`, and a pk typed in the type, or in the
   * rest with the key none, as the key. Such a row keeps its line as it
   * was (tableLabel) until it reads back. A key chosen while the rest holds
   * one reads back, but says two keys, and is refused too. A row not
   * changed, a line held whole, and a row of nothing are never wrong. */
  function columnWrong(row) {
    if (row.wide) return "";
    var line = columnLine(row);
    if (row.line != null && line === row.line) return "";
    var typed = { name: said(row.name), type: said(row.type), key: said(row.key).toLowerCase(), rest: said(row.rest) };
    if (!typed.name && !typed.type && !typed.key && !typed.rest) return "";
    var back = columnOf(line);
    var same = !back.wide && ["name", "type", "key", "rest"].every(function (k) { return back[k] === typed[k]; });
    if (same && !(typed.key && keyed(typed.rest))) return "";
    if (!typed.name) return "A column needs a name.";
    if (/\s/.test(typed.name)) return "A column's name is one word.";
    if (keyed(typed.name) || keyed(typed.type) || keyed(typed.rest)) return "pk and fk are set with the key.";
    if (/(^|\s)not null(\s|$)/i.test(typed.type)) return "Not null goes under Also, after the type.";
    if (/^["'`]/.test(typed.name)) return "A name in quotes is edited as the table's lines.";
    return "Written so, it would read back as another column; edit the table's lines as text.";
  }

  // An entity's columns: each line after its name, a blank one none.
  function tableRows(label) {
    return String(label || "").split("\n").slice(1).filter(function (l) { return l.trim(); }).map(columnOf);
  }

  /* An entity's label with its name (null keeps it) and its rows, each into
   * the place of a column line in turn: blank lines stay where they are, a
   * row more goes after the last column, and a row fewer takes the last
   * column's line away. A row that would not read back (columnWrong) keeps
   * the line it was read from; one that had none is not written. Each place
   * keeps its line's ending: a label typed on Windows ends its lines in
   * \r\n, and a row written fresh, or the name changed, lost the \r. */
  function tableLabel(label, name, rows) {
    var lines = String(label || "").split("\n"), crlf = /\r$/.test(lines[0]);
    var bare = function (l) { return String(l).replace(/\r$/, ""); };
    var put = function (l, words) { return bare(words) + (/\r$/.test(l) ? "\r" : ""); };
    var lineOf = function (row) { return columnWrong(row) ? row.line : columnLine(row); };
    rows = rows.filter(function (r) { return lineOf(r) != null; });
    var out = [name == null ? lines[0] : put(lines[0], name)], k = 0, last = 0;
    lines.slice(1).forEach(function (l) {
      if (!l.trim()) out.push(l);
      else if (k < rows.length) {
        out.push(put(l, lineOf(rows[k])));
        k += 1;
        last = out.length - 1;
      }
    });
    var more = rows.slice(k).map(function (r) { return bare(lineOf(r)) + (crlf ? "\r" : ""); });
    if (crlf && more.length) {
      // Put after the label's last line: it takes the \r, and the last
      // added goes without, as the last line went.
      if (last + 1 === out.length && !/\r$/.test(out[last])) {
        out[last] += "\r";
        more[more.length - 1] = bare(more[more.length - 1]);
      }
    }
    out.splice.apply(out, [last + 1, 0].concat(more));
    // A row fewer leaves the line before it last, with its \r.
    if (crlf && out.length && !/\r$/.test(lines[lines.length - 1])) out[out.length - 1] = bare(out[out.length - 1]);
    return out.join("\n");
  }

  /* ---- Mermaid's class diagram ----
   * From text on a UML diagram reads the class diagrams many people already
   * have in Mermaid. Read strictly: a line it does not know, a namespace or
   * a generic among them, is named and nothing is drawn, since a diagram
   * drawn with a line quietly dropped looks finished and is not. */

  //: A class's name as Mermaid takes one: no spaces, no generics.
  var MERMAID_NAME = "[A-Za-z_\\u00C0-\\uFFFF][\\w\\u00C0-\\uFFFF]*";
  //: Mermaid's arrows, each its relation, whether the line runs from the
  //: right-hand name (the mark is where the parent, the interface, the whole
  //: or the used one stands), and whether an association is navigable.
  //: Longest first, so `<|--` is not read as `<--`; `--o` only before a
  //: space or a quote, so `A --order` is not an aggregation.
  var ARROWS = [["<|--", "inheritance", true], ["--|>", "inheritance", false],
    ["<|..", "realization", true], ["..|>", "realization", false],
    ["*--", "composition", false], ["--*", "composition", true],
    ["o--", "aggregation", false], ["--o", "aggregation", true],
    ["-->", "association", false, true], ["<--", "association", true, true],
    ["..>", "dependency", false], ["<..", "dependency", true], ["--", "association", false]];
  var ARROW_SOURCE = ARROWS.map(function (a) {
    return a[0].replace(/[|.*]/g, "\\$&") + (a[0] === "--o" ? "(?=[\\s\"])" : "");
  }).join("|");
  var MERMAID_LINE = new RegExp("^(" + MERMAID_NAME + ")\\s*(?:\"([^\"]*)\"\\s*)?(" + ARROW_SOURCE +
    ")\\s*(?:\"([^\"]*)\"\\s*)?(" + MERMAID_NAME + ")\\s*(?::(.*))?$");
  var MERMAID_CLASS = new RegExp("^class\\s+(" + MERMAID_NAME + ")\\s*(\\{\\s*\\}?)?$");
  var MERMAID_SAID = new RegExp("^<<\\s*(\\w+)\\s*>>\\s*(" + MERMAID_NAME + ")?$");
  var MERMAID_MEMBER = new RegExp("^(" + MERMAID_NAME + ")\\s*:\\s*(.+)$");
  var MERMAID_KINDS = { "interface": "interface", "abstract": "abstract", "enumeration": "enum" };
  // A kind Mermaid names, or "": `<<constructor>>` is no kind of Mermaid's,
  // whatever an object of JavaScript's has by that name.
  function mermaidKind(word) {
    var w = word.toLowerCase();
    return Object.prototype.hasOwnProperty.call(MERMAID_KINDS, w) ? MERMAID_KINDS[w] : "";
  }
  var MARKS = { "+": "public", "-": "private", "#": "protected", "~": "package" };

  // Its lines with each comment cut off, blank ones gone.
  function mermaidLines(text) {
    return String(text || "").split(/\r?\n/).map(function (l) { return l.replace(/%%.*$/, "").trim(); }).filter(Boolean);
  }

  // Mermaid's own first line, which settles what a text is before anything.
  //: Mermaid's first line, either renderer's: `classDiagram-v2` is written as
  //: often, and was refused as a line that could not be read.
  var MERMAID_FIRST = /^classDiagram(-v2)?$/;
  function saysClassDiagram(text) { return MERMAID_FIRST.test(mermaidLines(text)[0] || ""); }

  /* Whether From text reads a text as Mermaid's class diagram: it starts
   * `classDiagram`, or names a class as Mermaid does; on a UML diagram, an
   * arrow of Mermaid's between two names is enough. */
  function isClassText(text, onUml) {
    var lines = mermaidLines(text);
    if (MERMAID_FIRST.test(lines[0] || "")) return true;
    if (lines.some(function (l) { return MERMAID_CLASS.test(l); })) return true;
    return !!onUml && lines.some(function (l) { return MERMAID_LINE.test(l); });
  }

  /* One member's line as the file's row, or null where it does not read:
   * `-UUID accountId` and `-accountId: UUID` alike, `close(reason: Text)
   * void` and `close(reason: Text): void` alike; a `$` after it static, a
   * `*` abstract, which an attribute cannot be. */
  function mermaidMember(line) {
    var s = line, row = {}, flags = [];
    var seen = MARKS[s.charAt(0)];
    if (seen) {
      if (seen !== "public") row.visibility = seen;
      s = s.slice(1).trim();
    }
    // A generic's `~T~`: the file has no place for it.
    if (/[~{}]/.test(s)) return null;
    var tail = /\s*([$*])$/.exec(s);
    if (tail) { flags.push(tail[1]); s = s.slice(0, tail.index); }
    var op = /^([^\s():]+)\s*\(([^()]*)\)\s*([$*])?\s*(?::\s*)?(.*)$/.exec(s);
    var out = { name: "" }, operation = !!op;
    if (op) {
      if (op[3]) flags.push(op[3]);
      out.name = op[1];
      if (op[2].trim()) out.params = op[2].trim();
      if (op[4].trim()) out.type = op[4].trim();
    } else {
      var typed = /^([^\s:()]+)\s*:\s*(.+)$/.exec(s), words = s.split(/\s+/).filter(Boolean);
      if (typed) { out.name = typed[1]; out.type = typed[2].trim(); }
      else if (words.length === 1) out.name = words[0];
      else if (words.length === 2) { out.type = words[0]; out.name = words[1]; }
      else return null;
      if (/[()]/.test(out.name + (out.type || ""))) return null;
    }
    if (!out.name) return null;
    if (row.visibility) out.visibility = row.visibility;
    if (flags.indexOf("$") !== -1) out["static"] = true;
    if (flags.indexOf("*") !== -1) {
      if (!operation) return null;
      out["abstract"] = true;
    }
    return { member: out, operation: operation };
  }

  /* Mermaid's class diagram as the file's items: {classes, relations,
   * error}. A class is a shape without its place and size, in the order it
   * is first named, a name used only by a relationship a class too; a
   * relationship names its ends by their classes' names. On an error both
   * lists are empty, so nothing is drawn. */
  function readMermaid(text) {
    // Keyed by the names the text gives, which may be any word: in a map
    // with a prototype, `class constructor` was found there already and
    // dropped, and `constructor : int x` pushed onto Object's own.
    var classes = Object.create(null), order = [], relations = [], open = null, error = "";
    var refuse = function (line) { return "This line cannot be read as a class diagram: \u201c" + line + "\u201d"; };
    var named = function (name) {
      if (!classes[name]) { classes[name] = { kind: "class", lines: [] }; order.push(name); }
      return classes[name];
    };
    mermaidLines(text).forEach(function (line, i) {
      if (error) return;
      if (i === 0 && MERMAID_FIRST.test(line)) return;
      var said = MERMAID_SAID.exec(line);
      if (open) {
        if (line === "}") { open = null; return; }
        if (said && !said[2]) {
          if (!mermaidKind(said[1])) { error = refuse(line); return; }
          classes[open].kind = mermaidKind(said[1]);
          return;
        }
        // Neither is a member: `<<interface>> Owner` in a block was read as
        // an attribute named Owner of type <<interface>>, and a direction as
        // one named for the way it ran.
        if (said || /^direction\s+\S+$/i.test(line)) { error = refuse(line); return; }
        classes[open].lines.push(line);
        return;
      }
      if (/^direction\s+(TB|TD|BT|LR|RL)$/i.test(line)) return;
      var head = MERMAID_CLASS.exec(line);
      if (head) {
        named(head[1]);
        if (head[2] && !/\}$/.test(head[2])) open = head[1];
        return;
      }
      if (said && said[2] && mermaidKind(said[1])) {
        named(said[2]).kind = mermaidKind(said[1]);
        return;
      }
      var joined = MERMAID_LINE.exec(line);
      if (joined) {
        var arrow = ARROWS.filter(function (a) { return a[0] === joined[3]; })[0];
        var left = joined[1], right = joined[5], back = arrow[2];
        named(left);
        named(right);
        var rel = { role: "line", from: back ? right : left, to: back ? left : right, relation: arrow[1] };
        // Trimmed, and a blank one none: the reader refuses a multiplicity
        // of spaces, or past its 120, and every save after it failed.
        var near = (back ? joined[4] : joined[2]) || "", far = (back ? joined[2] : joined[4]) || "";
        near = near.trim();
        far = far.trim();
        if (near.length > MOST_WORDS || far.length > MOST_WORDS) {
          error = "\u201c" + line + "\u201d cannot be drawn: a multiplicity is up to " + MOST_WORDS + " characters.";
          return;
        }
        if (near || far) {
          rel.multiplicity = {};
          if (near) rel.multiplicity.start = near;
          if (far) rel.multiplicity.end = far;
        }
        if (arrow[3]) rel.navigable = true;
        var label = (joined[6] || "").trim();
        if (label) rel.label = label;
        rel.route = "square";
        relations.push({ item: rel, line: line });
        return;
      }
      var member = MERMAID_MEMBER.exec(line);
      if (member) { named(member[1]).lines.push(member[2].trim()); return; }
      error = refuse(line);
    });
    if (!error && open) error = "The class " + open + " is opened with { and never closed.";
    if (!error && !order.length) error = "Nothing to draw yet: name a class, as class Account, or join two, as Account <|-- Savings.";
    var items = [];
    order.forEach(function (name) {
      if (error) return;
      var c = classes[name], item = { role: "shape", shape: "class", label: name };
      if (c.kind !== "class") item.kind = c.kind;
      if (c.kind === "enum") {
        if (c.lines.length) item.values = c.lines.slice();
      } else {
        c.lines.forEach(function (line) {
          if (error) return;
          var read = mermaidMember(line);
          if (!read) { error = refuse(line); return; }
          var key = read.operation ? "operations" : "attributes";
          (item[key] = item[key] || []).push(read.member);
        });
      }
      items.push(item);
    });
    relations.forEach(function (r) {
      if (error) return;
      var rel = r.item;
      var wrong = misfit(rel.relation, classes[rel.from].kind, classes[rel.to].kind, rel.from === rel.to);
      if (!wrong && rel.multiplicity && ENDED.indexOf(rel.relation) === -1) {
        wrong = "only an association, an aggregation or a composition has a multiplicity";
      }
      if (wrong) error = "\u201c" + r.line + "\u201d cannot be drawn: " + wrong + ".";
    });
    if (error) return { classes: [], relations: [], error: error };
    return { classes: items, relations: relations.map(function (r) { return r.item; }), error: "" };
  }

  window.TerraneUml = {
    KINDS: KINDS, VISIBILITY: VISIBILITY, RELATIONS: RELATIONS, STEREOTYPES: STEREOTYPES,
    TEXT_SIZES: TEXT_SIZES, WORDS_ON: WORDS_ON, INK: INK, CAPTION_INK: CAPTION_INK,
    LEAST_WIDTH: LEAST_WIDTH, MOST_WIDTH: MOST_WIDTH,
    misfit: misfit, memberText: memberText, classRows: classRows, textSize: textSize, rowHeight: rowHeight,
    bandHeight: bandHeight, compartmentHeights: compartmentHeights, classHeight: classHeight,
    naturalWidth: naturalWidth, classLabel: classLabel, escapeText: escapeText, asLine: asLine, selfLoop: selfLoop,
    isRelation: isRelation, endWords: endWords, END_WORDS_ALONG: END_WORDS_ALONG, END_WORDS_OFF: END_WORDS_OFF,
    ENDED: ENDED, relationPatch: relationPatch, columnOf: columnOf, columnLine: columnLine, columnWrong: columnWrong,
    tableRows: tableRows, tableLabel: tableLabel, readMermaid: readMermaid, isClassText: isClassText,
    saysClassDiagram: saysClassDiagram,
  };
})();
