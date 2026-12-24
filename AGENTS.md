# How this pack behaves

Guidance for any agent running these skills. Twelve prompts become one
system only if the hand-off order and the blocking rules below are
honoured, and only if every loop actually stops instead of running forever
in search of a cleaner answer.

## The pack has a direction of travel

```
agent-blocked-investigation ──► safety-versus-capability-split
        │
        ▼ (any read comes back blank)
empty-versus-failed-read ◄── cited by every loop below before it reports an absence
        │
        ▼
measurement-contradiction ──► duplicate-conversion-investigation
        │                └──► attribution-window-contradiction
        ▼
performance-drop-investigation ──► change-log-correlation
        │
        ▼
spend-without-result        lead-quality-collapse
        │                          │
        └──────────┬───────────────┘
                    ▼
        minimal-reversible-move
                    │
                    ▼
        verdict-and-stop-condition
```

Read top to bottom when a symptom is fresh and its family is not yet known.
Read bottom to top when a verdict is already drafted and needs to be
checked before it is shared.

## Blocking rules

These are the places where one loop's output changes what another loop is
allowed to conclude. Apply them without being asked.

1. **`empty-versus-failed-read-fable` blocks every other loop's absence
   claim.** Any loop in this pack that reads a system and gets zero rows,
   a blank screen, or a missing file defers to that check before reporting
   "there is nothing there". A `needs_data` from that check propagates: the
   loop that called it also returns `needs_data`, naming the same missing
   confirmation, rather than working around the gap with a guess.
2. **`agent-blocked-investigation-fable` hands a genuine two-way tie to
   `safety-versus-capability-split-fable` by name, and only that tie.** A
   classification that already landed on one of the three buckets
   (capability, policy, provisioning) with evidence behind it does not get
   re-run through the narrower loop; that loop exists for the specific case
   where the broader one could not separate policy from capability, not as
   a second opinion on an already-supported call.
3. **`measurement-contradiction-fable` decides which of its two children
   applies, and neither child re-derives that decision.** A gap it
   classifies as duplicate-shaped goes to `duplicate-conversion-
   investigation-fable`; a gap it classifies as window-shaped goes to
   `attribution-window-contradiction-fable`. Either child that finds the
   evidence does not fit its own mechanism after all reports `needs_data`
   and hands the gap back rather than forcing a conclusion its own
   mechanism cannot support.
4. **A gap under `signal.material_gap`, or resting on volume under
   `signal.volume_floor`, never reaches a causal loop at all.** Both
   thresholds are checked in `measurement-contradiction-fable`'s own first
   pass, before any child loop runs, and a gap failing either one is
   reported as noise or as `needs_data` on volume, not investigated further.
5. **`performance-drop-investigation-fable` reads causes in a fixed order:
   tracking, then auction, then click-through, then landing page, then
   seasonality.** `change-log-correlation-fable` inherits this same order
   when more than one candidate change survives its own timing, mechanism,
   and magnitude checks: a tracking-shaped candidate is checked and
   exhausted before an auction- or creative-shaped one is credited, even if
   the auction-shaped one sits closer in time.
6. **An anomaly still open relative to its own attribution window per
   `drop.window_rule` is never reported as a confirmed decline.** This
   applies inside `performance-drop-investigation-fable`, inside
   `attribution-window-contradiction-fable`, and inside `spend-without-
   result-fable` alike: an open window gets `action` with the move "wait
   and re-check on a stated date", never a verdict that treats the number
   as final.
7. **No loop in this pack proposes its own fix at the scale it first
   imagines.** Any `action` or `approval` verdict that names a concrete
   change is expected to have been scoped through `minimal-reversible-
   move-fable`'s own three checks under `move.reversibility_rule` (undoable
   inside its stated undo window, no external
   system touched, no spend committed past today) before it is called
   `action`; a fix failing any of the three is `approval`, not a smaller
   version of `action` stated with less confidence.
8. **`verdict-and-stop-condition-fable` composes, it does not re-diagnose.**
   It checks that a finished loop's `verdict`, `stop_condition`, and
   `what_this_could_not_see` fields genuinely trace to that loop's own
   Decision rules, Stop condition, and findings. It runs no new check of
   its own and never upgrades a verdict beyond what the originating loop's
   own rules support.
9. **`evidence.min_artifacts` caps every loop in this pack the same way.**
   A finding resting on a single artifact, or on `hypothesis` alone, is
   `needs_data` regardless of which loop produced it and regardless of how
   confident its reasoning reads.
10. **`loop.max_passes` is a stop, not a suggestion.** A loop that has not
    found what it needs after that many passes returns `needs_data`, names
    the exact missing input, and stops. It does not run a further pass on
    the same information hoping a different read appears.

## What to do when two loops disagree

Two loops reaching different verdicts on what looks like the same
underlying question is reported as `approval`, per
`verdict-and-stop-condition-fable`'s own Decision rules, and is never
silently resolved by picking whichever verdict arrived first or sounds more
decisive. State both readings and let a person reconcile them; a pack that
quietly picks a winner between its own loops is worse than one that admits
the conflict.

## Why a loop never ends on a description of the problem

A loop that stops at "here is what looks wrong" has done half its job. Every
loop in this pack is required to end in one of exactly three words -
`action`, `needs_data`, `approval` - defined once in
`references/verdicts.md`, because a description with no verdict attached
gives a reader nothing to check their own judgment against and nothing that
tells them whether the investigation is actually finished or merely
paused. The stop condition each loop names is what proves the difference:
a real ending names the specific criterion that closed it, not merely the
point where the writing stopped.

## Thresholds

`references/fable-thresholds.md` is the only home for a number in this pack. A
skill cites the key. When a threshold is moved for a specific account, the
output says which key was moved, to what, and why; an unexplained
recalibration reads as a fact rather than as the judgment call it is.

## Hard limits, in one place

Nothing in this pack logs into an account, sends a message, publishes
anything, pauses a campaign, or moves a budget. Nothing here describes the
internal file layout, prompts, or configuration of any specific product;
every symptom here is described as a class of problem, not as a report on
one system's internals. Every recommendation is a decision put in front of
a person.
