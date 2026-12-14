"""Standalone live discovery counterexamples for REM-0081 (disposable kind only)."""

import argparse
import importlib.util
import json
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

import pytest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", required=True)
    parser.parse_args()
    path = Path(__file__).resolve().parents[2] / "ocor-runtime/tests/tasks/test_ocor_dev_0049.py"
    spec = importlib.util.spec_from_file_location("helm0049", path)
    helm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helm)
    cluster = "ocor-poc-rem0081-" + uuid.uuid4().hex[:10]
    helm.KIND_CLUSTER = cluster
    ns = "ocor-poc-discovery"
    kind = helm.tool("kind")
    with tempfile.TemporaryDirectory() as work:
        os.environ["KUBECONFIG"] = str(Path(work) / "config")
        print(json.dumps({"cluster": cluster, "image": helm.KIND_NODE_IMAGE}), flush=True)
        try:
            subprocess.run([kind, "create", "cluster", "--name", cluster, "--image",
                            helm.KIND_NODE_IMAGE, "--wait", "180s"], check=True, timeout=600)
            helm.kubectl("create", "namespace", ns)
            observe(helm, ns)
        finally:
            subprocess.run([kind, "delete", "cluster", "--name", cluster], check=True, timeout=180)
            assert cluster not in subprocess.check_output(
                [kind, "get", "clusters"], text=True, timeout=30
            ).split()
            print(json.dumps({"removed": cluster}), flush=True)


def observe(helm, ns):
    seen = []

    def discover():
        name = helm.pod_name(ns, "ops", allow_empty=True)
        seen.append(name)
        if len(seen) == 1:
            assert name == ""
            # Only discovery matters. Never schedule a workload or pull a pod image.
            helm.kubectl("-n", ns, "run", "ops-probe", "--image=" + helm.OPS_IMAGE,
                         "--labels=app.kubernetes.io/component=ops",
                         '--overrides={"spec":{"schedulingGates":[{"name":"ocor.test/discovery"}]}}')
        return name

    assert helm.wait_for(discover, 120, 2, "ops pod scheduled") == "ops-probe"
    assert seen == ["", "ops-probe"]
    assert helm.pod_name(ns, "ops") == "ops-probe"
    print(json.dumps({"observations": seen}), flush=True)
    helm.kubectl("-n", ns, "delete", "pod", "ops-probe", "--wait=true", "--timeout=60s")
    with pytest.raises(AssertionError, match="unexpected empty pod list"):
        helm.pod_name(ns, "ops")
    start = time.monotonic()
    with pytest.raises(pytest.fail.Exception, match="timed out after 120s: ops pod scheduled"):
        helm.wait_for(lambda: helm.pod_name(ns, "ops", allow_empty=True), 120, 2, "ops pod scheduled")
    elapsed = time.monotonic() - start
    assert elapsed >= 120
    print(json.dumps({"persistent_absence": "timeout", "seconds": elapsed}), flush=True)


if __name__ == "__main__":
    main()
