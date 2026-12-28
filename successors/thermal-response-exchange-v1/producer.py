"""Original EN-04 plant responses for immutable complete-trajectory exchange."""
import argparse
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path

import thermal_efficiency.model as original

VERSION="en04-thermal-response-exchange/1.0.0"
HERE=Path(__file__).resolve().parent
OWNER=HERE.parents[1]
LOADED_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
ORIGINAL_FREEZE_SHA256="9aefaa2beb7c386c87c4b37ae63828c481b600e9bd2ed9822b74d34bbc81f0d2"


def implementation():
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=LOADED_SHA256:raise ValueError("loaded thermal producer source changed")
    return LOADED_SHA256


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def original_binding():
    if Path(original.__file__).resolve()!=OWNER/"src/thermal_efficiency/model.py":
        raise ValueError("unsupported imported thermal model")
    raw=(OWNER/"experiments/main-freeze.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ORIGINAL_FREEZE_SHA256:raise ValueError("original thermal freeze binding changed")
    freeze=json.loads(raw)
    for name,expected in freeze["source_sha256"].items():
        if hashlib.sha256((OWNER/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("original frozen source changed: "+name)
    return freeze["source_sha256"]


def inputs(protocol,case):
    """No main-study simulation here; forcing is fixed before first execution."""
    start=datetime.fromisoformat(protocol["start_utc"].replace("Z","+00:00"))
    stamp=lambda value:value.astimezone(timezone.utc).isoformat().replace("+00:00","Z")
    f=protocol["forcing"];tariff=protocol["tariff_eur_kwh"];rows=[]
    for index in range(protocol["hours"]):
        hour=index%24
        outside=case["mean_outdoor_c"]+f["daily_outdoor_amplitude_c"]*math.sin(2*math.pi*(hour-8)/24)
        rows.append({"start_utc":stamp(start+timedelta(hours=index)),"end_utc":stamp(start+timedelta(hours=index+1)),
                     "forecast_issued_utc":stamp(start),"outdoor_c":outside,"forecast_outdoor_c":outside,
                     "internal_kw":f["day_internal_kw"] if 8<=hour<18 else f["night_internal_kw"],
                     "heat_kw":0.,"cool_kw":0.,"price_eur_kwh":tariff["night"] if hour<tariff["night_end_hour"] else tariff["peak"] if tariff["peak_hours"][0]<=hour<tariff["peak_hours"][1] else tariff["other"],
                     "emissions_kg_kwh":.2,"occupied":True})
    plant=original.ThermalPlant(plant_id="t2-storage-heating",storage_kwh=protocol["plant"]["storage_kwh"])
    scenario=original.ThermalScenario(scenario_id=case["scenario_id"],use_case="heating",intervals=tuple(rows),
        supply_c=f["supply_c"],return_c=f["return_c"],initial_c=f["target_c"],target_c=f["target_c"],
        lower_c=f["lower_c"],upper_c=f["upper_c"],capacitance_kwh_k=f["capacitance_kwh_k"],conductance_kw_k=f["conductance_kw_k"],
        initial_store_kwh=protocol["plant"]["initial_store_kwh"],terminal_store_kwh=protocol["plant"]["terminal_store_kwh"],
        source_ids=(protocol["protocol_id"],))
    return plant,scenario


def produce(protocol):
    source_hash=implementation();binding=original_binding();cases=[]
    for spec in protocol["cases"]:
        plant,scenario=inputs(protocol,spec);programs=[]
        for arm,controller in protocol["arms"].items():
            result=original.simulate(plant,scenario,controller)
            result.pop("computation_s")
            programs.append({"arm_id":arm,"role":"matched-comparison","controller":controller,
                             "actions":[row["action"] for row in result["trace"]],"reference_response":result})
        diagnostic=deepcopy(next(p for p in programs if p["arm_id"]=="baseline")["actions"])
        for index in range(protocol["event_start_hour"],protocol["event_end_hour"]):
            diagnostic[index].update(heat_kw=0.,backup_kw=0.,charge_kw=0.)
            diagnostic[index]["flow_kg_s"]=0.
        programs.append({"arm_id":"pointwise-off","role":"registered-invalid-control-diagnostic",
                         "controller":{"kind":"explicit-event-only-clipping"},"actions":diagnostic,"reference_response":None})
        cases.append({"scenario_id":scenario.scenario_id,"physical_asset_id":protocol["physical_asset_id"],
                      "control_owner":protocol["control_owner"],"control_variable":protocol["control_variable"],
                      "plant":asdict(plant),"plant_configuration_sha256":digest(asdict(plant)),
                      "scenario":asdict(scenario),"programs":programs})
    result={"schema":VERSION,"protocol":protocol,"protocol_sha256":digest(protocol),"cases":cases,
            "source_binding":{"original":binding,"producer_sha256":source_hash,"original_freeze_sha256":ORIGINAL_FREEZE_SHA256},
            "evidence_class":"simulated","empirical_validation":False,"control_authority":"none"}
    result["artifact_id"]=digest(result)
    return result


def write_new(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as stream:stream.write(canonical(value)+b"\n")


def envelope(path,value):
    return {"schema_version":"0.1.0","artifact_id":"EN-04:"+value["artifact_id"],"project_id":"EN-04",
            "artifact_type":"ThermalResponseExchange","producer_version":VERSION,"payload_path":path.name,
            "payload_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"payload_schema":VERSION,"evidence_class":"simulated",
            "units":{"power":"kW","electrical_energy":"kWh","thermal_energy":"kWh_th","temperature":"degC","time":"UTC"},
            "provenance":{"source_refs":[value["protocol"]["protocol_id"]],"created_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
                          "producer_revision":value["source_binding"]["producer_sha256"],"parent_artifact_ids":[]},
            "limitations":["Invented scheduled-input plant model, not empirical validation or operating authority.","Three alternative forcings for one physical asset, not independent measured specimens."]}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    manifest=args.out.with_name(args.out.name+".artifact.json")
    if args.out.exists() or manifest.exists():parser.error("Refusing to overwrite thermal exchange evidence")
    protocol=json.loads((HERE/"protocol.json").read_text())
    if not (HERE/"freeze.json").exists():parser.error("Freeze reviewed source before first study")
    freeze=json.loads((HERE/"freeze.json").read_text())
    for name,expected in freeze["files"].items():
        if hashlib.sha256((HERE/name).read_bytes()).hexdigest()!=expected:raise ValueError("frozen producer changed: "+name)
    value=produce(protocol);write_new(args.out,value);write_new(manifest,envelope(args.out,value))
    print(json.dumps({"artifact_id":value["artifact_id"],"cases":len(value["cases"]),"programs":sum(len(c["programs"]) for c in value["cases"])}))


if __name__=="__main__":main()
