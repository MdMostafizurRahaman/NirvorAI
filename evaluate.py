"""Calibrate on cal, select a policy on dev, replay on untouched test groups."""
import argparse
import json
import math
import random
from statistics import mean
from pathlib import Path

def confidence(s, t):
    return 1/(1+math.exp(-abs(s["z"])/t))

def correct(r, mode):
    return int((r[mode]["z"]>=0)==r["label"])

def fit_temp(rows, mode):
    def loss(t):
        def nll(r):
            x = r[mode]["z"]*(1-2*r["label"])/t
            return max(x,0)+math.log1p(math.exp(-abs(x)))
        return mean(map(nll,rows))
    return min([2**(k/8) for k in range(-32,41)], key=loss)

def split(rows):
    groups, ids = {}, set()
    sets = {k:[] for k in ("cal","dev","test")}
    for r in rows:
        s,g = r["split"], r["group"]
        if s not in sets or not g or r["id"] in ids or groups.setdefault(g,s)!=s:
            raise ValueError("Invalid split, duplicate ID or group leakage")
        ids.add(r["id"])
        sets[s].append(r)
    if not all(sets.values()):
        raise ValueError("Need cal, dev and test partitions")
    return sets.values()

def bucket(s, t):
    return str(min(4,int((confidence(s,t)-.5)*10))) + ("L" if s["mass"]<.5 else "H")

def gains(cal, t):
    sums, counts = {}, {}
    for r in cal:
        k = bucket(r["low"],t)
        sums[k] = sums.get(k,0)+correct(r,"high")-correct(r,"low")
        counts[k] = counts.get(k,0)+1
    return {k:v/(counts[k]+10) for k,v in sums.items()}

def retry(low, policy):
    t = policy["temp"]["low"]
    if policy["rule"]=="gain":
        return policy["gain"].get(bucket(low,t),0)>policy["cut"]
    return confidence(low,t)<policy["cut"]

def tune(cal,dev,budget,rule):
    temp = {m:fit_temp(cal,m) for m in ("low","high")}
    gain = gains(cal,temp["low"])
    cuts = sorted({v for v in [0,*gain.values()] if v>=0}) if rule=="gain" else [i/100 for i in range(50,102)]
    best = None
    for cut in cuts:
        policy = dict(temp=temp, gain=gain, cut=cut, rule=rule, dev_budget=budget)
        flags = [retry(r["low"],policy) for r in dev]
        if mean(flags)>budget:
            continue
        score = sum(correct(r,"high" if f else "low") for f,r in zip(flags,dev))
        cost = sum(r["high"]["ms"] for f,r in zip(flags,dev) if f)
        if best is None or (score,-cost)>best[0]:
            best = ((score,-cost),policy)
    return best[1]

def metrics(rows, modes, temps, cascade=False):
    ok, prob, lat, tok = [],[],[],[]
    for r,m in zip(rows,modes,strict=True):
        ok.append(correct(r,m))
        prob.append(confidence(r[m],temps.get(m,1)))
        extra = r["low"] if cascade and m=="high" else {}
        lat.append(r[m]["ms"]+extra.get("ms",0))
        tok.append(r[m]["tokens"]+extra.get("tokens",0))
    ece = sum(abs(sum(c-y for c,y in zip(prob,ok) if min(9,int(10*c))==b)) for b in range(10))/len(ok)
    return dict(n=len(ok),accuracy=mean(ok),ece=ece,brier=mean((c-y)**2 for c,y in zip(prob,ok)),
                mean_ms=mean(lat),p95_ms=sorted(lat)[math.ceil(.95*len(lat))-1],mean_tokens=mean(tok),
                high_fraction=modes.count("high")/len(ok))

def evaluate(rows, budget):
    if not 0<=budget<=1:
        raise ValueError("Budget must be in [0,1]")
    cal,dev,test = split(rows)
    results = {}
    for m in ("low","high","default"):
        if all(m in r for r in rows):
            results[m] = metrics(test,[m]*len(test),{})
            results[m+"_calibrated"] = metrics(test,[m]*len(test),{m:fit_temp(cal,m)})
    for rule in ("confidence","gain"):
        p = tune(cal,dev,budget,rule)
        modes = ["high" if retry(r["low"],p) else "low" for r in test]
        result = metrics(test,modes,p["temp"],True)
        result["policy"] = p
        result["fixes"] = sum(correct(r,m)>correct(r,"low") for r,m in zip(test,modes))
        result["regressions"] = sum(correct(r,m)<correct(r,"low") for r,m in zip(test,modes))
        rng = random.Random(17)
        trials = []
        for _ in range(100):
            rng.shuffle(modes)
            trials.append(metrics(test,modes,p["temp"],True))
        result["random_same_count"] = {k:mean(x[k] for x in trials) for k in trials[0]}
        results[rule] = result
    return results

if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("trace",type=Path)
    p.add_argument("--budget",type=float,default=.25)
    a = p.parse_args()
    print(json.dumps(evaluate([json.loads(line) for line in a.trace.read_text().splitlines()],a.budget),indent=2))

