"""Execute or exactly replay a frozen, bounded synthetic EN-04 study."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import gzip
import itertools
import json
from pathlib import Path
import subprocess
import time

from thermal_efficiency.fixtures import plant, scenario
from thermal_efficiency.model import simulate

ROOT = Path(__file__).resolve().parents[1]


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_hashes():
    paths = list((ROOT/"src").rglob("*.py"))+[ROOT/"scripts/study.py"]
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}


def frozen(stage):
    p = ROOT/f"experiments/{stage}-freeze.json"
    freeze = json.loads(p.read_text())
    protocol_path = ROOT/f"experiments/{stage}-protocol.json"
    if freeze["protocol_sha256"] != sha(protocol_path) or freeze["source_sha256"] != source_hashes():
        raise ValueError("protocol/source changed after freeze; preserve outcomes and register a new version")
    if freeze["fixture_manifest_sha256"] != sha(ROOT/"data/manifests/catalog.json"):
        raise ValueError("fixture semantics changed after freeze")
    return json.loads(protocol_path.read_text()), freeze


def execute(stage, replay=False):
    protocol, freeze = frozen(stage)
    started = time.perf_counter()
    rows = []
    factors = [protocol[k] for k in ("use_cases", "regimes", "worlds", "faults", "architectures", "controllers")]
    for use, regime, world, fault, arch, control in itertools.product(*factors):
        if time.perf_counter()-started > protocol["max_wall_time_s"]:
            raise RuntimeError("wall-time ceiling reached; no silent partial study")
        s, p = scenario(use, regime, world, fault), plant(arch)
        record = {"run_id": f"{s.scenario_id}-{arch}-{control}", "scenario_id": s.scenario_id,
                  "use_case": use, "regime": regime, "world": world, "fault": fault,
                  "architecture": arch, "controller": control,
                  "input_sha256": hashlib.sha256(encode({"plant": asdict(p), "scenario": asdict(s)})).hexdigest()}
        try:
            intervention = protocol.get("controller_parameters", {}).get(control, control)
            result = simulate(p, s, intervention)
            if result["metrics"]["maximum_normalized_balance_residual"] > .001:
                raise RuntimeError("conservation gate failed; stop study")
            record.update(status=result["status"], metrics=result["metrics"], trace=result["trace"])
        except (ValueError, KeyError, TypeError) as error:
            record.update(status="error", error=str(error))
        rows.append(record)
    if len(rows) != protocol["scheduled_count"]:
        raise ValueError("scheduled denominator mismatch")
    result = {"protocol_id": protocol["protocol_id"], "protocol_sha256": freeze["protocol_sha256"],
              "source_sha256": freeze["source_sha256"], "scheduled_count": len(rows),
              "attempted_count": len(rows), "unattempted_count": 0, "provider_calls": 0,
              "purchased_spend_eur": 0, "rows": rows}
    out = ROOT/f"results/{stage}/ledger.json.gz"
    if replay:
        if result != json.loads(gzip.decompress(out.read_bytes())):
            raise ValueError(f"{stage} replay changed numerical/semantic outcomes")
    else:
        if out.exists():
            raise ValueError("first outcomes already exist; use replay")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(gzip.compress(encode(result), mtime=0))
        (out.parent/"execution.json").write_bytes(encode({
            "completed_at": datetime.now(timezone.utc).isoformat(), "wall_s": time.perf_counter()-started,
            "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "ledger_sha256": sha(out), "source_sha256": source_hashes(),
            "compute": "local CPU; no GPU/provider calls; electrical energy not instrumented"}))
    print(json.dumps({"stage": stage, "mode": "replay" if replay else "execute", "rows": len(rows),
                      "feasible": sum(r["status"] == "feasible" for r in rows),
                      "infeasible": sum(r["status"] == "infeasible" for r in rows),
                      "errors": sum(r["status"] == "error" for r in rows)}))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=("pilot", "main"))
    p.add_argument("--replay", action="store_true")
    args = p.parse_args()
    execute(args.stage, args.replay)
