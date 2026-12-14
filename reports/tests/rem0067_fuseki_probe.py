"""Replay the REM-0067 image oracle in a fresh lane, never on the host daemon.

Use --execute for the current HEAD. Add --red to run the historical bootstrap
and observe the expected failure after it replaces the private probe image.
Supply the same locked --tool-bin directories as for the local lane campaign.
"""
import argparse
import json
import os
import signal
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import run_local_lane_campaign as lanes  # noqa: E402

RED = "ca8db3568b4f83b9a50286592c930e172672c2b7"
GOVERNED = "ocor/jena-fuseki:6.2.0"
PRESERVE = "ocor/jena-fuseki:preserve-f5a11814"
CI = "ocor/jena-fuseki:ci-6.2.0"


def host_images() -> dict[str, str]:
    return {tag: lanes.run_command(["docker", "image", "inspect", tag, "--format", "{{.Id}}"]).stdout.strip()
            for tag in (GOVERNED, PRESERVE)}


def probe(lane: lanes.Lane, path: str, head: str) -> None:
    def inside(*args: str, check: bool = True) -> lanes.CommandResult:
        argv = lanes.sandbox_exec_argv(lane, path, list(args), {"PYTHONDONTWRITEBYTECODE": "1"})
        return lanes.run_command(argv, timeout=650, check=check)

    def image_id() -> str:
        return inside("docker", "image", "inspect", GOVERNED, "--format", "{{.Id}}").stdout.strip()

    if inside("docker", "image", "ls", "-aq").stdout.strip():
        raise RuntimeError("expected an empty private image store")
    context = lane.repository / ".ocor/probe"
    context.mkdir()
    (context / "Dockerfile").write_text("FROM scratch\nLABEL org.ocor.fuseki-ci-probe=owned\n")
    inside("docker", "build", "--no-cache", "-t", GOVERNED, str(context))
    before = image_id()
    python = str(lane.repository / "ocor-runtime/.venv/bin/python")
    bootstrap = [python, "scripts/bootstrap_ci_environment.py"]
    inside(*bootstrap, "--execute", "--timeout", "600")
    after = image_id()
    running = inside("docker", "inspect", "ocor-bootstrap-fuseki-1", "--format", "{{.Config.Image}}").stdout.strip()
    print(json.dumps(dict(head=head, governed_before=before, governed_after=after, container_image=running)))
    if not before or before != after:
        raise RuntimeError("CI bootstrap moved the governed Fuseki label in the private daemon")
    if running != CI:
        raise RuntimeError("unexpected running Fuseki image")
    ci_id = inside("docker", "image", "inspect", CI, "--format", "{{.Id}}").stdout.strip()
    for args, code, status in [(["--expected-fuseki-image", CI], 0, "READY"), ([], 1, "DEGRADED")]:
        result = inside(python, "scripts/verify_external_services.py", "--typed", "--execute", *args, check=False)
        [health] = [row for row in json.loads(result.stdout)["services"] if row["service"] == "fuseki"]
        if result.returncode != code or health["status"] != status:
            raise RuntimeError(f"unexpected typed Fuseki result for {args}")
        if not args and health["detail"]["errors"] != ["fuseki running image differs from the exact services.lock.json entry"]:
            raise RuntimeError("wrong development rejection")
        print(json.dumps(dict(expected=args, status=status, exit_code=code)))
    inside(*bootstrap, "--teardown", "--execute")
    if image_id() != before or inside("docker", "image", "inspect", CI, "--format", "{{.Id}}").stdout.strip() != ci_id:
        raise RuntimeError("teardown changed a private image")


def run(head: str, bins: list[Path], work: Path) -> None:
    runner = lanes.run_command
    before = host_images()
    name = lanes.campaign_id(head, int(time.time()))
    lane = lanes.Lane(1, name, work / "lane", Path.home(), os.getuid(), os.getgid())
    path = lanes.lane_path(lane, bins)
    lanes.check_host_residue(name, runner)
    lanes.provision_lane(lane, ROOT, head, runner, {"HOME": str(lane.home), "PATH": path})
    mounts = lanes.tool_mounts([*bins, lane.repository / "ocor-runtime/.venv/bin/python"], lane.home)
    try:
        lanes.ensure_root_image(runner, lanes.host_usr_links())
        print(json.dumps(lanes.start_sandbox(lane, mounts, runner, output_root=work)))
        probe(lane, path, head)
    finally:
        try:
            print(json.dumps(lanes.teardown_lane(lane, path, runner)))
        finally:
            lanes.remove_root_image(runner)
            residue = lanes.check_host_residue(name, runner)
            if before != host_images():
                raise RuntimeError("workstation tags changed")
            print(json.dumps(dict(host_labels=before, residual=residue)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--red", action="store_true")
    parser.add_argument("--tool-bin", action="append", type=Path)
    args = parser.parse_args()
    head = RED if args.red else lanes.run_command(["git", "rev-parse", "HEAD"], cwd=ROOT).stdout.strip()
    if not args.execute:
        print(json.dumps(dict(status="CHECK_ONLY", head=head)))
        return
    if not args.tool_bin or not all(p.is_absolute() and p.is_dir() for p in args.tool_bin):
        parser.error("supply absolute --tool-bin directories")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    with tempfile.TemporaryDirectory(prefix="rem0067-", dir=Path.home()) as work:
        run(head, args.tool_bin, Path(work))


if __name__ == "__main__":
    main()
