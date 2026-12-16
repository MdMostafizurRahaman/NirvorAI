from pathlib import Path
import json,sys,shutil
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fast import BN
from mobile_match import Matcher
from voices import AutoTokenizer,VitsModel,torch,wave
out=Path("android/assets")
places=["a kitchen with cooking appliances","a bedroom with a bed","a living room with sofas","an office desk with a computer","a road with cars outdoors","a classroom with desks","a shop with shelves","a garden with trees","an unknown blurry image"]
bn=["রান্নাঘর","শোবার ঘর","বসার ঘর","কম্পিউটার ডেস্ক","রাস্তা","ক্লাসরুম","দোকান","বাগান","অজানা"]
(out/"labels.txt").write_text("\n".join(BN+bn),encoding="utf8")
(out/"prompts.txt").write_text("\n".join(places),encoding="utf8")
m=Matcher(places)
m.text.astype("<f4").tofile(out/"vectors.bin")
shutil.copyfile("models/yolox_nano.onnx",out/"detect.onnx")
shutil.copyfile("models/mobileclip/vision_model.onnx",out/"scene.onnx")
torch.set_num_threads(3)
model=VitsModel.from_pretrained("models/tts",local_files_only=True).eval()
tok=AutoTokenizer.from_pretrained("models/tts",local_files_only=True)
def audio(s,path,seed):
    torch.manual_seed(seed)
    with torch.inference_mode():
        y=model(**tok(s,return_tensors="pt")).waveform[0].numpy()
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,16000,0,"NONE",""))
        f.writeframes((y*27000/np.max(abs(y))).astype("<i2").tobytes())
for i,s in enumerate(bn):
    audio(s,out/"voice"/f"obj{i+80}.wav",100+i)
for i,s in enumerate(["সামনে কি আছে","কোন জায়গা","আবার বলো","বন্ধ করো"]):
    for j in range(5):
        audio(s,Path("android/fixtures")/f"cmd{i}_{j}.wav",900+i*20+j)
