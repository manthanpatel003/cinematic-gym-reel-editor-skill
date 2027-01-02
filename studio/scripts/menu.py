"""Picture menu of the style library from your own finished reels. menu.py [OUT.jpg]
Tiles: config/style-menu.json. A tile is {"n","name","status","src","t"} (+"pick":"white" for a flash frame) or {"img","cell":[col,row,cols,rows]}."""
import sys,os,json,cv2,numpy as np
from PIL import Image,ImageDraw
from fonts import font
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..");C=json.load(open(R+"/config/style-menu.json"));X=os.path.expanduser
out=sys.argv[1] if len(sys.argv)>1 else R+"/output/style-menu.jpg"
COL={"built":(70,200,110),"ready":(80,160,255),"film":(250,180,60)};FB="Helvetica.ttc"
def frame(t):
    if "img" in t:
        im=cv2.imread(X(t["img"]))
        if "cell" in t:c,r,cs,rs=t["cell"];h,w=im.shape[0]//rs,im.shape[1]//cs;im=im[r*h:(r+1)*h,c*w:(c+1)*w]
        return im
    v=cv2.VideoCapture(X(t["src"]));f=round(t["t"]*v.get(5));best=None
    for k in (range(f-5,f+6) if t.get("pick")=="white" else [f]):
        v.set(1,max(k,0));ok,im=v.read()
        if ok and (best is None or (im>240).mean()>best[0]):best=((im>240).mean(),im)
    return best[1]
def fit(im,w,h):
    s=max(w/im.shape[1],h/im.shape[0]);im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA);y,x=(im.shape[0]-h)//2,(im.shape[1]-w)//2;return im[y:y+h,x:x+w]
T=[(t,frame(t)) for t in C["tiles"]];tall=[x for x in T if x[1].shape[0]>x[1].shape[1]];wide=[x for x in T if x[1].shape[0]<=x[1].shape[1]]
W=1440;LB=58;rows=[]
def band(items,cols,tw,th):
    for i in range(0,len(items),cols):
        row=Image.new("RGB",(W,th+LB),(14,14,16));d=ImageDraw.Draw(row)
        for j,(t,im) in enumerate(items[i:i+cols]):
            x=j*(W//cols);row.paste(Image.fromarray(fit(im,tw,th)[...,::-1]),(x+(W//cols-tw)//2,0))
            d.ellipse((x+8,th+10,x+22,th+24),fill=COL[t["status"]]);d.text((x+28,th+5),str(t["n"]),(255,255,255),font=font(FB,22))
            f=font(FB,15);nx=x+34+int(font(FB,22).getlength(str(t["n"])));cw=W//cols;words=t["name"].split();l1=[]
            while words and f.getlength(" ".join(l1+words[:1]))<cw-(nx-x)-8:l1.append(words.pop(0))
            d.text((nx,th+10)," ".join(l1),(225,225,225),font=f);d.text((x+8,th+32)," ".join(words),(225,225,225),font=f)
        rows.append(np.asarray(row))
band(tall,8,176,313);band(wide,4,352,198)
head=Image.new("RGB",(W,92),(14,14,16));d=ImageDraw.Draw(head);d.text((16,12),C["title"],(255,255,255),font=font(FB,34))
x=16
for k,s in (("built","Built in a reel"),("ready","Ready, not in a reel yet"),("film","Needs filming a certain way")):
    d.ellipse((x,62,x+14,76),fill=COL[k]);d.text((x+22,59),s,(200,200,200),font=font(FB,17));x+=60+int(font(FB,17).getlength(s))
foot=Image.new("RGB",(W,44),(14,14,16));ImageDraw.Draw(foot).text((16,10),C.get("foot",""),(170,170,170),font=font(FB,17))
cv2.imwrite(out,np.vstack([np.asarray(head)]+rows+[np.asarray(foot)])[...,::-1],[1,88]);print(out,len(T),"tiles")
