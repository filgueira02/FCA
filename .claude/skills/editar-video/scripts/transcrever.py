"""Transcreve áudio WAV 16 kHz mono com timestamps por palavra.
Uso: HF_HUB_DISABLE_XET=1 python3 -I transcrever.py audio16k.wav saida_words.json [modelo=large-v3] ["prompt de vocabulário"]
Gere o WAV antes:  ffmpeg -i video.mp4 -ac 1 -ar 16000 audio16k.wav"""
import json,sys,wave,numpy as np
from faster_whisper import WhisperModel
model=sys.argv[3] if len(sys.argv)>3 else "large-v3"
prompt=sys.argv[4] if len(sys.argv)>4 else None
m=WhisperModel(model,device="cpu",compute_type="int8")
w=wave.open(sys.argv[1]); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
segs,info=m.transcribe(a,language="pt",beam_size=5,initial_prompt=prompt,word_timestamps=True,vad_filter=False)
out=[]
for s in segs:
    print(f"[{s.start:.2f}-{s.end:.2f}] {s.text}")
    out+=[dict(w=x.word,s=x.start,e=x.end) for x in s.words]
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False,indent=0)
