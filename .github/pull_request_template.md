## Change and scope

Explain what changed and link the issue or request. For a chart change, name
the affected chart and intended release version.

## Architecture checkpoint

- [ ] Routine change within the existing approved pattern (briefly identify it), or
- [ ] Significant change: link the Accepted ADR or canonical owner-approved decision covering the exact choice, including any approved deviation.

If the decision is still open, submit design only and keep the affected
implementation out of this PR. For build changes, separate source/revision, CI
platform, runner ownership/trust and placement, execution strategy, and release
promotion.

## Verification

Link the owner-approved core-path validation/deployment plan, Reviewer reductions and any material changes.

Identify the affected contract, agreed candidate test scope if relevant, and
any applicable earlier evidence reused with its unchanged inputs. Flag material
changes to the plan or disproportionate cross-repository approval steps. List
the commands, results and any checks not run. For chart changes, verify
source render and lint, the versioned archive, and the index as applicable.
Distinguish offline verification from publication and live deployment; neither
is implied by review of this PR.

## Owner review and merge

Record the exact final PR revision, applicable checks and supplementary findings. The designated owner independently validates and approves that revision and personally applies the merge into `master`. Changes require renewed owner review. Agents leave the PR open for the owner to merge.
