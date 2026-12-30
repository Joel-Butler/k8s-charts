# k8s-charts
Custom Helm Charts.
https://joel-butler.github.io/k8s-charts/


To add this repo:

```
helm repo add jbk8s https://joel-butler.github.io/k8s-charts/
```
## Contributor overview

Use the [architecture checkpoint](AGENTS.md#architecture-checkpoint-at-pickup)
before handing work to a worker or implementing a significant change. Reuse an
accepted design when it covers the exact choice. If a chart would change who
owns a resource, how a consuming environment deploys it, or where and how its
release artifacts are built, agree the design with the owner first and link the
record in the PR. Routine work within an approved pattern does not need a new
architecture record.

## Approve a lightweight core-path validation plan

Before investing in new test suites or costly acceptance runs, propose a
brief plan at pickup. **The owner approves or reduces that plan before
substantial new test construction or costly runs, PR raise or deployment.** For meaningful implementation or live integration, ask
the Reviewer to challenge the proposed scope before presenting it to the
owner; use the same Reviewer for the consolidated result when practical.
For routine documentation/configuration work, a one-line plan and a brief
review suffice. An explicit owner-approved plan may cover both stages;
do not seek a second approval for the same unchanged scope.

Record in the issue or task handoff, not a new report:

- The core purpose and smallest successful user/operator path that proves it.
- The few necessary checks, including mandatory contract/security checks and
  a meaningful failure/containment check where risk requires it; identify
  which existing evidence can be reused, which checks are local/CI/live,
  and why each new check is necessary.
- If deployment is applicable, the smallest existing authorised delivery
  path, exact intended target, essential health/functional readback and safe
  rollback/cleanup. Otherwise say not applicable.
- Rough elapsed time, owner interventions, builds/reconciliations and the
  [explicit stopping condition](#representative-validation-stopping-condition).

Do not broaden a first acceptance to every possible usage, speculative
edge case, recovery variant or historical fixture merely because it can be
tested. Use existing targeted tests; exercise a representative real path
once, and reuse unchanged evidence. Keep optional work out of the critical
path. Never omit a required acceptance criterion, mandatory CI/release gate,
or a safety, access, data-integrity or rollback check essential to the change;
if a requirement itself is excessive, present the trade-off for an explicit
scope change through the applicable owner/decision process. Do not quietly
waive it or label a missing check passed.

Revisit with the owner if a new or materially larger suite, repeated recovery,
additional deployment step, cost or risk exceeds the agreed boundary. Stop
at the concrete blocker rather than building an elaborate workaround.
Routine targeted fixes and reruns within the approved plan need no new plan
approval. Before raising a PR or deploying, link the owner-approved plan and
link the relevant CI Actions results and identify material local-only checks or gaps; approval of validation
scope is not merge, publication or operational authority. Existing exact
revision and deployment approvals still apply.

For chart changes, prefer a single affected chart and representative synthetic values, with the existing lint/render and source/archive/index checks where applicable. Test the actual consuming environment only when the changed contract requires it; do not package or deploy speculative consumer combinations. The chart owner approves publication and the consuming owner separately approves any rollout.

The intended end state is documented in [AGENTS.md](AGENTS.md). Start with local validation and proportionate tracking while the pipeline is built, then move repeatable chart checks to CI. Evidence is CI test output; approval is the owner merge to the protected release branch; the audit trail is issue, Actions and PR approval. Keep the chart archive and index as release inputs, and link CI output instead of committing duplicate reports. The repository owner may set exceptions and exercise owner-only break glass. The consuming environment retains its own approved rollout authority.

## Representative validation stopping condition

**Stopping condition.** Stop validation when the agreed representative outcomes pass on the consolidated candidate with valid reused evidence, or hand back at a concrete blocker. Reuse evidence only when relevant inputs and target assumptions are unchanged; after a correction, rerun only affected checks and applicable mandatory gates. Do not add cases, rebuilds, environments or repeat proven operations unless a specific unresolved material risk could change the merge or deployment decision. Seek owner direction before materially widening the agreed plan. Defer optional lifecycle variants, edge cases and repeated fault injection to the appropriate upstream backlog. Never quietly waive required acceptance, security, isolation, data integrity, safe recovery or release checks; resolve gaps or obtain an explicit permitted owner decision. If a test leaves an unresolved resource or operation, preserve a safe state and track attributable cleanup/recovery separately rather than extending validation. Preserve required cleanup and release blockers. A status update alone is not a stopping point.

## Working-branch testing and proportionate validation

Apply [ADR 0001](adr/0001-test-candidate-charts-before-publication.md). Agree
the chart behaviour to demonstrate, the test boundary, relevant checks and
expected owner/consumer coordination at pickup. Iteratively lint and render
the affected chart on its working branch with stable synthetic fixture values.
Exercise a meaningful failure case where applicable. When actual integration
is necessary, use an exact candidate commit or isolated package digest in the
consuming environment's owner-approved working-branch test scope.

Review the consolidated chart before publication. Run the applicable lint,
render and source/archive/index release checks for affected chart changes.
If a consumer changes only its selection, environment values or operation,
reuse unchanged chart evidence when the relevant contract and inputs still
match; the consumer verifies its changed render or actual outcome. Retain
historical evidence at its original tested revision. Do not create a chart PR,
repackage a published version or rerun unrelated suites solely to exercise a
consumer operation.

If repeated reviews, serial promotion gates, duplicated checks or fixture
maintenance dominate the original test objective, surface the remaining
acceptance gap and estimated coordination cost. Propose a narrower test or
consolidated candidate review. Discuss material scope or authority changes
with the owner; routine iteration within an approved boundary remains free
of additional approval gates.

See the [chart decision journal](adr/README.md) for accepted decisions.

For Studio's isolated Dev/UAT consumer, the [platform iteration contract](https://github.com/jhbutler-net/BareMetalK8s/blob/development/ArgoCD/adr/0006-trust-isolated-iteration-and-share-candidate-cleanup.md) permits exact working Git chart revisions and retains consumer-owned namespace, credentials and reconciliation authority. The synthetic-access [chart candidate #10](https://github.com/Joel-Butler/k8s-charts/pull/10) contains the source and reviewed release preparation; the [Studio acceptance handoff](https://github.com/jhbutler-net/studio-booking-poc/blob/main/docs/candidate-iteration-acceptance.md) records the actual selected revision and outcomes. Routine Dev/UAT iteration does not publish chart packages or require a chart release PR for an unchanged candidate.

## Offline chart render tests

Use the shared render-contract runner when adding a chart or changing chart
behaviour. Existing deployed connectivity hooks (run with `helm test`) and
source/archive/index release checks remain part of their respective workflows.

Each chart's offline suite lives outside its package:

- `tests/<chart>/values.yaml` contains synthetic render-only configuration.
- `tests/<chart>/test_render.py` declares the Helm release name and namespace
  and defines `check(render)` with chart-specific assertions.

During iteration the runner can execute the contract directly against working
source using `--candidate`, without a versioned archive. At final release review,
the default mode executes the same contract against source and the versioned
archive in `docs/`, then compares their rendered documents. Use
`render.manifests(*overrides)` for parsed YAML, and
`render.reject(*overrides, expected="diagnostic")` to check invalid input.
Overrides use Helm's `--set` syntax; pass `fixture=False` to render its defaults.

For example, a contract can assert that its Service uses ClusterIP:

```python
RELEASE_NAME = "my-chart"
NAMESPACE = "render-test"


def check(render):
    resources = render.manifests()
    service = next(doc for doc in resources if doc["kind"] == "Service")
    assert service["spec"]["type"] == "ClusterIP"
```

Use reserved example hostnames, illustrative image references and synthetic
Secret names. Do not put real runtime configuration or credentials in test
fixtures. The tests run locally with Helm and the same pinned Python/PyYAML
tooling as the release checker.

From the repository root, lint the source with synthetic values and run its
registered candidate contract:

```sh
helm lint studio-booking -f tests/studio-booking/values.yaml
uv run --script scripts/test-chart-render.py --candidate studio-booking
```

Iterate locally or from the exact approved repository source until the candidate
outcome is proved. Prepare the versioned archive and index for the consolidated
release change; publish only through the reviewed merge. The final checks are:

```sh
helm lint studio-booking -f tests/studio-booking/values.yaml
uv run --script scripts/test-chart-render.py studio-booking
uv run --script scripts/check-chart-release.py studio-booking
```

Pass multiple chart names to test selected contracts, or omit the names to
test all registered contracts. Add coverage to existing charts as their
behaviour changes. Offline renders establish manifest behaviour; the owning
environment's separate deployment checks establish live connectivity and
runtime acceptance.

## Publishing chart changes

GitHub Pages serves the `docs/` directory on `master`. Chart source and
its archive/index entry must be reviewed together. Use a new chart version
when changing the source; never overwrite an existing published archive.

For example, after reviewing the source changes for a chart:

```sh
(
  set -eu
  chart=mariadb
  version=0.4.4
  archive="$chart-$version.tgz"
  temp_dir="$(mktemp -d)"
  trap 'rm -rf "$temp_dir"' EXIT
  test ! -e "docs/$archive" # refuse to overwrite a published version
  helm package "$chart" --destination "$temp_dir"
  test -f "$temp_dir/$archive" # verify the expected version was packaged
  helm repo index "$temp_dir" --merge docs/index.yaml
  cp "$temp_dir/$archive" docs/
  cp "$temp_dir/index.yaml" docs/
)
```

This refuses to overwrite an existing archive, merges the new index entry
with the historical index, copies the new files, and cleans up the scratch
directory. Review the changes and verify the source, archive content, and
index metadata and digest before proposing the commit:

```sh
uv run --script scripts/check-chart-release.py mariadb
```

Use one or more chart directory names to check all affected source releases.
Do not republish a different package for a version already used by a
cluster. Recover its original chart content and verify provenance first.

For issue #2, the Wiki.js 2.2.1 and MariaDB 0.4.4 candidates correspond to
Git sources `0daf380225538766c2511f8da7e38d7e2c053a08` and
`3af0fb9ce68ede7069c5dbec2f44867eee5a596a`, respectively. The MariaDB source
change is carried forward without modifying its existing version.
Before publishing either candidate, compare its embedded chart content
with the corresponding live Helm release under the owner's approved
read-only verification procedure. This is particularly important for
Wiki.js, where live routing and image configuration differ from the
source's defaults. Approval of these packages does not deploy workloads.
