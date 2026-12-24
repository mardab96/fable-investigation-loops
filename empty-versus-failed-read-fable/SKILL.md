---
name: empty-versus-failed-read-fable
description: Takes one blank or zero-row result from a system read and decides whether it is a genuine absence or a read that quietly failed, before any other loop in this pack is allowed to treat it as "there is nothing there". Use when a query, an export, or a tool call came back empty and the next sentence under discussion starts with "there isn't any". Boundary against every other loop in this pack: this is the one check they all defer to before drawing a conclusion from an empty result, and it never runs on a result that already came back with rows or with an explicit error; both of those are already legible without it.
---

# Empty Versus Failed Read

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

A blank result and a broken read look identical on a terminal and identical
on a screen: zero rows either way. Reading a blank result as proof that
nothing exists is the single easiest way for an investigation to become
confidently wrong, because the sentence "there is nothing there" is the same
sentence whether the system genuinely holds nothing or whether the call to
it silently failed one step before it would have returned anything. This
loop exists so no other loop in this pack has to make that call on its own,
and every skill here that reads a system defers to it before stating an
absence.

## Use this skill when

- A query, export, or tool call returned zero rows, an empty file, or a
  blank screen, and the next step being considered is treating that as "the
  thing being looked for does not exist".
- A different loop in this pack (or a person) has hit an empty result mid
  investigation and needs to know whether to keep investigating or to stop
  and report an absence.
- The same read has not yet been tried a second way, so there is no
  independent confirmation that the emptiness is real.
- A permission, filter, date-range, or connection issue is at least
  plausible given how the read was constructed.

## Required input

- The exact call that produced the empty result: the query, the export
  request, or the tool invocation, as actually issued.
- Any error, warning, or status code returned alongside the empty result,
  even one that looks unrelated.
- Whether the same underlying data has ever returned rows through this same
  path before, and when.
- Access, permission, date range, and filter state at the time of the call.
- Without the exact call as issued, the loop cannot tell a scoping mistake
  from a real absence and returns `needs_data` naming the call itself as the
  missing input.

## The loop

**Input.** The exact call that returned empty, any status alongside it, and
whether the same path has ever returned rows before.

**Work.**
1. Re-read the call as issued, character for character where possible: a
   wrong date range, an over-narrow filter, a typo'd identifier, or a scope
   restricted to the wrong account or property produces an empty result that
   looks identical to a genuine zero.
2. Check for any status, warning, or partial-error signal returned alongside
   the empty payload, including ones that look unrelated to the specific
   field being checked; a connection timeout wearing a 200 status is a
   documented failure mode on several reporting systems and reads as a
   silent empty result if the status code alone is trusted.
3. Widen one dimension of the call by the smallest amount that would still
   answer the same underlying question: a wider date range, a less specific
   filter, a broader scope. If the widened call returns rows, the original
   emptiness was a scoping artifact, not an absence.
4. Where possible, run the same underlying question through a second path:
   a different report, a different export, or a different tool that reads
   the same underlying system. Two independent reads returning empty is
   materially stronger evidence than one.
5. Check whether the account, property, or permission the read ran under
   has access to the data being asked for at all; a permission gap produces
   an empty result with no error in several systems rather than a visible
   denial.
6. Where a genuine absence is now the leading reading, state what would
   still be missing to call it certain, because a system can hold the data
   but simply not expose it through any read available in this
   conversation.
7. Classify the result as confirmed absence, confirmed failed read (naming
   the specific cause), or unresolved, and state which of steps 1 through 5
   produced that classification.

**Review criteria.** The classification names which specific check (scoping,
status signal, widened call, second path, or permission) produced it, and at
least `evidence.min_artifacts` independent confirmations back it: a widened
call plus a second path both returning the same reading, or a widened call
plus a definite status signal.

**Verification pass.** Re-run the widened call once more with a different
single dimension changed than the one changed the first time, to rule out
that the fix itself was a coincidence of the specific widening chosen rather
than evidence the original scope was the problem.

**Stop condition.** Two independent confirmations agree on one
classification, or the widened call and the second path disagree, in which
case the result is `needs_data` rather than forced toward either reading -
or `loop.max_passes` is reached with only one confirmation available.

## Decision rules

- Widened call and a second independent path both return rows for the same
  underlying question: `action`. The original emptiness was a failed or
  over-narrow read, named by which dimension was wrong, and the move is
  correcting that dimension in the read that started this loop, not
  concluding an absence.
- Widened call, second path, and a permission or access check all still
  return empty, with no status signal indicating an error: `action`. The
  absence is confirmed, and the move is reporting it as a genuine zero
  rather than continuing to search for data that is not there.
- Widened call and second path disagree with each other, or only one
  confirmation exists: `needs_data`, naming the specific check that has not
  yet been run.
- A confirmed permission gap is the cause: `approval` where clearing it
  requires access this loop cannot grant on its own (a new credential, a
  new data-sharing agreement); otherwise `action` where the fix is a
  same-day, reversible scope correction.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which agreement, or lack of it, ended this pass.
- `what_this_could_not_see`: any read path this loop had no access to try.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Check run | Result | Reads as | Evidence label | Confidence |
|---|---|---|---|---|
| scoping / status / widened call / second path / permission | rows / still empty / error found | absence / failed read / unresolved | export / log / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** A weekly export queried for "conversions from the referral
channel, last 7 days" returns zero rows. Only the original call is
available; no widened call or second path has run. One artifact, under
`evidence.min_artifacts`. Verdict: `needs_data`, naming a widened date range
and a second reporting path as the two checks needed before classifying.

**Pass 2.** Widening the date range to 30 days still returns zero rows for
the referral channel specifically. A second, independent path (the CRM's own
source-tagged pipeline report, rather than the analytics export) is checked
for the same 30-day window and also shows zero referral-tagged records, with
no error or warning surfaced by either system. Two independent confirmations
now agree, clearing `evidence.min_artifacts`. Verdict: `action`. The
classification is a confirmed absence, not a failed read, and the move is
reporting that the referral channel produced no conversions in the window
rather than continuing to search two more systems for a number that both
independent reads agree is not there.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- This is the check every other skill in this pack defers to before reading
  an empty result as an absence; running it once and reusing the result is
  correct, re-deriving it from scratch inside another skill is not.
- An unresolved case is reported as `needs_data`, never rounded to whichever
  reading looks more convenient for the task in progress.
- This loop re-runs reads and compares results. It writes nothing back to
  any system and changes no permission or access setting on its own.
