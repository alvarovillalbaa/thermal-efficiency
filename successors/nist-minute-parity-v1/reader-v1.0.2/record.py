"""Corrected reader version; original sources and failed freeze remain intact."""
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent;STAGE=HERE.parent;RESULT_STAGE=HERE;OWNER=STAGE.parents[1]
VERSION='en04/nist-minute-parity/1.0.2'
PARENT_FREEZE='f5ea6df4c80b3b3df8c506bd7a0dd54c2c2dca95c71fbf19d3008160bf136e2c'


def parent_module(name):
    spec=importlib.util.spec_from_file_location('_minute_parity_parent_'+name.replace('/','_'),STAGE/(name+'.py'))
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj


base=parent_module('record')
decode,load,sha,pack,encoded,write,sources=[getattr(base,k) for k in ['decode','load','sha','pack','encoded','write','sources']]


def checked(pin):
    assert sha(HERE/'freeze.json')==pin
    freeze=load(HERE/'freeze.json')
    assert freeze['parent_freeze_sha256']==PARENT_FREEZE
    assert sha(OWNER/'docs/results/2026/11-21/nist-minute-parity-first.json')==freeze['original_failure_receipt_sha256']
    auxiliary=STAGE/'reader-v1.0.1';assert sha(auxiliary/'freeze.json')==freeze['auxiliary_reader_freeze_sha256']
    for n,h in load(auxiliary/'freeze.json')['files_sha256'].items():assert sha(auxiliary/n)==h,n
    assert sha(OWNER/'docs/results/2026/11-21/nist-minute-parity-corrected-first.json')==freeze['second_failure_receipt_sha256']
    for n,h in freeze['files_sha256'].items():
        path=HERE/n;assert not Path(n).is_absolute() and '..' not in Path(n).parts and not path.is_symlink() and path.resolve().is_relative_to(HERE) and sha(path)==h,n
    return base.checked(PARENT_FREEZE)
