import cv2, numpy as np, gzip, json, os, struct, subprocess as sp, zipfile
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
jdk=Path(os.environ['JAVA_HOME'])/'bin'
jar='android/tools/desktop.jar'
out='android/out/reading'
Path(out).mkdir(exist_ok=True)
sp.run([jdk/'javac.exe','--release','8','-encoding','UTF-8','-cp',jar,'-d',out,'android/src/Vision.java','android/src/PrintReader.java','android/tests/ReadAudit.java'],check=True)
p=sp.Popen([jdk/'java.exe','-ea','-cp',jar+';'+out,'org.nirvor.assist.ReadAudit'],stdin=sp.PIPE,stdout=sp.PIPE)
def query(im,mode,rot=0):
    im=np.rot90(im,rot//90)
    h,w=im.shape[:2]
    y,u,v=np.split(cv2.cvtColor(im,cv2.COLOR_BGR2YUV_I420).flatten(),[w*h,w*h*5//4])
    p.stdin.write(struct.pack('>Biii',mode,w,h,rot)+y.tobytes()+np.column_stack((v,u)).tobytes())
    p.stdin.flush()
    line=p.stdout.readline()
    assert line
    return line.decode().strip()
report={}
for mode in [0,1]:
    rows=[]
    for size in [16,24,36,56]:
        for i,label in enumerate(['CAPSULE','SAMPLE 250','TESTPACK','OPEN','AB1234','NIRVOR','TABLETS','LABEL 500']):
            reads=[]
            for shift in [0,3]:
                im=Image.new('RGB',(720,1280),'white')
                ImageDraw.Draw(im).text((360+shift,640+shift),label,font=ImageFont.truetype('C:/Windows/Fonts/'+('arial.ttf' if i%2 else 'arialbd.ttf'),size),fill='black',anchor='mm')
                reads.append(query(np.asarray(im),mode,(i%4)*90))
            rows.append([size,label,reads[0] if reads[0]==reads[1] else ''])
    print(mode,rows,flush=True)
    report[['auto','manual'][mode]]=rows
rng=np.random.default_rng(25)
report['controls']=[query(rng.integers(0,256,(480,640,3),dtype=np.uint8) if i%2 else np.full((480,640,3),i*10,np.uint8),1) for i in range(20)]
hard=[]
for tilt in [0,8,18]:
    for blur in [0,1.5]:
        for label in ['AB12','TEST 500','CAPSULE','A7','TABLETS','SAMPLE']:
            reads=[]
            for dx in (0,3):
                im=np.full((720,1280,3),85,np.uint8)
                cv2.ellipse(im,(640+dx,360),(165,46),0,0,360,(210,210,210),-1)
                cv2.putText(im,label,(564+dx,368),cv2.FONT_HERSHEY_SIMPLEX,.8,(40,40,40),2,cv2.LINE_AA)
                im=cv2.warpAffine(im,cv2.getRotationMatrix2D((640,360),tilt,1),(1280,720))
                if blur:im=cv2.GaussianBlur(im,(9,9),blur)
                reads.append(query(im,1))
            hard.append([tilt,blur,label,reads[0] if reads[0]==reads[1] else ''])
report['stress']=hard
print('stress',hard,flush=True)
xs=np.frombuffer(gzip.open('android/out/fashion.gz').read(),np.uint8,offset=16).reshape(-1,28,28)
ys=np.frombuffer(gzip.open('android/out/classes.gz').read(),np.uint8,offset=8)
rows=[]
for x,y in zip(xs[300:600],ys[300:600]):
    im=cv2.cvtColor(cv2.resize(x,(320,320)),cv2.COLOR_GRAY2BGR)
    rows.append([int(y),int(query(im,2))])
report['fashion_start']=300
report['fashion']=rows
for k in range(10):
    import collections
    print(k,collections.Counter(b for a,b in rows if a==k),flush=True)
with zipfile.ZipFile('data/coco128.zip') as z:
    extra={}
    for name in sorted(n for n in z.namelist() if n.endswith('.jpg') and '/images/' in n):
        im=cv2.imdecode(np.frombuffer(z.read(name),np.uint8),1)
        h,w=im.shape[:2]
        value=int(query(im[:h-h%2,:w-w%2],2))
        if value:extra[name]=value
    report['coco_additions']=extra
p.stdin.close()
assert p.wait()==0
print(extra)
Path('results/reading.json').write_text(json.dumps(report,indent=2))
