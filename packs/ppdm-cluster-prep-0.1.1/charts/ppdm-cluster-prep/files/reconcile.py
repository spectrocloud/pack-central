"""Keeps the PPDM cluster settings applied and writes a status report. Standard library only."""
import json, os, signal, socket, ssl, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SA = os.environ.get("SA_DIR", "/var/run/secrets/kubernetes.io/serviceaccount")
API = os.environ.get("API_URL") or "https://%s:%s" % (
    os.environ.get("KUBERNETES_SERVICE_HOST", "kubernetes.default.svc"), os.environ.get("KUBERNETES_SERVICE_PORT", "443"))
OK_FILE = os.environ.get("OK_FILE", "/tmp/ok")
MAPPING = "ppdm-snapshot-class-mapping"
STATUS = "ppdm-cluster-prep-status"
WRITTEN = "ppdm-cluster-prep/entries"
DEFAULT_CLASS = "snapshot.storage.kubernetes.io/is-default-class"


class ApiError(Exception):
    def __init__(self, code, text):
        super().__init__("HTTP %s: %s" % (code, text))
        self.code = code


def call(method, path, body=None, ctype="application/json"):
    with open(SA + "/token") as f:
        token = f.read().strip()
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + token, "Content-Type": ctype, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20, context=ssl.create_default_context(cafile=SA + "/ca.crt")) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            text = json.load(e).get("message", "")
        except ValueError:
            text = e.reason
        raise ApiError(e.code, text)


def get(path):
    try:
        return call("GET", path)
    except ApiError as e:
        if e.code == 404:
            return None
        raise


def merge(path, body):
    return call("PATCH", path, body, "application/merge-patch+json")


def namespaces(cfg, add):
    for name in (cfg["controllerNs"], cfg["veleroNs"]):
        ns = get("/api/v1/namespaces/" + name)
        if not ns:
            add("namespace " + name, "warn", "missing")
            continue
        have = ns["metadata"].get("labels") or {}
        want = {k: str(v) for k, v in (cfg["labels"] or {}).items()}
        diff = {k: v for k, v in want.items() if have.get(k) != v}
        if diff:
            merge("/api/v1/namespaces/" + name, {"metadata": {"labels": diff}})
        add("namespace " + name, "ok", "labels set" if diff else "present, labels correct")


def snapshots(cfg, add):
    want = cfg["snapshotClassMapping"] or {}
    base = "/api/v1/namespaces/%s/configmaps" % cfg["controllerNs"]
    cm = get(base + "/" + MAPPING)
    if cm is None:
        if want:
            meta = {"name": MAPPING, "annotations": {WRITTEN: json.dumps(want, sort_keys=True)}}
            call("POST", base, {"apiVersion": "v1", "kind": "ConfigMap", "metadata": meta, "data": want})
    else:
        have = cm.get("data") or {}
        wrote = json.loads((cm["metadata"].get("annotations") or {}).get(WRITTEN) or "{}")
        # A null in a merge patch deletes the key. Only entries the pack wrote and nobody changed since.
        change = {k: None for k, v in wrote.items() if k not in want and have.get(k) == v}
        change.update({k: v for k, v in want.items() if have.get(k) != v})
        # An entry that was already there with the same value isn't the pack's to delete later.
        ours = {k: v for k, v in want.items() if k in wrote or k in change}
        if change or wrote != ours:
            # With the version it read, the API refuses the patch if someone edited in between. The next round reads again.
            meta = {"resourceVersion": cm["metadata"].get("resourceVersion"), "annotations": {WRITTEN: json.dumps(ours, sort_keys=True)}}
            merge(base + "/" + MAPPING, {"metadata": meta, "data": change})
    if not get("/apis/snapshot.storage.k8s.io/v1"):
        add("snapshots", "warn", "the snapshot.storage.k8s.io/v1 API is not installed, so PPDM can't take CSI snapshots")
        return
    vscs = {}
    for v in call("GET", "/apis/snapshot.storage.k8s.io/v1/volumesnapshotclasses")["items"]:
        is_default = (v["metadata"].get("annotations") or {}).get(DEFAULT_CLASS) == "true"
        vscs.setdefault(v["driver"], []).append((v["metadata"]["name"], is_default))
    mapped = dict((get(base + "/" + MAPPING) or {}).get("data") or {})
    for sc in call("GET", "/apis/storage.k8s.io/v1/storageclasses")["items"]:
        name, have = sc["metadata"]["name"], vscs.get(sc["provisioner"], [])
        title = "storage class " + name
        if name in mapped:
            good = mapped[name] in [n for n, _ in have]
            add(title, "ok" if good else "warn", "mapped to %s%s" % (mapped[name], "" if good else ", which doesn't exist for this driver"))
        elif not have:
            add(title, "warn", "no snapshot class for %s, so PPDM can't snapshot its volumes" % sc["provisioner"])
        elif len(have) == 1 or sum(d for _, d in have) == 1:
            add(title, "ok", "uses " + next((n for n, d in have if d), have[0][0]))
        else:
            add(title, "warn", "several snapshot classes and no single default, add one to snapshotClassMapping: " + ", ".join(n for n, _ in have))


