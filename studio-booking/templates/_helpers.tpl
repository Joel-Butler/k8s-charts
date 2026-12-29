{{- define "studio-booking.selector" -}}
app.kubernetes.io/name: studio-booking
app.kubernetes.io/instance: {{ .root.Release.Name | quote }}
app.kubernetes.io/component: {{ .component | quote }}
{{- end -}}

{{- define "studio-booking.labels" -}}
{{ include "studio-booking.selector" . }}
app.kubernetes.io/managed-by: {{ .root.Release.Service | quote }}
helm.sh/chart: {{ printf "%s-%s" .root.Chart.Name .root.Chart.Version | quote }}
{{- end -}}

{{- define "studio-booking.image" -}}
{{- $repository := required "set the image repository" .repository -}}
{{- $tag := required "set the reviewed image tag" .tag -}}
{{- $digest := required "set the immutable image digest" .digest -}}
{{- if not (regexMatch `^[a-z0-9.-]+(:[0-9]+)?(/[a-z0-9._-]+)+$` $repository) -}}
  {{- fail "image repository must include its registry or namespace, without a tag or digest" -}}
{{- end -}}
{{- if or (not (regexMatch `^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$` $tag)) (has (lower $tag) (list "latest" "main" "master")) -}}
  {{- fail "image tag must be an explicitly reviewed version, not a floating tag" -}}
{{- end -}}
{{- if not (regexMatch `^sha256:[0-9a-f]{64}$` $digest) -}}
  {{- fail "image digest must be a complete sha256 digest" -}}
{{- end -}}
{{- printf "%s:%s@%s" $repository $tag $digest -}}
{{- end -}}

{{- define "studio-booking.dnsName" -}}
{{- $name := required (printf "set %s" .field) .value -}}
{{- if or (gt (len $name) 253) (not (regexMatch `^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$` $name)) -}}
  {{- fail (printf "%s requires a lowercase DNS name" .field) -}}
{{- end -}}
{{- $name -}}
{{- end -}}

{{- define "studio-booking.tenantHostname" -}}
{{- $name := include "studio-booking.dnsName" . -}}
{{- if not (regexMatch `\.[a-z][a-z0-9-]*$` $name) -}}
  {{- fail (printf "%s requires a fully qualified hostname" .field) -}}
{{- end -}}
{{- $name -}}
{{- end -}}

{{- define "studio-booking.hostEnv" -}}
{{- $fern := include "studio-booking.tenantHostname" (dict "field" "hosts.fern" "value" .Values.hosts.fern) -}}
{{- $pebble := include "studio-booking.tenantHostname" (dict "field" "hosts.pebble" "value" .Values.hosts.pebble) -}}
{{- $alias := .Values.hosts.fernAlias | default "" -}}
{{- $fernStaff := .Values.hosts.fernStaff | default "" -}}
{{- $pebbleStaff := .Values.hosts.pebbleStaff | default "" -}}
{{- if or $fernStaff $pebbleStaff .Values.access.fernStaffAudience .Values.access.pebbleStaffAudience -}}
  {{- if not (and $fernStaff $pebbleStaff .Values.access.fernStaffAudience .Values.access.pebbleStaffAudience) -}}
    {{- fail "configure both staff hosts and both staff audiences together" -}}
  {{- end -}}
  {{- $fernStaff = include "studio-booking.tenantHostname" (dict "field" "hosts.fernStaff" "value" $fernStaff) -}}
  {{- $pebbleStaff = include "studio-booking.tenantHostname" (dict "field" "hosts.pebbleStaff" "value" $pebbleStaff) -}}
{{- end -}}
{{- if $alias -}}
  {{- $alias = include "studio-booking.tenantHostname" (dict "field" "hosts.fernAlias" "value" $alias) -}}
{{- end -}}
{{- $names := list $fern $pebble -}}
{{- if $alias -}}
  {{- $names = append $names $alias -}}
{{- end -}}
{{- if $fernStaff -}}
  {{- $names = append (append $names $fernStaff) $pebbleStaff -}}
{{- end -}}
{{- if ne (len (uniq $names)) (len $names) -}}
  {{- fail "the configured studio hostnames must be distinct" -}}
{{- end -}}
- name: STUDIO_FERN_HOST
  value: {{ $fern | quote }}
- name: STUDIO_PEBBLE_HOST
  value: {{ $pebble | quote }}
{{- if $alias }}
- name: STUDIO_FERN_ALIAS_HOST
  value: {{ $alias | quote }}
{{- end }}
{{- if $fernStaff }}
- name: STUDIO_FERN_STAFF_HOST
  value: {{ $fernStaff | quote }}
