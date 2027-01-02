"""Fixed text block over a finished video, sound copied. captiontext.py IN.mp4 OUT.mp4 spec.json
spec: {"lines":["Bro to Bro,","..."],"y":0.17,"size":104,"leading":1.0,"squeeze":0.86,"color":"#F7F0B4","font":"/path.ttf"}"""
import sys,json,subprocess,os,tempfile,cv2
from PIL import Image,ImageDraw,ImageFilter
from fonts import font
src,out,sp=sys.argv[1:4];S=json.load(open(sp,encoding="utf-8"));c=cv2.VideoCapture(src);W,H=int(c.get(3)),int(c.get(4));c.release()
f=font(S.get("font","Times New Roman Bold.ttf"),S.get("size",104));q=S.get("squeeze",.86)
im=Image.new("RGBA",(round(W/q),H),(0,0,0,0));sh=im.copy();step=S.get("size",104)*S.get("leading",1.0)
for i,l in enumerate(S["lines"]):
    p=(im.width/2,S.get("y",.17)*H+i*step)
    ImageDraw.Draw(sh).text((p[0]+3,p[1]+4),l,(0,0,0,255),font=f,anchor="ma",stroke_width=7,stroke_fill=(0,0,0,255))
    ImageDraw.Draw(im).text(p,l,S.get("color","#F7F0B4"),font=f,anchor="ma",stroke_width=3,stroke_fill=(12,12,6,255))
im=Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)),im).resize((W,H),Image.LANCZOS)
b=im.getchannel("A").point(lambda v:255 if v>200 else 0).getbbox();print("text box",b,"of",W,H)
t=os.path.join(tempfile.mkdtemp(),"text.png");im.save(t)
subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-i",t,"-filter_complex","[0:v][1:v]overlay=format=auto,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709[v]","-map","[v]","-map","0:a?","-c:v","libx264","-preset","slow","-crf","15","-c:a","copy","-movflags","+faststart",out],check=True);os.remove(t)
