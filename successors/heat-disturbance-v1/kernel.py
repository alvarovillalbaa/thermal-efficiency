"""Complete time covers for the supremal arbitrary net-heat disturbance."""
from fractions import Fraction as Q
import heapq
import record


def nominal_path(p,L,duty):
    lib=record.arithmetic()
    holds=lib.schedule(L,duty,p['horizon'])
    starts=[]
    start=[p['target']]*2
    for h in holds:
        starts.append(start)
        eq=p['B']+p['span']*h['on']
        start=lib.step(start,eq,h['right_h']-h['left_h'],p['tau'])
    return holds,starts


def leaf_lower(left,right,hold,start,eq,p,A,rho,G):
    lib=record.arithmetic()
    bounds=lib.range_bound(left,right,hold,start,eq,p,A,rho,G)
    margin=min(bounds[0]-p['low'],p['high']-bounds[1])
    denominator=1-lib.decay(right/p['tau'])[0]
    if denominator<=0:
        raise ValueError('positive-time disturbance response')
    return p['H']*max(Q(0),margin)/denominator


def point_upper(t,hold,start,eq,p,A,rho,G):
    if t==0:
        return None
    lib=record.arithmetic()
    point=lib.point(t,hold,start,eq,p,A,rho,G)
    e=lib.decay(t/p['tau'])
    denominator=[1-e[1],1-e[0]]
    if denominator[0]<=0:
        raise ValueError('strict point response')
    low,high=point['lower_phase_envelope_c'],point['upper_phase_envelope_c']
    candidates=[]
    for side,margins in [('LOWER',[low[0]-p['low'],low[1]-p['low']]),
                         ('UPPER',[p['high']-high[1],p['high']-high[0]])]:
        if margins[1]<0:
            raise ValueError('accepted nominal case contradicts point')
        interval=[p['H']*max(Q(0),margins[0])/denominator[1],p['H']*margins[1]/denominator[0]]
        candidates.append({'kind':'FINITE_POINT','hold_index':hold['index'],'time_h':t,'side':side,'threshold_interval_kw':interval})
    return min(candidates,key=lambda c:c['threshold_interval_kw'][1])


def periodic_bound(parent,schedule,p):
    low=list(map(Q,parent['periodic_temperature_min_c']))
    high=list(map(Q,parent['periodic_temperature_max_c']))
    intervals={'LOWER':[p['H']*(v-p['low'])for v in low],
        'UPPER':[p['H']*(p['high']-v)for v in reversed(high)]}
    nodes=schedule['closed_base_nodes']
    candidates=[]
    for side,interval in intervals.items():
        idx=min(range(len(nodes)),key=lambda i:Q(nodes[i][1][1]))if side=='LOWER'else max(range(len(nodes)),key=lambda i:Q(nodes[i][1][0]))
        candidates.append({'kind':'PERIODIC_LIMIT','endpoint_index':idx,'time_h':Q(nodes[idx][0]),'side':side,'threshold_interval_kw':interval})
    return min(v[0]for v in intervals.values()),min(candidates,key=lambda c:c['threshold_interval_kw'][1])


