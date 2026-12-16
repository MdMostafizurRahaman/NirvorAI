import numpy as np,wave,json
from tokenizers import Tokenizer
import onnxruntime as ort
from transformers import WhisperFeatureExtractor
from pathlib import Path
proc=WhisperFeatureExtractor()
tok=Tokenizer.from_file('models/whisper/tokenizer.json')
cfg=ort.SessionOptions()
cfg.intra_op_num_threads=2
cfg.add_session_config_entry("session.intra_op.allow_spinning","0")
enc,dec=[ort.InferenceSession('models/whisper/'+n+'_model_quantized.onnx',cfg,providers=["CPUExecutionProvider"]) for n in ['encoder','decoder']]
results=[]
for path in sorted(Path("android/fixtures").glob("test*.wav")):
    with wave.open(str(path)) as w:
        a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float32')/32768
    x=proc(a,sampling_rate=16000,return_tensors="np").input_features
    z=enc.run(["last_hidden_state"],{"input_features":x})[0]
    ids=[50258,50302,50359,50363]
    for _ in range(24):
        scores=dec.run(["logits"],{"input_ids":np.array([ids],np.int64),"encoder_hidden_states":z})[0][0,-1]
        if len(ids)==4:scores[[50257,220]]=-np.inf
        token=int(scores[:50258].argmax())
        if token==50257:break
        ids.append(token)
    t=tok.decode(ids[4:])
    print(path.name,t,flush=True)
    results.append([path.name,t])
Path("results/voice-raw.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
