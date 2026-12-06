"""Original 60-second educational animation: why ice floats.
Render from the repository root: .venv/bin/python film/ice_explainer.py
Pillow, numpy and imageio-ffmpeg (see film/requirements.txt).
"""
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageStat
import math,subprocess
import numpy as np
import imageio_ffmpeg

W,H,FPS=720,1280,30
WHITE='#fff4e9';MUTED='#b99d9e';RED='#ff3458';CYAN='#a9e4ef';GOLD='#f8cb83'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
OUT=Path('exports');OUT.mkdir(exist_ok=True)
CACHE=Path('.cache/ice-explainer');CACHE.mkdir(parents=True,exist_ok=True)
SCENES=[
 (5,'01 / ЗНАКОМЫЙ ОПЫТ','ПОЧЕМУ ЛЁД','НЕ ТОНЕТ?',('В стакане воды лёд всплывает.','Хотя это тоже вода. В чём секрет?')),
 (6,'02 / ГЛАВНОЕ ПОНЯТИЕ','ДЕЛО','В ПЛОТНОСТИ',('Это масса на единицу объёма.','У льда плотность меньше, чем у воды.')),
 (7,'03 / ЖИДКАЯ ВОДА','МОЛЕКУЛЫ','МЕНЯЮТ СОСЕДЕЙ',('В жидкости молекулы постоянно движутся.','Их расположение не закреплено.')),
 (7,'04 / ЗАМЕРЗАНИЕ','ПОЯВЛЯЕТСЯ','УПОРЯДОЧЕННАЯ СТРУКТУРА',('Её формированию помогают водородные связи.','В структуре остаётся больше пространства.')),
 (7,'05 / ТА ЖЕ МАССА','ОБЪЁМ БОЛЬШЕ —','ПЛОТНОСТЬ МЕНЬШЕ',('Количество вещества не изменилось.','Но та же масса занимает больше места.')),
 (7,'06 / ПОЧЕМУ ВСПЛЫВАЕТ','ВОДА','ВЫТАЛКИВАЕТ ЛЁД',('Вес вытесненной воды уравновешивает лёд.','При плавании силы сбалансированы.')),
 (8,'07 / ВИДНА ТОЛЬКО ВЕРХУШКА','БОЛЬШАЯ ЧАСТЬ','ОСТАЁТСЯ ПОД ВОДОЙ',('Над поверхностью — небольшой кусочек.','Остальной объём льда погружён.')),
 (7,'08 / ПРИМЕР ИЗ ПРИРОДЫ','НА ОЗЕРЕ ЛЁД','ОСТАЁТСЯ СВЕРХУ',('Покров помогает замедлить потерю тепла.','Под ним может сохраняться жидкая вода.')),
 (6,'09 / ЗАПОМНИ','ЛЁД НЕ НЕВЕСОМЫЙ.','ОН МЕНЕЕ ПЛОТНЫЙ.',('Та же масса. Больше объём.','Меньше плотность — лёд плавает.')),
]
TOTAL=sum(s[0] for s in SCENES)
@lru_cache(None)
def font(size,b=True):return ImageFont.truetype(BOLD if b else FONT,size)
def rr(d,box,c,r=20,o=None,w=2):d.rounded_rectangle(tuple(round(v) for v in box),radius=r,fill=c,outline=o,width=w)
def line(d,pts,c=WHITE,w=3):d.line(pts,fill=c,width=w,joint='curve')
def text(d,xy,s,size=25,c=WHITE,b=True,anchor='mm'):d.text(xy,s,font=font(size,b),fill=c,anchor=anchor)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t
def arrow(d,a,b,c=RED,w=5):
 line(d,[a,b],c,w);ang=math.atan2(b[1]-a[1],b[0]-a[0])
 for sg in [-1,1]:line(d,[b,(b[0]-15*math.cos(ang+sg*.55),b[1]-15*math.sin(ang+sg*.55))],c,w)
def pill(d,x,y,s,c=WHITE,bg='#2c1823',size=20):
 width=d.textlength(s,font=font(size))+34
 rr(d,(x-width/2,y-23,x+width/2,y+23),bg,23);text(d,(x,y),s,size,c)
def place(im,pic,x,y,angle=0,scale=1):
 if scale!=1:pic=pic.resize((max(1,round(pic.width*scale)),max(1,round(pic.height*scale))),Image.Resampling.BICUBIC)
 if angle:pic=pic.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
 im.paste(pic,(round(x-pic.width/2),round(y-pic.height/2)),pic)

