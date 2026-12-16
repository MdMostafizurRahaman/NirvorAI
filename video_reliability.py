"""Additional diagnostics for the action benchmark. Ignore labels until scoring."""
import json
from pathlib import Path
import numpy as np
from video_report import safe_read
from video_benchmark import OPTIONS

def reliability(rows,mode):
    p=np.array([r[mode]["probabilities"] for r in rows],dtype=float)
    if mode=="reverse_options":
        p=p[:,::-1]
    y=np.array([OPTIONS.index(r["label"]) for r in rows])
    hit=p.argmax(1)==y
    score=p.max(1)
    buckets=np.minimum((score*10).astype(int),9)
    ece=sum(abs(float(np.sum((score-hit)[buckets==k]))) for k in range(10))/len(y)
    target=np.eye(len(OPTIONS))[y]
    return dict(ece10=ece,multiclass_brier=float(((p-target)**2).sum(1).mean()),
                nll=float(-np.log(np.maximum(p[np.arange(len(y)),y],1e-10)).mean()))

def stability(rows):
    out={}
    for minimum in [0,.5,.8,.9]:
        selected=[r for r in rows if r["four"]["prediction"]==r["reverse_options"]["prediction"]
                  and all(r[m]["score"]>=minimum and r[m]["option_mass"]>=.5 for m in ("four","reverse_options"))]
        correct=sum(r["four"]["prediction"]==r["label"] for r in selected)
        out[str(minimum)]={"answered":len(selected),"correct":correct,
            "wrong":len(selected)-correct,"abstained":len(rows)-len(selected),
            "coverage":len(selected)/len(rows),"selective_accuracy":correct/len(selected) if selected else None}
    return out

def compare(rows):
    first=[r["one"]["prediction"]==r["label"] for r in rows]
    both=[r["four"]["prediction"]==r["label"] for r in rows]
    return {"expected_correct_random_retry_at_rate":{str(f):float(np.mean(first)*(1-f)+np.mean(both)*f)
                 for f in [0,.10,.25,.5,1.]},
            "oracle_best_of_one_and_four":sum(a or b for a,b in zip(first,both))/len(rows)}

def diagnostics(rows):
    data=[r for r in rows if r["split"]=="test"]
    return {"reliability":{m:reliability(data,m) for m in ("one","two","four","reverse_options")},
            "stability":stability(data),"comparison":compare(data)}

if __name__=="__main__":
    for path in Path("results").glob("video*-*.jsonl"):
        result=diagnostics(safe_read(path))
        path.with_suffix(".reliability.json").write_text(json.dumps(result,indent=2))
        print(path,result["stability"]["0.8"])
