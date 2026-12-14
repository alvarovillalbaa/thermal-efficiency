"""Capture or replay the source-matched joint heat-radius study."""

import argparse
import json

from check_radius import audit
from sources import HERE, need, plans, record, sources
from study import study


def artifact(path,value,capture):
    if capture:
        record.write(path,value)
    else:
        need(path.read_bytes()==record.encoded(value),'byte-exact evidence '+path.name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    file = HERE/'freeze.json'
    need(record.sha(file)==args.freeze_sha256,'external freeze pin')
    freeze = record.load(file)
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(record.child(HERE,name))==digest,'bound frozen file '+name)
    p = record.load(HERE/'protocol.json')
    need(freeze['version']==p['version'] and freeze['source_files_sha256']==p['source_files_sha256'] and
         freeze['before_first_complete_matrix'],'frozen design')
    out = HERE/'results'
    capture = args.mode=='capture'
    if capture:
        record.write(out/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'exclusive':True})
    data = sources(p)
    jobs,links = plans(data)
    result = study(p,args.freeze_sha256,data,jobs,links)
    artifact(out/'study.json',result,capture)
    checked = audit(data,result,jobs,links,p)
    artifact(out/'audit.json',checked,capture)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                      {n:record.sha(out/f'{n}.json') for n in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
