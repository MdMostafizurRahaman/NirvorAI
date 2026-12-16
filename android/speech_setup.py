from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import shutil,hashlib,json
from urllib.request import urlopen
def fetch(folder,name,url,digest):
    path=folder/name
    if not path.exists():
        tmp=path.with_suffix(".part")
        with urlopen(url,timeout=180) as f,tmp.open("wb") as out:shutil.copyfileobj(f,out)
        tmp.replace(path)
    with path.open("rb") as f:
        if len(digest)==64:actual=hashlib.file_digest(f,"sha256").hexdigest()
        elif name.endswith(".jar"):actual=hashlib.file_digest(f,"sha1").hexdigest()
        else:actual=hashlib.sha1(b"blob %d\0"%path.stat().st_size+f.read()).hexdigest()
    if actual!=digest:raise ValueError(name)
    print(name,path.stat().st_size,flush=True)
def model(repo,sub,names):
    base="https://huggingface.co/"
    folder=Path("models")/sub
    folder.mkdir(exist_ok=True)
    rev=folder/"REVISION"
    suffix="/revision/"+rev.read_text().strip() if rev.exists() else ""
    with urlopen(base+"api/models/"+repo+suffix+"?blobs=true",timeout=60) as f:meta=json.load(f)
    rev.write_text(meta["sha"])
    entries={e["rfilename"]:e for e in meta["siblings"]}
    for name in names:
        e=entries[name]
        fetch(folder,Path(name).name,base+repo+"/resolve/"+meta["sha"]+"/"+name,e["lfs"]["sha256"] if "lfs" in e else e["blobId"])
def desktop():
    url="https://repo.maven.apache.org/maven2/com/microsoft/onnxruntime/onnxruntime/1.20.0/onnxruntime-1.20.0.jar"
    with urlopen(url+".sha1",timeout=60) as f:digest=f.read().decode().strip()
    fetch(Path("android/tools"),"desktop.jar",url,digest)
if __name__=="__main__":
    with ThreadPoolExecutor(3) as pool:
        futures=[pool.submit(desktop),pool.submit(model,"Xenova/whisper-tiny","whisper",["tokenizer.json","generation_config.json","onnx/encoder_model_quantized.onnx","onnx/decoder_model_quantized.onnx"]),pool.submit(model,"facebook/mms-tts-ben","tts",["tokenizer_config.json","vocab.json","config.json","model.safetensors"])]
        for f in futures:f.result()
