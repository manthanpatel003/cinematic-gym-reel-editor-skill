"""Fast-cut effects on a finished video: zoom punch, stutter, block glitch, negative hit, black gap, big labels. Sound copied.
fast.py IN.mp4 OUT.mp4|SHEET.jpg spec.json [t1,t2,...]   (times = stills only)
spec: {"punch":[t..],"punch_amount":0.08,"stutter":[[t,seconds]..],"glitch":[[t0,t1]..],"neg":[t..],"black":[[t0,t1]..],"dim":[[t0,t1,level]..],
       "labels":[{"text":"140 KG","at":0,"until":3,"x":0.5,"y":0.8,"h":0.09,"color":"#E8321C"}]}"""
import sys,json,subprocess,cv2,numpy as np
from PIL import Image,ImageDraw
from fonts import font
src,out,sp=sys.argv[1:4];S=json.load(open(sp));ts=[float(x) for x in sys.argv[4].split(",")] if len(sys.argv)>4 else None
c=cv2.VideoCapture(src);W,H=int(c.get(3)),int(c.get(4));FPS=c.get(5);c.release()
def label(l):
    im=Image.new("RGBA",(W,H),(0,0,0,0));f=font(l.get("font","Impact.ttf"),int(l.get("h",.09)*H));rgb=tuple(int(l.get("color","#FFFFFF").lstrip("#")[i:i+2],16) for i in(0,2,4))
    ImageDraw.Draw(im).text((l.get("x",.5)*W,l.get("y",.8)*H),l["text"],rgb+(255,),font=f,anchor="mm",stroke_width=max(3,int(H/270)),stroke_fill=(0,0,0,255))
    a=np.asarray(im,np.float32);return a[...,2::-1],a[...,3:]/255
L=[(l,*label(l)) for l in S.get("labels",[])];PA=S.get("punch_amount",.08)
def zoom(f,z):
    if z<=1.001:return f
    w,h=int(W/z)//2*2,int(H/z)//2*2;x,y=(W-w)//2,(H-h)//2;return cv2.resize(f[y:y+h,x:x+w],(W,H),interpolation=cv2.INTER_LINEAR)
def glitch(f,i):
    r=np.random.default_rng(i*7919);g=f.copy()
    for _ in range(r.integers(5,11)):
        y=int(r.integers(0,H-20));h=int(r.integers(H//60,H//7));dx=int(r.integers(-W//6,W//6));b=np.roll(f[y:y+h],dx,1);k=r.random()
        if k<.22:b=(b*.45+np.float32([[28,50,232]])*.55).astype(np.uint8)
        elif k<.38:b=(b*.5+np.float32([[190,200,60]])*.5).astype(np.uint8)
        elif k<.6:b=(b*.12).astype(np.uint8)
        g[y:y+h]=b
    d=int(r.integers(4,W//70));g[...,2]=np.roll(g[...,2],d,1);g[...,0]=np.roll(g[...,0],-d,1);return g
inr=lambda t,R:any(a<=t<b for a,b in R)
hold=[None,-1]
def fx(f,i):
    t=i/FPS
    if inr(t,S.get("black",[])):f=np.zeros_like(f)
    for d0,d1,*lv in S.get("dim",[]):
        if d0<=t<d1:f=np.clip(f*max(lv[0] if lv else .15,14/max(f.mean(),1)),0,255).astype(np.uint8)
    for a,d in S.get("stutter",[]):
        if a<=t<a+d:
            k=int((i-round(a*FPS))//3)
            if hold[1]!=(a,k):hold[0],hold[1]=f.copy(),(a,k)
            f=zoom(hold[0],1+.05*(k%2))
    z=1+sum(PA*np.exp(-(t-p)/.12) for p in S.get("punch",[]) if 0<=t-p<.6);f=zoom(f,z)
    if inr(t,S.get("glitch",[])):f=glitch(f,i)
    if any(0<=i-round(n*FPS)<2 for n in S.get("neg",[])):f=255-f
    for l,rgb,a in L:
        if l.get("at",0)<=t<l.get("until",1e9):f=np.clip(f*(1-a)+rgb*a,0,255).astype(np.uint8)
    return f
p=subprocess.Popen(["ffmpeg","-v","error","-i",src,"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
want=None if ts is None else {round(t*FPS):t for t in ts};R={};q=None
if ts is None:q=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",src,"-map","0:v","-map","1:a?","-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709","-c:v","libx264","-preset","veryfast","-crf","12","-c:a","copy",out],stdin=subprocess.PIPE)
i=0
while len(b:=p.stdout.read(W*H*3))==W*H*3:
    f=fx(np.frombuffer(b,np.uint8).reshape(H,W,3),i)
    if q:q.stdin.write(f.tobytes())
    elif i in want:R[i]=cv2.resize(f,(480,int(480*H/W)),interpolation=cv2.INTER_AREA)
    i+=1
    if want and i>max(want):p.kill();break
if q:q.stdin.close();assert q.wait()==0;print("frames",i)
else:
    T=[R[k] for k in sorted(R)];T+=[np.zeros_like(T[0])]*(-len(T)%4);cv2.imwrite(out,np.vstack([np.hstack(T[j:j+4]) for j in range(0,len(T),4)]),[1,88]);print("stills",len(R))
