# Halbrook Flow Controls

A third example estate: a made-up maker of industrial pumps, control valves
and actuators -- four plants, distributors and OEMs, a connected installed
base -- in the middle of moving its ERP from SAP ECC to SAP S/4HANA. It is
modeled with the same metamodel, engine, library and views as the card issuer
in `10_MODEL/` and the health system beside it, and it is here to show the
portfolio fields, a migration's timeline and the clean-core checks working on
the kind of estate they were written for.

Halbrook is made up, and so is every system, date, figure and decision in it.
The SAP products named are real; nothing about how Halbrook runs them is
anybody's.

## What is in it

- **Two ERPs, one leaving.** ECC 6.0 on premises, Active, marked Migrate,
  phasing out in 2027-Q3 and switched off in 2028-Q2; S/4HANA Cloud Private
  Edition, Planned, phasing in from 2026-Q2 to go-live in 2027-Q3, tagged
  `clean-core`. The middleware, the reporting and the planning that ECC
  leans on leave with it -- PI/PO, BW, APO -- each with a successor:
  Integration Suite, Datasphere, IBP.
- **The extensions, decided one by one.** The custom warranty transactions in
  ECC are rebuilt beside S/4HANA on BTP; the rebate user exits are retired
  for S/4HANA's own settlement management; the variant configuration exits
  were converted into the core, tolerated through go-live, and the check
  says they are built inside it. Each is a system with `extends_system_id`.
- **Today's interfaces and the target's, in one model.** Thirty through
  PI/PO into ECC by remote function call, IDoc and file, Active; thirty-four
  into S/4HANA through Integration Suite by released API and IDoc, or out of
  it by business events on Advanced Event Mesh, Planned. Sixty-four in all,
  every one of a connection kind.
- **A portfolio, assessed.** Every system has its functional and technical
  fit and a TIME disposition; the ones leaving name their successors; the
  ones arriving or leaving have their lifecycle quarters, so the timeline
  draws the migration.
- **The program.** One roadmap, ten work packages in three waves, and five
  change requests, one of them deferred: moving the portal's direct call on
  S/4HANA behind the integration platform.
- **Governance an SAP program adds.** Seven controls under five policies:
  SOX change management, segregation of duties and access certification;
  export screening; the architecture board's review of every extension of
  the ERP; and a person approving what the pump failure model proposes, with
  the model monitored against what technicians find.
- **A business layer.** A two-level capability map of thirty capabilities
  and nine data assets, each mastered by the system that owns it in the
  target.

Twenty-nine systems, sixty-four interfaces, 175 entities and 125
relationships, and twenty-two views.

## What the gate says

Zero errors, and fourteen warnings, all meant. Ten are the shipped shapes
each waiting for a landing zone, as on an empty model: Halbrook builds no
product on them. Four are the clean-core findings the migration has left:

| Finding | What | Why it is there |
|---|---|---|
| `clean_core.point_to_point` | `INT-PORTAL-S4-AVAILABILITY` | The portal calls S/4HANA's released price and availability API directly for its response time. Published, so clean; around the platform, so reported; the change request to move it was deferred |
| `clean_core.reach_in` | `INT-S4-MES-REPLICA` | The plants keep reading production orders off a replica of the ERP's tables until the event feed is proven |
| `clean_core.point_to_point` | `INT-S4-MES-REPLICA` | The same replica, not through the platform either |
| `clean_core.in_core` | `SYS-S4-VC-EXITS` | The variant configuration exits, converted into the core and reaching it by no interface |

ECC is not tagged `clean-core`, so nothing reaching it by remote function
call is asked: that is the history the migration retires. Datasphere reads
S/4HANA's released views directly, as SAP's analytics platform does, and its
interface records the pattern it applies (`analytics-landing-zone`), which
is a design written down rather than a finding.

## How it is held

| | |
|---|---|
| `10_MODEL/` | The model, laid out as the sample's is |
| `30_VIEWS/` | Twenty-two views. Twenty-one are shipped views copied unchanged, held byte for byte to the originals by a test; `clean-core` is Halbrook's own, the core and everything that touches it, since neither shipped estate keeps a core clean and a view of one would select nothing there |
| `library/` | Four connection kinds of its own: a released API (OData, Published), an IDoc and a remote function call (both Classic), and EDI with a trading partner over AS2 |

It holds no copy of the shipped library: `shipped_library: ../..` reads the
shapes, parts, blocks, patterns and connection kinds from the repository, the
clean-core pattern among them. Nothing generated is committed for it; the
gate and `test_third_estate.py` hold it, and `70_ARTIFACTS/` here is ignored.

Its LeanIX inventory, as of today, is in
[`60_SOURCES/leanix/`](../../60_SOURCES/leanix/README.md): what an import from
LeanIX would start the estate from, before the lifecycle quarters, the
connection kinds and the S/4HANA target were drawn in here.

## Running it

```bash
cd 50_ENGINE && python -m terrane --root ../90_EXAMPLE/halbrook-flow validate
```

```bash
python -m terrane --root ../90_EXAMPLE/halbrook-flow impact SYS-ECC
```

```bash
python 80_APP/app/server.py --root 90_EXAMPLE/halbrook-flow --port 8022
```

Good first views: **SAP S/4HANA — The Clean Core**, **System Lifecycles**,
**Rationalization (TIME)**, **What Is Leaving, and What Takes Over** and
**SAP Integration Suite — Hub and Spokes**.
