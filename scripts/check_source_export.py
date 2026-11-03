"""Replay tracked source without Git/network and remove the owned temp export."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

from study import ROOT, encode, sha


DRIVER = """import runpy,sys
def deny(event,args):
 if event.startswith('socket.') or event in ('subprocess.Popen','os.system'): raise RuntimeError('offline export denies network/subprocess')
sys.addaudithook(deny)
path=sys.argv[1];sys.argv=sys.argv[1:]
runpy.run_path(path,run_name='__main__')
"""


def check(contracts_repo, dependency_site):
    results = []
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    with tempfile.TemporaryDirectory(prefix="en04-source-export-") as temporary:
        work = Path(temporary)
        export = work/"thermal-efficiency"
        for f in filter(None, files):
            target = export/f
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/f, target)
        contracts = work/"research-contracts"
        shutil.copytree(contracts_repo/"src/research_contracts", contracts/"src/research_contracts",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        assert not (export/".git").exists()
        def run(name, directory, script, args=()):
            env = {"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
                   "PYTHONPATH": os.pathsep.join([str(directory/"src"), str(directory/"scripts"), str(dependency_site)])}
            command = [sys.executable, "-S", "-c", DRIVER, script, *args]
            p = subprocess.run(command, cwd=directory, env=env, capture_output=True, text=True, timeout=60)
            results.append({"name": name, "exit_code": p.returncode, "output_tail": (p.stdout+p.stderr)[-800:]})
            if p.returncode:
                raise ValueError(results[-1])
        run("unit", export, "tests/unit/test_physics.py")
        run("surrogate-unit", export, "tests/unit/test_surrogate.py")
        run("main-exact-replay", export, "scripts/study.py", ["main", "--replay"])
        run("calibration-replay", export, "scripts/calibrate.py", ["--replay"])
        run("report-replay", export, "scripts/report.py", ["--replay"])
        run("decimal-all-rows-and-envelope", export, "scripts/verify.py")
        run("FND01-and-domain-schemas", export, "scripts/check_contracts.py", ["--contracts-repo", str(contracts)])
        for stage, archive in (("pilot", "results/pilot/source.tar.gz"), ("main", "results/main-v1/source.tar.gz")):
            capsule = work/("pilot-original" if stage == "pilot" else "main-v1-original")
            capsule.mkdir()
            with tarfile.open(export/archive) as tar:
                tar.extractall(capsule, filter="data")
            target = capsule/f"results/{stage}/ledger.json.gz"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(export/("results/pilot/ledger.json.gz" if stage == "pilot" else "results/main-v1/ledger.json.gz"), target)
            run("original-pilot-replay" if stage == "pilot" else "retained-v1-replay", capsule, "scripts/study.py", [stage, "--replay"])
        tracked = {f: sha(ROOT/f) for f in filter(None, files)}
    assert not Path(temporary).exists()
    receipt = {"gitless": True, "network_disabled": True, "subprocess_disabled_inside_checks": True,
               "temporary_export_removed": True, "checks": results, "tracked_source_hashes": tracked,
               "dependency_source": "Existing read-only JSON Schema site-packages and copied FND-01 package",
               "fresh_installation": False, "hosted_ci": False}
    target = ROOT/"docs/results/2026/11-04/source-export.json"
    target.write_bytes(encode(receipt))
    print(json.dumps({"checks": len(results), "all_passed": True, "temporary_export_removed": True}))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--contracts-repo", type=Path, required=True)
    p.add_argument("--dependency-site", type=Path, required=True)
    args = p.parse_args()
    check(args.contracts_repo.resolve(), args.dependency_site.resolve())
