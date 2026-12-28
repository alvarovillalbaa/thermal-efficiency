"""Exclusive complete first cross-table accounting matrix and exact replay."""
import argparse
import json
import primary
import record
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['capture','replay']); parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256'); a=parser.parse_args()
    p=record.checked(a.freeze_sha256)
    if a.mode=='capture': record.write(record.HERE/'results/first-study-attempt.json',{'freeze_sha256':a.freeze_sha256,'preserve_on_failure':True})
    result=primary.execute(a.freeze_sha256,p); path=record.HERE/'results/study.json'
    if a.mode=='capture': record.write(path,result)
    elif record.sha(path)!=a.study_sha256 or path.read_bytes()!=record.encoded(result): raise ValueError('exact study replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'counts':result['counts']},sort_keys=True))
