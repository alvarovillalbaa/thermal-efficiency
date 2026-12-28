"""Verify exact joint weather certificates in an isolated Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import WRAPPER

OWNER = Path(__file__).resolve().parents[1]
STUDY = OWNER / "successors/nrel-joint-weather-reversals-v1.0.1"
sys.path.insert(0, str(STUDY))
from run_encoded import bind, digest, need, read


def verify(freeze_pin, study_pin, runtimes):
    *_, method = bind()
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin and read(freeze) == method, "pinned encoded weather method")
    files = {OWNER / p: h for p, h in method["source_sha256"].items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    files.update({freeze: freeze_pin, STUDY / "results/study.json": study_pin, first: digest(first)})
    for path in (Path(__file__).resolve(), Path(__file__).with_name("verify_nist_room_hour_export.py").resolve()):
        files[path] = digest(path)
    size = sum(path.stat().st_size for path in files)
    need(size < 2 * 1024**2, "bounded hardlink stage")
    with TemporaryDirectory(prefix="en04-nrel-joint-weather-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = src.relative_to(OWNER)
            need(src.resolve() == src and ".git" not in path.parts and digest(src) == expected, "confined verified inputs")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == expected, "identical staged sources")
        need(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY / "run_encoded.py").relative_to(OWNER))

        def verify_action(action):
            cmd = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=120)
            need(got.returncode == 0, got.stderr)
            cmd[-3 if action == "replay" else -1] = "0"*64
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned encoded weather" in bad.stderr, "incorrect pin rejected")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(independent)
    need(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "byte-identical replay and independent exact audit")
    need(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "exact_replay": True,
            "independent_audit": audit, "gitless": True, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "denial_probes_per_process": 6, "source_files": len(files), "logical_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True,
            "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    report = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(report, sort_keys=True, indent=2))