def radius(p,L,duty,A,rho,parent,schedule,protocol):
    lib=record.arithmetic()
    if min(p['H'],p['tau'],p['horizon'])<=0 or p['horizon']/p['tau']>2 or A<0 or rho<0:
        raise ValueError('positive plant and registered horizon')
    if p['target']-rho<p['low']or p['target']+rho>p['high']:
        raise ValueError('initial band inside comfort')
    tol=Q(protocol['radius_width_target_kw'])
    if tol<=0:
        raise ValueError('positive radius resolution')
    holds,starts=nominal_path(p,L,duty)
    G=lib.gain(p['tau'],p['period'])
    per_lower,best=periodic_bound(parent,schedule,p)
    if per_lower<0:
        raise ValueError('accepted periodic nominal certificate')
    heap=[]
    leaves={}
    queries={}
    serial=0
    def point(hid,t):
        nonlocal best
        key=(hid,t)
        if key not in queries:
            h=holds[hid]
            eq=p['B']+p['span']*h['on']
            queries[key]=point_upper(t,h,starts[hid],eq,p,A,rho,G)
        obj=queries[key]
        if obj is not None and obj['threshold_interval_kw'][1]<best['threshold_interval_kw'][1]:
            best=obj
    def add(hid,left,right,depth,path):
        nonlocal serial
        h=holds[hid]
        eq=p['B']+p['span']*h['on']
        lower=leaf_lower(left,right,h,starts[hid],eq,p,A,rho,G)
        item=(lower,serial,hid,left,right,depth,path)
        serial+=1
        heapq.heappush(heap,item)
        leaves[hid,path]=item
        for t in [left,right,(left+right)/2]:
            point(hid,t)
    for h in holds:
        add(h['index'],h['left_h'],h['right_h'],0,'')
    capped=False
    while min(per_lower,heap[0][0])<max(Q(0),best['threshold_interval_kw'][1]-tol):
        _,_,hid,left,right,depth,path=heapq.heappop(heap)
        if depth>=protocol['maximum_cover_depth']or len(leaves)+1>protocol['maximum_cover_leaves_per_case']:
            heapq.heappush(heap,leaves[hid,path])
            capped=True
            break
        del leaves[hid,path]
        mid=(left+right)/2
        add(hid,left,mid,depth+1,path+'0')
        add(hid,mid,right,depth+1,path+'1')
    lower=max(Q(0),min(per_lower,heap[0][0]))
    upper=best['threshold_interval_kw'][1]
    if lower>upper:
        raise ValueError('radius lower/upper contradiction')
    trees=[]
    for h in holds:
        paths={path for hid,path in leaves if hid==h['index']}
        def tree(prefix):
            return '0'if prefix in paths else '1'+tree(prefix+'0')+tree(prefix+'1')
        trees.append(tree(''))
    return {'status':'RADIUS_ENCLOSED'if upper-lower<=tol else 'RADIUS_WIDTH_UNRESOLVED',
        'radius_interval_kw':[lower,upper],'periodic_radius_lower_kw':per_lower,
        'first_horizon_radius_lower_kw':heap[0][0],'upper_support':best,'cover_trees':trees,
        'cover_leaves':len(leaves),'point_support_queries':sum(v is not None for v in queries.values()),
        'cover_cap_exhausted':capped}


def violation(probe,support,p,A,rho,L,duty,parent,schedule,maximum_cycles):
    D=Q(probe)
    if D<=Q(support['threshold_interval_kw'][1]):
        raise ValueError('strict excluded disturbance required')
    lib=record.arithmetic()
    side=support['side']
    if support['kind']=='FINITE_POINT':
        holds,starts=nominal_path(p,L,duty)
        h=holds[support['hold_index']]
        t=Q(support['time_h'])
        w=lib.point(t,h,starts[h['index']],p['B']+p['span']*h['on'],p,A,rho,lib.gain(p['tau'],p['period']))
        shift_lower=D/p['H']*(1-lib.decay(t/p['tau'])[1])
        margin=p['low']-(w['lower_phase_envelope_c'][1]-shift_lower)if side=='LOWER'else w['upper_phase_envelope_c'][0]+shift_lower-p['high']
        if margin<=0:
            raise ValueError('strict finite disturbance witness')
        return {'kind':'FINITE_POINT','time_h':t,'side':side,'constant_disturbance_kw':-D if side=='LOWER'else D,
            'initial_offset_K':-rho if side=='LOWER'else rho,'fixed_weather_phase':'align_finite_start_response_at_selected_time',
            'violation_margin_lower_K':margin,'minimum_violation_time_claimed':False}
    idx=support['endpoint_index']
    t,value=schedule['closed_base_nodes'][idx]
    value=list(map(Q,value))
    R=list(map(Q,parent['weather_radius_K']))
    margin=p['low']-(value[1]-R[0]-D/p['H'])if side=='LOWER'else value[0]+R[0]+D/p['H']-p['high']
    if margin<=0:
        raise ValueError('strict periodic disturbance witness')
    M=max(abs(Q(v))for v in schedule['closing_center_offset_K'])+R[1]+D/p['H']
    alpha=Q(schedule['contraction'][1])
    n=1
    while alpha**n*M>=margin:
        n*=2
        if n>maximum_cycles:
            raise ValueError('constructive cycle cap')
    return {'kind':'PERIODIC_LIMIT_TO_FINITE_POINT','endpoint_index':idx,'offset_time_h':Q(t),'cycle_count':n,
        'time_h':n*p['horizon']+Q(t),'side':side,'constant_disturbance_kw':-D if side=='LOWER'else D,
        'initial_offset_K':Q(0),'fixed_weather_phase':'align_periodic_response_at_selected_endpoint',
        'periodic_margin_lower_K':margin,'initial_difference_upper_K':M,'transient_error_upper_K':alpha**n*M,
        'minimum_violation_time_claimed':False}
