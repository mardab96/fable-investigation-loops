---
name: minimal-reversible-move-fable
description: Takes a cause another loop in this pack has already named, with its evidence, and works out the smallest move that tests or fixes it, checking that move against a fixed reversibility rule before it is ever labeled a safe action. Use when a cause is confirmed and the conversation is about to jump straight to "so let's change X" without checking whether that specific change is small, undoable, and contained. Boundary against every diagnostic loop in this pack: this skill never diagnoses a cause itself, it only takes one already named elsewhere and decides how big a move is safe to make on it, and if no cause has been named yet it routes back to whichever diagnostic loop fits the symptom.
---

# Minimal Reversible Move

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

Naming a cause correctly and then acting on it at the wrong scale produces
almost the same amount of damage as naming the wrong cause. A confirmed
tracking bug fixed by rewriting the whole conversion setup, or a confirmed
weak audience cut by pausing the entire campaign around it, both destroy
information a smaller move would have kept. This loop exists to shrink the
move to the smallest one that still tests or fixes the named cause, and to
say plainly when no move small enough exists and a person has to sign off
instead.

## Use this skill when

- Another loop in this pack has just produced a confirmed cause with
  evidence, and the next sentence is about to name a fix.
- The fix under discussion touches more than the specific thing the cause
  was traced to: a whole campaign instead of one audience, an entire
  tracking setup instead of one tag.
- Nobody has checked whether the proposed fix can be undone same-day, or
  whether it touches money, customer data, or a publication step.
- Two different sizes of fix are both on the table for the same confirmed
  cause and it is not obvious which one this pack would call safe to make
  without a person's sign-off.

## Required input

- The confirmed cause and its supporting evidence, as produced by whichever
  diagnostic loop found it.
- The smallest version of a fix that would still address that specific
  cause, stated as a concrete action (a setting, a value, a scope), not as a
  general direction.
- What the fix would touch: budget committed beyond today, a customer-
  facing message, published content, or a data record already reported
  elsewhere.
- How quickly the fix could be undone if it turned out to be wrong.
- Without a concrete, scoped version of the fix, the loop cannot check it
  against `move.reversibility_rule` and returns `needs_data` naming the
  scoped fix as the missing input.

## The loop

**Input.** The confirmed cause with its evidence, and a concrete, scoped
candidate fix for it.

**Work.**
1. Restate the cause exactly as the diagnostic loop that found it stated
   it, and confirm the candidate fix targets that specific cause and
   nothing broader; a fix scoped wider than the cause is shrunk to match
   the cause before anything else is checked.
2. List everything the candidate fix would touch: settings, spend
   commitments beyond today, customer-facing content, published material,
   or already-reported data.
3. Check whether the fix can be fully undone with a single reverse action
   inside the undo window `move.reversibility_rule` sets.
4. Check whether the fix touches any external system: a customer
   communication, a public page, a partner-facing report, or anything a
   third party would see change.
5. Check whether the fix commits spend or a resource beyond the current
   day, as distinct from a change that only takes effect starting today
   and can still be reversed before tomorrow's spend occurs.
6. Where the fix fails any one of the three checks in `move.reversibility_
   rule`, look for a smaller version that still tests the cause without
   failing that check: a scoped test on a subset before a full change, a
   time-boxed trial before a permanent one.
7. State the final scoped fix, whether it clears all three reversibility
   conditions, and if not, exactly which one it fails and why a smaller
   version was not sufficient.

**Review criteria.** The fix is stated as a concrete, scoped action, checked
against all three conditions in `move.reversibility_rule` individually
rather than as a single yes/no gut call, and where it fails one, a smaller
alternative has genuinely been attempted rather than skipped.

**Verification pass.** Re-check the scoped fix against the cause one more
time to confirm it still addresses the cause after being shrunk; a fix
narrowed purely to pass the reversibility check can end up too small to
test the cause at all, which is its own failure mode and is reported as
`needs_data` rather than as a safe action.

**Stop condition.** The fix is named as reversible with all three
conditions checked and still addressing the cause, or named as needing
approval with the specific failed condition stated - or `loop.max_passes`
is reached with no version of the fix both addressing the cause and
clearing reversibility, in which case the loop stops at `needs_data` and
names what would need to change (a smaller test cell, a shorter commitment)
for one to exist.

## Decision rules

- Scoped fix clears all three conditions in `move.reversibility_rule` and
  still addresses the named cause: `action`. State the fix at its smallest
  workable scope, not the broadest version that was originally proposed.
- Scoped fix fails the undo-window condition in `move.reversibility_rule`,
  but a smaller, time-boxed version exists that clears all three: `action`,
  naming the smaller version explicitly as the one being recommended in
  place of the original.
- Scoped fix fails the external-system or spend-commitment condition and no
  smaller version avoids that: `approval`, naming exactly which condition
  fails and what a person needs to sign off on before it proceeds.
- No concrete, scoped fix has been stated yet, only a general direction:
  `needs_data`, naming the concrete version needed before a reversibility
  check can even run.
- The fix would work but a cheaper test of the same cause exists first (a
  partial rollout, a single-segment trial) that was not considered:
  `needs_data`, naming that cheaper test as what should be tried before the
  full fix.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which reversibility outcome ended this pass.
- `what_this_could_not_see`: anything about the fix's downstream effect
  this loop could not observe directly (how a partner or customer would
  actually react to it).
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Candidate fix | Undo within 24h | Touches external system | Commits spend beyond today | Clears reversibility | Evidence label | Confidence |
|---|---|---|---|---|---|---|
| scoped action | yes/no | yes/no | yes/no | yes/no | notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** `change-log-correlation-fable` has confirmed a creative swap as
the cause of a CPA anomaly. The proposed fix on the table is "pull the new
creative from every campaign account-wide", which is broader than the one
campaign the swap was actually confirmed in. Only the broad version has
been stated; no scoped, single-campaign version exists yet. Verdict:
`needs_data`, naming the scoped, single-campaign version of the fix as the
missing concrete input before a reversibility check can run.

**Pass 2.** The scoped fix is restated: revert to the prior creative in the
one confirmed campaign only, leaving the same new creative running
unchanged in every other campaign it is live in. This can be undone within
minutes with a single asset swap, touches no external system (no customer
communication, no published page beyond the ad platform itself, which is
where the swap already lives), and commits no spend beyond today since the
budget itself is untouched. All three conditions in
`move.reversibility_rule` clear. Verdict: `action`. The move: revert the
creative in the one confirmed campaign only, and hold the account-wide pull
as a separate, larger decision to revisit only if the single-campaign
revert confirms the creative as the cause.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- This skill never diagnoses a cause on its own; a cause with no supporting
  evidence from a diagnostic loop is routed back to the loop that fits the
  symptom rather than accepted at face value.
- A fix shrunk to pass reversibility that no longer tests the cause is
  marked as insufficient, never presented as if it were the original fix.
- This loop only evaluates and scopes a move. It executes nothing itself;
  the scoped move it names is a recommendation for a person to run and
  approve.
