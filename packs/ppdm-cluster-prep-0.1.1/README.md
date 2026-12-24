# PowerProtect Data Manager cluster prep (unofficial)

This pack gets a Kubernetes cluster ready to be protected by a Dell PowerProtect Data Manager (PPDM) server that you already have. It creates the account PPDM signs in with, the two namespaces PPDM uses, and optional snapshot and registry settings. It also reports what is still missing on the cluster.

It is a community pack. Dell does not build, test or support it, and it contains no Dell software.

It does not install PPDM. When you add the cluster in PPDM, PPDM installs and upgrades its own controller in the `powerprotect` namespace and its own Velero in `velero-ppdm`.


## Prerequisites

- Kubernetes 1.25 or later.
- A PPDM server that can reach the cluster's API endpoint. PPDM is licensed by Dell and is not part of this pack.
- A CSI driver with snapshot support, and the `snapshot.storage.k8s.io` definitions, for the volumes you want to protect.
- Access to `docker.io/library/python:3.13-alpine`, or a mirror of it set in `reconciler.image`.


## Parameters

All parameters are under `charts.ppdm-cluster-prep`. The defaults work without changes.

| **Parameter** | **Description** | **Type** | **Default Value** | **Required** |
|---|---|---|---|---|
| `clusterName` | Cluster name recorded in the `report.json` key of the status ConfigMap. | String | `""` | No |
| `rbac.mode` | Permissions for the PPDM account: `documented` (the privileges Dell lists), `cluster-admin`, `custom` or `none`. | String | `documented` | No |
| `rbac.customManifests` | The RBAC YAML from your own PPDM server, for the `custom` mode. | String | `""` | No |
| `rbac.extraRules` | Extra ClusterRole rules, for a PPDM release that needs more. | List | `[]` | No |
| `discovery.token.generation` | Raise by one to rotate the token, then update PPDM. | Int | `1` | No |
| `snapshotClassMapping` | StorageClass name to VolumeSnapshotClass name, where one CSI driver has several snapshot classes. | Object | `{}` | No |
| `volumeSnapshotClasses` | Snapshot classes to create, if your storage pack does not create one. | List | `[]` | No |
| `imagePullSecret.dockerConfigJson` | Registry login for PPDM's images. Fill it from a masked profile variable. | String | `""` | No |
| `endpoints` | `host:port` pairs to test from inside the cluster, such as the PPDM server. | List | `[]` | No |
| `reconciler.intervalSeconds` | How often the cluster is checked. | Int | `300` | No |

> [!CAUTION]
> Do not change `pack.namespace` to `powerprotect` or `velero-ppdm`. Palette deletes a pack's namespace when the pack is removed, which would delete PPDM's controller or Velero. The pack refuses to install in either one.


## Upgrade

This is the first version of the pack in this repository.


## Usage

1. Add the pack to an [add-on cluster profile](https://docs.spectrocloud.com/profiles/cluster-profiles/create-cluster-profiles/create-addon-profile/), after your storage layer, and deploy it.

2. Get the token that PPDM will use. The account can bind roles to `cluster-admin`, because PPDM does that for its own controller, so treat the token as an administrator credential.

   ```shell
   kubectl -n powerprotect get secret ppdm-cluster-prep-discovery-token-1 -o jsonpath='{.data.token}' | base64 -d
   ```

3. In PPDM, open **Infrastructure > Asset Sources > Kubernetes cluster > Add**. Enter the cluster's API address and port, and add the token as a service account credential.

4. Read the status report.

   ```shell
   kubectl -n ppdm-cluster-prep get configmap ppdm-cluster-prep-status -o jsonpath='{.data.report}'
   ```

To use one profile for many clusters, put whatever differs in profile variables.

```yaml
charts:
  ppdm-cluster-prep:
    clusterName: "{{.spectro.system.cluster.name}}"
    endpoints:
      - "{{.spectro.var.ppdmHost}}:8443"
    imagePullSecret:
      dockerConfigJson: '{{.spectro.var.ppdmRegistryLogin}}'
```

If the cluster is already in PPDM, the pack leaves PPDM's own objects alone, and PPDM keeps its current token until you give it the new one.

Before you remove the pack, remove the cluster in PPDM. Removing the pack deletes the account, the pack's own namespace, and any registry login or snapshot classes it created. The `powerprotect` and `velero-ppdm` namespaces, and what PPDM installed in them, stay. Both keep the label `pod-security.kubernetes.io/enforce: privileged`, because PPDM's pods need it.


## References

- [PowerProtect Data Manager 19.13 Kubernetes User Guide: add a Kubernetes cluster](https://www.dell.com/support/manuals/en-us/powerprotect-software/pp-dm_19.13_kubernetes_ug/add-a-kubernetes-cluster?guid=guid-d1356ce6-9c5e-4e72-8bd6-94086a267d32&lang=en-us)
- [Dell white paper: PowerProtect Data Manager, Kubernetes RBAC](https://www.delltechnologies.com/asset/en-us/products/data-protection/industry-market/h18572-dell-emc-powerprotect-data-manager-kubernetes-rbac.pdf)
- [Palette add-on cluster profiles](https://docs.spectrocloud.com/profiles/cluster-profiles/create-cluster-profiles/create-addon-profile/)
