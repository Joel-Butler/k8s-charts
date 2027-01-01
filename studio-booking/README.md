# Studio Booking preview chart

Chart version 0.8.0 packages the independently built Studio Booking Rust API
and Rust static frontend as separate Deployments, ClusterIP Services and unprivileged
ServiceAccounts. It is for a private prototype with synthetic data. The owner-approved [ADR 0023](https://github.com/jhbutler-net/studio-booking-poc/blob/abb922b54efef8b2363a24cf0301d4fda6e352e8/docs/adr/0023-choose-a-runtime-for-compiled-frontend-assets.md) defines the independently secured origins and Gateway routing. The
application repository owns the executable images and the preview migration and
seed runner. The environment repository owns the private Gateway routes,
verified backend TLS, Cloudflare Access provisioning, Cilium enforcement,
CNPG database, migration/seed Jobs and Secret/CA provisioning.

## Inputs

Version 0.2.0 changes the values contract. Move the former `ui.access` fields to the single top-level `access` mapping. Select only independently gated Rust images matching the new chart and route configuration.

Use a reviewed environment values file. The chart intentionally refuses to
render enabled components with unset required inputs or unpinned images.
For the first release, supply the two workload image references and the
separately managed migration image reference from the same reviewed Studio
Booking revision, with a versioned tag and immutable digest for each registry manifest. Confirm
the required architecture support separately. The chart's only bundled values
are safe runtime defaults and empty release-specific references.
The environment's reviewed UI-only promotion mode may select a new UI source
and digest while preserving the active API reference, migration identity and
all other values after exact mixed-image compatibility checks.

Names depend on the Helm release name. For release `studio-booking` the UI
Service is `studio-booking-ui:4173` and API Service is
`studio-booking-api:8080`. Both use TCP/HTTPS. Their stable selectors include
`app.kubernetes.io/name=studio-booking`,
`app.kubernetes.io/instance=studio-booking` and the `ui` or `api` component
label. ServiceAccounts have those same respective names and disable API token
automount, as do the Pods themselves.

| Values | Purpose |
| --- | --- |
| `hosts.fern`, `hosts.pebble`, `hosts.fernAlias` | Explicit studio hostname mapping. The first two are required and the alias is optional. Any names supplied must be distinct, fully qualified lowercase DNS names. Both workloads receive the same values. |
| `hosts.fernStaff`, `hosts.pebbleStaff`, `access.fernStaffAudience`, `access.pebbleStaffAudience` | Optional paired secure staff origins and distinct Access audiences. Set all four together to enable split origins. Every supplied hostname and audience must be distinct. Both workloads receive the same mapping. |
| `api.image` and `ui.image` | `repository`, explicit reviewed `tag`, and `digest` (full `sha256:…`). |
| `api.tls.host`, `ui.tls.host` | Internal Service DNS names to verify in TLS certificates. Each origin’s probe verifies its own TLS host. The Gateway verifies each Service independently while preserving the original tenant HTTP Host. |
| `api.tls.secretName`, `ui.tls.secretName` | Existing TLS Secrets, each providing `tls.crt` and `tls.key`, mounted read-only with group read access. |
| `api.tls.caConfigMapName`, `ui.tls.caConfigMapName` | Existing public CA ConfigMaps containing `ca.crt`. Each workload receives its own probe trust bundle. |
| `access.issuer`, `access.fernAudience`, `access.pebbleAudience` | Required HTTPS Cloudflare Access team origin (`https://<team>.cloudflareaccess.com`) and distinct 64-character lowercase hex application audiences. Both origin gates receive this single configuration and are enabled unconditionally; the Fern alias, if enabled, uses the Fern audience. In split-origin mode, the two staff audiences must also be distinct from both public audiences. Configure exact Gateway routes, DNS, Tunnel rules and Access applications in the consuming environment before activating the split. See [Studio ADR 0034](https://github.com/jhbutler-net/studio-booking-poc/blob/main/docs/adr/0034-isolate-tenant-marketing-from-staff-interfaces.md). Legacy values without staff origins retain compatibility mode with platform-controlled content only. |
| `api.database.host`, `api.database.name` | Verified CNPG RW Service TLS hostname, and fixed legacy preview database `studio_preview`. Managed API startup resolves the actual business database through control state. |
| `api.database.credentialsSecretName` | Existing runtime basic-auth Secret, with `username` and `password` keys for the API login. |
| `api.database.caSecretName` | Existing CNPG CA Secret containing `ca.crt`. |
| `imagePullSecrets` | Optional list of names of existing registry pull Secrets, e.g. `[{name: registry-reader}]`. |
| `upgrade.enabled`, `upgrade.releaseId`, `upgrade.apiRestartId` | Opt-in managed private-preview mode, authorized common release identity and operation-bound API restart SHA-256 marker. Defaults leave the existing chart behavior intact. |
| `suspend` | Boolean, default false. True keeps the enabled workload resources and sets both Deployments to zero replicas for Git-managed maintenance. |
| `api.creationSuspended` | Boolean, default false. For registered synthetic efforts with dispatcher-owned API replica count, create the API Deployment at zero replicas. UI replicas remain independent. |
| `api.authentication` | API staff authentication. Default `mode: fixture` has no auth Secret references. Password mode requires either the registered synthetic checkpoint effort or the private preview namespace and the corresponding two exact independent Secret names. |
| `api.enabled`, `ui.enabled` | Enable each component separately for deployment and rendering. Both default to true. Coordinate staged changes through the reviewed environment controller. |
| `api.resources`, `ui.resources` | CPU and memory requests and limits. The defaults are initial prototype sizing and must be reconciled against actual capacity and observed runtime. |

For private synthetic Dev/UAT only, select `access.mode=synthetic-iteration` in a registered `iteration-<UUIDv4>` namespace, with `access.issuer` set to its exact `https://studio-iteration-issuer.<namespace>.svc.cluster.local` Service and `access.issuerCaConfigMapName=studio-iteration-access-ca`. Both origins receive the dedicated read-only issuer CA and explicit synthetic mode, while the default `cloudflare` mode uses its existing public trust. See [Studio ADR 0029](https://github.com/jhbutler-net/studio-booking-poc/blob/main/docs/adr/0029-use-an-isolated-synthetic-access-issuer.md). Version 0.3.0 includes this synthetic mode. Dev/UAT can select an exact working Git revision; consuming environments retain independent release and rollout authority.

The chart renders neither Secret data nor credential stores. The private key
files use mode `0440` and their owning Pod's `fsGroup` provides runtime read
access. The runtime uses a non-root UID matching each image, a read-only root
filesystem, the default seccomp profile and no Linux capabilities. Each container
receives only the credentials needed for its own role. Both origins use certificate-verified HTTPS; the API always uses verified database TLS. The frontend receives no database or API upstream configuration.

Version 0.4.0 adds API-only creation suspension for the protected hosted checkpoint contract in [Studio ADR 0032](https://github.com/jhbutler-net/studio-booking-poc/blob/main/docs/adr/0032-use-agent-callable-hosted-development-checkpoints.md). The opted-in effort Application owns every other workload field; the platform dispatcher owns the existing API replica count and activates it after schema and data verification. The global `suspend` value still renders both Deployments at zero.

Version 0.5.0 supports owner-approved password authentication for a registered
synthetic checkpoint effort only ([Studio #20](https://github.com/jhbutler-net/studio-booking-poc/issues/20),
[platform #539](https://github.com/jhbutler-net/BareMetalK8s/issues/539)).
The consuming platform generates stable independent 32-byte lowercase hex
values in two existing effort-scoped Secrets, `studio-iteration-auth-environment`
and `studio-iteration-auth-activation`, each with the key `token`.
Set `api.authentication.mode: password` and the corresponding
`environmentSecretName` and `activationSecretName`. The chart enforces the registered namespace naming pattern, synthetic Access,
API creation suspension and exact Secret names. The platform verifies actual
registration. The chart delivers the references only to the API. Fixture remains explicit by default. Password mode preserves
anonymous synthetic customer booking and the private Access gate.
No raw credentials are included in Helm values.

Version 0.6.0 additionally permits explicit password mode in the private
`studio-booking-preview` namespace with Cloudflare Access and
`api.creationSuspended: false` ([Studio #112](https://github.com/jhbutler-net/studio-booking-poc/issues/112),
[platform #549](https://github.com/jhbutler-net/BareMetalK8s/issues/549)).
Use `studio-preview-auth-environment` and `studio-preview-auth-activation`
as the two Secret names, each with key `token`. The consuming platform
provisions and owns these Secrets. The chart delivers the references to the
API only. The default remains fixture mode, and API and UI enablement remain
independent. The preview and synthetic Secret references cannot be interchanged.
The platform owns Access policies and private routes.

When active, the API and UI each have exactly one replica. The API uses the
Recreate strategy because its scope keys and fictional sessions are
process-local. An API replacement retires fictional sessions; password sessions survive
ordinary API replacement against the same database incarnation. A newly restored
database OID retires previous password session and reset authorizations before readiness. The API's verified exec probes contact its loopback HTTPS listener and
readiness checks the runtime role's live database connection. The frontend’s Rust executable
probes check its own loopback HTTPS health endpoint independently from the
API; projected certificate and CA updates take effect on controlled workload
replacement. Verify the protected reviewer entry point separately. A ready Pod
does not establish either external reviewer authorization or origin-path TLS.

For owner-approved maintenance, commit `suspend: true` in the environment
values and let Argo synchronize both Deployments to zero replicas. The
suspended Deployments use sync wave `-110` so quiescence can occur before
later infrastructure health gates. Confirm the old pods have terminated
before database backup, reset or recovery. The environment renderer omits
the desired verify, migrate and seed Jobs while suspended. The retained Jobs
remain available as evidence. Confirm any active database Jobs have finished
before backup, reset or recovery. Resuming selects the reviewed attempt again. Keep reviewer traffic
disabled until the required recovery, migration and access checks pass.

## Managed development upgrades

[Studio ADR 0039](https://github.com/jhbutler-net/studio-booking-poc/blob/main/docs/adr/0039-own-upgrades-and-recovery-in-studio.md) establishes the application-owned lifecycle. Opt in only after the consuming environment has reviewed and provisioned its control database, Secrets and private validation network rules. Managed mode is limited to the existing Cloudflare Access serving preview namespace and password-mode API. The chart retains the existing API/UI resources and TLS identities.

The API receives a distinct read-only control credential from `studio-preview-upgrade-control-reader` (username/password), uses the fixed control database `studio_control`, and selects the business database by the control record at startup. The existing `STUDIO_DB_NAME=studio_preview` setting remains static. Each component receives only its own validation token from `studio-preview-upgrade-api-validation` or `studio-preview-upgrade-ui-validation` (token key). Neither receives the coordinator's control writer or database worker credentials.

The existing ClusterIP Services expose an additional named HTTPS validation port, 8081 for API and 4174 for UI. They use their established Service DNS names and certificate identities. The consuming platform must restrict those ports to the coordinator's authenticated workload and keep Gateway routes on the existing public ports. The chart does not provision that policy or any Secret values.

Set `upgrade.audit.enabled=true` only on the managed API values after provisioning the dedicated `studio-preview-upgrade-audit-client` Secret (`username` and `password`) and the independent audit schema in `studio_control`. The chart supplies the four `STUDIO_AUDIT_*` settings to the API alone, with direct client IP capture fixed to false for hosted traffic. Other chart renders retain their existing environment contract. The consuming environment owns credential generation, database privileges and verified ingress under [Studio ADR 0042](https://github.com/jhbutler-net/studio-booking-poc/blob/main/docs/adr/0042-keep-audit-history-outside-business-recovery.md) and [BareMetalK8s #611](https://github.com/jhbutler-net/BareMetalK8s/issues/611).

The protected deployment adapter supplies the common release identity and changes the operation-bound API Pod template restart annotation when Studio selects a verified recovery database, even if the API image digest is unchanged. The API reads the new control selection when it starts. Routine managed maintenance uses Studio's admission state; the existing suspend mode remains available for the reviewed first transition.

## Offline validation

Run these from the chart repository root using its shared offline render
convention. The repository-side `tests/studio-booking/values.yaml` fixture uses
illustrative, unavailable image references and reserved hostnames. The same
contract runs against the source and packaged chart. Keep these test values out
of deployment configuration.

```sh
helm lint studio-booking -f tests/studio-booking/values.yaml
uv run --script scripts/test-chart-render.py studio-booking
uv run --script scripts/check-chart-release.py studio-booking
```

The environment's own reviewed values must also be rendered and diffed before
an authorized rollout. The chart only runs the workloads. Its environment's
separate controller and operator handoff own traffic withdrawal, data retention,
migration ordering, image approval and runtime acceptance.