@lru_cache(None)
def background():
 yy,xx=np.mgrid[:H,:W];g=np.exp(-(((xx-360)/390)**2+((yy-590)/510)**2)*1.4)
 a=np.zeros((H,W,3),dtype=np.uint8);a[:,:,0]=16+56*g;a[:,:,1]=8+5*g;a[:,:,2]=15+11*g
 im=Image.fromarray(a);d=ImageDraw.Draw(im)
 for x in range(0,W,60):line(d,[(x,310),(x,1045)],'#31121d',1)
 for y in range(310,1046,60):line(d,[(0,y),(720,y)],'#31121d',1)
 return im

@lru_cache(None)
def molecule_sprite():
 im=Image.new('RGBA',(100,88));d=ImageDraw.Draw(im)
 line(d,[(48,48),(20,22)],'#e6ced4',7);line(d,[(48,48),(78,22)],'#e6ced4',7)
 d.ellipse((28,27,68,67),fill=RED,outline='#ff9aaf',width=2)
 for x in [20,78]:d.ellipse((x-13,9,x+13,35),fill='#d6ecea',outline=CYAN,width=2)
 return im

def molecule(im,x,y,t,s=.7,angle=0):place(im,molecule_sprite(),x,y,angle+math.sin(t)*6,s)


def ice(d,x,y,size=150,angle=0):
 r=size/2
 # Small transparent-looking cut-cube, represented schematically in 2D.
 d.polygon([(x-r,y-r),(x-r+25,y-r-23),(x+r+25,y-r-23),(x+r,y-r)],fill='#cceced',outline='#effffc',width=2)
 d.polygon([(x+r,y-r),(x+r+25,y-r-23),(x+r+25,y+r-22),(x+r,y+r)],fill='#649db5',outline='#bedfe3',width=2)
 rr(d,(x-r,y-r,x+r,y+r),'#8cbdd0',12,o='#d4f0ef',w=3)
 line(d,[(x-r+23,y-r+18),(x-r+11,y-r+52)],'#e2f6ef',4)
 line(d,[(x+8,y+22),(x+31,y-4),(x+40,y+4)],'#c0e0e6',2)


def surface(d,t,y=628,x0=120,x1=601):
 pts=[(x0+j*(x1-x0)/80,y+math.sin(j*.22-t*2.6)*4) for j in range(81)]
 line(d,pts,CYAN,4)


def tank(im,t,ice_y=695,size=150,forces=False):
 d=ImageDraw.Draw(im)
 rr(d,(116,412,604,927),'#182635',22,o='#6a91a0',w=3)
 rr(d,(124,628,596,914),'#2c566e',12)
 ice(d,347,ice_y,size)
 # A translucent front layer visually distinguishes the submerged part.
 over=Image.new('RGBA',(W,H));od=ImageDraw.Draw(over)
 od.rectangle((124,633,596,914),fill=(35,93,124,49))
 im.paste(over,(0,0),over);d=ImageDraw.Draw(im)
 surface(d,t)
 if forces:
  arrow(d,(347,845),(347,752),CYAN,6)
  arrow(d,(347,474),(347,567),RED,6)
  pill(d,347,977,'РАВНОВЕСИЕ СИЛ',WHITE,'#39232b',22)


def fish(d,x,y,t,s=1):
 d.ellipse((x-26*s,y-12*s,x+26*s,y+12*s),fill='#d4a975')
 tail=math.sin(t*5)*6*s
 d.polygon([(x-19*s,y),(x-45*s,y-17*s+tail),(x-45*s,y+17*s+tail)],fill='#ad805b')
 d.ellipse((x+12*s,y-5*s,x+17*s,y),fill='#243c50')


