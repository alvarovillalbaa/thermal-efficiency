"""Replay the NREL resistance attribution study in a Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import OWNER, WRAPPER, digest, need, read

STUDY = OWNER/"successors/nrel-auxiliary-energy-share-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY/"freeze.json"
    need(digest(freeze)==freeze_pin,"pinned auxiliary share method")
    method = read(freeze)
    paths = {OWNER / p:h for p,h in method["source_sha256"].items()}
    paths.update({STUDY / n:h for n,h in method["files_sha256"].items()})
    first = STUDY/"results/first-attempt.json"
    paths.update({freeze:freeze_pin,STUDY/"results/study.json":study_pin,first:digest(first)})
    here = Path(__file__).resolve()
    for p in (here,here.with_name("verify_nist_room_hour_export.py")):
        paths[p] = digest(p)
    size = sum(path.stat().st_size for path in paths)
    need(size < 1024**2,"bounded field summary export")
    with TemporaryDirectory(prefix="en04-aux-energy-share-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,pin in paths.items():
            relative = src.relative_to(OWNER)
            need(src.resolve() == src and ".git" not in relative.parts and digest(src) == pin,"confined verified table inputs")
            dest = stage/relative
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dest)
            need(digest(dest) == pin,"identical staged sources")
        need(not any(stage.rglob(".git")),"Gitless field summary stage")
        entry = str((STUDY/"run_energy_share.py").relative_to(OWNER))

        def verify_action(action):
            cmd = [runtimes[action],"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,action,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=60)
            need(got.returncode == 0,got.stderr)
            cmd[-3 if action == "replay" else -1] = "0" * 64
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=20)
            need(bad.returncode != 0 and "pinned auxiliary share" in bad.stderr,"incorrect pin refused")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action,("replay","audit"))
    audit = json.loads(independent)
    need(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "exact replay and independently checked electrical bounds")
    need(not stage.exists() and all(digest(src) == pin for src,pin in paths.items()),"stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"exact_replay":True,
            "independent_audit":audit,"gitless":True,"source_files":len(paths),"logical_bytes":size,
            "payload_bytes_copied":0,"temporary_export_removed":True,"denial_probes_per_process":6,
            "wrong_pin_controls":{"replay":"freeze","audit":"study"},
            "files_sha256":{str(src.relative_to(OWNER)):pin for src,pin in paths.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    proof = verify(args.freeze_sha256,args.study_sha256,{"replay":args.replay_python,"audit":args.audit_python})
    print(json.dumps(proof,sort_keys=True,indent=2))
