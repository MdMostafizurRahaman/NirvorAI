"""Exploratory v2. Estimate the average log-option prior on validation videos only."""
import json
from pathlib import Path
import numpy as np
from video_benchmark import MODES,OPTIONS,load_rows
from video_report import metrics,safe_read

def logp(row,mode):
    x=np.array(row[mode]["probabilities"],dtype=float)
    return np.log(np.maximum(1.e-10,x[::-1] if mode=="reverse_options" else x))

def fit(dev):
    if not dev or any(r["split"]!="val" for r in dev):
        raise ValueError("Fit on validation only")
    return {m:np.mean([logp(r,m) for r in dev],axis=0) for m in MODES}

def predict(r,prior,m):
    if m=="both":
        return OPTIONS[int(np.argmax(sum(logp(r,k)-prior[k] for k in ("four","reverse_options"))))]
    return OPTIONS[int(np.argmax(logp(r,m)-prior[m]))]

def analyze(rows):
    dev=[r for r in rows if r["split"]=="val"]
    test=[r for r in rows if r["split"]=="test"]
    if {r["group"] for r in dev}&{r["group"] for r in test}:
        raise ValueError("Group leakage")
    prior=fit(dev)
    res={"validation_n":len(dev),"log_prior":{m:p.tolist() for m,p in prior.items()}}
    for m in (*MODES,"both"):
        preds=[predict(r,prior,m) for r in test]
        costs=[r["four"]["ms"]+r["reverse_options"]["ms"] if m=="both" else r[m]["ms"] for r in test]
        res[m]=metrics(test,preds,costs)
    agreed=[r for r in test if predict(r,prior,"four")==predict(r,prior,"reverse_options")]
    res["agreement"]=dict(answered=len(agreed),total=len(test),correct=sum(predict(r,prior,"four")==r["label"] for r in agreed))
    return res

if __name__=="__main__":
    for path in Path("results").glob("video*-*.jsonl"):
        result=analyze(safe_read(path))
        path.with_suffix(".centered.json").write_text(json.dumps(result,indent=2))
        print(path,[result[m]["correct"] for m in (*MODES,"both")],result["agreement"])
