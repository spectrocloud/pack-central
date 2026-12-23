# Nvidia DPF Operator

The NVIDIA DOCA Platform Framework (DPF) 30.0.1 operator for Palette. DPF provisions BlueField DPUs
(BFB install, DPU clusters on Kamaji) and orchestrates DPU services on them. The pack has two charts:

| Chart | Version | Source |
|---|---|---|
| `dpf-operator` | `v30.0.1` | NVIDIA NGC `helm.ngc.nvidia.com/nvidia/doca`, byte-identical to NGC (sha256 `1d51e84a7b86f35c...`) |
| `dpf-operator-config` | `1.4.0` | Spectro wrapper that renders the `DPFOperatorConfig` CR. Every key maps 1:1 to `DPFOperatorConfig.spec` of the v30.0.1 CRD. |

## Prerequisites

- Kubernetes 1.33 to 1.36.
- **cert-manager v1.21.1 or later must be running before this pack installs.** New in 30.0, the
  operator chart creates its own PKI: a self-signed root (`dpf-global-bootstrapper` ->
  `dpf-global-root-ca` -> `dpf-global-root-issuer`) and the webhook intermediate CA, all as
  cert-manager objects.
- The **Nvidia DPF Prereqs** pack 30.0.1, as an earlier layer: NFD, maintenance-operator, Argo CD,
  kamaji and local-path-provisioner.
- Host Trusted only: OVN-Kubernetes v30.0.1 as the host cluster's primary CNI, installed outside
  these packs.

## Parameters

| **Parameter** | **Description** | **Type** | **Default Value** | **Required** |
|---|---|---|---|---|
| Preset group "Deployment Mode" | `Host Trusted`, `Zero Trust (DPUDiscovery)` or `Zero Trust - Hostless` (table below) | Preset | `Host Trusted` | Yes |
| Preset group "DPU Cluster Monitoring" | `Default (KSM + node-problem-detector)`, `Stream DPU logs + metrics + traces to management monitoring`, `Stream DPU logs + metrics + traces over TLS` or `Disabled` | Preset | `Default` | Yes |
| `charts.dpf-operator-config.deploymentMode` | `host-trusted` or `zero-trust`. Required and **immutable** once the CR exists. | String | `host-trusted` | Yes |
| `charts.dpf-operator-config.overrides.kubernetesAPIServerVIP` | API server address the DPUs join. `auto` reads `kube-public/cluster-info` (kubeadm/CAPI); RKE2 edge clusters have none, so set `{{ .spectro.system.cluster.kubevip }}` there. | String | `auto` | Yes (zero-trust) |
| `charts.dpf-operator-config.overrides.kubernetesAPIServerPort` | API server port | Int | `6443` | Yes |
| `charts.dpf-operator-config.provisioningController.dmsTimeout` | Seconds DPF waits for DMS during provisioning | Int | `900` | No |
| `charts.dpf-operator-config.networking.controlPlaneMTU` / `highSpeedMTU` | MTUs (CRD defaults; zero-trust caps controlPlaneMTU at 1500) | Int | `1500` / `1500` | No |
| `charts.dpf-operator-config.monitoring` | DPU-cluster monitoring and DPF tracing (set by the preset group) | Map | `{}` | No |
| `charts.dpf-operator.certificateAuthority.issuerRef` | **New in 30.0.** Chain DPF to your own cert-manager Issuer or ClusterIssuer (`name` required). It must be able to sign CA certificates. | Map | `{}` (self-signed root) | No |
| `charts.dpf-operator.enableNodeFeatureRules` | DPF's NodeFeatureRule that labels BlueField hosts `dpu-enabled` | Bool | `true` (Zero Trust presets: `false`) | No |
| `charts.dpf-operator.controllerManager.image.tag` | Operator image `nvcr.io/nvidia/doca/dpf-system` | String | `v30.0.1` | Yes |

Deployment Mode presets. Their values are NVIDIA's v30.0.1 reference DPFOperatorConfigs, which are
unchanged from v26.8.0:

| Preset | deploymentMode | installInterface | skipDPUNodeDiscovery | dpuDetector | enableNodeFeatureRules |
|---|---|---|---|---|---|
| Host Trusted | `host-trusted` | host rshim (none set) | n/a | enabled | `true` |
| Zero Trust (DPUDiscovery) | `zero-trust` | `installViaRedfish` | `false` (crawler creates DPUNodes) | disabled | `false` |
| Zero Trust - Hostless | `zero-trust` | `installViaRedfish` | `true` (hand-declared hostless DPUDevices) | disabled | `false` |

Deliberate deviations, each commented in `presets.yaml`:

- Zero Trust `discoveredDPUDeviceBMCFactoryResetPolicy: Never`. NVIDIA's default `OnInitialization`
  factory-resets each new BMC, which wipes a static BMC IP.
