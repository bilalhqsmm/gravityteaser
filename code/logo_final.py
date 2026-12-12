import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
S=4096; C=S//2; OUT=2048
K=S/2160
FONT="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
YEL=(255,222,40); GOLD=(255,200,40); CYAN=(110,235,255); MINT=(150,255,200); RED=(255,60,100); WHITE=(255,255,255); PINK=(255,80,200)
class Canvas:
    def __init__(s):
        s.acc=np.zeros((S,S,3),np.float32)
    def layer(s): 
        im=Image.new("RGB",(S,S),(0,0,0)); return im, ImageDraw.Draw(im)
    def add(s,im,glow=1.0,core=1.0):
        a=np.asarray(im,np.float32)
        for r,w in ((10*K,0.9),(30*K,0.7),(70*K,0.45)):
            s.acc+=np.asarray(im.filter(ImageFilter.GaussianBlur(r)),np.float32)*w*glow
        s.acc+=a*core
    def save(s,name):
        # subtle bg vignette
        y,x=np.mgrid[0:S,0:S]; d=np.sqrt((x-C)**2+(y-C)**2)/C
        bg=np.clip(1-d,0,1)[...,None]*np.array([14,12,30],np.float32)
        out=np.clip(s.acc+bg,0,255).astype(np.uint8)
        im=Image.fromarray(out).resize((OUT,OUT),Image.LANCZOS)
        D="/mnt/project-files/physics-payoff/logos/"
        im.save(D+name+"-2048.png")
        for z in (1080,800): im.resize((z,z),Image.LANCZOS).save(D+name+f"-{z}.png")
        return im
def arc(d,r,a0,a1,col,w):
    # angles in degrees, PIL: 0=right, clockwise
    d.arc([C-r,C-r,C+r,C+r],a0,a1,fill=col,width=w)
    for a in (a0,a1):
        t=math.radians(a); x=C+(r-w/2)*math.cos(t); y=C+(r-w/2)*math.sin(t)
        d.ellipse([x-w/2,y-w/2,x+w/2,y+w/2],fill=col)
def ball(cv,x,y,r,col=WHITE,glow=1.3):
    im,d=cv.layer(); d.ellipse([x-r,y-r,x+r,y+r],fill=col); cv.add(im,glow)
    im,d=cv.layer(); hr=r*0.35; d.ellipse([x-r*0.45-hr,y-r*0.45-hr,x-r*0.45+hr,y-r*0.45+hr],fill=(255,255,255)); cv.add(im,0.2,0.6)
def trail(cv,x,y0,y1,r,col):
    im,d=cv.layer(); n=60
    for i in range(n):
        t=i/(n-1); yy=y0+(y1-y0)*t; rr=r*(0.25+0.75*t); c=tuple(int(v*t*0.8) for v in col)
        d.ellipse([x-rr,yy-rr,x+rr,yy+rr],fill=c)
    cv.add(im,0.8)
def trophy(cv,cx,cy,s,col=GOLD,disc=True):
    if disc:
        im,d=cv.layer(); R=s*1.25
        d.ellipse([cx-R,cy-R,cx+R,cy+R],fill=(40,28,4)); cv.add(im,0.25)
        im,d=cv.layer(); d.ellipse([cx-R,cy-R,cx+R,cy+R],outline=col,width=int(s*0.06)); cv.add(im,0.6)
    im,d=cv.layer()
    cupw=s*0.62; top=cy-s*0.62; bot=cy+s*0.12
    d.chord([cx-cupw,top-cupw*0.9,cx+cupw,bot],0,180,fill=col)
    d.rectangle([cx-cupw,top,cx+cupw,top+s*0.12],fill=col)
    hw=int(s*0.1)
    d.arc([cx-cupw-s*0.32,top+s*0.05,cx-cupw+s*0.15,top+s*0.5],90,270,fill=col,width=hw)
    d.arc([cx+cupw-s*0.15,top+s*0.05,cx+cupw+s*0.32,top+s*0.5],270,90,fill=col,width=hw)
    d.rectangle([cx-s*0.1,bot-s*0.05,cx+s*0.1,cy+s*0.42],fill=col)
    d.rounded_rectangle([cx-s*0.36,cy+s*0.4,cx+s*0.36,cy+s*0.56],radius=int(s*0.05),fill=col)
    cv.add(im,0.3)
    im,d=cv.layer(); d.ellipse([cx-s*0.38,top+s*0.05,cx-s*0.2,top+s*0.23],fill=(255,250,220)); cv.add(im,0.3,0.5)


k=K
cv=Canvas()
im,d=cv.layer()
arc(d,int(800*k),-55,235,YEL,int(46*k))
arc(d,int(600*k),-20,290,MINT,int(46*k))
arc(d,int(400*k),-150,150,CYAN,int(46*k))
cv.add(im)
trophy(cv,C,C+int(10*k),210*k)
trail(cv,C+300*k,C-900*k,C-640*k,72*k,WHITE)
ball(cv,C+300*k,C-640*k,72*k)
cv.save("FINAL-gravity-teaser")
