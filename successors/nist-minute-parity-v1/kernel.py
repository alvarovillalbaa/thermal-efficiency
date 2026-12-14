"""Exact source means with explicit clock/coordinate/encoding alternatives."""
import base64
import csv
from datetime import datetime,timezone
from fractions import Fraction as F
import hashlib
import io
import record


def stamp(text,assumed_offset=None):
    dt=datetime.fromisoformat(text)
    assert not dt.microsecond and dt.second==0
    literal=dt.tzinfo is not None
    if not literal:
        assert assumed_offset is not None;dt=dt.replace(tzinfo=assumed_offset)
    return int(dt.timestamp()),'LITERAL_MINUTE_OFFSET' if literal else 'CONDITIONAL_HOURLY_PREFIX_OFFSET'


def csv_rows(path):return list(csv.reader(path.read_text(encoding='utf-8-sig').splitlines(),strict=True))


def number(text,missing):
    if text in missing:return None
    assert len(text)<=64
    value=F(text);assert not value or F(1,10**50)<=abs(value)<=10**50
    return value


def prefix(path,origin,missing):
    raw=path.read_bytes();last=raw.rfind(b'\n');assert last>=0
    complete,tail=raw[:last+1],raw[last+1:];rows=list(csv.reader(io.StringIO(complete.decode('utf-8-sig')),strict=True));header=rows[0]
    assert header[0]=='Timestamp' and len(header)==11 and len(set(header))==11
    offset=datetime.fromisoformat(origin).tzinfo;data=[];previous=None;stream=hashlib.sha256();numeric=absent=0
    for i,row in enumerate(rows[1:],1):
        assert len(row)==len(header);utc,kind=stamp(row[0],offset)
        assert previous is None or utc>previous and (utc-previous)%60==0
        values=[number(x,missing) for x in row[1:]];numeric+=sum(x is not None for x in values);absent+=sum(x is None for x in values)
        item={'source_row':i,'timestamp':row[0],'utc_second':utc,'offset_source':kind,'lexemes':row[1:]};data.append(item);stream.update(record.encoded(item));previous=utc
    assert data
    info={'complete_rows':len(data),'numeric_cells':numeric,'missing_cells':absent,'first_timestamp':data[0]['timestamp'],'last_timestamp':data[-1]['timestamp'],
        'first_utc_second':data[0]['utc_second'],'last_utc_second':data[-1]['utc_second'],'offset_sources':sorted({r['offset_source'] for r in data}),
        'complete_row_stream_sha256':stream.hexdigest(),'discarded_incomplete_tail_bytes':len(tail),'tail_sha256':hashlib.sha256(tail).hexdigest(),
        'whole_minute_object':False,'full_object_digest_verified':False}
    return header,data,info


def window(data,hour,origin,clock):
    start,end=(hour,hour+3600) if clock=='LEFT_CLOSED_START_LABEL' else (hour-3600,hour)
    available=start>=origin and end<=data[-1]['utc_second']
    selected=[r for r in data if (start<=r['utc_second']<end if clock=='LEFT_CLOSED_START_LABEL' else start<r['utc_second']<=end)] if available else []
    expected=list(range(start,end,60)) if clock=='LEFT_CLOSED_START_LABEL' else list(range(start+60,end+60,60))
    ticks={r['utc_second'] for r in selected};assert len(ticks)==len(selected) and ticks<=set(expected)
    return {'start_utc_second':start,'end_utc_second':end,'available':available,'source_rows':[r['source_row'] for r in selected],
        'present_minute_ticks':len(selected) if available else None,'absent_expected_minute_ticks':len(set(expected)-ticks) if available else None},selected


def affine(channel,kind,mapped):
    if channel not in mapped or kind=='IDENTITY':return F(1),F(0)
    return (F(9,5),F(32)) if kind=='C_TO_F_C_DECLARED_CHANNELS' else (F(5,9),F(-160,9))


def comparison(hourly,values,a,b,encoding,available):
    n=len(values);result=dict(numeric_minute_count=n,minute_mean=None,transformed_mean=None,hourly_minus_transformed_mean=None,numerical_envelope=None)
    if hourly is None:result['status']='HOURLY_MISSING'
    elif not available:result['status']='WINDOW_UNAVAILABLE'
    elif not n:result['status']='NO_NUMERIC_MINUTES'
    else:
        mean=sum(values,F(0))/n;predicted=a*mean+b;delta=hourly-predicted;eps=F(1,1<<53);m=n+8;gamma=m*eps/(1-m*eps)
        envelope=gamma*(abs(a)*sum(map(abs,values),F(0))/n+abs(b)+abs(hourly))
        if encoding=='FOUR_DECIMAL_ENCODING_MODEL':envelope+=(abs(a)+1)/20000
        result.update(minute_mean=str(mean),transformed_mean=str(predicted),hourly_minus_transformed_mean=str(delta),numerical_envelope=str(envelope),
            status='COMPATIBLE_UNDER_HYPOTHESIS' if abs(delta)<=envelope else 'INCOMPATIBLE_UNDER_HYPOTHESIS')
    return result


def metadata(hourpath,minutepath,channels,year):
    def keyed(path):
        rows=csv_rows(path);return {r[0]:dict(zip(rows[0],r,strict=True)) for r in rows[1:]}
    hours,minutes=keyed(hourpath),keyed(minutepath);result=[]
    for channel in channels:
        h,m=hours[channel],minutes[channel]
        result.append({'year':year,'channel':channel,'hourly_unit':h['Units'],'minute_unit':m['Units'],'hourly_aggregation':h['Aggregation_Method'],
            'minute_aggregation':m['Aggregation_Method'],'literal_units_agree':h['Units']==m['Units'],'physical_unit_identified':False})
    return result


def lineage():
    value=record.load(record.STAGE/'source/git-lineage.json');out=[];old=record.OWNER/'successors/nist-source-body-v1/raw'
    for blob in value['blobs']:
        raw=base64.b64decode(blob['content']) if blob['encoding']=='base64' else blob['content'].encode()
        identity=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert identity==blob['sha']
        local=old/('hashes-current.csv' if blob['role']=='published' else 'hashes-pinned.csv');assert raw==local.read_bytes()
        out.append({'role':blob['role'],'Git_blob_sha1':identity,'body_sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'local_source':str(local.relative_to(record.OWNER))})
    assert value['published_hash_file_history'][0]['sha']=='9dfcc87bdeddd4f28b621f001e191aa95522d5fb' and value['published_hash_file_history'][0]['date']=='2018-09-18T20:44:56Z'
    assert value['tree_hash_entries'][2]['branch']=='nist-pages' and value['tree_hash_entries'][2]['hash_file']['sha']==out[0]['Git_blob_sha1']
    return {'Git_blobs':out,'published_hash_update_commit':'9dfcc87bdeddd4f28b621f001e191aa95522d5fb','published_hash_update_date':'2018-09-18T20:44:56Z',
        'signed_author_provenance':False,'historical_S3_body_correspondence_resolved':False}
