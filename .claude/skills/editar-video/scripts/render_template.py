# TEMPLATE (video do Dr. sobre RMI). Reaproveite os helpers: pop, textimg, captions, item, tile, stamp_img, split_amount, zoom.
# REESCREVA a cada video: correcoes de texto das legendas, EMPH, ZOOMS, split_amount(), overlays(), CTA final.
# Uso: WORKDIR=/pasta python3 -I render_template.py [t1 t2 ...]  (com tempos: so salva prev_*.png para conferir)
# Le WORKDIR/cut.mov e WORKDIR/cutwords.json; gera WORKDIR/video_noaudio.mp4
import json, subprocess, math, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
D=os.environ['WORKDIR'].rstrip('/')+'/'
W_,H_=1080,1920; FPS=30
FD='/usr/share/fonts/opentype/inter/'
def F(sz,w='ExtraBold'): return ImageFont.truetype(FD+f'Inter-{w}.otf',sz)
GOLD=(245,183,49); WHITE=(255,255,255); NAVY=(10,27,52); RED=(229,57,70); DIM=(255,255,255,120)

# ---------- caption words (timings from aligned transcript, text reviewed) ----------
CW=json.load(open(D+'cutwords.json'))
words=[[w['w'].strip(),w['s'],w['e']] for w in CW]
txt=[w[0] for w in words]
# text fixes
for i,w in enumerate(words):
    if w[0]=='-reforma': words[i-1][0]='pós-reforma'; words[i-1][2]=w[2]; w[0]=None
    if w[0]=='falou': w[0]='é'
    if w[0]=='uma' and i+1<len(words) and words[i+1][0].startswith('aposentadoria,'): w[0]='de'
    if w[0]=='aposentadoria,' : w[0]='aposentadoria?'
words=[w for w in words if w[0]]
for i,w in enumerate(words):
    if w[0]=='que' and words[i-1][0]=='é' and words[i-2][0]=='RMI': w[0]='o que'
EMPH={'RMI,','RMI.','RMI','aposentadoria?','média','média,','1994,','pós-reforma','multiplicação','divisão.','regra','não','bem','assim.','histórico','contributivo'}
chunks=[];cur=[]
for w in words:
    cur.append(w)
    t=' '.join(x[0] for x in cur)
    if len(cur)>=3 or len(t)>=17 or w[0][-1] in ',.?':
        chunks.append(cur);cur=[]
if cur: chunks.append(cur)
for k,c in enumerate(chunks):
    end=chunks[k+1][0][1] if k+1<len(chunks) else c[-1][2]+0.4
    if end-c[-1][2]>0.5: end=c[-1][2]+0.5
    c.append(end)

def ease(x): x=min(max(x,0),1); return 1-(1-x)**3
def back(x):
    x=min(max(x,0),1); c1=1.70158; c3=c1+1
    return 1+c3*(x-1)**3+c1*(x-1)**2

_cache={}
def textimg(s,font,fill,stroke=0,sc=(0,0,0),shadow=True):
    key=(s,font.path,font.size,fill,stroke,sc,shadow)
    if key in _cache: return _cache[key]
    b=font.getbbox(s,stroke_width=stroke); w,h=b[2]-b[0]+40,b[3]-b[1]+40
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    if shadow:
        sh=Image.new('RGBA',(w,h),(0,0,0,0)); ImageDraw.Draw(sh).text((20-b[0],26-b[1]),s,font=font,fill=(0,0,0,170),stroke_width=stroke,stroke_fill=(0,0,0,170))
        im=Image.alpha_composite(im,sh.filter(ImageFilter.GaussianBlur(7))); d=ImageDraw.Draw(im)
    d.text((20-b[0],20-b[1]),s,font=font,fill=fill,stroke_width=stroke,stroke_fill=sc)
    _cache[key]=im; return im

def paste(base,im,cx,cy,scale=1.0,alpha=1.0):
    if alpha<=0.01 or scale<=0.01: return
    if abs(scale-1)>0.005: im=im.resize((max(1,int(im.width*scale)),max(1,int(im.height*scale))),Image.BICUBIC)
    if alpha<0.999:
        a=im.getchannel('A').point(lambda v:int(v*alpha)); im=im.copy(); im.putalpha(a)
    base.alpha_composite(im,(int(cx-im.width/2),int(cy-im.height/2)))

def pop(base,s,font,fill,cx,cy,t0,t,stroke=0,sc=(0,0,0),dur=0.28,out=None):
    if t<t0: return
    p=(t-t0)/dur; a=ease(p*1.5); sc_=0.55+0.45*back(p)
    if out is not None and t>out: a*=max(0,1-(t-out)/0.2)
    paste(base,textimg(s,font,fill,stroke,sc),cx,cy,sc_,a)

