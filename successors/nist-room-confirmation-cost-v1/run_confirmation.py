"""Find least confirmation delays for exact paired NIST score differences."""

import argparse
from bisect import bisect_left
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-feedback-tradeoff-v1")
RECEIPT = OWNER/"docs/results/2026/12-02/nist-room-feedback-tradeoff-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
FILES = ("protocol.json","README.md","run_confirmation.py","audit_confirmation.py","tests/test_confirmation.py")

sys.path.insert(0,str(PARENT))
import run_tradeoff as parent
from run_tradeoff import EMPTY, claim, digest, encode, grouped, load, require, witness


def bind():
    plan = load(HERE/"protocol.json")
    pin = plan["tradeoff_receipt_sha256"]
    require(digest(RECEIPT)==pin,"pinned conditional tradeoff receipt")
    receipt = load(RECEIPT)
    require(receipt["status"]==receipt["independent_audit"]["status"]=="PASS" and receipt["exact_replay"]
            and all(digest(OWNER/p)==h for p,h in receipt["files_sha256"].items()),"verified source and predecessor")
    source,caps,hour,context,constant,_,method = parent.bind()
    path = PARENT/"results/study.json"
    require(digest(path)==receipt["study_sha256"] and digest(PARENT/"freeze.json")==receipt["freeze_sha256"]
            and load(PARENT/"freeze.json")==method,"pinned paired outcome and method")
    domains = source["delay_classes_h"][plan["domain"]]
    control = source["delay_classes_h"][plan["control"]]
    require(domains["breach"]==control["breach"]==[1,24]
            and domains["confirmation"]==[0,24] and control["confirmation"]==[0,0]
            and source["maximum_states_per_month"]==plan["maximum_states_per_month"],"same delay domains and budget")
    freeze = {"study":plan["study"],"tradeoff_receipt_sha256":pin,
              "files_sha256":{p:digest(HERE/p) for p in FILES}}
    return plan,source,caps,hour,context,load(path),freeze


def tape_cost(rows,tape):
    hours = [(tape >> (grouped.TAPE_BITS*i) & 31)-1 for i,(_,_,bad,_) in enumerate(rows) if not bad]
    return sum(d>0 for d in hours),sum(max(0,d) for d in hours)


class DelayMonth(grouped.Month):
    def __init__(self,rows,domains,cap,slots,limit):
        super().__init__(rows,domains,cap,slots,limit)
        self.observed_by = [tuple(sorted(m)) for m in self.delivery]

    def assignments(self,reports,hour):
        n = total = tape = 0
        for j in reports:
            indices = self.observed_by[j]
            d = self.delivery[j][indices[bisect_left(indices,hour)]]
            weight = 0 if self.rows[j][2] else d
            n += weight>0
            total += weight
            tape |= self.token(j,d)
        return n,total,tape

    def solve(self,hour,states,pending):
        self.visited += 1
        require(self.visited<=self.limit,"registered monthly minimum-cost state budget")
        if hour==len(self.groups) or all(state is None for state in states):
            return {(0,0):self.assignments((j for j,_ in pending),hour)}
        group = self.groups[hour]
        day = self.rows[group[0]][1]
        best = {}
        for released in self.branches(hour,pending):
            settled = tuple(self.settle(state,[j for j,mask in pending if j in released and mask & (1 << arm)])
                            for arm,state in enumerate(states))
            retained = tuple((j,mask) for j,mask in pending if j not in released)
            settled,keep,_ = self.simplify(settled,retained,day)
            live = {j for j,_ in keep}
            drop = (j for j,_ in retained if j not in live)
            n,h,t = self.assignments(released,hour)
            no,ho,to = self.assignments(drop,hour+1)
            correct = false = 0
            incoming = list(keep)
            for j in group:
                _,day,bad,_ = self.rows[j]
                code = sum(1 << arm for arm,state in enumerate(settled) if self.permitted(state,incoming,arm,day))
                if code:
                    incoming.append((j,code))
                delta = int(bool(code & 2))-int(bool(code & 1))
                correct += delta*(not bad)
                false += delta*bad
            for (f,c),(count,delay,tape) in self.solve(hour+1,settled,tuple(incoming)).items():
                key = f+false,c+correct
                cost = count+n+no,delay+h+ho,tape|t|to
                best[key] = min(cost,best.get(key,cost))
        return best

    def results(self,domains):
        table = self.solve(0,(EMPTY,EMPTY),())
        self.solve.cache_clear()
        output = {}
        for (f,c),(n,h,tape) in table.items():
            counts = witness(self.rows,domains,self.cap,self.slots,tape)
            require(counts[3]-counts[1]==f and counts[2]-counts[0]==c and tape_cost(self.rows,tape)==(n,h),
                    "same literal counts and confirmation cost")
            output[f"{f}/{c}"] = {"cost":[n,h],"counts":counts,"tape":tape}
        return {"states":self.visited,"minimum_by_exact_deltas":output}


