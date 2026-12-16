"""COCO128 diagnostic. Single operating point, not COCO mAP."""
import json
import time
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
from fast import Detector,NAMES

def iou(a,b):
    l,t,r,d=a
    x,y,u,v=b
    inter=max(0,min(r,u)-max(l,x))*max(0,min(d,v)-max(t,y))
    union=(r-l)*(d-t)+(u-x)*(v-y)-inter
    return inter/union if union else 0.

def match(gt,det):
    remaining=gt.copy()
    hits=Counter()
    extra=Counter()
    for p in sorted(det,key=lambda d:-d["score"]):
        name=p["label"]
        overlaps=[(iou(box,p["xyxy"]),i) for i,(lbl,box) in enumerate(remaining) if lbl==name]
        if overlaps and max(overlaps)[0]>=.5:
            remaining.pop(max(overlaps)[1])
            hits[name]+=1
        else:
            extra[name]+=1
    return hits,extra,Counter(k for k,_ in remaining)

def summary(tp,fp,fn):
    return dict(tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn) if tp+fn else None,
                f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)

def run():
    net=Detector()
    times=[]
    totals=[Counter() for _ in range(3)]
    errors={}
    with ZipFile("data/coco128.zip") as z:
        names=sorted(n for n in z.namelist() if n.startswith("coco128/images/train2017/") and n.endswith(".jpg"))
        if len(names)!=128:
            raise ValueError("Need exactly 128 images")
        for img in names:
            im=cv2.imdecode(np.frombuffer(z.read(img),np.uint8),cv2.IMREAD_COLOR)
            h,w=im.shape[:2]
            lab=img.replace("/images/","/labels/").replace(".jpg",".txt")
            gt=[]
            for line in z.read(lab).decode().splitlines() if lab in z.namelist() else []:
                k,x,y,b,d=map(float,line.split())
                gt.append((NAMES[int(k)],((x-b/2)*w,(y-d/2)*h,(x+b/2)*w,(y+d/2)*h)))
            start=time.perf_counter()
            det=net.detect(im)
            times.append((time.perf_counter()-start)*1000)
            counts=match(gt,det)
            for total,c in zip(totals,counts):
                total.update(c)
            errors[Path(img).stem]=dict(matches=counts[0],extra=counts[1],missed=counts[2])
    return dict(images=len(times),threshold=net.threshold,iou=.5,overall=summary(*(sum(t.values()) for t in totals)),
                p50_ms=float(np.median(times)),p95_ms=float(np.percentile(times,95)),
                per_class={k:summary(*(t[k] for t in totals)) for k in NAMES},details=errors)

if __name__=="__main__":
    r=run()
    Path("detector-audit.json").write_text(json.dumps(r,indent=2))
    print({k:v for k,v in r.items() if k not in ("per_class","details")})
