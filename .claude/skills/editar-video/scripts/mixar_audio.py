# Mix de audio: voz tratada + trilha sintetizada com ducking + SFX. AJUSTE DUR e os tempos de whoosh/pop/thud/ding para cada video.
# Uso: python3 -I mixar_audio.py WORKDIR  (precisa de WORKDIR/cut.mov; gera music.wav, sfx.wav, mix.wav)
import numpy as np, wave, subprocess
import sys
D=sys.argv[1].rstrip('/')+'/'
SR=44100; DUR=34.4; N=int(SR*DUR); rng=np.random.default_rng(7)
t=np.arange(N)/SR
# --- soft ambient pad (Am - F - C - G), slow attack, low-passed
def note(f): return 440*2**((f-69)/12)
prog=[[57,60,64,69],[53,57,60,65],[48,55,60,64],[55,59,62,67]]
music=np.zeros(N); bar=4.0
for i in range(int(DUR/bar)+1):
    s=int(i*bar*SR); e=min(N,int((i+1)*bar*SR)+int(SR*0.8))
    if s>=N: break
    tt=np.arange(e-s)/SR; env=np.minimum(1,tt/1.2)*np.minimum(1,(e-s)/SR-tt+0.01)
    for m in prog[i%4]:
        f=note(m)
        for det in (-0.12,0.12): music[s:e]+=env*np.sin(2*np.pi*(f+det)*tt+rng.random()*6)*0.05
    music[s:e]+=env*np.sin(2*np.pi*note(prog[i%4][0]-12)*tt)*0.08
    # soft pluck on each beat
    for b in range(4):
        ps=s+int(b*1.0*SR); 
        if ps>=N: break
        pl=np.arange(min(int(SR*0.6),N-ps))/SR
        music[ps:ps+len(pl)]+=np.sin(2*np.pi*note(prog[i%4][(b*2)%4]+12)*pl)*np.exp(-pl*7)*0.05
k=np.ones(8)/8; music=np.convolve(music,k,'same')
fade=np.minimum(1,np.minimum(t/1.0,(DUR-t)/1.0)); music*=fade
# --- sfx
sfx=np.zeros(N)
def add(at,sig):
    s=int(at*SR); e=min(N,s+len(sig)); sfx[s:e]+=sig[:e-s]
def whoosh(d=0.45,g=0.25):
    n=int(SR*d); x=rng.standard_normal(n); tt=np.arange(n)/n
    env=np.sin(np.pi*tt)**2
    # sweep low-pass via moving average of varying width
    y=np.zeros(n); acc=0
    a=0.02+0.25*tt
    for i in range(n): acc+=a[i]*(x[i]-acc); y[i]=acc
    return y*env*g/np.abs(y).max()*1.0
def pop(f=900,g=0.22):
    n=int(SR*0.09); tt=np.arange(n)/SR
    return np.sin(2*np.pi*(f+f*3*np.exp(-tt*60))*tt)*np.exp(-tt*45)*g
def thud(g=0.5):
    n=int(SR*0.5); tt=np.arange(n)/SR
    return (np.sin(2*np.pi*(55+120*np.exp(-tt*25))*tt)*np.exp(-tt*9)+0.3*rng.standard_normal(n)*np.exp(-tt*40))*g
def ding(g=0.18):
    n=int(SR*0.8); tt=np.arange(n)/SR
    return (np.sin(2*np.pi*1318*tt)+0.5*np.sin(2*np.pi*1976*tt))*np.exp(-tt*6)*g
for a in (1.66,7.05,19.1,24.5,27.8,31.36): add(a,whoosh())
add(2.52,ding())
for a in (9.92,12.88,15.54,20.66,24.05,24.3,32.3,32.52,32.74,32.96): add(a,pop())
add(30.44,thud())
def w(name,x):
    x=np.clip(x,-1,1); ww=wave.open(D+name,'w'); ww.setnchannels(1); ww.setsampwidth(2); ww.setframerate(SR)
    ww.writeframes((x*32767).astype(np.int16).tobytes()); ww.close()
w('music.wav',music); w('sfx.wav',sfx)
voice='highpass=f=85,afftdn=nf=-28:tn=1,equalizer=f=220:t=q:w=1.2:g=-2.5,equalizer=f=3800:t=q:w=1.5:g=3,equalizer=f=9000:t=h:w=0.7:g=1.5,acompressor=threshold=-22dB:ratio=3.5:attack=5:release=90:makeup=4,alimiter=limit=0.9'
fc=(f'[0:a]aformat=sample_rates=44100:channel_layouts=mono,{voice},asplit=2[v][sc];'
    '[1:a]volume=0.55[m];[m][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[md];'
    '[2:a]volume=0.8[s];[v][md][s]amix=inputs=3:normalize=0:duration=first,'
    'loudnorm=I=-14:TP=-1.5:LRA=9,aresample=44100[a]')
subprocess.run(['ffmpeg','-v','error','-y','-i',D+'cut.mov','-i',D+'music.wav','-i',D+'sfx.wav','-filter_complex',fc,'-map','[a]','-c:a','pcm_s16le',D+'mix.wav'],check=True)