def campaign(months):
    table = {(0,0):(0,0,())}
    for month,data in sorted(months.items()):
        updated = {}
        for (f,c),(n,h,parts) in table.items():
            for key,entry in data["minimum_by_exact_deltas"].items():
                u,v = map(int,key.split("/"))
                a,b = entry["cost"]
                edge = f+u,c+v
                cost = n+a,h+b,(*parts,(month,key))
                updated[edge] = min(cost,updated.get(edge,cost))
        table = updated
    records = {}
    for (f,c),(n,h,keys) in table.items():
        counts = [months[m]["minimum_by_exact_deltas"][k]["counts"] for m,k in keys]
        total = [sum(x) for x in zip(*counts,strict=True)]
        require((total[3]-total[1],total[2]-total[0])==(f,c),"same combined tape scores")
        records[f"{f}/{c}"] = {"cost":[n,h],"counts":total,"monthly_keys":dict(keys)}
    return records


def targets(plan,records):
    cases = [(tuple(row["cost"]),*map(int,key.split("/"))) for key,row in records.items()]

    def select(accept):
        value = min((row for row in cases if accept(row[1],row[2])),default=None)
        return f"{value[1]}/{value[2]}" if value is not None else None

    return {"equal_false":{str(k):select(lambda f,c:f==0 and c<=-k) for k in plan["shared_gain_targets_at_equal_false"]},
            "shared_gain_no_extra_false":select(lambda f,c:f>=0 and c<0)}


def range_by_false(records):
    result = {}
    for key in records:
        f,c = key.split("/")
        c = int(c)
        lo,hi = result.get(f,(c,c))
        result[f] = min(lo,c),max(hi,c)
    return result


def compute(plan,source,caps,hour,context,previous,marker):
    domains = source["delay_classes_h"][plan["domain"]]
    cohort = grouped.previous.qualified(source,hour,context)
    require(previous["eligible_by_month"]=={k:len(rows) for k,rows in cohort.items()},"same frozen eligibility roster")
    months = {}
    for month,rows in cohort.items():
        model = DelayMonth(rows,domains,caps["date_cap"],caps["per_day_slots"],plan["maximum_states_per_month"])
        value = months[month] = model.results(domains)
        print(f"{month}: {value['states']} states",file=sys.stderr,flush=True)
    records = campaign(months)
    for table,arm in ((records,plan["domain"]),
                      ({k:v for k,v in records.items() if v["cost"]==[0,0]},plan["control"])):
        former = previous["cards"][arm]["by_false_delta"]
        require(range_by_false(table)=={k:(v["minimum"]["correct_delta"],v["maximum"]["correct_delta"])
                                       for k,v in former.items()},"reproduces inherited conditional extrema")
    return marker | {"eligible_by_month":previous["eligible_by_month"],"months":months,
                     "minimum_by_exact_deltas":records,"targets":targets(plan,records)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,source,caps,hour,context,previous,freeze = bind()
    if args.action=="seal":
        require(not OUT.exists(),"fresh confirmation delay study")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    require(digest(FREEZE)==args.freeze_sha256 and load(FREEZE)==freeze,"pinned confirmation cost method")
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
    else:
        require(load(first)==marker and digest(study)==args.study_sha256,"pinned first confirmation cost capture")
    if args.action=="audit":
        from audit_confirmation import audit
        checked = audit(plan,source,caps,hour,context,previous,load(study),marker)
        sys.stdout.buffer.write(encode(checked | {"study_sha256":args.study_sha256}))
        return
    result = compute(plan,source,caps,hour,context,previous,marker)
    if args.action=="capture":
        claim(study,result)
    else:
        require(study.read_bytes()==encode(result),"byte-identical confirmation cost replay")
    print(digest(study))


if __name__=="__main__":
    main()
