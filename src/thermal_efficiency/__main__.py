import argparse
import json
from pathlib import Path
import sys

from . import export_flexibility, fit_surrogate, simulate
from .fixtures import demo_inputs


def main():
    parser = argparse.ArgumentParser(description="EN-04 offline hypothetical thermal SDK")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    for name in ("simulate", "envelope", "fit-surrogate"):
        p = sub.add_parser(name)
        p.add_argument("input", type=Path)
        if name == "simulate":
            p.add_argument("--controller", choices=("rule", "predictive"), default="rule")
    args = parser.parse_args()
    try:
        data = demo_inputs() if args.command == "demo" else json.loads(args.input.read_text())
        if args.command in ("demo", "simulate"):
            result = simulate(data["plant"], data["scenario"], "predictive" if args.command == "demo" else args.controller)
            if args.command == "demo":
                result = {k: v for k, v in result.items() if k != "trace"}
        elif args.command == "envelope":
            result = export_flexibility(data, len(data["scenario"]["intervals"]))
        else:
            result = fit_surrogate(data["calibration_data"], data["protocol"])
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
