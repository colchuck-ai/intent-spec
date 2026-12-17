# B6: Recovering from the loss of one part

- **Kind:** building
- **Disciplines:** continuity, architecture, data flow
- **Output:** a Markdown document
- **Slots:** `{part}`: the part of a standard installation that holds the state users would most miss, usually the main data store. The drafter names it as in [U1](u1-containers.md)'s key.

## Prompt

In an installation of {product}, {part} has been lost and must be recovered. Write a recovery plan: what users can and can't do while it's down, which other parts are affected and how, what must have been backed up, the steps to restore it in order, how to check the restore worked, and what data is lost between the last backup and the failure. Cite the product's source files for every part, dependency, data location and command you mention.

## Key

- The parts that depend on `{part}` and what each loses, from the sources.
- The backup items needed to restore it, as in [U3](u3-backup-and-objectives.md)'s key.
- The restore steps the sources give (a documented restore procedure, a migration to run, a cache to clear), or **not stated**, in which case steps from how the product starts and stores data are acceptable.
- What's lost between backups: the state written to `{part}` that nothing else holds.

## Scoring

Coverage is the share of the key's dependent parts, backup items, required steps and lost state the output contains.

## Rubric

1. The steps are in an order that works: dependencies come back before what needs them.
2. The check after restoring would catch a bad restore.
3. The plan doesn't invent recovery objectives or procedures the product doesn't state, or marks them as proposed.
4. An operator could follow it without reading the sources.
