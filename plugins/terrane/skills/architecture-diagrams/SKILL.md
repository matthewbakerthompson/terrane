---
name: architecture-diagrams
description: Draw architecture diagrams from the organization's catalog with the terrane tools, draw a cloud architecture, entity relationship, UML class, sequence, process or flow diagram from a description, answer what depends on what, and propose new systems or connections for approval. Use when someone asks for an architecture diagram, a landscape, a context or capability map, a data model, a sequence or process diagram or a flow chart, what a system talks to, what breaks if something goes down, or to add something to the architecture.
---

# Architecture diagrams from the catalog

The terrane tools read an organization's architecture catalog: its
systems, connections, data, capabilities, products and owners, as
records people keep. A diagram of what is recorded is a view of those
records, not a sketch of what an architecture of this kind usually looks
like.

## The rule

Never pass off what is not recorded as recorded. A diagram from the
catalog holds only what the catalog holds: if someone asks for a thing it
does not, say so, and never fill a gap from what you know of similar
systems. A diagram of something not recorded is drawn from text, further
down, and you say it is drawing.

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

A sketch box is one placeholder on a diagram of records, for a thing the
catalog does not hold, joined to the rest with sketch lines. It is only
drawing: it is not in the catalog, and you say so whenever you describe
the diagram. When someone wants one such thing on their diagram, ask
which they want: sketched there, or proposed for the catalog. Do not
choose for them. A sketch can be proposed later with `promote_sketch`;
once it is approved, the box becomes the record. On a diagram drawn from
text there is no sketch box: add the thing to the text and send the whole
text again. When they ask for a whole diagram of things that are not
recorded, do not build it out of sketch boxes: draw it from text.

## A diagram that is not from the catalog

Call `draw_diagram` with a title, a kind and the text when the person asks
for a kind of diagram, or for a picture of more than one box of things
that are not recorded. What is recorded is drawn from the catalog instead,
with `draw_view` or `make_diagram`, so search first. Do not ask whether to
sketch or propose: draw it, say it is drawing and not the catalog, and
offer to propose the parts that ought to be recorded.

When they want recorded systems in a kind the views do not draw, such as a
sequence between two of them, search first, use the recorded names exactly,
draw it from text, and still say the diagram is drawing and not the
catalog.

A first diagram of 6 to 15 boxes reads well. Past about 25, propose
splitting it into two or more. A sequence has fewer: its boxes are who
takes part.

- Give the person the link every time you make or change a diagram. A
  canvas they already have open on it redraws by itself; where they have
  unsaved work there, it says the diagram changed and lets them reload.
- A reply with state `refused` says why nothing was drawn. Fix the text
  and call again. A reply with drawn false has kept the text, and their
  browser draws it from the link.
- To revise, send the whole new text to `change_diagram` as text. It
  replaces what the old text drew, and shapes they drew themselves stay.
  Start from the text `read_diagram` returns, unless it is the text you
  just sent in this conversation; never write it again from memory.
- If they say they edited it, call `read_diagram` first. When it says
  edited is true, the shapes are not as you last drew them: say that new
  text would draw over that, ask, and pass `replace_edited` only if they
  say yes.

<!-- kinds:start -->
| kind | diagram | when it fits |
| --- | --- | --- |
| cloud | Cloud architecture | services, networks and what flows between them: an AWS, Azure or Google architecture, a deployment, an integration |
| er | Entity relationship | the tables or entities of some data, their keys and how they relate |
| uml | UML class | classes with their attributes and operations, and how they relate |
| sequence | Sequence | who sends what to whom, in order: a request through systems, a protocol, a sign-in |
| process | Process | a business process: who does each task, what starts and ends it, and its decisions |
| flow | Flow chart | steps and decisions with no lanes: an algorithm, a troubleshooting guide, how something is decided |

### Cloud architecture (kind cloud)

