#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML==6.0.3"]
# ///
"""Offline render checks for the Studio Booking synthetic preview chart."""

import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CHART = ROOT / "studio-booking"
VALUES = CHART / "examples/render-only.yaml"


def helm_render(*overrides, chart=CHART, fixture=True):
    command = ["helm", "template", "studio-booking", str(chart),
               "--namespace", "studio-booking-preview"]
    if fixture:
        command += ["--values", str(VALUES)]
    for override in overrides:
        command += ["--set", override]
    return subprocess.run(command, capture_output=True, text=True)


def rendered(*overrides, chart=CHART):
    result = helm_render(*overrides, chart=chart)
    assert result.returncode == 0, result.stderr
    return [doc for doc in yaml.safe_load_all(result.stdout) if doc]


def reject(*overrides, fixture=True, expected):
    result = helm_render(*overrides, fixture=fixture)
    assert result.returncode != 0
    assert expected in result.stderr, result.stderr


def verify_resources(documents):
    index = {(doc["kind"], doc["metadata"]["name"]): doc for doc in documents}
    assert len(index) == len(documents) == 6
    for component, port, uid, digest in (
        ("api", 8080, 65534, "1" * 64),
        ("ui", 4173, 1000, "2" * 64),
    ):
        name = f"studio-booking-{component}"
        deployment = index["Deployment", name]["spec"]
        service = index["Service", name]["spec"]
        account = index["ServiceAccount", name]
        pod = deployment["template"]["spec"]
        labels = deployment["template"]["metadata"]["labels"]
        assert deployment["replicas"] == 1
        assert service["type"] == "ClusterIP"
        assert service["selector"] == deployment["selector"]["matchLabels"] == labels
        assert labels == {
            "app.kubernetes.io/name": "studio-booking",
            "app.kubernetes.io/instance": "studio-booking",
            "app.kubernetes.io/component": component,
        }
        assert service["ports"] == [{"name": "https", "targetPort": "https",
                                     "port": port, "protocol": "TCP"}]
        assert account["automountServiceAccountToken"] is False
        assert pod["automountServiceAccountToken"] is False
        assert pod["serviceAccountName"] == name
        assert pod["securityContext"] == {
            "runAsNonRoot": True, "runAsUser": uid, "runAsGroup": uid,
            "fsGroup": uid, "seccompProfile": {"type": "RuntimeDefault"},
        }
        assert len(pod["containers"]) == 1
        container = pod["containers"][0]
        assert container["image"].endswith(f":render-check@sha256:{digest}")
        assert container["ports"] == [{"name": "https", "containerPort": port}]
        assert container["securityContext"] == {
            "allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True,
            "capabilities": {"drop": ["ALL"]},
        }
        for kind in ("requests", "limits"):
            assert set(container["resources"][kind]) == {"cpu", "memory"}
        env = {entry["name"]: entry for entry in container["env"]}
        assert len(env) == len(container["env"])
        assert env["STUDIO_LOCAL_DEV"]["value"] == "false"
        assert env["STUDIO_ALLOW_INSECURE_LOCAL_HTTP"]["value"] == "false"
        assert env["STUDIO_FERN_HOST"]["value"] == "fern.example.invalid"
        assert env["STUDIO_PEBBLE_HOST"]["value"] == "pebble.example.invalid"
        assert "STUDIO_FERN_ALIAS_HOST" not in env
        assert env["STUDIO_API_HOST"]["value"] == (
            "studio-booking-api.studio-booking-preview.svc.cluster.local"
        )
        volumes = {volume["name"]: volume for volume in pod["volumes"]}
        mounts = {mount["name"]: mount for mount in container["volumeMounts"]}
        assert set(volumes) == set(mounts)
        assert all(mount["readOnly"] for mount in mounts.values())
        tls = volumes[f"{component}-tls"]["secret"]
        assert tls["defaultMode"] == 0o440
        assert tls["items"] == [{"key": "tls.crt", "path": "tls.crt"},
                                {"key": "tls.key", "path": "tls.key"}]
        assert tls["secretName"] == f"{component}-tls-render-check"
        assert mounts[f"{component}-tls"]["mountPath"] == f"/run/studio-{component}-tls"
        assert env["STUDIO_API_TLS_CA_FILE"]["value"] == "/run/studio-api-ca/ca.crt"
        assert volumes["api-ca"]["configMap"]["name"] == "api-ca-render-check"
        for probe in ("startupProbe", "livenessProbe", "readinessProbe"):
            command = container[probe]["exec"]["command"]
            if component == "api":
                mode = "ready" if probe == "readinessProbe" else "live"
                assert command == ["/usr/local/bin/studio-booking-api", "probe", mode]
            else:
                assert command == ["node", "/app/demo/probe.mjs"]
        if component == "api":
            assert deployment["strategy"] == {"type": "Recreate"}
            assert env["STUDIO_PROTOTYPE_MODE"]["value"] == "true"
            assert env["STUDIO_DB_NAME"]["value"] == "studio_preview"
            for key, name in (("username", "STUDIO_DB_USER"),
                              ("password", "STUDIO_DB_APP_PASSWORD")):
                assert env[name]["valueFrom"]["secretKeyRef"] == {
                    "name": "db-runtime-render-check", "key": key,
                }
            assert volumes["db-ca"]["secret"]["secretName"] == "db-ca-render-check"
            assert "ui-tls" not in volumes
        else:
            assert env["STUDIO_REQUIRE_CLOUDFLARE_ACCESS"]["value"] == "true"
            for name in ("ISSUER", "FERN_AUDIENCE", "PEBBLE_AUDIENCE"):
                assert env[f"STUDIO_ACCESS_{name}"]["value"]
            assert "api-tls" not in volumes
            assert not any(name.startswith("STUDIO_DB_") for name in env)
            assert not any("valueFrom" in entry for entry in env.values())


