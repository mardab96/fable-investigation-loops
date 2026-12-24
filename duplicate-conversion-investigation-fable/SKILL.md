---
name: duplicate-conversion-investigation-fable
description: Takes a set of conversions flagged as possibly counted twice across two or more systems and works record by record until each one is classified as a genuine duplicate, a genuine separate event, or unresolved, with the shared key that made the call. Use when the same transaction id, order id, or event id appears to be recorded by more than one tag, pixel, server event, or import path. Boundary against its parent loop: measurement-contradiction-fable decides that a gap looks duplicate-shaped in the first place and hands off here; this loop never starts from two raw totals, only from a set of records already suspected of double counting.
---

# Duplicate Conversion Investigation

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

A duplicate conversion is not one failure mode, it is several: a browser tag
and a server event both firing for the same purchase, an offline import
re-adding a transaction the platform already recorded, two ad platforms both
crediting the same sale with no shared key between them at all. Confirming
which mechanism produced a given duplicate is what makes the fix specific
instead of a blanket "turn off one of the tags", which just as often removes
a real, separate conversion sitting next to the duplicate one.

## Use this skill when

- A set of conversions has been flagged, by `measurement-contradiction-fable`
  or independently, as possibly counted more than once.
- The same transaction id, order id, or event id shows up on more than one
  system's record for what should be one purchase or one lead.
- A recent integration change (a new server-side tag, a new CRM import, a
  new pixel) coincides with a jump in counted conversions with no matching
  jump in actual sales or leads.
- Someone is about to disable a tag or an import to "stop the duplicates"
  without having confirmed which specific path is producing them.

## Required input

- The flagged records: at minimum transaction id, order id, or event id,
  timestamp, source or path, and value, for each suspected duplicate.
- Each source's own idea of a unique key (event_id, transaction_id, order_id,
  or none at all), and whether the two systems being compared use the same
  key.
- Recent changes to tags, pixels, server events, or import jobs, with dates.
- A trusted independent count for the same window, if one exists (a backend
  order table, a payment processor's own report).
- Without a shared or comparable key across the two sources, the loop cannot
  confirm a duplicate rather than infer one and returns `needs_data` naming
  the missing key.

## The loop

**Input.** The flagged records with their ids, timestamps, sources, and
values, plus each source's own key definition.

**Work.**
1. Group the flagged records by the strongest shared key available:
   transaction id first, then order id, then a combination of timestamp and
   value where no id is shared at all.
2. For each group, list every source that recorded the event and the exact
   path each one used: browser tag, server event, native platform
   integration, or offline import.
3. Check timestamps within a group against the expected timeline for one
   real event (a browser fire, then a server confirmation seconds to
   minutes later, then a downstream import hours or days later); a shape
   that does not fit any single-event timeline is a signal the group may be
   two real events sharing a coincidental key rather than one duplicated
   one.
4. Compare value and currency across the group; a group where the values
   disagree is more likely two genuinely different events than one
   duplicated one, however closely the timestamps sit.
5. Where a trusted independent count exists, check whether it contains one
   record for the group or more than one; a single backend order record
   against multiple ad-platform or analytics records is strong evidence for
   duplication rather than for two real sales.
6. Classify each group as confirmed duplicate, confirmed separate event, or
   unresolved, and name which of steps 1 through 5 produced that call.
7. For confirmed duplicates, name the specific mechanism (both a browser tag
   and a server event firing for the same purchase, an offline import
   re-adding an already-tracked transaction, or two platforms crediting one
   sale with no shared key) rather than reporting "duplicate" alone.

**Review criteria.** Every flagged record has a classification and a named
mechanism where the classification is "confirmed duplicate"; a group
classified without checking it against the independent count, where one
exists, is capped at `needs_data` rather than confirmed.

**Verification pass.** Recount the group total using the trusted
independent source alone, if one exists, and confirm it matches the count
this loop's classification implies; a mismatch here means the classification
pass made an error the first read did not catch.

**Stop condition.** Every flagged record is classified with a named
mechanism where applicable, and the total after removing confirmed
duplicates matches the independent count where one exists - or
`loop.max_passes` is reached with groups still unresolved, in which case
those groups are reported as `needs_data` naming the specific comparison
still missing for each.

## Decision rules

- Group confirmed as one duplicated event, with a named mechanism and
  confirmed against an independent count where available: `action`. The
  move is a same-day, reversible correction (suppressing the duplicate path
  for future events, or a one-time count adjustment), never a change to
  historical revenue or customer records without separate sign-off.
- Group confirmed as two genuinely separate events sharing a coincidental
  key: `action`. The move is leaving both records in place and stating
  explicitly that the coincidence was checked and ruled out, so the same
  group is not re-flagged next cycle.
- Group unresolved after `loop.max_passes`, or a group with an available
  independent count that was not checked before the duplicate call:
  `needs_data`, naming the missing comparison that would settle it.
- The fix for a confirmed duplicate would touch billed revenue already
  reported to a client or a partner, or would edit customer-facing records:
  `approval`, regardless of how clear the duplicate itself is, because the
  correction crosses `move.reversibility_rule`'s line even when the
  diagnosis does not.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which agreement or gap ended this pass.
- `what_this_could_not_see`: any source that could confirm a group but was
  not available (a payment processor, a warehouse order table).
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Group key | Sources involved | Timestamps fit one event | Value match | Independent count | Classification | Mechanism | Evidence label | Confidence |
|---|---|---|---|---|---|---|---|---|
| id or timestamp+value | tag / server / import / platform | yes/no | yes/no | rows found | duplicate / separate / unresolved | named path | export / log / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** 31 transaction ids are flagged as present on both the ad
platform's conversion report and the CRM's direct-load import for the same
week. Timestamps and values have not yet been pulled for the group, and no
independent count has been checked. Verdict: `needs_data`, naming the
payment processor's own settlement report as the independent count needed
to confirm duplication rather than coincidence.

**Pass 2.** For all 31 ids, timestamps show a webhook-recorded event
seconds after each transaction, followed by the same transaction id
appearing again in a nightly CRM import batch 6 to 10 hours later, an
exact fit for "webhook plus a re-adding import job" rather than two real
sales. Values match exactly across every pair. The payment processor's
settlement report shows exactly one settlement per transaction id, 31
total, confirming the CRM count of 31 is the duplicated one and the
processor's 31 is correct. Independent count clears `evidence.min_artifacts`
alongside the timestamp pattern. Verdict: `action`. The move: exclude the
nightly import's re-added rows for these 31 ids from the CRM's conversion
count going forward, a same-day, reversible configuration change that
touches no already-reported revenue.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A source that returns zero records for a group being checked is verified
  against `empty-versus-failed-read-fable` before being read as "this
  source never recorded it".
- A duplicate call made without an independent count, where one exists to
  check, is marked as an assumption rather than a confirmed finding.
- This loop reads and compares records. It edits no tag, no import job, and
  no customer or revenue record; every correction it names is a
  recommendation for a person to apply.
