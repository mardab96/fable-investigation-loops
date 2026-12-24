---
name: lead-quality-collapse-fable
description: Takes a lead source or campaign whose disqualification rate has jumped and works through cost-per-lead, downstream stage rates, and clustered disqualification reasons until the cause is separated from normal ICP boundaries. Use when sales is rejecting far more of what marketing sends than usual and cost per lead alone cannot explain why. Boundary against its nearest sibling: a source that produces fewer leads overall, rather than more low-quality ones, belongs to spend-without-result-fable or performance-drop-investigation-fable; this loop is specifically for volume that looks fine on the surface while downstream quality has collapsed.
---

# Lead Quality Collapse Loop

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

Cost per lead is the number everyone watches, and it is the number least
able to say whether a source has stopped working. A source whose CPL held
steady while its qualified rate collapsed looks unchanged on a dashboard and
is quietly costing pipeline. This loop reads the source from the sales
side inward: what happened to leads after they arrived, and why, before it
lets a targeting or creative explanation stand.

## Use this skill when

- A source's rejection, disqualification, or SQL-drop rate has risen
  noticeably while its cost per lead and volume look normal.
- Sales is naming a specific, repeated reason for rejecting leads from one
  source and nobody has confirmed the pattern against the actual CRM notes.
- A budget decision is being considered based on cost per lead alone,
  without a downstream stage check.
- The drop could plausibly be a genuine ICP boundary (this source reaches
  a segment that was never going to qualify) rather than a preventable
  acquisition problem, and nobody has separated the two.

## Required input

- Lead volume, cost per lead, and downstream stage counts (MQL, SQL,
  opportunity, closed-won) for the source, over a stated window and a prior
  comparison window.
- Raw disqualification or rejection reasons from CRM notes, call summaries,
  or lost-reason fields for the same window.
- The ICP definition: what this source was targeting and whether that
  targeting changed recently.
- Response-speed and routing data, if available, since a slow follow-up can
  produce the same rejection pattern as a genuine targeting problem.
- Without raw disqualification reasons, the loop cannot separate a
  preventable acquisition issue from a normal ICP boundary and returns
  `needs_data` naming the CRM export as the missing input.

## The loop

**Input.** Lead volume, stage counts, raw disqualification reasons, and the
ICP definition for the source, current and prior windows.

**Work.**
1. Compute stage-to-stage rates (lead-to-MQL, MQL-to-SQL, SQL-to-
   opportunity, opportunity-to-closed) for both windows and locate the
   first stage where the current window falls materially behind the prior
   one, using `signal.material_gap` as the bar.
2. Check volume behind that stage against `signal.volume_floor` before
   trusting the rate; a stage-rate swing on a handful of leads is not yet a
   finding.
3. Cluster the raw disqualification reasons for the current window into a
   small number of named categories (fit, budget, authority, timing, wrong
   industry or geography, spam or invalid, competitor) rather than reading
   them one at a time.
4. Check whether the dominant cluster maps to a genuine ICP boundary this
   source was always going to hit (a segment the targeting never claimed to
   exclude) or to something the acquisition side could have prevented
   (wrong targeting, a misleading offer, a form asking the wrong
   qualifying questions).
5. Check response speed and routing for the affected leads against the
   account's own norm; a rejection cluster that reads as "never followed
   up" or "followed up too late" is a process problem, not a source
   problem, however it looks in the disqualification notes.
6. Where targeting, offer, or form changed inside the window, check that
   change's date against the point where the stage rate diverged, the same
   correlation-timing check `change-log-correlation-fable` applies
   elsewhere.
7. State which stage collapsed, which cluster dominates the reasons behind
   it, and whether that cluster reads as preventable or as an ICP boundary.

**Review criteria.** The collapsed stage is identified with its rate gap
checked against both `signal.material_gap` and `signal.volume_floor`, and
the dominant disqualification cluster is named with a count, not just
described qualitatively.

**Verification pass.** Re-read the dominant cluster against the ICP
definition specifically, asking whether the targeting ever claimed to
exclude that segment; a cluster that looks like a acquisition failure at
first read is sometimes a normal boundary once the ICP is checked
literally rather than assumed.

**Stop condition.** The collapsed stage, its rate gap, and the dominant
disqualification cluster are named with a preventable-or-boundary reading
stated - or `loop.max_passes` is reached with the cluster still ambiguous
between the two readings, in which case the loop stops at `needs_data`
naming the sales-side confirmation (a call recording, a rep interview)
needed to settle it.

## Decision rules

- Collapsed stage rate gap under `signal.material_gap`, or volume behind it
  under `signal.volume_floor`: `action`. The move is reporting the
  variation as within normal range and continuing to monitor, not
  reallocating budget on it.
- Dominant cluster reads as a genuine ICP boundary the targeting was always
  going to hit, confirmed against the stated targeting definition: `action`.
  The move is documenting the boundary explicitly so the source is not
  re-flagged next cycle, with no targeting change recommended.
- Dominant cluster reads as preventable (targeting, offer, or form issue)
  and a change inside the window correlates with the stage divergence:
  `action`. The move is a same-day, reversible correction to targeting,
  offer copy, or form questions, clearing `move.reversibility_rule`.
- Dominant cluster reads as a routing or response-speed problem rather than
  an acquisition problem: `approval`, because the fix touches a sales
  process and staffing decision this loop does not own, even though the
  cause is clearly named.
- Cluster still ambiguous, or fewer than `evidence.min_artifacts` raw
  disqualification records available to cluster: `needs_data`, naming the
  CRM export or call-recording sample needed.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which cluster reading ended this pass.
- `what_this_could_not_see`: any sales-side detail (call content, rep
  judgment) this loop had no direct access to.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Stage | Current rate | Prior rate | Gap | Volume floor cleared | Dominant cluster | Reads as | Evidence label | Confidence |
|---|---|---|---|---|---|---|---|---|
| lead-MQL etc. | percent | percent | percent | yes/no | category | preventable / boundary / process | export / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** A paid social lead source shows SQL-to-opportunity conversion
falling from 34% in the prior 60 days to 19% in the current 30, a relative
gap over `signal.material_gap`, on 41 SQLs, clearing `signal.volume_floor`.
Raw disqualification notes for the affected SQLs have not yet been pulled.
Verdict: `needs_data`, naming the CRM's raw lost-reason and call-note
export as the missing input needed to cluster the cause.

**Pass 2.** The export arrives. Clustering the 33 disqualified records
shows 21 citing "company size too small for our minimum deal value", a
fit-and-budget cluster. Checking the ICP definition, this source's targeting
was widened three weeks into the window to a broader company-size range as
part of a volume push, a change that lines up with the stage divergence's
start date. This reads as preventable (a targeting change, not a ICP
boundary the source was always going to hit) rather than process, since
response speed for these leads matches the account's norm. Verdict:
`action`. The move: revert the company-size targeting to its prior range, a
same-day, reversible campaign setting change that clears
`move.reversibility_rule`.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A CRM export returning zero disqualification records for a window with
  known rejections is checked against `empty-versus-failed-read-fable`
  before being read as "nothing was rejected".
- A preventable-versus-boundary reading made without checking the stated
  ICP definition literally is marked as an assumption.
- This loop reads CRM and campaign data. It changes no targeting, no form,
  and no CRM record on its own; every correction it names is a
  recommendation for a person to apply.
