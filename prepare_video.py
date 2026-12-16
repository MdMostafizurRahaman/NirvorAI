"""Make a reproducible diagnostic manifest for the Hugging Face UCF101 subset."""
import hashlib,json,re,tarfile
from collections import Counter
from pathlib import Path

LABELS = {
    "ApplyEyeMakeup":"applying eye makeup","ApplyLipstick":"applying lipstick",
    "Archery":"archery","BabyCrawling":"baby crawling","BalanceBeam":"balance beam gymnastics",
    "BandMarching":"marching band","BaseballPitch":"pitching a baseball",
    "Basketball":"playing basketball without a dunk","BasketballDunk":"dunking a basketball",
    "BenchPress":"bench press",
}
DIGEST="e9fcc76af48d320be88c5265f2e0576ecd615956976f6ce4742fdf2b042b71eb"

def prepare():
    archive=Path("data/ucf.tar.gz")
    with archive.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=DIGEST:
            raise ValueError("Unexpected UCF subset archive")
    root=Path("data/ucf")
    root.mkdir(exist_ok=True)
    records=[]
    with tarfile.open(archive) as tar:
        for item in tar:
            if not item.isfile() or not item.name.endswith(".avi"):
                continue
            _,split,cls,name=item.name.split("/")
            m=re.fullmatch(r"v_([A-Za-z]+)_g(\d+)_c(\d+)\.avi",name)
            if not m or m[1]!=cls or cls not in LABELS or split not in {"val","test","train"}:
                raise ValueError(item.name)
            path=root/name
            content=tar.extractfile(item).read()
            if path.exists() and path.read_bytes()!=content:
                raise ValueError(f"Conflicting input {path}")
            path.write_bytes(content)
            records.append(dict(id=name,group=cls+"_"+m[2],label=LABELS[cls],split=split))
    counts=Counter(r["split"] for r in records)
    if counts!={"train":300,"val":30,"test":75} or len({r["id"] for r in records})!=405:
        raise ValueError(counts)
    groups={s:{r["group"] for r in records if r["split"]==s} for s in counts}
    print("Clips",counts,"group overlap val-test",groups["val"]&groups["test"])
    Path("data/ucf.json").write_text(json.dumps(sorted(records,key=lambda r:r["id"]),indent=2))

if __name__=="__main__":
    prepare()
