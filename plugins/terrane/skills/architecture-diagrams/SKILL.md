---
name: architecture-diagrams
description: Draw architecture diagrams from the organization's catalog with the terrane tools, answer what depends on what, and propose new systems or connections for approval. Use when someone asks for an architecture diagram, a landscape, a context or capability map, what a system talks to, what breaks if something goes down, or to add something to the architecture.
---

# Architecture diagrams from the catalog

The terrane tools read an organization's architecture catalog: its
systems, connections, data, capabilities, products and owners, as
records people keep. A diagram here is a view of those records. It is
not a sketch of what an architecture of this kind usually looks like.

## The rule

Draw only what is recorded. If someone asks for a thing the catalog
does not hold, say so, and offer to propose it. Never fill a gap from
what you know of similar systems.

## Drawing

1. Call `describe_catalog` once to learn the views and the record types.
2. Turn every name a person used into an id with `search_catalog`. Do not
   guess an id. A hit that matched only some of the words is probably not
   what they meant: say nothing recorded matches, and offer the closest.
3. Call `draw_view` with a view, and for a view about one record that
   record's id. Show the person the picture it returns, and say in a
   sentence what the view shows.

For "what does this talk to" or "what breaks if this goes down", call
`impact_of` and answer from what it returns, with a drawing of the
record beside it where a view fits.

## A diagram the person can go on editing

A picture from `draw_view` is finished as it is. When the person wants
their own diagram, wants something put on or taken off, or wants to edit
by hand, call `make_diagram` instead: from the same view, or from
records by id. It returns a picture and a link. Give them the link: it
opens the diagram on the Terrane canvas in their browser, where they
can move things, draw, and keep it in the estate when it is right.

Change it for them with `change_diagram`. If they say they edited it
themselves, call `read_diagram` first, so you see what they did.

Something the catalog does not hold can be drawn on a diagram as a
sketch box, joined to the rest with sketch lines. A sketch is only
drawing: it is not in the catalog, and you say so whenever you describe
the diagram. When someone asks for a thing that is not recorded, ask
which they want: sketched on this diagram, or proposed for the catalog.
Do not choose for them. A sketch can be proposed later with
`promote_sketch`; once it is approved, the box becomes the record.

## Adding something

Nothing you call writes to the catalog. A new system, connection or
other record is a proposal that the catalog's owner approves.

1. Search first. Reuse the ids of records that exist, and leave their
   fields out: a proposal adds records and does not change them.
2. Call `propose_change` with the new records in the catalog's own
   fields.
3. If it comes back `needs_decision`, the question is the person's, not
   yours: ask whether each record is one of the candidates listed or
   really new, and which org unit owns what has no owner. Wait for the
   answer. Never supply it yourself.
4. If it comes back `refused`, tell the person why. Do not rename a type
   or a field to get past it; a new kind of record is the catalog
   owner's to add.
5. If it comes back `ready`, show the picture and say what it would
   add. It is a proposal awaiting approval. Never say it was added.

`submit_proposal` sends a ready proposal to the catalog's owner as a
pull request. It is there only when the server was started to allow it.
Call it only after the person has seen the picture and told you, in
their own words, to send it.
