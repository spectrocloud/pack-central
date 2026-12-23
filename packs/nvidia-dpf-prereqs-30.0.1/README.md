# Nvidia DPF Prereqs

Cluster-level prerequisites of the NVIDIA DOCA Platform Framework (DPF) 30.0.1, installed **before** the
Nvidia DPF Operator pack. The chart set mirrors NVIDIA's own prerequisite helmfile
([`deploy/helmfiles/prereqs.yaml@v30.0.1`](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/deploy/helmfiles/prereqs.yaml))
and its optional monitoring helmfile
([`deploy/helmfiles/monitoring.yaml@v30.0.1`](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/deploy/helmfiles/monitoring.yaml)),
with NVIDIA's values.

| # | Chart (install order = `pack.json` order) | Version | Upstream source |
|---|---|---|---|
| 0 | `dpf-prereqs-crds` | `30.0.1` | Spectro chart: CRD sync Job (see Upgrade) |
| 1 | `local-path-provisioner` | `0.0.36` | `github.com/rancher/local-path-provisioner` tag `v0.0.36`, `deploy/chart` |
| 2 | `node-feature-discovery` | `0.19.0` | `https://kubernetes-sigs.github.io/node-feature-discovery/charts` |
| 3 | `maintenance-operator-chart` | `0.4.0` | `oci://ghcr.io/mellanox/maintenance-operator-chart` |
| 4 | `argo-cd` | `10.2.2` (Argo CD v3.4.6) | `https://argoproj.github.io/argo-helm` |
| 5 | `kamaji` | `1.4.0` (image `ghcr.io/nvidia/kamaji:v1.36.0-26.6.4`) | `oci://ghcr.io/nvidia/charts/kamaji` |
| 6 | `dpf-monitoring` | `30.0.1` | Spectro umbrella over NVIDIA's monitoring helmfile: kube-prometheus-stack 88.1.3, kube-state-metrics 8.1.3, loki 18.7.1, tempo 3.1.0, opentelemetry-collector 0.166.0. Off by default. |

Four vendored charts carry a small "Spectro patch" in their own `values.yaml`, commented in place. It
declares keys that the pack sets but the chart leaves undeclared, using neutral defaults. With the pack
values, the patched charts render exactly the same objects as upstream (checked per chart):

- `node-feature-discovery`: master affinity and `worker.config: {}`. The worker also gets the
  `extraEnvs` template and the `k8sServiceHost` helper from pack-central PR 371.
- `kamaji`: probe timeouts and the `kamaji-etcd` subchart defaults.
- `maintenance-operator-chart`: operator affinity.
- `argo-cd`: `configs.params."application.namespaces"`.

## Prerequisites

- Kubernetes 1.33 to 1.36 (DPF 30.0 platform support).
- **cert-manager v1.21.1 or later, installed before this pack.** It is not shipped here: Palette or
  the cluster profile provides it. Add it as its own layer on clusters without it. The monitoring
  chart creates a cert-manager Issuer and Certificate, and so does the Nvidia DPF Operator pack.
- A default StorageClass is not needed: `local-path-provisioner` creates `local-path` for the
  kamaji-etcd PVCs, and it installs before kamaji on purpose.
- All charts install into `dpf-operator-system`. A Palette pack has one namespace; upstream puts
  local-path-provisioner in its own namespace. The StorageClass is cluster-scoped, so this works
  the same.
- Zero Trust and Host Trusted use the same prerequisites. The mode is chosen in the Nvidia DPF
  Operator pack.

## Parameters

