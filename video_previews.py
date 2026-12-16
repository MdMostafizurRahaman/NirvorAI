"""Convert local benchmark clips for the VS Code MP4 preview. No original is changed."""
import json,subprocess,html
from pathlib import Path
import cv2,imageio_ffmpeg

ff=imageio_ffmpeg.get_ffmpeg_exe()
root=Path("Video-Preview")
root.mkdir(exist_ok=True)
def run():
    records=[]
    for row in json.loads(Path("data/ucf.json").read_text()):
        src=Path("data/ucf")/row["id"]
        out=root/row["split"]/row["label"]/(src.stem+".mp4")
        out.parent.mkdir(exist_ok=True,parents=True)
        if not out.exists():
            tmp=out.with_suffix(".part.mp4")
            subprocess.run([ff,"-loglevel","error","-nostdin","-y","-i",str(src),"-map","0:v:0","-map","0:a:0?",
                "-c:v","libx264","-threads","2","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",
                "-c:a","libmp3lame","-b:a","96k","-movflags","+faststart",str(tmp)],check=True)
            tmp.replace(out)
        cap=cv2.VideoCapture(str(out))
        frames=0
        while cap.grab():frames+=1
        codec=int(cap.get(6)).to_bytes(4,"little").decode()
        cap.release()
        if not frames or codec.lower() not in ("avc1","h264"):raise ValueError(out)
        records.append(dict(file=out.relative_to(root).as_posix(),frames=frames,codec=codec,bytes=out.stat().st_size))
        if len(records)%50==0:print(len(records),flush=True)
    (root/"index.json").write_text(json.dumps(records,indent=2))
    print("Verified",len(records),sum(r["frames"] for r in records))
if __name__=="__main__":
    run()
