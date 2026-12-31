# Data of the Apple IIgs version from Daniel's super hi-res picture and fonts.
#   GS.SCREEN  bank C: picture $0000, chosen buttons $8000, full bar $8C00, fonts $9600
#   GS.FRAMES  bank A: 16 positions of the disc, 78 rows of 40 bytes
#   rotgs.inc, laygs.h  tables for the assembler and C parts
import os,sys,glob,math
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'
sys.path.insert(0,R+'tools')
from ff import g as ffglyph,W as FFW
from PIL import Image
B=R+'build/gs/'; os.makedirs(B,exist_ok=True)
def shrfile(n):                 # PackBytes, $C0/$0001
    raw=open(glob.glob(R+'build/art/'+n+'*')[0],'rb').read(); o=bytearray(); i=0
    while i<len(raw) and len(o)<32768:
        f=raw[i]; i+=1; n=(f&63)+1; k=f>>6
        if k==0: o+=raw[i:i+n]; i+=n
        elif k==1: o+=bytes([raw[i]])*n; i+=1
        elif k==2: o+=raw[i:i+4]*n; i+=4
        else: o+=bytes([raw[i]])*(4*n); i+=1
    assert len(o)==32768; return o
from pack import pack,unpack
o=bytes(shrfile('SPLASH.SHR')); p=pack(o); assert unpack(p)==o; open(B+'GS.SPLASH','wb').write(p)
o=shrfile('MAINSHR')
P=[[o[y*160+x//2]>>(0 if x&1 else 4)&15 for x in range(320)] for y in range(200)]
PALW=[o[0x7E00+2*k]|o[0x7E01+2*k]<<8 for k in range(16)]
PAL=[((w>>8&15)*17,(w>>4&15)*17,(w&15)*17) for w in PALW]
BLACK,PURPLE,GREY,WHITE=0,5,12,15
# ---------- fonts ----------
def iigs(f):
    d=open(glob.glob(R+'build/art/'+f+'*')[0],'rb').read(); w=lambda o:d[o]|d[o+1]<<8
    m=1+d[0]+w(1+d[0])*2; fc,lc=w(m+2),w(m+4); H=w(m+14); rw=w(m+24); st=m+26; loc=st+rw*2*H; ow=loc+2*(lc-fc+3); G={}
    for c in range(fc,lc+1):
        a,b=w(loc+2*(c-fc)),w(loc+2*(c-fc)+2); q=w(ow+2*(c-fc))
        if q!=0xFFFF: G[c]=(q&255,[[d[st+y*rw*2+(x>>3)]>>(7-(x&7))&1 for x in range(a,b)] for y in range(H)])
    return G,H,w(m+18)
ACC={'\u0308':['.#.#.'],'\u0301':['...#.','..#..'],'\u0300':['.#...','..#..'],'\u0302':['..#..','.#.#.'],'\u0303':['.##.#','#..#.'],'\u030a':['..#..','.#.#.','..#..'],'\u0327':None}
import unicodedata
REP={'Æ':'AE','æ':'ae','Ø':'O','ø':'o','ß':'ss','Ð':'D','ð':'d','Þ':'P','þ':'p','×':'x','÷':'/'}
def glyphs(base,H,x_):
    '''160 characters: ASCII 32..127, Latin-1 $C0..$FF. base(ch) -> (width, rows)'''
    L=[]
    for c in list(range(32,128))+list(range(0xC0,0x100)):
        ch=chr(c); de=unicodedata.normalize('NFD',ch); 
        if c==127: ch=' '; de=' '
        if ch in REP:
            w=0; rows=[[] for _ in range(H)]
            for q in REP[ch]:
                qw,qr=base(q)
                for r in range(H): rows[r]+=(qr[r]+[0]*16)[:qw]
                w+=qw
        else:
            w,rows=base(de[0]); rows=[(r+[0]*16)[:16] for r in rows]
            if len(de)>1:
                if de[0]=='i': # the dot goes
                    t=next(r for r in range(H) if any(rows[r])); rows[t]=[0]*16; rows[t+1]=rows[t+1] if any(rows[t+2]) and x_ is None else [0]*16
                t=next(r for r in range(H) if any(rows[r])); a=ACC.get(de[1])
                if a:
                    y=max(0,t-1-len(a)); 
                    if y+len(a)>t: a=a[:1]; y=max(0,t-1-len(a))
                    s=max(0,(w-1-5)//2)
                    for k,l in enumerate(a):
                        for j,v in enumerate(l):
                            if v=='#' and s+j<16: rows[y+k][s+j]=1
        w=min(w,16); L.append((w,[(r+[0]*16)[:16] for r in rows]))
    return L
F24,H24,A24=iigs('FUTURE.24'); SC=15/24
BH,BB=17,14
def big(ch):
    if ord(ch) not in F24: ch='?'
    w,g=F24[ord(ch)]; ww=max(1,round(w*SC)); rows=[[0]*16 for _ in range(BH)]; gw=len(g[0])
    for y in range(BH):
        sy=(y-BB)/SC+A24; y0,y1=sy,sy+1/SC
        for x in range(min(16,ww)):
            x0,x1=x/SC,(x+1)/SC; s=t=0
            for a in range(int(x0*4),int(x1*4)):
                for b in range(int(y0*4),int(y1*4)):
                    t+=1; u,v=a//4,b//4
                    if 0<=v<H24 and u<gw: s+=g[v][u]
            rows[y][x]=1 if t and s/t>=.5 else 0
    if any(r[ww-1] for r in rows) and ww<16: ww+=1
    return ww,rows
def mid(ch):
    m=ch.encode('mac_roman')[0]; G=ffglyph(m,9); return FFW[m],[r[:] for r in G]
A8,H8,_=iigs('APPLE.M.08')
def small(ch):
    w,g=A8.get(ord(ch),A8[63]); return 8 if w else 8,[ (r+[0]*16)[:16] for r in g]
def midacc(L):   # FASTFONT has its own accents
    for k,c in enumerate(range(0xC0,0x100)):
        try: m=chr(c).encode('mac_roman')[0]
        except UnicodeEncodeError: continue
        G=ffglyph(m,9)
        if m<=0xD8 and any(map(any,G)): L[96+k]=(FFW[m],[(r+[0]*16)[:16] for r in G])
    return L
FONTS=[(BH,glyphs(big,BH,1)),(9,midacc(glyphs(mid,9,None))),(8,glyphs(small,8,None))]
def width(s,f): return sum(FONTS[f][1][ord(c)-32 if ord(c)<128 else ord(c)-0x60][0] for c in s)
def text(x,y,s,f,col):
    for ch in s:
        c=ord(ch); w,g=FONTS[f][1][c-32 if c<128 else c-0x60]
        for r,row in enumerate(g):
            for k,v in enumerate(row):
                if v: P[y+r][x+k]=col
        x+=w
# ---------- the disc ----------
NF=16; X0,W,Y0,NR=22,80,28,76
CX,CY,RX,RY=62.3,66.3,38.6,37.6
RO,RI=.955,.42*.86
def src(x,y):                   # 1 2 1 filter: takes Daniel's dither pattern away
    s=[0,0,0]
    for dy,wy in((-1,1),(0,2),(1,1)):
        for dx,wx in((-1,1),(0,2),(1,1)):
            p=PAL[P[y+dy][x+dx]]
            for k in range(3): s[k]+=p[k]*wx*wy/16
    return s
def span(r,R):
    dy=(Y0+r-CY)/RY
    if abs(dy)>=R: return None
    h=RX*math.sqrt(R*R-dy*dy); return CX-h-X0,CX+h-X0
# loose dots just outside the frames
for y in range(22,110):
    for x in range(14,110):
        if not (X0<=x<X0+W and Y0<=y<Y0+NR) and math.hypot((x-CX)/RX,(y-CY)/RY)<1.12: P[y][x]=0
SP=[]
for r in range(NR):
    a=span(r,RO); c=span(r,RI)
    if not a: SP.append((1,0,1,0)); continue
    x0=math.ceil((a[0]+.5)/2); x1=math.floor((a[1]-1)/2)       # bytes of two dots
    if c: SP.append((x0,x1,math.floor(c[0]/2),math.floor(c[1]/2)))
    else: SP.append((x0,x1,1,0))
BAY=[[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]
DC=[3,5,6,7,8,9,10,11,12,13,14,15]
D3=lambda a,b: 3*(a[0]-b[0])**2+5*(a[1]-b[1])**2+2*(a[2]-b[2])**2
MIX=[(i,j,t,[PAL[i][k]*(8-t)/8+PAL[j][k]*t/8 for k in range(3)],D3(PAL[i],PAL[j])) for i in DC+[2] for j in DC if i!=j for t in range(8)]
cache={}
def dith(c,x,y):
    # the best mixture of two of Daniel's colours, as he did it
    q=tuple(int(v)//8 for v in c)
    if q not in cache: d=[v*8+4 for v in q]; cache[q]=min(MIX,key=lambda m:D3(m[3],d)+.03*m[4])[:3]
    i,j,t=cache[q]
    return j if BAY[y&3][x&3]<2*t else i
frames=bytearray()
SRC=[[src(X0+x,Y0+y) for x in range(W)] for y in range(NR)]
RAW=[[PAL[P[Y0+y][X0+x]] for x in range(W)] for y in range(NR)]
def smp(x,y,SRC=SRC):
    x-=X0; y-=Y0; xi,yi=math.floor(x),math.floor(y); s=[0,0,0]
    for a,wa in((xi,1-(x-xi)),(xi+1,x-xi)):
        for b,wb in((yi,1-(y-yi)),(yi+1,y-yi)):
            p=SRC[min(NR-1,max(0,b))][min(W-1,max(0,a))]
            for k in range(3): s[k]+=p[k]*wa*wb
    return s
# The whole disc turns: the coloured part, the hub and the two white rings. The rings are round, so
# only their light can turn: two bright arcs and two that shine in the colours of the disc
RL=min(DC,key=lambda k:D3(PAL[k],(120,160,225)))              # light blue
print('Farben',list(enumerate(PAL)),'Ring',RL)
def ringlight(dx,dy,th):
    v=math.cos(2*(math.atan2(dy,dx)-th-.7)); return 15 if v>-.35 else RL
RING=[[False]*W for _ in range(NR)]
for r in range(NR):
    for x in range(W):
        q=math.hypot((X0+x-CX)/RX,(Y0+r-CY)/RY); RING[r][x]=(q>.93 or .1<q<.2) and P[Y0+r][X0+x] in (15,14,13)
def outside(r,x):                # loose dots around the disc
    k=[i for i in range(W) if RING[r][i] and math.hypot((X0+i-CX)/RX,(Y0+r-CY)/RY)>.9]
    return x<k[0] or x>k[-1] if k else math.hypot((X0+x-CX)/RX,(Y0+r-CY)/RY)>.97
OUT=[[outside(r,x) for x in range(W)] for r in range(NR)]
for f in range(NF):
    th=2*math.pi*f/NF; co,si=math.cos(th),math.sin(th)
    for r in range(NR):
        y=Y0+r; L=P[y][X0:X0+W]; a,b,c,d=SP[r]
        for x in range(W):
            dx,dy=(X0+x-CX)/RX,(y-CY)/RY; q=math.hypot(dx,dy)
            if OUT[r][x]: L[x]=0; continue
            if RING[r][x]: L[x]=ringlight(dx,dy,th); continue
            if q>.955 or q<.17: continue
            if f:
                L[x]=dith(smp(CX+(dx*co+dy*si)*RX,CY+(-dx*si+dy*co)*RY,RAW if q<.4 else SRC),x,y)   # the hub stays sharp
        frames+=bytes(L[2*k]<<4|L[2*k+1] for k in range(W//2))
open(B+'GS.FRAMES','wb').write(frames)
# ---------- the picture without what changes, with the line for the album ----------
def wipe(x0,y0,x1,y1):
    for y in range(y0,y1+1):
        for x in range(x0,x1+1): P[y][x]=0
wipe(105,94,319,158); wipe(150,50,319,92); wipe(0,112,112,158)
if '--orig' in sys.argv: pass
LAB=158
for s,y in(('title:',95),('artist:',111),('album:',127)): text(LAB-width(s,0),y,s,0,PURPLE)
# bar: rows 160-173. Inside found by filling
def fill(x,y,box):
    st=[(x,y)]; S=set()
    while st:
        x,y=st.pop()
        if (x,y) in S or not(box[0]<=x<=box[2] and box[1]<=y<=box[3]): continue
        if P[y][x] not in (BLACK,PURPLE): continue
        S.add((x,y)); st+=[(x+1,y),(x-1,y),(x,y+1),(x,y-1)]
    return S
bar=fill(20,166,(0,158,319,173))
for x,y in bar: P[y][x]=PURPLE
pack=lambda y0,y1: bytes(P[y][x]<<4|P[y][x+1] for y in range(y0,y1+1) for x in range(0,320,2))
barfull=pack(158,173)
for x,y in bar: P[y][x]=BLACK
BX=(min(x for x,_ in bar),max(x for x,_ in bar))
# buttons
cols=[any(P[y][x] for y in range(182,194)) for x in range(320)]; BT=[]; x=0
while x<320:
    if cols[x]:
        a=x
        while x<320 and any(P[y][q] for q in (x,) for y in range(178,198)): x+=1
        BT.append((a,x-1))
    x+=1
print('Knoepfe',BT,'Balken',BX,'CD-Zeilen',NR,SP[0],SP[39])
assert len(BT)==8
out=pack(0,199)+bytes(200)+bytes(56)+b''.join(w.to_bytes(2,'little') for w in PALW)+bytes(512-32); assert len(out)==32768
keep=[r[:] for r in P]
for a,b in BT:
    for x,y in fill(a+4,(181),(a,178,b,198))|fill(b-4,194,(a,178,b,198)): P[y][x]=PURPLE
    # islands inside of letters stay black: fill them, too
    for y in range(181,195):
        for x in range(a+3,b-2):
            if P[y][x]==BLACK: P[y][x]=PURPLE
sel=pack(178,196); P=keep
out+=sel+bytes(0xC00-len(sel))+barfull; assert len(out)==0x9600
FA=[]
for H,L in FONTS:
    FA.append(len(out)); assert len(L)==160
    out+=bytes(w for w,_ in L)
    for w,g in L:
        for r in g: v=sum(b<<(15-k) for k,b in enumerate(r)); out+=v.to_bytes(2,'little')
for f in range(NF):
    pass
print('Bank C bis %04X'%len(out)); assert len(out)<=0xC300
open(B+'GS.SCREEN','wb').write(out)
S=[]; N=80
for f in range(NF):
    th=2*math.pi*f/NF; co,si=math.cos(th),math.sin(th); K=(N/2-.5)/RO
    ux,vx=1/RX*co*K,-1/RX*si*K; uy,vy=si/RY*K,co/RY*K
    dx,dy=(X0-CX)/RX,(Y0-CY)/RY
    S.append([round(v*256)&0xFFFF for v in(ux,vx,uy,vy,N/2+(dx*co+dy*si)*K,N/2+(-dx*si+dy*co)*K)])
w16=lambda n,L: n+':\n'+''.join('        .word '+','.join('$%04X'%v for v in L[i:i+8])+'\n' for i in range(0,len(L),8))
b8=lambda n,L: n+':\n'+''.join('        .byte '+','.join('%d'%v for v in L[i:i+16])+'\n' for i in range(0,len(L),16))
open(B+'rotgs.inc.h','w').write('NF = %d\nNR = %d\nDY = %d\nDXB = %d\nFSIZE = %d\n'%(NF,NR,Y0,X0//2,NR*W//2))
with open(B+'rotgs.inc','w') as f:
    if 0: f.write('NF = %d\nNR = %d\nDY = %d\nDXB = %d\nFSIZE = %d\n'%(NF,NR,Y0,X0//2,NR*W//2))
    for k,n in enumerate(('rt_ux','rt_vx','rt_uy','rt_vy','rt_u0','rt_v0')): f.write(w16(n,[s[k] for s in S]))
    for k,n in enumerate(('sp_a','sp_b','sp_c','sp_d')): f.write(b8(n,[s[k]&255 for s in SP]))
    f.write(w16('fnt',FA)); f.write(w16('fnh',[H for H,_ in FONTS]))
with open(B+'laygs.h','w') as f:
    f.write('/* made by gs/mkgs.py */\n#define NF %d\n#define NR %d\n#define BARX0 %d\n#define BARX1 %d\n#define FW_ADDR 0x%04X\n'%(NF,NR,*BX,FA[0]))
    f.write('static const u16 bx0[8] = {%s};\nstatic const u16 bx1[8] = {%s};\n'%(','.join(str(a) for a,_ in BT),','.join(str(b) for _,b in BT)))
if '--view' in sys.argv:
    im=Image.new('RGB',(640,400))
    text(166,52,'00:45 / 07:39',0,15); text(166,70,'Total 74.26',0,15); text(166,87,'1965 Pop  SHUFFLE',1,GREY); text(166,95,'Sämplè Söng Ägypt',0,15); text(166,111,'The Beatles jgq',0,15); text(166,127,'Rubber Soul',0,15)
    text(10,115,'TRACK 5/9',0,15); text(10,133,'Playing',0,15); text(120,150,'MATSHITA CD-ROM CR-8004',2,GREY)
    for y in range(400):
        for x in range(640): im.putpixel((x,y),PAL[P[y//2][x//2]])
    im.save('/tmp/v.png')
    im=Image.new('RGB',(80*8,NR*4)); 
    for f in range(16):
        for y in range(NR):
            for x in range(80): b=frames[f*NR*40+y*40+x//2]; q=PAL[b>>(0 if x&1 else 4)&15]; im.putpixel((f%8*80+x,f//8*NR+y),q)
    q=lambda D,y0,n,yy: [im.putpixel((x,yy+y),PAL[D[y*160+x//2]>>(0 if x&1 else 4)&15]) for y in range(n) for x in range(320)]
    q(sel,0,19,160); q(barfull,0,16,182); im.resize((1280,632),0).save('/tmp/w.png')
