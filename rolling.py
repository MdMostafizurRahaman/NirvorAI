"""Causal visual phrase matching. Rolling frame features, no generated captions."""
import argparse
from collections import deque
import json
from pathlib import Path
from time import perf_counter,sleep
import cv2
import numpy as np
from mobile_match import Matcher
from prepare_video import LABELS

BN=dict(zip(LABELS.values(),["চোখে মেকআপ","লিপস্টিক লাগানো","তীরন্দাজি","শিশুর হামাগুড়ি",
    "ব্যালান্স বিমে জিমন্যাস্টিকস","বাদ্যদলের কুচকাওয়াজ","বেসবল ছোড়া","বাস্কেটবল খেলা",
    "বাস্কেটবল ডাঙ্ক","বেঞ্চ প্রেস"],strict=True))

class Rolling:
    def __init__(self,model):
        self.model=model
        self.previous=None
        self.features=deque(maxlen=4)

    def step(self,bgr,stamp):
        start=perf_counter()
        thumb=cv2.resize(bgr,(32,24),interpolation=cv2.INTER_AREA)
        if self.previous is not None:
            prev,old=self.previous
            if stamp<=prev:
                raise ValueError("Frame timestamps must increase")
            if stamp-prev>.75 or cv2.absdiff(thumb,old).mean()>55:
                self.features.clear()
        self.previous=stamp,thumb
        self.features.append(self.model.encode(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)))
        rank=self.model.rank(list(self.features))
        return dict(prediction=rank["prediction"],cosine=rank["cosine"],margin=rank["margin"],
                    n=len(self.features),at=stamp,ms=1000*(perf_counter()-start))

def replay(net,source,realtime=False,show=False):
    if isinstance(source,int) and source<0:
        raise ValueError("Invalid camera")
    if not isinstance(source,int) and not Path(source).is_file():
        raise FileNotFoundError(source)
    camera=isinstance(source,int)
    cap=cv2.VideoCapture(source if camera else str(source))
    hist=Rolling(net)
    count=0
    next_sample=0.
    results=deque(maxlen=10000)
    try:
        if not cap.isOpened():
            raise ValueError("Could not open source")
        fps=cap.get(cv2.CAP_PROP_FPS)
        if not camera and (not np.isfinite(fps) or fps<=0):
            raise ValueError("Need constant-FPS video")
        if camera:
            cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
        start=perf_counter()
        while True:
            ok,frame=cap.read()
            if not ok:
                break
            t=perf_counter()-start if camera else count/fps
            count+=1
            if realtime and not camera:
                sleep(max(0,start+t-perf_counter()))
            if t+1e-9<next_sample:
                continue
            next_sample=(int((t+1e-9)*4)+1)/4
            item=hist.step(frame,t)
            item["age_ms"]=(perf_counter()-start-t)*1000 if realtime or camera else None
            results.append(item)
            if show:
                label=item["prediction"]
                text=BN.get(label,label)
                if item["age_ms"] is not None and item["age_ms"]>250:
                    text="ফল পুরোনো"
                elif item["margin"]<.02:
                    text="নিশ্চিত নই"
                print(f"{t:6.2f}s | {item['ms']:6.1f} ms | {text}",flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
    if not results:
        raise ValueError("No decoded frames")
    return list(results)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    src=p.add_mutually_exclusive_group()
    src.add_argument("--camera",type=int)
    src.add_argument("--video",type=Path)
    p.add_argument("--labels",nargs="+")
    a=p.parse_args()
    path=a.camera if a.camera is not None else a.video or Path("data/ucf/v_BandMarching_g21_c06.avi")
    labels=a.labels or list(BN)
    print("Closest option only | তালিকার বাইরে কিছু হলে ভুল হতে পারে।",flush=True)
    print(" / ".join(labels),flush=True)
    outputs=replay(Matcher(labels),path,True,True)
    print("Updates",len(outputs),"p95 ms",round(float(np.percentile([r["ms"] for r in outputs],95)),2))
