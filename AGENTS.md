# Repository guidance

Validate the workstation's global guidance and portable settings using the applicable [template context-delivery conventions](https://github.com/jhbutler-net/project-template/blob/main/.codex/README.md#context-delivery) or your own reviewed equivalent. Keep portable preferences in that baseline; chart-specific architecture, acceptance, publication and operational authority remain here.

Read the relevant chart README and the [contributor overview](README.md) before
planning or editing a chart. The chart repository publishes reusable packages;
each consuming environment owns its runtime configuration and rollout.

Follow [ADR 0001](adr/0001-test-candidate-charts-before-publication.md) and the [working-branch validation guide](README.md#working-branch-testing-and-proportionate-validation) for candidate development. At pickup, identify applicable tests and expected cross-repository gates. Flag repeated approvals, unrelated tests or re-proving unchanged chart behaviour; validate the consolidated candidate before publication.

Before costly validation, PR raise or deployment, obtain approval or reduction of the [core-path validation plan](README.md#approve-a-lightweight-core-path-validation-plan). For substantive work, the Codex [Reviewer role](.codex/agents/reviewer.toml) (or equivalent independent reviewer) challenges the test scope and deployment complexity before owner review. In Codex, select Sol 6.2 Medium for routine review and Astra 6.3 High for material security/trust/shared infrastructure risk; verify the actual selection. Review remains advisory.

## Authority and review

The designated owner personally reviews the final PR revision and applies every merge to `master`, the chart repository's owner-controlled release baseline. Agents work on topic branches and must never merge or commit directly to `master`, enable auto-merge or a merge queue, or bypass protections. Discuss material unresolved design choices first, implement and test within the agreed scope with minimal owner involvement, then raise authorised PRs together for consolidated owner review. This follows the applicable [project template conventions](https://github.com/jhbutler-net/project-template/tree/dc6dc118766f82ec163aa4e4983918914ef0827c).

## Architecture checkpoint at pickup

Before delegating or implementing work that makes a significant architectural
choice, identify the choice and link the exact Accepted ADR or owner-approved
platform standard that covers it. The parent task is responsible for the gate;
do not let a worker choose a new platform or operating model by default.

A significant choice changes a chart's deployment or support contract, including
resource/reconciler ownership, networking or TLS, credentials or trust, data
retention or migrations, workload topology, or the build/CI/publishing path.
For build changes, assess the source and exact revision, CI platform, runner
ownership/trust and placement, native versus cross-build or emulation, and
release promotion separately. Approval of one does not settle the others.

When there is no covering decision, present the options, recommendation,
trade-offs, scope limits and verification plan to the owner. Keep the affected
implementation paused until the owner explicitly agrees and the decision is
recorded in an Accepted ADR or canonical platform guidance. Read-only discovery
and unrelated authorised work may continue. If a blocker or new evidence would
require departing from the approved approach, reopen the checkpoint before
changing course. A routine fix or chart update within an approved pattern does
not need a new ADR.

Link the covering decision and the relevant CI Actions results in the PR. The desired development end state is CI test output as evidence, owner merge to the protected chart release branch as approval, and issue/Actions/PR approval as the audit trail. Local validation and proportionate temporary tracking may support the transition to CI. Avoid repository test reports and routine additional approval gates. The owner sets repository-specific rules and may override the process in a break-glass emergency; record the owner decision in the existing audit trail. Workflow permissions, passing tests, a draft PR and approval of a
chart package are not authority to publish independently or deploy to a
consuming cluster. Follow the chart repository's versioning and release
process and the consuming owner's separate rollout authority.

For explicitly requested post-merge closeout, use [charts-closeout](.agents/skills/charts-closeout/SKILL.md). Require a bounded read-only Librarian documentation audit before cleanup and final handoff.
