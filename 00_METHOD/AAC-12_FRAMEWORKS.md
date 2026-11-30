# AAC-12 — Frameworks

The model holds more than one framework, because each covers part of an
enterprise: a capability map shaped entirely like BIAN has no corporate
functions in it, and one shaped entirely like APQC has nothing specific to the
business.

Different domains answer to different bodies of practice. The model records
which, so a review knows which standard a domain is held to and a reader of the
map can tell a choice from an obligation.

The capability map is the organization's own; a framework says where a piece
of it sits in somebody else's vocabulary. The eleven below ship as examples of
common ones, records in `10_MODEL/frameworks/frameworks.yaml` that an
organization edits, adds to or deletes like any other.

## Two questions, two links

| Question | Link | Said by | What it carries |
|---|---|---|---|
| Does this part of the business follow the framework, and how firmly? | `capability_aligns_to_framework`, read "follows" | A level-0 domain | `alignment`: Governed by, Aligned to or Informed by |
| Where in the framework does this capability sit? | `capability_references_framework`, read "is placed in" | Any capability, usually level 1 | `ref`: a path in the framework's own terms |

Payments follows PCI DSS, and Clearing & Transaction Posting, inside it, is
placed in BIAN at Operations and Execution > Payments > Card Clearing. The
first is an obligation or a choice made for a whole domain; the second is a
location at the level the work is done. They are two links rather than one with two
qualifiers because every import and export format writes a link's one
qualifier, and the two would otherwise travel as one ambiguous column. In the
app one form writes both: a capability's **Map to a framework** writes the
placement, and for a domain the following too.

## The frameworks held

| | Type | What it is for |
|---|---|---|
| BIAN | Reference model | Banking business capabilities and service domains |
| APQC PCF | Reference model | Cross-industry operating and management processes |
| ITIL 4 | Practice framework | IT service management |
| DAMA-DMBOK | Body of knowledge | Data management and governance |
| COBIT 2019 | Governance framework | Governance and management of enterprise IT |
| NIST CSF | Practice framework | Cybersecurity risk management |
| CRI Profile | Practice framework | The financial sector's cybersecurity profile: NIST CSF 2.0 with the examiners' diagnostic statements |
| ISO/IEC 27001 | Standard | Information security management systems |
| PCI DSS | Standard | Cardholder data security |
| BIZBOK | Body of knowledge | Business architecture practice |
| TOGAF | Method | Enterprise architecture method and content |

`scope` is the field that stops a mapping claiming coverage the framework does
not give. ITIL has nothing to say about credit decisioning; DMBOK has nothing to
say about merchant sponsorship. Recording what each is for makes that legible
rather than something a reader has to already know.

## How firmly a domain follows

`capability_aligns_to_framework` carries an `alignment` qualifier, one of three:

| | |
|---|---|
| **Governed by** | A fact about the organization. An auditor turns up. |
| **Aligned to** | A choice somebody made, and can revisit. |
| **Informed by** | A borrowing. Useful vocabulary, no obligation. |

Payments is *governed by* PCI DSS, an obligation, and *aligned to* BIAN
because somebody chose that shape. One relationship for both would not say
which of the two is the obligation.

## Following is said at level 0

A level-1 capability inside Payments follows PCI DSS because Payments does.
Repeating the link on all 169 level-1 capabilities would make a copy on each
to keep in step, and a child updated without the rest would disagree with its
domain.

## A placement is a path

`ref` is written outermost first, joined with ` > `, in the framework's own
terms:

| Framework | A placement |
|---|---|
| BIAN | `Sales and Service > Sales > Customer Offer`: business area, business domain, service domain |
| ITIL 4 | `Service management > Incident Management`: group of practices, practice |
| CRI Profile | `Protect > Data Security (PR.DS) > PR.DS-01`: function, category, subcategory |
| APQC PCF | `9.0 Manage Financial Resources`: one level |
| DAMA-DMBOK | `Data Governance`: one level |

