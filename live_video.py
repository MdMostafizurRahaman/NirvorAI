"""Concurrent offline stream demo. No saved frames, no voice or sensor driver."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time
import cv2
import numpy as np

from fast import Detector,describe
from video_qa import VideoModel,select_indices,mc_prompt

class History:
    def __init__(self):
        self.frames=deque(maxlen=12)
        self.generation=0
        self.prev=None

    def push(self,frame,stamp):
        thumb=cv2.resize(frame,(32,24),interpolation=cv2.INTER_AREA)
        if self.prev is not None:
            if stamp<self.prev[0]:
                raise ValueError("Non-monotonic clock")
            if stamp-self.prev[0]>.75 or cv2.absdiff(thumb,self.prev[1]).mean()>55:
                self.generation+=1
                self.frames.clear()
        self.prev=(stamp,thumb)
        if not self.frames or stamp-self.frames[-1][0]>=.24:
            im=cv2.resize(frame,(384,288),interpolation=cv2.INTER_AREA)
            self.frames.append((stamp,cv2.cvtColor(im,cv2.COLOR_BGR2RGB)))

    def snapshot(self):
        if len(self.frames)<4:
            return None
        keep=[self.frames[i] for i in select_indices(len(self.frames),4)]
        first=keep[0][0]
        idx=[round((s-first)*1000) for s,_ in keep]
        return self.generation,keep[-1][0],np.stack([im for _,im in keep]),idx

def verdict(result,age_ms,limit,changed):
    if changed:
        return "scene_changed"
    if age_ms>limit:
        return "late"
    if result["score"]<.80 or result["option_mass"]<.50:
        return "uncertain"
    return "candidate"

def stream(cap,model,det,question,choices,deadline_ms,source_fps=None,quiet=False):
    memory=History()
    future=None
    metrics=dict(frames=0,submitted=0,late=0,scene_changed=0,uncertain=0,candidate=0)
    times=deque(maxlen=10000)
    previous_stamp=None
    last_output=-1
    base=time.monotonic()
    def collect():
        prediction=future.result()
        age_ms=(time.monotonic()-stamp)*1000
        status=verdict(prediction,age_ms,deadline_ms,generation!=memory.generation)
        metrics[status]+=1
        if not quiet:
            print("VLM",round(age_ms),"ms",status,
                  prediction["prediction"] if status=="candidate" else "নিশ্চিত নই",flush=True)
    with ThreadPoolExecutor(max_workers=1) as worker:
        try:
            while True:
                ok,frame=cap.read()
                if not ok:
                    if not metrics["frames"]:
                        raise ValueError("No readable frame")
                    break
                if source_fps is not None:
                    due=base+metrics["frames"]/source_fps
                    time.sleep(max(0,due-time.monotonic()))
                else:
                    due=time.monotonic()
                metrics["frames"]+=1
                start=time.monotonic()
                memory.push(frame,due)
                msg=describe(det.detect(frame))
                times.append(1000*(time.monotonic()-start))
                if not quiet and start-last_output>.5:
                    print("Detection",msg,flush=True)
                    last_output=start
                if future is not None and future.done():
                    collect()
                    future=None
                if future is None and len(memory.frames)>=4 and memory.frames[-1][0]!=previous_stamp:
                    generation,stamp,frames,idx=memory.snapshot()
                    if (time.monotonic()-stamp)*1000<=deadline_ms:
                        # Use millisecond frame indices with a matching synthetic timebase.
                        future=worker.submit(model.score,frames,idx,1000.,question,choices)
                        previous_stamp=stamp
                        metrics["submitted"]+=1
        except KeyboardInterrupt:
            return {"interrupted":True,"frames":metrics["frames"]}
        if future is not None:
            collect()
    metrics.update(elapsed_s=round(time.monotonic()-base,3),
                   foreground_p95_ms=round(float(np.percentile(times,95)),2))
    return metrics

if __name__=="__main__":
    p=argparse.ArgumentParser()
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--video",type=Path)
    source.add_argument("--camera",type=int)
    p.add_argument("--question",required=True)
    p.add_argument("--choices",nargs="+",default=["yes","no"])
    p.add_argument("--model",type=int,default=256,choices=[256,500])
    p.add_argument("--deadline-ms",type=int,default=1000)
    p.add_argument("--quiet",action="store_true")
    a=p.parse_args()
    mc_prompt(a.question,a.choices)
    if a.deadline_ms<1 or (a.video and not a.video.is_file()):
        p.error("Bad deadline or file")
    model=VideoModel(a.model,threads=2)
    net=Detector(threads=2)
    cap=cv2.VideoCapture(str(a.video) if a.video else a.camera)
    try:
        if not cap.isOpened():
            raise ValueError("Cannot open input")
        fps=cap.get(cv2.CAP_PROP_FPS) if a.video else None
        if fps is not None and (not np.isfinite(fps) or fps<=0):
            raise ValueError("Invalid FPS")
        print(json.dumps(stream(cap,model,net,a.question,a.choices,a.deadline_ms,fps,a.quiet)))
    finally:
        cap.release()

