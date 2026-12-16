"""Offline, frozen SmolVLM binary VQA pilot. No media are saved."""
import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
import argparse
import json
import time
from pathlib import Path

import psutil
import torch
from PIL import Image, ImageOps
from transformers import AutoProcessor, AutoModelForImageTextToText

class Vision:
    def __init__(self, folder):
        self.proc = AutoProcessor.from_pretrained(folder, local_files_only=True, use_fast=False)
        self.model = AutoModelForImageTextToText.from_pretrained(
            folder, local_files_only=True, dtype=torch.float32, attn_implementation="sdpa").eval()
        self.ids = []
        for label in ("yes", "no"):
            tokens = [self.proc.tokenizer.encode(space + word, add_special_tokens=False)
                      for space in (" ", "") for word in (label.capitalize(), label, label.upper())]
            ids = sorted({t[0] for t in tokens if len(t)==1})
            if not ids:
                raise ValueError("Missing single-token answer")
            self.ids.append(ids)

    @torch.inference_mode()
    def score(self, image, question, mode):
        start = time.perf_counter()
        if mode not in ("low", "high", "default"):
            raise ValueError(mode)
        args = {} if mode=="default" else {"size":{"longest_edge":512 if mode=="low" else 1024}}
        chat = [{"role":"user","content":[{"type":"image"},
                 {"type":"text","text":question+" Answer only Yes or No."}]}]
        prompt = self.proc.apply_chat_template(chat, add_generation_prompt=True, tokenize=False)
        x = self.proc(text=prompt, images=[image], return_tensors="pt", **args)
        count = int((x.input_ids==self.model.config.image_token_id).sum())
        logits = self.model(**x, use_cache=False, logits_to_keep=1).logits[0,-1].float()
        group = torch.stack([logits[i].logsumexp(0) for i in self.ids])
        mass = (group.logsumexp(0)-logits.logsumexp(0)).exp().item()
        return dict(z=(group[0]-group[1]).item(), mass=mass, tokens=count,
                    ms=round(1000*(time.perf_counter()-start),2))

def read_image(path):
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")

def collect(model, manifest, output, default):
    modes = ["low","high"] + (["default"] if default else [])
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    with output.open("x",encoding="utf8") as out:
        for i,r in enumerate(rows):
            if type(r["label"]) is not int or r["label"] not in (0,1):
                raise ValueError("Expected binary label")
            im = read_image(manifest.parent/r["image"])
            if i==0:
                for mode in modes:
                    model.score(im, r["question"], mode)
            row = {k:r[k] for k in ("id","group","split","label")}
            for mode in modes[::1 if i%2==0 else -1]:
                row[mode] = model.score(im, r["question"], mode)
            if row["low"]["tokens"]>=row["high"]["tokens"]:
                raise ValueError("No visual budget increase")
            row["process_peak_mb"] = getattr(psutil.Process().memory_info(),"peak_wset",0)/2**20 or None
            print(json.dumps(row),file=out,flush=True)
            print(i+1, row, flush=True)

if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--model",default="models/smol256")
    p.add_argument("--default",action="store_true")
    a = p.parse_args()
    collect(Vision(a.model), a.manifest, a.output, a.default)

