# Drawing a diagram

Terrane makes diagrams in two ways.

* **From the model.** A view is a question asked of your records ("every
  system, by domain"), and its diagram redraws itself when a record changes.
  Most of the diagrams in the app are these. [Views](../00_METHOD/AAC-04_VIEWS.md)
  says how to write one.
* **By hand.** You place boxes and lines on a canvas, type a few lines of
  text, or ask an assistant. That is this guide.

The two mix. A diagram drawn by hand can hold real systems from the model
beside shapes that are only drawing, and a shape with a product's logo can be
made a record when the thing it stands for is real.

## Start one

1. Open the app (`terrane app`) and press **New**, then **Diagram**.
2. Pick what you are drawing. **Add** opens on what that kind is drawn with,
   and the toolbar changes to suit:

   | Kind | For |
   |---|---|
   | Cloud architecture | Services with their logos, in accounts, networks and subnets |
   | Entity relationship | Tables with columns and keys, and how they relate |
   | UML class diagram | Classes, their attributes and operations, and how they relate |
   | Sequence | Who calls whom, in order, down the page |
   | Process (BPMN) | Events, tasks and gateways, in lanes |
   | Flow chart | Steps and decisions |
   | From this estate | The systems, data and teams the model already holds |

3. Draw. It saves as you go, to a file in `30_VIEWS/`, from the first thing
   you put on it.

You can also drop a Visio, draw.io or ArchiMate file on the empty sheet. You
are shown what it would add before anything is written.

## The canvas

**Add** (or A) opens everything you can place. Type to search it all: `RDS`,
`load balancer`, the name of one of your systems.

| Add's list | What placing one does |
|---|---|
| For this diagram | Draws what this kind is made of: a class, a table, a lane |
| Icons and logos | Draws a box with that product's mark. It is on this diagram only |
| Whole applications, Parts of an application, Business systems, Building blocks, Cloud services | Makes new records in the model, and shows them here |
| Systems, Data, Actors, Teams | Shows a record the model has, with its lines to what is already on the diagram |
| Boundaries | Places an account, a network zone or a whole view to put things in |

The other tools draw things that belong to this diagram alone: shapes, text,
notes, frames and lines. Select anything to see its details in the panel at
the right; the button at the top right corner shows and hides that panel.

* **Join two things.** Drag from one to the other with the line tool. Between
  two records you are asked whether it is a connection the model should keep,
  or just a line.
* **Turn a sketch into a record.** Select a shape that has a product's logo and
  press **Make it a record** in its details. The model then holds it, and it can
  appear on other diagrams. A plain shape has no such button, because it does
  not say what kind of thing it is: add that from **New**, **System** instead.
* **Say how far along it is.** With nothing selected, the details have the
  diagram's name, kind and status: Draft, Proposed, Approved or Retired.
* **Keys.** Press ? for the list. The common ones: V select, H or Space move
  the sheet, R shape, T text, N note, F frame, L line, Ctrl+Z undo, Ctrl+D
  duplicate, Ctrl+G frame what is picked.

## A UML class diagram, by hand

1. **New**, **Diagram**, **UML class diagram**.
2. Press **Class** and click the sheet. The arrow beside it has Interface,
   Abstract class and Enumeration.
3. Fill in the class in the details panel: its name, then **+ Add attribute**
   and **+ Add operation**. Each row has a visibility (+ public, - private,
   # protected, ~ package), a name and a type; the arrow at its end has the
   rest, such as static and abstract. The box grows to fit.
4. Press **Relationship**, choose one, and drag from one class to the other.
   Its details hold the name, the roles and how many at each end.

   | Relationship | Means |
   |---|---|
   | Association | One knows the other |
   | Aggregation | One has the other, which can live without it |
   | Composition | One is made of the other |
   | Inheritance | One is a kind of the other |
   | Realization | A class implements an interface |
   | Dependency | One uses the other |

A class belongs to its diagram and is not a record. It can point at a business
object in the model, which opens from its details.

## From text

Typing is the quickest way to a first drawing. Press **From text** on the
toolbar (in a narrow window, scroll the toolbar sideways to reach it), or
Ctrl+K and type "text". Write a few lines, press **Draw it** (or
Ctrl+Enter), and it is laid out for you. Everything drawn can then be moved
and restyled by hand.

Press **From text** again to change the words and draw again. That replaces
what the text drew and leaves what you added by hand.

The text for each kind is below, with an example that draws the picture above
it. Paste one in to start from.

### Boxes and lines

These work in a cloud architecture, a process and a flow chart.

| Write | To draw |
|---|---|
| `Web server` | A box |
| `A > B` | A line with an arrow; `A > B > C` is a chain and `A > B, C` one to several |
| `A > B: sends orders` | A line with words on it |
| `A - B` | A line with no arrow |
| `A --> B` | A dashed line |
| `A <> B` | An arrow at both ends |
| `Network { A, B }` | A frame around A and B. A frame can hold frames, and a line can run to one |
| `Orders [icon: aws-lambda]` | A box with that logo |
| `Refuse [shape: diamond, color: red]` | A box of that shape and color |
| `direction down` | The whole diagram top to bottom rather than left to right |
| `// a note to yourself` | Nothing |

Put a space on each side of an arrow. Put a name in quotes when it holds an
arrow, a colon or a comma: `"Receipts - email"`.

### Cloud architecture

![Order processing on AWS: users reach CloudFront, which serves static pages from S3 and sends API calls to a load balancer in the account's virtual network, in front of two services, a cache and a database](screenshots/draw-cloud.png)

A product's usual name finds its logo: S3, Postgres, Blob Storage, Pub/Sub. For
a box named after what it does, say the product:
`Orders [icon: aws-lambda]`. The names start with `aws-`, `azure-`, `gcp-`,
`oci-`, `k8s-`, `cisco-` or `net-`. A plain Load Balancer, Database, Cache or
Queue takes the mark of the cloud the rest of the diagram is of.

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

### Entity relationship

![Orders and customers as tables with their keys, joined by the columns that relate them](screenshots/draw-er.png)

A table is a name and its columns in braces, each a name, a type and `pk` or
`fk`. Join tables by column: `>` is many to one, `<` one to many, `-` one to
one and `<>` many to many. The lines carry no words.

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

### UML class

![Classes for bank accounts: an abstract Account with its attributes and operations, a Savings account that inherits it, and the customers, ledgers and transactions around it](screenshots/draw-uml.png)

This is Mermaid's class diagram, so one you have already can be pasted in. The
first line is `classDiagram`.

| Write | To draw |
|---|---|
| `-UUID accountId` or `-accountId: UUID` | An attribute |
| `+close(reason: Text) void` | An operation. `$` after the brackets makes it static, `*` abstract |
| `<<interface>>`, `<<abstract>>`, `<<enumeration>>` | The kind of class, on a line inside its braces |
| `Account <\|-- Savings` | Savings inherits Account |
| `Owner <\|.. Customer` | Customer realizes the interface Owner |
| `A *-- B`, `A o-- B` | A is made of B; A has B |
| `A --> B`, `A -- B`, `A ..> B` | A knows B; an association; A uses B |
| `A "1" *-- "0..*" B : holds` | How many at each end, and a name |

Namespaces, notes and generics are not read, and the line that has one is
named.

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

### Sequence

![Paying for an order, as numbered messages between the shopper, the web app, the orders API, payments and the warehouse, with a loop of tries and what happens when the card is accepted or declined](screenshots/draw-sequence.png)

`>` is a message and `-->` a reply. The columns stand in the order you first
name them, or as `order` lists them.

| Write | To draw |
|---|---|
| `autoNumber on` | Numbers on the messages |
| `activate Server`, `deactivate Server` | The bar that shows it is working |
| `loop [label: until done] {` to `}` | A part that repeats |
| `alt [label: found] {`, `} else [label: missing] {`, `}` | A choice |
| `opt [label: asked for] {` to `}` | A part that may not happen |
| `par [label: one] {`, `} and [label: two] {`, `}` | Parts side by side |

This is not Mermaid's `sequenceDiagram`. A Mermaid one comes in through
`terrane draw` or `terrane adopt`.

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

### Process

![Order to cash in four lanes, customer, sales, warehouse and finance, with a decision on whether the order is in stock](screenshots/draw-process.png)

Each frame is a lane, for who does the work. Say what each thing is:
`[type: event]` for the start and each end, `[type: activity]` for a task and
`[type: gateway]` for a decision. Leave `direction` out.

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

### Flow chart

![Checking an application, top to bottom, with decisions on whether it is complete, over the limit and approved](screenshots/draw-flow.png)

Give the ends `[shape: oval]` and each decision `[shape: diamond]`. The other
shapes are rectangle, hexagon, cylinder, document, cloud and person; the colors
are red, orange, yellow, green, blue, purple and gray.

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

## Ask an assistant

With [Terrane connected to an assistant](../plugins/terrane/README.md), say
what you want: "Draw an AWS architecture for a three-tier web app." It writes
text of the kind above and gives you the picture and a link that opens it on
this canvas. Ask for changes, or make them yourself; a canvas you have open
follows along.

A diagram made this way is a draft. Press **Keep in the estate** to save it with
the others. What the assistant drew from a description is only drawing, and the foot of
the picture says so.

## Take it somewhere else

| To get | Do this |
|---|---|
| A PNG | **Export**, **Picture** |
| A slide whose shapes can be moved | `terrane pack my-diagram --editable --out slides.pptx` |
| A draw.io file of every diagram | `terrane export drawio` |
| An SVG | `terrane render --view my-diagram --format svg` |

`my-diagram` is the diagram's id: the name of its file in `30_VIEWS/`, without
`.yaml`.

## If something is not right

| What you see | Why |
|---|---|
| A box has no logo | The name is not one the logos go by. Add `[icon: ...]`, or place it from **Add** |
| Every logo is gone | One box was given a shape. In a cloud architecture leave `shape` out |
| "This line cannot be read as a class diagram" | The text has something Mermaid allows and Terrane does not read, such as a note |
| `terrane validate` refuses the file | A colleague is on an older release. Everyone who reads the model needs the same one |

The keys a diagram's file holds are in
[AAC-17](../00_METHOD/AAC-17_DRAWING_FROM_PYTHON.md).
