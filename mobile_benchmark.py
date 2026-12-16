"""Compare fixed pooling vs a simple margin-based retry at the same label vocabulary."""
import json
from pathlib import Path
from time import perf_counter
import numpy as np

from mobile_match import Matcher,ROOT
from video_benchmark import OPTIONS,load_rows,mode_input
from video_qa import sample
from video_report import metrics,grouped_ci

def choose(dev):
    if not dev or any(r["split"]!="val" for r in dev):
        raise ValueError("Expected validation records only")
    def objective(cut):
        flags=[r["one"]["margin"]<cut for r in dev]
        if sum(flags)>.5*len(flags):
            return (-1,0)
        return sum(r["four" if f else "one"]["prediction"]==r["label"] for f,r in zip(flags,dev)),-sum(flags)
    return max([i/1000 for i in range(0,101,5)],key=objective)

def run():
    start=perf_counter()
    net=Matcher(OPTIONS)
    setup_ms=(perf_counter()-start)*1000
    rows=load_rows()
    dev=[]
    test=[]
    first=sample(Path("data/ucf")/rows[0]["id"],4)
    net.adaptive(first[0],1.)
    cut=None
    for row in rows:
        start=perf_counter()
        video=sample(Path("data/ucf")/row["id"],4)
        row["decode_ms"]=(perf_counter()-start)*1000
        for m in ("one","two","four"):
            frames,ids,_=mode_input(video,m)
            start=perf_counter()
            result=net.rank([net.encode(frame) for frame in frames])
            row[m]=dict(**result,ms=(perf_counter()-start)*1000,frames=ids)
        if row["split"]=="val":
            dev.append(row)
            continue
        if cut is None:
            cut=choose(dev)
        row["adaptive"]=net.adaptive(video[0],cut)
        if row["adaptive"]["prediction"]!=row["four" if row["adaptive"]["retry"] else "one"]["prediction"]:
            raise RuntimeError("Adaptive and fixed passes disagree")
        test.append(row)
    if len(test)!=75 or len(dev)!=30:
        raise ValueError("Incomplete evaluation")
    result=dict(revision=(ROOT/"REVISION").read_text(),setup_ms=setup_ms,cutoff=cut,
                dev_n=len(dev),retries=sum(x["adaptive"]["retry"] for x in test))
    for m in ("one","two","four","adaptive"):
        result[m]=metrics(test,[r[m]["prediction"] for r in test],[r[m]["ms"] for r in test])
        result[m]["within_33ms"]=sum(r[m]["ms"]<=33.33 for r in test)
        print(m,result[m]["correct"],result[m]["p50_ms"],result[m]["p95_ms"],flush=True)
    delta=[int(r["adaptive"]["prediction"]==r["label"])-int(r["one"]["prediction"]==r["label"]) for r in test]
    result["adaptive_vs_one"]=dict(fixes=delta.count(1),regressions=delta.count(-1),ci95=grouped_ci(test,delta))
    result["same_count_random_expected_accuracy"]=result["one"]["accuracy"]+(result["four"]["accuracy"]-result["one"]["accuracy"])*result["retries"]/len(test)
    print(cut,result["retries"],result["adaptive_vs_one"])
    Path("results").mkdir(exist_ok=True)
    Path("results/mobileclip.json").write_text(json.dumps(result,indent=2))
    Path("results/mobileclip-trace.json").write_text(json.dumps(rows,indent=2))

if __name__=="__main__":
    run()
