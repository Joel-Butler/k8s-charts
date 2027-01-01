"""Studio Booking chart-specific rendered manifest contract."""

from copy import deepcopy
from dataclasses import replace

RELEASE_NAME = "studio-booking"
NAMESPACE = "studio-booking-preview"


def verify_resources(documents):
    index = {(doc["kind"], doc["metadata"]["name"]): doc for doc in documents}
    assert len(index) == len(documents) == 6
    for component, port, uid, digest in (
        ("api", 8080, 65534, "1" * 64),
        ("ui", 4173, 65534, "2" * 64),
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
        assert env["STUDIO_REQUIRE_CLOUDFLARE_ACCESS"]["value"] == "true"
        assert "STUDIO_ACCESS_ISSUER_MODE" not in env
        assert "STUDIO_ACCESS_ISSUER_CA_FILE" not in env
        assert env["STUDIO_ACCESS_ISSUER"]["value"] == "https://render-check.cloudflareaccess.com"
        assert env["STUDIO_ACCESS_FERN_AUDIENCE"]["value"] == "a" * 64
        assert env["STUDIO_ACCESS_PEBBLE_AUDIENCE"]["value"] == "b" * 64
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
        assert env[f"STUDIO_{component.upper()}_TLS_CA_FILE"]["value"] == f"/run/studio-{component}-ca/ca.crt"
        assert volumes[f"{component}-ca"]["configMap"]["name"] == f"{component}-ca-render-check"
        for probe in ("startupProbe", "livenessProbe", "readinessProbe"):
            command = container[probe]["exec"]["command"]
            mode = "ready" if probe == "readinessProbe" else "live"
            assert command == [f"/usr/local/bin/studio-booking-{component}", "probe", mode]
        if component == "api":
            assert env["STUDIO_API_HOST"]["value"] == (
                "studio-booking-api.studio-booking-preview.svc.cluster.local"
            )
            assert deployment["strategy"] == {"type": "Recreate"}
            assert env["STUDIO_PROTOTYPE_MODE"]["value"] == "true"
            assert env["STUDIO_STAFF_AUTH_MODE"]["value"] == "fixture"
            assert not any(name.startswith("STUDIO_AUTH_") for name in env)
            assert env["STUDIO_DB_NAME"]["value"] == "studio_preview"
            for key, name in (("username", "STUDIO_DB_USER"),
                              ("password", "STUDIO_DB_APP_PASSWORD")):
                assert env[name]["valueFrom"]["secretKeyRef"] == {
                    "name": "db-runtime-render-check", "key": key,
                }
            assert volumes["db-ca"]["secret"]["secretName"] == "db-ca-render-check"
            assert "ui-tls" not in volumes
        else:
            assert env["STUDIO_UI_TLS_HOST"]["value"] == (
                "studio-booking-ui.studio-booking-preview.svc.cluster.local"
            )
            assert env["STUDIO_UI_BIND"]["value"] == "0.0.0.0:4173"
            assert set(volumes) == {"ui-tls", "ui-ca"}
            assert "STUDIO_PREVIEW_CONTAINER" not in env
            assert not any(name.startswith("STUDIO_API_") for name in env)
            assert not any(name.startswith("STUDIO_DB_") for name in env)
            assert "STUDIO_STAFF_AUTH_MODE" not in env
            assert not any(name.startswith("STUDIO_AUTH_") for name in env)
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
        name = f"studio-booking-{component}"
        expected = [doc for doc in running if doc["metadata"]["name"] == name]
        expected_suspended = [doc for doc in suspended if doc["metadata"]["name"] == name]
        overrides = (
            f"{disabled}.enabled=false",
            f"{disabled}.image.repository=",
            f"{disabled}.image.tag=",
            f"{disabled}.image.digest=",
            f"{disabled}.tls.host=",
            f"{disabled}.tls.secretName=",
            f"{disabled}.tls.caConfigMapName=",
        )
        if disabled == "api":
            overrides += (
                "api.database.host=",
                "api.database.credentialsSecretName=",
                "api.database.caSecretName=",
            )
        assert len(expected) == 3
        assert render.manifests(*overrides) == expected
        assert render.manifests(*overrides, "suspend=true") == expected_suspended
        # A disabled component's release or database target cannot change
        # any resources rendered for the enabled component.
        changed = (
            f"{disabled}.image.tag=independent-release",
            f"{disabled}.image.digest=sha256:" + "3" * 64,
        )
        if disabled == "api":
            changed += ("api.database.host=restored-db.example.invalid",
                        "api.database.caSecretName=restored-db-ca")
        assert render.manifests(f"{disabled}.enabled=false", *changed) == expected
    alias_docs = render.manifests("hosts.fernAlias=fern-form.example.invalid")
    for doc in alias_docs:
        if doc["kind"] == "Deployment":
            env = doc["spec"]["template"]["spec"]["containers"][0]["env"]
            assert {"name": "STUDIO_FERN_ALIAS_HOST", "value": "fern-form.example.invalid"} in env
    # Split origins and their four distinct Access audiences form one contract.
    staff = (
        "hosts.fernStaff=fern-staff.example.invalid",
        "hosts.pebbleStaff=pebble-staff.example.invalid",
        "access.fernStaffAudience=" + "c" * 64,
        "access.pebbleStaffAudience=" + "d" * 64,
    )
    split = render.manifests(*staff)
    for doc in split:
        if doc["kind"] != "Deployment":
            continue
        env = {entry["name"]: entry.get("value") for entry in
               doc["spec"]["template"]["spec"]["containers"][0]["env"]}
        assert env["STUDIO_FERN_STAFF_HOST"] == "fern-staff.example.invalid"
        assert env["STUDIO_PEBBLE_STAFF_HOST"] == "pebble-staff.example.invalid"
        assert env["STUDIO_ACCESS_FERN_STAFF_AUDIENCE"] == "c" * 64
        assert env["STUDIO_ACCESS_PEBBLE_STAFF_AUDIENCE"] == "d" * 64
    for incomplete in staff:
        render.reject(incomplete, expected="configure both staff hosts and both staff audiences together")
    render.reject(*staff, "hosts.fernStaff=*.example.invalid", expected="requires a lowercase DNS name")
    render.reject(*staff, "hosts.fernStaff=fern.example.invalid", expected="must be distinct")
    render.reject(*staff, "hosts.fernAlias=pebble-staff.example.invalid", expected="must be distinct")
    render.reject(*staff, "access.fernStaffAudience=invalid", expected="distinct, 64-character lowercase hex")
    render.reject(*staff, "access.pebbleStaffAudience=" + "a" * 64,
                  expected="distinct, 64-character lowercase hex")
    render.reject(*staff, "access.pebbleStaffAudience=" + "c" * 64,
                  expected="distinct, 64-character lowercase hex")
    render.reject(fixture=False, expected="set the image repository")
    render.reject("hosts.pebble=fern.example.invalid", expected="must be distinct")
    render.reject("hosts.fern=*.example.invalid", expected="requires a lowercase DNS name")
    render.reject("hosts.fern=fern", expected="requires a fully qualified hostname")
    render.reject("hosts.fern=fern.123", expected="requires a fully qualified hostname")
    render.reject("api.image.digest=", expected="set the immutable image digest")
    render.reject("api.image.digest=sha256:123", expected="complete sha256 digest")
    render.reject("ui.image.tag=latest", expected="not a floating tag")
    render.reject("access.issuer=", expected="set access.issuer")
    render.reject("access.fernAudience=", expected="set access.fernAudience")
    render.reject("access.pebbleAudience=", expected="set access.pebbleAudience")
    render.reject("access.issuer=https://other.example.invalid", expected="HTTPS Cloudflare Access team origin")
    render.reject("access.fernAudience=abc", expected="distinct, 64-character lowercase hex")
    render.reject("access.fernAudience=" + "b" * 64, expected="distinct, 64-character lowercase hex")
    render.reject("api.database.name=working", expected="must be named studio_preview")
    render.reject("api.database.credentialsSecretName=", expected="set api.database.credentialsSecretName")
    render.reject("api.tls.secretName=", expected="set api.tls.secretName")
    render.reject("ui.tls.caConfigMapName=", expected="set ui.tls.caConfigMapName")

    # A synthetic issuer is permitted only for the exact controlled effort namespace.
    effort = "iteration-457c26ff-4f13-4da5-98ba-6c1f31b436b0"
    private = replace(render, namespace=effort)
    issuer = f"https://studio-iteration-issuer.{effort}.svc.cluster.local"
    overrides = ("access.mode=synthetic-iteration", f"access.issuer={issuer}",
                 "access.issuerCaConfigMapName=studio-iteration-access-ca")
    for doc in private.manifests(*overrides):
        if doc["kind"] != "Deployment":
            continue
        pod = doc["spec"]["template"]["spec"]
        container = pod["containers"][0]
        env = {entry["name"]: entry["value"] for entry in container["env"] if "value" in entry}
        assert env["STUDIO_ACCESS_ISSUER"] == issuer
        assert env["STUDIO_ACCESS_ISSUER_MODE"] == "synthetic-iteration"
        assert env["STUDIO_ACCESS_ISSUER_CA_FILE"] == "/run/studio-access-issuer-ca/ca.crt"
        assert {"name": "studio-access-issuer-ca", "mountPath": "/run/studio-access-issuer-ca", "readOnly": True} in container["volumeMounts"]
        assert {"name": "studio-access-issuer-ca", "configMap": {"name": "studio-iteration-access-ca", "items": [{"key": "ca.crt", "path": "ca.crt"}]}} in pod["volumes"]
    synthetic = private.manifests(*overrides)
    creation_suspended = deepcopy(synthetic)
    for doc in creation_suspended:
        if doc["kind"] == "Deployment" and doc["metadata"]["name"] == "studio-booking-api":
            doc["spec"]["replicas"] = 0
    assert private.manifests(*overrides, "api.creationSuspended=true") == creation_suspended
    assert private.manifests(*overrides, "api.creationSuspended=false") == synthetic
    assert private.manifests(*overrides, "api.creationSuspended=true", "suspend=true") == private.manifests(*overrides, "suspend=true")
    for invalid in ("maybe", "1", "null"):
        private.reject(*overrides, f"api.creationSuspended={invalid}", expected="api.creationSuspended must be a boolean")
    render.reject("api.creationSuspended=true", expected="requires synthetic-iteration access")
    render.reject(*overrides, expected="requires a registered iteration namespace")
    private.reject(*overrides, "access.issuer=https://other.cloudflareaccess.com", expected="registered namespace HTTPS Service")
    private.reject(*overrides, "access.issuerCaConfigMapName=other-ca", expected="requires the effort issuer CA ConfigMap")
    render.reject("access.issuerCaConfigMapName=studio-iteration-access-ca", expected="requires the public system trust bundle")
    render.reject("access.mode=unexpected", expected="must be cloudflare or synthetic-iteration")


    # Password mode changes only the API authentication environment and
    # requires the exact isolated checkpoint contract.
    auth = (
        "api.authentication.mode=password",
        "api.authentication.environmentSecretName=studio-iteration-auth-environment",
        "api.authentication.activationSecretName=studio-iteration-auth-activation",
    )
    password = deepcopy(creation_suspended)
    for doc in password:
        if doc["kind"] != "Deployment" or doc["metadata"]["name"] != "studio-booking-api":
            continue
        env = doc["spec"]["template"]["spec"]["containers"][0]["env"]
        mode_index = next(index for index, entry in enumerate(env) if entry["name"] == "STUDIO_STAFF_AUTH_MODE")
        env[mode_index:mode_index + 1] = [
            {"name": "STUDIO_STAFF_AUTH_MODE", "value": "password"},
            {"name": "STUDIO_AUTH_ENVIRONMENT_ID", "valueFrom": {"secretKeyRef": {
                "name": "studio-iteration-auth-environment", "key": "token"}}},
            {"name": "STUDIO_AUTH_ACTIVATION_SEED", "valueFrom": {"secretKeyRef": {
                "name": "studio-iteration-auth-activation", "key": "token"}}},
        ]
    assert private.manifests(*overrides, "api.creationSuspended=true", *auth) == password
    private.reject(*overrides, *auth, expected="requires a registered synthetic checkpoint effort or the private preview namespace")
    render.reject(*auth, expected="requires the two approved independent Secret references")
    for field in ("environmentSecretName", "activationSecretName"):
        private.reject(*overrides, "api.creationSuspended=true", *auth,
                       f"api.authentication.{field}=other-secret",
                       expected="requires the two approved independent Secret references for its environment")
        render.reject(f"api.authentication.{field}=unexpected",
                      expected="fixture mode cannot reference password authentication Secrets")
    render.reject("api.authentication.mode=unknown", expected="must be fixture or password")
    private.reject(*overrides, "api.creationSuspended=true", *auth,
                   "api.authentication.rawSeed=synthetic-placeholder",
                   expected="accepts only mode and the two approved Secret references")

    # Preview password mode retains Cloudflare Access and changes only API env.
    preview_auth = (
        "api.authentication.mode=password",
        "api.authentication.environmentSecretName=studio-preview-auth-environment",
        "api.authentication.activationSecretName=studio-preview-auth-activation",
    )
    preview = deepcopy(running)
    for doc in preview:
        if doc["kind"] != "Deployment" or doc["metadata"]["name"] != "studio-booking-api":
            continue
        env = doc["spec"]["template"]["spec"]["containers"][0]["env"]
        mode_index = next(index for index, entry in enumerate(env) if entry["name"] == "STUDIO_STAFF_AUTH_MODE")
        env[mode_index:mode_index + 1] = [
            {"name": "STUDIO_STAFF_AUTH_MODE", "value": "password"},
            {"name": "STUDIO_AUTH_ENVIRONMENT_ID", "valueFrom": {"secretKeyRef": {
                "name": "studio-preview-auth-environment", "key": "token"}}},
            {"name": "STUDIO_AUTH_ACTIVATION_SEED", "valueFrom": {"secretKeyRef": {
                "name": "studio-preview-auth-activation", "key": "token"}}},
        ]
    assert render.manifests(*preview_auth) == preview
    for disabled, enabled in (("api", "ui"), ("ui", "api")):
        expected = [doc for doc in preview if doc["metadata"]["name"] == f"studio-booking-{enabled}"]
        assert render.manifests(*preview_auth, f"{disabled}.enabled=false") == expected
    for field in ("environmentSecretName", "activationSecretName"):
        render.reject(*preview_auth, f"api.authentication.{field}=other-secret",
                      expected="requires the two approved independent Secret references")
    render.reject(*preview_auth, "api.authentication.rawSeed=synthetic-placeholder",
                  expected="accepts only mode and the two approved Secret references")
    render.reject(*preview_auth, "access.issuer=https://other.example.invalid",
                  expected="HTTPS Cloudflare Access team origin")
    replace(render, namespace="studio-booking-preview-other").reject(
        *preview_auth, expected="requires a registered synthetic checkpoint effort or the private preview namespace")
    render.reject(*auth, expected="requires the two approved independent Secret references")
    private.reject(*overrides, "api.creationSuspended=true", *preview_auth,
                   expected="requires the two approved independent Secret references")
    render.reject(*preview_auth, "api.creationSuspended=true",
                  expected="requires synthetic-iteration access")

    # Managed upgrade keeps the existing serving endpoints and fixed database
    # name while adding separate private validation capabilities.
    marker = "1" * 64
    managed = ("upgrade.enabled=true", "upgrade.releaseId=reviewed-release",
               "upgrade.apiRestartId=" + marker)
    managed_documents = render.manifests(*preview_auth, *managed)
    index = {(doc["kind"], doc["metadata"]["name"]): doc for doc in managed_documents}
    assert len(index) == len(managed_documents) == 6
    for component, public, private_port in (("api", 8080, 8081), ("ui", 4173, 4174)):
        name = "studio-booking-" + component
        service = index["Service", name]["spec"]
        deployment = index["Deployment", name]["spec"]
        pod = deployment["template"]["spec"]
        container = pod["containers"][0]
        env = {entry["name"]: entry for entry in container["env"]}
        assert service["ports"] == [
            {"name": "https", "port": public, "targetPort": "https", "protocol": "TCP"},
            {"name": "validation", "port": private_port, "targetPort": "validation", "protocol": "TCP"},
        ]
        assert container["ports"] == [
            {"name": "https", "containerPort": public},
            {"name": "validation", "containerPort": private_port},
        ]
        assert env["STUDIO_UPGRADE_MODE"]["value"] == "managed"
        assert env["STUDIO_UPGRADE_RELEASE_ID"]["value"] == "reviewed-release"
        assert env[f"STUDIO_UPGRADE_{component.upper()}_VALIDATION_BIND"]["value"] == f"0.0.0.0:{private_port}"
        assert env["STUDIO_UPGRADE_VALIDATION_TOKEN"]["valueFrom"]["secretKeyRef"] == {
            "name": f"studio-preview-upgrade-{component}-validation", "key": "token",
        }
        assert not pod["automountServiceAccountToken"]
        if component == "api":
            assert deployment["template"]["metadata"]["annotations"] == {
                "studio-booking.net/upgrade-restart": marker,
            }
            assert env["STUDIO_DB_NAME"]["value"] == "studio_preview"
            assert env["STUDIO_UPGRADE_CONTROL_DB_NAME"]["value"] == "studio_control"
            for field, key in (("USER", "username"), ("PASSWORD", "password")):
                assert env[f"STUDIO_UPGRADE_CONTROL_DB_{field}"]["valueFrom"]["secretKeyRef"] == {
                    "name": "studio-preview-upgrade-control-reader", "key": key,
                }
        else:
            assert "annotations" not in deployment["template"]["metadata"]
            assert not any(key.startswith(("STUDIO_DB_", "STUDIO_UPGRADE_CONTROL_DB_")) for key in env)
        disabled = "ui" if component == "api" else "api"
        assert render.manifests(*preview_auth, *managed, f"{disabled}.enabled=false") == [
            doc for doc in managed_documents if doc["metadata"]["name"] == name
        ]

    # Audit binding is opt-in, API-only and uses fixed independent credentials.
    assert not any(entry["name"].startswith("STUDIO_AUDIT_")
                   for doc in managed_documents if doc["kind"] == "Deployment"
                   for entry in doc["spec"]["template"]["spec"]["containers"][0]["env"])
    expected_audit = deepcopy(managed_documents)
    for doc in expected_audit:
        if doc["kind"] == "Deployment" and doc["metadata"]["name"] == "studio-booking-api":
            env = doc["spec"]["template"]["spec"]["containers"][0]["env"]
            index = next(i for i, entry in enumerate(env) if entry["name"] == "STUDIO_PROTOTYPE_MODE")
            env[index:index] = [
                {"name": "STUDIO_AUDIT_DB_NAME", "value": "studio_control"},
                {"name": "STUDIO_AUDIT_DB_USER", "valueFrom": {"secretKeyRef": {
                    "name": "studio-preview-upgrade-audit-client", "key": "username"}}},
                {"name": "STUDIO_AUDIT_DB_PASSWORD", "valueFrom": {"secretKeyRef": {
                    "name": "studio-preview-upgrade-audit-client", "key": "password"}}},
                {"name": "STUDIO_AUDIT_DIRECT_CLIENT_IP", "value": "false"},
            ]
    assert render.manifests(*preview_auth, *managed, "upgrade.audit.enabled=true") == expected_audit
    assert render.manifests(*preview_auth, *managed, "upgrade.audit.enabled=false") == managed_documents
    assert render.manifests(*preview_auth, *managed, "upgrade.audit.enabled=true", "ui.enabled=false") == [
        doc for doc in expected_audit if doc["metadata"]["name"] == "studio-booking-api"
    ]
    render.reject("upgrade.audit.enabled=true", expected="audit binding requires the managed serving API")
    render.reject(*preview_auth, *managed, "api.enabled=false", "upgrade.audit.enabled=true",
                  expected="audit binding requires the managed serving API")
    render.reject(*preview_auth, *managed, "upgrade.audit.secretName=other-secret",
                  expected="upgrade.audit accepts only boolean enabled")
    render.reject(*preview_auth, *managed, "upgrade.audit.enabled=maybe",
                  expected="upgrade.audit accepts only boolean enabled")

    new_marker = "2" * 64
    restarted = deepcopy(managed_documents)
    for doc in restarted:
        if doc["kind"] == "Deployment" and doc["metadata"]["name"] == "studio-booking-api":
            doc["spec"]["template"]["metadata"]["annotations"]["studio-booking.net/upgrade-restart"] = new_marker
    assert render.manifests(*preview_auth, *managed, "upgrade.apiRestartId=" + new_marker) == restarted
    assert render.manifests("upgrade.enabled=false") == running
    render.reject("upgrade.enabled=true", expected="managed preview API requires password authentication")
    render.reject(*preview_auth, "upgrade.enabled=true", expected="requires a bounded release identity")
    render.reject(*preview_auth, *managed, "upgrade.releaseId=bad:release", expected="requires a bounded release identity")
    render.reject(*preview_auth, *managed, "upgrade.apiRestartId=bad", expected="requires an operation-bound restart marker")
    render.reject("upgrade.releaseId=unexpected", expected="legacy mode cannot select managed upgrade identities")
    render.reject(*preview_auth, *managed, "upgrade.validationToken=synthetic-placeholder",
                  expected="upgrade accepts only enabled, releaseId, apiRestartId and audit")
    private.reject(*overrides, *managed, "api.enabled=false", expected="managed upgrade requires the private serving preview")
