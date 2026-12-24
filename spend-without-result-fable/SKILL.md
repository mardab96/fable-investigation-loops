---
name: spend-without-result-fable
description: Takes a segment (a campaign, an audience, a placement, a search term) that has spent money with zero primary conversions, and works out whether that is expected variance, a tracking gap, or a genuine waste candidate worth cutting. Use when a segment shows real spend and a zero in the conversion column and the instinct is to pause it immediately. Boundary against its nearest sibling: a segment whose rate got worse rather than staying at zero belongs to performance-drop-investigation-fable; this loop is specifically for the zero-conversion case, where the question is whether the segment ever had a chance rather than whether its rate declined.
---

# Spend Without Result Loop

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

A zero in the conversion column next to real spend gets treated as
self-evidently wasteful more often than the evidence supports. Some zeros
are genuine waste. Some are a conversion window that has not closed yet.
Some are a tracking gap that would show a real conversion if it were
counted correctly. Cutting all three the same way either kills something
that was about to convert or leaves a genuine leak running because it got
lumped in with a tracking problem and excused.

## Use this skill when

- A segment shows spend at or above a multiple of target cost per
  acquisition with zero primary conversions recorded, and a pause is being
  considered.
- The zero has not yet been checked against whether its own conversion
  window has actually closed.
- More than one segment shows the same shape and a single across-the-board
  rule ("pause anything with zero conversions") is being proposed instead of
  checking each one.
- Tracking has changed recently and a zero might be a measurement gap rather
  than a real absence of conversions.

## Required input

- Spend, clicks, and primary conversions for the segment, over a stated
  window, plus the account's target cost per acquisition for the same
  conversion action.
- Confirmation of whether the attribution window for the period has closed,
  per `drop.window_rule`.
- The account's own baseline conversion rate for a comparable segment, to
  estimate how many conversions this segment's click volume would be
  expected to produce.
- Any tracking change with a date, if one exists, that could plausibly
  affect this segment's conversion counting.
- Without the account's baseline conversion rate, the loop cannot compute
  an expected-conversions check and returns `needs_data` naming that rate as
  the missing input.

## The loop

**Input.** Spend, clicks, and conversions for the segment over the stated
window, the account's target CPA, and its baseline conversion rate.

**Work.**
1. Check the segment's spend against `spend.no_result_floor` before
   treating the zero as noteworthy at all; below the floor, a zero is
   ordinary and this loop stops here for that segment.
2. Confirm the window has fully closed per `drop.window_rule`; a zero
   inside a window still open for attribution is an incomplete count, not a
   confirmed absence, and is reported as such rather than as waste.
3. Where the segment cleared step 1 and the window is closed, run
   `empty-versus-failed-read-fable` on the conversion count itself before
   trusting that it is genuinely zero rather than a failed read.
4. Compute an expected-conversions estimate: the segment's clicks
   multiplied by the account's own baseline conversion rate for a
   comparable segment. This gives a number to compare the actual zero
   against, rather than judging the zero in isolation.
5. Check for a tracking change with a date inside the window that could
   plausibly suppress this segment's conversion counting specifically,
   separate from the account-wide check `change-log-correlation-fable`
   would run.
6. Where the expected-conversions estimate is meaningfully above zero and no
   tracking change explains the gap, classify the segment as a waste
   candidate; where the estimate itself is near zero, classify it as
   expected variance rather than waste.
7. State the classification with the expected-conversions number and the
   window status named alongside it.

**Review criteria.** Spend has cleared `spend.no_result_floor`, the window
status has been checked against `drop.window_rule`, the zero has cleared
`empty-versus-failed-read-fable`, and an expected-conversions estimate has
been computed before any waste classification is made.

**Verification pass.** Recompute the expected-conversions estimate using a
narrower comparable segment (same campaign type and geo, rather than the
whole account) where one is available, and confirm it does not meaningfully
change the classification; a broad account-wide baseline can overstate what
a narrow, naturally low-converting segment should produce.

**Stop condition.** The segment is classified as ordinary, incomplete
(window open), tracking gap, or waste candidate, with the expected-
conversions number stated - or `loop.max_passes` is reached with the
tracking-change check still unresolved, in which case the loop stops at
`needs_data` naming the change log entry that needs confirming.

## Decision rules

- Spend under `spend.no_result_floor`: `action`. The move is leaving the
  segment running and reporting the zero as ordinary, not a finding.
- Window still open per `drop.window_rule`: `action`. The move is waiting
  for the window to close and re-checking on a stated date, not pausing on
  an incomplete count.
- Zero fails `empty-versus-failed-read-fable`'s check (a likely failed read
  rather than a confirmed absence): `needs_data`, naming the specific
  tracking fix or re-pull needed before the segment can be judged at all.
- Spend clears the floor, window is closed, the zero is confirmed genuine,
  and the expected-conversions estimate is meaningfully above zero with no
  tracking change explaining the gap: `action`. The move is pausing the
  segment, a same-day, reversible spend change that clears
  `move.reversibility_rule`.
- Same conditions, but the segment represents a committed placement,
  contract, or sponsorship spend that cannot be paused same-day: `approval`,
  because the move no longer clears `move.reversibility_rule` even though
  the diagnosis is the same.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which check ended this pass.
- `what_this_could_not_see`: any comparable segment or tracking log this
  loop had no access to.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Segment | Spend | Target CPA multiple | Window closed | Expected conversions | Actual | Classification | Evidence label | Confidence |
|---|---|---|---|---|---|---|---|---|
| name | amount | x target | yes/no | estimate | 0 | ordinary / incomplete / tracking gap / waste | export / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** A single audience segment has spent $340 against a target CPA
of $95 (about 3.6x), with zero conversions recorded over the last 10 days,
inside a 7-day attribution window that has closed for the earliest 3 of
those days but not the most recent 4. The account's baseline conversion
rate for a comparable audience has not yet been supplied. Verdict:
`needs_data`, naming the baseline conversion rate as the missing input for
the expected-conversions estimate, and noting the most recent 4 days
remain provisional under `drop.window_rule` regardless.

**Pass 2.** The baseline conversion rate for a comparable audience arrives
at 2.1% of clicks. The segment's 210 clicks over the closed portion of the
window imply an expected count of roughly 4 to 5 conversions at that rate,
clearly above zero. No tracking change is logged inside the window, and the
zero was confirmed genuine via `empty-versus-failed-read-fable` against a
second reporting path. Verdict: `action`. The move: pause the segment for
the closed portion of the window pending the same check on the remaining
open days, reversible within the day and touching no external system,
clearing `move.reversibility_rule`.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A zero conversion count is never read as confirmed waste before
  `empty-versus-failed-read-fable` has ruled out a failed read.
- An expected-conversions estimate built on a broad or mismatched baseline
  is marked as an assumption, not stated as a precise expectation.
- This loop reads spend and conversion data. It pauses nothing on its own;
  every pause it recommends is a move for a person to execute and approve.
