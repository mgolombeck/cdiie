#!/usr/bin/env python3
# Pictures for the manuals, taken in the built-in emulators.  shots.py 2e | gs   (gs first: it saves the font)
import os,sys,json; V=sys.argv[1]; MDIR=os.path.dirname(os.path.abspath(__file__)); T=MDIR+'/../../test'
if V=='gs': os.environ['GS']='1'
sys.argv=sys.argv[:1]; os.chdir(T); sys.path.insert(0,T)
from tnet import *
import neta,io
from PIL import Image,ImageDraw
GS=V=='gs'; OUT=MDIR+'/img/'+V+'_'; FONT=MDIR+'/../../build/font8.json'
NAMES=['First Light','Night Drive','Tape Loops','Double Hi-Res','Phantom Slot','Warm Start','Open Apple','Cold Boot','Goodnight Monitor']
def art(w,h):
    # an invented cover: sun, hills and a road
    S=600; im=Image.new('RGB',(S,S)); d=ImageDraw.Draw(im)
    for y in range(S): t=y/S; d.line((0,y,S,y),fill=(int(40+200*t),int(30+70*t),int(110-10*t)))
    d.ellipse((150,120,450,420),fill=(255,205,60))
    for i in range(6): d.rectangle((140,300+i*22,460,304+i*22+i*2),fill=(int(40+200*(300+i*22)/S),int(30+70*(300+i*22)/S),105))
    d.polygon([(0,430),(130,330),(270,430),(400,350),(600,440),(600,600),(0,600)],fill=(25,40,95))
    d.polygon([(0,470),(600,470),(600,600),(0,600)],fill=(20,110,90)); d.polygon([(270,470),(330,470),(520,600),(80,600)],fill=(35,30,60))
    for a,b in((480,495),(515,540),(560,600)): k=(a-470)/18; d.polygon([(300-k,a),(300+k,a),(300+k*1.7,b),(300-k*1.7,b)],fill=(250,240,220))
    d.rectangle((30,30,330,62),fill=(255,245,225)); d.rectangle((30,74,200,90),fill=(250,120,70))
    im=im.resize((w,h),Image.LANCZOS).convert('P',palette=Image.ADAPTIVE,colors=256); b=io.BytesIO(); im.save(b,'GIF',interlace=0); return b.getvalue(),im.convert('RGB')
neta.picture=art
def boot(net=True,drive=True,wait=True,mouse=False):
    m=Machine({}); cd=CD(m,TR,END); cd.name=getattr(cd,'name',None)
    if drive: m.scsi(7 if GS else 5,SCSI(m,{3:cd},True))
    n=neta.make(NAMES,'Vertical Sync','Expansion Slot','6c098b09')
    if net: m.card(3 if GS else 2,{},neta.Uth(n))
    if mouse: m.mouse(4)
    if wait: m.run(60,until=lambda:m.b('printed')==1) if net and drive else m.run(9); m.run(3)
    return m,cd,n
def shot(m,name):
    m.shot(OUT+name+'.png'); im=Image.open(OUT+name+'.png').convert('RGB')
    im=im.resize((960,600) if GS else (1120,768),Image.NEAREST) if not GS else im.resize((1280,800),Image.NEAREST); im.save(OUT+name+'.png',optimize=True); print(name)
def text(m,name):
    if GS: return shot(m,name)
    G=json.load(open(FONT)); im=Image.new('L',(80*8+32,24*9+16),0); px=im.load()
    for l in range(24):
        b=0x400+(l&7)*128+(l>>3)*40
        for c in range(80):
            v=m.ram[1-(c&1)][b+c//2]; inv=v<128; ch=v&127
            if inv and ch<32: ch+=64
            g=G.get(chr(max(ch,32)),[0]*8)
            for y in range(9):
                r=g[y] if y<8 else 0
                if inv: r^=255
                for x in range(8):
                    if r>>(7-x)&1: px[16+c*8+x,8+l*9+y]=255
    im=im.resize((im.width*2,im.height*3),Image.NEAREST); im.convert('1').save(OUT+name+'.png'); print(name)
if GS:
    m,cd,n=boot(); m.type('t'); m.run(3); C=m.b('bnk',2); base=m.w(m.lbl['fnt']+4)+160
    json.dump({chr(32+i):[m.ram[C][base+i*16+2*r+1] for r in range(8)] for i in range(96)},open(FONT,'w')); m.type([27]); m.run(2)
else: m,cd,n=boot()
shot(m,'ready')
m.type(' '); m.run(48); shot(m,'play')
m.type('xx'); m.run(4); shot(m,'mode'); m.type('x'); m.run(3)
m.type([21,13]); m.run(2); shot(m,'pause'); m.type(' '); m.run(2)
m.type('t'); m.run(3); m.type([11]*9+[10,10]); m.run(1); m.type('ppp'); m.type([10,ord('p')]); m.run(3); text(m,'list'); m.type('c'); m.run(1); m.type([27]); m.run(3)
m.type('o'); m.run(3); m.type('t'); m.run(9); text(m,'set'); m.type([27]); m.run(3)
m.type('?'); m.run(3); text(m,'help'); m.type([27]); m.run(3)
m.type('n'); m.run(5); m.type('v'); m.run(3); text(m,'log'); m.type([27]); m.run(3)
m.type('c'); m.run(40); shot(m,'cover'); m.type([27]); m.run(4)
m.type('a'); m.run(4); shot(m,'plain')
m.type('q'); m.run(2); print('quit',m.quit,'music',cd.state)
# started again while the music plays
m,cd,n=boot(wait=False); cd.play(TR[2]-150+900,END); m.run(12); print('joins',m.b('st'),m.b('trk'))
m,cd,n=boot(net=False,drive=False); shot(m,'nocard'); m.type('d'); m.run(4); m.type(' '); m.run(20); shot(m,'demo')
m,cd,n=boot(net=False); shot(m,'offline'); m.type('e'); m.run(4); shot(m,'nodisc')
# start-up picture
m,cd,n=boot(wait=False); m.run(3.5 if not GS else 2); shot(m,'splash')
