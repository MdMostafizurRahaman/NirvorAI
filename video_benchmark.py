"""Fixed protocol v1. Test labels are used by the report, never inside the prompt."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

import psutil

from prepare_video import LABELS
from video_qa import VideoModel, sample,select_indices

QUESTION="Which activity is shown in this video? Choose the best match."
OPTIONS=list(LABELS.values())
MODES=("one","two","four","reverse_options")
PROTOCOL="ucf-actions-v1"

def load_rows():
    rows=json.loads(Path("data/ucf.json").read_text())
    rows=[r for r in rows if r["split"] in ("val","test")]
    groups={}
    for r in rows:
        if r["split"]!=groups.setdefault(r["group"],r["split"]):
            raise ValueError("Validation/test group overlap")
    if len({r["id"] for r in rows})!=105:
        raise ValueError("Missing videos")
    return sorted(rows,key=lambda r:(r["split"]!="val",hashlib.sha256(r["id"].encode()).hexdigest()))

def mode_input(video,mode):
    frames,idx,fps=video
    n={"one":1,"two":2,"four":4,"reverse_options":4}[mode]
    keep=select_indices(len(frames),n)
    return frames[keep],[idx[i] for i in keep],fps

def run(size,edge):
    rows=load_rows()
    dest=Path(f"results/video{size}-{edge}.jsonl")
    dest.parent.mkdir(exist_ok=True)
    start=perf_counter()
    model=VideoModel(size,edge)
    load_ms=1000*(perf_counter()-start)
    print("Loaded",size,edge,load_ms,flush=True)
    done=set()
    if dest.exists():
        for line in dest.read_text().splitlines():
            item=json.loads(line)
            if item["revision"]!=model.revision or item["protocol"]!=PROTOCOL or item["edge"]!=edge:
                raise ValueError("Output from a different experiment")
            done.add(item["id"])
    warm=sample(Path("data/ucf")/rows[0]["id"],4)
    for mode in MODES[:3]:
        r=model.score(*mode_input(warm,mode),QUESTION,OPTIONS)
        print("Warmup",mode,r["tokens"],r["ms"],flush=True)
    with dest.open("a",encoding="utf8") as out:
        for i,row in enumerate(rows):
            if row["id"] in done:
                continue
            before=perf_counter()
            video=sample(Path("data/ucf")/row["id"],4)
            rec=dict(id=row["id"],protocol=PROTOCOL,revision=model.revision,edge=edge,
                     decode_ms=round(1000*(perf_counter()-before),3),load_ms=round(load_ms,3))
            for mode in MODES[i%4:]+MODES[:i%4]:
                opts=OPTIONS[::-1] if mode=="reverse_options" else OPTIONS
                rec[mode]=model.score(*mode_input(video,mode),QUESTION,opts)
            rec["peak_mib"]=getattr(psutil.Process().memory_info(),"peak_wset",0)/2**20 or None
            print(json.dumps(rec),file=out,flush=True)
            print(size,i+1,round(perf_counter()-start,1),[rec[m]["ms"] for m in MODES],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("size",type=int,choices=(256,500))
    p.add_argument("--edge",type=int,choices=(256,512),default=256)
    args=p.parse_args()
    run(args.size,args.edge)
