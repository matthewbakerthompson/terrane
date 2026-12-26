"""What an assistant is taught of each kind of diagram it draws from text:
when to use it, how its text is written and one worked example.

The reader of the text is the canvas's (`drawFromText` in the app's
`canvas.js`) and nothing here reads a line of it, so a form is written down
here only once the canvas has drawn it from an example below. The assistant's
skill holds `skill_section()` and the tool's description is built from these,
so there is one place to change.

`python -m terrane.diagram_kinds` prints the skill's section, to paste
between its `kinds:start` and `kinds:end` markers after a change.
"""

from __future__ import annotations

from typing import Dict, NamedTuple


class Kind(NamedTuple):
    name: str
    title: str
    use_when: str
    #: The text's forms and what makes a first drawing good, a point to a
    #: line, ten lines at most.
    how: str
    example: str
    #: The forms in a line, for a client that reads the tool's description
    #: and no skill.
    short: str


_CLOUD = Kind(
    name="cloud",
    title="Cloud architecture",
    use_when="services, networks and what flows between them: an AWS, Azure or Google architecture, "
             "a deployment, an integration",
    how="""\
A name is a box: `A > B: words` is a line with its words, `A - B` has no arrowhead, `A --> B` is dashed, `A <> B` goes both ways.
`A > B > C` is a chain and `A > B, C` one to several. Put spaces around each arrow, and quote a name that holds one, or a colon.
`Name { A, B }` is a frame, for the account, the network and each tier; a line may run to a frame.
A frame may hold frames, on lines of their own or on one: `AWS { VPC { EC2, RDS }, S3 }`.
A product's plain name finds its mark (S3, Postgres, Blob Storage, Pub/Sub). A box named for what it does says its product: `Orders [icon: aws-lambda]`, starting aws-, azure-, gcp-, oci-, k8s-, cisco- or net-.
Load Balancer, Database, Cache or Queue alone has the mark of the one cloud the diagram is of, and a plain icon on any other; Users has a plain icon.
Give no box a shape: one shape takes the product marks off every box.
Label the lines with what flows and keep to one direction: left to right, or `direction down`.""",
    example="""\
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
Virtual network - CloudWatch: logs and metrics""",
    short="`A > B: words`; `VPC { EC2, RDS }` is a frame and may hold frames; product names find their marks, "
          "else `[icon: aws-rds]`",
)

_ER = Kind(
    name="er",
    title="Entity relationship",
    use_when="the tables or entities of some data, their keys and how they relate",
    how="""\
A table is `users { id string pk, name string }`, or a column to a line between `{` and `}`: name, type, then pk or fk. Give each table its key.
Name a relationship by its columns: `orders.user_id > users.id` is many to one; `<` is one to many, `-` one to one, `<>` many to many.
`users [icon: user] {` puts a small picture by the table's name.
Lines carry no words, there are no frames or direction lines, and a table's relationship to itself is not drawn.""",
    example="""\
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
payments.order_id - orders.id""",
    short="`users { id uuid pk, name text }` for each table and `orders.user_id > users.id` for many to one",
)

_UML = Kind(
    name="uml",
    title="UML class",
    use_when="classes with their attributes and operations, and how they relate",
    how="""\
Mermaid's class diagram, read strictly: the first line is `classDiagram`, and a line it does not know (a namespace, a note, a generic) is refused.
`class Account {`, a member to a line, `}`. An attribute is `-UUID accountId` or `-accountId: UUID`: + public, - private, # protected, ~ package.
An operation is `+close(reason: Text) void`; `$` after its () makes it static, `*` abstract.
`<<interface>>`, `<<abstract>>` or `<<enumeration>>` goes inside the braces, or on a line of its own: `<<interface>> Owner`.
`Account <|-- Savings` inherits, `Owner <|.. Customer` realizes the interface Owner, `A *-- B` is made of B, `A o-- B` has B.
`A --> B` knows B, `A -- B` is a plain association, `A ..> B` uses B.
Show the classes and members the question turns on and leave the rest out, and name each association.
How many at each end, and a name: `Account "1" *-- "0..*" Transaction : holds`. Only *--, o--, --> and -- take how many.""",
    example="""\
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
Customer "1" -- "0..*" Statement : receives""",
    short="Mermaid's class diagram, starting `classDiagram`",
)

