# ADR 0001 - Test candidate charts before publication

- Status: Accepted (Joel, 2026-12-22).
- Scope: Reusable Helm chart development and chart release evidence.
- Related: [Studio Booking ADR 0027](https://github.com/jhbutler-net/studio-booking-poc/blob/main/docs/adr/0027-separate-development-iteration-from-promotion.md) and [BareMetalK8s Argo CD ADR 0002](https://github.com/jhbutler-net/BareMetalK8s/blob/development/ArgoCD/adr/0002-isolate-working-branch-validation.md).

## Context

The Studio #56 and #19 exercises required repeated cross-repository reviews and live promotions. The existing chart 0.2.0 already supported independent workload rendering; [K8s-Charts #7](https://github.com/Joel-Butler/k8s-charts/pull/7) added targeted tests without changing its source or package. Joel approved synthetic working-branch testing and proportionate verification so development iterations can proceed before a consolidated release review.

## Options considered

- Publish and promote a reviewed chart for each integration iteration. This protects the published package but unnecessarily couples candidate development to release and environment approval.
- Test the working source and isolated candidate packages before publication. Use an owner-approved consuming test environment when actual reconciliation is required. Review and verify the final publishable source, package and index together.

## Decision

Use working-branch source and synthetic render fixtures for development. Run checks targeting changed manifest behaviour, including meaningful failure cases. When actual integration is required, supply the exact committed working-branch revision or isolated candidate package digest to the owner-approved test consumer using its permitted source mechanism. The consuming environment owns destination, reconciliation and authority. Never overwrite historical releases or advertise an unreviewed candidate as a published release.

For consolidated chart changes, retain lint, render-contract, source/archive/index integrity and versioning verification for affected chart releases. Reuse recorded verification for an unchanged source or package when applicable values, dependencies, test inputs and other conditions are unchanged. Rendering evidence verifies manifest behaviour; runtime evidence belongs to the consuming environment. Repeated invocations of an unchanged chart do not require new chart PRs or repeated publication.

At pickup, identify required source and chart contracts, consuming test scope if relevant, intended checks and expected cross-repository promotion steps. Flag repeated reviews, unrelated test suites, historical fixture reconstruction or serial environment merges that dominate validation, and propose consolidating tests in an approved working-branch environment.

## Limits and consequences

This ADR changes repository guidance, not the released charts, versioning rules, live deployment mechanisms or owner publication authority. [Contributor guidance](../README.md#working-branch-testing-and-proportionate-validation) describes the procedure. Move verification toward the shared CI end state: test output is evidence, owner merge to the chart release branch is approval, and issue/Actions/PR approval is the audit trail. Preserve exact package identity and link CI results; temporary local validation and tracking can be used until the workflow is established. The repository owner decides exceptions, including break-glass emergency discretion.
