"""Fixed text block over a finished video, sound copied. captiontext.py IN.mp4 OUT.mp4 spec.json
spec: {"lines":["Bro to Bro,","..."],"y":0.68,"size":112,"leading":0.93,"squeeze":0.84,"track":-3,"stroke":5,"color":"#FFFCC9","axes":[40,500,0]}; y = first baseline"""
import sys,json,subprocess,os,tempfile,cv2
from PIL import Image,ImageDraw
from fonts import font
src,out,sp=sys.argv[1:4];S=json.load(open(sp,encoding="utf-8"));c=cv2.VideoCapture(src);W,H=int(c.get(3)),int(c.get(4));c.release()
f=font(S.get("font","NewYork.ttf"),S.get("size",112));q=S.get("squeeze",.84);tr=S.get("track",-3)
if S.get("axes",[40,500,0]):
    try:f.set_variation_by_axes(S.get("axes",[40,500,0]))
    except (OSError,NotImplementedError,ValueError):pass
im=Image.new("RGBA",(round(W/q),H),(0,0,0,0));d=ImageDraw.Draw(im);step=S.get("size",112)*S.get("leading",.93);edge=S.get("edge","#17180C");ps=[]
for i,l in enumerate(S["lines"]):
    x=im.width*S.get("x",.5)-(sum(f.getlength(a+b)-f.getlength(b) for a,b in zip(l,l[1:]+" "))+tr*(len(l)-1))/2
    for a,b in zip(l,l[1:]+" "):ps.append(((x,S.get("y",.68)*H+i*step),a));x+=f.getlength(a+b)-f.getlength(b)+tr
for xy,a in ps:d.text(xy,a,edge,font=f,anchor="ls",stroke_width=S.get("stroke",5),stroke_fill=edge)
for xy,a in ps:d.text(xy,a,S.get("color","#FFFCC9"),font=f,anchor="ls")
im=im.resize((W,H),Image.LANCZOS)
b=im.getchannel("A").point(lambda v:255 if v>200 else 0).getbbox();print("text box",b,"of",W,H)
t=os.path.join(tempfile.mkdtemp(),"text.png");im.save(t)
subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-i",t,"-filter_complex","[0:v][1:v]overlay=format=auto,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]","-map","[v]","-map","0:a?","-c:v","libx264","-preset","slow","-crf","15","-c:a","copy","-movflags","+faststart",out],check=True);os.remove(t)
