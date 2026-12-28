"""Replay the published warm-bin compatibility calculations in a Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import OWNER, WRAPPER, digest, need, read

STUDY = OWNER / "successors/nrel-warm-bin-residual-v1"


def verify(freeze_pin,study_pin,runtimes):
    freeze,result = STUDY / "freeze.json",STUDY / "results/study.json"
    need(digest(freeze)==freeze_pin and digest(result)==study_pin,"pinned warm-bin inputs")
    method = read(freeze)
    paths = {OWNER / p:h for p,h in method["source_sha256"].items()}
    paths.update({STUDY / name:h for name,h in method["files_sha256"].items()})
    first = result.with_name("first-attempt.json")
    paths.update({freeze:freeze_pin,result:study_pin,first:digest(first)})
    here = Path(__file__).resolve()
    paths.update({p:digest(p) for p in (here,here.with_name("verify_nist_room_hour_export.py"))})
    size = sum(path.stat().st_size for path in paths)
    need(size<1024**2,"bounded warm-bin export")
    with TemporaryDirectory(prefix="en04-warm-bin-stage-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,pin in paths.items():
            path = src.relative_to(OWNER)
            need(src.resolve()==src and ".git" not in path.parts and digest(src)==pin,"confined source payload")
            dst = stage / path
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
            need(digest(dst)==pin,"unchanged staged source")
        need(not any(stage.rglob(".git")),"Gitless stage")
        entry = str((STUDY / "run_warm_bin.py").relative_to(OWNER))

        def action(name):
            cmd = [runtimes[name],"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,name,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,capture_output=True,text=True,timeout=60)
            need(got.returncode==0,got.stderr)
            cmd[-3 if name=="replay" else -1] = "0"*64
            bad = subprocess.run(cmd,cwd=stage,capture_output=True,text=True,timeout=20)
            need(bad.returncode!=0 and "pinned warm-bin" in bad.stderr,"incorrect pin refused")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay,raw = pool.map(action,("replay","audit"))
    audit = json.loads(raw)
    need(replay==audit["study_sha256"]==study_pin and audit["status"]=="PASS","exact replay and independent audit")
    need(not stage.exists() and all(digest(src)==pin for src,pin in paths.items()),"temporary stage removed and sources unchanged")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"exact_replay":True,
            "independent_audit":audit,"gitless":True,"source_files":len(paths),"logical_bytes":size,
            "payload_bytes_copied":0,"temporary_export_removed":True,"denial_probes_per_process":6,
            "wrong_pin_controls":{"replay":"freeze","audit":"study"},
            "files_sha256":{str(src.relative_to(OWNER)):pin for src,pin in paths.items()},
            "runtimes":{key:subprocess.check_output([p,"--version"],text=True).strip() for key,p in runtimes.items()}}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    proof = verify(args.freeze_sha256,args.study_sha256,{"replay":args.replay_python,"audit":args.audit_python})
    print(json.dumps(proof,sort_keys=True,indent=2))
