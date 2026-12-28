"""Verify variable-feedback extrema from a bounded read-only source tree."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_nist_room_hour_export import OWNER, WRAPPER, digest, need, read

STUDY = OWNER / "successors/nist-room-variable-feedback-v1.0.1"
FAILED = OWNER / "successors/nist-room-variable-feedback-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/nist-room-dual-feedback-delay-verification.json"


def verify(freeze_pin,study_pin,runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(freeze)==freeze_pin,"pinned variable delay freeze")
    method = read(freeze)
    pin = method["dual_delay_receipt_sha256"]
    need(digest(RECEIPT)==pin,"pinned prior dual-delay receipt")
    files = {OWNER / p:h for p,h in read(RECEIPT)["files_sha256"].items()}
    failure = FAILED / "results/failure.json"
    need(digest(failure)==method["first_failure_sha256"],"pinned initial budget failure")
    failed = read(failure)
    old_freeze = FAILED / "freeze.json"
    need(digest(old_freeze)==failed["freeze_sha256"],"pinned original method")
    files.update({failure:method["first_failure_sha256"],old_freeze:failed["freeze_sha256"],
                  FAILED / "results/first-attempt.json":failed["first_attempt_sha256"]})
    files.update({FAILED / n:h for n,h in read(old_freeze)["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    auditor = tool.with_name("audit_nist_room_variable_clock.py")
    files.update({RECEIPT:pin,freeze:freeze_pin,STUDY / "results/study.json":study_pin,
                  first:digest(first),tool:digest(tool),auditor:digest(auditor)})
    files.update({STUDY / n:h for n,h in method["files_sha256"].items()})
    for path,expected in files.items():
        need(path.resolve()==path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
             and digest(path)==expected,"verified confined source")
    size = sum(p.stat().st_size for p in files)
    need(size<=40*1024**2,"bounded hardlinked input stage")

    independent,controls = None,{}
    with TemporaryDirectory(prefix="en04-nist-variable-delay-",dir="/private/tmp") as tmp:
        stage = Path(tmp)/OWNER.name
        for src,expected in files.items():
            path = stage/src.relative_to(OWNER)
            path.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,path)
            need(digest(path)==expected,"same staged source bytes")
        need(not (stage / ".git").exists(),"no Git metadata")
        for action,runtime in runtimes.items():
            path = auditor if action=="audit" else STUDY / "run_grouped_delay.py"
            entry = str(path.relative_to(OWNER))
            cmd = [runtime,"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,action,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=600)
            need(got.returncode==0,got.stderr)
            if action=="audit":
                independent=json.loads(got.stdout)
                need(independent["status"]=="PASS" and independent["study_sha256"]==study_pin,"same independent audit")
                cmd[-1]="0"*64
                controls[action]="wrong study pin rejected"
            else:
                need(got.stdout.strip()==study_pin,"byte-identical variable delay replay")
                cmd[-3]="0"*64
                controls[action]="wrong freeze pin rejected"
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            need(bad.returncode!=0 and "pinned" in bad.stderr,"wrong study or freeze hash unexpectedly admitted")
            print(f"Gitless variable delay {action} passed",file=sys.stderr,flush=True)
    need(not Path(tmp).exists() and all(digest(src)==h for src,h in files.items()),"stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"exact_replay":True,
            "independent_audit":independent,"wrong_pin_controls":controls,"source_files":len(files),"logical_bytes":size,
            "payload_bytes_copied":0,"gitless":True,"temporary_export_removed":True,"denial_probes_per_process":6,
            "files_sha256":{str(src.relative_to(OWNER)):h for src,h in files.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args=cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
