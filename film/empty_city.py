"""The Empty City, Part I. Original 120s animated silent-voice film.
Render: .venv/bin/python film/empty_city.py
Procedural original art, articulated characters and synthesised non-vocal foley.
All temporary frames and PCM audio live in .cache, not in the repository.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from functools import lru_cache
from pathlib import Path
import math, random, subprocess, wave
import numpy as np
import imageio_ffmpeg

W,H,FPS=720,1280,30
CACHE=Path('.cache/empty-city');CACHE.mkdir(parents=True,exist_ok=True)
OUT=Path('exports');OUT.mkdir(exist_ok=True)
IVORY='#e3d9c4'; SKIN='#d5b396'; HAIR='#352e32'; COAT='#626b65'; INK='#232b35'
BLUE='#637e8c'; RED='#ee665c'; GOLD='#dbb77b'; MUTED='#9ca9ad'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
MONO='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
# The seven narrative sections retain the requested timing exactly.
SHOTS=[(0,5,'alarm'),(5,12,'bed'),(12,18,'kitchen'),(18,25,'mirror'),(25,30,'parents'),
       (30,39,'landing'),(39,50,'neighbor'),(50,57,'yard'),(57,66,'street'),(66,70,'echo'),
       (70,80,'square'),(80,85,'square_clock'),(85,95,'chalk'),(95,103,'return'),
       (103,109,'match'),(109,115,'notebook'),(115,120,'window')]
SUBS=[(7.1,10.9,'Почему так тихо?'),(19.4,21.5,'Мам? Ты дома?'),(22.5,24.6,'Мам! Пап!'),
      (33,36,'Эй? Кто-нибудь?'),(43,46.5,'Это не смешно.'),(61.4,65.5,'Эй! Здесь есть кто-нибудь?!'),
      (81.1,84.5,'Где все?'),(115.1,118.7,'Значит, сегодня я живу.\nЗавтра разберусь.')]

@lru_cache(None)
def font(s,b=False,mono=False):return ImageFont.truetype(MONO if mono else BOLD if b else FONT,s)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t
def rr(d,b,c,r=10,o=None,w=2):d.rounded_rectangle(tuple(round(v) for v in b),radius=r,fill=c,outline=o,width=w)
def line(d,pts,c,w=3):d.line(pts,fill=c,width=w,joint='curve')
def text(d,xy,s,size=24,c=IVORY,b=False,anchor='mm',mono=False):d.text(xy,s,font=font(size,b,mono),fill=c,anchor=anchor)
def mix(a,b,u):
 u=max(0,min(1,u));a=a.lstrip('#');b=b.lstrip('#')
 return '#'+''.join(f'{round(lerp(int(a[i:i+2],16),int(b[i:i+2],16),u)):02x}' for i in (0,2,4))
def sprite(im,pic,x,y,angle=0,scale=1,alpha=1):
 if scale!=1:pic=pic.resize((max(1,round(pic.width*scale)),max(1,round(pic.height*scale))),Image.Resampling.BICUBIC)
 if angle:pic=pic.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
 if alpha<1:
  pic=pic.copy();pic.putalpha(pic.getchannel('A').point(lambda v:round(v*max(0,alpha))))
 im.paste(pic,(round(x-pic.width/2),round(y-pic.height/2)),pic)

def gradient(top,bottom):
 a=np.array(tuple(bytes.fromhex(top.lstrip('#'))),dtype=float)
 b=np.array(tuple(bytes.fromhex(bottom.lstrip('#'))),dtype=float)
 v=np.linspace(0,1,H)[:,None,None]
 arr=np.repeat((a[None,None,:]*(1-v)+b[None,None,:]*v),W,axis=1).astype('uint8')
 return Image.fromarray(arr)

@lru_cache(None)
def glow(size,color):
 w,h=size;yy,xx=np.mgrid[:h,:w];z=np.exp(-(((xx-w/2)/(w*.32))**2+((yy-h/2)/(h*.32))**2)*1.8)
 col=tuple(bytes.fromhex(color.lstrip('#')));a=np.zeros((h,w,4),dtype=np.uint8)
 a[:,:,:3]=col;a[:,:,3]=(z*105).astype('uint8');return Image.fromarray(a)
def light(im,x,y,w=500,h=650,c=GOLD,alpha=1):sprite(im,glow((w,h),c),x,y,alpha=alpha)

@lru_cache(None)
def clock_digits(size=84):
 # Crisp seven-segment display, always frozen at 16:17.
 segs={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','8':'abcdefg','9':'abfgcd'}
 h=size;dw=int(h*.53);gap=int(h*.17);th=max(3,int(h*.075))
 pic=Image.new('RGBA',(dw*4+gap*4+20,h+20));d=ImageDraw.Draw(pic)
 x=6
 for k,ch in enumerate('1617'):
  if k==2:
   for yy in [h*.34,h*.69]:d.ellipse((x-2,yy,x+th,yy+th+2),fill=RED)
   x+=gap+th
  y=6;mid=y+h*.5
  for name,box in [('a',(x+th,y,x+dw-th,y+th)),('g',(x+th,mid-th/2,x+dw-th,mid+th/2)),('d',(x+th,y+h-th,x+dw-th,y+h)),('f',(x,y+th,x+th,mid-th)),('b',(x+dw-th,y+th,x+dw,mid-th)),('e',(x,mid+th,x+th,y+h-th)),('c',(x+dw-th,mid+th,x+dw,y+h-th))]:
   rr(d,box,RED if name in segs[ch] else '#3e2429',max(1,th//3))
  x+=dw+gap
 return pic.crop(pic.getbbox())

def digital(im,x,y,size=84,scale=1):
 pic=clock_digits(size);g=pic.filter(ImageFilter.GaussianBlur(9))
 sprite(im,g,x,y,scale=scale,alpha=.65);sprite(im,pic,x,y,scale=scale)

def analog(d,x,y,r=65,jerk=0):
 d.ellipse((x-r,y-r,x+r,y+r),fill='#b3b0a0',outline='#3d4245',width=5)
 d.ellipse((x-r+9,y-r+9,x+r-9,y+r-9),fill='#ded6be')
 for j in range(12):
  a=j*math.tau/12
  line(d,[(x+math.sin(a)*r*.77,y-math.cos(a)*r*.77),(x+math.sin(a)*r*.88,y-math.cos(a)*r*.88)],'#5b5e59',2)
 for a,length,width in [((4+17/60)*math.tau/12,r*.51,5),(17*math.tau/60,r*.76,3)]:
  line(d,[(x,y),(x+math.sin(a)*length,y-math.cos(a)*length)],'#343c40',width)
 a=(17+jerk)*math.tau/60;line(d,[(x,y),(x+math.sin(a)*r*.79,y-math.cos(a)*r*.79)],'#9d493f',2)
 d.ellipse((x-4,y-4,x+4,y+4),fill='#4e4c46')

def floor(d,y=790,c='#6b655d',grid=True):
 d.polygon([(0,y),(720,y),(720,H),(0,H)],fill=c)
 if grid:
  for x in range(-400,1200,170):line(d,[(360+(x-360)*.1,y),(x,H)],'#464748',2)
  for yy in [y+65,y+163,y+298,y+460]:line(d,[(0,yy),(720,yy)],'#505253',2)

def wall_window(d,box,warm=False):
 x,y,w,h=box
 rr(d,(x-10,y-10,x+w+10,y+h+10),'#373d43',3)
 d.rectangle((x,y,x+w,y+h),fill='#8397a0' if not warm else '#9c9d8b')
 # Unoccupied city silhouettes beyond the glass.
 for j in range(5):
  xx=x+j*w/5;hh=h*(.2+.09*(j%3))
  d.rectangle((xx,y+h-hh,xx+w*.19,y+h),fill='#586e7c')
  for k in range(2):d.rectangle((xx+7,y+h-hh+12+k*20,xx+14,y+h-hh+20+k*20),fill='#7f9194')
 line(d,[(x+w/2,y),(x+w/2,y+h)],'#464e50',9)
 line(d,[(x,y+h*.55),(x+w,y+h*.55)],'#464e50',8)


def sketches(d):
 for j,(x,y,w,h) in enumerate([(419,257,115,155),(559,303,95,130),(466,457,130,92)]):
  d.polygon([(x,y+3),(x+w,y),(x+w-3,y+h),(x+3,y+h+4)],fill='#bcb39b')
  d.rectangle((x+w*.4,y-3,x+w*.62,y+10),fill='#797761')
  # Architectural line studies, not arbitrary text.
  line(d,[(x+15,y+h-18),(x+w*.5,y+20),(x+w-15,y+h-18),(x+15,y+h-18)],'#817e71',2)
  line(d,[(x+25,y+h-18),(x+25,y+h*.6),(x+w*.7,y+h*.6),(x+w*.7,y+h-18)],'#817e71',1)


def head(d,x,y,s=1,t=0,look=0,worried=False):
 # Same 21-year-old Mark in every shot. Brown hair, no glasses.
 d.ellipse((x-39*s,y-46*s,x+39*s,y+45*s),fill=SKIN)
 d.ellipse((x-45*s,y-4*s,x-31*s,y+15*s),fill=SKIN)
 d.pieslice((x-44*s,y-58*s,x+40*s,y+15*s),180,355,fill=HAIR)
 d.polygon([(x-39*s,y-20*s),(x-21*s,y-42*s),(x+4*s,y-29*s),(x+35*s,y-37*s),(x+41*s,y-10*s),(x+32*s,y-52*s),(x-18*s,y-57*s)],fill=HAIR)
 blink=(t%4.3)>4.12
 for sg in [-1,1]:
  ex=x+(sg*16+look*5)*s;ey=y+1*s
  if blink:line(d,[(ex-5*s,ey),(ex+5*s,ey)],'#403b3c',max(1,round(2*s)))
  else:d.ellipse((ex-3*s,ey-4*s,ex+3*s,ey+4*s),fill='#343a3e')
  by=y-12*s
  line(d,[(ex-7*s,by-(sg*3*s if worried else 0)),(ex+6*s,by+(sg*3*s if worried else 0))],HAIR,max(1,round(2*s)))
 line(d,[(x+look*6*s,y+7*s),(x+(look*6+3)*s,y+16*s),(x+(look*6-2)*s,y+18*s)],'#af8b76',max(1,round(2*s)))
 line(d,[(x-6*s,y+29*s),(x+7*s,y+29*s+(2*s if worried else 0))],'#725c55',max(1,round(2*s)))


def mark(im,x,y,t=0,s=1,walk=0,run=False,look=0,worried=False,pose='stand',arm=None,coat=True,alpha=1):
 # Articulated limbs; x,y are the feet anchor. Walk is a phase, not an image flip.
 pic=Image.new('RGBA',(650,470));d=ImageDraw.Draw(pic)
 ox,oy=140,440;phase=walk
 stride=math.sin(phase)*(33 if run else 21) if pose not in ['stand','lean','write','sit'] else 0
 bob=abs(math.cos(phase))*(6 if run else 2) if stride else 0
 lean=12 if run else 0
 hip=(ox+lean,oy-161-bob)
 if pose=='sit':
  hips=(ox,oy-146);legs=[[(ox-19,oy-143),(ox+28,oy-95),(ox+33,oy-11)],[(ox+18,oy-143),(ox+74,oy-100),(ox+76,oy-12)]]
 else:
  legs=[]
  for sg in [-1,1]:
   foot=(ox+sg*stride+sg*20,oy-max(0,-sg*math.cos(phase))*15*(1 if stride else 0))
   knee=((hip[0]+foot[0])/2+sg*abs(stride)*.35,oy-82-bob)
   legs.append([(hip[0]+sg*14,hip[1]),knee,foot])
 for j,pts in enumerate(legs):
  line(d,pts,'#35404b' if j==0 else '#414d59',27)
  fx,fy=pts[-1];rr(d,(fx-15,fy-10,fx+27,fy+6),'#b5b3a9',7)
  line(d,[(fx-13,fy+3),(fx+25,fy+3)],'#52616a',3)
 torsox=ox+lean;top=oy-271-bob
 jacket=COAT if coat else '#9a9688'
 if pose=='lean':torsox-=10
 rr(d,(torsox-43,top,torsox+43,oy-145-bob),jacket,23)
 d.polygon([(torsox-22,top),(torsox,top+40),(torsox+22,top)],fill='#c1b8a1')
 line(d,[(torsox,top+40),(torsox,oy-150-bob)],'#404c4b',2)
 for sg in [-1,1]:
  shoulder=(torsox+sg*34,top+18)
  if arm and sg==1:
   target=(ox+arm[0],oy+arm[1]);elbow=((shoulder[0]+target[0])/2+12,(shoulder[1]+target[1])/2+12)
  elif pose=='write' and sg==1:
   target=(ox+96,oy-243+math.sin(t*10)*3);elbow=(ox+52,oy-214)
  elif pose=='sit':
   target=(ox+sg*34+36,oy-103);elbow=(ox+sg*43,oy-167)
  else:
   swing=math.sin(phase+math.pi)*(30 if run else 17) if stride else math.sin(t)*2
   target=(torsox+sg*(42+swing),top+125-abs(swing)*.4);elbow=(torsox+sg*(49+swing*.3),top+73)
  line(d,[shoulder,elbow,target],mix(jacket,'#26313a',.12 if sg<0 else 0),23)
  tx,ty=target;d.ellipse((tx-9,ty-6,tx+9,ty+15),fill=SKIN)
 rr(d,(torsox-13,top-19,torsox+13,top+6),SKIN,7)
 head(d,torsox,top-54,s=.95,t=t,look=look,worried=worried)
 # Character's local centre places feet at exact requested point.
 sd=ImageDraw.Draw(im,'RGBA');sd.ellipse((x-56*s,y-8*s,x+62*s,y+13*s),fill=(17,31,42,round(72*alpha)))
 sprite(im,pic,x+(325-ox)*s,y-205*s,scale=s,alpha=alpha)


def cup(d,x,y,s=1):
 rr(d,(x,y,x+45*s,y+48*s),'#b4a894',7)
 d.ellipse((x+34*s,y+10*s,x+61*s,y+37*s),outline='#b4a894',width=max(2,round(5*s)))
 d.ellipse((x+3*s,y-6*s,x+43*s,y+7*s),fill='#645144',outline='#c7baa2',width=2)


def openbook(d,x,y,w=190,h=106):
 d.polygon([(x,y+12),(x+w*.5,y+22),(x+w,y),(x+w,y+h),(x+w*.5,y+h+15),(x,y+h)],fill='#cfc0a0')
 line(d,[(x+w*.5,y+22),(x+w*.5,y+h+15)],'#8a7967',2)
 for j in range(5):
  line(d,[(x+14,y+33+j*13),(x+w*.44,y+41+j*13)],'#94866e',1)
  line(d,[(x+w*.57,y+34+j*13),(x+w-12,y+20+j*13)],'#94866e',1)


def kettle(d,x,y,s=1):
 d.ellipse((x,y,x+90*s,y+66*s),fill='#7e8588',outline='#b0b1a7',width=2)
 d.polygon([(x+76*s,y+15*s),(x+115*s,y-4*s),(x+98*s,y+42*s)],fill='#8e9592')
 d.arc((x+12*s,y-37*s,x+73*s,y+22*s),180,360,fill='#2d353a',width=max(3,round(8*s)))
 rr(d,(x+21*s,y-4*s,x+66*s,y+6*s),'#a0a49d',4)


def building(d,box,c='#536675',windows=True,door=False):
 x,y,w,h=box;d.rectangle((x,y,x+w,y+h),fill=c)
 d.polygon([(x,y),(x+20,y-18),(x+w+15,y-18),(x+w,y)],fill=mix(c,'#a6b3b7',.15))
 d.rectangle((x+w-15,y,x+w,y+h),fill=mix(c,'#243743',.25))
 if windows:
  for row in range(int((h-35)//77)):
   for col in range(max(1,int(w//62))):
    wx=x+17+col*62;wy=y+30+row*77
    d.rectangle((wx,wy,wx+27,wy+39),fill='#334754')
    line(d,[(wx-3,wy+41),(wx+31,wy+41)],mix(c,'#d4d7c9',.35),3)
    line(d,[(wx+12,wy),(wx+12,wy+39)],'#647986',2)
 if door:rr(d,(x+w*.35,y+h-113,x+w*.67,y+h),'#2a3c48',3)


def clouds(d,t,alpha=False):
 for j in range(4):
  x=((j*231+t*2)%1080)-150;y=65+j%2*18
  d.ellipse((x,y,x+220,y+20),fill='#7c9099')


def car(d,x,y,s=1,open_door=False):
 d.ellipse((x-4,y+56*s,x+179*s,y+81*s),fill='#3f505b')
 rr(d,(x,y,x+180*s,y+65*s),'#8b9495',18)
 d.polygon([(x+29*s,y+4*s),(x+55*s,y-37*s),(x+129*s,y-37*s),(x+156*s,y+4*s)],fill='#829396')
 d.polygon([(x+50*s,y),(x+64*s,y-28*s),(x+117*s,y-28*s),(x+140*s,y)],fill='#344d60')
 for xx in [x+34*s,x+147*s]:d.ellipse((xx-18*s,y+46*s,xx+18*s,y+82*s),fill='#293c49',outline='#80909a',width=3)
 if open_door:
  d.polygon([(x+90*s,y+6*s),(x+154*s,y+26*s),(x+148*s,y+106*s),(x+90*s,y+65*s)],fill='#9aa3a1',outline='#566c78',width=3)
  d.polygon([(x+96*s,y+13*s),(x+147*s,y+32*s),(x+144*s,y+57*s),(x+96*s,y+37*s)],fill='#344b5b')


def bicycle(d,x,y,s=1):
 for xx in [x,x+106*s]:d.ellipse((xx-35*s,y-35*s,xx+35*s,y+35*s),outline='#344752',width=max(2,round(5*s)))
 a=(x,y);b=(x+49*s,y-42*s);c=(x+56*s,y);e=(x+91*s,y-49*s);f=(x+106*s,y)
 for aa,bb in [(a,b),(b,c),(c,a),(b,e),(e,c),(e,f)]:line(d,[aa,bb],'#a3937d',max(2,round(4*s)))
 line(d,[(x+89*s,y-49*s),(x+86*s,y-73*s),(x+102*s,y-76*s)],'#3a4851',4)
 line(d,[(x+38*s,y-50*s),(x+62*s,y-50*s)],'#3a4851',6)


def pigeon(d,x,y,t,s=1,fly=False):
 d.ellipse((x-15*s,y-8*s,x+16*s,y+9*s),fill='#71808b')
 d.ellipse((x+7*s,y-19*s,x+23*s,y-3*s),fill='#8f9c9e')
 d.polygon([(x+21*s,y-13*s),(x+31*s,y-10*s),(x+22*s,y-7*s)],fill='#b8b09a')
 if fly:
  lift=math.sin(t*15)*25*s
  d.polygon([(x-6*s,y),(x-32*s,y-20*s-lift),(x+10*s,y-7*s)],fill='#4c626f')
 else:
  for sg in [-1,1]:line(d,[(x+sg*6*s,y+8*s),(x+sg*7*s+math.sin(t*3)*2,y+17*s)],'#bd9a81',max(1,round(2*s)))


@lru_cache(None)
def background(name):
 warm=name in ['alarm','bed','kitchen','mirror','parents','match','notebook','window']
 im=gradient('#514d49' if warm else '#748994','#343b42' if warm else '#394d5d');d=ImageDraw.Draw(im)
 if name=='alarm':
  d.rectangle((0,0,720,1280),fill='#39383b')
  wall_window(d,(435,170,206,360),True)
  d.polygon([(0,792),(520,672),(760,850),(200,1075)],fill='#827361')
  d.polygon([(200,1075),(760,850),(760,1240),(200,1280)],fill='#544c45')
  openbook(d,-70,757,280,140)
  rr(d,(73,476,647,753),'#24292f',32,o='#6d6d65',w=3)
  rr(d,(99,510,622,707),'#191d25',15)
  d.ellipse((452,756,597,815),fill='#a69a81');cup(d,481,716,.7)
 elif name=='bed':
  floor(d,822,'#5e5b53');wall_window(d,(64,215,224,402),True);sketches(d)
  d.polygon([(59,624),(291,624),(610,1279),(0,1279)],fill='#8b8772')
  rr(d,(126,671,659,1114),'#423d3e',23)
  d.polygon([(153,689),(602,689),(671,1088),(106,1088)],fill='#8c8c7b')
  rr(d,(252,684,505,821),'#c2b698',24)
  d.rectangle((73,835,175,1008),fill='#766554')
  analog(d,589,181,50)
 elif name in ['kitchen','match']:
  floor(d,828,'#615b53');wall_window(d,(69,246,214,338),True)
  d.rectangle((378,260,720,681),fill='#777365')
  for x in [396,556]:
   rr(d,(x,285,x+140,510),'#88816d',5,o='#5f625a');line(d,[(x+113,379),(x+113,414)],'#3c4848',5)
  d.polygon([(375,682),(720,682),(720,754),(375,720)],fill='#4c514d')
  d.rectangle((420,724,720,942),fill='#67695c')
  d.polygon([(49,791),(487,753),(651,1001),(102,1087)],fill='#957c5d')
  d.polygon([(102,1087),(651,1001),(651,1038),(102,1125)],fill='#665545')
  for x,y in [(114,1114),(583,1041)]:line(d,[(x,y),(x-4,1280)],'#483f3c',20)
  cup(d,178,805,1.1);openbook(d,286,837,200,118)
  line(d,[(216,962),(353,900)],'#715246',8);d.polygon([(344,901),(370,877),(370,899),(355,909)],fill='#434343')
  analog(d,558,181,57)
 elif name=='mirror':
  for x in range(0,720,120):line(d,[(x,0),(x,1120)],'#696e68',2)
  for y in range(120,1120,120):line(d,[(0,y),(720,y)],'#666c66',2)
  rr(d,(153,206,587,785),'#3a464b',24,o='#999d8e',w=7)
  d.polygon([(172,229),(567,229),(567,758),(172,758)],fill='#62727a')
  d.polygon([(172,650),(450,229),(516,229),(180,758)],fill='#71818a')
  d.ellipse((67,856,660,1076),fill='#adae9c',outline='#d4d0b5',width=5)
  d.ellipse((124,875,601,1020),fill='#667773')
  line(d,[(348,884),(348,806),(421,806)],'#aeb8ad',20)
  rr(d,(404,799,438,820),'#c2c5b4',5)
 elif name=='parents':
  floor(d,830,'#69675e')
  rr(d,(211,190,647,965),'#363e43',6,o='#939182',w=8)
  d.rectangle((228,207,630,944),fill='#777b70')
  rr(d,(286,614,631,840),'#a3a08a',15)
  d.polygon([(277,653),(614,653),(638,827),(264,827)],fill='#b8b09a')
  rr(d,(388,608,566,668),'#d0c4a8',17)
  d.rectangle((261,327,432,561),fill='#414b4d')
  for x in [287,338,387]:line(d,[(x,353),(x+9,471)],'#8a8e80',18)
  d.polygon([(263,326),(339,342),(339,559),(263,560)],fill='#8b8979')
 elif name=='landing':
  floor(d,788,'#626c6c');d.polygon([(0,0),(250,173),(250,800),(0,1280)],fill='#5c686a')
  for x in [294,527]:
   rr(d,(x,282,x+163,834),'#303e49',5,o='#95a19a',w=6)
   rr(d,(x+16,299,x+145,817),'#5d6865',3)
   text(d,(x+81,375),'24' if x==294 else '25',23,'#b8b6a2')
   d.ellipse((x+125,573,x+136,584),fill='#bfb18a')
  d.polygon([(532,299),(627,342),(627,786),(532,817)],fill='#3c484c')
  # Stairwell rail and steps remain intact.
  for j in range(7):line(d,[(0,900+j*39),(190,874+j*42)],'#909a97',5)
  line(d,[(50,930),(234,829)],'#283b48',10)
  for j in range(4):line(d,[(60+j*43,916-j*23),(60+j*43,1093-j*23)],'#334753',5)
  rr(d,(410,903,510,986),'#8d7c67',15)
  d.arc((424,878,492,936),180,360,fill='#8d7c67',width=7)
  for j in range(3):
   x=554+j*22;y=1001+j%2*16
   d.ellipse((x-8,y-8,x+8,y+8),outline='#c5bd9b',width=3)
   line(d,[(x+7,y),(x+25,y+10),(x+25,y+18)],'#c5bd9b',3)
 elif name=='neighbor':
  floor(d,878,'#5b615d');d.rectangle((0,0,720,878),fill='#59615e')
  rr(d,(73,278,442,600),'#2b343c',22,o='#7c817a',w=8)
  rr(d,(105,308,411,551),'#8a9595',14)
  line(d,[(129,608),(394,608)],'#2b3238',23)
  d.rectangle((64,628,450,792),fill='#756c5c')
  d.rectangle((506,431,720,815),fill='#76817a')
  d.rectangle((487,426,720,451),fill='#343f44');kettle(d,552,354,1.05)
  # Empty chair and a child's rabbit toy.
  rr(d,(415,851,607,893),'#8e7e65',10)
  for x in [431,584]:line(d,[(x,885),(x,1118)],'#6f6658',12)
  rr(d,(430,716,592,851),'#93846d',15)
  d.ellipse((470,765,551,850),fill='#b9ab92')
  d.ellipse((486,724,542,787),fill='#c5b9a1')
  rr(d,(489,680,507,748),'#c5b9a1',8);rr(d,(522,678,539,746),'#c5b9a1',8)
  for x in [503,525]:d.ellipse((x-2,751,x+2,755),fill='#5b5e57')
 elif name in ['yard','street','echo','square','square_clock','return','window']:
  # Layered, human-free urban environment.
  d.rectangle((0,0,720,665),fill='#899ca3')
  for j in range(6):building(d,(j*150-80,301+(j%3)*45,147,455),'#728793')
  if name in ['yard']:
   building(d,(-50,124,233,688),'#607785');building(d,(544,198,250,632),'#677d86')
   floor(d,774,'#617581',False)
   d.polygon([(0,971),(720,861),(720,1133),(0,1235)],fill='#74848a')
   car(d,469,841,.9,True)
   bicycle(d,389,1060,.79)
  elif name in ['square','square_clock','window']:
   building(d,(-26,196,223,568),'#5b7482',door=True)
   building(d,(535,240,226,525),'#657d87',door=True)
   building(d,(228,270,264,428),'#6a8189')
   floor(d,716,'#738791')
   # Cafe remains open but completely unstaffed.
   d.rectangle((15,632,195,779),fill='#344e60')
   for x in [27,107]:d.rectangle((x,645,x+70,758),fill='#8d9a96')
   d.polygon([(5,626),(196,626),(210,668),(0,668)],fill='#9a8d79')
   text(d,(98,602),'КОФЕ',25,'#d4c7a4',True)
   # Frozen advertisement.
   rr(d,(514,388,710,536),'#294350',6,o='#90a1a6',w=3)
   text(d,(610,438),'СКОРО',25,'#bcafa0',True);text(d,(610,482),'НОВАЯ КОЛЛЕКЦИЯ',9,'#a7b1b0')
   # Dry fountain basin, no water effects.
   d.ellipse((193,808,566,976),fill='#4c6473',outline='#9ea9a6',width=7)
   d.ellipse((210,819,550,947),fill='#657b84')
   d.polygon([(347,872),(375,872),(367,759),(356,759)],fill='#9ca6a1')
   d.ellipse((310,739,414,776),fill='#98a39e')
   for x in [598,646]:
    d.ellipse((x-18,801,x+18,817),fill='#4b626e');line(d,[(x,810),(x,852)],'#405865',5)
  else:
   floor(d,747,'#617582',False)
   d.polygon([(266,676),(480,676),(720,1280),(0,1280)],fill='#465e70')
   for j in range(5):
    yy=795+j*88;d.polygon([(359,yy),(371,yy),(377,yy+38),(361,yy+38)],fill='#9caaac')
   building(d,(-60,127,270,780),'#526d7c',True,True)
   building(d,(551,173,234,722),'#607989',True,True)
   # An empty bus. Seats, not passengers, fill its windows.
   rr(d,(295,568,674,851),'#788e91',21,o='#a4b3b0',w=4)
   for j in range(5):
    xx=314+j*66
    rr(d,(xx,591,xx+55,717),'#344e62',5)
    rr(d,(xx+10,662,xx+41,705),'#6e7d80',7)
    line(d,[(xx+12,707),(xx+12,715)],'#94a19d',3)
   line(d,[(306,740),(662,740)],'#9caca7',4)
   for xx in [359,598]:d.ellipse((xx-25,821,xx+25,873),fill='#2c4355',outline='#82959b',width=4)
   # Traffic signal still cycles independently of frozen clocks.
   line(d,[(257,410),(257,786)],'#344f60',10)
   rr(d,(231,363,282,529),'#344653',13)
   for yy in [391,445,499]:d.ellipse((243,yy-12,269,yy+12),fill='#4f5e64')
 return im


def phone(d,x,y,s=1,angle=0):
 rr(d,(x,y,x+61*s,y+112*s),'#242c33',9,o='#858a82',w=2)
 rr(d,(x+6*s,y+8*s,x+55*s,y+102*s),'#151c24',5)


def flame(im,x,y,t,size=1,alpha=1):
 light(im,x,y,390,490,'#f4b26a',alpha*.7)
 d=ImageDraw.Draw(im)
 line(d,[(x,y+17*size),(x+11*size,y+104*size)],'#b19265',max(2,round(5*size)))
 dy=math.sin(t*19)*3*size
 d.polygon([(x,y+21*size),(x-12*size,y),(x+dy,y-38*size),(x+13*size,y+2*size)],fill='#e5a44b')
 d.ellipse((x-6*size,y-10*size,x+7*size,y+19*size),fill='#ffe1a0')


def doorway(im,t,parents=True):
 d=ImageDraw.Draw(im);u=ease(t/1.1)
 hinge=220;right=lerp(610,285,u)
 d.polygon([(hinge,204),(right,223+u*72),(right,933-u*90),(hinge,951)],fill='#747566',outline='#a29b83',width=4)
 d.ellipse((right-29,607-u*7,right-19,618-u*7),fill='#b7ac87')


def shot(name,t,dur):
 bgname='kitchen' if name=='match' else 'street' if name in ['echo','return'] else 'square' if name in ['square_clock','window'] else name
 if name in ['chalk','notebook']:bgname='kitchen' # replaced below
 im=background(bgname).copy();d=ImageDraw.Draw(im)
 if name=='alarm':
  digital(im,358,610,140)
  if t<3.6:
   text(d,(360,259),'ПУСТОЙ ГОРОД',34,IVORY,True)
   text(d,(360,310),'ЧАСТЬ ПЕРВАЯ',14,'#b7ada0')
  light(im,488,432,550,900,'#c3b17a',.55)
 elif name=='bed':
  # Mark wakes, raises his head and brings an unlit phone into view.
  rise=ease((t-.3)/1.7);hx=367;hy=784-rise*74
  rr(d,(302,hy+25,438,961),'#969388',25)
  head(d,hx,hy-36,1.23,t,worried=t>3)
  d.polygon([(146,866),(613,835),(663,1090),(103,1090)],fill='#6a7874')
  for j in range(5):line(d,[(173+j*87,879),(155+j*96,1085)],'#7e8a7e',2)
  arm=ease((t-2.3)/1.6)
  line(d,[(429,875),(477,lerp(900,788,arm)),(497,lerp(922,713,arm))],SKIN,22)
  phone(d,471,lerp(899,614,arm),.88)
  if t>4.5:
   # Finger taps make the dead screen visible without a UI symbol.
   xx=465+math.sin(t*16)*5;line(d,[(426,805),(xx,724)],SKIN,12)
  light(im,176,515,600,1000,'#c4b47e',.42)
 elif name=='kitchen':
  mark(im,lerp(78,306,ease(t/4)),1082,t,.98,t*5.3,look=.5,worried=True,coat=False,pose='walk')
  # A brush rolls barely a few pixels; everything otherwise looks abandoned.
  light(im,190,483,500,800,'#c7b17c',.4)
 elif name=='mirror':
  # Reflection is confined to the mirror; nobody else ever appears.
  rr(d,(261,573,503,757),'#97958a',38)
  head(d,381,507,1.7,t,look=math.sin(t*.6)*.25,worried=True)
  u=ease((t-.3)/.8)
  for j in range(4):
   x=416+j*4+math.sin(t*31+j)*1.5
   for k in range(5):
    yy=822+((t*250+k*35+j*11)%144)
    if t>1 or k%2==0:line(d,[(x,yy),(x+1,yy+13*u)],'#b7c8bf',2)
  # Hands lift to his face, then fall back toward the basin.
  wash=math.sin(min(1,max(0,(t-.8)/2))*math.pi)
  for sg in [-1,1]:
   xx=381+sg*lerp(94,57,wash);yy=lerp(727,558,wash)
   d.ellipse((xx-16,yy-24,xx+16,yy+24),fill=SKIN)
 elif name=='parents':
  doorway(im,t)
  mark(im,135,1088,t,1.1,look=1,worried=True,coat=False,pose='stand',arm=(85,-248))
  analog(d,110,258,53)
  if t>3.15:
   im=gradient('#6c7068','#303e45');d=ImageDraw.Draw(im)
   jerk=.8*math.sin((t-3.15)*18)*max(0,1-(t-3.15)/.65)
   analog(d,360,555,176,jerk=jerk)
   digital(im,360,869,57)
 elif name=='landing':
  x=lerp(279,403,ease(t/5));mark(im,x,1124,t,.9,t*5.7,pose='walk' if t<5 else 'stand',look=1,worried=True)
  # A loose neighbour door slowly swings, without revealing a person.
  right=lerp(627,600,.5+.5*math.sin(t*.6))
  d=ImageDraw.Draw(im);d.polygon([(532,299),(right,342),(right,786),(532,817)],fill='#34444f')
 elif name=='neighbor':
  # Moving television snow, not a static thumbnail.
  rng=np.random.default_rng(13+int(t*12));arr=rng.integers(52,150,(73,102),dtype=np.uint8)
  snow=Image.fromarray(np.repeat(arr[:,:,None],3,axis=2)).resize((304,241),Image.Resampling.NEAREST)
  im.paste(snow,(106,309));d=ImageDraw.Draw(im)
  for j in range(8):
   yy=314+((j*30+t*24)%232);line(d,[(110,yy),(406,yy)],'#52636b',2)
  mark(im,lerp(81,195,ease(t/2)) if t<7 else lerp(195,-130,ease((t-7)/4)),1211,t,1.15,t*7,pose='stand' if 2<t<7 else 'walk',look=1,worried=True)
 elif name=='yard':
  clouds(d,t)
  # Swing pivot and physically coherent chain motion.
  line(d,[(153,581),(99,897)],'#3e5967',10);line(d,[(459,581),(516,897)],'#3e5967',10)
  line(d,[(150,575),(461,575)],'#7e9294',12)
  a=math.sin(t*1.8)*.13
  x=304+math.sin(a)*236;y=591+math.cos(a)*236
  for sg in [-1,1]:line(d,[(304+sg*45,591),(x+sg*45,y)],'#bcc0b0',3)
  rr(d,(x-58,y,x+58,y+17),'#897d67',5)
  mark(im,lerp(93,328,ease(t/7)),1101,t,.68,t*6,pose='walk',look=math.sin(t)*.8,worried=True)
  # Loose papers respond to wind.
  x=545+math.sin(t*1.6)*15;d.polygon([(x,1074),(x+48,1067),(x+41,1091),(x-5,1095)],fill='#abb7b1')
 elif name in ['street','echo']:
  clouds(d,t)
  # Traffic lights still work: only the clocks are frozen.
  active=int(t/2)%3
  for j,yy in enumerate([391,445,499]):d.ellipse((243,yy-12,269,yy+12),fill=['#ba6758','#c8ac6b','#729783'][j] if j==active else '#4f5e64')
  if name=='street':
   mark(im,lerp(134,367,ease(t/5)),1121,t,.95,t*5.1,pose='walk' if t<5 else 'stand',look=math.sin(t*.7),worried=True,arm=(70,-192) if t>3 else None)
   # Newspaper moves from the pavement into his hand, then crumples.
   u=ease((t-2.4)/2.1);p=Image.new('RGBA',(158,109));pd=ImageDraw.Draw(p)
   rr(pd,(0,0,157,108),'#c0bca5',2)
   text(pd,(78,20),'06.12.2026',12,'#5e6462',True)
   for j in range(5):line(pd,[(10,39+j*12),(146-(j%2)*17,39+j*12)],'#858b7d',3 if j==0 else 1)
   if t>6:p=p.resize((round(158*(1-.6*ease((t-6)/1.4))),90))
   sprite(im,p,lerp(465,432,u),lerp(1116,925,u),lerp(-10,15,u),.8)
  else:
   mark(im,355,1124,t,.84,look=-1,worried=True)
   # Open entrance door slams shut at the end of the echo.
   u=ease((t-1.2)/.35);x=lerp(143,186,u)
   d=ImageDraw.Draw(im);d.polygon([(67,794),(x,817-u*20),(x,890),(67,900)],fill='#354654',outline='#6a7d86',width=2)
 elif name in ['square','square_clock','window']:
  if name=='square':
   clouds(d,t)
   # He runs in, stops, and slowly searches the enormous square.
   x=lerp(85,360,ease(t/4.6))
   mark(im,x,1125,t,.66,t*10,run=t<4.5,pose='walk' if t<4.5 else 'stand',look=math.sin(t*1.5),worried=True)
   for j in range(5):pigeon(d,421+j*45+math.sin(t*.6+j)*13,1014+j%2*35,t+j,.62)
   analog(d,359,434,51)
  elif name=='square_clock':
   # Tighter clock composition, cut directly from the plaza.
   im=gradient('#697f8d','#425968');d=ImageDraw.Draw(im)
   for x in range(0,721,120):line(d,[(x,0),(x,1020)],'#5c7180',2)
   rr(d,(140,228,580,775),'#8e9996',8,o='#bac0af',w=5)
   analog(d,360,451,163)
   digital(im,360,698,49)
   mark(im,360,1166,t,.61,look=math.sin(t),worried=True)
  else:
   # Looking through glass: city outside, Mark and clock reflected inside.
   for j in range(3):pigeon(d,470+j*40,1030,t+j,.5)
   im=Image.blend(im,Image.new('RGB',(W,H),'#15232f'),.34)
   d=ImageDraw.Draw(im)
   # Faint reflection rather than a second person outside.
   pic=Image.new('RGBA',(W,H));pd=ImageDraw.Draw(pic)
   rr(pd,(190,632,530,1200),'#59625d',75)
   head(pd,362,585,2.05,t,look=-.3,worried=True)
   analog(pd,568,354,69)
   sprite(im,pic,360,640,alpha=.46)
   d=ImageDraw.Draw(im)
   line(d,[(86,106),(86,1210)],'#223540',23);line(d,[(88,949),(708,949)],'#253a45',17)
   line(d,[(109,235),(511,1140)],'#708b95',2)
   if t<3.2:
    line(d,[(547,1220),(498,1002)],'#434e4c',42)
    d.ellipse((487,989,509,1014),fill='#ac8f78')
    flame(im,486,949,t,.5,1-ease((t-2.7)/.5))
   if t>3.3:im=Image.blend(im,Image.new('RGB',(W,H),'#070e16'),ease((t-3.3)/.75))
   if t>4.05:digital(im,360,645,98,scale=ease((t-4.05)/.4))
 elif name=='chalk':
  im=gradient('#788991','#425767');d=ImageDraw.Draw(im)
  # Side wall and the kerb bring the composition close enough to see his hand.
  d.rectangle((0,241,720,872),fill='#657985')
  for yy in [394,559,724]:line(d,[(0,yy),(720,yy)],'#5e707d',2)
  for xx in [200,450,690]:line(d,[(xx,241),(xx,869)],'#607482',2)
  d.polygon([(0,875),(720,828),(720,941),(0,991)],fill='#8f9d9f')
  d.polygon([(0,991),(720,941),(720,1280),(0,1280)],fill='#4f6778')
  if t<2.8:
   mark(im,224,1162,t,1.2,pose='sit',look=1,worried=True)
   # Chalk within reach.
   rr(d,(361,1038,388,1047),'#d9dfc9',3)
  else:
   reveal=ease((t-3)/2.6);opacity=1-ease((t-7.1)/.85)
   arm=None
   mx=lerp(242,330,reveal)
   if t<6.8:
    xx=402+font(42).getlength('Я здесь')*reveal;yy=744+math.sin(t*19)*6
    arm=((xx-mx)/1.22,(yy-1140)/1.22)
   elif t<8.2:
    xx=lerp(404,623,ease((t-6.8)/1.3));yy=750
    arm=((xx-mx)/1.22,(yy-1140)/1.22)
   letters=Image.new('RGBA',(300,90));ld=ImageDraw.Draw(letters)
   text(ld,(8,43),'Я здесь',42,'#d2d9c5',anchor='lm')
   mask=Image.new('L',letters.size);ImageDraw.Draw(mask).rectangle((0,0,round((font(42).getlength('Я здесь')+12)*reveal),90),fill=round(opacity*220))
   letters.putalpha(ImageChops.multiply(letters.getchannel('A'),mask))
   im.paste(letters,(402,700),letters)
   mark(im,mx,1140,t,1.22,pose='stand',arm=arm,look=1 if t<7.6 else -1,worried=True)
   if t<6.8:line(ImageDraw.Draw(im),[(xx+3,yy),(xx+7,yy-9)],'#dce0cd',4)
 elif name=='return':
  if t<4.2:
   mark(im,360,1162,t,1.16,t*13,run=True,pose='walk',look=-.2,worried=True)
   # Parallax street motion is separate from the articulated running cycle.
   for j in range(4):
    x=((j*230-t*137)%1000)-130
    line(d,[(x,1091),(x+40,1088)],'#718793',2)
  else:
   im=background('landing').copy();d=ImageDraw.Draw(im)
   rr(d,(56,153,675,1092),'#36464d',12,o='#8b9894',w=7)
   shut=ease((t-4.2)/.5)
   d.polygon([(74,171),(lerp(241,655,shut),181),(lerp(241,655,shut),1069),(74,1074)],fill='#68706a')
   for yy in [490,556,622]:
    rr(d,(516,yy,603,yy+21),'#a29d87',4)
    line(d,[(529,yy+8),(lerp(538,587,ease((t-5.1-(yy-490)/160)/.32)),yy+8)],'#d0c6ab',6)
   mark(im,302,1191,t,1.22,pose='lean',look=-.3,worried=True)
 elif name=='match':
  im=Image.blend(im,Image.new('RGB',(W,H),'#0a1420'),.79)
  mark(im,207,1182,t,1.23,pose='stand',look=1,worried=True,arm=(-66,-285) if t<1.6 else (118,-235))
  im=Image.blend(im,Image.new('RGB',(W,H),'#0a1420'),.55 if t<1.6 else .22)
  d=ImageDraw.Draw(im)
  rr(d,(104,800,151,871),'#696f68',3);line(d,[(125,815),(125,842)],'#aca68e',8)
  if t>=1.6:
   flame(im,352,805,t,.9,ease((t-1.6)/.16))
  rr(d,(407,905,618,1046),'#a28e6b',8,o='#c2aa80',w=3)
  line(d,[(426,916),(426,1035)],'#6c5b48',4)
 elif name=='notebook':
  im=gradient('#211f23','#0b1520');light(im,243,667,900,1200,'#d8a35f',.8);d=ImageDraw.Draw(im)
  d.polygon([(83,309),(622,333),(665,1108),(55,1091)],fill='#61503e')
  d.polygon([(96,324),(607,348),(646,1087),(72,1068)],fill='#c6b38c')
  for j in range(12):line(d,[(114,425+j*49),(600,440+j*49)],'#a89677',1)
  line(d,[(155,350),(146,1057)],'#ae8c70',2)
  entries=[('1. Не паниковать.',474),('2. Вода.',560),('3. Еда.',646),('4. Каждый день',732),('   выходить.',783),('5. Я не один?',878)]
  writing=max(0,min(1,t/3.6));total=sum(len(z[0]) for z in entries);count=writing*total
  cursor=(178,474)
  for s,yy in entries:
   shown=max(0,min(len(s),int(count)));count-=len(s)
   if shown:
    text(d,(176,yy),s[:shown],29,'#454a43',anchor='lm')
    cursor=(176+d.textlength(s[:shown],font=font(29)),yy)
  if t<3.8:
   x,y=cursor
   line(d,[(x+2,y+6),(x+116,y+91)],'#5d5142',7)
   d.ellipse((x+63,y+38,x+173,y+133),fill=SKIN)
  if t>3.8:
   u=ease((t-3.8)/.6);line(d,[(170,877),(170+u*278,881)],'#454a43',4)
  if t>4.4:
   s='Пока не знаю';n=round(len(s)*ease((t-4.4)/1.05))
   text(d,(180,989),s[:n],31,'#454a43',anchor='lm')
 return im


@lru_cache(None)
def finishing():
 yy,xx=np.mgrid[:H,:W];r=((xx-W/2)/(W*.7))**2+((yy-H*.43)/(H*.84))**2
 a=np.zeros((H,W,4),dtype=np.uint8);a[:,:,:3]=(4,12,21);a[:,:,3]=np.clip(r*85,0,135).astype('uint8')
 vignette=Image.fromarray(a)
 rng=np.random.default_rng(44);gr=np.zeros((H,W,4),dtype=np.uint8);gr[:,:,:3]=rng.integers(75,185,(H,W,1));gr[:,:,3]=9
 return vignette,Image.fromarray(gr)


def frame(index,t):
 start,end,name=SHOTS[index];dur=end-start
 im=shot(name,t,dur)
 # Slow shot-specific dolly, no movement of subtitles. Running gets a mild handheld drift.
 if name not in ['notebook','window']:
  z=1.025+.025*ease(t/dur)
  if name=='alarm':z=1.025+.045*ease(t/dur)
  nw,nh=round(W*z),round(H*z);im=im.resize((nw,nh),Image.Resampling.BICUBIC)
  dx=math.sin(t*1.2+index)*3;dy=math.sin(t*.8)*2
  if name=='return' and t<4.2:dx+=math.sin(t*12)*3;dy+=math.cos(t*11)*4
  x=round((nw-W)/2+dx);y=round((nh-H)/2+dy)
  im=im.crop((x,y,x+W,y+H))
 vignette,grain=finishing()
 im=Image.alpha_composite(im.convert('RGBA'),vignette);im=Image.alpha_composite(im,grain)
 # A restrained cinematic gate; the story, not explainer-style labels, fills the screen.
 d=ImageDraw.Draw(im);d.rectangle((0,0,W,49),fill='#0b121b');d.rectangle((0,H-49,W,H),fill='#0b121b')
 absolute=start+t
 for a,b,s in SUBS:
  if a<=absolute<b:
   lines=s.split('\n');font_size=27
   while max(d.textlength(v,font=font(font_size)) for v in lines)>636:font_size-=1
   width=max(d.textlength(v,font=font(font_size)) for v in lines)
   y=1128 if len(lines)==1 else 1109
   box=(W/2-width/2-22,y-25,W/2+width/2+22,y+25+(len(lines)-1)*40)
   rr(d,box,(12,20,29,200),10)
   for j,v in enumerate(lines):text(d,(360,y+j*40),v,font_size,'#e4dfce')
 # Cuts, not repeated long dissolves. A few breathing transitions soften location changes.
 fade=1
 if index in [0,2,5,7,10,13,14,15]:fade=min(fade,ease(t/.22))
 if index==0:fade=min(fade,ease((dur-t)/.17))
 if fade<1:im=Image.blend(Image.new('RGBA',(W,H),'#0b121b'),im,fade)
 return im.convert('RGB')


def make_audio():
 sr=44100;length=120;audio=np.zeros(sr*length,dtype=np.float64);rng=np.random.default_rng(1617)
 def add(start,sound,gain=1):
  i=round(start*sr);n=min(len(sound),len(audio)-i)
  if n>0 and i>=0:audio[i:i+n]+=sound[:n]*gain
 def noise(duration,cutoff=400):
  n=round(duration*sr);v=rng.normal(0,1,n)
  # Frequency-domain shaping gives wind, cloth and water distinct non-vocal spectra.
  spec=np.fft.rfft(v);f=np.fft.rfftfreq(n,1/sr)
  spec*=1/np.sqrt(1+(f/cutoff)**4)
  out=np.fft.irfft(spec,n);return out/(np.std(out)+1e-8)
 def thump(dur=.12,freq=110):
  t=np.arange(round(dur*sr))/sr
  return (np.sin(2*np.pi*freq*t*np.exp(-t*3))*.6+noise(dur,1000)*.18)*np.exp(-t*28)
 def steps(start,end,period=.53,running=False):
  for j,a in enumerate(np.arange(start,end,period)):
   add(a,thump(.14,93+j%2*17),.075 if not running else .10)
   add(a+.025,noise(.075,1700)*np.exp(-np.arange(round(.075*sr))/sr*45),.017)
 # Almost inaudible room tone, increasingly exposed outdoors. No music and no speech.
 ambient=noise(118.6,210);tt=np.arange(len(ambient))/sr
 env=np.interp(tt,[0,18,30,49,51,70,95,103,115,118.6],[.006,.006,.01,.012,.027,.032,.035,.008,.012,0])
 env*=.75+.25*np.sin(tt*.27)**2;add(0,ambient*env)
 # Alarm cuts mid-beep, as specified.
 t=np.arange(round(1.73*sr))/sr
 alarm=(np.sin(2*np.pi*740*t)+.28*np.sin(2*np.pi*1110*t))*.075
 alarm*=((t%.38)<.23)*np.minimum(1,t/.03)
 add(.35,alarm)
 add(6.2,noise(.34,700)*np.hanning(round(.34*sr)),.033)
 steps(12.8,17.2,.62);steps(25.5,28.3,.6);steps(30.4,33,.54)
 add(18.3,noise(5.8,3100)*np.minimum(1,np.arange(round(5.8*sr))/sr/.4),.024)
 for a in [25.4,26.4,27.4,28.4]:add(a,thump(.05,1700),.028)
 add(28.9,thump(.05,1300),.023)
 add(39,noise(10.6,4700)*(.8+.2*np.sin(np.arange(round(10.6*sr))/sr*29)),.012)
 steps(47.2,50,.35,True);steps(51.2,55.8,.61)
 for a in [50.5,52.2,54,55.8]:
  t=np.arange(round(.55*sr))/sr
  creak=np.sin(2*np.pi*(320*t+90*t*t))*.008*np.sin(np.pi*t/.55)**2
  add(a,creak)
 # Distant stylised raven, never a human voice.
 for a in [55.7,56.15]:
  t=np.arange(round(.24*sr))/sr
  caw=(np.sin(2*np.pi*(570*t-330*t*t))+.4*noise(.24,1100))*np.sin(np.pi*t/.24)**2
  add(a,caw,.007)
 steps(57.2,61,.55);add(60.1,noise(.6,2300)*np.hanning(round(.6*sr)),.035)
 # The call is subtitled only. There is deliberately no voice or artificial vocal echo.
 add(67.7,thump(.35,61),.18)
 steps(70.1,74.5,.32,True)
 for a in [76.2,78.4,79.3]:add(a,noise(.15,1400)*np.hanning(round(.15*sr)),.004)
 add(88.2,noise(2.8,3200)*(.3+.7*np.sin(np.arange(round(2.8*sr))/sr*24)**2),.012)
 add(92.1,noise(.75,1000)*np.hanning(round(.75*sr)),.025)
 steps(95.1,99.1,.28,True);add(99.9,thump(.38,54),.23)
 for a in [100.6,101.1,101.5]:add(a,thump(.075,660),.08)
 # Breathing-like clothing/rustle, not synthesised speech.
 for a in [101.3,102.2]:add(a,noise(.4,600)*np.hanning(round(.4*sr)),.014)
 add(103.6,thump(.04,1700),.055);add(104.25,thump(.04,1700),.04)
 add(104.6,noise(.22,4200)*np.hanning(round(.22*sr)),.07)
 add(105.1,noise(3.7,2000)*np.linspace(.012,.003,round(3.7*sr)))
 for a in np.arange(109.1,114.4,.22):add(a,noise(.13,2700)*np.hanning(round(.13*sr)),.009)
 add(118.3,noise(.28,1000)*np.hanning(round(.28*sr)),.033)
 # One heartbeat (lub-dub), then silence.
 add(119.12,thump(.18,57),.23);add(119.32,thump(.16,48),.13)
 audio=np.tanh(audio*1.1)*.82
 peak=float(np.max(np.abs(audio)));print('Foley peak:',peak,flush=True)
 pcm=(audio*32767).astype('<i2')
 target=CACHE/'foley.wav'
 with wave.open(str(target),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(pcm.tobytes())
 return target


def preview():
 sheet=Image.new('RGB',(1200,1708),'#0b121b')
 for i,(a,b,n) in enumerate(SHOTS):
  t=min((b-a)*.5,3.4);im=frame(i,t);im.thumbnail((240,427))
  sheet.paste(im,(i%5*240,i//5*427))
 sheet.save(CACHE/'review.jpg')


def main():
 audio=make_audio();ff=imageio_ffmpeg.get_ffmpeg_exe()
 target=OUT/'empty-city-part-1.mp4'
 cmd=[ff,'-y','-hide_banner','-loglevel','warning','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','fast','-crf','23','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-t','120','-movflags','+faststart',str(target)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  for i,(a,b,n) in enumerate(SHOTS):
   for k in range(round((b-a)*FPS)):proc.stdin.write(frame(i,k/FPS).tobytes())
   print(f'Shot {i+1}/{len(SHOTS)}: {n}',flush=True)
 finally:proc.stdin.close()
 if proc.wait()!=0:raise RuntimeError('Video encoding failed')
 preview();print(f'Created {target}: 120s, 720x1280, 30fps, no spoken voices',flush=True)

if __name__=='__main__':main()
