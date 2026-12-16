from pathlib import Path
import hashlib,shutil,zipfile
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

root=Path(__file__).resolve().parent/"tools"
repo="https://dl.google.com/android/repository/"
ort="https://repo.maven.apache.org/maven2/com/microsoft/onnxruntime/onnxruntime-android/1.20.0/onnxruntime-android-1.20.0.aar"
items=[("platform",repo+"platform-35_r02.zip","0bb560a90a7a2cbd0dd8348224d518b638fe7949"),
       ("build",repo+"build-tools_r35_windows.zip","af059bb67cf7786f45ee0db85e2d24985df1b4b6"),
       ("ort",ort,None)]
def fetch(item):
    name,url,digest=item
    dest=root/name
    dest.mkdir(exist_ok=True,parents=True)
    arc=root/(name+".zip")
    if not arc.exists():
        tmp=arc.with_suffix(".part")
        with urlopen(url,timeout=120) as r,tmp.open("wb") as f:
            shutil.copyfileobj(r,f)
        tmp.replace(arc)
    if not digest:
        with urlopen(url+".sha1",timeout=30) as f:
            digest=f.read().decode().strip()
    with arc.open("rb") as f:
        if hashlib.file_digest(f,"sha1").hexdigest()!=digest:
            raise ValueError(name)
    with zipfile.ZipFile(arc) as z:
        for s in z.namelist():
            if s.endswith("/"):continue
            sub=s if name.startswith("ort") else s.partition("/")[2]
            if not sub or (name=="platform" and sub!="android.jar"):continue
            path=(dest/sub).resolve()
            if not path.is_relative_to(dest):raise ValueError(path)
            path.parent.mkdir(exist_ok=True,parents=True)
            with z.open(s) as f,path.open("wb") as out:
                shutil.copyfileobj(f,out)
    print(name,digest,flush=True)
if __name__=="__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch,items))

