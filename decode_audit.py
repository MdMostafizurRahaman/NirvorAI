"""Decode audit and frame-prefix invariants, separate from learned-model accuracy."""
import json
from pathlib import Path
import cv2
import numpy as np

from video_qa import sample
from video_benchmark import mode_input

def audit():
    rows=json.loads(Path("data/ucf.json").read_text())
    stats=dict(videos=0,total_decoded=0,selected_checks=0,cutoff_checks=0,mode_checks=0,metadata_mismatches=0)
    for row in rows:
        path=Path("data/ucf")/row["id"]
        cap=cv2.VideoCapture(str(path))
        try:
            advertised=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            all_frames=[]
            while True:
                ok,frame=cap.read()
                if not ok:
                    break
                all_frames.append(frame)
        finally:
            cap.release()
        stats["videos"]+=1
        stats["metadata_mismatches"]+=int(advertised!=len(all_frames))
        stats["total_decoded"]+=len(all_frames)
        video=sample(path,4)
        frames,idx,fps=video
        if len(all_frames)!=idx[-1]+1:
            raise ValueError(path)
        for n,name in [(1,"one"),(2,"two"),(4,"four")]:
            sub,ids,_=mode_input(video,name)
            if len(ids)!=n or ids[-1]!=len(all_frames)-1 or sorted(set(ids))!=ids:
                raise ValueError(path)
            stats["mode_checks"]+=1
            for f,i in zip(sub,ids):
                if not np.array_equal(f,all_frames[i][:,:,::-1]):
                    raise ValueError("Wrong frame "+str(path))
                stats["selected_checks"]+=1
        cutoff=(len(all_frames)//2+.25)/fps
        sub,ids,_=sample(path,4,cutoff)
        if ids[-1]!=len(all_frames)//2 or any(i/fps>cutoff for i in ids):
            raise ValueError("Future frame "+str(path))
        for f,i in zip(sub,ids):
            if not np.array_equal(f,all_frames[i][:,:,::-1]):
                raise ValueError("Wrong prefix frame "+str(path))
            stats["cutoff_checks"]+=1
    return stats

if __name__=="__main__":
    stats=audit()
    print(stats)
    Path("decode-audit.json").write_text(json.dumps(stats,indent=2))
