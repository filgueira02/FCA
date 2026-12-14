"""Corta pausas SEM cortar palavras: só remove trechos silenciosos que caem ENTRE palavras
(ou dentro de palavras "esticadas" pelo Whisper, que escondem pausa).
Uso: python3 -I cortar.py WORKDIR   (precisa de WORKDIR/in.mp4, a16.wav, words.json)
Gera WORKDIR/keep.json e WORKDIR/cut.mov.  DEPOIS: transcreva cut.mov de novo e confira que nenhuma palavra sumiu."""
import numpy as np,wave,json,subprocess,sys
D=sys.argv[1].rstrip('/')+'/'
W=json.load(open(D+'words.json'))
w=wave.open(D+'a16.wav');a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
h=320;n=len(a)//h;r=20*np.log10(np.sqrt((a[:n*h].reshape(n,h)**2).mean(1))+1e-9)
dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',D+'in.mp4']))
th=np.percentile(r,10)+8;low=r<th
allowed=np.zeros(n,bool);prev=0.0
for x in W:
  allowed[int(prev/.02):int(x['s']/.02)]=True
  L=len(x['w'].strip(' ,.-?!'))
  if x['e']-x['s']>0.09*L+0.35: allowed[int(x['s']/.02)+3:int(x['e']/.02)-3]=True
  prev=x['e']
allowed[int(prev/.02):]=True
q=low&allowed;cuts=[];i=0
while i<n:
  if q[i]:
    j=i
    while j<n and q[j]: j+=1
    s,e=i*.02,j*.02
    if e-s>=0.3: cuts.append((s+0.07,e-0.07))
    i=j
  else:i+=1
if cuts and cuts[-1][1]>dur-0.2: cuts[-1]=(cuts[-1][0]+0.3,dur)
keep=[];t=0.0
for s,e in cuts:
  if s>t: keep.append((round(t,3),round(s,3)))
  t=e
if t<dur-0.05: keep.append((round(t,3),dur))
json.dump(keep,open(D+'keep.json','w'))
print(len(keep),'segmentos; %.2fs -> %.2fs'%(dur,sum(e-s for s,e in keep)))
f=[];c=''
for i,(s,e) in enumerate(keep):
  f.append(f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={e-s-0.02:.3f}:d=0.02[a{i}]")
  c+=f"[v{i}][a{i}]"
fc=';'.join(f)+f";{c}concat=n={len(keep)}:v=1:a=1[v][a]"
subprocess.run(['ffmpeg','-v','error','-y','-i',D+'in.mp4','-filter_complex',fc,'-map','[v]','-map','[a]','-c:v','libx264','-crf','12','-preset','fast','-c:a','pcm_s16le',D+'cut.mov'],check=True)
