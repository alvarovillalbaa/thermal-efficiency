"""Replay the frozen joint weather method with exact rational JSON encoding."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nrel-joint-weather-reversals-v1")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_joint as prior
from audit_joint import audit
from run_joint import build, claim, digest, need, read


def bind():
    *inputs, frozen = prior.bind()
    deviation = read(HERE / "deviation.json")
    previous_pin = deviation["predecessor_freeze_sha256"]
    need(digest(prior.FREEZE) == previous_pin and read(prior.FREEZE) == frozen, "same frozen failed predecessor")
    attempt, failure, empty = (prior.OUT / n for n in ("first-attempt.json", "capture-failure.json", "study.json"))
    lost = read(failure)
    need(read(attempt)["freeze_sha256"] == lost["freeze_sha256"] == previous_pin
         and digest(attempt) == lost["first_attempt_sha256"]
         and lost["status"] == "FAILED_BEFORE_RESULT" and empty.stat().st_size == 0
         and digest(empty) == lost["empty_study_sha256"], "preserved first attempt and failure")
    sources = frozen["source_sha256"] | {str((PARENT / n).relative_to(OWNER)): h for n, h in frozen["files_sha256"].items()}
    sources |= {str(f.relative_to(OWNER)): digest(f) for f in (prior.FREEZE, attempt, failure, empty)}
    files = ("README.md", "deviation.json", "run_encoded.py")
    method = {"study": deviation["study"], "source_sha256": sources,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return *inputs, method


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh versioned weather result")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned encoded weather method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        output = encode(build(*inputs, marker))
        with study.open("xb") as file:
            file.write(output)
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned encoded weather result")
    if args.action == "replay":
        need(study.read_bytes() == encode(build(*inputs, marker)), "byte-identical encoded weather replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
