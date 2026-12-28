"""Audit the first capture with hashable prefix-verifier weights."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from audit_robust import admit, audit, bind, encode, recorded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, model, margins, tree, accepted, witnesses, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    weights = [tuple(weight) for weight in accepted["weights"]]
    result = audit(plan, model, margins, tree, accepted | {"weights": weights}, witnesses, study, args.freeze_sha256)
    print(encode(result | {"study_sha256": args.study_sha256, "audit_version": "1.0.1"}).decode(), end="")


if __name__ == "__main__":
    main()
