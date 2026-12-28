"""Independent decimal lexical values, calendar UTC and integer common sums."""
import argparse
import base64
import calendar
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
from fractions import Fraction as F
import hashlib
from math import lcm
import re
import record


def require(ok,why):
    if not ok:raise ValueError(why)


def numeric(s,missing):
    if s in missing:return None
    x=Decimal(s);require(x.is_finite() and len(s)<=64,'finite bounded decimal token');a,b=x.as_integer_ratio();q=F(a,b)
    require(not q or F(1,10**50)<=abs(q)<=10**50,'normal arithmetic scale');return q


def timestamp(s,default):
    match=re.fullmatch(r'(\d{4}-\d\d-\d\d)[ T](\d\d):(\d\d):(\d\d)(?:\.0+)?(Z|[+-]\d\d:\d\d)?',s);require(match is not None,'minute timestamp grammar')
    date,hh,mm,ss,zone=match.groups();wall=calendar.timegm(datetime.strptime(date+' '+hh+':'+mm+':'+ss,'%Y-%m-%d %H:%M:%S').timetuple())
    literal=zone is not None;zone=zone if literal else default
    require(zone is not None,'explicit conditional source offset')
    offset=0 if zone=='Z' else (1 if zone[0]=='+' else -1)*(3600*int(zone[1:3])+60*int(zone[4:6]))
    return wall-offset,'LITERAL_MINUTE_OFFSET' if literal else 'CONDITIONAL_HOURLY_PREFIX_OFFSET'


def fields(line):
    out=[];cell=[];quoted=False;i=0
    while i<len(line):
        c=line[i]
        if c=='"':
            if quoted and i+1<len(line) and line[i+1]=='"':cell.append('"');i+=1
            else:quoted=not quoted
        elif c==',' and not quoted:out.append(''.join(cell));cell=[]
        else:cell.append(c)
        i+=1
    require(not quoted,'complete CSV record');out.append(''.join(cell));return out


def csv_file(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f,strict=True))


AUXILIARY={'DayOfWeek','TimeStamp_Count'}


def prefix(path,source,missing):
    raw=path.read_bytes();lines=raw.split(b'\n');tail=lines.pop();source_header=fields(lines.pop(0).decode('utf-8-sig').rstrip('\r'))
    require(source_header[0]=='Timestamp' and len(source_header)==len(set(source_header)) and len(source_header) in [11,13],'source auxiliary schema')
    auxiliary=[x for x in source_header if x in AUXILIARY];require(not auxiliary or set(auxiliary)==AUXILIARY,'explicit auxiliary pair')
    header=[x for x in source_header if x not in AUXILIARY];require(len(header)==11,'ten comparison channels')
    zone=re.search(r'(Z|[+-]\d\d:\d\d)$',source['origin']).group(1);data=[];aux=[];last=None;stream=hashlib.sha256();num=absent=0
    for i,line in enumerate(lines,1):
        row=fields(line.decode().rstrip('\r'));require(len(row)==len(source_header),'complete minute record');utc,kind=timestamp(row[0],zone)
        require(last is None or utc>last,'minute chronology')
        byname=dict(zip(source_header,row,strict=True));selected=[byname[x] for x in header[1:]];values=[numeric(v,missing) for v in selected]
        num+=sum(v is not None for v in values);absent+=sum(v is None for v in values)
        full=dict(source_row=i,timestamp=row[0],utc_second=utc,offset_source=kind,lexemes=row[1:]);stream.update(record.encoded(full));data.append(dict(full,lexemes=selected))
        aux.append(dict(source_row=i,lexemes={x:byname[x] for x in auxiliary}));last=utc
    require(bool(data),'nonempty prefix')
    info=dict(complete_rows=len(data),numeric_cells=num,missing_cells=absent,first_timestamp=data[0]['timestamp'],last_timestamp=data[-1]['timestamp'],first_utc_second=data[0]['utc_second'],last_utc_second=data[-1]['utc_second'],
        offset_sources=sorted({r['offset_source'] for r in data}),complete_row_stream_sha256=stream.hexdigest(),discarded_incomplete_tail_bytes=len(tail),tail_sha256=hashlib.sha256(tail).hexdigest(),whole_minute_object=False,full_object_digest_verified=False,
        source_header=source_header,comparison_header=header,auxiliary_columns=auxiliary,auxiliary_cells=len(data)*len(auxiliary),auxiliary_lexemes=aux,auxiliary_fields_not_interpreted_as_validity_or_service=True,UTC_minute_aligned_records=sum(r['utc_second']%60==0 for r in data),
        source_interval_seconds_counts=dict(Counter(str(b['utc_second']-a['utc_second']) for a,b in zip(data,data[1:]))))
    return header,data,info


