from concurrent.futures import ThreadPoolExecutor
import hashlib,json,shutil
from pathlib import Path
from urllib.request import urlopen

def download(size):
    base = "https://huggingface.co/"
    repo = f"HuggingFaceTB/SmolVLM2-{size}M-Video-Instruct"
    folder = Path(f"models/video{size}")
    folder.mkdir(exist_ok=True,parents=True)
    rev = folder/"REVISION"
    pins={256:"9cda5c165b28c68a52e9bb542d2b89f0f6963709",500:"4cde9d208e19519c36917aa170fffc7e381aa0ad"}
    url = base+"api/models/"+repo+"/revision/"+pins[size]
    with urlopen(url+"?blobs=true",timeout=60) as f:
        data=json.load(f)
    rev.write_text(data["sha"])
    print(size,data["sha"],flush=True)
    for entry in sorted(data["siblings"],key=lambda x:x["size"]):
        name = entry["rfilename"]
        if Path(name).name!=name or not name.endswith((".json",".jinja",".txt",".safetensors")):
            continue
        p=folder/name
        if not p.exists() or p.stat().st_size!=entry["size"]:
            print(size,name,entry["size"],flush=True)
            tmp=p.with_suffix(".part")
            with urlopen(base+repo+"/resolve/"+data["sha"]+"/"+name,timeout=180) as f,tmp.open("wb") as out:
                shutil.copyfileobj(f,out)
            if tmp.stat().st_size!=entry["size"]:
                raise ValueError(name)
            tmp.replace(p)
        with p.open("rb") as f:
            if "lfs" in entry:
                ok=hashlib.file_digest(f,"sha256").hexdigest()==entry["lfs"]["sha256"]
            else:
                ok=hashlib.sha1(b"blob %d\0"%entry["size"]+f.read()).hexdigest()==entry["blobId"]
        if not ok:
            raise ValueError("Checksum mismatch "+str(p))
    print("Verified",size,flush=True)

if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(download,[256,500]))
