"""Capture or replay the frozen study using integer recurrences."""

import argparse
import importlib.util
from pathlib import Path
import sys

from integer_paths import compile_endpoint, endpoint, recurse, scores, source_scale

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parent / "nist-room-forcing-v1"


def original_runner():
    spec = importlib.util.spec_from_file_location("registered_room_forcing_design", DESIGN / "run.py")
    runner = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(DESIGN))
    try:
        spec.loader.exec_module(runner)
    finally:
        sys.path.pop(0)
    return runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "replay"))
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    basis = original_runner()
    pin = args.freeze_sha256
    freeze = basis.load(HERE / "freeze.json")
    plan = basis.load(HERE / "protocol.json")
    original = plan["design_freeze_sha256"]
    design = basis.load(DESIGN / "freeze.json")
    basis.require(basis.digest(HERE / "freeze.json") == pin and freeze["version"] == plan["version"]
                  and freeze["before_first_integer_calculation"]
                  and basis.digest(DESIGN / "freeze.json") == original and design["before_first_calculation"],
                  "bound original and execution protocols")
    for base, manifest in ((HERE, freeze), (DESIGN, design)):
        for name, sha in manifest["files_sha256"].items():
            basis.require(basis.digest(base / name) == sha, f"unchanged frozen file {name}")
    scientific_plan = basis.load(DESIGN / "protocol.json")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(basis.encoded({"exclusive": True, "execution_freeze_sha256": pin,
                                        "design_freeze_sha256": original}))
    bound_source = basis.source

    def source(conditions):
        data = bound_source(conditions)
        parent, _, _, _, _, edges, _ = data
        scale = source_scale(edges, conditions)
        parent.recursive = lambda card, initial, steps: recurse(card, initial, steps, scale)
        basis.closed_form = lambda card, horizon: compile_endpoint(card, horizon, scale)
        basis.check_endpoint = lambda initial, steps, closure: endpoint(initial, steps, closure, scale)
        return data

    original_evaluation = basis.evaluate_horizon

    def traced(*parameters):
        print(f"Scoring {len(parameters[0])} room windows at {parameters[-1]} h", flush=True)
        return original_evaluation(*parameters)

    basis.source = source
    basis.scores = scores
    basis.evaluate_horizon = traced
    data = basis.calculate(scientific_plan, original)
    payload = basis.encoded(data)
    reference = DESIGN / "results/study.json"
    if reference.exists():
        basis.require(reference.read_bytes() == payload, "exact rational-reference parity")
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(payload)
    else:
        basis.require(dest.read_bytes() == payload, "byte-identical forcing study")
    print(basis.encoded({"status": "PASS", "design_freeze_sha256": original,
                         "execution_freeze_sha256": pin, "scientific_sha256": basis.digest(dest),
                         "rational_reference_compared": reference.exists(), "counts": data["counts"]}).decode(), end="")


if __name__ == "__main__":
    main()
