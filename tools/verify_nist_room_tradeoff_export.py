"""Verify exact paired count bounds from a bounded read-only source tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import OWNER, WRAPPER, digest, need, read

STUDY = OWNER / "successors/nist-room-feedback-tradeoff-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/nist-room-variable-feedback-verification.json"


def check(stage, freeze_pin, study_pin, action, runtime):
    entry = str((STUDY / "run_tradeoff.py").relative_to(OWNER))
    cmd = [runtime,"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,action,
           "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
    outcome = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=600)
    need(outcome.returncode==0,outcome.stderr)
    if action=="audit":
        audit = json.loads(outcome.stdout)
        need(audit["status"]=="PASS" and audit["study_sha256"]==study_pin,"same independent audit")
        kind,index = "study",-1
    else:
        need(outcome.stdout.strip()==study_pin,"byte-identical tradeoff replay")
        audit = None
        kind,index = "freeze",-3
    cmd[index] = "0"*64
    bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
    need(bad.returncode!=0 and "pinned" in bad.stderr,"incorrect pin refused")
    print(f"Gitless room tradeoff {action} passed",file=sys.stderr,flush=True)
    return audit,f"wrong {kind} pin rejected"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(freeze)==freeze_pin,"pinned tradeoff method")
    method = read(freeze)
    pin = method["variable_feedback_receipt_sha256"]
    need(digest(RECEIPT)==pin,"pinned variable-feedback receipt")
    files = {OWNER / p:h for p,h in read(RECEIPT)["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    files.update({RECEIPT:pin,freeze:freeze_pin,STUDY / "results/study.json":study_pin,
                  first:digest(first),tool:digest(tool)})
    files.update({STUDY / name:h for name,h in method["files_sha256"].items()})
    for path,expected in files.items():
        need(path.resolve()==path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
             and digest(path)==expected,"confined checked input")
    size = sum(p.stat().st_size for p in files)
    need(size<=40*1024**2,"bounded hardlinked input stage")

    with TemporaryDirectory(prefix="en04-nist-room-tradeoff-",dir="/private/tmp") as tmp:
        stage = Path(tmp)/OWNER.name
        for src,expected in files.items():
            dst = stage/src.relative_to(OWNER)
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
            need(digest(dst)==expected,"pinned staged payload")
        need(not (stage / ".git").exists(),"no Git metadata")
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = {action:pool.submit(check,stage,freeze_pin,study_pin,action,runtime)
                     for action,runtime in runtimes.items()}
            results = {action:task.result() for action,task in tasks.items()}
    need(not Path(tmp).exists() and all(digest(src)==h for src,h in files.items()),
         "removed stage and retained inputs")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,
            "exact_replay":True,"independent_audit":results["audit"][0],
            "wrong_pin_controls":{k:v[1] for k,v in results.items()},
            "source_files":len(files),"logical_bytes":size,"payload_bytes_copied":0,
            "gitless":True,"temporary_export_removed":True,"denial_probes_per_process":6,
            "files_sha256":{str(p.relative_to(OWNER)):h for p,h in files.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
