"""Run a fresh bounded feature history for every independent test clip."""
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from rolling import replay
from mobile_match import Matcher
from video_benchmark import load_rows,OPTIONS
from video_report import grouped_ci

def run():
    net=Matcher(OPTIONS)
    rows=[r for r in load_rows() if r["split"]=="test"]
    out={}
    for r in rows:
        seq=replay(net,Path("data/ucf")/r["id"])
        out[r["id"]]=seq
    hits=[int(out[r["id"]][-1]["prediction"]==r["label"]) for r in rows]
    alltimes=[x["ms"] for seq in out.values() for x in seq]
    summary=dict(clips=len(rows),updates=len(alltimes),correct_last=sum(hits),
                 accuracy_last=float(np.mean(hits)),ci95=grouped_ci(rows,hits),
                 p50_update_ms=float(np.median(alltimes)),p95_update_ms=float(np.percentile(alltimes,95)),
                 below_250_ms=sum(x<=250 for x in alltimes))
    Path("results/rolling-trace.json").write_text(json.dumps(out))
    Path("results/rolling.json").write_text(json.dumps(summary,indent=2))
    print(summary,flush=True)

if __name__=="__main__":
    run()
