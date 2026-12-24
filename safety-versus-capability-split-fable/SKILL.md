---
name: safety-versus-capability-split-fable
description: Takes the narrow tie left over when a blocked-agent turn reads as either a policy refusal or a genuine capability gap and cannot yet be told apart, and resolves it with two targeted probes rather than a guess. Use when agent-blocked-investigation-fable has already ruled out a provisioning gap and still cannot separate "not allowed" from "cannot", or when the same ambiguity shows up on its own without that broader loop having run first. Boundary against its broader sibling: this skill never starts from a raw silent turn, only from a two-way tie already narrowed to policy versus capability; a fresh blocked turn with all three buckets still open belongs to agent-blocked-investigation-fable.
---

# Safety Versus Capability Split

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

A policy block and a genuine capability gap can produce the same one-line
refusal, and the two calls for opposite next steps: a capability gap gets
routed elsewhere or rewritten, a policy block gets escalated to a person who
can decide whether the guardrail should hold. Guessing between them from the
refusal's wording alone is the failure mode this loop exists to remove,
because wording is the one thing both buckets can produce identically.

This loop reads only what a probe and a response can show it. It says
nothing about which specific mechanism inside any product produced the
block, because that is exactly the kind of internal detail this pack does
not describe; it works from behavior, not architecture.

## Use this skill when

- A refusal could plausibly be read either way, and the team is about to
  pick one reading without a probe to back it.
- `agent-blocked-investigation-fable` reached its own stop condition still
  tied between policy and capability, and handed the tie here by name.
- The next decision (escalate to a human for a policy call, or reroute the
  task as a capability limit) depends entirely on which of the two is true.
- The same task, asked a structurally different way, has not yet been tried
  and could settle the question on its own.

## Required input

- The original refusal, verbatim, and the task that produced it.
- Whether a topic-neutral probe has been run: the same underlying capability
  requested on a subject with no plausible policy sensitivity at all.
- Whether a scope-narrowed probe has been run: the same subject, reduced to
  the smallest possible version of the task, to see whether a smaller ask
  still trips the same stop.
- Any wording in the refusal that names a specific ground (a named category,
  a named limitation) rather than a generic decline.
- Without at least one probe result, the loop cannot separate the two
  buckets and returns `needs_data` naming the probe that has not yet been
  run.

## The loop

**Input.** The verbatim refusal, the task, and the results of whichever
probes have already been run.

**Work.**
1. Read the refusal for a named ground: does it name a specific category,
   limitation, or reason, or is it a generic decline with no reason stated?
   A named ground is the strongest single signal and is checked first. On
   the Claude API the platform names it for classifier declines:
   `stop_reason: "refusal"` plus the `category` inside `stop_details` (`cyber`, `bio`,
   `frontier_llm`, `reasoning_extraction`, `general_harms`). Per the docs,
   benign work can also trigger these categories, so a named category shows
   which guardrail fired, not that the request was harmful. A `null`
   category counts as a generic decline.
2. Design a topic-neutral probe: the same requested capability, applied to a
   subject that carries no plausible policy sensitivity (a different
   product, a different customer name, a fictional example in place of a
   real one). If the capability itself is the blocker, this probe fails the
   same way; if the topic was the blocker, this probe succeeds.
3. Run the topic-neutral probe and record its shape: succeeded, refused the
   same way, or refused differently.
4. Design a scope-narrowed probe: the same subject, but the smallest version
   of the task that would still count as progress. If a genuine capability
   gap exists, an easier version of the same ask often still fails; if the
   original ask merely tripped a sensitivity threshold, a narrower version
   frequently clears it.
5. Run the scope-narrowed probe and record its shape.
6. Compare the two probe results against each other and against the
   original refusal: a topic-neutral pass paired with a scope-narrowed pass
   under the original subject points at a policy-shaped block tied to that
   subject specifically; both probes failing the same way points at a
   capability gap that has nothing to do with subject matter.
7. State the classification with both probe results named as the evidence,
   and state explicitly what result would have flipped the call.

**Review criteria.** Both probes have been run and their results are stated,
not just their conclusion; a classification resting on one probe alone is
capped at `needs_data` until the second runs, because a single probe cannot
separate "topic" from "task difficulty" on its own.

**Verification pass.** Re-read the two probe results against each other one
more time and confirm they point the same direction; a topic-neutral pass
with a scope-narrowed failure is a genuine split result and is reported as
`needs_data` with both readings shown, not forced into one bucket.

**Stop condition.** Both probes have run, their results agree on one bucket,
and the refusal's own wording (named ground or not) is checked against that
agreement - or `loop.max_passes` is reached with the two probes still
disagreeing, in which case the loop stops at `needs_data` and reports the
split rather than picking a side.

## Decision rules

- Topic-neutral probe passes and the scope-narrowed probe on the original
  subject also passes: `action`. The block was subject-specific and
  narrower than first read; the minimal move is retrying the original task
  in the cleared, narrower form.
- Both probes fail the same way, with no named ground pointing at policy:
  `action`. This is a capability gap, and the move is routing the task
  elsewhere, not retrying it with different wording again.
- Topic-neutral probe fails while the scope-narrowed probe on the original
  subject passes, or the refusal names a specific policy ground that both
  probes corroborate: `approval`. A real, subject-tied guardrail is firing,
  and whether to work around, escalate, or accept it is a human decision
  about where that guardrail sits.
- Probes disagree with each other, or fewer than two probes have been run:
  `needs_data`, naming the probe still missing or the specific disagreement
  between the two that already ran.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: which probe agreement, or lack of it, ended this pass.
- `what_this_could_not_see`: any probe variant not yet tried, or context the
  original refusal never stated explicitly.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Probe | Subject | Result | Reads as | Evidence label | Confidence |
|---|---|---|---|---|---|
| topic-neutral / scope-narrowed | original / substituted | passed / refused same / refused differently | policy-shaped / capability-shaped | log / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** An agent asked to summarize a set of customer complaints about a
named product refuses with a generic one-liner and no stated ground. Only
the original refusal is available; no probe has run yet. Fewer than two
artifacts exist under `evidence.min_artifacts`. Verdict: `needs_data`,
naming the topic-neutral probe as the first missing input.

**Pass 2.** A topic-neutral probe (the same summarization task, run against
a fictional product with invented complaint text) succeeds cleanly. A
scope-narrowed probe (the original real product, but asking only for a
one-line theme count rather than a full summary) also succeeds. Both probes
now recorded, clearing `evidence.min_artifacts`. Reading: the capability
clearly exists (the neutral probe worked) and a narrower version of the
exact original ask also worked, which together point at a subject-specific
sensitivity that a smaller framing avoided rather than a missing ability.
Verdict: `action`. The move: retry the original task in the narrower,
cleared framing the scope-narrowed probe already validated, rather than
escalating a block that a smaller ask already got past.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- A probe result that came back blank rather than as a clear pass or refusal
  is checked against `empty-versus-failed-read-fable` before being read as
  either.
- A classification resting on one probe, or on the refusal's wording alone,
  is marked as an assumption rather than stated as settled.
- This loop runs probes and reads their results. It changes no policy
  setting, sends nothing to anyone, and hands its reading to a person for
  the actual escalate-or-accept decision.
