# Studio Booking preview chart

Chart version 0.1.0 packages the independently built Studio Booking Rust API
and React/Node UI as separate Deployments, ClusterIP Services and unprivileged
ServiceAccounts. It is for a private prototype with synthetic data. The
application repository owns the executable images and the preview migration and
seed runner. The environment repository owns the private Gateway routes,
verified backend TLS, Cloudflare Access provisioning, Cilium enforcement,
CNPG database, migration/seed Jobs and Secret/CA provisioning.

## Inputs

Use a reviewed environment values file. The chart intentionally refuses to
render enabled components with unset required inputs or unpinned images.
Supply both image references from the same reviewed Studio Booking revision,
with a versioned tag and immutable digest for each registry manifest. Confirm
the required architecture support separately. The chart's only bundled values
are safe runtime defaults and empty release-specific references.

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
| `api.image` and `ui.image` | `repository`, explicit reviewed `tag`, and `digest` (full `sha256:…`). |
| `api.tls.host`, `ui.tls.host` | Internal Service DNS names to verify in TLS certificates. The UI uses `api.tls.host` for both its connection target and the TLS identity of the upstream API, independently from the original tenant HTTP Host. The UI probe verifies `ui.tls.host`. |
| `api.tls.secretName`, `ui.tls.secretName` | Existing TLS Secrets, each providing `tls.crt` and `tls.key`, mounted read-only with group read access. |
| `api.tls.caConfigMapName`, `ui.tls.caConfigMapName` | Existing public CA ConfigMaps containing `ca.crt`. The UI also receives the API CA. |
| `ui.access.issuer`, `ui.access.fernAudience`, `ui.access.pebbleAudience` | Required HTTPS Cloudflare Access team origin (`https://<team>.cloudflareaccess.com`) and distinct 64-character lowercase hex application audiences. The UI origin gate is enabled unconditionally; the Fern alias, if enabled, uses the Fern audience. |
| `api.database.host`, `api.database.name` | Verified CNPG RW Service TLS hostname, and fixed preview database `studio_preview`. |
| `api.database.credentialsSecretName` | Existing runtime basic-auth Secret, with `username` and `password` keys for the API login. |
| `api.database.caSecretName` | Existing CNPG CA Secret containing `ca.crt`. |
| `imagePullSecrets` | Optional list of names of existing registry pull Secrets, e.g. `[{name: registry-reader}]`. |
| `api.enabled`, `ui.enabled` | Enable each component separately for deployment and rendering. Both default to true. The UI still requires the API TLS identity and CA values when deployed independently. Coordinate staged changes through the reviewed environment controller. |
| `api.resources`, `ui.resources` | CPU and memory requests and limits. The defaults are initial prototype sizing and must be reconciled against actual capacity and observed runtime. |

The chart renders neither Secret data nor credential stores. The private key
files use mode `0440` and their owning Pod's `fsGroup` provides runtime read
access. The runtime uses a non-root UID matching each image, a read-only root
filesystem, the default seccomp profile and no Linux capabilities. Each container
receives only the credentials needed for its own role. UI requests cannot use
plaintext local mode, and the API always uses verified database TLS.

The API has exactly one replica with a Recreate strategy because its scope keys
and fictional sessions are process-local. An API replacement retires those
sessions. The API's verified exec probes contact its loopback HTTPS listener and
readiness checks the runtime role's live database connection. The UI's verified
exec probes check its own loopback HTTPS health endpoint independently from the
API; projected certificate and CA updates take effect on controlled workload
replacement. Verify the protected reviewer entry point separately. A ready Pod
does not establish either external reviewer authorization or origin-path TLS.

## Offline validation

Run these from the chart repository root. The source checkout's
`examples/render-only.yaml` provides illustrative, unavailable image digests
and reserved hostnames for render verification. It is excluded from the release
archive and must never be used as a deployment input.

```sh
helm lint studio-booking -f studio-booking/examples/render-only.yaml
helm template studio-booking studio-booking --namespace studio-booking-preview -f studio-booking/examples/render-only.yaml
uv run --script scripts/test-studio-booking-chart.py
uv run --script scripts/check-chart-release.py studio-booking
```

The environment's own reviewed values must also be rendered and diffed before
an authorized rollout. The chart only runs the workloads. Its environment's
separate controller and operator handoff own traffic withdrawal, data retention,
migration ordering, image approval and runtime acceptance.
