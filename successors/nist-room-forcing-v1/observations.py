"""Reopen the pinned indoor, outdoor and equipment measurements."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent / "nist-room-horizon-v1"
HVAC = HERE.parent / "nist-hvac-forecast-v1"
HOUR = timedelta(hours=1)


class Window(NamedTuple):
    origin: datetime
    regime: str
    edges: tuple


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def module(name, path, dependency=None):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    previous = sys.modules.get("run")
    if dependency is not None:
        sys.modules["run"] = dependency
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(result)
    finally:
        sys.path.pop(0)
        if dependency is not None:
            if previous is None:
                sys.modules.pop("run")
            else:
                sys.modules["run"] = previous
    return result


def source(plan):
    receipt_path = OWNER / "docs/results/2026/11-25/nist-room-horizon-verification.json"
    require(digest(receipt_path) == plan["parent_owner_receipt_sha256"], "pinned horizon receipt")
    receipt = load(receipt_path)
    for path, expected in receipt["files_sha256"].items():
        require(digest(OWNER.parent / path) == expected, f"unchanged horizon artifact {path}")
    protocol, study, audit = [load(PARENT / f) for f in ("protocol.json", "results/study.json", "results/audit.json")]
    require(study["status"] == audit["status"] == receipt["status"] == "PASS"
            and study["counts"] == audit["counts"] == receipt["counts"]
            and study["freeze_sha256"] == audit["freeze_sha256"] == receipt["freeze_sha256"]
            and set(plan["horizons_hours"]).issubset(protocol["horizons_hours"])
            and plan["calibration_horizon_hours"] == max(plan["horizons_hours"]) < 24,
            "same accepted horizon support")
    parent = module("frozen_horizon_run", PARENT / "run.py")
    hourly, hourly_plan, prior, bodies, fields, reader, one_hour = parent.bind(protocol)
    reference = module("frozen_independent_horizon", PARENT / "independent.py", parent)
    independent = module("frozen_independent_hourly", HVAC / "independent.py", hourly)
    normal = {key: reader.table(value, fields[key]) for key, value in bodies.items()}
    check = {key: independent.parse(value, fields[key]) for key, value in bodies.items()}
    stamps, edges = parent.group_source(normal, hourly_plan, prior, hourly)
    dates = tuple(reader.instant(prior[key]) for key in ("start", "cut", "end"))
    require(stamps == sorted(set().union(*check.values()))
            and dates == tuple(independent.stamp(prior[key]) for key in ("start", "cut", "end")),
            "independent clock and partition alignment")
    for i, (name, records) in enumerate(edges.items()):
        raw = reference.measured_edges(check, i, prior, hourly_plan)
        comparison = {t: (*row[:5], ("low" if row[5] else "high") + "_to_" +
                          ("low" if row[6] else "high")) for t, row in raw.items()}
        require(records == comparison, f"independent exact edges for {name}")
    return parent, protocol, study, one_hour, stamps, edges, dates


def windows(stamps, edges, horizons, dates):
    counts = Counter()
    complete = defaultdict(list)
    tape = sha256()
    start, split, end = dates
    for h in horizons:
        for origin in stamps[:-1]:
            final = origin + h * HOUR
            phase = "partition_edge"
            if start <= origin < final < split:
                phase = "train"
            elif split <= origin < final < end:
                phase = "test"
            if phase == "partition_edge":
                regime = phase
            else:
                path = tuple(edges.get(origin + i * HOUR) for i in range(h))
                regime = "incomplete_edges"
                if None not in path:
                    states = {edge.regime for edge in path}
                    regime = "all_low" if states == {"low_to_low"} else (
                        "all_high" if states == {"high_to_high"} else "threshold_crossing")
                    complete[h, phase].append(Window(origin, regime, path))
            counts[f"{h}/{phase}/{regime}"] += 1
            tape.update(encoded([h, origin.isoformat(), phase, regime]))
    return complete, dict(counts), tape.hexdigest()
