# System Lifecycles

Every system with a phase-in, a phase-out or an end of life on a quarterly timeline, grouped by business domain: a leaving system from its phase-out to the quarter it is switched off, an arriving one from its phase-in to its go-live, and one with both ends recorded across its whole life. Read a replacement as two bars; where they overlap is the time the old and the new run side by side.

![System Lifecycles](../svg/lifecycle-timeline.svg)

```mermaid
gantt
  title System Lifecycles
  dateFormat YYYY-MM-DD
  axisFormat %Y-%m
  section Card Issuing
  Core Card Ledger :active, SYS_CORE_LEDGER, 2028-07-01, 2030-12-31
  section Servicing
  Statement Generation :active, SYS_STATEMENTS, 2027-07-01, 2028-06-30
```

| Under | What | From | To | Status | Reaches |
|---|---|---|---|---|---|
| Card Issuing | Core Card Ledger <br>`SYS-CORE-LEDGER` | 2028-Q3 | 2030-Q4 | Active | — |
| Servicing | Statement Generation <br>`SYS-STATEMENTS` | 2027-Q3 | 2028-Q2 | Active | Document management and archive (succeeded by) |

2 dated things; 1 without a quarter, listed under the bars that reach them. Generated from the model; this is a timeline, so the axis is time and the layout chose nothing.
