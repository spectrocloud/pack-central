{{- define "p.labels" -}}
app.kubernetes.io/name: ppdm-cluster-prep
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end }}
{{- define "p.selector" -}}
app.kubernetes.io/name: ppdm-cluster-prep
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
{{- /* true when the chart should render a PPDM namespace: it is missing, or this release made it. Takes (list $ name) */ -}}
{{- define "p.ownNs" -}}
{{- $root := index . 0 -}}
{{- if $root.Values.namespaces.create -}}
{{- $ns := lookup "v1" "Namespace" "" (index . 1) -}}
{{- if not $ns -}}true
{{- else if and (eq (dig "metadata" "annotations" "meta.helm.sh/release-name" "" $ns) $root.Release.Name) (eq (dig "metadata" "annotations" "meta.helm.sh/release-namespace" "" $ns) $root.Release.Namespace) -}}true
{{- end -}}
{{- end -}}
{{- end }}
