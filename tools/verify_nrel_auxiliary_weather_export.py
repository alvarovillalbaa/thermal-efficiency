"""Verify the matched-temperature runtime analysis in a Gitless export."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import OWNER, WRAPPER, digest, need, read

STUDY = OWNER / "successors/nrel-auxiliary-weather-v1"
PARENT = OWNER / "docs/results/2026/12-02/nrel-field-cop-boundary-verification.json"


def manifest(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin, "pinned weather study freeze")
    method = read(freeze)
    pin = method["parent_receipt_sha256"]
    need(digest(PARENT) == pin, "pinned field-boundary evidence")
    files = {OWNER / name: value for name, value in read(PARENT)["files_sha256"].items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    files.update({PARENT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin,
                  first: digest(first), tool: digest(tool)})
    for path, expected in files.items():
        need(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
             and digest(path) == expected, "confined pinned table inputs")
    return files


def check(stage, action, runtime, freeze_pin, study_pin):
    entry = (STUDY / "run_weather.py").relative_to(OWNER)
    command = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), str(entry), action,
               "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
    output = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=60)
    need(output.returncode == 0, output.stderr)
    if action == "audit":
        proof = json.loads(output.stdout)
        need(proof["status"] == "PASS" and proof["study_sha256"] == study_pin, "same independent study audit")
        command[-1] = "0" * 64
        control = "wrong study pin rejected"
    else:
        need(output.stdout.strip() == study_pin, "byte-identical weather replay")
        proof = None
        command[-3] = "0" * 64
        control = "wrong freeze pin rejected"
    bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=20)
    need(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect pin refused")
    print(f"Gitless NREL auxiliary weather {action} passed", file=sys.stderr, flush=True)
    return proof, control


def verify(freeze_pin, study_pin, runtimes):
    files = manifest(freeze_pin, study_pin)
    size = sum(path.stat().st_size for path in files)
    need(size <= 1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="en04-nrel-weather-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            dst = stage / src.relative_to(OWNER)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == expected, "identical staged input bytes")
        need(not any(stage.rglob(".git")), "Gitless source stage")
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = {action: pool.submit(check, stage, action, runtime, freeze_pin, study_pin)
                     for action, runtime in runtimes.items()}
            outcomes = {action: task.result() for action, task in tasks.items()}
    need(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": outcomes["audit"][0], "wrong_pin_controls": {action: v[1] for action, v in outcomes.items()},
            "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
            "temporary_export_removed": True, "denial_probes_per_process": 6,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()},
            "runtimes": {action: subprocess.check_output([p, "--version"], text=True).strip()
                         for action, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
