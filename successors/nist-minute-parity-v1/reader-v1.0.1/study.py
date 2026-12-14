"""Reuse registered comparison arithmetic with explicit auxiliary-column admission."""
import argparse
import kernel
import record

parent=record.parent_module('study');parent.kernel=kernel;parent.record=record
execute=parent.execute


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256');a=parser.parse_args()
    p=record.checked(a.freeze_sha256);path=record.RESULT_STAGE/'results/study.json'
    if a.action=='replay':assert record.sha(path)==a.study_sha256
    result=execute(p,a.freeze_sha256)
    if a.action=='capture':record.write(path,result)
    else:assert path.read_bytes()==record.encoded(result)
    print({'status':'PASS','reader_revision':'1.0.1','study_sha256':record.sha(path),'counts':result['counts'],'admission':'HOLD'})
