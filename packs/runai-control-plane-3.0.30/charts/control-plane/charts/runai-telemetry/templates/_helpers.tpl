{{/*
Expand the name of the chart.
*/}}
{{- define "runai-telemetry.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "runai-telemetry.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "runai-telemetry.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "runai-telemetry.labels" -}}
helm.sh/chart: {{ include "runai-telemetry.chart" . }}
{{ include "runai-telemetry.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "runai-telemetry.selectorLabels" -}}
app.kubernetes.io/name: {{ include "runai-telemetry.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- with .Values.partOf }}
app.kubernetes.io/part-of: {{ . }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "runai-telemetry.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.image" -}}
{{- printf "%s/%s:%s" .Values.image.registry .Values.image.repository (.Values.image.tag | default .Chart.AppVersion) }}
{{- end }}

{{/*
Resolve the GODEBUG fips140 mode from the CP chart's global.fipsMode value.
Defaults to "off" (FIPS disabled). Accepts a boolean (true/false mapped to on/off)
or an explicit string (off/on/only), matching the control-plane chart convention.
*/}}
{{- define "runai-telemetry.fipsMode" -}}
{{- $fipsMode := .Values.global.fipsMode | default "off" -}}
{{- if kindIs "bool" $fipsMode -}}
{{- $fipsMode = ternary "on" "off" $fipsMode -}}
{{- end -}}
{{- if not (has $fipsMode (list "off" "on" "only")) -}}
{{- fail (printf "global.fipsMode must be one of: off, on, only (got %q)" $fipsMode) -}}
{{- end -}}
{{- $fipsMode -}}
{{- end }}

{{- define "runai-telemetry.imagePullSecrets" -}}
{{- if or (.Values.imagePullSecrets) (.Values.global.imagePullSecrets) }}
imagePullSecrets:
{{- toYaml ( .Values.global.imagePullSecrets | default .Values.imagePullSecrets) | nindent 2 }}
{{- end }}
{{- end }}

{{/*
Database credentials secret references. The DB username and password are sourced
independently. If `database.userExistingSecret` / `database.passwordExistingSecret`
is set, the deployment projects that key from the external secret; otherwise the
value is taken from the chart-managed secret.
*/}}
{{- define "runai-telemetry.dbUserSecretName" -}}
{{- if and .Values.database .Values.database.userExistingSecret }}
{{- tpl .Values.database.userExistingSecret $ }}
{{- else }}
{{- include "runai-telemetry.fullname" . }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.dbUserSecretKey" -}}
{{- if and .Values.database .Values.database.userExistingSecret .Values.database.userSecretKey }}
{{- tpl .Values.database.userSecretKey $ }}
{{- else }}
{{- "DB_USER" }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.dbPasswordSecretName" -}}
{{- if and .Values.database .Values.database.passwordExistingSecret }}
{{- tpl .Values.database.passwordExistingSecret $ }}
{{- else }}
{{- include "runai-telemetry.fullname" . }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.dbPasswordSecretKey" -}}
{{- if and .Values.database .Values.database.passwordExistingSecret .Values.database.passwordSecretKey }}
{{- tpl .Values.database.passwordSecretKey $ }}
{{- else }}
{{- "DB_PASSWORD" }}
{{- end }}
{{- end }}

{{/*
Whether the chart should manage TELEMETRY_TOKEN in its own Secret, i.e. the
customer supplied a plaintext SAK token and did not point at an existing
Secret (existingSecret takes precedence when both are set).
*/}}
{{- define "runai-telemetry.telemetryAuthManaged" -}}
{{- if and .Values.telemetryAuth .Values.telemetryAuth.token (not .Values.telemetryAuth.existingSecret) -}}
true
{{- end -}}
{{- end }}

{{- define "runai-telemetry.telemetryAuthSecretName" -}}
{{- if and .Values.telemetryAuth .Values.telemetryAuth.existingSecret }}
{{- .Values.telemetryAuth.existingSecret }}
{{- else if include "runai-telemetry.telemetryAuthManaged" . }}
{{- include "runai-telemetry.fullname" . }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.telemetryAuthSecretKey" -}}
{{- if and .Values.telemetryAuth .Values.telemetryAuth.existingSecret .Values.telemetryAuth.secretKey }}
{{- .Values.telemetryAuth.secretKey }}
{{- else }}
{{- "TELEMETRY_TOKEN" }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.customerIdSecretName" -}}
{{- if and .Values.customerId .Values.customerId.existingSecret }}
{{- .Values.customerId.existingSecret }}
{{- else }}
{{- include "runai-telemetry.fullname" . }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.customerIdSecretKey" -}}
{{- if and .Values.customerId .Values.customerId.existingSecret .Values.customerId.secretKey }}
{{- .Values.customerId.secretKey }}
{{- else }}
{{- "CUSTOMER_ID" }}
{{- end }}
{{- end }}

{{- define "runai-telemetry.customerId" -}}
{{- $secret := lookup "v1" "Secret" .Release.Namespace (include "runai-telemetry.fullname" .) -}}
{{- if and $secret $secret.data (index $secret.data "CUSTOMER_ID") -}}
{{- index $secret.data "CUSTOMER_ID" | b64dec -}}
{{- else -}}
{{- randAlphaNum 24 -}}
{{- end -}}
{{- end -}}