def ppdm(cfg, add):
    deps = call("GET", "/apis/apps/v1/deployments")["items"]
    at = {(d["metadata"]["namespace"], d["metadata"]["name"]): d for d in deps}

    def show(title, dep, missing):
        if not dep:
            return add(title, "info", missing)
        ready = (dep.get("status") or {}).get("availableReplicas", 0)
        add(title, "ok" if ready else "warn", "%s: %s" % ("running" if ready else "not ready", dep["spec"]["template"]["spec"]["containers"][0]["image"]))

    show("PPDM controller", at.get((cfg["controllerNs"], "powerprotect-controller")), "not here yet, add this cluster in PPDM")
    velero = at.get((cfg["veleroNs"], "velero"))
    show("PPDM Velero", velero, "not here yet, PPDM installs it")
    for ns, name in at:
        if name == "velero" and ns != cfg["veleroNs"]:
            add("other Velero", "warn", "one also runs in %s and shares the velero.io definitions, so check both after an upgrade and don't delete those definitions" % ns)
    kv = (get("/apis/kubevirt.io/v1/kubevirts") or {}).get("items", []) if get("/apis/kubevirt.io/v1") else []
    if kv:
        add("KubeVirt", "info", "version " + str((kv[0].get("status") or {}).get("observedKubeVirtVersion", "unknown")))
        if velero:
            image = next((c["image"] for c in velero["spec"]["template"]["spec"].get("initContainers") or [] if "kubevirt-velero-plugin" in c["image"]), None)
            add("KubeVirt plugin", "ok" if image else "warn", image or "not in PPDM's Velero, which virtual machine backup needs. PPDM 20.4 adds it, older versions may not")


def endpoints(cfg, add):
    for ep in cfg["endpoints"] or []:
        host, _, port = str(ep).rpartition(":")
        try:
            socket.create_connection((host.strip("[]"), int(port)), timeout=5).close()
            add("reach " + ep, "ok", "connected")
        except (OSError, ValueError) as e:
            add("reach " + ep, "warn", str(e))


def once(cfg):
    rows, broken = [], False

    def add(check, state, detail):
        rows.append({"check": check, "state": state, "detail": detail})

    for step in (namespaces, snapshots, ppdm, endpoints):
        try:
            step(cfg, add)
        except (ApiError, OSError, KeyError, ValueError) as e:
            broken = True
            add(step.__name__, "error", str(e))
    head = {"cluster": cfg["clusterName"], "packVersion": cfg["packVersion"], "checkedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    text = "".join("%-5s  %s: %s\n" % (r["state"], r["check"], r["detail"]) for r in rows)
    merge("/api/v1/namespaces/%s/configmaps/%s" % (cfg["packNs"], STATUS),
          {"data": {"report": text, "report.json": json.dumps(dict(head, checks=rows)), "checkedAt": head["checkedAt"]}})
    print(json.dumps(head) + "\n" + text, flush=True)
    return broken


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    with open(os.environ.get("CONFIG", HERE + "/config.json")) as f:
        cfg = json.load(f)
    interval = max(30, int(cfg["interval"]))
    if "--alive" in sys.argv:
        sys.exit(0 if os.path.exists(OK_FILE) and time.time() - os.path.getmtime(OK_FILE) < 3 * interval + 120 else 1)
    while True:
        broken = True
        try:
            broken = once(cfg)
            with open(OK_FILE, "w"):
                pass
        except (ApiError, OSError) as e:
            print("could not finish this round: %s" % e, flush=True)
        if "--once" in sys.argv:
            sys.exit(1 if broken else 0)
        time.sleep(30 if broken else interval)


if __name__ == "__main__":
    main()
