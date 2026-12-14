"""Bind the accepted corner report and source-box accounting."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'corner-comfort-v1'
VERSION = 'en04/varying-parameters/1.0.0'
PINS = {'freeze.json':'22ce7c29790521df6d4b1a1e3cabcdf18260e06bea282083a7b09b054f4a358d',
        'protocol.json':'809f6f1b12087b8edd85f5ae818a2c1af45d5ad3cecf9396def0f0bf7ea24d1b',
        'results/study.json':'086db675d54eb4ed334b2451ee112d93697db3862f730434abc58ee8fc20d1e5',
        'results/audit.json':'196025582731c57bf40478f7cb2d1e40749f35c9506be45004b2270ae817ddca'}
spec = importlib.util.spec_from_file_location('_varying_parameters_corner',PARENT/'record.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
sha, digest, load, encoded, write, child = old.sha,old.digest,old.load,old.encoded,old.write,old.child
CERTIFIED = 'CERTIFIED_FOR_DECLARED_TIME_VARIATION'
REFUTED = 'REFUTED_BY_ADMISSIBLE_CONSTANT_MEMBER'


def need(condition,message):
    if not condition:
        raise ValueError(message)


def checked(pin):
    path = HERE/'freeze.json'
    need(sha(path) == pin,'external freeze identity')
    freeze = load(path)
    need(freeze['version'] == VERSION and freeze['before_first_complete_matrix'],'registered local version')
    for base,files in [(HERE,freeze['files_sha256']),(OWNER,load(HERE/'source-binding.json')['owner_files'])]:
        for name,h in files.items():
            need(sha(child(base,name)) == h, 'bound file '+name)
    p = load(HERE/'protocol.json')
    need(p['version'] == VERSION and p['cohort'] == {'source_cases':324,'box_roles':5832},'fixed source cohort')
    return p


def parents():
    for name,h in PINS.items():
        need(sha(child(PARENT,name)) == h,'accepted parent '+name)
    corner, audit = [load(PARENT/f'results/{r}.json') for r in ('study','audit')]
    need(corner['status'] == audit['status'] == 'PASS' and corner['counts'] == audit['counts'] and
         corner['freeze_sha256'] == audit['freeze_sha256'] == PINS['freeze.json'] and
         audit['study_sha256'] == PINS['results/study.json'],'accepted corner audit linkage')
    need(corner['exact_two_critical_plant_reduction'] and corner['physical_validation'] is False,'source theorem boundary')
    box, repeat, _, card, inputs = old.parents()
    need(corner['source_cases_sha256'] == digest(box['cases']) and corner['source_box_roles_sha256'] == digest(box['roles'])
         and corner['source_card_sha256'] == digest(card) and corner['source_inputs_sha256'] == digest(inputs)
         and corner['source_schedules_sha256'] == digest(repeat['schedules']),'complete inherited content joins')
    return corner,box,card


def header(pin,p,corner):
    return {'status':'PASS','version':VERSION,'freeze_sha256':pin,'parent_pins':PINS,
            'source_case_sha256':corner['source_cases_sha256'],'source_box_roles_sha256':corner['source_box_roles_sha256'],
            'source_tape_set_sha256':corner['source_schedules_sha256'],'units':p['units'],'limits':p['limits'],
            'equation':p['equation'],'conductance_class':p['conductance_class'],'capacitance_class':p['capacitance_class'],
            'physical_validation':False,'new_measurements':0,'operating_authority':'none'}
