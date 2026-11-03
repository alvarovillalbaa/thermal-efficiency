"""Independent decimal accounting, complete replay, and representative physics."""

from collections import Counter, defaultdict
from dataclasses import asdict
from decimal import Decimal, localcontext
import gzip
import json
import math
from pathlib import Path
import statistics
import time

from thermal_efficiency import validate_trajectory
from thermal_efficiency.fixtures import plant, scenario
from thermal_efficiency.model import simulate
from thermal_efficiency.surrogate import two_node_step
from study import ROOT, encode, frozen, sha


def verify():
    protocol, freeze = frozen("main")
    for field, file in (("analysis_sha256", "scripts/report.py"), ("environment_sha256", "configs/environment.json"), ("calibration_sha256", "results/calibration.json")):
        assert freeze[field] == sha(ROOT/file), field
    ledger = json.loads(gzip.decompress((ROOT/"results/main/ledger.json.gz").read_bytes()))
    assert len(ledger["rows"]) == ledger["scheduled_count"] == protocol["scheduled_count"]
    assert len({r["run_id"] for r in ledger["rows"]}) == len(ledger["rows"])
    residual, intervals = 0., 0
    timings = defaultdict(list)
    started_cpu, started_wall = time.process_time(), time.perf_counter()
    for r in ledger["rows"]:
        assert r["status"] != "error", r["run_id"]
        with localcontext() as ctx:
            ctx.prec = 40
            total = Decimal(0)
            for t in r["trace"]:
                d = lambda k: Decimal(str(t[k]))
                dt = d("dt_h")
                power = d("compressor_heating_kw")+d("compressor_cooling_kw")+d("backup_kw")+d("auxiliary_kw")
                assert abs(power-d("electrical_kw")) < Decimal("1e-10")
                total += power*dt
                sign = Decimal(-1 if r["use_case"] == "cooling" else 1)
                bal = dt*(power-d("auxiliary_kw")+d("source_exchange_kw")+d("useful_cooling_kw")-d("useful_heating_kw"))-sign*(d("store_kwh")-d("initial_store_kwh")+d("storage_loss_kwh"))
                norm = max(Decimal(1), power*dt, d("useful_heating_kw")*dt, d("useful_cooling_kw")*dt)
                residual = max(residual, float(abs(bal)/norm))
                assert abs(bal)/norm < Decimal(".001"), r["run_id"]
                if r["use_case"] != "process":
                    C = Decimal(str(scenario(r["use_case"], r["regime"], r["world"], r["fault"]).capacitance_kwh_k))
                    delta = C*(d("temperature_c")-d("initial_temperature_c"))
                    assert abs(delta-(d("envelope_exchange_kwh")+dt*(d("internal_kw")+d("useful_heating_kw")-d("useful_cooling_kw")))) < Decimal("1e-9")
                intervals += 1
            assert abs(total-Decimal(str(r["metrics"]["electrical_kwh"]))) < Decimal("1e-8")
        s, p = scenario(r["use_case"], r["regime"], r["world"], r["fault"]), plant(r["architecture"])
        inputs = {"plant": asdict(p), "scenario": asdict(s)}
        import hashlib
        assert hashlib.sha256(encode(inputs)).hexdigest() == r["input_sha256"]
        rerun = simulate(p, s, protocol["controller_parameters"][r["controller"]])
        assert rerun["status"] == r["status"] and rerun["metrics"] == r["metrics"] and rerun["trace"] == r["trace"], r["run_id"]
        timings[r["controller"]].append(rerun["computation_s"])
    envelopes = 0
    for p in sorted((ROOT/"results").glob("*-envelope.json")):
        e = json.loads(p.read_text())
        verdict = validate_trajectory(e, e["witness_actions"])
        assert verdict["valid"] and e["witness_status"] == "feasible"
        assert all(abs(a-b) < 1e-9 for a, b in zip(verdict["electrical_kw"], e["witness_electrical_kw"]))
        envelopes += 1
    assert envelopes == 3
    # Independently integrate the second-order teacher at two resolutions.
    convergence = []
    for outside, q in ((-10., 6.), (35., -4.)):
        a = b = (20., 20.)
        maximum = 0.
        for _ in range(96):
            a = two_node_step(*a, outside, q, .25, 60)
            b = two_node_step(*b, outside, q, .25, 120)
            maximum = max(maximum, *(abs(x-y) for x, y in zip(a, b)))
        convergence.append(maximum)
    assert max(convergence) < .001
    return {"verified_rows": len(ledger["rows"]), "verified_intervals": intervals,
            "maximum_normalized_decimal_residual": residual, "exact_replay": True,
            "feasibility_envelopes": envelopes, "higher_order_step_size_max_error_c": max(convergence),
            "status_counts": dict(Counter(r["status"] for r in ledger["rows"])),
            "timing_diagnostic_s": {k: {"count": len(v), "median": statistics.median(v), "minimum": min(v), "maximum": max(v), "sum": sum(v)} for k, v in timings.items()},
            "verification_wall_s": time.perf_counter()-started_wall, "verification_cpu_s": time.process_time()-started_cpu,
            "provider_calls": 0, "purchased_spend_eur": 0, "empirical_validation": False,
            "fresh_installation": False, "hosted_ci": False}


if __name__ == "__main__":
    result = verify()
    p = ROOT/"docs/results/2026/11-04/verification.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(encode(result))
    print(json.dumps(result, indent=2))
