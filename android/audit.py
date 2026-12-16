import subprocess as sp, os, struct, json, zipfile, sys
import numpy as np
import cv2
from pathlib import Path
jdk=Path(os.environ["JAVA_HOME"])/"bin"
def run():
    jar=Path("android/tools/desktop.jar")

    out=Path("android/out/test")
    out.mkdir(parents=True,exist_ok=True)
    sp.run([jdk/"javac.exe","-encoding","UTF-8","--release","8","-cp",jar,"-d",out,
        "android/src/Vision.java","android/src/Narration.java","android/tests/NarrationTest.java","android/src/Timing.java","android/src/Yuv.java","android/src/Commands.java","android/src/HandsFree.java","android/tests/HandsTest.java","android/tests/Check.java","android/tests/Audit.java"],check=True)
    def java(name):return [jdk/"java.exe","-ea","-Dfile.encoding=UTF-8","-cp",str(jar)+";"+str(out),"org.nirvor.assist."+name]
    im=cv2.imread("sample.png")
    if im.shape!=(480,640,3):raise ValueError("Expected original COCO fixture")
    yuv=cv2.cvtColor(im,cv2.COLOR_BGR2YUV_I420).flatten()
    y,u,v=np.split(yuv,[640*480,640*480*5//4])
    np.concatenate((y,np.column_stack((v,u)).flatten())).tofile("android/fixtures/cats.nv21")
    log=sp.check_output(java("Check")).decode("utf8")
    log+=sp.check_output(java("NarrationTest")).decode("utf8")
    log+=sp.check_output(java("HandsTest")).decode("utf8")
    print(log,flush=True)
    Path("results/android-checks.txt").write_text(log,encoding="utf8")
    data=[]
    with zipfile.ZipFile("data/coco128.zip") as z:
        p=sp.Popen(java("Audit"),stdin=sp.PIPE,stdout=sp.PIPE,bufsize=0)
        for name in sorted(n for n in z.namelist() if n.startswith("coco128/images/train2017/") and n.endswith(".jpg")):
            image=cv2.imdecode(np.frombuffer(z.read(name),np.uint8),cv2.IMREAD_COLOR)
            h,w=image.shape[:2];h-=h%2;w-=w%2
            yuv=cv2.cvtColor(image[:h,:w],cv2.COLOR_BGR2YUV_I420).flatten()
            y,u,v=np.split(yuv,[w*h,w*h*5//4])
            frame=np.concatenate((y,np.column_stack((v,u)).flatten()))
            p.stdin.write(struct.pack(">ii",w,h)+frame.tobytes())
            pred=set(json.loads(p.stdout.readline()))
            lab=name.replace("/images/","/labels/").replace(".jpg",".txt")
            gt={int(s.split()[0]) for s in z.read(lab).decode().splitlines()} if lab in z.namelist() else set()
            data.append(dict(file=name,matched=sorted(gt&pred),missed=sorted(gt-pred),extra=sorted(pred-gt)))
        p.stdin.close()
        assert p.wait(timeout=30)==0 and len(data)==128
    tp,fn,fp=(sum(len(r[k]) for r in data) for k in ["matched","missed","extra"])
    result=dict(images=len(data),metric="image/class presence, no box matching",tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp),recall=tp/(tp+fn))
    print(result)
    Path("results/android-coco.json").write_text(json.dumps(dict(**result,details=data),indent=2))
if __name__=="__main__":run()

