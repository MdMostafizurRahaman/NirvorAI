"""Offline SmolVLM2 video inference. Sampling uses only a constant-FPS prefix."""
import argparse
import json
import math
import os
from pathlib import Path
from time import perf_counter

os.environ["HF_HUB_OFFLINE"]="1"
os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
import cv2
import numpy as np

def select_indices(total, n):
    if not 1<=n<=total:
        raise ValueError("Not enough frames in the available prefix")
    if n==1:
        return [total-1]
    return [round(i*(total-1)/(n-1)) for i in range(n)]

def sample(path, n, until=None):
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    cap=cv2.VideoCapture(str(path))
    try:
        fps=cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not math.isfinite(fps) or fps<=0:
            raise ValueError("Need a readable constant-FPS video")
        limit=math.inf
        if until is not None:
            if not math.isfinite(until) or until<0:
                raise ValueError("Invalid cutoff time")
            limit=math.floor(until*fps)+1
        # Container frame counts can exceed the number of decodable frames.
        # Count the accessible prefix, then reopen to avoid imprecise seeks.
        total=0
        while total<limit and cap.grab():
            total+=1
        cap.release()
        cap=cv2.VideoCapture(str(path))
        ids=select_indices(total,n)
        frames=[]
        for i in range(total):
            if not cap.grab():
                raise ValueError(f"Frame {i} unavailable")
            if i==ids[len(frames)]:
                ok,im=cap.retrieve()
                if not ok:
                    raise ValueError("Decode failed")
                frames.append(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
        return np.stack(frames),ids,fps
    finally:
        cap.release()

def mc_prompt(question,choices):
    if not question.strip() or not 2<=len(choices)<=10 or len(set(choices))!=len(choices):
        raise ValueError("Need a question and 2 to 10 distinct choices")
    if any(not x.strip() or "<" in x for x in [question,*choices]):
        raise ValueError("Empty text or reserved prompt token")
    letters="ABCDEFGHIJ"[:len(choices)]
    options="\n".join(f"{letter}. {name}" for letter,name in zip(letters,choices))
    return f"{question}\n{options}\nAnswer with only the letter of the correct option.",letters

class VideoModel:
    def __init__(self,size,edge=256,threads=4,load=True):
        import torch
        from transformers import AutoProcessor,AutoModelForImageTextToText
        if size not in (256,500) or edge not in (256,512):
            raise ValueError("Unsupported model or resolution")
        torch.set_num_threads(threads)
        folder=Path(__file__).parent/"models"/f"video{size}"
        self.revision=(folder/"REVISION").read_text().strip()
        self.proc=AutoProcessor.from_pretrained(folder,local_files_only=True)
        self.edge=edge
        self.proc.video_processor.max_image_size={"longest_edge":edge}
        self.proc.video_processor.size={"longest_edge":edge}
        self.proc.image_seq_len=(edge//64)**2
        if load:
            self.model=AutoModelForImageTextToText.from_pretrained(
                folder,local_files_only=True,dtype=torch.float32,attn_implementation="sdpa").eval()

    def inputs(self,frames,idx,fps,prompt):
        from transformers.video_utils import VideoMetadata
        if len(idx)!=len(frames) or not idx or idx!=sorted(set(idx)) or min(idx)<0 or fps<=0:
            raise ValueError("Invalid video metadata")
        meta=VideoMetadata(total_num_frames=idx[-1]+1,fps=fps,duration=(idx[-1]+1)/fps,frames_indices=idx)
        chat=[{"role":"user","content":[{"type":"video"},{"type":"text","text":prompt}]}]
        text=self.proc.apply_chat_template(chat,add_generation_prompt=True,tokenize=False)
        x=self.proc(text=[text],videos=[[frames]],video_metadata=[[meta]],
                    do_sample_frames=False,return_tensors="pt")
        tokens=int((x.input_ids==self.proc.tokenizer.convert_tokens_to_ids("<image>")).sum())
        if tokens!=len(idx)*self.proc.image_seq_len or tuple(x.pixel_values.shape)!=(1,len(idx),3,self.edge,self.edge):
            raise RuntimeError(f"Unexpected video encoding {x.pixel_values.shape}, {tokens} tokens")
        return x,tokens

    def groups(self,letters):
        groups=[]
        for char in letters:
            variants=[self.proc.tokenizer.encode(s+char,add_special_tokens=False) for s in (""," ")]
            ids=sorted({v[0] for v in variants if len(v)==1})
            if not ids or any(set(ids)&set(g) for g in groups):
                raise ValueError("Cannot score answer tokens")
            groups.append(ids)
        return groups

    def score(self,frames,idx,fps,question,choices):
        import torch
        start=perf_counter()
        prompt,letters=mc_prompt(question,choices)
        groups=self.groups(letters)
        with torch.inference_mode():
            x,tokens=self.inputs(frames,idx,fps,prompt)
            forward=perf_counter()
            logits=self.model(**x,use_cache=False,logits_to_keep=1).logits[0,-1].float()
            scores=torch.stack([logits[g].logsumexp(0) for g in groups])
            mass=float((scores.logsumexp(0)-logits.logsumexp(0)).exp())
            probs=scores.softmax(0).tolist()
            if not all(math.isfinite(v) for v in [mass,*probs]):
                raise ValueError("Non-finite model output")
            best=int(scores.argmax())
        return dict(prediction=choices[best],score=probs[best],option_mass=mass,
                    probabilities=probs,frames=idx,tokens=tokens,
                    preprocess_ms=round((forward-start)*1000,3),ms=round((perf_counter()-start)*1000,3))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("video",type=Path)
    parser.add_argument("question")
    parser.add_argument("--choices",nargs="+",default=["yes","no"])
    parser.add_argument("--model",type=int,choices=[256,500],default=256)
    parser.add_argument("--edge",type=int,choices=[256,512],default=256)
    parser.add_argument("--frames",type=int,choices=[1,2,4],default=4)
    parser.add_argument("--until",type=float)
    a=parser.parse_args()
    start=perf_counter()
    video=sample(a.video,a.frames,a.until)
    loaded=perf_counter()
    net=VideoModel(a.model,a.edge)
    ready=perf_counter()
    result=net.score(*video,a.question,a.choices)
    result.update(choices=a.choices,decode_ms=round(1000*(loaded-start)),load_ms=round(1000*(ready-loaded)),
                  warning="Forced choice, uncalibrated. No guarantee of correctness.")
    print(json.dumps(result,ensure_ascii=False,indent=2))