def mean_exact(values):
    den=lcm(*(q.denominator for q in values));return F(sum(q.numerator*(den//q.denominator) for q in values),den*len(values))


def compare(h,values,a,b,encoding,available):
    n=len(values);result=dict(numeric_minute_count=n,minute_mean=None,transformed_mean=None,hourly_minus_transformed_mean=None,numerical_envelope=None)
    if h is None:status='HOURLY_MISSING'
    elif not available:status='WINDOW_UNAVAILABLE'
    elif not values:status='NO_NUMERIC_MINUTES'
    else:
        mean=mean_exact(values);pred=a*mean+b;delta=h-pred;m=n+8;gamma=F(m,(1<<53)-m)
        B=gamma*(abs(a)*mean_exact(list(map(abs,values)))+abs(b)+abs(h))
        if encoding=='FOUR_DECIMAL_ENCODING_MODEL':B+=(abs(a)+1)*F(1,20000)
        result.update(minute_mean=str(mean),transformed_mean=str(pred),hourly_minus_transformed_mean=str(delta),numerical_envelope=str(B));status='COMPATIBLE_UNDER_HYPOTHESIS' if -B<=delta<=B else 'INCOMPATIBLE_UNDER_HYPOTHESIS'
    result['status']=status;return result


def verify(d,pin,study_pin):
    p=record.checked(pin);paths=record.sources();require(d['status']=='PASS' and d['version']==record.VERSION and d['freeze_sha256']==pin,'header')
    require(d['limits']==p['limits'] and d['empirical_identification_admission']=='HOLD' and d['all_alternatives_retained'] and not d['numerical_compatibility_is_physical_unit_validation'],'admission/scope')
    require(len(d['roles'])==720 and len(d['windows'])==12 and len(d['selected_hourly_rows'])==6 and len(d['metadata_pairs'])==20 and len(d['groups'])==24,'complete matrix')
    prefix_infos={};windows=[];roles=[];units=[];selected=[]
    for source in p['sources']:
        year=source['year'];hh=csv_file(record.OWNER/source['hourly']);header=hh[0];mh,data,info=prefix(paths[source['prefix_id']],source,p['missing_tokens']);require(set(mh)==set(header),'paired schema')
        prefix_infos[year]=info;lookup={r['utc_second']:r for r in data};origin=timestamp(source['origin'],None)[0]
        hmeta,mmeta=[csv_file(path) for path in [record.OWNER/source['hourly_metadata'],paths[source['minute_metadata_id']]]]
        hd={r[0]:dict(zip(hmeta[0],r,strict=True)) for r in hmeta[1:]};md={r[0]:dict(zip(mmeta[0],r,strict=True)) for r in mmeta[1:]}
        for channel in header[1:]:
            h,m=hd[channel],md[channel];units.append(dict(year=year,channel=channel,hourly_unit=h['Units'],minute_unit=m['Units'],hourly_aggregation=h['Aggregation_Method'],minute_aggregation=m['Aggregation_Method'],literal_units_agree=h['Units']==m['Units'],physical_unit_identified=False))
        for i,row in enumerate(hh[1:4]):
            t=timestamp(row[0],None)[0];require(t==origin+3600*i,'target clock identity');selected.append(dict(year=year,hourly_source_row=i+1,timestamp=row[0],lexemes=dict(zip(header[1:],row[1:],strict=True))))
            for clock in p['clock_windows']:
                start,end=(t,t+3600) if clock=='LEFT_CLOSED_START_LABEL' else (t-3600,t);available=start>=origin and end<=data[-1]['utc_second']
                items=[r for r in data if (start<=r['utc_second']<end if clock=='LEFT_CLOSED_START_LABEL' else start<r['utc_second']<=end)] if available else [];bins={(r['utc_second']-start-(clock=='RIGHT_CLOSED_END_LABEL'))//60 for r in items};require(bins<=set(range(60)),'literal clock-bin coverage')
                wid=f'{year}:h{i}:{clock}';windows.append(dict(window_id=wid,year=year,hourly_source_row=i+1,clock=clock,start_utc_second=start,end_utc_second=end,available=available,source_rows=[r['source_row'] for r in items],present_minute_ticks=len(items) if available else None,absent_expected_minute_ticks=60-len(bins) if available else None,occupied_clock_minute_bins=len(bins) if available else None,multiple_records_in_clock_bin=len(items)-len(bins) if available else None,literal_seconds_preserved=True,expected_ticks_are_clock_bins_not_claimed_acquisition_instants=True))
                for channel,token in zip(header[1:],row[1:],strict=True):
                    h=numeric(token,p['missing_tokens']);j=mh.index(channel)-1;values=[v for r in items if (v:=numeric(r['lexemes'][j],p['missing_tokens'])) is not None]
                    for transform in p['temperature_maps']:
                        a,b=F(1),F(0)
                        if channel in p['mapped_channels']:
                            if transform=='C_TO_F_C_DECLARED_CHANNELS':a,b=F(9,5),F(32)
                            elif transform=='F_TO_C_C_DECLARED_CHANNELS':a,b=F(5,9),F(-160,9)
                        for encoding in p['numerical_envelopes']:
                            roles.append(dict(role_id=f'r{len(roles):04d}',year=year,hourly_source_row=i+1,timestamp=row[0],channel=channel,hourly_lexeme=token,window_id=wid,clock=clock,temperature_map=transform,a=str(a),b=str(b),numerical_model=encoding,
                                **compare(h,values,a,b,encoding,available),physical_unit_or_clock_identified=False,source_value_repaired=False))
    require(d['prefixes']==prefix_infos and d['windows']==windows and d['roles']==roles and d['metadata_pairs']==units and d['selected_hourly_rows']==selected,'complete source/clock/mean/decision reconstruction')
    require(d['selected_hourly_stream_sha256']==hashlib.sha256(b''.join(record.encoded(r) for r in selected)).hexdigest(),'selected literal stream')
    groups=[]
    for year in ['Y1','Y2']:
        for clock in p['clock_windows']:
            for transform in p['temperature_maps']:
                for encoding in p['numerical_envelopes']:
                    rows=[r for r in roles if (r['year'],r['clock'],r['temperature_map'],r['numerical_model'])==(year,clock,transform,encoding)];deltas=[abs(F(r['hourly_minus_transformed_mean'])) for r in rows if r['hourly_minus_transformed_mean'] is not None]
                    groups.append(dict(year=year,clock=clock,temperature_map=transform,numerical_model=encoding,slots=len(rows),statuses=dict(Counter(r['status'] for r in rows)),mapped_temperature_statuses=dict(Counter(r['status'] for r in rows if r['channel'] in p['mapped_channels'])),maximum_absolute_literal_delta=str(max(deltas)) if deltas else None))
    require(d['groups']==groups,'hypothesis summary')
    git=record.load(record.STAGE/'source/git-lineage.json');blobs=[]
    for b in git['blobs']:
        raw=b['content'].encode() if b['encoding']=='utf-8' else base64.b64decode(b['content']);identity=hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest();require(identity==b['sha'],'Git blob')
        local=record.OWNER/'successors/nist-source-body-v1/raw'/('hashes-current.csv' if b['role']=='published' else 'hashes-pinned.csv');require(raw==local.read_bytes(),'published index literal parity')
        blobs.append(dict(role=b['role'],Git_blob_sha1=identity,body_sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),local_source=str(local.relative_to(record.OWNER))))
    lineage=dict(Git_blobs=blobs,published_hash_update_commit='9dfcc87bdeddd4f28b621f001e191aa95522d5fb',published_hash_update_date='2018-09-18T20:44:56Z',signed_author_provenance=False,historical_S3_body_correspondence_resolved=False)
    require(d['lineage']==lineage and git['published_hash_file_history'][0]['sha']==lineage['published_hash_update_commit'],'lineage interpretation')
    counts=dict(years=2,target_hourly_rows=6,target_channel_slots=60,comparison_roles=720,window_roles=12,metadata_channel_pairs=20,complete_minute_prefix_rows=sum(v['complete_rows'] for v in prefix_infos.values()),
        numeric_minute_prefix_cells=sum(v['numeric_cells'] for v in prefix_infos.values()),missing_minute_prefix_cells=sum(v['missing_cells'] for v in prefix_infos.values()),status_counts=dict(Counter(r['status'] for r in roles)),whole_minute_objects_acquired=0,physical_admissions=0)
    require(d['counts']==counts,'denominators')
    return dict(status='PASS',version=record.VERSION,freeze_sha256=pin,study_sha256=study_pin,counts=counts,primary_kernel_or_study_imported=False,independent_decimal_lexemes=counts['numeric_minute_prefix_cells'],
        independent_calendar_clock_rows=counts['complete_minute_prefix_rows'],conditional_numeric_envelopes_not_metrology=True,empirical_identification_admission='HOLD',limits=p['limits'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args();source=record.RESULT_STAGE/'results/study.json';target=record.RESULT_STAGE/'results/audit.json'
    require(record.sha(source)==a.study_sha256,'external study pin');result=verify(record.load(source),a.freeze_sha256,a.study_sha256)
    if a.action=='capture':record.write(target,result)
    else:require(record.sha(target)==a.audit_sha256 and target.read_bytes()==record.encoded(result),'strict audit replay')
    print({'status':'PASS','audit_sha256':record.sha(target),'counts':result['counts']})
