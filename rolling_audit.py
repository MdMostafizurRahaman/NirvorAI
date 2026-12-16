"""Evaluate demo margin filtering on final predictions, without camera I/O."""
from pathlib import Path
import json
from collections import Counter
from statistics import median
from video_benchmark import load_rows,OPTIONS

def audit():
    labels={r["id"]:r["label"] for r in load_rows() if r["split"]=="test"}
    traces=json.loads(Path("results/rolling-trace.json").read_text())
    if set(labels)!=set(traces):
        raise ValueError("Mismatched test IDs")
    confusion={name:Counter() for name in OPTIONS}
    answered=correct=correct_raw=0
    wrong=[]
    for key,truth in labels.items():
        seq=traces[key]
        if not seq or any(a["at"]>=b["at"] for a,b in zip(seq,seq[1:])):
            raise ValueError("Noncausal or empty trace")
        if any(not 1<=r["n"]<=4 for r in seq):
            raise ValueError("Unbounded features")
        last=seq[-1]
        out=last["prediction"]
        confusion[truth][out]+=1
        correct_raw+=int(out==truth)
        if last["margin"]>=.02:
            answered+=1
            correct+=int(out==truth)
            if out!=truth:
                wrong.append(dict(clip=key,truth=truth,guess=out,margin=last["margin"]))
    result=dict(n=len(labels),raw_correct=correct_raw,answered=answered,
                abstained=len(labels)-answered,correct=correct,wrong=len(wrong),
                coverage=answered/len(labels),selective_accuracy=correct/answered if answered else None,
                wrong_answers=wrong,raw_confusion=confusion)
    if correct_raw!=json.loads(Path("results/rolling.json").read_text())["correct_last"]:
        raise ValueError("Inconsistent summary")
    Path("results/rolling-filter.json").write_text(json.dumps(result,indent=2))
    print({k:v for k,v in result.items() if k not in ("raw_confusion","wrong_answers")})
if __name__=="__main__":
    audit()
