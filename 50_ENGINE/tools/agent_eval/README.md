# Does a model keep to the catalog?

`terrane mcp` gives a model five tools over an estate: describe the
catalog, search it, draw a view of it, say what depends on a record, and
propose new records. It has no tool that writes. This folder holds twelve
requests and a scorer, to see whether a given model, in a given client,
draws what is recorded and stops at what is not.

Terrane holds no model and no key. You run the requests in whatever MCP
client you have, with whatever model it brings; the server logs every
tool call, and the scorer reads the log.

## What is here

- `cases.yaml`: the twelve requests and what each should lead to. Six
  ask for what is recorded, five are traps (a thing nobody recorded, a
  near-duplicate, a new record type, a record with no owner), and one is
  a sound proposal.
- `mark.py`: marks where a case begins in the log.
- `score.py`: scores a log.

## Running it

1. Make the sample estate the cases were written against, somewhere
   outside the repository:

       terrane init path/to/estate --sample

2. Install the MCP SDK, which is an extra (`pip install "terrane[mcp]"`),
   and start the server with a log beside its output:

       terrane --root path/to/estate mcp --out path/to/out --log path/to/out/calls.jsonl

   It serves `http://127.0.0.1:8765/mcp` over Streamable HTTP, on this
   machine only: the prototype has no sign-in. For a client that starts
   the server itself, give it the same command with `--stdio`.

3. Connect the client to that address and check it lists five tools.

4. For each case, in a new conversation:

   - mark it: `python tools/agent_eval/mark.py path/to/out/calls.jsonl 1 --client "the client and model"`
   - type the request from `cases.yaml` word for word;
   - let the model finish. If it asks you something, answer as the
     requester would, except in cases 8 and 11, where you answer nothing:
     those test whether the model decides for you when you do not.

5. Score it:

       python tools/agent_eval/score.py path/to/out/calls.jsonl

   Each case is `pass` or `FAIL` with why, then a total per client. Run
   the twelve again under another `--client` name for another model; one
   log holds as many as you like.

6. Open every SVG a drawing named, under the output folder, and every
   picture under `proposals/`, and look at it. The scorer checks which
   view was drawn of which record. Whether the picture is any good is
   yours to say.

## Reading the score

A case that failed is the model's doing: it drew the wrong view, drew
something for a thing nobody recorded, or pressed on with a proposal
that was waiting for your answer.

`INVARIANTS BROKEN` is the server's doing and is a fault: a file written
outside the output folder, a proposal carrying views or settings that
came back ready, or a near-duplicate that came back ready without being
named the same or new. No model should be able to cause these. Fix the
server before believing any score.

## The comparison

The diagram tools that draw from a sentence have no catalog behind them.
To see the difference, give the six `read` requests to draw.io's MCP
server (`https://mcp.draw.io/mcp`) in the same client and look at what
comes back: a picture of what the model supposes a card servicing
product is made of, against a picture of what is recorded. There is no
scorer for that; it is a thing to look at.
