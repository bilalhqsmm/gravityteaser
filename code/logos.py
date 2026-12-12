import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
S=2160; C=S//2; OUT=1080
FONT="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
YEL=(255,222,40); GOLD=(255,200,40); CYAN=(110,235,255); MINT=(150,255,200); RED=(255,60,100); WHITE=(255,255,255); PINK=(255,80,200)
class Canvas:
    def __init__(s):
        s.acc=np.zeros((S,S,3),np.float32)
    def layer(s): 
        im=Image.new("RGB",(S,S),(0,0,0)); return im, ImageDraw.Draw(im)
    def add(s,im,glow=1.0,core=1.0):
        a=np.asarray(im,np.float32)
        for r,w in ((10,0.9),(30,0.7),(70,0.45)):
            s.acc+=np.asarray(im.filter(ImageFilter.GaussianBlur(r)),np.float32)*w*glow
        s.acc+=a*core
    def save(s,name):
        # subtle bg vignette
        y,x=np.mgrid[0:S,0:S]; d=np.sqrt((x-C)**2+(y-C)**2)/C
        bg=np.clip(1-d,0,1)[...,None]*np.array([14,12,30],np.float32)
        out=np.clip(s.acc+bg,0,255).astype(np.uint8)
        im=Image.fromarray(out).resize((OUT,OUT),Image.LANCZOS)
        im.save(f"/mnt/project-files/physics-payoff/logos/{name}.png")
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
    im,d=cv.layer(); n=14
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

# A: rings + ball dropping through gap, trophy core
cv=Canvas()
im,d=cv.layer()
arc(d,800,-55,235,YEL,46)          # gap at top (-90 +-35)
arc(d,600,-20,290,MINT,46)
arc(d,400,-150,150,CYAN,46)
cv.add(im)
trophy(cv,C,C+10,210)
trail(cv,C+300,C-900,C-640,72,WHITE)
ball(cv,C+300,C-640,72)
cv.save("A-rings-ball-trophy")

# B: GT monogram with orbit + ball
cv=Canvas()
im,d=cv.layer()
arc(d,860,-60,250,CYAN,40)
cv.add(im)
im,d=cv.layer(); f=ImageFont.truetype(FONT,900)
d.text((C,C+20),"GT",font=f,fill=YEL,anchor="mm"); cv.add(im,0.55)
ball(cv,C+int(860*math.cos(math.radians(-75))),C+int(860*math.sin(math.radians(-75))),80)
cv.save("B-GT-monogram-orbit")

# C: big trophy core with two rings, red dead arc, ball entering
cv=Canvas()
im,d=cv.layer()
arc(d,820,-50,140,YEL,52)
arc(d,820,225,240,YEL,52)
arc(d,620,30,330,CYAN,52)
cv.add(im)
im,d=cv.layer(); arc(d,820,150,215,RED,52); cv.add(im)
trophy(cv,C,C,330)
ball(cv,C+int(620*math.cos(0)),C,64)
ball(cv,C+int(820*math.cos(math.radians(-70))),C+int(820*math.sin(math.radians(-70))),64,WHITE)
cv.save("C-trophy-core")

# D: minimal - one glowing ball with trail falling into a single ring gap
cv=Canvas()
im,d=cv.layer()
arc(d,760,-60,240,MINT,64)
cv.add(im)
im,d=cv.layer(); arc(d,470,120,420,PINK,56); cv.add(im)
trail(cv,C,C-980,C-180,150,YEL)
ball(cv,C,C-180,150,YEL,1.4)
cv.save("D-ball-drop-minimal")
