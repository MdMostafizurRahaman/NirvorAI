"""One-time internet setup for the two public diagnostics only."""
import hashlib
from pathlib import Path
import shutil
from urllib.request import urlopen
from prepare_video import DIGEST,prepare

DATA=[
    ("ucf.tar.gz","https://huggingface.co/datasets/sayakpaul/ucf101-subset/resolve/main/UCF101_subset.tar.gz",DIGEST),
    ("coco128.zip","https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip",
     "61e5e3028863d8ffc3b81d6a514603954889f0edd5e4b44c4ce60b2da99aeb8e"),
]

if __name__=="__main__":
    Path("data").mkdir(exist_ok=True)
    for name,url,expected in DATA:
        path=Path("data")/name
        src=path
        if not path.exists():
            src=path.with_suffix(".part")
            with urlopen(url,timeout=120) as response,src.open("wb") as out:
                shutil.copyfileobj(response,out)
        with src.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=expected:
                raise ValueError(f"Unexpected archive {name}")
        if src!=path:
            src.replace(path)
        print("Verified",name)
    prepare()
