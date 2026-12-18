# k8s-charts
Custom Helm Charts.
https://joel-butler.github.io/k8s-charts/


To add this repo:

```
helm repo add jbk8s https://joel-butler.github.io/k8s-charts/
```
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
