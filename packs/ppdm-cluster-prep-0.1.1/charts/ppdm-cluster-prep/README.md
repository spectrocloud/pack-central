# PowerProtect Data Manager cluster prep (unofficial)

**Unofficial.** Not built, tested or supported by Dell, and not a Spectro Cloud product. No Dell software is inside.

This pack gets a Kubernetes cluster ready for a Dell PowerProtect Data Manager (PPDM) server you already have. It does not install PPDM. When you add the cluster in PPDM, PPDM installs its own controller (`powerprotect`) and Velero (`velero-ppdm`), and it upgrades them itself.

## What the pack does

| Part | What it does |
| --- | --- |
| Account for PPDM | A service account, its permissions and a token Kubernetes creates. One per cluster. |
| Namespaces | `powerprotect` and `velero-ppdm` if they are missing, labelled so PPDM's pods aren't refused by pod security. The pack itself runs in `ppdm-cluster-prep`. |
| Snapshot classes | Optional: creates them, and tells PPDM which one to use for each storage class. |
| Registry login | Optional: the pull secret PPDM needs for a private registry, in both namespaces. |
| Status report | One small pod checks the cluster every 5 minutes and writes what is missing. |

## What it doesn't do

- Add the cluster in PPDM, or create policies, schedules and restores.
- Give PPDM a weak account. PPDM binds its own controller to cluster-admin, so treat the token as an admin credential.
- Back up virtual machines by itself. PPDM 20.4 adds the KubeVirt plugin it needs to its own Velero, and the report shows whether it is there. The Dell guide we could read (20.1) covers virtual machines on OpenShift, so check your exact versions with Dell.

## Use it

1. Add the pack to an add-on profile, after your storage pack. Change the values you need and deploy.
2. Get the token. Handle it like a password:

   ```bash
   kubectl -n powerprotect get secret ppdm-cluster-prep-discovery-token-1 -o jsonpath='{.data.token}' | base64 -d
   ```

3. In PPDM open **Infrastructure > Asset Sources > Kubernetes cluster > Add**. Enter the cluster's API address and port, and add the token as a service account credential.
4. Read the report:

   ```bash
   kubectl -n ppdm-cluster-prep get configmap ppdm-cluster-prep-status -o jsonpath='{.data.report}'
   ```

If the cluster is already in PPDM, the pack leaves PPDM's own objects alone. PPDM keeps using its current token until you give it the new one.

## Many clusters, one profile

Keep one profile and turn whatever differs into profile variables:

```yaml
charts:
  ppdm-cluster-prep:
    clusterName: "{{.spectro.system.cluster.name}}"
    endpoints:
      - "{{.spectro.var.ppdmHost}}:8443"
    imagePullSecret:
      dockerConfigJson: '{{.spectro.var.ppdmRegistryLogin}}'   # make this variable masked
```

| Value | Use it when |
| --- | --- |
| `rbac.mode` | `documented` (default), `cluster-admin`, `custom` (paste the YAML from your PPDM under Downloads > Kubernetes > RBAC) or `none` |
| `rbac.extraRules` | A newer PPDM release needs one more permission |
| `snapshotClassMapping` | One storage driver has several snapshot classes |
| `volumeSnapshotClasses` | Your storage pack doesn't create one |
| `imagePullSecret` | PPDM's images come from a private registry. Set `k8s.docker.registry` and `k8s.image.pullsecrets` in PPDM too |
| `endpoints` | You want the cluster's route to PPDM and the Data Domain checked. Dell's security guide lists the ports |
| `discovery.token.generation` | You want to rotate the token. Raise it by one, then update PPDM |
| `extraManifests` | Anything else |

## Remove it

Palette deletes a pack's own namespace, with everything in it, when the pack is removed. This pack runs in `ppdm-cluster-prep`, so PPDM's namespaces, controller, Velero and definitions stay. Never change `pack.namespace` to `powerprotect` or `velero-ppdm`. The pack refuses to install there.

Removing the pack also deletes the account, so PPDM can't reach the cluster any more, and any registry login or snapshot classes the pack created. Remove the cluster in PPDM first. Dell's guide has the steps to remove what PPDM installed. If another Velero runs on the cluster, don't delete the `velero.io` definitions, because both share them.

## Don't use 0.1.0

Version 0.1.0 ran in `powerprotect`, so removing it in Palette deletes PPDM's controller. Moving from 0.1.0 to a later version may do the same, because the pack's namespace changes.