def main():
    verify_resources(rendered())
    for component, disabled in (("api", "ui"), ("ui", "api")):
        docs = rendered(f"{disabled}.enabled=false")
        assert len(docs) == 3
        assert all(doc["metadata"]["name"] == f"studio-booking-{component}"
                   for doc in docs)
    alias_docs = rendered("hosts.fernAlias=fern-form.example.invalid")
    for doc in alias_docs:
        if doc["kind"] == "Deployment":
            env = doc["spec"]["template"]["spec"]["containers"][0]["env"]
            assert {"name": "STUDIO_FERN_ALIAS_HOST", "value": "fern-form.example.invalid"} in env
    reject(fixture=False, expected="set the image repository")
    reject("hosts.pebble=fern.example.invalid", expected="must be distinct")
    reject("hosts.fern=*.example.invalid", expected="requires a lowercase DNS name")
    reject("hosts.fern=fern", expected="requires a fully qualified hostname")
    reject("hosts.fern=fern.123", expected="requires a fully qualified hostname")
    reject("api.image.digest=", expected="set the immutable image digest")
    reject("api.image.digest=sha256:123", expected="complete sha256 digest")
    reject("ui.image.tag=latest", expected="not a floating tag")
    reject("ui.access.issuer=", expected="set ui.access.issuer")
    reject("ui.access.fernAudience=", expected="set ui.access.fernAudience")
    reject("ui.access.pebbleAudience=", expected="set ui.access.pebbleAudience")
    reject("ui.access.issuer=https://other.example.invalid", expected="HTTPS Cloudflare Access team origin")
    reject("ui.access.fernAudience=abc", expected="distinct, 64-character lowercase hex")
    reject("ui.access.fernAudience=" + "b" * 64, expected="distinct, 64-character lowercase hex")
    reject("api.database.name=working", expected="must be named studio_preview")
    reject("api.database.credentialsSecretName=", expected="set api.database.credentialsSecretName")
    reject("api.tls.secretName=", expected="set api.tls.secretName")
    reject("ui.tls.caConfigMapName=", expected="set ui.tls.caConfigMapName")
    archive = ROOT / "docs/studio-booking-0.1.0.tgz"
    assert archive.is_file(), "Package the chart first"
    verify_resources(rendered(chart=archive))
    print("PASS: Studio Booking chart source and archive, component isolation, and invalid inputs")


if __name__ == "__main__":
    main()
