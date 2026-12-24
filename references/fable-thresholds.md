# Thresholds

Single home for every number used across this pack. A skill cites this file
by key instead of restating a value. If a skill needs a number that is not
here, it is added here first, then cited; a number typed directly into a
skill is a bug the pack's validator is built to catch.

Every entry carries a unit and a tag:

- `[platform guidance]` - stated by a platform in its own documentation or
  interface.
- `[heuristic]` - a practitioner starting point, not a platform rule. Move it
  against the account's own history, and say in the output which one was
  moved, to what, and why. An unexplained recalibration reads as a fact.

## Every threshold is ONE number, not a range

"Two to four passes" means two people running the same loop on the same input
land a pass apart, both defensibly, and neither can explain the number to
anyone else. Every entry below states a single default.

## `loop.max_passes`

| Key | Value | Tag | Notes |
|---|---|---|---|
| `loop.max_passes` | **3 passes** | [heuristic] | How many times the Work section may re-run on new information before the loop stops itself and returns `needs_data`. Three, not one, because the first pass usually surfaces what is missing rather than the answer, and the second pass is where that gap gets filled; a third pass exists for the case where the second pass's new artifact turns out to raise one more question. A fourth pass without a new artifact is not a loop still working, it is a loop that has not been told to stop, which is the exact failure this cap exists to prevent. |

## `signal.material_gap`

| Key | Value | Tag | Notes |
|---|---|---|---|
| `signal.material_gap` | **15% relative difference** | [heuristic] | Below this, a difference between two sources reading the same thing is ordinary counting noise: different sampling windows, different rounding, different last-touch rules. Above it, the difference needs a named cause before either number gets trusted. Set below the pack's own volume floor on purpose: a 15% gap on a handful of events is usually still noise, which is exactly why `signal.volume_floor` is a separate, and lower, bar than this one, and why a gap has to clear both before it is read as a real contradiction. |

## `signal.volume_floor`

| Key | Value | Tag | Notes |
|---|---|---|---|
| `signal.volume_floor` | **30 conversions in the comparison window** | [heuristic] | Below this, no row may carry `action`, whatever the gap looks like. A 40% relative difference between two sources counting 4 conversions each is a rounding artifact wearing a percentage; the same 40% on 300 conversions is a finding. Rows under the floor route to `needs_data` naming the extra days or the extra source needed to clear it, never to a confident verdict stated at low volume. |

## `drop.window_rule`

| Key | Value | Tag | Notes |
|---|---|---|---|
| `drop.window_rule` | **7-day trailing window compared against the prior 7-day window, same weekday alignment** | [heuristic] | The comparison window for a sudden-drop read. Same weekday alignment because a Tuesday compared with a Thursday reads a calendar effect as a performance effect. The second half of the rule matters more than the length: a window still open inside the account's own attribution setting is not compared against a window that has already closed, because the open window is still filling in and a straight comparison reads that lag as a real decline. Wait for the open window to close, or state the lag explicitly and read the comparison as provisional, never as a clean number. |

## `spend.no_result_floor`

| Key | Value | Tag | Notes |
|---|---|---|---|
| `spend.no_result_floor` | **spend reaching 3x the target cost per acquisition with zero primary conversions, counted only after the attribution window has closed** | [heuristic] | The point at which zero results stops being ordinary variance and becomes a candidate for investigation. Below it, zero conversions on a small amount of spend is expected and not a finding. The "window closed" clause is load-bearing on its own: counting a conversion window that has not finished yet as zero is not a low result, it is an unfinished count, and the two get confused constantly on a fast reporting cadence. |

## `move.reversibility_rule`

| Key | Value | Tag | Notes |
|---|---|---|---|
| `move.reversibility_rule` | **undoable within 24 hours, touches no external system, and commits no spend beyond the current day** | [heuristic] | What separates a move this pack may recommend as `action` from one that requires `approval`. All three conditions have to hold. A budget note that only takes effect tomorrow and can be reverted with one edit is reversible; a message sent to a customer, a change to what an audience sees, or a spend commitment running past today is not, whatever its size. The rule is deliberately conservative: when in doubt about whether a system counts as "external" or a commitment extends past today, the move is `approval`, not `action`. |

## `evidence.min_artifacts`

| Key | Value | Tag | Notes |
|---|---|---|---|
| `evidence.min_artifacts` | **2 distinct evidence artifacts per output row** | [heuristic] | Below this, a row is capped at `needs_data` regardless of how clean the single artifact looks. One export, one screenshot, one log line: any one of these alone is a single view of the system, and a single view cannot rule out that the thing it shows is itself the anomaly (a broken export, a stale screenshot, a log line from the wrong turn). Two independent artifacts pointing the same way is the bar a finding has to clear before it may carry `action` or `approval`; `hypothesis` never counts toward this total, because it was never an artifact to begin with. |
