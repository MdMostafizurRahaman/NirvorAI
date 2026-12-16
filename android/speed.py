from audit import *
jar=Path("android/tools/desktop.jar")
out=Path("android/out/speed")
out.mkdir(exist_ok=True)
sp.run([jdk/"javac.exe","--release","8","-encoding","UTF-8","-cp",jar,"-d",out,
    *["android/src/"+s+".java" for s in ["Vision","Yuv","Commands","Timing"]],"android/tests/Check.java","android/tests/Speed.java"],check=True)
frames=[]
with zipfile.ZipFile("data/coco128.zip") as z:
    for name in sorted(n for n in z.namelist() if n.endswith(".jpg") and "/images/" in n)[:10]:
        im=cv2.imdecode(np.frombuffer(z.read(name),np.uint8),1)
        h,w=im.shape[:2];h-=h%2;w-=w%2
        y,u,v=np.split(cv2.cvtColor(im[:h,:w],cv2.COLOR_BGR2YUV_I420).flatten(),[w*h,w*h*5//4])
        frames.append(struct.pack(">ii",w,h)+y.tobytes()+np.column_stack((v,u)).tobytes())
log=sp.check_output([jdk/"java.exe","-cp",str(jar)+";"+str(out),"org.nirvor.assist.Speed"],input=b"".join(frames)).decode()
print(log)
Path("results/desktop-speed.txt").write_text(log)
