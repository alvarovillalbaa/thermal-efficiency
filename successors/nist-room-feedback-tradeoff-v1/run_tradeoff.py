"""Compute exact conditional declaration bounds for a single delivery tape."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("nist-room-variable-feedback-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/12-02/nist-room-variable-feedback-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_tradeoff.py", "audit_tradeoff.py", "tests/test_tradeoff.py")

sys.path.insert(0,str(PARENT))
import run_grouped_delay as grouped
from run_grouped_delay import EMPTY, claim, digest, encode, load, require
from audit_variable_delay import witness


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["variable_feedback_receipt_sha256"]
    require(digest(RECEIPT)==pin, "pinned variable-feedback receipt")
    verified = load(RECEIPT)
    require(verified["status"]==verified["independent_audit"]["status"]=="PASS" and verified["exact_replay"]
            and all(digest(OWNER / p)==h for p,h in verified["files_sha256"].items()), "verified input bindings")
    old,caps,hour,context,constant,frozen = grouped.bind()
    result = PARENT / "results/study.json"
    require(digest(result)==verified["study_sha256"] and digest(PARENT / "freeze.json")==verified["freeze_sha256"]
            and load(PARENT / "freeze.json")==frozen, "pinned variable-delay outcome and method")
    method = {"study":plan["study"],"variable_feedback_receipt_sha256":pin,
              "previous_study_sha256":verified["study_sha256"],"files_sha256":{p:digest(HERE / p) for p in FILES}}
    return old | {"study":plan["study"]},caps,hour,context,constant,load(result),method


def merge(table,false,low,high):
    a,b = table.get(false,(low,high))
    table[false] = min(a,low),min(b,high)


class ConditionalMonth(grouped.Month):
    def solve(self,hour,states,pending):
        self.visited += 1
        require(self.visited<=self.limit,"registered monthly joint state budget")
        if hour==len(self.groups) or all(state is None for state in states):
            tail = self.tails(pending)
            return {0:((0,tail),(0,tail))}
        group = self.groups[hour]
        day = self.rows[group[0]][1]
        table = {}
        for released in self.branches(hour,pending):
            observed = tuple(self.settle(state,[j for j,mask in pending if j in released and mask & (1 << arm)])
                             for arm,state in enumerate(states))
            retained = tuple((j,mask) for j,mask in pending if j not in released)
            observed,keep,discard = self.simplify(observed,retained,day)
            tape = discard | sum(self.token(j,self.delivery[j][hour]) for j in released)
            correct = false = 0
            new = list(keep)
            for j in group:
                _,d,bad,_ = self.rows[j]
                code = sum(1 << arm for arm,state in enumerate(observed) if self.permitted(state,new,arm,d))
                if code:
                    new.append((j,code))
                delta = int(bool(code & 2))-int(bool(code & 1))
                correct += delta*(not bad)
                false += delta*bad
            for f,((lo,lo_tape),(neg_hi,hi_tape)) in self.solve(hour+1,observed,tuple(new)).items():
                merge(table,f+false,(lo+correct,tape|lo_tape),(neg_hi-correct,tape|hi_tape))
        return table

    def endpoints(self,domains):
        table = self.solve(0,(EMPTY,EMPTY),())
        self.solve.cache_clear()
        rows = {}
        for f,(left,right) in sorted(table.items()):
            extremes = {}
            for label,(signed,tape),sign in (("minimum",left,1),("maximum",right,-1)):
                counts = witness(self.rows,domains,self.cap,self.slots,tape)
                require(counts[3]-counts[1]==f and counts[2]-counts[0]==sign*signed, "same-tape monthly counts")
                extremes[label] = {"correct_delta":sign*signed,"tape":tape,"counts":counts}
            rows[str(f)] = extremes
        return {"states":self.visited,"by_false_delta":rows}


def campaign(months):
    table = {0:((0,()),(0,()))}
    for month,record in sorted(months.items()):
        updated = {}
        for old,((lo,lo_choices),(neg_hi,hi_choices)) in table.items():
            for key,extrema in record["by_false_delta"].items():
                delta = int(key)
                merge(updated,old+delta,
                      (lo+extrema["minimum"]["correct_delta"],lo_choices+((month,key),)),
                      (neg_hi-extrema["maximum"]["correct_delta"],hi_choices+((month,key),)))
        table = updated
    result = {}
    for f,(left,right) in sorted(table.items()):
        case = {}
        for label,(signed,parts),sign in (("minimum",left,1),("maximum",right,-1)):
            totals = [0,0,0,0]
            for month,key in parts:
                row = months[month]["by_false_delta"][key][label]
                totals = [a+b for a,b in zip(totals,row["counts"],strict=True)]
            require(totals[3]-totals[1]==f and totals[2]-totals[0]==sign*signed,"campaign witness uses same tape")
            case[label] = {"correct_delta":sign*signed,"monthly_false_deltas":dict(parts),"counts":totals}
        result[str(f)] = case
    return result


def no_extra_false(table):
    return {
        "daily": max((row["maximum"]["correct_delta"] for f,row in table.items() if int(f)<=0),default=None),
        "shared": max((-row["minimum"]["correct_delta"] for f,row in table.items() if int(f)>=0),default=None),
    }


def projections(table):
    return {"min_correct":min(row["minimum"]["correct_delta"] for row in table.values()),
            "max_correct":max(row["maximum"]["correct_delta"] for row in table.values()),
            "min_false":min(map(int,table)), "max_false":max(map(int,table))}


def compute(plan,caps,hour,context,old,marker):
    batches = grouped.previous.qualified(plan,hour,context)
    require({m:len(rows) for m,rows in batches.items()}==old["eligible_by_month"],"same 377 eligible issue roles")
    cards = {}
    for arm,domains in plan["delay_classes_h"].items():
        months = {}
        for month,rows in batches.items():
            model = ConditionalMonth(rows,domains,caps["date_cap"],caps["per_day_slots"],plan["maximum_states_per_month"])
            result = months[month] = model.endpoints(domains)
            print(f"{arm} {month}: {result['states']} states and {len(result['by_false_delta'])} conditional rows",
                  file=sys.stderr,flush=True)
        total = campaign(months)
        require(projections(total)==old["cards"][arm]["extrema_daily_minus_shared"],"existing marginal extrema retained")
        cards[arm] = {"months":months,"by_false_delta":total,"best_correct_gain_with_no_extra_false":no_extra_false(total)}
    return marker | {"eligible_by_month":old["eligible_by_month"],"cards":cards}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,caps,hour,context,constant,old,method = bind()
    if args.action=="seal":
        require(not OUT.exists(),"fresh tradeoff study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(digest(FREEZE)==args.freeze_sha256 and load(FREEZE)==method,"pinned tradeoff method")
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256,"previous_study_sha256":method["previous_study_sha256"]}
    first,result = OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
        claim(result,compute(plan,caps,hour,context,old,marker))
        print(digest(result))
        return
    require(load(first)==marker and digest(result)==args.study_sha256,"pinned tradeoff result")
    if args.action=="replay":
        require(result.read_bytes()==encode(compute(plan,caps,hour,context,old,marker)),"byte-identical tradeoff replay")
        print(args.study_sha256)
    else:
        from audit_tradeoff import audit
        checked = audit(plan,caps,hour,context,constant,old,marker,load(result))
        sys.stdout.buffer.write(encode(checked | {"study_sha256":args.study_sha256}))


if __name__=="__main__":
    main()
