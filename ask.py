"""Single-image offline demo. Thresholds without a report are illustrative."""
import argparse
import json
from pathlib import Path
from evaluate import confidence, retry

def answer(model, image, question, policy, floor, allow=True):
    first = model.score(image,question,"low")
    again = allow and retry(first,policy)
    mode = "high" if again else "low"
    final = model.score(image,question,mode) if again else first
    c = confidence(final,policy["temp"][mode])
    uncertain = c<floor or final["mass"]<.5
    return dict(answer="নিশ্চিত নই। অন্যভাবে ছবি তুলুন।" if uncertain else
                ("হ্যাঁ" if final["z"]>=0 else "না"), score=c, mass=final["mass"],
                refined=again, tokens=first["tokens"]+(final["tokens"] if again else 0),
                ms=first["ms"]+(final["ms"] if again else 0))

if __name__=="__main__":
    from vision import Vision, read_image
    p = argparse.ArgumentParser()
    p.add_argument("image")
    p.add_argument("question")
    p.add_argument("--model",default="models/smol256")
    p.add_argument("--report",type=Path)
    p.add_argument("--rule",choices=["gain","confidence"],default="confidence")
    p.add_argument("--floor",type=float,default=.85)
    p.add_argument("--low-only",action="store_true")
    a = p.parse_args()
    if not .5<=a.floor<=1:
        p.error("floor must be in [.5,1]")
    if a.report:
        policy = json.loads(a.report.read_text(encoding="utf-8-sig"))[a.rule]["policy"]
    else:
        policy = dict(rule="confidence",cut=.9,temp={"low":1,"high":1})
        print("Uncalibrated research demo")
    print(json.dumps(answer(Vision(a.model),read_image(a.image),a.question,policy,a.floor,
                            not a.low_only),ensure_ascii=False))
