---
name: performance-drop-investigation-fable
description: Takes a metric that looks like it suddenly got worse and works through baseline, volume, and a fixed attribution order until either a real, explained decline is named or the drop is shown to be inside normal variance. Use when a client or an owner asks "why did this get worse" for a spend, conversion, or cost metric and nobody has yet checked whether the move is bigger than ordinary day-to-day noise. Boundary against its two nearest siblings: a drop that turns out to trace to a specific logged change belongs to change-log-correlation-fable, called by this loop once a real anomaly is confirmed; a drop that resolves into "spend with no result at all" rather than a worsened rate belongs to spend-without-result-fable.
---

# Performance Drop Investigation

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

Most "the numbers dropped" conversations start from the assumption that
something broke, and a large share of them are actually normal variance on
a low-volume day. The reverse mistake, waving away a real decline as
"probably just noise", is exactly as expensive. This loop forces the
baseline and volume check before any cause gets hypothesized, then reads
causes in a fixed order so tracking and window artifacts get ruled out
before the account itself is blamed.

## Use this skill when

- A metric (CPA, conversion rate, ROAS, conversion volume) reads worse over
  the last few days or the last week, and the question on the table is
  "what happened" rather than "is this even different from normal".
- Nobody has yet computed how many standard deviations the current reading
  sits from its own recent baseline.
- A drop coincides with the current period still being open relative to its
  own attribution window, and nobody has checked that before calling it a
  decline.
- A client-facing explanation is needed and the honest answer might be
  "nothing has actually changed yet".

## Required input

- Daily values for the metric in question, covering at least the trailing
  28 days, split by the same weekday where possible.
- The exact anomaly window under discussion (yesterday, last 3 days, last
  7 days) and the baseline period it is being compared against.
- Spend, impressions, clicks, and conversions for the same days, so a
  ratio metric's volume can be checked before its rate is trusted.
- Any known change (tracking, budget, bid strategy, creative, landing page)
  with a date, if one exists.
- Without daily granularity for at least the baseline period, the loop
  cannot compute a standard deviation and returns `needs_data` naming the
  daily export as the missing input.

## The loop

**Input.** Daily values for the metric and its supporting volume figures,
covering the anomaly window and a same-weekday baseline.

**Work.**
1. State the anomaly window and the baseline window as dates, not as
   relative labels, and confirm both use the same weekday alignment per
   `drop.window_rule`.
2. Check whether the anomaly window is still open relative to its own
   attribution window as of today; if it is, treat any decline in it as
   provisional per `drop.window_rule` rather than final.
3. Compute the baseline mean and standard deviation from the trailing
   comparison period, and compute how many standard deviations the current
   reading sits from that mean.
4. Check the volume behind the metric against `signal.volume_floor` before
   trusting the standard-deviation read at all; a ratio metric on a
   handful of conversions is not readable at daily grain regardless of how
   large the deviation looks.
5. Where the move clears both the deviation check and the volume floor,
   read causes in this fixed order and stop at the first one with
   sufficient evidence: a logged tracking or measurement change first, then
   an auction-side move (CPC or CPM), then a click-through change, then a
   landing-page or conversion-rate change, then seasonality.
6. Where a logged change exists inside the window, check it against
   `change-log-correlation-fable`'s own timing rule before naming it as the
   cause, rather than assuming correlation because the dates happen to be
   close.
7. State the first sufficient cause found, or state that none of the five
   is sufficient and the move remains unexplained.

**Review criteria.** The deviation and volume checks are computed, not
eyeballed, and stated with their numbers; a cause is named only after
confirming no earlier item in the fixed order (tracking, then auction, then
click-through, then landing page, then seasonality) was itself sufficient.

**Verification pass.** Recompute the deviation using the same-weekday
baseline specifically, even where the first pass used a rolling baseline,
and confirm the two do not disagree about whether the move is inside normal
variance; a rolling baseline can call a Monday's number anomalous purely
because it is being compared against a mix of weekdays.

**Stop condition.** A first sufficient cause is named with its evidence, or
the move is confirmed inside normal variance and reported as such - or
`loop.max_passes` is reached with the move still unexplained after all five
causes were checked, in which case the loop stops at `needs_data` naming the
specific segment breakdown (device, geo, campaign) not yet checked.

## Decision rules

- Move within roughly 2 standard deviations of the same-weekday baseline,
  or resting on volume under `signal.volume_floor`: `action`. The move is
  reporting the reading as within normal variance and re-checking on a
  stated later date, not searching for a cause that a volume-checked move
  this small does not warrant.
- Move clears the deviation and volume checks, and the anomaly window is
  still open relative to its own attribution window per `drop.window_rule`:
  `action`. The move is waiting for the window to close, or stating the lag
  explicitly, before treating the decline as confirmed; nothing about
  bidding or budget changes on an open-window read.
- Move clears both checks, the window has closed, and a sufficient cause is
  named earlier in the fixed order than the account's own creative or
  landing page: `action` where the fix is a same-day reversible check (a
  tag test, a bid-strategy read), `approval` where the fix would touch
  spend commitments, published assets, or customer-facing pages.
- No cause in the fixed order is sufficient after all five are checked:
  `needs_data`, naming the segment breakdown (device, geo, campaign, search
  term) that has not yet been tried.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which check, in the fixed order, ended this pass.
- `what_this_could_not_see`: any segment or system this loop had no export
  for.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Metric | Observed | Baseline mean | Deviation | Volume floor cleared | Window closed | First sufficient cause | Evidence label | Confidence |
|---|---|---|---|---|---|---|---|---|
| name | value | mean | sd count | yes/no | yes/no | tracking / auction / click-through / landing page / seasonality / none | export / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** CPA on the most recent Tuesday reads $95 against a trailing
28-day mean of $61. Same-weekday (Tuesday) mean and standard deviation have
not yet been computed, and the day's conversion count has not been checked
against `signal.volume_floor`. Verdict: `needs_data`, naming the
same-weekday baseline and the day's conversion count as the two missing
inputs before the $95 can be read as anything.

**Pass 2.** The day's conversions total 6, below `signal.volume_floor`. The
same-weekday (Tuesday) mean over the trailing period is $67 with a standard
deviation wide enough that $95 sits under roughly 2 standard deviations once
computed properly, and separately the day's low conversion count alone
would make a ratio metric like CPA unreadable at daily grain regardless of
the deviation. Both checks in Work step 4 now confirm the reading is not
usable as a daily finding. Verdict: `action`. The move: report the day as
within normal variance given the volume floor, and re-check CPA at the
weekly grain in three days rather than escalating a single low-volume
Tuesday as a client-facing "performance dropped" story.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A metric read as zero or missing for a day inside the window is checked
  against `empty-versus-failed-read-fable` before being folded into a
  baseline calculation.
- A cause named without checking every earlier item in the fixed order is
  marked as unverified rather than stated as the confirmed cause.
- This loop reads exports and computes statistics on them. It changes no
  bid, no budget, and no tracking configuration on its own.