A framework's landscape nests by the first two levels, so BIAN opens on its
five business areas, ITIL on its three groups of practices and CRI on its
seven functions, each boxing its categories. A framework with an outline is
drawn from it: every box of the outline down to those two levels, in the
framework's own order, the ones with nothing placed in them drawn dashed as
gaps, and each box above the outline's counted level saying how much of it
the map reaches, "3 of 6 categories". One without an outline is drawn from
the paths placed in it. A capability placed twice in one framework is drawn
at its first placement and lists every one in its details. The business-layer import writes BIAN's paths from that
repository's own record of where each service domain sits; where the records
disagree, the place most of them give wins. ITIL's and CRI's it writes from
their outlines, below.

## An outline is what a path is read against

A framework's own structure is held in `22_FRAMEWORKS/`, one file per
framework and release, and a framework record names the one it is read
against in `outline`. Until November 2026 nothing held it, so a path could
name a service domain BIAN does not have and nothing could say how much of
BIAN the map reaches. The outlines are a library layer, read like the
others: the shipped ones first, then an organization's own in its own
`22_FRAMEWORKS/`. A newer release is a file with a new `outline_id`, and an
estate moves to it by changing one field.

| Outline | What it holds | Checked |
|---|---|---|
| `bian-14` | BIAN 14.0.0: 5 business areas, 38 business domains, 341 service domains; for the 258 with a published API what their API files give, a description for 257, a control record for 239, qualifiers and operations for 242 | yes |
| `cri-2` | CRI Profile 2.0: 7 functions, 26 categories, 110 subcategories, 291 diagnostic statements, by identifier, with NIST CSF 2.0's names; no CRI statement text | yes |
| `itil-4` | ITIL 4's 34 practices in their 3 groups, names only | no |
| `dmbok-2` | DAMA-DMBOK's 11 knowledge areas, names only | no |
| `apqc-pcf-7-4` | APQC PCF 7.4's 13 level-1 categories, names only | no |
| `cobit-2019` | COBIT 2019's 40 objectives in their 5 domains, names only | no |

What is shipped follows the business repository's rule: what a publisher
puts out openly is reproduced as far as its terms allow, and what is
proprietary is named and nothing more. ISO/IEC 27001, PCI DSS, BIZBOK, TOGAF
and NIST CSF have no outline; the folder's README says why for each.

A path is read loosely on purpose. Its elements are compared without case,
spaces or punctuation, in American spelling, so BIAN's API spelling of a
qualifier ("Productand Service Planning") and a placement in British
spelling both find their node. An element may be a node's identifier, its
name, or both: `PR.DS`, `Data Security` and `Data Security (PR.DS)` are the
same category. Levels may be skipped, so `PR.DS-01` alone is a placement.
What a path may not do is name an ancestor its node does not have:
`Detect > PR.DS-01` is wrong. An outline whose identifiers are a hierarchy
of numbers, as APQC's are, says `numbered: true`, and a placement below
where it stops is read as under the node its number falls in: `9.2 Perform
Revenue Accounting` is in 9.0. A number the outline holds is not climbed,
so `6.0 Develop and Manage Human Capital`, an older release's numbering,
is still wrong. `written` says how each level is written in a path and on
a landscape: a CRI category as `Data Security (PR.DS)`, an APQC category
as `7.0 Develop and Manage Human Capital`.

In the app, **Map to a framework** offers the places the model already
uses first, then the rest of the framework's outline from the level a
capability answers to down, so the first capability placed in a part of
BIAN is picked from BIAN rather than typed from memory.

**Checked** means the list is the publisher's own, fetched whole, and a
placement it lacks is a warning, `framework.ref_unknown`, which says where
the thing the path ends on actually sits when it sits somewhere. A
names-only list was typed from a table of contents; a placement it lacks is
counted as placed nowhere rather than called wrong.

## How much of a framework the map reaches

The grid's count says how much of the map a framework reaches; its bottom
row, Framework covered, says how much of the framework the map reaches. Each outline names the level
a capability answers to, its `counted` level: BIAN's service domain, CRI's
category, ITIL's practice. A node there is covered when something is placed
at it or below it. On the card issuer's map, November 2026:

| Framework | Covered |
|---|---|
| BIAN | 76 of 341 service domains |
| CRI Profile | 17 of 26 categories |
| ITIL 4 | 21 of 34 practices |
| APQC PCF | 6 of 13 categories |
| DAMA-DMBOK | 11 of 11 knowledge areas |
| COBIT 2019 | 0 of 40 objectives |

