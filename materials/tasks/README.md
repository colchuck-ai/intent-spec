# Task suite

- **Status:** approved by the owner (2026-12-17).
Twelve tasks, written once for any product. Every product the model is tested on gets all twelve, in every condition. Each task's instance for one product gets an answer key.

| Task | Kind | Disciplines | Cross | Output |
|---|---|---|---|---|
| [U1](u1-containers.md) | understanding | architecture | no | set |
| [U2](u2-personal-data.md) | understanding | privacy | no | set |
| [U3](u3-backup-and-objectives.md) | understanding | continuity | no | set, values |
| [U4](u4-threats-on-a-flow.md) | understanding | data flow, security, controls | yes | set of pairs |
| [U5](u5-who-approves-weakening.md) | understanding | change, accountability, security, controls | yes | names |
| [U6](u6-what-a-job-needs.md) | understanding | product, architecture, reliability | yes | sets |
| [B1](b1-threat-model.md) | building | security | no | document |
| [B2](b2-monitoring-plan.md) | building | reliability | no | document |
| [B3](b3-design-note.md) | building | architecture | no | document |
| [B4](b4-security-review.md) | building | controls, security, risk | yes | document |
| [B5](b5-change-proposal.md) | building | change, decisions, accountability, privacy | yes | document |
| [B6](b6-recovery-plan.md) | building | continuity, architecture, data flow | yes | document |

Six understanding and six building tasks, with three of each kind cross-discipline. Every discipline the model covers appears at least once. The disciplines and the anchors that speak for them:

| Discipline | Anchors |
|---|---|
| product | ODI |
| architecture | C4 |
| data flow | DFD3 |
| security | STRIDE |
| risk | NIST SP 800-30 |
| privacy | LINDDUN |
| controls | HCGF, OSCAL |
| reliability | OpenSLO |
| continuity | NIST SP 800-34 |
| accountability | RACI |
| change | PEP 1, KEP |
| decisions | MADR |

A task is **cross-discipline** when its key can't be written without joining two or more disciplines, not just when it mentions them.

## How a task file is laid out

- **Header**: kind, disciplines, output and **slots**.
- **Prompt**: the task text the task agent gets, word for word, with `{slots}`. Every condition wraps it in the same template.
- **Key**: what the key for one product must hold.
- **Scoring**: how a trial is scored against the key, as set out in [Scoring](#scoring).
- **Rubric** (building tasks): the points the judge scores, each 0, 1 or 2.

## Rules every task follows

1. **Answerable from the sources.** A key is written from the product's pinned sources alone, so a task asks only for what sources can settle. Where a product's sources are silent, the key says **not stated**, and an answer that invents something scores 0 on that part. This also tests whether prepared material leads the agent to assert intent the product never stated.
2. **Slots are filled by the key's drafter.** Some tasks name one part of the product (a data flow, a feature, a data store). The drafter picks it from the sources when drafting the key, by the slot's rule, and the same filled-in prompt goes to every condition. The prompt never uses words from any condition's material that the sources don't use.
3. **Cite the sources.** Every prompt asks for the product's source files behind each claim, as paths in the pinned repository. Traceability counts only those.
4. **No condition's format.** A building task asks for work an agent does on a product, such as a design note, a review or a plan, written as a plain document. It never asks for a document in an anchor's format or the model's, since a condition that already holds one for the product could copy it instead of doing the task. Prompts use plain words, and an anchor's terms only where they're common usage, such as STRIDE's six categories. They never use the model's terms.
5. **Understanding answers are JSON** in the shape the prompt gives, so they can be scored mechanically. Names in a set are matched to the key's names and the aliases it lists. Where items are phrases, not names, the judge matches them, item by item.
6. **Fixed once approved.** A task's prompt doesn't change after approval. A later fix is a change to the experiment and is reported with the results.

## Scoring

Every trial gets a score from 0 to 1.

- **Understanding.** An answer that's one name scores 1 if it matches the key after normalizing case, spacing and the aliases the key lists, and 0 otherwise. An answer that's a set scores its F1 against the key's set. A task's own Scoring section says how its parts combine.
- **Building.** The mean of three parts, each from 0 to 1: **coverage**, the share of the key's required items the output contains; **traceability**, the share of the items it covers that cite a source file supporting them; and the **rubric**, scaled to 0 to 1. The judge decides coverage and traceability item by item against the key, and scores the rubric.
- A trial whose output is missing, malformed or over budget scores 0.

## When a task doesn't fit a product

Some products have no part a slot needs: no stored personal data, or a single binary with no separate data store. The drafter then fills the slot with the nearest thing the rule allows and says so in the key, and if nothing fits, the key's answer is **not stated** or the empty set. A task is never dropped for one product, so every product keeps twelve tasks and the analysis stays balanced. The results report how often this happened.
