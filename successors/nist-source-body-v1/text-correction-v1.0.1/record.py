"""Explicit table-label correction; all parent source/hourly logic stays pinned."""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
PIN = 'ae0d53d0a7921e7108e345ef79f15461220c1d41cc3348953166a6189891c1f4'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_module(name):
    assert sha(PARENT/'freeze.json') == PIN
    freeze = json.loads((PARENT/'freeze.json').read_bytes())
    for n, h in freeze['files_sha256'].items():
        assert sha(PARENT/n) == h, n
    spec = importlib.util.spec_from_file_location('_nist_body_'+name, PARENT/(name+'.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
