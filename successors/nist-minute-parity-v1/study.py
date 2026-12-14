"""Complete registered source-prefix comparison; all alternatives retained."""
import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import kernel
import record


def execute(p,pin):
    paths=record.sources();prefixes={};windows=[];roles=[];units=[];selected=[]
    for source in p['sources']:
        year=source['year'];hourly=kernel.csv_rows(record.OWNER/source['hourly']);head=hourly[0];assert head[0]=='Timestamp' and len(head)==11
        mh,data,info=kernel.prefix(paths[source['prefix_id']],source['origin'],p['missing_tokens']);assert set(mh)==set(head)
        prefixes[year]=info;units+=kernel.metadata(record.OWNER/source['hourly_metadata'],paths[source['minute_metadata_id']],head[1:],year)
        origin=kernel.stamp(source['origin'])[0]
        for i,row in enumerate(hourly[1:1+p['hours_per_year']]):
            h=kernel.stamp(row[0])[0];assert h==origin+3600*i
            selected.append({'year':year,'hourly_source_row':i+1,'timestamp':row[0],'lexemes':dict(zip(head[1:],row[1:],strict=True))})
            for clock in p['clock_windows']:
                w,items=kernel.window(data,h,origin,clock);wid=f'{year}:h{i}:{clock}';windows.append({'window_id':wid,'year':year,'hourly_source_row':i+1,'clock':clock,**w})
                for channel,token in zip(head[1:],row[1:],strict=True):
                    hv=kernel.number(token,p['missing_tokens']);j=mh.index(channel)-1;values=[v for r in items if (v:=kernel.number(r['lexemes'][j],p['missing_tokens'])) is not None]
                    for transform in p['temperature_maps']:
                        a,b=kernel.affine(channel,transform,p['mapped_channels'])
                        for encoding in p['numerical_envelopes']:
                            result=kernel.comparison(hv,values,a,b,encoding,w['available'])
                            roles.append({'role_id':f'r{len(roles):04d}','year':year,'hourly_source_row':i+1,'timestamp':row[0],'channel':channel,'hourly_lexeme':token,
                                'window_id':wid,'clock':clock,'temperature_map':transform,'a':str(a),'b':str(b),'numerical_model':encoding,**result,
                                'physical_unit_or_clock_identified':False,'source_value_repaired':False})
    assert len(selected)==6 and len(windows)==12 and len(roles)==720 and len(units)==20
    groups=[]
    for year in ['Y1','Y2']:
        for clock in p['clock_windows']:
            for transform in p['temperature_maps']:
                for encoding in p['numerical_envelopes']:
                    rows=[r for r in roles if (r['year'],r['clock'],r['temperature_map'],r['numerical_model'])==(year,clock,transform,encoding)]
                    deltas=[abs(F(r['hourly_minus_transformed_mean'])) for r in rows if r['hourly_minus_transformed_mean'] is not None]
                    groups.append({'year':year,'clock':clock,'temperature_map':transform,'numerical_model':encoding,'slots':len(rows),'statuses':dict(Counter(r['status'] for r in rows)),
                        'mapped_temperature_statuses':dict(Counter(r['status'] for r in rows if r['channel'] in p['mapped_channels'])),
                        'maximum_absolute_literal_delta':str(max(deltas)) if deltas else None})
    stream=hashlib.sha256(b''.join(record.encoded(r) for r in selected)).hexdigest()
    counts={'years':2,'target_hourly_rows':6,'target_channel_slots':60,'comparison_roles':720,'window_roles':12,'metadata_channel_pairs':20,
        'complete_minute_prefix_rows':sum(v['complete_rows'] for v in prefixes.values()),'numeric_minute_prefix_cells':sum(v['numeric_cells'] for v in prefixes.values()),
        'missing_minute_prefix_cells':sum(v['missing_cells'] for v in prefixes.values()),'status_counts':dict(Counter(r['status'] for r in roles)),
        'whole_minute_objects_acquired':0,'physical_admissions':0}
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'prefixes':prefixes,'selected_hourly_rows':selected,'selected_hourly_stream_sha256':stream,
        'metadata_pairs':units,'windows':windows,'roles':roles,'groups':groups,'lineage':kernel.lineage(),'counts':counts,'limits':p['limits'],
        'empirical_identification_admission':'HOLD','all_alternatives_retained':True,'numerical_compatibility_is_physical_unit_validation':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256');args=parser.parse_args()
    p=record.checked(args.freeze_sha256);path=record.STAGE/'results/study.json'
    if args.action=='replay':assert record.sha(path)==args.study_sha256
    result=execute(p,args.freeze_sha256)
    if args.action=='capture':record.write(path,result)
    else:assert path.read_bytes()==record.encoded(result)
    print({'status':'PASS','study_sha256':record.sha(path),'counts':result['counts'],'admission':'HOLD'})
