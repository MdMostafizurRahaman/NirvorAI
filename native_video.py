"""Exploratory full-resolution 500M run after resolution sensitivity on validation."""
from pathlib import Path
import json
from video_qa import VideoModel,sample
from video_benchmark import load_rows,OPTIONS,QUESTION
from video_report import metrics,grouped_ci

def main():
    labels=load_rows()
    test=[r for r in labels if r["split"]=="test"]
    target=Path("results/native500.jsonl")
    low={r["id"]:r["four"] for r in map(json.loads,Path("results/video500-256.jsonl").read_text().splitlines())}
    net=VideoModel(500,edge=512)
    done={r["id"]:r for r in map(json.loads,target.read_text().splitlines())} if target.exists() else {}
    net.score(*sample(Path("data/ucf")/labels[0]["id"],4),QUESTION,OPTIONS)
    with target.open("a") as out:
        for i,row in enumerate(test):
            idx=row["id"]
            if idx in done:
                continue
            rec=net.score(*sample(Path("data/ucf")/idx,4),QUESTION,OPTIONS)
            if rec["frames"]!=low[idx]["frames"] or rec["tokens"]!=256:
                raise ValueError(idx)
            done[idx]=dict(**rec,id=idx,revision=net.revision)
            print(json.dumps(done[idx]),file=out,flush=True)
            print(i+1,rec["ms"],flush=True)
    if set(done)!={r["id"] for r in test} or any(r["revision"]!=net.revision for r in done.values()):
        raise ValueError("Trace mismatch")
    preds=[done[r["id"]]["prediction"] for r in test]
    times=[done[r["id"]]["ms"] for r in test]
    result=metrics(test,preds,times)
    delta=[int(p==r["label"])-int(low[r["id"]]["prediction"]==r["label"]) for p,r in zip(preds,test)]
    result.update(fixes=delta.count(1),regressions=delta.count(-1),paired_delta_ci=grouped_ci(test,delta))
    Path("results/native500.json").write_text(json.dumps(result,indent=2))
    print(result["correct"],result["p50_ms"],result["p95_ms"])

if __name__=="__main__":
    main()
