"""Separate CSV/calendar auxiliary admission; original arithmetic audit is reused."""
import hashlib
import re
import record

parent=record.parent_module('audit');parent.record=record
require,numeric,timestamp,fields,csv_file,mean_exact,compare=[getattr(parent,n) for n in ['require','numeric','timestamp','fields','csv_file','mean_exact','compare']]
AUXILIARY={'DayOfWeek','TimeStamp_Count'}


def prefix(path,source,missing):
    raw=path.read_bytes();lines=raw.split(b'\n');tail=lines.pop();source_header=fields(lines.pop(0).decode('utf-8-sig').rstrip('\r'))
    require(source_header[0]=='Timestamp' and len(source_header)==len(set(source_header)) and len(source_header) in [11,13],'source auxiliary schema')
    auxiliary=[x for x in source_header if x in AUXILIARY];require(not auxiliary or set(auxiliary)==AUXILIARY,'explicit auxiliary pair')
    header=[x for x in source_header if x not in AUXILIARY];require(len(header)==11,'ten comparison channels')
    zone=re.search(r'(Z|[+-]\d\d:\d\d)$',source['origin']).group(1);data=[];aux=[];last=None;stream=hashlib.sha256();num=absent=0
    for i,line in enumerate(lines,1):
        row=fields(line.decode().rstrip('\r'));require(len(row)==len(source_header),'complete minute record');utc,kind=timestamp(row[0],zone)
        require(last is None or utc>last and (utc-last)%60==0,'minute chronology')
        byname=dict(zip(source_header,row,strict=True));selected=[byname[x] for x in header[1:]];values=[numeric(v,missing) for v in selected]
        num+=sum(v is not None for v in values);absent+=sum(v is None for v in values)
        full=dict(source_row=i,timestamp=row[0],utc_second=utc,offset_source=kind,lexemes=row[1:]);stream.update(record.encoded(full));data.append(dict(full,lexemes=selected))
        aux.append(dict(source_row=i,lexemes={x:byname[x] for x in auxiliary}));last=utc
    require(bool(data),'nonempty prefix')
    info=dict(complete_rows=len(data),numeric_cells=num,missing_cells=absent,first_timestamp=data[0]['timestamp'],last_timestamp=data[-1]['timestamp'],first_utc_second=data[0]['utc_second'],last_utc_second=data[-1]['utc_second'],
        offset_sources=sorted({r['offset_source'] for r in data}),complete_row_stream_sha256=stream.hexdigest(),discarded_incomplete_tail_bytes=len(tail),tail_sha256=hashlib.sha256(tail).hexdigest(),whole_minute_object=False,full_object_digest_verified=False,
        source_header=source_header,comparison_header=header,auxiliary_columns=auxiliary,auxiliary_cells=len(data)*len(auxiliary),auxiliary_lexemes=aux,auxiliary_fields_not_interpreted_as_validity_or_service=True)
    return header,data,info


parent.prefix=prefix
verify=parent.verify


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('action',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args()
    source=record.RESULT_STAGE/'results/study.json';path=record.RESULT_STAGE/'results/audit.json';require(record.sha(source)==a.study_sha256,'external study pin');result=verify(record.load(source),a.freeze_sha256,a.study_sha256)
    if a.action=='capture':record.write(path,result)
    else:require(record.sha(path)==a.audit_sha256 and path.read_bytes()==record.encoded(result),'strict audit replay')
    print({'status':'PASS','reader_revision':'1.0.1','audit_sha256':record.sha(path),'counts':result['counts']})
