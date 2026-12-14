"""Admit the two explicit auxiliary columns while retaining every source lexeme."""
import csv
from datetime import datetime
import hashlib
import io
import record

parent=record.parent_module('kernel');parent.record=record.base
stamp,csv_rows,number,window,affine,comparison,metadata,lineage=[getattr(parent,n) for n in ['stamp','csv_rows','number','window','affine','comparison','metadata','lineage']]
AUXILIARY={'DayOfWeek','TimeStamp_Count'}


def prefix(path,origin,missing):
    raw=path.read_bytes();last=raw.rfind(b'\n');assert last>=0
    complete,tail=raw[:last+1],raw[last+1:];rows=list(csv.reader(io.StringIO(complete.decode('utf-8-sig')),strict=True));source_header=rows[0]
    assert source_header[0]=='Timestamp' and len(set(source_header))==len(source_header)
    auxiliary=[x for x in source_header if x in AUXILIARY];assert len(source_header) in [11,13] and (not auxiliary or set(auxiliary)==AUXILIARY)
    header=[x for x in source_header if x not in AUXILIARY];assert len(header)==11
    positions=[source_header.index(x) for x in header[1:]];offset=datetime.fromisoformat(origin).tzinfo
    data=[];aux=[];previous=None;stream=hashlib.sha256();numeric=absent=0
    for i,row in enumerate(rows[1:],1):
        assert len(row)==len(source_header);utc,kind=stamp(row[0],offset)
        assert previous is None or utc>previous and (utc-previous)%60==0
        selected=[row[j] for j in positions];values=[number(x,missing) for x in selected];numeric+=sum(v is not None for v in values);absent+=sum(v is None for v in values)
        full=dict(source_row=i,timestamp=row[0],utc_second=utc,offset_source=kind,lexemes=row[1:]);stream.update(record.encoded(full))
        data.append(dict(full,lexemes=selected));aux.append({'source_row':i,'lexemes':{x:row[source_header.index(x)] for x in auxiliary}});previous=utc
    assert data
    info=dict(complete_rows=len(data),numeric_cells=numeric,missing_cells=absent,first_timestamp=data[0]['timestamp'],last_timestamp=data[-1]['timestamp'],first_utc_second=data[0]['utc_second'],last_utc_second=data[-1]['utc_second'],
        offset_sources=sorted({r['offset_source'] for r in data}),complete_row_stream_sha256=stream.hexdigest(),discarded_incomplete_tail_bytes=len(tail),tail_sha256=hashlib.sha256(tail).hexdigest(),whole_minute_object=False,full_object_digest_verified=False,
        source_header=source_header,comparison_header=header,auxiliary_columns=auxiliary,auxiliary_cells=len(data)*len(auxiliary),auxiliary_lexemes=aux,
        auxiliary_fields_not_interpreted_as_validity_or_service=True)
    return header,data,info
