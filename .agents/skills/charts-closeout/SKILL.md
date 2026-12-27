---
name: charts-closeout
description: Close out owner-merged chart work on explicit request, reconciling documentation with verified PR state using a read-only Librarian subagent.
---

# Close out merged chart work

Use only after the owner has merged; resolve the exact PR, repository, canonical base (`master`), linked issue (if any) and applicable authority from [AGENTS.md](../../../AGENTS.md). Assign a read-only Librarian subagent using the [Librarian role](../../../.codex/agents/librarian.toml); routine documentation reconciliation uses Luna Low. Closeout does not grant merge, release, deployment, cleanup or architecture authority.

## Verify completion

- Confirm the PR is merged to the intended base and its merge commit is on the current remote base. Record final head, merge revision, actual evidence and remaining limitations; distinguish source merge, validation, immutable release and runtime state. Do not mark incomplete acceptance as done. Correct stale evidence with a dated record without rewriting history.
- Read [publishing guidance](../../../README.md#publishing-chart-changes) and the [candidate chart ADR](../../../adr/0001-test-candidate-charts-before-publication.md) and the related canonical docs. Preserve existing owner approvals and applicable release or operational gates.

## Librarian documentation audit

- After verifying the merge, assign a read-only Librarian subagent to inspect the merged diff on the current canonical base, accepted scope and decisions, linked issue and deferred acceptance items, and affected documentation. Include the owning repository's merged guidance for cross-repository dependencies; limit the review to affected documents and direct inbound/outbound references, not a whole-repository audit.
- Check affected ADRs, Markdown, README files, runbooks, acceptance plans, journals, indexes and agent guidance against the merged changes and actual evidence. Verify direct file links and heading anchors. Flag obsolete commands, planned work now completed, removed or deferred scope, unsupported claims, missing evidence links, conflicting requirements or ownership, and superseded guidance. Preserve dated historical evidence and identify its current replacement.
- Report the examined revision and scope, each discrepancy's exact file and line/heading, evidence, proposed correction and whether it misstates the current contract or is minor. Record unavailable evidence and an explicit no-findings result when appropriate. If the Librarian role is unavailable, disclose that and perform the same bounded audit directly.
- The orchestrator waits for and verifies the findings before cleanup or declaring completion. Correct authorised in-scope factual discrepancies in a consolidated isolated-branch, owner-reviewed PR; do not rewrite accepted architecture, scope, criteria or priority without owner approval. Agree deferrals with the owner and link unresolved findings to verified backlog items. An unresolved operating-contract discrepancy blocks closeout unless explicitly accepted for deferral.
- Recheck merged corrections and affected direct links before declaring documentation current. A correction-only follow-up needs only a focused recheck of the original findings and any newly affected references, not a repeated full audit or validation run. Record the Librarian result, evidence and outstanding tracked findings in the handoff. No automatic rebuild, test suite, deployment or publication is implied.
- For changed charts, reconcile chart README, values examples, ADRs and documented package/version with the actual merged chart and verified publication state. Distinguish working-branch candidates, published immutable packages and consumer-selected releases. Check direct consumer guidance only where relevant and accessible; never infer a rollout from a chart merge.

## Safe handoff

- After reconciling documentation, recheck the PR and relevant accepted criteria, linked issue and actual project/release state. Report what landed, the Librarian result, any corrections and tracked gaps, evidence links, and decisions still needed. Inform materially affected dependants only with appropriate authority; avoid duplicate notes.
- The chart repository owns package content; consumer environments own their configuration, rollout and actual deployment evidence. Do not package, republish or deploy as part of documentation closeout.
- Preserve unrelated work, historical evidence, shared resources and any newer or dependent changes. Clean up only attributable idle resources with the repository's existing explicit authority. If uncertain, preserve and report. Reruns are no-ops when no affected state has changed.
