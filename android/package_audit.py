import io,json,re,wave,struct,hashlib,zipfile,subprocess
from pathlib import Path
import numpy as np
apk=Path("NirvorAI.apk")
report={}
with zipfile.ZipFile(apk) as z:
    assert z.testzip() is None
    audio=[s for s in z.namelist() if s.endswith(".wav")]
    assert len(audio)==172
    for f in audio:
        with wave.open(io.BytesIO(z.read(f))) as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,16000)
            samples=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2")
            assert len(samples)>1600 and np.max(abs(samples))>1000
    report["checked_pcm_clips"]=len(audio)
    for f in ["detect.onnx","scene.onnx","vectors.bin","labels.txt","extra.bin","extra.txt","textdet.onnx","textrec.onnx","chartable.txt"]:
        assert z.read("assets/"+f)==(Path("android/out/lite")/f).read_bytes()
    report["aligned_libraries"]=[]
    for f in z.namelist():
        if not f.endswith(".so") or "64" not in f:continue
        buf=z.read(f)
        assert buf[:4]==b"\x7fELF"
        offset=struct.unpack_from("<Q",buf,32)[0]
        size,count=struct.unpack_from("<HH",buf,54)
        aligns=[struct.unpack_from("<Q",buf,i+48)[0] for i in range(offset,offset+count*size,size) if struct.unpack_from("<I",buf,i)[0]==1]
        assert aligns and min(aligns)>=16384
        report["aligned_libraries"].append(f)
    assert len(report["aligned_libraries"])==2
    assert not any("keys/" in f or "fixture" in f for f in z.namelist())
    report["sha256"]=hashlib.sha256(apk.read_bytes()).hexdigest()
    report["apk_bytes"]=apk.stat().st_size
badging=subprocess.check_output(["android/tools/build/aapt.exe","dump","badging",str(apk)]).decode()
assert "org.nirvor.assist.Main" in badging
assert "versionCode='4'" in badging and "versionName='0.4.0'" in badging
assert "native-code: 'arm64-v8a'" in badging
report["permissions"]=re.findall(r"uses-permission: name='([^']+)'",badging)
assert set(report["permissions"])=={"android.permission.CAMERA","android.permission.RECORD_AUDIO"}
meta=json.loads(Path("Video-Preview/index.json").read_text())
assert len(meta)==405
for r in meta:
    path=Path("Video-Preview")/r["file"]
    assert path.stat().st_size==r["bytes"]
    blob=path.read_bytes()
    assert b"avc1" in blob and blob.find(b"moov")<blob.find(b"mdat")
report["mp4_count"]=len(meta)
report["decoded_frames"]=sum(r["frames"] for r in meta)
print(json.dumps(report,indent=2))
Path("results/apk-audit.json").write_text(json.dumps(report,indent=2))
with wave.open("results/bangla-preview.wav","wb") as demo:
    demo.setparams((1,2,16000,0,"NONE",""))
    for word in ["maybe","left","obj15","right","obj15"]:
        with wave.open("android/out/lite/voice/"+word+".wav","rb") as f:demo.writeframes(f.readframes(f.getnframes()))