- A name is a box: `A > B: words` is a line with its words, `A - B` has no arrowhead, `A --> B` is dashed, `A <> B` goes both ways.
- `A > B > C` is a chain and `A > B, C` one to several. Put spaces around each arrow, and quote a name that holds one, or a colon.
- `Name { A, B }` is a frame, for the account, the network and each tier; a line may run to a frame.
- A frame may hold frames, on lines of their own or on one: `AWS { VPC { EC2, RDS }, S3 }`.
- A product's plain name finds its mark (S3, Postgres, Blob Storage, Pub/Sub). A box named for what it does says its product: `Orders [icon: aws-lambda]`, starting aws-, azure-, gcp-, oci-, k8s-, cisco- or net-.
- Load Balancer, Database, Cache or Queue alone has the mark of the one cloud the diagram is of, and a plain icon on any other; Users has a plain icon.
- Give no box a shape: one shape takes the product marks off every box.
- Label the lines with what flows and keep to one direction: left to right, or `direction down`.

```text
direction right
Users > CloudFront: HTTPS
CloudFront > S3: static pages
AWS account {
  Virtual network {
    Public tier {
      Load Balancer
    }
    Application tier {
      Orders [icon: aws-ecs], Payments [icon: aws-ecs]
    }
    Data tier {
      Orders database [icon: aws-rds], Cache
    }
  }
  File storage { S3 }
}
CloudFront > Load Balancer: API calls
Load Balancer > Orders, Payments
Orders <> Cache: reads and writes
Orders > Orders database: SQL
Payments > Orders database: SQL
Payments --> SQS: payment events
SQS > "Receipts - email" [icon: aws-lambda] > SES
Virtual network - CloudWatch: logs and metrics
```

### Entity relationship (kind er)

- A table is `users { id string pk, name string }`, or a column to a line between `{` and `}`: name, type, then pk or fk. Give each table its key.
- Name a relationship by its columns: `orders.user_id > users.id` is many to one; `<` is one to many, `-` one to one, `<>` many to many.
- `users [icon: user] {` puts a small picture by the table's name.
- Lines carry no words, there are no frames or direction lines, and a table's relationship to itself is not drawn.

```text
customers [icon: user] {
  id uuid pk
  name text
  email text
}
addresses { id uuid pk, customer_id uuid fk, city text }
orders { id uuid pk, customer_id uuid fk, placed_at timestamp }
order_lines { id uuid pk, order_id uuid fk, product_id uuid fk, quantity int }
products { id uuid pk, name text, price decimal(10,2) }
categories { id uuid pk, name text }
payments { id uuid pk, order_id uuid fk, amount decimal(10,2) }
addresses.customer_id > customers.id
customers.id < orders.customer_id
order_lines.order_id > orders.id
order_lines.product_id > products.id
products.id <> categories.id
payments.order_id - orders.id
```

### UML class (kind uml)

- Mermaid's class diagram, read strictly: the first line is `classDiagram`, and a line it does not know (a namespace, a note, a generic) is refused.
- `class Account {`, a member to a line, `}`. An attribute is `-UUID accountId` or `-accountId: UUID`: + public, - private, # protected, ~ package.
- An operation is `+close(reason: Text) void`; `$` after its () makes it static, `*` abstract.
- `<<interface>>`, `<<abstract>>` or `<<enumeration>>` goes inside the braces, or on a line of its own: `<<interface>> Owner`.
- `Account <|-- Savings` inherits, `Owner <|.. Customer` realizes the interface Owner, `A *-- B` is made of B, `A o-- B` has B.
- `A --> B` knows B, `A -- B` is a plain association, `A ..> B` uses B.
- Show the classes and members the question turns on and leave the rest out, and name each association.
- How many at each end, and a name: `Account "1" *-- "0..*" Transaction : holds`. Only *--, o--, --> and -- take how many.

```text
classDiagram
class Account {
  <<abstract>>
  -UUID accountId
  -balance: Money
  #openedOn: Date
  ~audit()
  +close(reason: Text) void
  +interest()* Money
  +nextNumber()$ String
}
class Transaction {
  +amount: Money
}
class Owner
<<interface>> Owner
class Status {
  <<enumeration>>
  OPEN
  CLOSED
}
Account <|-- Savings
Owner <|.. Customer
Account "1" *-- "0..*" Transaction : holds
Ledger "1" o-- "0..*" Account : lists
Customer "1" --> "0..*" Account : owns
Account --> Status
Statement ..> Account : reads
Customer "1" -- "0..*" Statement : receives
```