def rrect(base,box,r,fill,outline=None,width=0,alpha=1.0):
    lay=Image.new('RGBA',base.size,(0,0,0,0)); d=ImageDraw.Draw(lay)
    f=fill[:3]+(int(fill[3]*alpha),) if len(fill)==4 else fill+(int(255*alpha),)
    o=None if outline is None else outline[:3]+(int((outline[3] if len(outline)==4 else 255)*alpha),)
    d.rounded_rectangle(box,r,fill=f,outline=o,width=width)
    base.alpha_composite(lay)

# ---------- timeline (seconds on the edited timeline) ----------
SPLIT=[(7.20,19.20),(19.20,24.62)]   # panel scenes
def split_amount(t):
    a=0
    for s,e in [(7.20,24.62)]:
        if s-0.0<=t<=e+0.35: a=max(a,min(ease((t-s)/0.4), 1-ease((t-e)/0.35)))
    return a
ZOOMS=[(0,1.0),(1.74,1.16),(5.12,1.04),(24.62,1.14),(27.06,1.04),(30.46,1.24),(31.46,1.08)]
def zoom(t):
    z=1.0;t0=0
    for s,v in ZOOMS:
        if t>=s: z=v;t0=s
    return z*(1+0.012*(t-t0))   # slow push-in

CAP_FONT=F(70,'Black')
def captions(base,t,cy):
    for c in chunks:
        ws=c[:-1]; end=c[-1]
        if not(ws[0][1]-0.05<=t<end): continue
        imgs=[]
        for i,(s,a,b) in enumerate(ws):
            nxt=ws[i+1][1] if i+1<len(ws) else end
            active=a<=t<nxt
            col=GOLD if (active and s in EMPH) or (active and len(ws)==1) else (WHITE if t>=a else (255,255,255))
            if active and s not in EMPH: col=GOLD
            im=textimg(s,CAP_FONT,col,stroke=7,sc=(0,0,0))
            sc=1.0+0.10*max(0,1-(t-a)/0.15) if active else 1.0
            al=1.0 if t>=a else 0.45
            imgs.append((im,sc,al))
        gap=-22; total=sum(im.width for im,_,_ in imgs)+gap*(len(imgs)-1)
        k=min(1.0,1000/total); x=W_/2-total*k/2
        appear=ease((t-ws[0][1]+0.05)/0.12); 
        for im,sc,al in imgs:
            paste(base,im,x+im.width*k/2,cy+(1-appear)*25,k*sc,al*appear); x+=(im.width+gap)*k

T1=F(92,'Black'); T1b=F(80,'Black'); HUGE=F(300,'Black'); MID=F(58,'ExtraBold'); SM=F(40,'Bold'); SM2=F(34,'SemiBold'); BIG=F(120,'Black')

def item(base,y,t,t0,n,title,sub,active,done,a_scene):
    if t<t0: return
    p=ease((t-t0)/0.35); a=p*a_scene; x0=70+int((1-p)*-60)
    rrect(base,(x0,y,x0+940,y+150),28,(255,255,255,30) if not active else (245,183,49,60),outline=GOLD if active else (255,255,255,60),width=4 if active else 2,alpha=a)
    # badge
    lay=Image.new('RGBA',base.size,(0,0,0,0)); d=ImageDraw.Draw(lay)
    d.ellipse((x0+28,y+35,x0+108,y+115),fill=GOLD+(int(255*a),))
    if done:
        d.line([(x0+48,y+76),(x0+63,y+93),(x0+90,y+58)],fill=NAVY+(int(255*a),),width=10,joint='curve')
    base.alpha_composite(lay)
    if not done: paste(base,textimg(str(n),F(46,'Black'),NAVY,shadow=False),x0+68,y+75,1,a)
    ti=textimg(title,F(44,'ExtraBold'),WHITE,shadow=False); base.alpha_composite(_fade(ti,a),(x0+130-20,y+22-20+8))
    si=textimg(sub,SM2,(255,215,140) if active else (200,210,225),shadow=False); base.alpha_composite(_fade(si,a),(x0+130-20,y+86-20+6))
def _fade(im,a):
    if a>=0.999: return im
    im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*a))); return im

