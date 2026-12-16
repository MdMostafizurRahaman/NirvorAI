from pathlib import Path
import sys,wave
import numpy as np
import torch
from transformers import VitsModel, AutoTokenizer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fast import BN
commands=["সামনে কি আছে","এখানে কি আছে","চেয়ার কোথায়","মানুষ আছে কি","কোন দিকে","আবার বলো","বন্ধ করো","বই কোথায়","পানির বোতল আছে","গাড়ি আছে কি"]
def main():
    torch.set_num_threads(3)
    model=VitsModel.from_pretrained("models/tts",local_files_only=True).eval()
    tok=AutoTokenizer.from_pretrained("models/tts",local_files_only=True)
    print(model.config.sampling_rate)
    files={f"test{i}":q for i,q in enumerate(commands)}
    files.update({f"obj{i}":s for i,s in enumerate(BN)})
    files.update(left="বাম দিকে",center="মাঝখানে",right="ডান দিকে",unknown="নিশ্চিত নই। আবার চেষ্টা করুন।",
                 listen="প্রশ্ন করুন",start="ক্যামেরা চালু করুন",wait="একটু অপেক্ষা করুন",none="শনাক্ত করতে পারিনি",stop="বন্ধ করা হয়েছে",
                 distance="দূরত্ব জানা নেই",repeat="আবার বলুন",stale="ছবি বদলে গেছে। আবার প্রশ্ন করুন।",maybe="সম্ভবত")
    from extras import names
    files.update({f"obj{i+89}":name for i,name in enumerate(names)})
    alphabet="শূন্য এক দুই তিন চার পাঁচ ছয় সাত আট নয় এ বি সি ডি ই এফ জি এইচ আই জে কে এল এম এন ও পি কিউ আর এস টি ইউ ভি ডাবলিউ এক্স ওয়াই জেড দশমিক ড্যাশ স্ল্যাশ বিরতি শতাংশ যোগ".split()
    files.update({f"char{i}":word for i,word in enumerate(alphabet)})
    files.update(letters="লেখার অংশ। ভুল হতে পারে। বানান", unclear="লেখা পরিষ্কার নয়। আলোতে সোজা করে ধরুন।", scan="লেখা স্থির করে ধরুন", automatic="নিজে থেকে বলব", muted="নিজে থেকে বলা বন্ধ")
    for i,(name,s) in enumerate(files.items()):
        dest=Path("android/fixtures" if name.startswith("test") else "android/assets/voice")
        dest.mkdir(parents=True,exist_ok=True)
        path=dest/(name+".wav")
        if path.exists():continue
        torch.manual_seed(i+2026)
        with torch.inference_mode():
            y=model(**tok(s,return_tensors="pt")).waveform[0].numpy()
        if not np.isfinite(y).all() or np.max(abs(y))==0:raise ValueError(name)
        with wave.open(str(path),"wb") as f:
            f.setparams((1,2,model.config.sampling_rate,0,"NONE",""))
            f.writeframes((y*27000/np.max(abs(y))).astype("<i2").tobytes())
        if i%10==0:print(i,flush=True)
if __name__=="__main__":main()
