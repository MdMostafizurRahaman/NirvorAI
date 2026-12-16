"""Stress test closed-set matching when none of the ten actions should be chosen."""
import json
from pathlib import Path
from zipfile import ZipFile
import cv2
import numpy as np
from rolling import Rolling,BN
from mobile_match import Matcher

def controls():
    rng=np.random.default_rng(2412)
    for value in [0,1,5,20,40,64,80,100,128,144,170,200,220,240,254,255]:
        yield "solid",np.full((240,320,3),value,np.uint8)
    for i in range(24):
        yield "noise",rng.integers(0,256,(240,320,3),dtype=np.uint8)
        x=np.tile(np.linspace(0,255,320,dtype=np.uint8),(240,1))
        yield "gradient",cv2.merge([x,np.roll(x,i*8,1),255-x])
    with ZipFile("data/coco128.zip") as z:
        for img in sorted(z.namelist()):
            if not img.startswith("coco128/images/train2017/") or not img.endswith(".jpg"):
                continue
            lab=img.replace("/images/","/labels/").replace(".jpg",".txt")
            if lab not in z.namelist():
                continue
            lines=z.read(lab).decode().splitlines()
            if lines and not any(int(line.split()[0])==0 for line in lines):
                yield "no_person_annotation_proxy",cv2.imdecode(np.frombuffer(z.read(img),np.uint8),cv2.IMREAD_COLOR)

def run():
    model=Matcher(list(BN))
    records={}
    for source,frame in controls():
        pred=Rolling(model).step(frame,0)
        records.setdefault(source,[]).append(dict(**pred,margin_pass=pred["margin"]>=.02))
    summary={k:dict(n=len(v),margin_pass=sum(r["margin_pass"] for r in v)) for k,v in records.items()}
    print(summary)
    Path("results/unknown.json").write_text(json.dumps(dict(summary=summary,records=records),indent=2))

if __name__=="__main__":
    run()