| **Parameter** | **Description** | **Type** | **Default Value** | **Required** |
|---|---|---|---|---|
| Preset group "Monitoring" | `Monitoring disabled` or `Monitoring enabled` (all five monitoring charts) | Preset | `Monitoring disabled` | Yes |
| Preset group "Target cluster type" | `Deploy on Edge` (NFD worker uses the kubevip, `ClusterFirstWithHostNet`) or `Deploy on CAPI MAAS` (`auto` lookup of `kube-public/cluster-info`, `dnsPolicy: Default`) | Preset | `Deploy on Edge` | Yes |
| `charts.node-feature-discovery.worker.extraEnvs` | API server address and port for the host-network NFD worker | List | `KUBERNETES_SERVICE_HOST={{ .spectro.system.cluster.kubevip }}`, `KUBERNETES_SERVICE_PORT=6443` | Yes |
| `charts.kamaji.replicaCount` | kamaji controller replicas (NVIDIA's 30.0 values use 2 with anti-affinity) | Int | `1` | No |
| `charts.kamaji.resources` | kamaji controller resources (the chart default caps CPU at 200m, which throttles it) | Map | limits `cpu: "2"`, `memory: 512Mi`; requests `250m` / `128Mi` | No |
| `charts.argo-cd.configs.params."application.namespaces"` | Namespaces where Argo CD reconciles Applications | String | `dpf-operator-system` | Yes |
| `charts.dpf-monitoring.<component>.enabled` | Turn each monitoring chart on or off (`kube-prometheus-stack`, `kube-state-metrics`, `loki`, `tempo`, `opentelemetry-collector`) | Bool | `false` | No |
| `charts.dpf-monitoring.otelServerCertificate.extraIPs` | Extra IP SANs for the collector's TLS receivers (node InternalIPs are added automatically) | List | `[]` | No |

## Upgrade

- From **26.8.x** only. DPF follows an n-1 upgrade policy (26.8 -> 30.0), so a 26.4 cluster upgrades
  to 26.8.0 first. Upgrade this pack first, then Nvidia DPF Operator, then Nvidia DPF Deployment.
- Helm installs a chart's `crds/` folder only on first install and never upgrades it. NVIDIA's
  helmfile works around that with a preapply hook (`apply-crds.sh`). Here, `dpf-prereqs-crds` runs a
  post-install/post-upgrade Job that server-side applies the CRDs of kamaji, maintenance-operator
  and NFD, then waits for them to be Established. The CRDs are unchanged from 26.8.0
  (maintenance-operator 0.4.0, NFD 0.19.0 and kamaji 1.4.0 ship the same CRDs), so on this upgrade
  the Job is a no-op.
- **argo-cd 9.4.1 -> 10.2.2** (Argo CD v3.4.6): the chart keeps its CRDs under `templates/`, so they
  upgrade with the release. NVIDIA's new `global.networkPolicy.create: false` is set.
- **Monitoring** (only if enabled):
  - kube-prometheus-stack 88.1.3 turns on NVIDIA's `crds.upgradeJob`.
  - Loki moved to the grafana-community chart repository (18.7.1).
  - Tempo 3.1.0 is new and receives DPF traces.
  - The collector's TLS receivers (NodePorts 30051 https / 30052 grpc) use the new
    `otel-gateway-server-tls` Certificate. NVIDIA creates it with a helmfile hook; here it is a
    template that looks up the node InternalIPs at install time.
- NFD 0.19.0, maintenance-operator 0.4.0 and local-path-provisioner 0.0.36 are minor bumps with
  NVIDIA's values. The deprecated `node-role.kubernetes.io/master` affinity terms are dropped; their
  tolerations are kept.
- Rollback: reapply the 26.8.0 pack. The CRDs are unchanged, so nothing has to be reverted by hand.

## Usage

1. Add cert-manager to the profile (if Palette does not provide it), then this pack, then Nvidia DPF
   Operator and Nvidia DPF Deployment as later layers.
2. Pick the **Target cluster type** preset:
   - **Deploy on Edge** for Palette Edge (agent or appliance mode, RKE2). These clusters have no
     `kube-public/cluster-info`, so the kubevip is used.
   - **Deploy on CAPI MAAS** for kubeadm-based clusters.
3. Leave **Monitoring disabled** unless you want the in-cluster stack:
   - **Monitoring enabled** deploys Prometheus with remote-write, Grafana with the DPF dashboards and
     alert rules, Loki, Tempo, and the OpenTelemetry Collector on NodePort 30050. The DPU clusters
     stream to that collector.
   - Pair it with the Nvidia DPF Operator preset "Stream DPU logs + metrics + traces to management
     monitoring".
   - For TLS, use the operator's "... over TLS" preset and add the VIP the DPUs dial to
     `otelServerCertificate.extraIPs`.
   - On a fresh install, kube-state-metrics waits for the operator's ConfigMap, and the collector
     DaemonSet waits for the DPU rollout. Both settle on their own.
4. Air-gapped sites:
   - `pack.content.images` lists every image of the default render.
   - If monitoring is enabled, uncomment the monitoring image block.

## References

- [DPF 30.0.1 documentation](https://networking-docs.nvidia.com/dpf/30.0.1)
- [DPF 30.0.1 Helm prerequisites](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/docs/public/getting-started/helm-prerequisites.md)
- [DPF 30.0.1 release notes](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/docs/public/release-notes/v30.0.1.md)
- [DPF upgrade guide (n-1 policy)](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/docs/public/operational-readiness/upgrades/README.md)
- [NVIDIA prerequisite helmfile v30.0.1](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/deploy/helmfiles/prereqs.yaml)
- [NVIDIA monitoring helmfile v30.0.1](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/deploy/helmfiles/monitoring.yaml)
