## Loki

Grafana Loki is a horizontally scalable log aggregation system designed for efficient storage and querying of logs. This package deploys Loki using the Grafana Community Helm Chart and supports Monolithic, Simple Scalable, and Microservices deployment modes.

### Package Information

| Property | Value |
|-----------|---------|
| Application | Grafana Loki |
| Chart | loki |
| Chart Version | 21.2.2 |
| Application Version | 3.7.9 |
| Namespace | loki |

---

## Prerequisites

Before deploying this package, ensure the following requirements are met:

### Kubernetes Requirements

- Kubernetes 1.29 or later (this package declares a `kubernetes` dependency constraint of 1.29; the upstream chart itself requires >= 1.25.0)
- Helm 3.x

### Dependencies

The following components are included as subcharts:

| Repository | Dependency | Version |
|------------|------------|---------|
| https://github.com/grafana/rollout-operator | Rollout Operator | 0.54.0 |

> Note: This package does **not** bundle MinIO. Object storage must be supplied externally
> (see Storage Requirements below). The package defaults to `filesystem` storage;
> `loki.storage.bucketNames` is required when `loki.storage.type` is set to `s3`.

### Storage Requirements

For production deployments, configure one of the following object storage backends:

- Amazon S3
- Azure Blob Storage
- Google Cloud Storage
- S3-compatible storage

---

## Parameters

### Common Configuration

```yaml
deploymentMode: Monolithic

gateway:
  enabled: true

lokiCanary:
  enabled: true
```

### Loki Image Configuration

```yaml
loki:
  image:
    repository: grafana/loki
    tag: 3.7.9
```

### Package Images

```yaml
pack:
  content:
    images:
      - image: docker.io/grafana/loki:3.7.9
      - image: docker.io/grafana/loki-canary:3.7.9
      - image: docker.io/grafana/loki-helm-test:3.7.9
      - image: docker.io/nginx/nginx-unprivileged:1.31-alpine
      - image: docker.io/envoyproxy/envoy:distroless-v1.39.1
      - image: ghcr.io/jkroepke/access-log-exporter:1.0.2
      - image: docker.io/library/memcached:1.6.45-alpine
      - image: docker.io/prom/memcached-exporter:v0.18.0
      - image: docker.io/kiwigrid/k8s-sidecar:2.14.3
      - image: registry.k8s.io/kubectl:v1.37.0
```

### Storage Example

The package defaults to `loki.storage.type: filesystem`, which renders and runs out of the
box for the single-replica Monolithic install this package ships:

```yaml
loki:
  storage:
    type: filesystem
```

For object storage, set the backend to `s3` and supply the bucket names. `bucketNames` is
mandatory when `storage.type` is `s3` — the chart fails to render without it. Loki builds
its object client from `loki.schemaConfig.configs[0].object_store`, so also switch that to
`s3` (the shipped default is `filesystem`):

```yaml
loki:
  schemaConfig:
    configs:
      - from: "2024-04-01"
        store: tsdb
        object_store: s3
        schema: v13
        index:
          prefix: loki_index_
          period: 24h
  storage:
    type: s3
    bucketNames:
      chunks: loki-chunks
      ruler: loki-ruler
      admin: loki-admin
    s3:
      endpoint: s3.example.com
      accessKeyId: <access-key>
      secretAccessKey: <secret-key>
```

---

## Upgrade

### Upgrade Package

```bash
helm upgrade loki grafana-community/loki \
  --namespace loki \
  -f values.yaml
```

### Important Upgrade Considerations

#### From 18.x to 21.x

- If you switch to `s3` object storage, `loki.storage.bucketNames` is now mandatory and must be set, or the chart fails to render
- The vendored Rollout Operator moved from 0.50.1 to 0.54.0
- The embedded MinIO subchart is no longer vendored; supply external object storage

#### From 17.x to 18.x

- Monitoring settings moved under `.Values.monitoring`
- Dashboard generation now uses upstream `loki-mixin`
- `cluster` label replaced by `app_instance`
- Alert configuration moved to `monitoring.alerts`

#### From 16.x to 17.x

- Embedded MinIO deployment is deprecated
- External object storage is recommended

#### From 11.x to 12.x

- Default deployment mode changed to `Monolithic`
- `SingleBinary` renamed to `Monolithic`

#### Kubernetes Compatibility

- Kubernetes 1.29+ required (upstream chart: >= 1.25.0)
- Deprecated API versions removed

---

## Usage

### Install from OCI Registry

```bash
helm install loki \
  oci://ghcr.io/grafana-community/helm-charts/loki \
  --namespace loki \
  --create-namespace
```

### Install from Helm Repository

```bash
helm repo add grafana-community https://grafana-community.github.io/helm-charts

helm repo update

helm install loki \
  grafana-community/loki \
  --namespace loki \
  --create-namespace
```

### Verify Installation

```bash
kubectl get pods -n loki
```

```bash
kubectl get svc -n loki
```

### Uninstall

```bash
helm uninstall loki -n loki
```

---

## References

### Documentation

- https://grafana.com/docs/loki/latest/
- https://grafana.com/docs/loki/latest/setup/install/helm/
- https://grafana.com/oss/loki/

### Source Code

- https://github.com/grafana/loki

### Helm Repository

- https://grafana-community.github.io/helm-charts

### Storage Documentation

- https://grafana.com/docs/loki/latest/configure/storage/
- https://grafana.com/docs/loki/latest/operations/storage/schema/

### Changelog

- https://grafana-community.github.io/helm-charts/changelog/?chart=loki