def stage(im,idx,t,dur):
 d=ImageDraw.Draw(im)
 if idx==0:
  if t<1.5:y=lerp(465,733,ease(t/1.5))
  else:y=696+31*math.exp(-(t-1.5)*1.1)*math.cos((t-1.5)*4)
  tank(im,t,y,150)
  pill(ImageDraw.Draw(im),360,983,'ВСПЛЫВАЕТ, А НЕ ТОНЕТ',CYAN,'#27303a',22)
 elif idx==1:
  for x,c,label in [(207,CYAN,'ЛЁД'),(515,GOLD,'ВОДА')]:
   rr(d,(x-113,485,x+113,752),'#24232f',20,o='#685968',w=3)
   rr(d,(x-101,507,x+101,739),'#8cbdd0' if label=='ЛЁД' else '#365f74',11)
   if label=='ЛЁД':
    line(d,[(x-73,531),(x-85,570)],'#e2f6ef',4)
    line(d,[(x+12,620),(x+36,591),(x+49,603)],'#c0e0e6',3)
   else:
    surface(d,t,510,x-98,x+98)
    for j in range(8):
     xx=x-73+((t*18+j*37)%145);yy=548+(j%4)*43
     d.ellipse((xx-3,yy-3,xx+3,yy+3),fill=CYAN)
   pill(d,x,427,label,c,'#29202d',22)
  text(d,(360,820),'ОДИНАКОВЫЙ ОБЪЁМ',22,MUTED)
  text(d,(207,894),'МЕНЬШЕ МАССА',20,CYAN);text(d,(515,894),'БОЛЬШЕ МАССА',20,GOLD)
  pill(d,360,999,'ПЛОТНОСТЬ = МАССА / ОБЪЁМ',WHITE,'#39232b',21)
 elif idx==2:
  rr(d,(91,429,629,900),'#192835',26,o='#6d8b9a',w=3)
  for j in range(15):
   x=155+(j%5)*101+math.sin(t*(1+j%3*.2)+j*2)*24
   y=516+(j//5)*140+math.cos(t*1.2+j)*25
   molecule(im,x,y,t+j,.65,math.sin(t*1.4+j)*32)
  pill(ImageDraw.Draw(im),360,1001,'НЕПРЕРЫВНОЕ ДВИЖЕНИЕ',CYAN,'#27303a',21)
 elif idx==3:
  # Hexagonal connectivity is a 2D schematic, not a literal scale model.
  rr(d,(88,414,632,914),'#192835',26,o='#6d8b9a',w=3)
  points=[]
  for j in range(6):
   a=j*math.tau/6
   target=(360+math.cos(a)*170,660+math.sin(a)*170)
   u=ease((t-.2)/3)
   x=lerp(360+math.sin(j*2+t)*105,target[0],u)
   y=lerp(660+math.cos(j*3+t)*100,target[1],u)
   points.append((x,y))
  for j in range(6):
   a=points[j];b=points[(j+1)%6]
   if t>1:
    for k in range(0,10,2):
     p0=(lerp(a[0],b[0],k/10),lerp(a[1],b[1],k/10));p1=(lerp(a[0],b[0],(k+1)/10),lerp(a[1],b[1],(k+1)/10))
     line(d,[p0,p1],CYAN,3)
  for j,(x,y) in enumerate(points):molecule(im,x,y,t+j,.75,j*60)
  pill(ImageDraw.Draw(im),360,1002,'ВОДОРОДНЫЕ СВЯЗИ • УСЛОВНАЯ СХЕМА',MUTED,'#29202d',15)
 elif idx==4:
  u=ease((t-.3)/3.2)
  x0,y0=360,632
  width=lerp(294,376,u);height=lerp(284,362,u)
  rr(d,(x0-width/2,y0-height/2,x0+width/2,y0+height/2),'#1c2d3a',22,o=CYAN,w=3)
  for row in range(3):
   for col in range(3):
    x=x0+(col-1)*lerp(85,118,u);y=y0+(row-1)*lerp(82,117,u)
    molecule(im,x,y,t+col,.64,math.sin(t)*4)
  arrow(d,(164,838),(111,838),CYAN,4);arrow(d,(556,838),(609,838),CYAN,4)
  pill(d,360,414,'ТА ЖЕ МАССА',GOLD,'#39232b',24)
  pill(d,360,978,'БОЛЬШЕ МЕСТА → НИЖЕ ПЛОТНОСТЬ',WHITE,'#39232b',18)
 elif idx==5:
  tank(im,t,696+math.sin(t*1.5)*2,150,True)
  d=ImageDraw.Draw(im)
  text(d,(531,490),'ВЕС',18,RED)
  text(d,(514,833),'ВЫТАЛКИВАНИЕ',13,CYAN)
 elif idx==6:
  rr(d,(108,409,613,929),'#192735',22,o='#648797',w=3)
  rr(d,(116,603,605,917),'#305c76',13)
  # Idealised front section: a small cap above water and most of the block below.
  x=254+math.sin(t*1.2)*4
  rr(d,(x,582,x+195,837),'#89bdd1',16,o='#dcf5ef',w=3)
  rr(d,(x+6,608,x+189,830),'#73a7c0',12)
  for j in range(3):line(d,[(x+31+j*52,632),(x+18+j*52,674)],'#a9d3de',3)
  surface(d,t,604,117,604)
  line(d,[(484,616),(508,616),(508,834),(484,834)],CYAN,4)
  arrow(d,(205,489),(299,581),GOLD,4)
  pill(d,360,426,'СВЕРХУ — НЕБОЛЬШАЯ ЧАСТЬ',GOLD,'#39232b',18)
  pill(d,360,991,'ОСНОВНОЙ ОБЪЁМ ПОД ВОДОЙ',CYAN,'#27303a',20)
 elif idx==7:
  rr(d,(78,392,642,965),'#506d80',24)
  # Winter shore and water in cross-section; the lake is not frozen solid.
  d.polygon([(78,586),(191,578),(262,607),(366,599),(474,576),(642,597),(642,964),(78,964)],fill='#254b66')
  d.polygon([(78,580),(191,572),(262,601),(366,593),(474,570),(642,591),(642,615),(474,598),(366,620),(262,628),(191,601),(78,610)],fill='#b5dce1')
  for j in range(8):
   x=107+j*70;y=438+((t*16+j*23)%119)
   line(d,[(x-4,y),(x+4,y)],'#cbe2e3',2);line(d,[(x,y-4),(x,y+4)],'#cbe2e3',2)
  for j in range(4):
   x=119+((t*23+j*127)%478);y=741+(j%2)*114+math.sin(t*2+j)*7
   fish(d,x,y,t+j,.75)
  pill(d,360,1009,'ЛЁД СВЕРХУ • ЖИДКАЯ ВОДА ПОД НИМ',WHITE,'#39232b',16)
 else:
  tank(im,t,696+math.sin(t*1.7)*3,150)
  d=ImageDraw.Draw(im)
  pill(d,360,385,'МАССА ТА ЖЕ → ОБЪЁМ БОЛЬШЕ',GOLD,'#39232b',19)
  pill(d,360,985,'ПЛОТНОСТЬ МЕНЬШЕ → ЛЁД ПЛАВАЕТ',WHITE,'#39232b',18)
 return im


def frame(idx,t):
 dur,ch,a,b,caps=SCENES[idx];im=stage(background().copy(),idx,t,dur)
 crop=im.crop((0,310,720,1046));z=1.04+.012*math.sin(t*.65+idx)
 nw,nh=round(720*z),round(736*z);crop=crop.resize((nw,nh),Image.Resampling.BICUBIC)
 x=round((nw-720)/2+math.sin(t*.6+idx)*4);y=round((nh-736)/2+math.sin(t*.5)*3)
 im.paste(crop.crop((x,y,x+720,y+736)),(0,310));d=ImageDraw.Draw(im)
 text(d,(42,54),'ПОНЯТНО ЗА МИНУТУ',16,MUTED,anchor='lm')
 text(d,(678,54),'БЫТ / НАУКА',14,MUTED,anchor='rm')
 line(d,[(42,85),(678,85)],'#59303c',1)
 size=18
 while d.textlength(ch,font=font(size))>650:size-=1
 text(d,(360,126),ch,size,RED)
 for yy,s,c in [(195,a,WHITE),(257,b,CYAN if idx in [0,3,6] else RED)]:
  size=45
  while d.textlength(s,font=font(size))>650:size-=1
  text(d,(360,yy),s,size,c)
 rr(d,(28,1062,692,1194),'#160f18',23,o='#512632',w=2)
 for j,s in enumerate(caps):
  size=25
  while d.textlength(s,font=font(size))>620:size-=1
  text(d,(360,1104+j*44),s,size,WHITE if j==0 else MUTED)
 for j in range(9):
  xx=42+j*73;rr(d,(xx,1226,xx+59,1230),'#4a2935',2)
  u=1 if j<idx else min(1,t/dur) if j==idx else 0
  if u:rr(d,(xx,1226,xx+59*u,1230),RED,2)
 text(d,(42,1254),'ЛЁД, ВОДА И ПЛОТНОСТЬ',12,MUTED,anchor='lm')
 text(d,(678,1254),f'{idx+1:02d} / 09',12,MUTED,anchor='rm')
 fade=min(ease(t/.14),ease((dur-t)/.14))
 if fade<1:im=Image.blend(Image.new('RGB',(W,H),'#100810'),im,fade)
 return im


def preview():
 sheet=Image.new('RGB',(720,1281),'#100810')
 for i in range(9):
  im=frame(i,3);im.thumbnail((240,427));sheet.paste(im,(i%3*240,i//3*427))
 sheet.save(CACHE/'review.jpg')


def main():
 proc=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-hide_banner','-loglevel','warning','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/'why-ice-floats.mp4')],stdin=subprocess.PIPE)
 try:
  for i,s in enumerate(SCENES):
   for k in range(round(s[0]*FPS)):proc.stdin.write(frame(i,k/FPS).tobytes())
   print(f'Scene {i+1}/9 rendered',flush=True)
 finally:proc.stdin.close()
 if proc.wait()!=0:raise RuntimeError('Encoding failed')
 preview();print(f'Created why-ice-floats.mp4: {TOTAL}s, 720x1280, 30fps, silent',flush=True)
if __name__=='__main__':main()
