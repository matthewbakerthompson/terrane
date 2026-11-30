"""The estate as an Excel workbook, written with the standard library.

The CSV export is what a tool reads; the workbook is what gets sent to a
person. `terrane export excel` writes one `.xlsx`: a contents sheet that says
what the model is and what each sheet holds, a sheet per entity type with
the columns the CSV export has (the systems first, so the spreadsheet
reader, handed the workbook back, finds the inventory on the first sheet
it knows), and a relations sheet with every row of every relation. The
header row is bold and frozen, the columns are sized to their text, and
the zip is written with one fixed timestamp and the parts in one order, so
the same model is the same bytes and the file sits under `70_ARTIFACTS/`
with the other exports.

A cell is text, since the inventory's values are names, ids and words;
nothing here is a number a sheet should add up.
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Dict, FrozenSet, List, NamedTuple, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

from .compose import COMPOSE_KEY
from .connections import kind_of, load_connections
from .exports import _clean, _flatten
from .library import LibraryError
from .model import Model
from .assessment import COLUMNS as DERIVED_COLUMNS, cells as assessment_cells
from .outlines import FRAMEWORKS_COLUMN, framework_cells
from .schema import ENTITY_TYPES, MATURITY_LEVELS, RELATION_TYPES, SCALED_FIELDS, maturity_of
from .shipped import shipped_root


def _kinds(root: Path) -> dict:
    """The connection kinds the interfaces sheet names, the estate's own
    after the shipped ones; none when the library cannot be read, since
    the workbook is not the place to say what is wrong with it."""
    try:
        return load_connections(root)
    except LibraryError:
        return {}

STAMP = (1980, 1, 1, 0, 0, 0)
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
#: What a sheet may be called: thirty-one characters, none of `[]:*?/\`.
BAD = re.compile(r"[\[\]:*?/\\]")
Sheet = Tuple[str, List[List[str]]]


def _column(index: int) -> str:
    letters = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def sheet_name(text: str) -> str:
    return BAD.sub("_", text)[:31] or "Sheet"


class _Strings:
    def __init__(self) -> None:
        self.order: List[str] = []
        self.index: Dict[str, int] = {}

    def __call__(self, text: str) -> int:
        if text not in self.index:
            self.index[text] = len(self.order)
            self.order.append(text)
        return self.index[text]


def rating_text(value) -> str:
    """A rating as a workbook shows it, "3 Defined", so a reader sees what the
    number means; the reader takes the number back. Anything off the scale is
    written as it is, for validate to name."""
    level = maturity_of(value)
    return "%d %s" % (level, MATURITY_LEVELS[level]) if level is not None else _flatten(value)


def _choices(name: str, header: Sequence[str], offers: Optional[Dict[str, List[str]]] = None) -> Dict[int, List[str]]:
    """The columns of a type's sheet that hold a rating, each with its words
    as the list Excel offers: worked out from the sheet, so every workbook
    that writes a capabilities sheet offers the scale without being told.
    `offers` adds lists the estate keeps, by column: the company's roll-ups."""
    if name not in ENTITY_TYPES:
        return {}
    out = {i: ["%d %s" % pair for pair in enumerate(SCALED_FIELDS[column])]
           for i, column in enumerate(header) if column in SCALED_FIELDS}
    for i, column in enumerate(header):
        if (offers or {}).get(column) and _inline(offers[column]):
            out[i] = list(offers[column])
    return out


def _inline(names: Sequence[str]) -> bool:
    """Whether Excel can offer `names` as a list written in the cell rule:
    a comma would split a name in two, a quote end the list, and past 255
    characters Excel repairs the file by dropping the rule. A list that
    cannot be held is not offered; the column stays free text."""
    return all("," not in n and '"' not in n for n in names) and len(",".join(names)) <= 255


def estate_offers(model) -> Dict[str, Dict[str, List[str]]]:
    """The lists an estate's workbook offers beyond the schema's: the
    company's roll-ups on the capabilities sheet, when model.yaml lists them,
    so a remap in Excel picks a name rather than types one."""
    from .rollup import order

    names = order(model)
    return {"capabilities": {"company_domain": names}} if names else {}