def tile(base,cx,cy,w,h,sym,label,t,t0,hl=False,a_scene=1):
    if t<t0: return
    p=(t-t0)/0.3; s=0.6+0.4*back(p); a=ease(p*1.4)*a_scene
    lay=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(lay)
    d.rounded_rectangle((0,0,w-1,h-1),30,fill=(245,183,49,235) if hl else (255,255,255,38),outline=GOLD,width=4)
    sy=textimg(sym,F(110,'Black'),NAVY if hl else GOLD,shadow=False); lay.alpha_composite(sy,(w//2-sy.width//2,int(h*0.42)-sy.height//2))
    lb=textimg(label,F(36,'ExtraBold'),NAVY if hl else WHITE,shadow=False); lay.alpha_composite(lb,(w//2-lb.width//2,int(h*0.80)-lb.height//2))
    paste(base,lay,cx,cy,s,a)

def overlays(base,t,sp):
    a_sc=sp
    # ---- HOOK 0-1.74
    if t<1.80:
        pop(base,'COMO SE CALCULA',T1b,WHITE,540,250,0.0,t,stroke=0,out=1.62)
        pop(base,'SUA APOSENTADORIA?',T1b,GOLD,540,350,0.25,t,out=1.62)
    # ---- RMI impact 1.74-7.1
    if 1.74<=t<7.25:
        o=7.0
        pop(base,'RMI',HUGE,WHITE,540,270,1.74,t,dur=0.32,out=o)
        if t>=2.52:
            p=ease((t-2.52)/0.3); a=p*(1 if t<o else max(0,1-(t-o)/0.2))
            ti=textimg('RENDA MENSAL INICIAL',F(54,'Black'),NAVY,shadow=False)
            w=int((ti.width+20)*p)
            rrect(base,(540-w//2,445,540+w//2,535),16,GOLD+(255,),alpha=a)
            if p>0.6: paste(base,ti,540,490,1,a*(p-0.6)/0.4)
    # ---- checklist panel 7.2-19.2
    if 7.2<=t<19.4 and sp>0.02:
        a=sp*(1 if t<19.2 else max(0,1-(t-19.2)/0.2))
        pop(base,'COMO SE CALCULA A',F(46,'ExtraBold'),(200,210,225),540,95,7.3,t,out=19.2)
        pop(base,'RMI HOJE',F(84,'Black'),GOLD,540,170,7.45,t,out=19.2)
        it=[(9.92,'Regras pós-Reforma','Reforma da Previdência · EC 103/2019'),(12.88,'Média de TODO o histórico','100% das contribuições entram na conta'),(15.54,'A partir de 1994','Início do Plano Real')]
        for k,(t0,ti,su) in enumerate(it):
            nxt=it[k+1][0] if k+1<len(it) else 99
            item(base,250+k*168,t,t0,k+1,ti,su,t0<=t<nxt,t>=nxt,a)
    # ---- formula 19.2-24.62
    if 19.2<=t<24.9 and sp>0.02:
        a=sp
        pop(base,'O CÁLCULO',F(84,'Black'),GOLD,540,150,19.32,t,out=24.5)
        tile(base,200,430,300,300,'×','multiplicação',t,20.66,a_scene=a)
        tile(base,540,430,300,300,'÷','divisão',t,24.10-0.05,a_scene=a)
        tile(base,880,430,300,300,'=','MÉDIA',t,24.3,hl=True,a_scene=a)
    # ---- media = RMI 24.62-27.06
    if 24.62<=t<27.10:
        pop(base,'MÉDIA',BIG,WHITE,540,250,25.4,t,out=26.95)
        pop(base,'= RMI',BIG,GOLD,540,390,26.5,t,out=26.95)
    # ---- question + stamp 27.06-31.4
    if 27.06<=t<31.40:
        pop(base,'RMI = VALOR DA',T1b,WHITE,540,230,27.9,t,out=31.25)
        pop(base,'APOSENTADORIA?',T1b,GOLD,540,330,29.6,t,out=31.25)
        if t>=30.46:
            p=(t-30.46)/0.22; s=1.9-0.9*ease(p); a=ease(p*2)*(1 if t<31.25 else max(0,1-(t-31.25)/0.15))
            st=stamp_img(); jit=(math.sin(t*90)*6*max(0,1-(t-30.46)/0.35))
            lay=st.rotate(-7,expand=True,resample=Image.BICUBIC)
            paste(base,lay,540+jit,560,s,a)
    # ---- depende da regra 31.46-end
    if t>=31.46:
        pop(base,'DEPENDE DA',T1b,WHITE,540,220,31.46,t)
        pop(base,'REGRA',F(150,'Black'),GOLD,540,345,32.0,t)
        chips=['Pontos','Idade mínima','Pedágio 50%','Pedágio 100%']
        pos=[(330,500),(750,500),(330,600),(750,600)]
        for k,(c,(x,y)) in enumerate(zip(chips,pos)):
            t0=32.3+k*0.22
            if t>=t0:
                p=(t-t0)/0.28; ti=textimg(c,F(42,'ExtraBold'),WHITE,shadow=False)
                lay=Image.new('RGBA',(ti.width+30,86),(0,0,0,0)); d=ImageDraw.Draw(lay)
                d.rounded_rectangle((0,0,lay.width-1,85),43,fill=(10,27,52,215),outline=GOLD,width=3)
                lay.alpha_composite(ti,(15,43-ti.height//2))
                paste(base,lay,x,y,0.6+0.4*back(p),ease(p*1.5))

_st=None
def stamp_img():
    global _st
    if _st: return _st
    ti=textimg('NÃO É BEM ASSIM!',F(76,'Black'),WHITE,shadow=False)
    im=Image.new('RGBA',(ti.width+40,ti.height+30),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,im.width-1,im.height-1),18,fill=RED+(255,),outline=WHITE,width=5)
    im.alpha_composite(ti,(20,15)); _st=im; return im

# ---------- frame loop ----------
src=subprocess.Popen(['ffmpeg','-v','error','-i',D+'cut.mov','-vf',
    'scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,eq=contrast=1.06:saturation=1.12:gamma=0.98,colorbalance=rs=0.02:bs=-0.02',
    '-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
out=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-',
    '-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p',D+'video_noaudio.mp4'],stdin=subprocess.PIPE)
FS=1080*1920*3; n=0
grad=Image.new('L',(1,H_))
for y in range(H_): grad.putpixel((0,y),int(255*min(1,max(0,(y-0)/1))))
only=[float(x) for x in sys.argv[1:]]  # preview times
while True:
    buf=src.stdout.read(FS)
    if len(buf)<FS: break
    t=n/FPS; n+=1
    if only and not any(abs(t-x)<0.017 for x in only): continue
    fr=Image.frombuffer('RGB',(W_,H_),buf,'raw','RGB',0,1)
    sp=split_amount(t)
    z=zoom(t)*(1-0.06*sp)
    ax,ay=540,760
    dy=380*sp
    # affine: output (x,y) -> input ((x-ax)/z+ax, (y-ay-dy)/z+ay)
    vid=fr.transform((W_,H_),Image.AFFINE,(1/z,0,ax-ax/z,0,1/z,ay-(ay+dy)/z),resample=Image.BICUBIC)
    base=vid.convert('RGBA')
    if sp>0.001:
        bg=fr.resize((108,192)).filter(ImageFilter.GaussianBlur(8)).resize((W_,H_),Image.BILINEAR)
        bg=Image.blend(bg,Image.new('RGB',(W_,H_),NAVY),0.84).convert('RGBA')
        top=int(380+ 0*sp)
        m=Image.new('L',(W_,H_),0); dm=ImageDraw.Draw(m)
        seam=int(dy)+ (760-760)
        # mask: bg fully over area above video top (y<dy+? ) with feather
        vt=ay-(ay)*z+dy  # where input y=0 lands
        edge=int(dy+250)
        for y in range(0,min(H_,edge+120)):
            v=255 if y<edge else int(255*(1-(y-edge)/120))
            dm.line([(0,y),(W_,y)],fill=int(v*sp))
        base=Image.composite(bg,base,m)
    # top darkening gradient for legibility of titles
    shade=Image.new('RGBA',(W_,H_),(0,0,0,0)); ds=ImageDraw.Draw(shade)
    for y in range(0,700,6): ds.rectangle((0,y,W_,y+6),fill=(0,0,0,int(110*(1-y/700)*(1-sp))))
    for y in range(1150,H_,6): ds.rectangle((0,y,W_,y+6),fill=(0,0,0,int(90*((y-1150)/(H_-1150)))))
    base.alpha_composite(shade)
    overlays(base,t,sp)
    captions(base,t,1390+120*sp)
    # end CTA
    if t>=32.6:
        p=ease((t-32.6)/0.4)
        ti=textimg('Siga para mais dicas de aposentadoria',F(38,'ExtraBold'),NAVY,shadow=False)
        rrect(base,(540-ti.width//2-10,1700,540+ti.width//2+10,1790),45,GOLD+(255,),alpha=p)
        paste(base,ti,540,1745,1,p)
    rgb=base.convert('RGB')
    if only: rgb.save(D+f'prev_{t:.2f}.png'); continue
    out.stdin.write(rgb.tobytes())
out.stdin.close(); out.wait(); print('frames',n)
