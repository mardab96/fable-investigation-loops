# Worked example: a sudden drop that resolves into a window artifact

Illustrative made-up account data, not a real advertiser. Runs
`performance-drop-investigation-fable`, resolved using
`attribution_window_check.py` under `drop.window_rule`, with no change made
to the account.

## Input

A client-facing weekly report is due, and the account owner has flagged
that "conversions collapsed this week": the current 7-day window
(2026-08-24 to 2026-08-30, pulled on 2026-09-02) shows 61 conversions
against a trailing 28-day, same-weekday baseline mean of 94 for the same
7-day span shape. The account uses a 7-day click attribution window on its
primary conversion action. No tracking change, budget change, or creative
change is logged in or near this window.

## Pass 1

`performance-drop-investigation-fable` Work step 1 states both windows as
dates. Work step 2 checks whether the current window is still open
relative to its own attribution window as of the pull date, per
`drop.window_rule`, and this has not yet been computed.

Running `scripts/attribution_window_check.py` with the current window's
end date, the pull date, and the account's 7-day attribution window:

```
$ python3 scripts/attribution_window_check.py \
    --period-end 2026-08-30 --pull-date 2026-09-02 --window-days 7
drop.window_rule: 7-day trailing window compared against the prior 7-day
window, same weekday alignment
period end:    2026-08-30
pull date:     2026-09-02
window length: 7 days
days elapsed:  3
fill ratio:    43%
status: OPEN - 4 day(s) remaining before this period may be read as final
```

Only 3 of the current window's own 7-day attribution period have elapsed as
of the pull date; the window is still open. Work step 3 (baseline standard
deviation) has not been computed yet either, since a real read is not yet
warranted on an open window.

Output:

```
verdict: needs_data
stop_condition: the current 7-day window is still open per drop.window_rule
  (43% of its own attribution window elapsed as of the pull date), so no
  deviation read may yet be treated as final
what_this_could_not_see: how much of the remaining 57% fill will land;
  this loop has no way to observe conversions still inside the attribution
  window
evidence:
  | Metric | Observed | Baseline mean | Deviation | Volume floor cleared | Window closed | First sufficient cause | Evidence label | Confidence |
  | conversions | 61 | 94 | not computed | not checked | no | none | export | low |
confidence: low
```

## Pass 2

Four days later, on 2026-09-06, the same window (2026-08-24 to 2026-08-30)
is re-pulled.

```
$ python3 scripts/attribution_window_check.py \
    --period-end 2026-08-30 --pull-date 2026-09-06 --window-days 7
drop.window_rule: 7-day trailing window compared against the prior 7-day
window, same weekday alignment
period end:    2026-08-30
pull date:     2026-09-06
window length: 7 days
days elapsed:  7
fill ratio:    100%
status: CLOSED - safe to read as a final count
```

The window has now fully closed. The re-pulled total for the same week is
93 conversions, not 61: the missing 32 had simply not finished attributing
on 2026-09-02. Work step 3 computes the same-weekday baseline deviation
using the now-closed total: 93 against a baseline mean of 94 is well inside
2 standard deviations of the trailing 28-day, same-weekday baseline.
`signal.volume_floor` clears easily at this volume. No cause in the fixed
order (tracking, auction, click-through, landing page, seasonality) needs
to be checked, because Work step 5 only reads causes once the deviation
check fails to confirm normal variance, and here it does not.

Output:

```
verdict: action
stop_condition: the window closed (100% of drop.window_rule's attribution
  period elapsed) and the closed total (93) sits within normal variance of
  the same-weekday baseline (94), so the loop stops at a confirmed
  non-finding rather than searching for a cause that does not exist
what_this_could_not_see: whether a real, smaller decline is hiding under
  this week's normal-range read; a swing this size would need several more
  weeks of the same pattern before it became visible on its own
evidence:
  | Metric | Observed | Baseline mean | Deviation | Volume floor cleared | Window closed | First sufficient cause | Evidence label | Confidence |
  | conversions | 93 | 94 | within 2 SD | yes | yes | none | export | high |
confidence: high
```

The move: report to the client that the apparent 35% collapse was an
attribution-window artifact, not a real decline, and that the account
needs no bid, budget, or creative change this week. Per
`move.reversibility_rule`, "the move" here is explicitly a report, not an
account change, which is why this verdict lands on `action` while nothing
in the account itself is touched.
