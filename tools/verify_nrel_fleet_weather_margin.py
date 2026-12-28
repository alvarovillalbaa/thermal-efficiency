"""Reproduce the NREL margins and independently verify the subset certificates."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as Q
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import OWNER, WRAPPER, digest, need, read

STUDY = OWNER / "successors/nrel-fleet-weather-margin-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze, result = STUDY / "freeze.json", STUDY / "results/study.json"
    need(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned margin results")
    method = read(freeze)
    paths = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    for path in (Path(__file__).resolve(), result.with_name("first-attempt.json")):
        paths[path] = digest(path)
    paths.update({freeze: freeze_pin, result: study_pin})
    size = sum(path.stat().st_size for path in paths)
    need(size < 4 * 1024**2, "bounded fleet margin export")
    entry = str((STUDY / "run_margin.py").relative_to(OWNER))
    with TemporaryDirectory(prefix="en04-fleet-margin-proof-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in paths.items():
            path = src.relative_to(OWNER)
            need(src.resolve() == src and ".git" not in path.parts and digest(src) == pin, "confined verified input")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == pin, "identical staged sources")
        need(not any(stage.rglob(".git")), "Gitless margin export")

        def action(name, freeze_arg=freeze_pin, study_arg=study_pin):
            cmd = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, name,
                   "--freeze-sha256", freeze_arg, "--study-sha256", study_arg]
            return subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=420)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, raw = pool.map(action, ("replay", "audit"))
        need(replay.returncode == raw.returncode == 0, replay.stderr + raw.stderr)
        audit = json.loads(raw.stdout)
        need(replay.stdout.strip() == audit["study_sha256"] == study_pin and audit["status"] == "PASS",
             "exact fleet margin replay and independent proof")
        bad_freeze = action("replay", freeze_arg="0"*64)
        bad_study = action("audit", study_arg="0"*64)
        need(bad_freeze.returncode != 0 and "pinned fleet margin method" in bad_freeze.stderr
             and bad_study.returncode != 0 and "pinned fleet margin outcome" in bad_study.stderr,
             "incorrect method and study pins refused")

        staged = stage / result.relative_to(OWNER)
        tamper = read(staged)
        card = tamper["arms"]["pooled_uniform"]["2"]["margin_by_count"]["1"]
        card["margin_share"] = str(Q(card["margin_share"]) + Q(1, 100))
        staged.unlink()
        staged.write_text(json.dumps(tamper), encoding="utf-8")
        bad_margin = action("audit", study_arg=digest(staged))
        need(bad_margin.returncode != 0 and "literal witness attains the claimed reversal margin" in bad_margin.stderr,
             "incorrect margin rejected with valid digest")
    need(not stage.exists() and all(digest(src) == pin for src, pin in paths.items()), "export removed")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "exact_replay": True, "independent_audit": audit, "gitless": True, "logical_source_bytes": size,
            "source_files": len(paths), "temporary_export_removed": True, "payload_bytes_copied": 0,
            "denial_probes_per_process": 6, "negative_controls": {"wrong_pins": 2, "rehashed_inflated_margin": 1},
            "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in paths.items()},
            "runtimes": {name: subprocess.check_output([p, "--version"], text=True).strip()
                         for name, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
