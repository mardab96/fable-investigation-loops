# 12 Investigation Loops for Performance Marketers

Full guide: [12 Investigation Loops for Performance Marketers](https://adlume.co/blog/fable-investigation-loops/) on the AdLume blog.

Written for Claude Fable 5.1. Every loop ends in a verdict.

A pack of 12 Claude Skills, none of which are checklists. Each one takes a
symptom (an agent that stopped talking, two systems that disagree, a metric
that suddenly looks worse, a lead source that quietly went bad) and runs it
through a loop with a real stop condition instead of a single pass that
stops wherever the writer got tired.

## What a loop is, and what it is not

A loop names five parts before it names a single step: what it reads, the
work it repeats, the bar that work has to clear, how it checks its own
answer, and the exact condition that ends it. A skill missing any of those
five is an audit wearing a loop's section headers, and the test for the
difference is simple: run it once, top to bottom, with no repeat and no
stop condition. If that one pass is indistinguishable from the finished
skill, it was never a loop.

Bad form:

```text
Find wasted spend.
```

Good form:

```text
Keep reviewing search terms until every term above the spend threshold is
classified as keep / negative / investigate / opportunity, with evidence
and missing data shown.
```

The difference is not politeness. The good version states what "done"
means, which is the only thing that lets a second pass check its own work
against the first.

## The 12 loops

| # | Folder | Starts from | Ends in |
|---|---|---|---|
| 1 | `agent-blocked-investigation-fable` | An agent stopped mid-task with a short refusal or silence | `action` / `needs_data` / `approval` |
| 2 | `safety-versus-capability-split-fable` | A refusal reads as either a policy block or a genuine capability gap, and the two-way tie is not yet resolved | `action` / `needs_data` / `approval` |
| 3 | `empty-versus-failed-read-fable` | A query, export, or tool call came back blank and might be an absence or a failed read | `action` / `needs_data` / `approval` |
| 4 | `measurement-contradiction-fable` | Two systems report different totals for the same underlying metric | `action` / `needs_data` / `approval` |
| 5 | `duplicate-conversion-investigation-fable` | The same transaction, order, or event id looks recorded more than once | `action` / `needs_data` / `approval` |
| 6 | `attribution-window-contradiction-fable` | A gap between two systems might just be different attribution windows | `action` / `needs_data` / `approval` |
| 7 | `performance-drop-investigation-fable` | A metric looks like it suddenly got worse | `action` / `needs_data` / `approval` |
| 8 | `spend-without-result-fable` | A segment has real spend and a zero in the conversion column | `action` / `needs_data` / `approval` |
| 9 | `lead-quality-collapse-fable` | A source's disqualification rate jumped while cost per lead looks fine | `action` / `needs_data` / `approval` |
| 10 | `change-log-correlation-fable` | A confirmed anomaly sits near a logged change and the two are being linked by proximity | `action` / `needs_data` / `approval` |
| 11 | `minimal-reversible-move-fable` | A cause is confirmed and a fix is about to be proposed at the wrong scale | `action` / `needs_data` / `approval` |
| 12 | `verdict-and-stop-condition-fable` | A loop has finished and its output still needs to be checked against the pack's own contract before it is shared | `action` / `needs_data` / `approval` |

Four families, in the order above: an agent that will not say what happened
(1 to 3), sources of measurement that disagree with each other (4 to 6), a
result that suddenly looks worse (7 to 10), and turning a confirmed finding
into a verdict and a move (11 to 12).

## The three verdicts

Every loop in this pack ends in exactly one of three words, defined once in
`references/verdicts.md` and cited, never restated, by every skill:

- `action` - a cause, evidence for it, and a minimal reversible move to
  make.
- `needs_data` - the cause cannot be named without a specific missing
  input, named by source: which export, from which panel, over which
  period.
- `approval` - the cause is known, but the move crosses a line this pack
  does not cross on its own: money, customer data, publication, or anything
  not cleanly reversible.

Every output also carries `stop_condition` (what ended the loop) and
`what_this_could_not_see` (what the loop had no way to observe), because a
finding that hides its own edges is worse than one that states them.

## A second, separate rule this pack enforces just as hard

An empty list from a system is not proof that something does not exist: a blank result and
a broken read look identical on a screen. `empty-versus-failed-read-fable`
exists so no other loop in this pack turns a failed read into "you don't
have X", and every skill here that reads a system defers to that check
before stating an absence.

## How to install

```bash
git clone https://github.com/mardab96/fable-investigation-loops.git
mkdir -p ~/.claude/skills
cp -r fable-investigation-loops/*-fable \
      fable-investigation-loops/references \
      fable-investigation-loops/scripts \
      fable-investigation-loops/examples \
      fable-investigation-loops/AGENTS.md \
      ~/.claude/skills/
```

The glob `*-fable` (no trailing slash) matches all 12 skill folders without
collapsing their `SKILL.md` files into one, which a trailing `*/` does on
macOS. Copying `references/` and `scripts/` alongside the skill folders
matters as much as the skills themselves: every threshold a skill cites
lives in `references/thresholds.md`, and without it the citations do not
resolve. `scripts/` holds the two deterministic helpers two of the loops
call and the self-test that checks them. `AGENTS.md` holds how the 12 loops
hand off to each other, which is what turns 12 prompts into one system.

Start a new Claude Code session afterward. Skills activate on their own
when the conversation matches their description.

Any other client that reads `SKILL.md` files works the same way: point it
at the cloned folder, keeping `references/` and `scripts/` as siblings of
the skill folders.

## How thresholds work

Every number in this pack lives in exactly one place: `references/
thresholds.md`. Skills cite it by key rather than restating the value, so a
threshold cannot drift between two skills that both depend on it. Each
entry is tagged `[heuristic]` (a practitioner starting point, recalibrate
against the account's own history and say what was moved and why) or
`[platform guidance]` (stated by a platform in its own documentation). This
pack's seven thresholds are all `[heuristic]`, stated as such rather than
dressed up as more certain than they are.

## What is written about the model, and what is not

This pack is written for Claude Fable 5.1 (Anthropic, released 2026-09-01,
available as `claude-fable-5-1` on the Claude API, Amazon Bedrock, Google
Cloud, and Microsoft Foundry), with a 1 million token context window, a
128,000 token maximum output, adaptive thinking enabled by default at
`high` effort, and a June 2026 knowledge cutoff. Input and output pricing is
unchanged from Fable 5 at $10 per million input tokens and $50 per million
output tokens; cached read pricing moved to $0.25 per million, a 75% drop
from $1. Sources: `platform.claude.com/docs/en/models/fable-5-1/overview`
and `aws.amazon.com/about-aws/whats-new/2026/09/claude-fable-5-1-aws/`.

No benchmark number appears anywhere in this pack. This pack has no
independent measurement of Fable 5.1's performance, so it makes no claim
about how many times better, faster, or more accurate anything is. What it
does rely on is a stated, published capability: better judgment on
ambiguous work and fewer confident errors than Fable 5, which is exactly
what a pack built entirely around evidence-checked verdicts and named blind
spots needs from the model running it.

## What these skills will not do

- They will not log into an account, publish anything, pause a campaign, or
  move a budget. Every `action` verdict names a move; a person runs it.
- They will not turn a blank result into a stated absence without running
  `empty-versus-failed-read-fable` first.
- They will not name a cause on one artifact alone. `evidence.min_artifacts`
  caps a single-source finding at `needs_data`, whatever it looks like.
- They will not describe the internal architecture, file paths, prompts, or
  flags of any specific product. They describe classes of problem that show
  up across agentic and marketing systems generally, not any one system's
  internals.

## Running the gates yourself

```bash
python3 scripts/validate-skills.py   # structure, sections, loop parts, verdict enum
python3 scripts/selftest.py          # helper scripts and worked examples agree
```

`validate-skills.py` fails the pack if a `SKILL.md` is missing a required
section, has its seven sections out of order, does not name all five loop
parts inside `## The loop`, does not mention all three verdicts, or
introduces a fourth verdict word anywhere. `selftest.py` recomputes the two
helper scripts' arithmetic by an independent route and asserts they agree,
and asserts the pack's worked examples match what the scripts actually
print.

## Licence

MIT. Use them, change them, ship them inside your own process.
