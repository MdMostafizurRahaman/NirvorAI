from voices import *
torch.set_num_threads(3)
model=VitsModel.from_pretrained("models/tts",local_files_only=True).eval()
tok=AutoTokenizer.from_pretrained("models/tts",local_files_only=True)
def save(s,path,seed):
    torch.manual_seed(seed)
    with torch.inference_mode():
        y=model(**tok(s,return_tensors="pt")).waveform[0].numpy()
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,16000,0,"NONE",""))
        f.writeframes((y*27000/np.max(abs(y))).astype("<i2").tobytes())
for j in range(5):
    save("লেখা পড়ো",Path("android/fixtures")/f"cmd4_{j}.wav",1080+j)
for i,(name,s) in enumerate(dict(awake="চালু হয়েছে",paused="বিরতি। আবার চালু করতে দুই বার চাপুন",micfail="মাইক চালু হয়নি",camfail="ক্যামেরা চালু হয়নি। অনুমতি দিন",fallback="প্রশ্ন বুঝিনি। সামনে যা দেখছি বলছি।").items()):
    save(s,Path("android/assets/voice")/(name+".wav"),3500+i)

