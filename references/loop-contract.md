# Loop contract

Single home for what makes a skill in this pack a loop instead of a checklist,
and for the rules that govern how a loop repeats itself. Every skill's
`## The loop` section names these five parts, in this order, with these
labels:

1. **Input** - what this pass reads. Not what the whole skill could ever
   read; what this specific pass has in front of it.
2. **Work** - the numbered steps performed on that input, at least five of
   them, each one a real operation rather than a restatement of the goal.
3. **Review criteria** - the measurable bar the Work's output has to clear
   before the loop is allowed to consider it finished. A row without evidence,
   a classification with no rejected alternative, a gap under a stated
   threshold: any of these fails review, whatever the Work section produced.
4. **Verification pass** - a check the loop runs on its own conclusion before
   handing it over: recompute a number an independent way, re-read a
   classification against the alternatives it did not pick, or confirm an
   absence is a genuine absence and not a failed read wearing one
   (`empty-versus-failed-read-fable` owns that specific check and is cited by
   name wherever it applies).
5. **Stop condition** - the exact, named event that ends the loop on this
   pass: every row classified with evidence attached, a threshold crossed
   that forces `approval`, or `loop.max_passes` reached with nothing new
   found.

## The test for whether something in this pack is a loop

Run it once, top to bottom, with no repeat and no stop condition. If that one
pass is indistinguishable from the finished skill, it is an audit wearing a
loop's section headers, and it has to be rewritten. A loop's Work section
is written to be re-entered with new information, and its Review criteria
exist specifically to send it back there.

Bad: "Find wasted spend."
Good: "Keep reviewing search terms until every term above the spend
threshold is classified as keep / negative / investigate / opportunity, with
evidence and missing data shown."
The difference is not politeness. The good version names what "done" means,
which is what lets a second pass check against it.

## The repeat rule

When the Review criteria are not met after the Verification pass, and the
Stop condition has not fired, the loop runs the Work again, carrying forward
whatever the Verification pass surfaced: a new artifact, a rejected
hypothesis, a narrower gap. This is a genuine second pass on new information,
never a re-run of the same Work on the same input expecting a different
answer.

`loop.max_passes` (in `fable-thresholds.md`) caps this. Reaching it with no new
finding ends the loop at `needs_data`, naming the exact input that a further
pass would need. A loop that keeps circling without naming what is missing is
not being thorough, it is stalling, and the cap exists so that stalling has a
visible exit rather than an invisible one.

## Evidence labels

Every row in a findings table carries exactly one:

- `export` - a downloaded report or file.
- `screenshot` - read directly off an interface.
- `log` - a tool-call trace, error trace, or debug output for the specific
  turn or run under investigation.
- `notes` - supplied by the person in conversation, not pulled from a system.
- `hypothesis` - inferred by the loop, not observed in any of the above.
- `needs_data` - cannot be assessed with what has been supplied so far.

`evidence.min_artifacts` (in `fable-thresholds.md`) sets how many distinct,
non-`hypothesis` artifacts a row needs before it may carry `action` or
`approval`. A row resting on a single artifact, or on `hypothesis` alone, is
capped at `needs_data` regardless of how confident the reasoning sounds.

## Confidence labels

Three values, one test each, so two people reading the same evidence land on
the same label:

- `high` - every artifact the Review criteria call for is present, the
  Verification pass found nothing to revise, and the count clears
  `evidence.min_artifacts`.
- `medium` - exactly one condition above is missing and the row says which
  one.
- `low` - two or more conditions are missing, or the row sits under
  `signal.volume_floor`, or the Verification pass changed the reading from
  what the first pass produced.

## Output format field list

Every skill's `## Output format` carries these fields, in this order, on top
of whatever findings table the skill's own subject needs:

- `verdict` - the enum from `verdicts.md`, cited exactly:
  `action` | `needs_data` | `approval`.
- `stop_condition` - defined in `verdicts.md`.
- `what_this_could_not_see` - defined in `verdicts.md`.
- `evidence` - the label set above, one per row.
- `confidence` - the label set above, one per row or one for the whole
  verdict where the skill produces a single verdict rather than a table.

## What this file does not own

The three verdict values and the two fields that travel with them live in
`verdicts.md`, not here, because a reader looking for what a verdict means
should not have to find it inside a document about loop mechanics. This file
owns the shape of the loop and how it repeats; `verdicts.md` owns what it
ends with.