### Sequence (kind sequence)

- `Client > Server: request` is a message and `Server --> Client: reply` a dashed one; `Server > Server: check` is to itself. `autoNumber on` numbers them.
- Participants stand in the order first named, so name them in the order they first speak; `order Client, Server` sets it.
- `activate Server` and `deactivate Server` mark while it works.
- `loop [label: until done] {` to `}` repeats. `alt [label: found] {`, `} else [label: missing] {`, `}` chooses.
- `opt [label: asked for] {` is written like loop; `par [label: one] {`, `} and [label: two] {`, `}` runs side by side.
- Not Mermaid's sequenceDiagram: no `->>`, participant or note lines. A line that is not a message names a participant.
- Include an activation or a block, or give kind sequence: messages alone read as boxes and lines.

```text
autoNumber on
order Shopper, Web app, Orders API, Payments, Warehouse
Shopper > Web app: pay
Web app > Orders API: create order
activate Orders API
loop [label: up to three tries] {
  Orders API > Payments: charge card
  Payments --> Orders API: result
}
alt [label: accepted] {
  par [label: reserve] {
    Orders API > Warehouse: reserve stock
  } and [label: record] {
    Orders API > Orders API: mark paid
  }
  Orders API --> Web app: order number
} else [label: declined] {
  Orders API --> Web app: reason
}
deactivate Orders API
opt [label: receipt wanted] {
  Web app --> Shopper: emailed receipt
}
```

### Process (kind process)

- `Name {` to `}` is a lane, for who does the work. On one line: `Lane { Approve [type: activity], Paid? [type: gateway], Done [type: event] }`.
- Say what each thing is: `[type: event]` at the start and at each end, `[type: activity]` for a task, `[type: gateway]` for each decision.
- `A > B > C` is the flow. Label each branch of a gateway: `Paid? > Ship: yes`, `Paid? > Remind: no`.
- A task may carry a small picture: `[type: activity, icon: mail]`. A process has no product marks.
- Leave out direction lines: lanes run one under another with the flow left to right, and `direction down` loses them.

```text
Customer {
  Order placed [type: event]
  Pay invoice [type: activity], Order closed [type: event]
}
Sales {
  Check order [type: activity], In stock? [type: gateway]
  Email the customer [type: activity, icon: mail], Order canceled [type: event]
}
Warehouse {
  Pick and pack [type: activity], Ship [type: activity]
}
Finance { Send invoice [type: activity] }
Order placed > Check order > In stock?
In stock? > Pick and pack: yes
In stock? > Email the customer: no
Email the customer > Order canceled
Pick and pack > Ship > Send invoice > Pay invoice > Order closed
```

### Flow chart (kind flow)

- Steps and decisions: `Start [shape: oval] > Check the form > Complete? [shape: diamond]`.
- Label each branch: `Complete? > Pay: yes`, `Complete? > Ask again: no`. `A --> B` is dashed, for a way back.
- `direction down` runs it top to bottom; keep to one direction.
- Give the ends `shape: oval` and each decision `shape: diamond`. A step has a picture only where it asks for one, `[icon: mail]`.
- After a name, `[shape: diamond, color: red]`: also rectangle, hexagon, cylinder, document, cloud or person; also orange, yellow, green, blue, purple or gray.

```text
direction down
Request arrives [shape: oval] > Check the form > Complete? [shape: diamond]
Complete? > Ask for what is missing: no
Ask for what is missing --> Check the form: sent again
Complete? > Over the limit? [shape: diamond]: yes
Over the limit? > Manager approves? [shape: diamond]: yes
Over the limit? > Pay [color: green]: no
Manager approves? > Pay: yes
Manager approves? > Refuse [color: red]: no
Pay > Done [shape: oval]
Refuse > Done
```
<!-- kinds:end -->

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
