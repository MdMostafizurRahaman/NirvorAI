"""Resolution stress test using the same sample scene, not an accuracy benchmark."""
import json
import cv2
from fast import Detector,benchmark

if __name__=="__main__":
    net = Detector()
    image = cv2.imread("sample.png")
    results = {}
    for w,h in [(640,480),(1280,720),(1920,1080)]:
        frame = cv2.resize(image,(w,h))
        results[f"{w}x{h}"] = benchmark(net,frame,150)
    print(json.dumps(results,ensure_ascii=False,indent=2))