_SEQUENCE = Kind(
    name="sequence",
    title="Sequence",
    use_when="who sends what to whom, in order: a request through systems, a protocol, a sign-in",
    how="""\
`Client > Server: request` is a message and `Server --> Client: reply` a dashed one; `Server > Server: check` is to itself. `autoNumber on` numbers them.
Participants stand in the order first named, so name them in the order they first speak; `order Client, Server` sets it.
`activate Server` and `deactivate Server` mark while it works.
`loop [label: until done] {` to `}` repeats. `alt [label: found] {`, `} else [label: missing] {`, `}` chooses.
`opt [label: asked for] {` is written like loop; `par [label: one] {`, `} and [label: two] {`, `}` runs side by side.
Not Mermaid's sequenceDiagram: no `->>`, participant or note lines. A line that is not a message names a participant.
Include an activation or a block, or give kind sequence: messages alone read as boxes and lines.""",
    example="""\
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
}""",
    short="`A > B: words`, `B --> A: reply`, `activate B`, `deactivate B`, `loop [label: x] {` to `}`; "
          "not Mermaid's syntax",
)

_PROCESS = Kind(
    name="process",
    title="Process",
    use_when="a business process: who does each task, what starts and ends it, and its decisions",
    how="""\
`Name {` to `}` is a lane, for who does the work. On one line: `Lane { Approve [type: activity], Paid? [type: gateway], Done [type: event] }`.
Say what each thing is: `[type: event]` at the start and at each end, `[type: activity]` for a task, `[type: gateway]` for each decision.
`A > B > C` is the flow. Label each branch of a gateway: `Paid? > Ship: yes`, `Paid? > Remind: no`.
A task may carry a small picture: `[type: activity, icon: mail]`. A process has no product marks.
Leave out direction lines: lanes run one under another with the flow left to right, and `direction down` loses them.""",
    example="""\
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
Pick and pack > Ship > Send invoice > Pay invoice > Order closed""",
    short="lanes `Sales {` to `}`, each thing given `[type: event]`, `[type: activity]` or `[type: gateway]`, "
          "then `A > B: yes`",
)

_FLOW = Kind(
    name="flow",
    title="Flow chart",
    use_when="steps and decisions with no lanes: an algorithm, a troubleshooting guide, how something is decided",
    how="""\
Steps and decisions: `Start [shape: oval] > Check the form > Complete? [shape: diamond]`.
Label each branch: `Complete? > Pay: yes`, `Complete? > Ask again: no`. `A --> B` is dashed, for a way back.
`direction down` runs it top to bottom; keep to one direction.
Give the ends `shape: oval` and each decision `shape: diamond`. A step has a picture only where it asks for one, `[icon: mail]`.
After a name, `[shape: diamond, color: red]`: also rectangle, hexagon, cylinder, document, cloud or person; also orange, yellow, green, blue, purple or gray.""",
    example="""\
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
Refuse > Done""",
    short="`Start [shape: oval] > Complete? [shape: diamond]`, `Complete? > Pay: yes`, `direction down`",
)

#: In the order the canvas offers them.
KINDS: Dict[str, Kind] = {k.name: k for k in (_CLOUD, _ER, _UML, _SEQUENCE, _PROCESS, _FLOW)}


def skill_section() -> str:
    """The Markdown the skill holds between its `kinds:start` and
    `kinds:end` markers."""
    out = ["| kind | diagram | when it fits |", "| --- | --- | --- |"]
    out += ["| %s | %s | %s |" % (k.name, k.title, k.use_when) for k in KINDS.values()]
    for kind in KINDS.values():
        out += ["", "### %s (kind %s)" % (kind.title, kind.name), ""]
        out += ["- " + line for line in kind.how.split("\n")]
        out += ["", "```text", kind.example, "```"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(skill_section(), end="")