Every placement counts, not one per capability: a capability placed in two
of BIAN's service domains covers both. A low number is not a failing in
itself. BIAN covers the whole of banking and a card issuer does a part of
it; COBIT is followed by the risk and technology domains and nothing is
placed in it.

## Where each framework lands

| View | What it answers |
|---|---|
| `capability-map` | The whole map on one page: the 169 level-1 capabilities in their 29 domains. It opens on BIAN: the 112 placed in it say their service domains under their names, and the 57 that are not keep their shade with no line. Choose another framework above it and the tiles say where they sit in that one |
| `frameworks` | Every framework against every domain, in one grid: a ring for how firmly the domain follows it, a number for how many of its capabilities are placed in it, and under each framework with an outline how much of it the map reaches |
| `framework-landscape` | One framework's own shape, with the capabilities placed in it and its gaps. Drawn for every framework something is placed in, an organization's own included |
| `capability-alignment` | One domain: what it follows, where its capabilities are placed, and the controls and systems around it |

The first three replace nine: a landscape per framework, five of them; a
domains map beside the top-level map; and three views that each showed part
of the grid.

## The map's own shape: BIZBOK

The frameworks above are lenses on a domain's work. The shape of the map
itself follows BIZBOK, the Business Architecture Guild's body of knowledge,
and `terrane validate` checks its rules as warnings, since a map drawn
another way is a map to rework, not a broken model:

| Code | The rule |
|---|---|
| `capability.name_joins_two` | A capability is one thing. A name that joins two with `&`, `and` or a comma names two |
| `capability.name_verb` | The business object first, then what is done with it: `Agreement Management`, `Card Clearing`. Not a verb phrase (`Run the Enterprise`), and not an activity standing alone (`Marketing`; `Billing, Statements & Rewards`) |
| `capability.no_business_object` | A domain at the top of the map manages a business object of its own (AAC-07's `business_objects`). Silent in an estate that records none |
| `capability.object_twice` | A business object is managed in one branch of the map; two domains managing it are one domain, or one of them only uses it |

A capability's level is read off its parents, not off `capability_level`: a
LeanIX import or a drawing brings a name and a parent and no level. Below the
top, a capability may manage a narrower object (Authorization under
Transaction Management) or none, when it breaks its parent's object down by
what is done with it, so only the top is asked to manage one. An object
followed by its action's usual noun passes, `-ing` or not, which is also the
vocabulary BIAN's service domains use; the rule refuses `Marketing`, not
`Card Clearing`.

The card issuer's map was restructured to these rules on 2026-11-23, where it
is written, in process-studio. Seven domains came out of domains that joined
two objects (Compliance out of Risk, Dispute out of Fraud, Card and Card
Account out of Originations and Servicing, Reward out of Billing, Legal
Matter and Facility out of People, Legal and Corporate Services); 138 names
changed and kept their ids; seven capabilities that were two things were
split, each link re-pointed from the process or stage that does the work;
Technology, Security and Data were filled out from ITIL 4, CSF 2.0 and DMBOK.
Before it, the checks found 157 names joining two things and seven naming an
activity; after it, none. The source's three tiers were dropped on
2026-11-28: BIZBOK defines none, and BIAN's own levels are business areas,
business domains and service domains (AAC-10).

## Mapping your own

From the app: open a capability, and **Map to a framework** in its details
asks which framework, where in it (the paths the model already uses are
offered), and for a domain how firmly it follows it. For many capabilities: a folder
holding `relations/capability_references_framework.csv`, with the columns
`capability_id`, `framework_id` and `ref`, brought in with **New > Import**.
A framework of your own is a record in `10_MODEL/frameworks/`; its landscape
appears as soon as something is placed in it.

## A domain with no framework

Twenty-eight of the twenty-nine domains follow at least one framework, and
Partner Management follows none: no external body of
practice has much to say about it as this enterprise does it. A link for it
would record governance that does not exist.

The `frameworks` view is a **report** drawn as a grid rather than a diagram:
it answers a question with a set, and drawing it as a graph would only
suggest the lines mean something structural.
