---
name: attribution-window-contradiction-fable
description: Takes two systems reporting different conversion counts for the same period and checks whether the gap is explained by their attribution windows being different lengths or different click-versus-view settings, rather than by anything wrong with either system. Use when a channel comparison, a platform-versus-CRM gap, or a period-over-period read looks contradictory and nobody has confirmed both sides are counting on the same window. Boundary against its parent loop: measurement-contradiction-fable decides that a gap looks window-shaped in the first place and hands off here; this loop never starts from two raw totals with no attribution hypothesis, only from a gap already suspected of a window mismatch.
---

# Attribution Window Contradiction

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

Two systems set to different attribution windows will disagree about the
same underlying conversions even when both are working correctly, and the
disagreement gets read as a data-quality problem more often than as what it
actually is: a settings mismatch. This loop separates that case from a real
contradiction, and separately checks the specific trap of comparing a
still-open window against one that has already closed, which produces a
one-sided "decline" that is really just incomplete counting.

## Use this skill when

- Two systems, or the same system reporting on two different dates, show
  different conversion counts for what should be the same underlying events,
  and a window mismatch is a plausible explanation.
- A period-over-period comparison shows a drop that coincides with the
  current period still being inside its own attribution window.
- Nobody has stated, in the same sentence as either number, which click or
  view window and which lookback period produced it.
- A channel comparison is being used to move budget and the two channels
  being compared are configured with different attribution settings.

## Required input

- Each system's stated attribution setting for the metric being compared:
  click window length, whether view-through is included, and lookback
  period.
- The exact pull date for each number, and whether the period being reported
  has fully elapsed relative to its own window as of that pull date.
- The same underlying conversion action or event definition on both sides,
  confirmed to be the same thing rather than two similarly named ones.
- A history of the setting, if it changed recently, and when.
- Without both systems' attribution settings stated explicitly, the loop
  cannot tell a window mismatch from a real contradiction and returns
  `needs_data` naming the settings as the missing input.

## The loop

**Input.** Both systems' attribution settings, both pull dates, and
confirmation the two events being compared are the same underlying action.

**Work.**
1. State each system's window explicitly: click window length, whether
   view-through counts, and the lookback period, rather than assuming a
   platform default that may have been changed.
2. Compare the two window lengths directly. For the same event population and
   otherwise identical attribution model and crediting rules, a longer
   eligibility window can include additional credited conversions. Do not treat
   a difference as a data-quality problem until those other conditions are
   compared.
3. Check whether the period being compared has fully closed relative to its
   own window as of the pull date, per `drop.window_rule`. A window still
   open will always undercount relative to one that has closed, and
   comparing them reads as a decline that is not there.
4. Where the current period is still open, estimate how much of the gap the
   open window alone would explain, using the same metric's own historical
   fill-in pattern if one is available, rather than treating the full gap as
   real.
5. Confirm both sides are counting the same underlying conversion action;
   a name match ("Purchase" on both platforms) is not sufficient if the
   underlying trigger event differs.
6. Where the window lengths and open/closed status are the same on both
   sides and a gap remains, rule out a settings mismatch and route the
   remaining gap back to `measurement-contradiction-fable` for a different
   named cause.
7. State whether the gap is fully explained by window length, fully or
   partially explained by an open window still filling in, or not explained
   by either.

**Review criteria.** Both systems' window settings and both pull dates are
stated explicitly before any percentage of the gap is attributed to them; a
gap attributed to "attribution" without stating the actual window numbers on
both sides is not a completed pass.

**Verification pass.** Recheck the open/closed determination against the
pull date one more time using the shorter of the two windows, since a period
can be closed relative to a 30-day window and still open relative to a
90-day one measured from the same events; confirm which window each side's
number actually depends on before calling either side closed.

**Stop condition.** The gap is stated as fully explained, partially
explained, or unexplained by window differences, with both sides' settings
and pull dates named - or `loop.max_passes` is reached with the open/closed
determination still unclear, in which case the loop stops at `needs_data`
naming the exact setting still unconfirmed.

## Decision rules

- Window lengths differ and that difference alone accounts for the gap
  within `signal.material_gap`: `action`. The move is comparing the two
  systems only after normalizing both to the shorter window, or stating the
  difference explicitly rather than treating either number as wrong.
- The shorter period is still open relative to its own window as of the
  pull date, per `drop.window_rule`: `action`. The move is waiting for the
  window to close before reading the comparison as a real decline, or
  stating the lag explicitly if a read is needed before then; either way,
  nothing about bidding or budget changes on the strength of this
  comparison yet.
- Both windows are equal length and both periods are closed, and a gap
  still remains: `needs_data`, and hand off to
  `measurement-contradiction-fable` for a different named cause rather than
  forcing a window explanation that the data does not support.
- The underlying conversion action turns out to differ between the two
  systems despite a matching name: `needs_data`, naming the two definitions
  and the check needed to confirm whether they are comparable at all.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which determination ended this pass.
- `what_this_could_not_see`: any setting or history entry that could not be
  confirmed directly and was inferred instead.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| System | Window | View-through | Pull date | Period closed | Gap explained by window | Evidence label | Confidence |
|---|---|---|---|---|---|---|---|
| A / B | length | included/excluded | date | yes/no | fully/partially/no | export / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** For the same calendar week, the ad platform reports 96
conversions on a 7-day click plus 1-day view window; the CRM reports 71 for
the same week with no stated window at all. Verdict: `needs_data`, naming
the CRM's actual attribution or crediting rule as the missing setting,
since a comparison cannot proceed without knowing what the CRM's number is
even measuring.

**Pass 2.** The CRM's crediting rule turns out to use a first-touch model
with no view-through credit at all, a structurally different rule rather
than a shorter window of the same kind. Per Work step 6, this is not a
window-length mismatch to normalize; the two numbers are answering
different questions (all touches ad-platform-side credits versus
first-touch-only CRM credits) and no single normalization reconciles them.
The pull date also shows the CRM pull happened two days before the
platform's own 1-day view-through would have fully lapsed for the last day
of the week, per `drop.window_rule`, adding a small additional undercount
on top of the modeling difference. Verdict: `needs_data`. The gap is not
window-length explainable, and it is handed to
`measurement-contradiction-fable` to check for a third cause once the
CRM's crediting model difference is stated as a known, accepted difference
rather than a bug.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A conversion count of exactly zero on either side, inside an otherwise
  active period, is checked against `empty-versus-failed-read-fable` before
  being folded into a window comparison.
- A gap attributed to window differences without both systems' settings
  stated explicitly is marked as an assumption, not a confirmed explanation.
- This loop compares settings and dates already pulled. It changes no
  attribution setting and moves no budget; the move it names is a
  recommendation for a person to apply.