- name: STUDIO_PEBBLE_STAFF_HOST
  value: {{ $pebbleStaff | quote }}
{{- end }}
- name: STUDIO_LOCAL_DEV
  value: "false"
- name: STUDIO_ALLOW_INSECURE_LOCAL_HTTP
  value: "false"
{{- end -}}

{{- define "studio-booking.resources" -}}
requests:
  cpu: {{ required "set the CPU request" .requests.cpu | quote }}
  memory: {{ required "set the memory request" .requests.memory | quote }}
limits:
  cpu: {{ required "set the CPU limit" .limits.cpu | quote }}
  memory: {{ required "set the memory limit" .limits.memory | quote }}
{{- end -}}

{{- define "studio-booking.accessEnv" -}}
{{- $access := .Values.access -}}
{{- $issuer := required "set access.issuer" $access.issuer -}}
{{- $fern := required "set access.fernAudience" $access.fernAudience -}}
{{- $pebble := required "set access.pebbleAudience" $access.pebbleAudience -}}
{{- if eq $access.mode "cloudflare" -}}
  {{- if not (regexMatch `^https://[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.cloudflareaccess\.com$` $issuer) -}}
    {{- fail "access.issuer requires the HTTPS Cloudflare Access team origin" -}}
  {{- end -}}
  {{- if $access.issuerCaConfigMapName -}}
    {{- fail "Cloudflare Access requires the public system trust bundle" -}}
  {{- end -}}
{{- else if eq $access.mode "synthetic-iteration" -}}
  {{- $ns := .Release.Namespace -}}
  {{- if not (regexMatch `^iteration-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$` $ns) -}}
    {{- fail "synthetic Access requires a registered iteration namespace" -}}
  {{- end -}}
  {{- if ne $issuer (printf "https://studio-iteration-issuer.%s.svc.cluster.local" $ns) -}}
    {{- fail "synthetic Access issuer must use the registered namespace HTTPS Service" -}}
  {{- end -}}
  {{- if ne $access.issuerCaConfigMapName "studio-iteration-access-ca" -}}
    {{- fail "synthetic Access requires the effort issuer CA ConfigMap" -}}
  {{- end -}}
{{- else -}}
  {{- fail "access.mode must be cloudflare or synthetic-iteration" -}}
{{- end -}}
{{- $audiences := list $fern $pebble -}}
{{- if or $access.fernStaffAudience $access.pebbleStaffAudience -}}
  {{- if not (and $access.fernStaffAudience $access.pebbleStaffAudience .Values.hosts.fernStaff .Values.hosts.pebbleStaff) -}}
    {{- fail "configure both staff hosts and both staff audiences together" -}}
  {{- end -}}
  {{- $audiences = append (append $audiences $access.fernStaffAudience) $access.pebbleStaffAudience -}}
{{- end -}}
{{- range $audiences -}}
  {{- if not (regexMatch `^[a-f0-9]{64}$` .) -}}
    {{- fail "access requires distinct, 64-character lowercase hex application audiences" -}}
  {{- end -}}
{{- end -}}
{{- if ne (len (uniq $audiences)) (len $audiences) -}}
  {{- fail "access requires distinct, 64-character lowercase hex application audiences" -}}
{{- end -}}
- name: STUDIO_REQUIRE_CLOUDFLARE_ACCESS
  value: "true"
- name: STUDIO_ACCESS_ISSUER
  value: {{ $issuer | quote }}
{{- if eq $access.mode "synthetic-iteration" }}
- name: STUDIO_ACCESS_ISSUER_MODE
  value: "synthetic-iteration"
- name: STUDIO_ACCESS_ISSUER_CA_FILE
  value: /run/studio-access-issuer-ca/ca.crt
{{- end }}
- name: STUDIO_ACCESS_FERN_AUDIENCE
  value: {{ $fern | quote }}
- name: STUDIO_ACCESS_PEBBLE_AUDIENCE
  value: {{ $pebble | quote }}
{{- if $access.fernStaffAudience }}
- name: STUDIO_ACCESS_FERN_STAFF_AUDIENCE
  value: {{ $access.fernStaffAudience | quote }}
- name: STUDIO_ACCESS_PEBBLE_STAFF_AUDIENCE
  value: {{ $access.pebbleStaffAudience | quote }}
{{- end }}
{{- end -}}
