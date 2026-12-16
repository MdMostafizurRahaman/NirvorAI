"""Paired resolution probe. One validation clip per class chosen by fixed hash order."""
from pathlib import Path
import json
import argparse
from video_benchmark import load_rows,OPTIONS,QUESTION
from video_qa import VideoModel,sample

def main(size):
    rows=load_rows()
    trace=Path(f"results/video{size}-256.jsonl")
    low={r["id"]:r["four"] for r in map(json.loads,trace.read_text().splitlines())}
    cases=[]
    for name in OPTIONS:
        row=next(r for r in rows if r["split"]=="val" and r["label"]==name)
        cases.append(row)
    model=VideoModel(size,edge=512)
    target=Path(f"results/resolution-{size}.json")
    out=[]
    for row in cases:
        result=model.score(*sample(Path("data/ucf")/row["id"],4),QUESTION,OPTIONS)
        small=low[row["id"]]
        if result["frames"]!=small["frames"] or result["tokens"]!=256:
            raise ValueError("Input mismatch")
        out.append(dict(**row,edge256=small,edge512=result))
        print(size,len(out),result["prediction"],result["ms"],flush=True)
        target.write_text(json.dumps(out,indent=2))
    print({key:sum(r[key]["prediction"]==r["label"] for r in out) for key in ("edge256","edge512")})

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("size",type=int,choices=[256,500])
    main(p.parse_args().size)
