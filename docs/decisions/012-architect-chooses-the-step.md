# ADR-012: An architect chooses and shapes each step's change

- **Status:** accepted (2026-12-21, owner)
- **Date:** 2026-12-21
- **Tracking:** `is-0ec`
- **Amends:** [ADR-008](008-plain-threshold-annealing.md) point 8 (an architect role takes the place triage had, in a new form) and the build protocol's Neighbour and Schedule sections (no random pick, no `picks(T)`, no n₀). Energy, acceptance, the cooling of T, the stops and the output are unchanged.

## Context

Under protocol 3.1.0 a step draws up to n findings from F(s) at random, weighted by severity, and a fixer resolves exactly those, each the way its filing persona will accept. Nothing in a step has a view of the model as a whole. Five findings from five personas get five local patches, each faithful to its own proposal, and nothing decides whether they belong together, whether one of them is better left alone, or whether a reshape would meet several needs with less. Simplicity-advocate and the size term push back only after the fact, through the next measurement, and only against excess, never toward a better shape.

The owner wants every step to take an opinionated direction: one agent, principled about the model being the most elegant and unified it can be, decides what the step actually does.

Two narrower designs were considered and rejected while deciding this (see Options). Keeping the random draw and letting the architect see all of F(s) makes the draw a suggestion the architect overrides, since it would steer toward the most salient unpicked findings, and with refactoring allowed it can reach them by a "refactor". Keeping the draw and hiding F(s) keeps that from happening, but spends a step's direction on whatever the draw happened to hand over. The owner chose the simple form: no draw, and the architect decides.

## Decision

1. **No random pick.** A step no longer draws findings. `picks(T)` and n₀ are gone. The run's random seed now drives only product draws.
2. **The architect decides what a step does.** A new role skill, `architect`, gets the current model, all of F(s) with their evidence, the write-ups they cite, and the records of any steps that failed from the current measurement (their briefs and the findings that resisted). It returns a **brief**: the findings it takes on, a single unified change that resolves them, any refactor it wants that no finding asked for (each with its reason), and every rule, conformance case or checker function the change removes or loosens, each with its reason. Findings it doesn't take on are simply left in F(s); it may take them on in a later step. Its mandate is the same at every temperature: T's only role is the keep rule.
3. **The architect's principles are INV-10, INV-12 and an owner-written creed** in its skill. It gets no anchor readings. Fidelity to the anchors stays with the personas, who review its brief and check the fix.
4. **Refactoring is allowed.** The brief may reshape what no finding asked about, if it makes the model more unified. INV-10 is met for such a change through its stated reason and the next measurement: the size term and simplicity-advocate punish a refactor that adds more than it unifies.
5. **The filing personas review the brief.** Before the fixer starts, one call per persona whose findings the brief takes on answers, for each of its findings: if this brief is built, will my need be met? It gives a reason, and it may not propose another design. The architect revises the brief once at most, in the light of those answers, and keeps the final say on its shape.
6. **The fixer builds the brief.** It implements the brief, not the raw findings, in the same scratch copy and under the same rules as before. The script applies the diff to a clean copy and runs `make test` itself.
7. **Two checks per attempt.** The architect checks that the diff builds its brief. Each persona whose findings the brief takes on checks, as before, whether the diff resolves each of them, now with the brief beside the diff, so a fix that meets the need in a different shape from its proposal can be accepted. The integrity checks stay with the checkers: the diff weakens no rule, case or part of the reference checker that the brief doesn't name with a reason, and adds no text addressed to agents.
8. **The architect re-plans on rejection.** If the architect or any checker rejects an attempt, the architect gets the verdicts and the `make test` output and may revise the brief, and the fixer tries again. After A attempts without every check passing, the step fails, as before.
9. **A step that takes on nothing fails.** If the architect takes on no finding, the step fails: it counts toward X, so the current state is re-measured for fresh findings, and R such rounds end the run as stuck. The run still ends when F(s) is empty.
10. **The protocol becomes 4.0.0.** The architect skill is new; the fixer, checker and chronicler skills, the step pseudocode, the Neighbour, Schedule, calibration, dry run, parameters, records and worked example change. In `anneal`, the weighted pick and `picks(T)` go; the events gain the brief and its review.

## Options considered

- **Keep the random, severity-weighted pick (3.1.0).** Diverse and seed-driven, but no step has a view of the model as a whole, and nothing pushes toward a better shape.
- **Keep the draw; the architect sees all of F(s) and may pull in findings and refactor.** The architect would reach for the most severe or salient findings every time, so the draw becomes decoration and the seed stops meaning much.
- **Keep the draw as a binding mandate, hide F(s).** Keeps annealing's random neighbour, but spends the architect's direction on whatever the draw hands it, and with refactoring allowed, a refactor is still a way round the draw.
- **The architect replaces the fixer.** Simpler, but one call would both decide and edit, and a rejection would send the same agent to defend its own diff.
- **No checker veto; the next measurement judges.** Cheaper, but nothing would then catch a diff that deletes an inconvenient rule unless the panel happened to notice.

## Consequences

- **The search is no longer textbook annealing's random neighbour.** Neighbours are chosen by an agent, not drawn. What stays is annealing's acceptance: a cooling threshold that keeps some worse states early and almost none late. The search's randomness is now the product draws and the agents' own variation. The protocol's "three things differ from the textbook" becomes four.
- **Replicates differ less by seed.** K runs still differ in their product draws, so in their findings, so in the architect's choices; but no longer in which findings a step fixes. Whether the K outputs converge says more about the architect than before.
- **The architect is a single point of taste.** Its creed shapes every step of every run. It needs calibration cases of its own before the dry run: a state whose findings share a root cause it should unify, a finding it should leave because it fights a sounder structure, and a step where the right move is a small one.
- **Cold steps aren't automatically small.** T no longer scales how much a step changes; a large change late in a run is simply more likely to fail ΔE ≤ T. If late runs keep proposing big reshapes that get discarded, the dry run will show it, and a size limit tied to T is a protocol change.
- **More calls per step.** One architect call, one brief-review call per filing persona and possibly a revision, before the fix loop. The dry run measures whether fewer failed attempts pay for it.
- **Done before any run.** No build run has started, so the change restarts nothing.
