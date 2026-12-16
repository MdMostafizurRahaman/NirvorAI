"""Finish after both complete benchmark traces exist. Local inputs only."""
import json
from pathlib import Path
import subprocess
import sys
from video_report import safe_read,report
from video_reliability import diagnostics
from video_center import analyze

def summarize(size):
    path=Path(f"results/video{size}-256.jsonl")
    rows=safe_read(path)
    info=report(rows)
    path.with_suffix(".json").write_text(json.dumps(info,indent=2))
    path.with_suffix(".reliability.json").write_text(json.dumps(diagnostics(rows),indent=2))
    path.with_suffix('.centered.json').write_text(json.dumps(analyze(rows),indent=2))
    return info

def run():
    for size in (256,500):
        info=summarize(size)
        print(size,info["four"]["correct"],info["order_check"],flush=True)
    for command,out,stdin in [
        (["-m","unittest","-v"],"tests.txt",None),
        (["try_video.py"],"manual-example.txt","\n\n"),
        (["live_video.py","--video","data/ucf/v_BandMarching_g21_c06.avi","--question",
          "Is there a marching band in the video?","--quiet"],"stream-example.txt",None),
        (["video_qa.py","data/ucf/v_BandMarching_g21_c06.avi","Is there a marching band in the video?",
           "--until","2","--model","500"],"prefix-example.txt",None)]:
        print(command[0],flush=True)
        with (Path("results")/out).open("w",encoding="utf8") as f:
            subprocess.run([sys.executable,"-X","utf8",*command],check=True,stdout=f,stderr=subprocess.STDOUT,
                           encoding="utf8",input=stdin,timeout=300)

if __name__=="__main__":
    run()
