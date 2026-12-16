"""Local interactive, two-order diagnostic. No connection or media logging."""
import sys
from pathlib import Path
from video_qa import VideoModel,sample,mc_prompt
from video_benchmark import OPTIONS,QUESTION

def compare(a,b):
    if a["prediction"]!=b["prediction"]:
        return "অপশনের ক্রম পাল্টালে উত্তর বদলেছে। নিশ্চিত নই।"
    if min(a["score"],b["score"])<.80 or min(a["option_mass"],b["option_mass"])<.50:
        return "মডেলের উত্তর যথেষ্ট স্পষ্ট নয়। নিশ্চিত নই।"
    return "দুইবার একই অনুমান এসেছে। সম্ভাব্য উত্তর "+a["prediction"]

def main():
    print("NirvorAI | Offline video test | পরীক্ষামূলক, ভুল হতে পারে।")
    print("নমুনা চালাতে Enter চাপুন অথবা স্থানীয় ভিডিও ফাইলের path দিন।")
    path=input("Video > ").strip().strip('"')
    if not path:
        path="data/ucf/v_BandMarching_g21_c06.avi"
        prompt,opts=QUESTION,OPTIONS
    else:
        prompt=input("English yes/no question > ").strip()
        opts=["yes","no"]
    mc_prompt(prompt,opts)
    v=sample(Path(path),4)
    print("Question:",prompt)
    print("Frames:",v[1])
    if opts==OPTIONS:
        from mobile_match import Matcher
        import json
        # Only show the fixed vocabulary on the bundled in-domain action example.
        result=Path("results/mobileclip.json")
        if result.exists():
            report=json.loads(result.read_text())
            rank=Matcher(OPTIONS).adaptive(v[0],report["cutoff"])
            print("MobileCLIP | limited to ten actions | raw guess:",rank["prediction"])
    choice=input("SmolVLM2 [256/500], Enter = 500 (slow, 512 px) > ").strip() or "500"
    if choice not in ("256","500"):
        raise ValueError("Choose 256 or 500")
    print("Loading offline model...")
    net=VideoModel(int(choice),edge=512)
    a,b=[net.score(*v,prompt,order) for order in (opts,opts[::-1])]
    print(compare(a,b))
    for item in (a,b):
        print("Raw guess:",item["prediction"],"| uncalibrated score",round(item["score"],3),"|",item["ms"],"ms")
    print("শুধু চারটি ফ্রেম দেখা হয়েছে। দুটি অনুমানই ভুল হতে পারে।")

if __name__=="__main__":
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError,ValueError,RuntimeError) as error:
        print("Test failed:",error)
        raise SystemExit(1)
