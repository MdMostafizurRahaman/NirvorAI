"""One-time MobileCLIP-S0 ONNX setup. All subsequent inference is local."""
import hashlib,json,shutil
from pathlib import Path
from urllib.request import urlopen

def main():
    dest=Path("models/mobileclip")
    dest.mkdir(parents=True,exist_ok=True)
    repo="Xenova/mobileclip_s0"
    base="https://huggingface.co/"
    rev=dest/"REVISION"
    suffix="/revision/757d59c9c6870a76a4b0306f05f5061bca15c39f"
    with urlopen(base+"api/models/"+repo+suffix+"?blobs=true",timeout=60) as f:
        meta=json.load(f)
    rev.write_text(meta["sha"])
    entries={e["rfilename"]:e for e in meta["siblings"]}
    for name in ("tokenizer.json","preprocessor_config.json","onnx/vision_model.onnx","onnx/text_model.onnx"):
        entry=entries[name]
        path=dest/Path(name).name
        print(name,entry["size"],flush=True)
        if not path.exists():
            tmp=path.with_suffix(".part")
            with urlopen(base+repo+"/resolve/"+meta["sha"]+"/"+name,timeout=180) as src,tmp.open("wb") as f:
                shutil.copyfileobj(src,f)
            tmp.replace(path)
        with path.open("rb") as f:
            if "lfs" in entry:
                ok=hashlib.file_digest(f,"sha256").hexdigest()==entry["lfs"]["sha256"]
            else:
                ok=hashlib.sha1(b"blob %d\0"%entry["size"]+f.read()).hexdigest()==entry["blobId"]
        if not ok:
            raise ValueError("Checksum failed "+name)
    print("Verified",meta["sha"])

if __name__=="__main__":
    main()
