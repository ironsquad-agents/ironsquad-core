{{- define "ironsquad.labels" -}}
app.kubernetes.io/name: ironsquad
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
