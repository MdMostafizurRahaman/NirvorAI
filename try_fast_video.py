"""Small offline launcher. The camera is opened only after an explicit selection."""
from pathlib import Path
from mobile_match import Matcher
from rolling import replay,BN

def main():
    print("NirvorAI | Fast video test")
    print("Enter = sample video, C = camera, অথবা নিজের ভিডিওর path দিন।")
    video=input("Source > ").strip().strip('"')
    if video:
        src=0 if video.lower()=="c" else Path(video)
        print("ছবিতে কী কী থাকতে পারে? ইংরেজিতে লিখে কমা দিয়ে আলাদা করুন।")
        print("Example: an empty chair, a person sitting, a person standing")
        labels=[s.strip() for s in input("Options > ").split(",")]
    else:
        src=Path("data/ucf/v_BandMarching_g21_c06.avi")
        labels=list(BN)
    print("শুধু এই তালিকা থেকে সম্ভাব্য মিল দেখাবে। সবগুলোই ভুল হতে পারে।")
    print(" / ".join(labels))
    print("Ctrl+C to stop.")
    replay(Matcher(labels),src,True,True)

if __name__=="__main__":
    try:
        main()
    except (RuntimeError,OSError,ValueError) as e:
        print("Test failed:",e)
        raise SystemExit(1)
