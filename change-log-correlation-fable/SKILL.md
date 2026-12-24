---
name: change-log-correlation-fable
description: Takes a confirmed anomaly and a change log covering the same account, and works out whether a logged change is genuinely the cause or merely nearby in time, using a timing rule rather than proximity alone. Use when a metric moved and a change (a budget edit, a bid strategy switch, a creative swap, a tracking update) happened somewhere near the same date, and the two are being linked without checking the timing precisely. Boundary against performance-drop-investigation-fable, which decides a move is a real anomaly worth explaining in the first place and calls this loop once that is confirmed; this loop never runs on an unconfirmed anomaly.
---

# Change Log Correlation Loop

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

A change and an anomaly sitting three days apart on a calendar feels like
causation and is frequently coincidence, especially in an account with
several changes logged most weeks. This loop's entire job is checking
whether the timing, mechanism, and magnitude of a logged change actually
fit the anomaly it is being blamed for, rather than accepting proximity as
proof.

## Use this skill when

- A metric has already been confirmed as a real anomaly (not normal
  variance, not an open-window artifact) and a change log entry sits near
  the same date.
- More than one change is logged in the relevant window and it is not
  obvious which one, if any, actually caused the move.
- A change is being blamed for an anomaly with no check on whether the
  mechanism of that specific change type could plausibly produce this
  specific metric's movement.
- A report needs to state a cause with enough confidence to recommend
  reverting the change, and "it happened around the same time" is not
  enough to justify that on its own.

## Required input

- The confirmed anomaly: which metric, which window, and its size, already
  established by `performance-drop-investigation-fable` or an equivalent
  check.
- The change log for the account covering a window wide enough to include
  the anomaly's start date plus several days before it.
- For each candidate change: its type (budget, bid strategy, creative,
  targeting, tracking, landing page), its exact timestamp, and what it
  actually altered.
- The account's own typical lag between a change of that type and a visible
  effect, where known (a bid strategy change often takes days to settle,
  a tracking change is usually immediate).
- Without exact timestamps for the candidate changes, the loop cannot check
  timing precisely and returns `needs_data` naming the change log's
  timestamp detail as the missing input.

## The loop

**Input.** The confirmed anomaly with its start date and size, and the
change log with exact timestamps for the relevant window.

**Work.**
1. List every logged change inside a window starting several days before
   the anomaly's start date through the anomaly's own start date; a change
   logged after the anomaly began cannot be its cause.
2. For each candidate, name its type and its known or typical lag before an
   effect would show, and check whether the anomaly's own start date falls
   inside that lag window rather than before it or long after it.
3. For each candidate that passes the timing check, assess whether its
   mechanism could plausibly produce the specific metric movement observed:
   a tracking change can plausibly move a conversion count but not a CPC, a
   bid strategy change can plausibly move CPC but not click-through rate
   directly.
4. Where more than one candidate passes both the timing and mechanism
   checks, check magnitude: does the size of the change (how much the
   budget moved, how different the new bid target is) roughly match the
   size of the anomaly, or is the change too small to plausibly produce a
   move this large.
5. Where a tracking or measurement change is among the candidates, check it
   first and exhaust it before crediting an auction, creative, or landing
   page change, per the fixed attribution order this loop shares with
   `performance-drop-investigation-fable`.
6. Where no candidate passes all three checks (timing, mechanism,
   magnitude), state that the anomaly remains unexplained by the logged
   changes rather than crediting the nearest one anyway.
7. State the surviving candidate, if one exists, with all three checks
   named, or state that none survived.

**Review criteria.** Every candidate change inside the window is checked
against all three tests (timing, mechanism, magnitude) before any one of
them is named as the cause; a change named as the cause on timing alone,
with mechanism or magnitude unchecked, fails review.

**Verification pass.** Re-run the timing check using the change's exact
timestamp rather than its logged date alone, since a change logged on the
same calendar date as the anomaly's start can still have happened hours
after the metric had already moved; confirm the direction of causation is
even possible before finalizing.

**Stop condition.** Exactly one candidate survives all three checks and is
named as the cause, or none do and the anomaly is reported unexplained by
the change log - or `loop.max_passes` is reached with more than one
candidate still surviving all three checks, in which case the loop stops at
`needs_data` naming the additional evidence (a segment breakdown, a
platform-side change confirmation) needed to separate them.

## Decision rules

- Exactly one candidate change survives timing, mechanism, and magnitude,
  and it is a same-day reversible setting: `action`. The move is reverting
  or adjusting that specific change and re-reading the metric afterward.
- Exactly one candidate survives all three checks and it is a tracking or
  measurement change: `action`. Tracking causes are checked and, where
  confirmed, corrected first, ahead of any auction or creative
  explanation, per the shared fixed attribution order.
- No candidate change survives all three checks: `needs_data`, naming the
  segment breakdown or platform-side detail (an auction insights report, a
  device or geo split) that has not yet been checked as a non-change-log
  cause.
- More than one candidate survives all three checks: `needs_data`, naming
  the specific additional check that would separate them, since crediting
  either one without that check is a guess dressed as a finding.
- The surviving candidate's fix would touch committed spend, a published
  asset, or a customer-facing setting: `approval`, even where the cause is
  confidently named, because the correction itself crosses
  `move.reversibility_rule`'s line.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which check outcome ended this pass.
- `what_this_could_not_see`: any change made outside the account's own
  logged history (a platform-side auction shift, a competitor move) this
  loop cannot see at all.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Candidate change | Timestamp | Timing check | Mechanism check | Magnitude check | Survives all three | Evidence label | Confidence |
|---|---|---|---|---|---|---|---|
| type | date/time | pass/fail | pass/fail | pass/fail | yes/no | export / log / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** A confirmed CPA anomaly (already established as significant by
`performance-drop-investigation-fable`) starts on a Wednesday. The change
log lists a bid strategy target adjustment on the Monday two days earlier
and a creative swap on the same Wednesday morning. Exact timestamps for
both changes have not yet been pulled, only their logged dates. Verdict:
`needs_data`, naming the exact timestamps for both candidates as the
missing input, since a same-day creative swap could have happened before or
after the metric moved and the date alone cannot say which.

**Pass 2.** Timestamps show the creative swap went live 40 minutes before
the CPA anomaly's own start, well inside a same-day mechanism window for a
creative change to affect click-through and downstream conversion rate; the
bid strategy adjustment from Monday is 2 days prior, inside its own
typical multi-day settling lag for that platform's bidding system.
Mechanism check: creative swaps plausibly move CPA through click-through
and conversion rate, which matches the anomaly's shape (CTR fell, CPA
rose); the bid target adjustment was small, a change of about 8%, too
small on magnitude to plausibly produce the roughly 60% CPA move observed
on its own. The bid strategy candidate fails magnitude; the creative swap
passes timing, mechanism, and magnitude. Verdict: `action`. The move:
revert to the prior creative as a same-day, reversible test against the
new one, clearing `move.reversibility_rule`.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A change log entry with no timestamp, or one that reads as possibly
  missing entries entirely, is checked against
  `empty-versus-failed-read-fable` before being treated as a complete
  record of what changed.
- A candidate named as the cause without all three checks passing is
  marked as an unverified hypothesis, never as a confirmed cause.
- This loop reads the anomaly and the change log. It reverts nothing and
  changes no setting on its own; the revert or adjustment it names is a
  recommendation for a person to run.
