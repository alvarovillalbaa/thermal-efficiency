"""The unchanged repeat/finite-start cohort and its original cards."""
from fractions import Fraction as Q
import record

PINS={
    'repeated-horizon-v1':{
        'freeze.json':'87d23b836860ca039e26186189f3cd2667f2922af27baea23e5c1ce13691bfa1',
        'results/study.json':'d04e3b760f18626e76777e2db6a448557a349913f8ac0f2964ad053d3a4b6868',
        'results/audit.json':'598b17a12c0702c09a4577a6dace332af768a40ec9ef4c7385c951624cfff97b'},
    'finite-start-v1':{
        'freeze.json':'67ddf611b1e74d889913e94808fed6dffd3505503cfd59acae6254afc33bde79',
        'results/study.json':'c85190463a9dd3b1fad5961a9f2f73e44c8254fd96db3856719a82b4238a661a',
        'results/audit.json':'cb0cccba905a1bf143e84b8859f05414b9c586e4519bb568493fb1d51af03fe3'}}


def accepted():
    reports=[]
    for stage,pins in PINS.items():
        base=record.OWNER/'successors'/stage
        for n,v in pins.items():
            if len(v)!=64 or record.sha(base/n)!=v:
                raise ValueError('accepted parent identity:'+stage+'/'+n)
        r,a=[record.load(base/n)for n in ['results/study.json','results/audit.json']]
        if r['status']!=a['status']or r['status']!='PASS'or a['study_sha256']!=pins['results/study.json']or a['counts']!=r['counts']:
            raise ValueError('accepted parent audit:'+stage)
        reports.append(r)
    repeat,finite=reports
    inputs=record.load(record.OWNER/'successors/finite-start-v1/inputs.json')
    card=record.load(record.OWNER/inputs['source_inputs'])
    weather=record.load(record.OWNER/inputs['source_weather_study'])['cases']
    if (len(repeat['cases']),len(finite['cases']),len(repeat['schedules']),len(weather))!=(324,324,27,108):
        raise ValueError('complete inherited cohort')
    if Q(inputs['horizon_h'])!=48 or Q(inputs['weather_period_h'])!=24:
        raise ValueError('source periods')
    finite_by={c['case_id']:c for c in finite['cases']}
    if len(finite_by)!=324:
        raise ValueError('unique finite IDs')
    for row in repeat['cases']:
        old=finite_by[row['case_id']]
        for k in ['source_case_id','amplitude_K','initial_half_width_K']:
            if row[k]!=old[k]:
                raise ValueError('source join:'+k)
        if row['parent_first_horizon_status']!=old['status']:
            raise ValueError('old finite outcome')
    return repeat,finite,inputs,card,weather


def parameters(row,card,inputs):
    H=Q(card['H_kw_K'])
    return {'target':Q(card['target_c']),'B':Q(row['air_c'])+Q(card['internal_gain_kw'])/H,
        'span':Q(card['hp_on_heat_kw'])/H,'tau':Q(card['C_kwh_K'])/H,'H':H,
        'low':Q(card['comfort_c'][0]),'high':Q(card['comfort_c'][1]),
        'horizon':Q(inputs['horizon_h']),'period':Q(inputs['weather_period_h'])}