class Look(NamedTuple):
    """How one sheet is set, beyond its header row: the columns that are
    read-only, shaded so a reviewer does not type into what the reader
    drops; the leading columns frozen with the header; the column whose
    change of value alternates the rows' shade, so a framework's groups
    read as groups; the rows that say nothing is placed, in gray; and, on
    the contents page, the rows that link to a sheet."""
    readonly: FrozenSet[str] = frozenset()
    freeze: int = 0
    band: int = -1
    gaps: FrozenSet[int] = frozenset()
    links: Optional[Dict[int, str]] = None
    filter: bool = True
    #: The widest a column is set, in characters: the contents page's
    #: descriptions are read whole, a record's long text is cut.
    widest: int = 60


#: The cell styles `styles.xml` declares, by index: the header, a read-only
#: column's header and cells, a banded row, a row saying nothing is placed,
#: and a link.
NORMAL, HEADER, HEADER_RO, READONLY, BAND, GAP, LINK, READONLY_BAND = range(8)
STYLES = (
    '<styleSheet xmlns="%s">'
    '<fonts count="6"><font><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FF1E293B"/><name val="Calibri"/></font>'
    '<font><sz val="11"/><color rgb="FF475569"/><name val="Calibri"/></font>'
    '<font><i/><sz val="11"/><color rgb="FF94A3B8"/><name val="Calibri"/></font>'
    '<font><u/><sz val="11"/><color rgb="FF1D4ED8"/><name val="Calibri"/></font></fonts>'
    '<fills count="6"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FF1E293B"/><bgColor indexed="64"/></patternFill></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFCBD5E1"/><bgColor indexed="64"/></patternFill></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFF1F5F9"/><bgColor indexed="64"/></patternFill></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFF8FAFC"/><bgColor indexed="64"/></patternFill></fill></fills>'
    '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
    '<border><left/><right/><top/><bottom style="thin"><color rgb="FF94A3B8"/></bottom><diagonal/></border></borders>'
    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
    '<cellXfs count="8"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
    '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
    '<xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
    '<xf numFmtId="0" fontId="3" fillId="4" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
    '<xf numFmtId="0" fontId="0" fillId="5" borderId="0" xfId="0" applyFill="1"/>'
    '<xf numFmtId="0" fontId="4" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
    '<xf numFmtId="0" fontId="5" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
    '<xf numFmtId="0" fontId="3" fillId="4" borderId="0" xfId="0" applyFont="1" applyFill="1"/></cellXfs>'
    '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def _filter_ref(rows: Sequence[Sequence[str]]) -> str:
    width = max((len(r) for r in rows), default=0)
    return "A1:%s%d" % (_column(max(width, 1) - 1), max(len(rows), 1))


def _sheet_xml(rows: Sequence[Sequence[str]], strings: _Strings,
               choices: Optional[Dict[int, List[str]]] = None, look: Optional[Look] = None,
               links: Optional[Dict[int, str]] = None) -> str:
    look = look or Look()
    header = list(rows[0]) if rows else []
    readonly = {i for i, name in enumerate(header) if name in look.readonly}
    widths: List[int] = []
    for row in rows:
        for i, text in enumerate(row):
            while len(widths) <= i:
                widths.append(0)
            widths[i] = max(widths[i], min(look.widest, max(len(line) for line in str(text).split("\n")) if text else 0))
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="%s" xmlns:r="%s">' % (NS, RNS)]
    # The header always, and the leading columns a look names: a capability's
    # id and name stay in view while its fields scroll past.
    if look.freeze:
        out.append('<sheetViews><sheetView workbookViewId="0"><pane xSplit="%d" ySplit="1" topLeftCell="%s2" '
                   'activePane="bottomRight" state="frozen"/></sheetView></sheetViews>'
                   % (look.freeze, _column(look.freeze)))
    else:
        out.append('<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" '
                   'state="frozen"/></sheetView></sheetViews>')
    if widths:
        out.append("<cols>%s</cols>" % "".join(
            '<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i + 1, i + 1, "%.1f" % (max(8, w) + 2))
            for i, w in enumerate(widths)))
    out.append("<sheetData>")
    banded = False
    last = None
    for r, row in enumerate(rows, 1):
        if r > 1 and look.band >= 0:
            key = row[look.band] if look.band < len(row) else ""
            if last is not None and key != last:
                banded = not banded
            last = key
        cells = []
        for c, text in enumerate(row):
            text = str(text or "")
            if r == 1:
                style = HEADER_RO if c in readonly else HEADER
            elif c in readonly:
                style = READONLY_BAND if banded else READONLY
            elif r in look.gaps:
                style = GAP
            elif links and r in links and c == 0:
                style = LINK
            elif banded:
                style = BAND
            else:
                style = NORMAL
            if not text and style in (NORMAL, GAP, LINK):
                continue
            attr = ' s="%d"' % style if style else ""
            if text:
                cells.append('<c r="%s%d" t="s"%s><v>%d</v></c>' % (_column(c), r, attr, strings(text)))
            else:
                cells.append('<c r="%s%d"%s/>' % (_column(c), r, attr))
        out.append('<row r="%d">%s</row>' % (r, "".join(cells)))
    out.append("</sheetData>")
    if look.filter and len(rows) > 1:
        out.append('<autoFilter ref="%s"/>' % _filter_ref(rows))
    if choices:
        # A warning, not a stop, when a typed value is off the list: a
        # reviewer's "3 - Defined" still comes back, and validate says what
        # is wrong with anything that is not a rating.
        out.append('<dataValidations count="%d">' % len(choices))
        for index in sorted(choices):
            letter = _column(index)
            out.append('<dataValidation type="list" allowBlank="1" showErrorMessage="1" errorStyle="warning" '
                       'sqref="%s2:%s1048576"><formula1>%s</formula1></dataValidation>'
                       % (letter, letter, escape('"%s"' % ",".join(choices[index]), {'"': "&quot;"})))
        out.append("</dataValidations>")
    if links:
        out.append("<hyperlinks>%s</hyperlinks>" % "".join(
            '<hyperlink ref="A%d" location="%s" display="%s"/>'
            % (r, escape("'%s'!A1" % target.replace("'", "''"), {'"': "&quot;"}), escape(target, {'"': "&quot;"}))
            for r, target in sorted(links.items())))
    out.append("</worksheet>")
    return "".join(out)


def workbook_bytes(sheets: Sequence[Sheet], offers: Optional[Dict[str, Dict[str, List[str]]]] = None,
                   looks: Optional[Dict[str, Look]] = None) -> bytes:
    """A workbook of the sheets given, each a name and its rows of text;
    `offers` is the lists a sheet's columns offer beyond the schema's, and
    `looks` how a sheet is set beyond its header (`Look`), by name."""
    strings = _Strings()
    names: List[str] = []
    for n, (name, _rows) in enumerate(sheets, 1):
        clean = sheet_name(name)
        while clean in names:
            clean = sheet_name(clean[:28] + " %d" % n)
        names.append(clean)
    by_name = {name: names[n] for n, (name, _rows) in enumerate(sheets)}
    parts: List[Tuple[str, str]] = []
    filters: List[str] = []
    for n, (name, rows) in enumerate(sheets, 1):
        look = (looks or {}).get(name)
        offered = _choices(name, rows[0], (offers or {}).get(name)) if rows else {}
        links = {r: by_name[target] for r, target in ((look.links or {}).items() if look else ()) if target in by_name}
        parts.append(("xl/worksheets/sheet%d.xml" % n, _sheet_xml(rows, strings, offered, look, links)))
        if (look or Look()).filter and len(rows) > 1:
            # The name Excel keeps a sheet's filter under; without it a
            # filter opens but is lost on the first save in some versions.
            ref = _filter_ref(rows)
            first, last = ref.split(":")
            filters.append('<definedName name="_xlnm._FilterDatabase" localSheetId="%d" hidden="1">%s</definedName>'
                           % (n - 1, escape("'%s'!$%s$%s:$%s$%s" % (
                               names[n - 1].replace("'", "''"), re.sub(r"\d", "", first), re.sub(r"\D", "", first),
                               re.sub(r"\d", "", last), re.sub(r"\D", "", last)))))
    workbook = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<workbook xmlns="%s" xmlns:r="%s"><sheets>' % (NS, RNS)]
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    types = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
             '<Default Extension="xml" ContentType="application/xml"/>',
             '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.'
             'spreadsheetml.sheet.main+xml"/>',
             '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.'
             'spreadsheetml.styles+xml"/>',
             '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.'
             'spreadsheetml.sharedStrings+xml"/>']
    for n, name in enumerate(names, 1):
        workbook.append('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(name, {'"': "&quot;"}), n, n))
        rels.append('<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>' % (n, RNS, n))
        types.append('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-'
                     'officedocument.spreadsheetml.worksheet+xml"/>' % n)
    workbook.append("</sheets>")
    if filters:
        workbook.append("<definedNames>%s</definedNames>" % "".join(filters))
    workbook.append("</workbook>")
    rels.append('<Relationship Id="rId%d" Type="%s/styles" Target="styles.xml"/>' % (len(names) + 1, RNS))
    rels.append('<Relationship Id="rId%d" Type="%s/sharedStrings" Target="sharedStrings.xml"/>' % (len(names) + 2, RNS))
    rels.append("</Relationships>")
    types.append("</Types>")
    shared = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
              '<sst xmlns="%s" count="%d" uniqueCount="%d">' % (NS, len(strings.order), len(strings.order))]
    for text in strings.order:
        # A string that starts or ends with a space keeps it; the attribute says so.
        space = ' xml:space="preserve"' if text != text.strip() else ""
        shared.append("<si><t%s>%s</t></si>" % (space, escape(text)))
    shared.append("</sst>")
    styles = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + STYLES % NS
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/></Relationships>' % RNS)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in [("[Content_Types].xml", "".join(types)), ("_rels/.rels", root_rels),
                           ("xl/workbook.xml", "".join(workbook)), ("xl/_rels/workbook.xml.rels", "".join(rels)),
                           ("xl/styles.xml", styles), ("xl/sharedStrings.xml", "".join(shared))] + parts:
            info = zipfile.ZipInfo(name, date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            # The system that made the entry, fixed: zipfile writes 0 on
            # Windows and 3 elsewhere, so the committed workbook, made on
            # Windows, was stale on the first Linux run of the public
            # repository's CI, same size and different bytes.
            info.create_system = 0
            archive.writestr(info, text)
    return buffer.getvalue()


def estate_sheets(model: Model, views=None) -> List[Sheet]:
    """The workbook's sheets: a contents page, the systems, every other
    type that has records, the relations, and a sheet per framework."""
    return estate_book(model, views)[0]


def estate_workbook(model: Model, views=None) -> bytes:
    """The estate as the workbook a person is sent: its sheets, the lists
    its columns offer, and each sheet set to be read (`Look`)."""
    sheets, looks = estate_book(model, views)
    return workbook_bytes(sheets, estate_offers(model), looks)


def estate_book(model: Model, views=None) -> Tuple[List[Sheet], Dict[str, Look]]:
    """The workbook's sheets and how each is set."""
    from .placements import DOMAIN_FROM, domain_cells, framework_sheets, lens_cells, lens_frameworks

    name = str(model.config.get("name") or "Architecture Model")
    looks: Dict[str, Look] = {}
    typed: List[Sheet] = []
    kinds = _kinds(model.root)
    order = ["systems"] + [t for t in ENTITY_TYPES if t != "systems"]
    for type_name in order:
        entity_type = ENTITY_TYPES[type_name]
        records = model.all_of(type_name)
        if not records:
            continue
        columns = [entity_type.pk] + [f.name for f in entity_type.fields if f.name != entity_type.pk]
        if type_name == "interfaces":
            # Each connection's kind, read off its style and protocol: the
            # one word a reviewer changes to change both.
            columns.append("kind")
        cells = {}
        derived: Dict[str, Dict[str, str]] = {}
        if type_name == "capabilities":
            # Each capability's frameworks beside its name, for the person
            # the workbook is sent to; the placements themselves are the
            # relations sheet's rows, which is what the reader takes back.
            cells = framework_cells(model)
            columns.insert(2, FRAMEWORKS_COLUMN)
            # And what the model works out about each one (`assessment.py`),
            # after its frameworks: read-only, dropped when the workbook
            # comes back, since the processes, systems and work packages
            # they are worked out from are the rows to change.
            derived = assessment_cells(model)
            for offset, column in enumerate(DERIVED_COLUMNS, 3):
                columns.insert(offset, column)
            # The business domain each capability is in, its own or its
            # parent's, with where an inherited one comes from beside it:
            # written out its own only, 224 of the sample's 266 read blank
            # (2026-11-30). And the levels of its places in the framework
            # the map opens on, after the derived columns.
            domains = domain_cells(model)
            columns.insert(columns.index("company_domain") + 1, DOMAIN_FROM)
            lens_columns, lens = lens_cells(model, lens_frameworks(model, views))
            at = 3 + len(DERIVED_COLUMNS)
            columns[at:at] = lens_columns
            looks[type_name] = Look(frozenset([FRAMEWORKS_COLUMN, DOMAIN_FROM] + list(DERIVED_COLUMNS)
                                              + lens_columns), freeze=2)
        rows: List[List[str]] = [list(columns)]
        for record in sorted(records, key=lambda r: str(r[entity_type.pk])):
            clean = _clean(record)
            if type_name == "capabilities":
                # Worked out apart from the frameworks: an estate that places
                # nothing in a framework still has coverage and risk.
                clean[FRAMEWORKS_COLUMN] = cells.get(str(record[entity_type.pk]), "")
                clean.update(derived.get(str(record[entity_type.pk]), {}))
                held, source = domains.get(str(record[entity_type.pk]), ("", ""))
                clean["company_domain"] = held
                clean[DOMAIN_FROM] = source
                clean.update(lens.get(str(record[entity_type.pk]), {}))
            for column in SCALED_FIELDS:
                if clean.get(column) not in (None, ""):
                    clean[column] = rating_text(clean[column])
            if type_name == "interfaces":
                clean["kind"] = kind_of(record, kinds) or ""
            rows.append([_flatten(clean.get(c)) for c in columns])
        typed.append((type_name, rows))
        looks.setdefault(type_name, Look(freeze=2 if "name" in columns[:2] else 1))
    relation_rows: List[List[str]] = [["relation", "from", "to", "qualifier", "value"]]
    for relation, spec in RELATION_TYPES.items():
        for row in sorted(model.relation_rows(relation), key=lambda r: (str(r[spec.left_column]), str(r[spec.right_column]))):
            relation_rows.append([relation, _flatten(row.get(spec.left_column)), _flatten(row.get(spec.right_column)),
                                  spec.qualifier or "", _flatten(row.get(spec.qualifier)) if spec.qualifier else ""])
    contents: List[List[str]] = [["Sheet", "Holds", "Rows"],
                                 ["Contents", "%s, exported by Terrane; edit the model, not the workbook." % name, ""]]
    for type_name, rows in typed:
        contents.append([type_name, ENTITY_TYPES[type_name].label, str(len(rows) - 1)])
    contents.append(["relations", "every row of every relation: the relation, its two ends, and the qualifier where it has one",
                     str(len(relation_rows) - 1)])
    # Each framework in its own terms, read-only: what the auditor reads.
    shaped = framework_sheets(model, views)
    for sheet in shaped:
        contents.append([sheet.name, "%s in its own levels and order: every %s, each capability placed in it, "
                                     "the ones with nothing placed said so (read-only)"
                         % (sheet.name, sheet.rows[0][sheet.frozen - 1].lower()), str(len(sheet.rows) - 1)])
        # Banded on the level above the counted one, BIAN's business domain,
        # so a group of service domains reads as a group.
        looks[sheet.name] = Look(frozenset(), freeze=sheet.frozen, band=max(sheet.frozen - 2, 0),
                                 gaps=frozenset(sheet.gaps))
    # What every column of every sheet holds (terrane/dictionary.py).
    columns_sheet = column_rows(([("Contents", contents)] + typed + [("relations", relation_rows)]
                                 + [(sheet.name, sheet.rows) for sheet in shaped]), looks,
                                {sheet.name: sheet.levels for sheet in shaped})
    contents.append(["Columns", "what every column of every sheet holds, and which are read-only",
                     str(len(columns_sheet) - 1)])
    looks["Columns"] = Look(freeze=2, band=0, widest=110)
    contents.append(["", "Gray columns are read-only: worked out from the model, and dropped when the workbook "
                         "is read back.", ""])
    looks["Contents"] = Look(freeze=0, filter=False, widest=130,
                             links={r: row[0] for r, row in enumerate(contents, 1) if r > 2 and row[0]})
    return ([("Contents", contents)] + typed + [("relations", relation_rows)]
            + [(sheet.name, sheet.rows) for sheet in shaped] + [("Columns", columns_sheet)]), looks


def column_rows(sheets: Sequence[Sheet], looks: Dict[str, Look], levels: Dict[str, int]) -> List[List[str]]:
    """The Columns sheet: every column of every sheet given, with what it
    holds, its values and whether it is read-only. A framework sheet's first
    columns are its outline's levels; the relations sheet's are its own."""
    from .dictionary import define, define_column

    rows: List[List[str]] = [["Sheet", "Column", "What it holds", "Values", "Read-only"]]
    for name, sheet_rows in sheets:
        if not sheet_rows:
            continue
        look = looks.get(name) or Look()
        for i, column in enumerate(sheet_rows[0]):
            if name in levels:
                entry = define("<level>" if i < levels[name] else column, "framework sheets")
                readonly = True
            else:
                where = "workbook relations sheet" if name == "relations" else name
                entry = define_column(column, where)
                readonly = column in look.readonly
            rows.append([name, column, entry.definition if entry else "", entry.values if entry else "",
                         "Yes" if readonly else ""])
    return rows


#: What `compose` may say in a cell: the provider, the parts and a title.
#: Blocks, bindings, patterns and relations written out by hand are not
#: cells, and are said and left out rather than flattened into something
#: that would read back as a string.
COMPOSE_CELLS = ("provider", "modules", "title")


def module_text(entries) -> Optional[str]:
    """The parts of a product as one cell: `id`, `id as alias` for a part
    used under another name, `id (k=v, k=v)` for what it is bound with;
    None when an entry is not a part written that way."""
    words: List[str] = []
    for entry in entries:
        if isinstance(entry, str):
            words.append(entry)
            continue
        if not isinstance(entry, dict) or not entry.get("module") or set(entry) - {"module", "as", "with"}:
            return None
        word = str(entry["module"])
        if entry.get("as") and entry["as"] != entry["module"]:
            word += " as %s" % entry["as"]
        bound = entry.get("with") or {}
        if bound:
            if not isinstance(bound, dict) or any(isinstance(v, (dict, list)) for v in bound.values()):
                return None
            word += " (%s)" % ", ".join("%s=%s" % (k, v) for k, v in bound.items())
        words.append(word)
    return ";".join(words)


def record_cells(record: dict, where: str, notes: Optional[List[str]] = None) -> Dict[str, str]:
    """A record as its cells, by column: a field a column; a mapping, the
    answers under `parameters` or a product's `compose`, a dotted column
    per key (`parameters.account`, `compose.provider`); the parts under
    `modules` one cell; a list of words one cell with `;` between. What is
    not a cell is said in `notes` and left out, so nothing reads back as
    a string that was a structure."""
    cells: Dict[str, str] = {}

    def say(path: str, why: str = "") -> None:
        if notes is not None:
            notes.append("%s: %s is not a cell%s; left out" % (where, path, why))

    def put(column: str, value) -> None:
        if value is None or value == "" or value == [] or value == {}:
            return
        leaf = column.rsplit(".", 1)[-1]
        if leaf == "modules" and isinstance(value, list):
            text = module_text(value)
            if text is None:
                say(column, " (a part is `module`, `as` and `with`)")
            else:
                cells[column] = text
            return
        if isinstance(value, dict):
            for key, inner in value.items():
                if column == COMPOSE_KEY and key not in COMPOSE_CELLS:
                    say("%s.%s" % (column, key))
                    continue
                put("%s.%s" % (column, str(key)), inner)
            return
        if isinstance(value, list):
            if any(isinstance(v, (dict, list)) for v in value):
                say(column)
                return
            cells[column] = ";".join(str(v) for v in value)
            return
        cells[column] = rating_text(value) if column in SCALED_FIELDS else _flatten(value)

    for key, value in record.items():
        if str(key).startswith("_"):
            continue
        put(str(key), value)
    return cells


#: A page of the sketch as a row: what it shows, by type or by id, and
#: which lines; or the shipped view it uses, with what in `with.<name>`
#: columns. Styling and limits are the method's defaults either way, and a
#: row with a view id alone names a shipped view.
VIEW_COLUMNS = ["view_id", "use", "title", "kind", "layout", "group_by", "description", "types", "nodes", "edges"]


def view_rows(views) -> List[List[str]]:
    """The sketch's views as the rows of the `views` sheet."""
    found: List[Dict[str, str]] = []
    for view in views or []:
        if isinstance(view, str):
            found.append({"view_id": view})
            continue
        if not isinstance(view, dict):
            continue
        if view.get("use"):
            cells = {"use": str(view["use"])}
            for key, value in (view.get("with") or {}).items():
                cells["with.%s" % key] = _flatten(value)
            found.append(cells)
            continue
        if not view.get("view_id"):
            continue
        types: List[str] = []
        nodes: List[str] = []
        for include in ((view.get("scope") or {}).get("include") or []):
            if not isinstance(include, dict) or not include.get("type"):
                continue
            where = include.get("where") if isinstance(include.get("where"), dict) else {}
            id_in = where.get("id_in") if where else None
            if id_in:
                nodes.extend(str(i) for i in id_in)
            else:
                # A filter other than the ids is not a cell; the page shows the type.
                types.append(str(include["type"]))
        edges: List[str] = []
        for edge in view.get("edges") or []:
            if isinstance(edge, dict) and edge.get("via"):
                edges.append("%s (%s)" % (edge["via"], edge["label"]) if edge.get("label") else str(edge["via"]))
        grouped = view.get("group_by") or ""
        found.append({"view_id": str(view["view_id"]), "title": str(view.get("title") or ""),
                      "kind": str(view.get("kind") or "diagram"), "layout": str(view.get("layout") or ""),
                      # Several levels of grouping are a `;` list, as every list cell is.
                      "group_by": ";".join(str(g) for g in grouped) if isinstance(grouped, (list, tuple)) else str(grouped),
                      "description": str(view.get("description") or ""),
                      "types": ";".join(types), "nodes": ";".join(nodes), "edges": ";".join(edges)})
    extra: List[str] = []
    for cells in found:
        for key in cells:
            if key not in VIEW_COLUMNS and key not in extra:
                extra.append(key)
    columns = VIEW_COLUMNS + extra
    return [list(columns)] + [[cells.get(c, "") for c in columns] for cells in found]


def sketch_sheets(doc: dict, notes: Optional[List[str]] = None, root: Optional[Path] = None,
                  model: Optional[Model] = None) -> List[Sheet]:
    """A sketch's own records as sheets: what a drawing said, and nothing
    the quick door filled in to draw it. A sheet per type present, the id
    first and then every column any record of the type has, in the order
    they first appear (`record_cells`); the relations as the estate's
    workbook has them; the views. What is not a cell is said in `notes`;
    `root` is the estate whose connection kinds the interfaces sheet goes
    by, the shipped ones alone when the sketch is nobody's estate.

    The capabilities sheet always offers the rating and its basis, empty or
    not, since a pack is how an owner is asked to rate; given the estate's
    `model`, it carries what the model works out about each capability too,
    read-only, worked out from the whole estate and not the pictures."""
    typed: List[Sheet] = []
    kinds = _kinds(root if root is not None else shipped_root())
    order = ["systems"] + [t for t in ENTITY_TYPES if t != "systems"]
    for type_name in order:
        records = [r for r in (doc.get(type_name) or []) if isinstance(r, dict)]
        if not records:
            continue
        pk = ENTITY_TYPES[type_name].pk
        columns: List[str] = [pk]
        cells_of: List[Tuple[str, Dict[str, str]]] = []
        for record in sorted(records, key=lambda r: str(r.get(pk, ""))):
            cells = record_cells(record, "sheet %r: %s" % (type_name, record.get(pk, "")), notes)
            if type_name == "interfaces":
                kind = kind_of(record, kinds)
                if kind:
                    cells["kind"] = kind
            for column in cells:
                if column not in columns:
                    columns.append(column)
            cells_of.append((str(record.get(pk, "")), cells))
        if type_name == "capabilities":
            for column in ("maturity_level", "maturity_basis"):
                if column not in columns:
                    columns.append(column)
            if model is not None:
                derived = assessment_cells(model)
                for entity_id, cells in cells_of:
                    cells.update(derived.get(entity_id, {}))
                columns += [c for c in DERIVED_COLUMNS if c not in columns]
        rows: List[List[str]] = [list(columns)]
        for _entity_id, cells in cells_of:
            rows.append([cells.get(c, "") for c in columns])
        typed.append((type_name, rows))
    relation_rows: List[List[str]] = [["relation", "from", "to", "qualifier", "value"]]
    for relation, rows in (doc.get("relations") or {}).items():
        spec = RELATION_TYPES.get(relation)
        if spec is None:
            continue
        for row in rows:
            relation_rows.append([relation, _flatten(row.get(spec.left_column)), _flatten(row.get(spec.right_column)),
                                  spec.qualifier or "", _flatten(row.get(spec.qualifier)) if spec.qualifier else ""])
    views = view_rows(doc.get("views"))
    name = str((doc.get("model") or {}).get("name") or "A sketch")
    # The sketch's own words about itself, its name first: read back, they
    # title the pictures as the sketch did, not as the file is called.
    model_rows: List[List[str]] = [["key", "value"]]
    for key, value in (doc.get("model") or {}).items():
        if isinstance(value, (dict, list)):
            if notes is not None:
                notes.append("sheet 'model': %s is not a cell; left out" % key)
            continue
        model_rows.append([str(key), _flatten(value)])
    contents: List[List[str]] = [["Sheet", "Holds", "Rows"],
                                 ["Contents", "%s: what the drawing said, as records; nothing filled in to draw it." % name, ""],
                                 ["model", "the sketch's own words about itself, its name first", str(len(model_rows) - 1)]]
    for type_name, rows in typed:
        contents.append([type_name, ENTITY_TYPES[type_name].label, str(len(rows) - 1)])
    if len(relation_rows) > 1:
        contents.append(["relations", "every connection the drawing had that the method has a relation for",
                         str(len(relation_rows) - 1)])
    if len(views) > 1:
        contents.append(["views", "the pages: what each shows, by type or by id, and which lines; a row with a view id "
                                  "alone names a shipped view", str(len(views) - 1)])
    out: List[Sheet] = [("Contents", contents), ("model", model_rows)] + typed
    if len(relation_rows) > 1:
        out.append(("relations", relation_rows))
    if len(views) > 1:
        out.append(("views", views))
    return out


def change_sheets(d) -> List[Sheet]:
    """What changed between two revisions (`terrane.diff.Diff`) as sheets: what
    was added, what was removed, each field that changed with its value
    before and after, the relation rows added and removed, the views, the
    shapes and the parts; a sheet only where there is something to say,
    and a contents page that says so. The change log a governance board
    is sent, read off the model's own terms rather than off a git diff."""
    sheets_: List[Sheet] = []
    contents: List[List[str]] = [["Sheet", "Holds", "Rows"],
                                 ["Contents", "What changed from %s to %s, by Terrane." % (d.since, d.until), ""]]

    def sheet(name: str, holds: str, rows: List[List[str]]) -> None:
        if len(rows) > 1:
            sheets_.append((name, rows))
            contents.append([name, holds, str(len(rows) - 1)])

    sheet("added", "every record added, by type", [["type", "id", "name"]] + [[t, i, n] for t, i, n in d.added])
    sheet("removed", "every record removed, by type", [["type", "id", "name"]] + [[t, i, n] for t, i, n in d.removed])
    sheet("changed", "every field that changed, with its value before and after",
          [["type", "id", "name", "field", "before", "after"]]
          + [[t, i, n, c.field, c.before, c.after] for t, i, n, changes in d.changed for c in changes])
    rows: List[List[str]] = [["change", "relation", "from", "to", "qualifier", "value"]]
    for word, bucket in (("added", d.relations_added), ("removed", d.relations_removed)):
        for relation, rel_rows in bucket.items():
            spec = RELATION_TYPES.get(relation)
            for row in rel_rows:
                if spec is not None:
                    rows.append([word, relation, _flatten(row.get(spec.left_column)), _flatten(row.get(spec.right_column)),
                                 spec.qualifier or "", _flatten(row.get(spec.qualifier)) if spec.qualifier else ""])
                else:
                    ends = list(row.values())
                    rows.append([word, relation, _flatten(ends[0] if ends else ""), _flatten(ends[1] if len(ends) > 1 else ""), "", ""])
    sheet("relations", "every relation row added or removed", rows)
    rows = [["change", "view", "title or field", "before", "after"]]
    rows += [["added", v, title, "", ""] for v, title in d.views_added]
    rows += [["removed", v, title, "", ""] for v, title in d.views_removed]
    rows += [["changed", v, c.field, c.before, c.after] for v, _title, changes in d.views_changed for c in changes]
    sheet("views", "the views added, removed and changed", rows)
    rows = [["change", "what", "id", "before", "after"]]
    rows += [["changed", "shape", i, before, after] for i, before, after in d.shapes_changed]
    rows += [["added", "part", p, "", ""] for p in d.parts_added]
    rows += [["removed", "part", p, "", ""] for p in d.parts_removed]
    sheet("library", "the shapes whose version moved and the parts added or removed", rows)
    if not sheets_:
        contents.append(["", "nothing changed", "0"])
    return [("Contents", contents)] + sheets_


def export_changes(d, out_path: Path) -> Path:
    """Write what changed as one workbook at `out_path`."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(workbook_bytes(change_sheets(d)))
    return out_path


def export_excel(model: Model, out_path: Path) -> Path:
    """Write the estate as one workbook at `out_path`."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(estate_workbook(model))
    return out_path
