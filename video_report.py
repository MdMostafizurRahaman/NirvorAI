"""Pilot report. No optimization on the test set."""
import json
from collections import Counter,defaultdict
from pathlib import Path

import numpy as np
from video_benchmark import OPTIONS,MODES,PROTOCOL,load_rows

def grouped_ci(rows,values):
    # Resample whole source groups. Clips from one group are correlated.
    by_group=defaultdict(list)
    for r,v in zip(rows,values,strict=True):
        by_group[r["group"]].append(v)
    totals=np.array([[sum(v),len(v)] for v in by_group.values()])
    rng=np.random.default_rng(117)
    draws=totals[rng.integers(len(totals),size=(2000,len(totals)))].sum(axis=1)
    return [round(float(x),4) for x in np.percentile(draws[:,0]/draws[:,1],[2.5,97.5])]

def metrics(rows,chosen,costs):
    truth=[r["label"] for r in rows]
    ok=[int(a==b) for a,b in zip(chosen,truth,strict=True)]
    n=len(ok)
    per={k:dict(total=truth.count(k),correct=sum(v for y,v in zip(truth,ok) if y==k)) for k in OPTIONS}
    return dict(n=n,correct=sum(ok),accuracy=sum(ok)/n,ci95=grouped_ci(rows,ok),
                macro_recall=float(np.mean([v["correct"]/v["total"] for v in per.values() if v["total"]])),
                p50_ms=float(np.median(costs)),p95_ms=float(np.percentile(costs,95)),
                mean_ms=float(np.mean(costs)),within_500ms_and_correct=sum(v for c,v in zip(costs,ok) if c<=500)/n,
                predictions=dict(Counter(chosen)),per_class=per)

def safe_read(path):
    data=[json.loads(x) for x in path.read_text().splitlines()]
    labels=load_rows()
    if len(data)!=len(labels) or {r["id"] for r in data}!={r["id"] for r in labels}:
        raise ValueError("Incomplete or duplicate trace")
    truth={r["id"]:r for r in labels}
    if len({(r["revision"],r["edge"]) for r in data})!=1:
        raise ValueError("Mixed experiment")
    for r in data:
        if r["protocol"]!=PROTOCOL:
            raise ValueError("Protocol mismatch")
        r.update(truth[r["id"]])
        for mode,n in zip(MODES,[1,2,4,4]):
            item=r[mode]
            p=item["probabilities"]
            choices=OPTIONS[::-1] if mode=="reverse_options" else OPTIONS
            if (len(p)!=10 or not np.isclose(sum(p),1) or min(p)<0 or
                item["prediction"]!=choices[int(np.argmax(p))] or
                not np.isclose(item["score"],max(p)) or not 0<=item["option_mass"]<=1.00001 or
                item["tokens"]!=n*(r["edge"]//64)**2 or len(item["frames"])!=n or
                not 0<item["ms"]<float("inf")):
                raise ValueError((r["id"],mode))
    return data

def choose_cut(dev):
    # Compare a low-score retry against no retry with <= 1/3 escalation on validation.
    def best(c):
        flags=[r["one"]["score"]<c for r in dev]
        if sum(flags)>len(dev)//3:
            return (-1,0)
        return (sum(r["four" if f else "one"]["prediction"]==r["label"] for r,f in zip(dev,flags)),-sum(flags))
    return max([i/100 for i in range(101)],key=best)

def report(data):
    dev=[r for r in data if r["split"]=="val"]
    test=[r for r in data if r["split"]=="test"]
    cut=choose_cut(dev)
    result={"dev_n":len(dev),"test_groups":len({r["group"] for r in test}),
            "peak_mib":max(r["peak_mib"] or 0 for r in data),"revision":data[0]["revision"]}
    for mode in MODES:
        out=metrics(test,[r[mode]["prediction"] for r in test],[r[mode]["ms"] for r in test])
        out["mean_option_mass"]=float(np.mean([r[mode]["option_mass"] for r in test]))
        out["wrong_score_over_90"]=sum(r[mode]["score"]>.9 and r[mode]["prediction"]!=r["label"] for r in test)
        result[mode]=out
    agree=[r for r in test if r["four"]["prediction"]==r["reverse_options"]["prediction"]]
    result["order_check"]=dict(agree=len(agree),total=len(test),correct_when_agreed=sum(
        r["four"]["prediction"]==r["label"] for r in agree))
    delta=[int(r["four"]["prediction"]==r["label"])-int(r["one"]["prediction"]==r["label"]) for r in test]
    result["four_minus_one"]=dict(fixes=delta.count(1),regressions=delta.count(-1),ci95=grouped_ci(test,delta))
    flags=[r["one"]["score"]<cut for r in test]
    pred=[r["four" if f else "one"]["prediction"] for r,f in zip(test,flags)]
    costs=[r["one"]["ms"]+(r["four"]["ms"] if f else 0) for r,f in zip(test,flags)]
    result["adaptive_replay"]=dict(cut=cut,retries=sum(flags),**metrics(test,pred,costs))
    return result

if __name__=="__main__":
    for path in Path("results").glob("video*-*.jsonl"):
        result=report(safe_read(path))
        path.with_suffix(".json").write_text(json.dumps(result,indent=2))
        print(path)
        for m in (*MODES,"adaptive_replay"):
            x=result[m]
            print(m,x["correct"],x["n"],round(x["p50_ms"],1),round(x["p95_ms"],1))
        print(result["order_check"],result["four_minus_one"])