- Zero Trust `enableNodeFeatureRules: false`. With the rule on, the host rshim/DMS pod comes back and
  steals rshim from the BMC.

The wrapper fails the render, instead of letting admission reject the CR, when:

- `deploymentMode` is unset or invalid;
- zero-trust has no `installViaRedfish`, or host-trusted has one;
- zero-trust `controlPlaneMTU` is above 1500;
- (new in 30.0) a `caSecretRef` is combined with a plaintext `http://` endpoint.

## Upgrade

- From **26.8.x** only (n-1 policy). Upgrade Nvidia DPF Prereqs 30.0.1 first. The operator's
  pre-upgrade validation (`PreUpgradeValidationReady`) blocks the rollout until DPUs and DPF
  components are settled. DPU provisioning is held while the upgrade runs.
- `deploymentMode` stays as it is. Changing it still means deleting the CR and reprovisioning every
  DPU.
- New in the operator chart:
  - `certificateAuthority.issuerRef` and the `certificate-authority.yaml` PKI (needs cert-manager);
  - `kamajiEtcdDefrag.image` pinned by digest;
  - `kubeStateMetricsCRDMetrics.namespaceOverride`.
- The operator's own CRDs live under `templates/crds/`, so Helm upgrades them with the release:
  - No new CRD, and no field became required.
  - New fields: DPUFlavor `scalableFunctions` / `virtualFunctions`, DPUServiceTemplate `metadata`,
    DPUServiceIPAM `network` / `subnet` (`ipv4Network` / `ipv4Subnet` are deprecated),
    DPFOperatorConfig `monitoring.tracing`, `security.certManagement` and new
    `provisioningController` fields.
  - Deprecated fields now say "removed with v31.0.0".
- Wrapper `1.3.0` -> `1.4.0`: no new top-level spec field. It adds the CEL check above.
- The DPU cluster control plane moves to Kubernetes v1.36.5 (kamaji images in `content.images`).
- The `dpu-monitoring-stream` preset now also sets the two tracing destinations.
- Rollback: NVIDIA's upgrade guide has no downgrade procedure, so treat the upgrade as one-way and
  back up the DPF custom resources first.

## Usage

1. Add this pack as a layer after Nvidia DPF Prereqs. Pick the **Deployment Mode** preset before
   the first install.
2. On Palette Edge (agent or appliance mode), set `overrides.kubernetesAPIServerVIP` to
   `{{ .spectro.system.cluster.kubevip }}`. Zero-trust requires it, and `auto` renders empty there.
3. **DPU Cluster Monitoring**:
   - **Stream ...** points every DPU cluster's OpenTelemetry Collector at the management cluster's
     collector:
     - logs, metrics and traces to `http://<kubevip>:30050`;
     - the DPF controllers' traces to
       `http://opentelemetry-collector.dpf-operator-system.svc.cluster.local:4318`.
     - It needs the Nvidia DPF Prereqs **Monitoring enabled** preset.
   - **... over TLS** uses `https://<kubevip>:30051` and verifies against Secret
     `otel-gateway-server-tls`. Add the kubevip to the prereqs value
     `charts.dpf-monitoring.otelServerCertificate.extraIPs` first.
   - Outside Edge, replace the kubevip with a node IP or an HA DNS name or VIP.
4. Then add **Nvidia DPF Deployment** with the matching "Mode" preset.
5. Air-gapped sites:
   - `pack.content.images` lists the host-scope images of NVIDIA's air-gap BOM (`airgap/airgapped.yaml`
     in the chart): bfb-registry, dpf-keepalived, nvidia-k8s-ipam, CoreDNS, kube-state-metrics, the
     kamaji DPU control plane v1.36.5, busybox, the Host Trusted host agents, and the chart images.
   - DPU-scope images are a commented block.
   - Also mirror the `dpu-networking` v30.0.1 chart, which DPF pulls from
     `helm.ngc.nvidia.com/nvidia/doca` at runtime.

## References

- [DPF 30.0.1 documentation](https://networking-docs.nvidia.com/dpf/30.0.1)
- [DPF 30.0.1 release notes](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/docs/public/release-notes/v30.0.1.md)
- [DPF upgrade guide (n-1 policy)](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/docs/public/operational-readiness/upgrades/README.md)
- [Operator-managed monitoring and tracing](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/docs/public/operational-readiness/observability/deployment/operator-managed-components.md)
- [Hostless DPU provisioning](https://github.com/NVIDIA/doca-platform/blob/v30.0.1/docs/public/advanced-configuration/hostless-dpu-provisioning.md)
- [Reference manifests (user guides)](https://github.com/NVIDIA/doca-platform/tree/v30.0.1/docs/public/user-guides)
