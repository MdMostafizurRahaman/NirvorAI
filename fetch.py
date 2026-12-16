import hashlib, json, urllib.request as net, shutil
from pathlib import Path

def download():
    repo = "HuggingFaceTB/SmolVLM-256M-Instruct"
    base = "https://huggingface.co/"
    with net.urlopen(base+"api/models/"+repo+"/revision/d039ab0d4b9311b617e8ffec1d06c8464364aeb3?blobs=true",timeout=45) as f:
        data = json.load(f)
    folder = Path("models/smol256")
    folder.mkdir(parents=True, exist_ok=True)
    for entry in data["siblings"]:
        name = entry["rfilename"]
        if "/" in name or "\\" in name or not (name.endswith((".json",".jinja",".txt")) or name=="model.safetensors"):
            continue
        path = folder/name
        print(name, entry["size"],flush=True)
        if not path.exists() or path.stat().st_size != entry["size"]:
            tmp = path.with_suffix(".part")
            with net.urlopen(base+repo+"/resolve/"+data["sha"]+"/"+name, timeout=120) as f, tmp.open("wb") as out:
                shutil.copyfileobj(f,out)
            assert tmp.stat().st_size == entry["size"]
            tmp.replace(path)
        if "lfs" in entry:
            with path.open("rb") as f:
                assert hashlib.file_digest(f,"sha256").hexdigest()==entry["lfs"]["sha256"]
    (folder/"REVISION").write_text(data["sha"])
if __name__=="__main__":
    download()

