"""CPU-only, offline YOLOX-Nano. Input is a decoded BGR frame."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import cv2
import numpy as np
import onnxruntime as ort

NAMES = """person|bicycle|car|motorcycle|airplane|bus|train|truck|boat|traffic light|fire hydrant|stop sign|parking meter|bench|bird|cat|dog|horse|sheep|cow|elephant|bear|zebra|giraffe|backpack|umbrella|handbag|tie|suitcase|frisbee|skis|snowboard|sports ball|kite|baseball bat|baseball glove|skateboard|surfboard|tennis racket|bottle|wine glass|cup|fork|knife|spoon|bowl|banana|apple|sandwich|orange|broccoli|carrot|hot dog|pizza|donut|cake|chair|couch|potted plant|bed|dining table|toilet|tv|laptop|mouse|remote|keyboard|cell phone|microwave|oven|toaster|sink|refrigerator|book|clock|vase|scissors|teddy bear|hair drier|toothbrush""".split("|")
BN = """মানুষ|সাইকেল|গাড়ি|মোটরসাইকেল|বিমান|বাস|ট্রেন|ট্রাক|নৌকা|ট্রাফিক লাইট|ফায়ার হাইড্র্যান্ট|স্টপ সাইন|পার্কিং মিটার|বেঞ্চ|পাখি|বিড়াল|কুকুর|ঘোড়া|ভেড়া|গরু|হাতি|ভালুক|জেব্রা|জিরাফ|ব্যাকপ্যাক|ছাতা|হাতব্যাগ|টাই|স্যুটকেস|ফ্রিসবি|স্কি|স্নোবোর্ড|বল|ঘুড়ি|বেসবল ব্যাট|বেসবল গ্লাভস|স্কেটবোর্ড|সার্ফবোর্ড|টেনিস র‍্যাকেট|বোতল|গ্লাস|কাপ|কাঁটাচামচ|ছুরি|চামচ|বাটি|কলা|আপেল|স্যান্ডউইচ|কমলা|ব্রকলি|গাজর|হট ডগ|পিজা|ডোনাট|কেক|চেয়ার|সোফা|টবের গাছ|বিছানা|খাবার টেবিল|টয়লেট|টিভি|ল্যাপটপ|মাউস|রিমোট|কীবোর্ড|মোবাইল|মাইক্রোওয়েভ|ওভেন|টোস্টার|সিঙ্ক|ফ্রিজ|বই|ঘড়ি|ফুলদানি|কাঁচি|টেডি বিয়ার|হেয়ার ড্রায়ার|টুথব্রাশ""".split("|")

class Detector:
    def __init__(self, threads=4, threshold=.35):
        cfg = ort.SessionOptions()
        cfg.intra_op_num_threads = threads
        cfg.add_session_config_entry("session.intra_op.allow_spinning","0")
        path = Path(__file__).parent/"models"/"yolox_nano.onnx"
        self.net = ort.InferenceSession(str(path),cfg,providers=["CPUExecutionProvider"])
        self.key = self.net.get_inputs()[0].name
        self.threshold = threshold
        self.canvas = np.empty((416,416,3),dtype=np.uint8)
        grids, strides = [], []
        for stride in (8,16,32):
            n = 416//stride
            grids.append(np.indices((n,n))[::-1].reshape(2,-1).T)
            strides.extend([stride]*(n*n))
        self.grid = np.vstack(grids).astype(np.float32)
        self.strides = np.array(strides,np.float32)[:,None]

    def detect(self, frame):
        h,w = frame.shape[:2]
        scale = 416/max(h,w)
        a,b = max(1,int(w*scale)),max(1,int(h*scale))
        self.canvas.fill(114)
        cv2.resize(frame,(a,b),dst=self.canvas[:b,:a])
        x = np.ascontiguousarray(self.canvas.transpose(2,0,1)[None],dtype=np.float32)
        out = self.net.run(None,{self.key:x})[0][0]
        idx = np.flatnonzero(out[:,4]>=self.threshold)
        if not len(idx):
            return []
        pred = out[idx]
        classes = pred[:,5:].argmax(1)
        scores = pred[:,4]*pred[np.arange(len(idx)),classes+5]
        centers = (pred[:,:2]+self.grid[idx])*self.strides[idx]/scale
        sizes = np.exp(pred[:,2:4])*self.strides[idx]/scale
        boxes = np.hstack((centers-sizes/2,sizes))
        found = []
        for c in np.unique(classes[scores>self.threshold]):
            ids = np.flatnonzero(classes==c)
            keep = cv2.dnn.NMSBoxes(boxes[ids].tolist(),scores[ids].tolist(),self.threshold,.45)
            for k in keep:
                i = ids[int(k)]
                left,top,bw,bh = boxes[i]
                x1,y1,x2,y2 = max(0,int(left)),max(0,int(top)),min(w,int(left+bw)),min(h,int(top+bh))
                if x2<=x1 or y2<=y1:
                    continue
                side = ("বামে","মাঝে","ডানে")[int(3*(x1+x2)/(2*w))]
                found.append(dict(label=NAMES[c],bn=BN[c],position=side,
                                  score=round(float(scores[i]),4),xyxy=[x1,y1,x2,y2]))
        return sorted(found,key=lambda d:-d["score"])

def describe(objects, target=None):
    if target:
        selected = [d for d in objects if target in (d["label"],d["bn"])]
        if not selected:
            return "শনাক্ত করতে পারিনি।"
        objects = selected
    return "। ".join(dict.fromkeys(d["position"]+" "+d["bn"] for d in objects)) or "কিছু শনাক্ত করতে পারিনি।"

def benchmark(det, frame, runs, target=None):
    times = []
    warmup = 5 if runs>1 else 0
    for i in range(runs+warmup):
        start = perf_counter()
        objects = det.detect(frame)
        message = describe(objects,target)
        elapsed = (perf_counter()-start)*1000
        if i==0:
            first = elapsed
        if i>=warmup:
            times.append(elapsed)
    return dict(runs=runs,first_ms=round(first,2),mean_ms=round(float(np.mean(times)),2),
                p50_ms=round(float(np.median(times)),2),p95_ms=round(float(np.percentile(times,95)),2),
                max_ms=round(max(times),2),message=message,objects=objects)

def camera(det,index,target):
    cap = cv2.VideoCapture(index)
    try:
        if not cap.isOpened():
            raise RuntimeError("Could not open camera")
        cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
        last = 0
        while True:
            ok,frame = cap.read()
            if not ok:
                raise RuntimeError("Camera frame unavailable")
            start = perf_counter()
            message = describe(det.detect(frame),target)
            now = perf_counter()
            if now-last>=.5:
                print(f"{(now-start)*1000:.1f} ms  {message}",flush=True)
                last = now
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()

if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("image",nargs="?",default="sample.png")
    p.add_argument("--camera",type=int)
    p.add_argument("--threads",type=int,choices=range(1,9),default=4)
    p.add_argument("--runs",type=int,default=1)
    p.add_argument("--target",choices=NAMES+BN)
    a = p.parse_args()
    if a.runs<1:
        p.error("runs must be positive")
    start = perf_counter()
    det = Detector(a.threads)
    load_ms = (perf_counter()-start)*1000
    if a.camera is not None:
        camera(det,a.camera,a.target)
    else:
        frame = cv2.imread(a.image)
        if frame is None:
            p.error("Image unavailable")
        stats = benchmark(det,frame,a.runs,a.target)
        stats.update(threads=a.threads,load_ms=round(load_ms,2),shape=list(frame.shape))
        print(json.dumps(stats,ensure_ascii=False,indent=2))


