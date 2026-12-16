"""Offline MobileCLIP image/text matching. No temporal ordering or free-form QA."""
import json
from pathlib import Path
import time

import numpy as np
import onnxruntime as ort
from PIL import Image
from tokenizers import Tokenizer

ROOT=Path(__file__).parent/"models"/"mobileclip"

def unit(x):
    norms=np.linalg.norm(x,axis=-1,keepdims=True)
    if not np.isfinite(norms).all() or (norms<1e-8).any():
        raise ValueError("Invalid embedding")
    return x/norms

def prepare_rgb(frame):
    if frame.dtype!=np.uint8 or frame.ndim!=3 or frame.shape[2]!=3:
        raise ValueError("Expected RGB uint8")
    h,w=frame.shape[:2]
    a,b=256*w//min(w,h),256*h//min(w,h)
    x,y=(a-256)//2,(b-256)//2
    im=Image.fromarray(frame).resize((a,b),Image.Resampling.BILINEAR).crop((x,y,x+256,y+256))
    return np.ascontiguousarray(np.asarray(im).transpose(2,0,1)[None],dtype=np.float32)/255

class Matcher:
    def __init__(self,labels,threads=2):
        if len(labels)<2 or len(set(labels))!=len(labels) or any(not x.strip() for x in labels):
            raise ValueError("Need at least two distinct labels")
        self.labels=list(labels)
        cfg=ort.SessionOptions()
        cfg.intra_op_num_threads=threads
        cfg.add_session_config_entry("session.intra_op.allow_spinning","0")
        def session(name):
            return ort.InferenceSession(str(ROOT/name),cfg,providers=["CPUExecutionProvider"])
        self.vision=session("vision_model.onnx")
        text=session("text_model.onnx")
        tok=Tokenizer.from_file(str(ROOT/"tokenizer.json"))
        prompts=[f"a video of {label}" for label in labels]
        if any(len(tok.encode(p).ids)>77 for p in prompts):
            raise ValueError("Description too long")
        tok.enable_padding(length=77,pad_id=0)
        enc=tok.encode_batch(prompts)
        tensors={"input_ids":np.array([e.ids for e in enc],np.int64),
                 "attention_mask":np.array([e.attention_mask for e in enc],np.int64)}
        inputs={x.name:tensors[x.name] for x in text.get_inputs()}
        self.text=unit(text.run(["text_embeds"],inputs)[0])

    def encode(self,frame):
        return unit(self.vision.run(["image_embeds"],{"pixel_values":prepare_rgb(frame)})[0][0])

    def rank(self,features):
        sims=self.text@unit(np.mean(features,axis=0))
        order=np.argsort(-sims)
        i,j=order[:2]
        return dict(prediction=self.labels[i],second=self.labels[j],cosine=float(sims[i]),
                    margin=float(sims[i]-sims[j]),similarities=sims.tolist())

    def adaptive(self,frames,threshold):
        if len(frames)!=4:
            raise ValueError("Four frames required")
        start=time.perf_counter()
        last=self.encode(frames[-1])
        result=self.rank([last])
        retry=result["margin"]<threshold
        if retry:
            result=self.rank([self.encode(x) for x in frames[:-1]]+[last])
        return dict(**result,retry=retry,ms=1000*(time.perf_counter()-start))
