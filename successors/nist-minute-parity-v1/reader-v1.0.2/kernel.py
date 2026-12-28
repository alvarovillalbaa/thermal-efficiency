"""Admit the two explicit auxiliary columns while retaining every source lexeme."""
from collections import Counter
import csv
from datetime import datetime
import hashlib
import io
import record

parent=record.parent_module('kernel');parent.record=record.base
csv_rows,number,affine,comparison,metadata,lineage=[getattr(parent,n) for n in ['csv_rows','number','affine','comparison','metadata','lineage']]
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
        assert previous is None or utc>previous
        selected=[row[j] for j in positions];values=[number(x,missing) for x in selected];numeric+=sum(v is not None for v in values);absent+=sum(v is None for v in values)
        full=dict(source_row=i,timestamp=row[0],utc_second=utc,offset_source=kind,lexemes=row[1:]);stream.update(record.encoded(full))
        data.append(dict(full,lexemes=selected));aux.append({'source_row':i,'lexemes':{x:row[source_header.index(x)] for x in auxiliary}});previous=utc
    assert data
    info=dict(complete_rows=len(data),numeric_cells=numeric,missing_cells=absent,first_timestamp=data[0]['timestamp'],last_timestamp=data[-1]['timestamp'],first_utc_second=data[0]['utc_second'],last_utc_second=data[-1]['utc_second'],
        offset_sources=sorted({r['offset_source'] for r in data}),complete_row_stream_sha256=stream.hexdigest(),discarded_incomplete_tail_bytes=len(tail),tail_sha256=hashlib.sha256(tail).hexdigest(),whole_minute_object=False,full_object_digest_verified=False,
        source_header=source_header,comparison_header=header,auxiliary_columns=auxiliary,auxiliary_cells=len(data)*len(auxiliary),auxiliary_lexemes=aux,
        auxiliary_fields_not_interpreted_as_validity_or_service=True,UTC_minute_aligned_records=sum(r['utc_second']%60==0 for r in data),
        source_interval_seconds_counts=dict(Counter(str(b['utc_second']-a['utc_second']) for a,b in zip(data,data[1:]))))
    return header,data,info


def stamp(text,assumed_offset=None):
    dt=datetime.fromisoformat(text);assert not dt.microsecond,'subsecond precision outside registered whole-second reader'
    literal=dt.tzinfo is not None
    if not literal:
        assert assumed_offset is not None;dt=dt.replace(tzinfo=assumed_offset)
    return int(dt.timestamp()),'LITERAL_MINUTE_OFFSET' if literal else 'CONDITIONAL_HOURLY_PREFIX_OFFSET'


def window(data,hour,origin,clock):
    start,end=(hour,hour+3600) if clock=='LEFT_CLOSED_START_LABEL' else (hour-3600,hour)
    available=start>=origin and end<=data[-1]['utc_second']
    items=[r for r in data if (start<=r['utc_second']<end if clock=='LEFT_CLOSED_START_LABEL' else start<r['utc_second']<=end)] if available else []
    assert len({r['utc_second'] for r in items})==len(items)
    bins={(r['utc_second']-start-(clock=='RIGHT_CLOSED_END_LABEL'))//60 for r in items};assert bins<=set(range(60))
    return dict(start_utc_second=start,end_utc_second=end,available=available,source_rows=[r['source_row'] for r in items],
        present_minute_ticks=len(items) if available else None,absent_expected_minute_ticks=60-len(bins) if available else None,
        occupied_clock_minute_bins=len(bins) if available else None,multiple_records_in_clock_bin=len(items)-len(bins) if available else None,
        literal_seconds_preserved=True,expected_ticks_are_clock_bins_not_claimed_acquisition_instants=True),items
