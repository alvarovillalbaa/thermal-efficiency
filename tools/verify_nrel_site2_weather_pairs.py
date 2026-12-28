"""Verify Figure 37 matching certificates in a network-denied Gitless export."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import OWNER, WRAPPER, digest, need, read

STUDY = OWNER / "successors/nrel-site2-weather-pairs-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    result = STUDY / "results/study.json"
    first = result.with_name("first-attempt.json")
    need(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned weather pairs inputs")
    method = read(freeze)
    paths = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    paths.update({freeze: freeze_pin, result: study_pin, first: digest(first)})
    here = Path(__file__).resolve()
    paths.update({p: digest(p) for p in (here, here.with_name("verify_nist_room_hour_export.py"))})
    size = sum(path.stat().st_size for path in paths)
    need(size < 4 * 1024**2, "bounded weather pairs export")
    entry = str((STUDY / "run_pairs.py").relative_to(OWNER))
    pins = ["--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
    with TemporaryDirectory(prefix="en04-site2-weather-pairs-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in paths.items():
            path = src.relative_to(OWNER)
            need(src.resolve() == src and ".git" not in path.parts and digest(src) == pin, "confined verified source")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == pin, "unchanged staged source")
        need(not any(stage.rglob(".git")), "Gitless stage")
        outputs = {}
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, action, *pins]
            got = subprocess.run(cmd, cwd=stage, capture_output=True, text=True, timeout=60)
            need(got.returncode == 0, got.stderr)
            outputs[action] = got.stdout.strip()
            cmd[-3 if action == "replay" else -1] = "0" * 64
            bad = subprocess.run(cmd, cwd=stage, capture_output=True, text=True, timeout=20)
            need(bad.returncode != 0 and "pinned Site 2 weather pairs" in bad.stderr, "incorrect input pin refused")

        staged_result = stage / result.relative_to(OWNER)
        modified = read(staged_result)
        cert = modified["cases"]["2"]["written"]["6"]["guaranteed_max_count_certificate"]
        cert["energy_difference_ticks"] += 1
        staged_result.unlink()
        staged_result.write_text(json.dumps(modified), encoding="utf-8")
        cmd = [runtimes["audit"], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, "audit", *pins]
        cmd[-1] = digest(staged_result)
        bad = subprocess.run(cmd, cwd=stage, capture_output=True, text=True, timeout=20)
        need(bad.returncode != 0 and "matching energy agrees with daily endpoints" in bad.stderr,
             "rehashed invalid matching certificate rejected by audit")

    audit = json.loads(outputs["audit"])
    need(outputs["replay"] == audit["study_sha256"] == study_pin and audit["status"] == "PASS",
         "exact replay and independent audit")
    need(not stage.exists() and all(digest(src) == pin for src, pin in paths.items()),
         "temporary export removed and original source bytes unchanged")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "exact_replay": True, "independent_audit": audit, "gitless": True, "source_files": len(paths),
            "logical_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
            "denial_probes_per_process": 6, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "rehashed_wrong_energy_certificate_control": True,
            "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in paths.items()},
            "runtimes": {key: subprocess.check_output([p, "--version"], text=True).strip()
                         for key, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
