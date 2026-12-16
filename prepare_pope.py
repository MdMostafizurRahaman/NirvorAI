"""Build one internal pilot partition from one official POPE JSONL variant."""
import argparse
import hashlib
import json
import os
from pathlib import Path

def prepare(source, root, output):
    records = []
    for line in source.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        name = r["image"]
        if Path(name).name!=name or not (root/name).is_file():
            raise ValueError("Missing or invalid image: "+name)
        fold = int(hashlib.sha256(("nirvor-v1/"+name).encode()).hexdigest(),16)%10
        records.append(dict(id=str(r["question_id"]),group=name,
                       image=os.path.relpath(root/name,output.parent),question=r["text"],
                       label={"yes":1,"no":0}[r["label"].strip().lower()],
                       split="cal" if fold<4 else ("dev" if fold<6 else "test")))
    if not records or len({r["id"] for r in records})!=len(records):
        raise ValueError("Empty input or duplicate question IDs")
    with output.open("x",encoding="utf8") as out:
        for r in records:
            print(json.dumps(r),file=out)
    print({s:sum(r["split"]==s for r in records) for s in ("cal","dev","test")})

if __name__=="__main__":
    p = argparse.ArgumentParser()
    for key in ("annotations","images","manifest"):
        p.add_argument(key,type=Path)
    a = p.parse_args()
    prepare(a.annotations,a.images,a.manifest)
