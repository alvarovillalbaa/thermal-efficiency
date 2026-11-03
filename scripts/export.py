"""Export immutable EN-04 payloads and FND-01 v0.1.0 envelopes."""

from dataclasses import asdict
import gzip
import itertools
import json
import subprocess

from thermal_efficiency import export_flexibility, validate_trajectory
from thermal_efficiency.fixtures import plant, scenario
from study import ROOT, encode, sha


LIMITS = ["Invented thermal maps and scenarios; no empirical equipment or climate validation.",
          "Simulation verification and exact replay do not establish physical qualification."]


def export():
    out = ROOT/"results/contracts"
    out.mkdir(parents=True, exist_ok=True)
    protocol = json.loads((ROOT/"experiments/main-protocol.json").read_text())
    execution = json.loads((ROOT/"results/main/execution.json").read_text())
    revision = execution["code_revision"]
    records = []
    for use, regime, world, fault in itertools.product(*(protocol[k] for k in ("use_cases", "regimes", "worlds", "faults"))):
        records.append(asdict(scenario(use, regime, world, fault)))
    (ROOT/"data/scenarios.json.gz").write_bytes(gzip.compress(encode(records), mtime=0))
    for use in protocol["use_cases"]:
        inputs = {"plant": asdict(plant("recovery-storage")), "scenario": asdict(scenario(use))}
        envelope = export_flexibility(inputs, 24)
        validate_trajectory(envelope, envelope["witness_actions"])
        (ROOT/f"results/{use}-envelope.json").write_bytes(encode(envelope))
    def ref(name, path, scope="payload"):
        return {"artifact_id": name, "sha256": sha(ROOT/path), "hash_scope": scope, "locator": path}
    artifacts = {}
    paths = {"scenarios": "data/scenarios.json.gz", "catalog": "data/manifests/catalog.json",
             "ledger": "results/main/ledger.json.gz", "analysis": "reports/comparison.json",
             "surrogate": "results/calibration.json",
             **{f"{u}-envelope": f"results/{u}-envelope.json" for u in protocol["use_cases"]}}
    for name, path in paths.items():
        doc = {"schema_version": "0.1.0", "artifact_id": f"en04-{name}-v1", "project_id": "EN-04",
               "artifact_type": "ThermalEnvelope" if name.endswith("envelope") else f"thermal-{name}",
               "producer_version": "0.1.1", "payload_path": path, "payload_sha256": sha(ROOT/path),
               "payload_schema": "urn:en04:thermal-envelope:0.1.0" if name.endswith("envelope") else f"urn:en04:{name}:0.1.0",
               "evidence_class": "synthetic_fixture" if name in ("scenarios", "catalog") else "simulated",
               "units": {"power": "kW", "energy": "kWh", "temperature": "degC", "flow": "kg/s", "cost": "EUR"},
               "provenance": {"source_refs": ["invented-thermal-fixtures-v1", "EN-04-spec-2026-10-28"],
                              "created_at": execution["completed_at"], "producer_revision": revision,
                              "parent_artifact_ids": [] if name in ("scenarios", "catalog") else ["en04-scenarios-v1", "en04-catalog-v1"]},
               "limitations": LIMITS}
        (out/f"{name}.artifact.json").write_bytes(encode(doc))
        artifacts[name] = doc
    dataset = {"schema_version": "0.1.0", "dataset_id": "en04-synthetic-data-v1", "project_id": "EN-04",
               "payload": ref("en04-scenarios-v1", "data/scenarios.json.gz"),
               "source_url": "urn:en04:invented-thermal-fixtures:v1", "source_version": "0.1.1",
               "accessed_on": "2026-11-04", "evidence_class": "synthetic_fixture",
               "rights": {"status": "permission_confirmed", "basis": "Original invented fixtures for user-authorized private research development",
                          "allowed_uses": ["private research", "offline verification"], "redistribution": "requires_review"},
               "sensitivity": "synthetic_only", "row_count": len(records),
               "splits": [{"name": "designed-sensitivity", "record_ids": [r["scenario_id"] for r in records]}],
               "split_policy": {"grouping_key": "scenario_id (whole 24 h trajectory)",
                                "time_policy": "Explicit UTC horizon-start forecasts; surrogate calibration groups precede held-out groups",
                                "deduplication_policy": "Named factorial scenarios; no claim of independent sampled days",
                                "holdout_access_policy": "Main frozen after pilot-only tuning; no main outcome tunes controllers"},
               "parent_dataset_ids": [], "limitations": LIMITS}
    (out/"dataset.json").write_bytes(encode(dataset))
    arms = []
    for arch, control in itertools.product(protocol["architectures"], protocol["controllers"]):
        arm = f"{arch}-{control}"
        config = {"plant": asdict(plant(arch)), "controller": protocol["controller_parameters"][control]}
        path = f"configs/{arm}.json"
        (ROOT/path).write_bytes(encode(config))
        arms.append({"arm_id": arm, "kind": "classical", "configuration_ref": path,
                     "configuration_sha256": sha(ROOT/path),
                     "budget": {"max_model_calls": 0, "max_tool_calls": 0, "max_input_tokens": 0,
                                "max_output_tokens": 0, "max_wall_time_ms": 60000,
                                "max_spend": {"amount": 0, "currency": "EUR"}}})
    experiment = {"schema_version": "0.1.0", "experiment_id": "en04-factorial-v2", "project_id": "EN-04",
                  "study_stage": "fixture", "protocol_id": protocol["protocol_id"],
                  "protocol_sha256": sha(ROOT/"experiments/main-protocol.json"), "code_revision": revision,
                  "dependency_lock_sha256": sha(ROOT/"configs/environment.json"),
                  "input_artifacts": [ref("en04-scenarios-v1", "data/scenarios.json.gz"), ref("en04-catalog-v1", "data/manifests/catalog.json")],
                  "input_manifests": [ref("en04-scenarios-v1", "results/contracts/scenarios.artifact.json", "manifest"),
                                      ref("en04-synthetic-data-v1", "results/contracts/dataset.json", "manifest"),
                                      ref("en04-catalog-v1", "results/contracts/catalog.artifact.json", "manifest")],
                  "arms": arms, "scenario_ids": [r["scenario_id"] for r in records],
                  "seed_policy": "No stochastic plant; joint designed parameter corners. Whole-block resampling uses seed 404.",
                  "repetitions_per_scenario": 1, "independent_unit": "Designed whole-day scenario; zero measured units",
                  "split_policy": protocol["primary_eligibility"],
                  "metrics": [{"metric_id": "electrical-energy", "definition": "Total electrical input including compressors, auxiliaries and heat backup",
                               "unit": "kWh", "direction": "minimize", "denominator": "One complete 24 h matched-service scenario",
                               "aggregation": "Separate nominal arm mean; combined stress arms not estimated when any service failure occurs"}],
                  "primary_metric_id": "electrical-energy", "failure_policy": protocol["failure_policy"],
                  "analysis_plan": protocol["analysis"], "stopping_rule": "1296 attempts or 60 s ceiling; no retries/providers",
                  "limitations": LIMITS}
    (out/"experiment.json").write_bytes(encode(experiment))
    ledger = json.loads(gzip.decompress((ROOT/"results/main/ledger.json.gz").read_bytes()))
    for arm in arms:
        for subset in ("nominal", "all"):
            group = [r for r in ledger["rows"] if f"{r['architecture']}-{r['controller']}" == arm["arm_id"] and (subset == "all" or r["fault"] == "nominal")]
            valid = [r for r in group if r["status"] == "feasible"]
            failed = len(group)-len(valid)
            doc = {"schema_version": "0.1.0", "result_id": f"en04-{arm['arm_id']}-{subset}-v1", "project_id": "EN-04",
                   "experiment_id": experiment["experiment_id"], "arm_id": arm["arm_id"], "metric_id": "electrical-energy", "evidence_class": "simulated",
                   "scheduled_count": len(group), "unattempted_count": 0, "unattempted_reasons": [],
                   "attempted_count": len(group), "valid_count": len(valid), "failed_count": failed,
                   "independent_unit_count": len({(r["use_case"], r["regime"], r["world"]) for r in group}),
                   "estimate": {"status": "not_estimated" if failed else "reported",
                                "value": None if failed else sum(r["metrics"]["electrical_kwh"] for r in valid)/len(valid),
                                "unit": "kWh", "method": f"{subset} designed-case descriptive mean; no estimate if any service failure. Use paired report for architecture/control effects."},
                   "failures": [{"type": "service-or-simulator-failure", "count": failed}] if failed else [],
                   "analysis_artifact": ref("en04-analysis-v1", "reports/comparison.json"), "limitations": LIMITS}
            path = out/f"{arm['arm_id']}-{subset}.result.json"
            path.write_bytes(encode(doc))
    bundle = {"dataset": dataset, "experiment": experiment,
              "result": json.loads((out/"reference-rule-nominal.result.json").read_text()),
              "bindings": {"protocol": {"locator": "experiments/main-protocol.json", "sha256": sha(ROOT/"experiments/main-protocol.json")},
                           "dependency_lock": {"locator": "configs/environment.json", "sha256": sha(ROOT/"configs/environment.json")}}}
    (out/"bundle.json").write_bytes(encode(bundle))
    print(json.dumps({"artifacts": len(artifacts), "results": 16, "datasets": 1, "experiments": 1, "envelopes": 3}))


if __name__ == "__main__":
    export()
