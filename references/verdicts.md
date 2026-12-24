# Verdicts

Single home for the enum every loop in this pack ends with. A skill cites this
file. No skill redefines the enum, renames a value, or adds a fourth one.

## The enum

Exactly three values, written exactly as shown, lowercase, with the underscore
in `needs_data`:

- `action` - there is a cause, there is evidence for it, and there is a
  minimal reversible move to make. The move is named, not implied.
- `needs_data` - the cause cannot be named without a specific missing input,
  and that input is named by source: which export, from which panel, over
  which period. A guess dressed as a finding is worse than an honest
  `needs_data`.
- `approval` - the cause is known, but the move that follows it crosses a
  line this pack does not cross on its own: money, customer data, publication,
  or anything not cleanly reversible (`move.reversibility_rule` in
  `fable-thresholds.md` draws that line). A human decides, not the loop.

Cited verbatim by every skill, in exactly this form, in both the Output
format section and the Guardrails section:

`action` | `needs_data` | `approval`

That literal string is the only place a skill states the enum. A skill's
Decision rules section assigns each of the three at least once, with the
condition that produces it; a verdict with no condition behind it is a
defect a skill's own author would not be able to defend, and this pack's
validator treats it as one. No SKILL.md in this pack introduces a fourth
value, a renamed value, or a different separator; if a fourth candidate
outcome seems to be needed, the answer is one of the three above stated more
precisely, not a new word.

## Mandatory fields alongside the verdict

Every loop's output carries two fields beyond the verdict itself, present in
every output regardless of which of the three values fired:

- `stop_condition` - the exact condition that ended the loop on this pass:
  which review criterion was met, which threshold was crossed, or which pass
  count against `loop.max_passes` was reached. Never "looked complete";
  always the named condition that actually fired.
- `what_this_could_not_see` - what the loop had no way to observe from the
  input it was given: a panel it was not shown, a period outside the window,
  a system it cannot read, or a customer-side event with no trace in the
  supplied export. Stated even when the verdict is `action`, because a
  confident action can still rest on a partial view, and naming the blind
  spot is what lets a human catch it before it does the opposite of what was
  intended.

Both fields are mandatory rows in `## Output format` in every skill. The full
field list for that section, including `evidence` and `confidence`, is
defined in `loop-contract.md`, which is the section that owns the loop's
output contract as a whole; this file owns only the enum and the two fields
above.

## Why this file exists as its own document

The rule that keeps this pack from drifting is not "use good judgment about
verdicts". It is: one file defines the three words, every skill points at
that file instead of typing its own version, and a fourth word appearing
anywhere in a SKILL.md is treated as a defect the same way a wrong number
would be. `scripts/validate-skills.py` enforces this mechanically; this file
is what it checks skills against.
