"""Studio Booking chart-specific rendered manifest contract."""

from copy import deepcopy

RELEASE_NAME = "studio-booking"
NAMESPACE = "studio-booking-preview"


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


def check(render):
    running = render.manifests()
    verify_resources(running)
    assert render.manifests("suspend=false") == running
    suspended = deepcopy(running)
    for doc in suspended:
        if doc["kind"] == "Deployment":
            doc["spec"]["replicas"] = 0
            doc["metadata"]["annotations"] = {
                "argocd.argoproj.io/sync-wave": "-110",
            }
    assert render.manifests("suspend=true") == suspended
    for invalid in ("suspend=maybe", "suspend=1", "suspend=null"):
        render.reject(invalid, expected="suspend must be a boolean")
    for component, disabled in (("api", "ui"), ("ui", "api")):
        docs = render.manifests(f"{disabled}.enabled=false")
        assert len(docs) == 3
        assert all(doc["metadata"]["name"] == f"studio-booking-{component}"
                   for doc in docs)
    alias_docs = render.manifests("hosts.fernAlias=fern-form.example.invalid")
    for doc in alias_docs:
        if doc["kind"] == "Deployment":
            env = doc["spec"]["template"]["spec"]["containers"][0]["env"]
            assert {"name": "STUDIO_FERN_ALIAS_HOST", "value": "fern-form.example.invalid"} in env
    render.reject(fixture=False, expected="set the image repository")
    render.reject("hosts.pebble=fern.example.invalid", expected="must be distinct")
    render.reject("hosts.fern=*.example.invalid", expected="requires a lowercase DNS name")
    render.reject("hosts.fern=fern", expected="requires a fully qualified hostname")
    render.reject("hosts.fern=fern.123", expected="requires a fully qualified hostname")
    render.reject("api.image.digest=", expected="set the immutable image digest")
    render.reject("api.image.digest=sha256:123", expected="complete sha256 digest")
    render.reject("ui.image.tag=latest", expected="not a floating tag")
    render.reject("ui.access.issuer=", expected="set ui.access.issuer")
    render.reject("ui.access.fernAudience=", expected="set ui.access.fernAudience")
    render.reject("ui.access.pebbleAudience=", expected="set ui.access.pebbleAudience")
    render.reject("ui.access.issuer=https://other.example.invalid", expected="HTTPS Cloudflare Access team origin")
    render.reject("ui.access.fernAudience=abc", expected="distinct, 64-character lowercase hex")
    render.reject("ui.access.fernAudience=" + "b" * 64, expected="distinct, 64-character lowercase hex")
    render.reject("api.database.name=working", expected="must be named studio_preview")
    render.reject("api.database.credentialsSecretName=", expected="set api.database.credentialsSecretName")
    render.reject("api.tls.secretName=", expected="set api.tls.secretName")
    render.reject("ui.tls.caConfigMapName=", expected="set ui.tls.caConfigMapName")
