---
name: measurement-contradiction-fable
description: Takes two or more systems reporting different numbers for the same underlying thing and works out whether the gap is noise, a named measurement cause, or a real disagreement worth escalating, before either number gets used to justify a budget move. Use when the ad platform, analytics, and CRM disagree on conversions, leads, or revenue for the same period and someone is about to trust whichever number is more convenient. Boundary against its two narrower siblings: a gap that traces specifically to the same conversion being counted twice belongs to duplicate-conversion-investigation-fable, and a gap that traces specifically to two systems reading different attribution windows belongs to attribution-window-contradiction-fable; this loop runs first, decides which of those two (if either) the gap looks like, and hands off by name.
---

# Measurement Contradiction Loop

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

Two systems disagreeing about the same number is not automatically a
finding. It is ordinary in measurement, and treating every disagreement as
proof one system is broken produces as much bad decision-making as ignoring
real ones does. This loop's job is triage: decide whether a gap is small
enough to be noise, whether it matches a named and well-understood cause,
or whether it is a genuine contradiction that has to be escalated before
anyone spends against either number.

## Use this skill when

- Two or more systems (ad platform, analytics, CRM, a backend database)
  report different totals for what should be the same conversions, leads,
  or revenue over the same period.
- A budget or bidding decision is about to be made using whichever of the
  two numbers looks more favorable, without anyone having checked why they
  differ.
- The gap has appeared before and nobody has written down whether it was
  ever explained, so the same question keeps getting re-asked from scratch.
- The two systems in question use different windows, different keys, or
  different counting rules, and nobody has confirmed which.

## Required input

- Both systems' totals for the same named metric, over the same stated
  period, pulled on the same day.
- Each system's counting definition for that metric: what counts as a
  conversion, what window it uses, whether it deduplicates and on what key.
- Whether either system's export or dashboard has changed recently (a new
  conversion action, a new attribution setting, a new integration).
- The volume behind each number, not just the totals, so the comparison can
  be checked against `signal.volume_floor` before any gap is called
  material.
- Without both systems' counting definitions, the loop cannot tell a
  measurement-cause gap from a real contradiction and returns `needs_data`
  naming the definitions as the missing input.

## The loop

**Input.** Both totals, both counting definitions, and the volume behind
each number, all for the same stated period.

**Work.**
1. Confirm both totals cover the identical period, pulled the same day, and
   restate the period as dates rather than as "last week" for both.
2. Compute the relative gap as `abs(A-B) / max(A,B)` between the two totals
   and check it against `signal.material_gap` before doing anything else with
   it.
3. Check the volume behind the smaller of the two totals against
   `signal.volume_floor`; a gap on volume below the floor is reported as
   `needs_data` rather than escalated, however large the percentage looks.
4. Where the gap clears both thresholds, check each system's counting
   definition for the two most common named causes: the same conversion
   counted by more than one system or path (route to
   `duplicate-conversion-investigation-fable`), or the two systems reading
   different attribution windows for the same event (route to
   `attribution-window-contradiction-fable`).
5. Where neither named cause matches on inspection, check for a third
   ordinary explanation: a recent tracking change, a new conversion action,
   or a currency or timezone mismatch between the two exports.
6. Where none of the above explains the gap, treat it as a genuine
   contradiction and check whether either system shows a change history
   entry inside the compared period that would explain a step change.
7. State which of the four outcomes applies (noise, named measurement
   cause with a named child loop, ordinary explanation, or unexplained
   contradiction) and what evidence rules out the other three.

**Review criteria.** The relative gap has been computed and checked against
both `signal.material_gap` and `signal.volume_floor` before any causal claim
is made, and if a named cause is claimed, the specific mechanism (duplicate
counting, window mismatch, or a stated third cause) is named with the
evidence that supports it.

**Verification pass.** Recompute the relative gap independently from the raw
totals rather than trusting a percentage already stated by either system,
and confirm the period dates genuinely match on both sides; a one-day
offset between the two pulls is a common, and quiet, cause of an apparent
gap.

**Stop condition.** The gap is classified into one of the four outcomes with
its supporting evidence named, and where a named child loop is the fit, it
has been handed off explicitly - or `loop.max_passes` is reached with the
gap still unexplained, in which case the loop stops at `needs_data` naming
the specific comparison (a third data source, a longer window) that would
resolve it.

## Decision rules

- Relative gap under `signal.material_gap`: `action`. The move is treating
  the two numbers as consistent and using either, with a note in the output
  naming the exact gap and the threshold it stayed under.
- Volume behind the smaller total under `signal.volume_floor`, whatever the
  percentage: `needs_data`, naming how many more days or how much more
  volume would be needed to read the gap safely.
- Gap clears both thresholds and matches the duplicate-counting shape (the
  same key, transaction, or event id present on both systems' records):
  `action`. The move is running `duplicate-conversion-investigation-fable`
  by name on the flagged records, not re-deriving its checks here.
- Gap clears both thresholds and matches the attribution-window shape
  (systems configured with different click or view windows for the same
  event type): `action`. The move is running
  `attribution-window-contradiction-fable` by name.
- Gap clears both thresholds, no named cause fits, and no change history
  entry explains it: `approval`. A genuine, unexplained measurement
  contradiction affects which number future spend decisions get built on,
  and deciding which system to trust going forward is a call for a person,
  not a default this loop picks on its own.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which of the four outcomes, and its evidence, ended this
  pass.
- `what_this_could_not_see`: any third system that could arbitrate but was
  not supplied.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| System A | System B | Relative gap (abs(A-B)/max(A,B)) | Material | Volume floor cleared | Reads as | Evidence label | Confidence |
|---|---|---|---|---|---|---|---|
| total, period | total, period | percent | yes/no vs `signal.material_gap` | yes/no vs `signal.volume_floor` | noise / duplicate / window / ordinary / contradiction | export / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** For the same stated week, the ad platform reports 210
conversions and the CRM reports 178 for the same campaign, a relative gap
of about 15.2%, just over `signal.material_gap`. Volume on the smaller side
clears `signal.volume_floor`. Neither counting definition has been pulled
yet. Verdict: `needs_data`, naming both systems' counting definitions
(dedup key, attribution window) as the missing input needed to check the two
named causes.

**Pass 2.** Both definitions arrive. The ad platform uses a 7-day click
window and does not deduplicate against the CRM's own transaction id; the
CRM records the same transaction id present on 31 of the platform's
conversions a second time, once from a direct-load import and once from the
ad platform's own webhook. That is the duplicate-counting shape, not a
window mismatch: the ids match, the events are the same 31 transactions.
Verdict: `action`. The move: run
`duplicate-conversion-investigation-fable` on the 31 flagged transaction
ids to confirm and fix the double count, rather than treating the CRM's
lower number as simply more trustworthy without checking why.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A total pulled from a system that returned zero or a suspiciously round
  number is checked against `empty-versus-failed-read-fable` before being
  compared at all.
- A gap explained without both counting definitions in hand is marked as an
  assumption, never stated as a confirmed cause.
- This loop compares numbers already pulled. It changes no tracking
  configuration, no conversion action, and no bid, and sends nothing
  outside the conversation.
