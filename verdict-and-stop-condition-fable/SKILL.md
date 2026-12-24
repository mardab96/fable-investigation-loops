---
name: verdict-and-stop-condition-fable
description: Takes a completed investigation loop's raw findings, whichever loop produced them, and assembles the final output block against the pack's single enum and field contract, checking that the verdict, stop condition, and blind spot are each genuinely supported rather than merely stated. Use when an investigation loop has reached what feels like an ending and the output still needs to be written into the pack's required fields before it is shared. Boundary against every diagnostic loop in this pack: this skill produces no new evidence and runs no new check of its own; it only tests whether the fields the diagnostic loop already produced actually satisfy the contract those fields are supposed to satisfy.
---

# The Verdict And Stop Condition Writer

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

Every loop in this pack is required to end with a verdict, a stop
condition, and a stated blind spot, and it is entirely possible to type all
three fields without any of them actually being true: a `stop_condition`
that just says "analysis complete", a `what_this_could_not_see` that says
"nothing", a `verdict` chosen because it sounds decisive rather than
because the Decision rules of the loop that produced it actually assign it.
This skill is the pack's own check on itself: it reads a finished loop's
output and confirms the three fields say something real before the output
goes anywhere.

## Use this skill when

- A diagnostic loop in this pack has produced findings and a draft verdict,
  and the draft is about to be shared as-is.
- A `stop_condition` field reads as vague ("done", "complete", "no more to
  check") rather than as the specific condition named in that loop's own
  Stop condition section.
- A `what_this_could_not_see` field is empty, missing, or asserts that
  nothing was missed.
- More than one loop ran on the same underlying question and their outputs
  need to be reconciled into one final block rather than reported as two
  separate, possibly conflicting ones.

## Required input

- The originating loop's name and its raw output: findings table, draft
  verdict, draft stop condition, and draft blind-spot statement.
- The specific Decision rule from that loop's own SKILL.md that the draft
  verdict is supposed to satisfy.
- Where more than one loop ran, each one's output separately, rather than
  an already-merged summary.
- Without the originating loop's own Decision rules to check the verdict
  against, this skill cannot confirm the verdict is actually supported and
  returns `needs_data` naming the Decision rules section as the missing
  input.

## The loop

**Input.** The originating loop's raw findings, its draft verdict, stop
condition, and blind-spot statement, and the specific Decision rule it is
meant to satisfy.

**Work.**
1. Locate the exact Decision rule, in the originating loop's own SKILL.md,
   that the draft verdict claims to follow, and quote its condition rather
   than paraphrasing it.
2. Check the findings against that condition directly: does the evidence in
   the findings table actually clear the threshold or evidence count the
   rule requires, or does the verdict assume it without the numbers
   present to back it.
3. Check the draft `stop_condition` field against the originating loop's own
   Stop condition section: does it name the specific criterion that fired
   (a threshold crossed, a pass count reached, an agreement between two
   checks), or does it use a generic phrase that could apply to any loop.
4. Check the draft `what_this_could_not_see` field for whether it names a
   real, specific gap (a system not read, a period outside the window, a
   customer-side event with no trace) rather than asserting completeness or
   being left blank.
5. Where more than one loop ran on the same question, check their verdicts
   against each other: two loops reaching different verdicts on the same
   underlying finding is itself reported, not silently resolved by picking
   one.
6. Where a field fails its check, rewrite it to state the real condition, or
   flag it as unsupported and route back to the originating loop for
   another pass rather than papering over the gap.
7. Assemble the final block with all five required fields, each one now
   checked against what actually produced it.

**Review criteria.** Every field in the final block traces to a specific,
quoted line in the originating loop's own SKILL.md or its findings table; a
field that cannot be traced this way is rewritten or flagged, not passed
through.

**Verification pass.** Re-read the assembled block once more as a stranger
would, with no access to the underlying findings, and confirm the
`stop_condition` and `what_this_could_not_see` fields alone would let that
stranger understand exactly what ended the loop and what it could not see,
without needing to ask a follow-up question to find out.

**Stop condition.** All five fields are checked against their source and
either confirmed or corrected, and the block reads as self-contained to a
reader with no other context - or `loop.max_passes` is reached with a field
still unsupported by anything in the originating loop's own output, in
which case that field is reported as `needs_data` rather than passed
through unverified.

## Decision rules

- Verdict, stop condition, and blind-spot statement all trace cleanly to
  the originating loop's own Decision rules, Stop condition, and findings:
  `action`. The move is publishing the checked block as the final output,
  with any wording corrections from the Work section applied.
- One field is vague or unsupported but the underlying findings clearly
  support a specific correction (the real threshold, the real gap): `action`.
  The move is the corrected field, stated explicitly as a correction to what
  the originating loop first drafted.
- The claimed verdict does not match what the originating loop's own
  Decision rules actually assign given the findings shown: `needs_data`,
  naming the mismatch and routing back to the originating loop for another
  pass rather than silently changing the verdict without new evidence.
- Two loops produced conflicting verdicts on the same underlying question:
  `approval`, because reconciling two conflicting professional readings is
  a call for a person, not a default this skill picks by itself.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: the specific criterion, quoted from the originating
  loop, that ended it.
- `what_this_could_not_see`: the specific gap, checked against the
  originating loop's own findings for whether it is real.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Field checked | Traces to | Passed check | Correction applied | Evidence label | Confidence |
|---|---|---|---|---|---|
| verdict / stop_condition / what_this_could_not_see | quoted rule or line | yes/no | none / rewritten / flagged | notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** `spend-without-result-fable` produces a draft output for a
segment: verdict `action`, stop condition "analysis complete", blind spot
"none". Checking against that loop's own Decision rules, the findings table
does show spend clearing `spend.no_result_floor` and a closed window, which
supports the `action` verdict. But "analysis complete" names no actual
criterion, and "none" as a blind spot is a completeness claim this skill's
own Work step 4 treats as a failure regardless of what else is true.
Verdict: `needs_data`, naming both fields as unsupported and requesting the
originating loop's Stop condition section and its actual segment
comparability limits before the block can be finalized.

**Pass 2.** Re-checking `spend-without-result-fable`'s own Stop condition
section shows the actual criterion was "the expected-conversions estimate
is stated alongside the window status", which the findings table does
contain. The originating loop's Required input section also names a
comparable-segment baseline as something it depended on, and that baseline
came from a broad account-wide rate rather than a narrower comparable
segment, which is the loop's own stated limitation once checked rather than
assumed absent. Both fields are corrected: stop condition rewritten to name
the expected-conversions criterion explicitly, blind spot rewritten to name
the broad-baseline limitation. Verdict: `action`. The move: publish the
corrected block as the final output in place of the original draft.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A field this skill cannot trace to a specific line in the originating
  loop is checked against `empty-versus-failed-read-fable`'s general
  principle before being assumed complete: absence of a stated gap is not
  evidence there is no gap.
- Any correction this skill makes to a field is marked as a correction to
  the originating loop's draft, never presented as if the originating loop
  had written it that way itself.
- This skill checks and rewrites text fields only. It runs no new
  diagnostic check, reads no new system, and sends the finished block
  nowhere on its own; publishing it is a person's decision.
