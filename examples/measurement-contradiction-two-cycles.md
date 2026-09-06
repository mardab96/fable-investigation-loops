# Worked example: a three-source measurement contradiction, two cycles

Illustrative made-up account data, not a real advertiser. Runs
`measurement-contradiction-fable`, then hands off to
`duplicate-conversion-investigation-fable` once the gap's shape is
classified.

## Input

For the week of 2026-08-24 to 2026-08-30, three systems report conversions
for the same campaign:

| System | Conversions reported |
|---|---|
| Ad platform | 210 |
| Analytics (GA4) | 205 |
| CRM | 178 |

The person asking has cost-per-acquisition numbers from the ad platform and
wants to know whether to shift budget toward or away from this campaign
based on which of the three totals to trust.

## Cycle 1

**Pass 1.** `measurement-contradiction-fable` Work step 1 confirms all three
totals cover the identical dates, pulled the same day. Work step 2 computes
the relative gap between the ad platform (210) and the CRM (178), the two
extremes: `abs(210-178)/210 = 15.2%`, just over `signal.material_gap`
(15%). Work step 3 checks volume on the smaller side (178) against
`signal.volume_floor` (30 conversions); it clears comfortably. Work step 4
calls for each system's counting definition (dedup key, attribution
window) before the gap can be routed to a specific mechanism, and neither
definition has been supplied yet.

Output:

```
verdict: needs_data
stop_condition: relative gap (15.2%) cleared signal.material_gap and volume
  cleared signal.volume_floor, but neither system's counting definition
  (dedup key, attribution window) has been supplied, so Work step 4 cannot
  route the gap to a specific mechanism
what_this_could_not_see: whether the CRM and ad platform use the same
  conversion action definition, or whether either has a known dedup key
evidence:
  | System A | System B | Relative gap | Material | Volume floor cleared | Reads as | Evidence label | Confidence |
  | ad platform (210) | CRM (178) | 15.2% | yes | yes | unclassified | export | low |
confidence: low
```

## Cycle 2

**Pass 2.** The counting definitions arrive. The ad platform uses a 7-day
click, 1-day view window and does not deduplicate against the CRM's own
transaction id. The CRM's own records show 31 transaction ids present
twice: once from a direct-load import job, once from the ad platform's own
webhook integration. GA4's 205 sits between the two because it double-counts
a smaller, different subset (14 transactions) through its own separate
integration path.

Work step 4 in `measurement-contradiction-fable` matches this to the
duplicate-counting shape (matching transaction ids present on more than one
path) rather than the attribution-window shape (no window-length mismatch
is present; the CRM has no attribution window setting of its own at all,
it is a direct record store), and hands off to
`duplicate-conversion-investigation-fable` by name.

That loop's own Work groups the 31 flagged CRM ids by transaction id (Work
step 1), finds a webhook event followed by a re-adding nightly import batch
6 to 10 hours later for every one of them (Work step 3), confirms matching
values across every pair (Work step 4), and checks the flagged ids against
the payment processor's settlement report, which shows exactly one
settlement per id, 31 total (Work step 5) - two independent artifacts
(the timestamp pattern and the settlement report), clearing
`evidence.min_artifacts`.

Output:

```
verdict: action
stop_condition: 31 of 31 flagged transaction ids confirmed duplicated via a
  consistent timestamp pattern (webhook, then a re-adding nightly import
  6-10 hours later) plus a matching independent settlement count of 31,
  clearing evidence.min_artifacts
what_this_could_not_see: GA4's separate 14-transaction discrepancy, which
  was noted but not investigated in this cycle and is flagged for a
  follow-up run of duplicate-conversion-investigation-fable on its own
  integration path
evidence:
  | Group key | Sources involved | Timestamps fit one event | Value match | Independent count | Classification | Mechanism | Evidence label | Confidence |
  | transaction id (31 ids) | webhook, nightly import | yes | yes | 31 settlements | duplicate | webhook plus re-adding import | export | high |
confidence: high
```

The move: exclude the nightly import's re-added rows for these 31
transaction ids from the CRM's conversion count going forward, a same-day,
reversible configuration change under `move.reversibility_rule`. The budget
decision that started the conversation is deferred until the corrected CRM
total is recomputed, since the ad platform's 210 was closer to correct than
the CRM's 178 all along.
