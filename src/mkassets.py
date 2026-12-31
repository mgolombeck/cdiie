# Baut die Daten des CD-Spielers aus Daniels Disk (MAINDHR, MAINSHR, FASTFONT)
import os,sys; R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'
import glob,math,sys
sys.path.insert(0,R+'tools')
from PIL import Image
from dhr import rows,PAL
from ff import g as glyph,W as FW
B=R+'build/'
raw=open(glob.glob(R+'build/art/MAINDHR*')[0],'rb').read()+bytes(8)
P=[r[:] for r in rows(raw[:8192],raw[8192:])]
NF=12; C0,NC=5,22; Y0,NR=27,75; CX,CY,RX,RY=109.5,64.0,73.0,37.5
# The edge of the disc, drawn anew in single dots (Daniel's is cut off straight on the left):
# outside black, then a white ring, five dots wide at the sides
def half(y,rx,ry):
    t=1-((y-CY)/ry)**2
    return rx*math.sqrt(t) if t>0 else -1
def light(x,y,th):               # the rings are round: only their light turns, two arcs white, two light blue
    return math.cos(2*(math.atan2((y-CY)/RY,(x-CX)/RX)-th-.7))>-.35 or 11>>(x&3)&1
def edge(L,y,th=0):
    o=half(y,RX,RY); i=half(y,RX-5,RY-1.7)
    for x in range(C0*7,(C0+NC)*7):
        d=abs(x-CX)
        if d>o: L[x]=0
        elif d>i or o-d<4.5: L[x]=int(light(x,y,th))
shr=Image.open(R+'build/art/shr.png').convert('RGB')
def nib(y,x): return sum(P[y][x*4+k]<<k for k in range(4))
def lum(x,y):
    x=min(max(x,0),318.99); y=min(max(y,0),198.99); xi,yi=int(x),int(y); s=0
    # 3x3 gemittelt: loest die Rasterung der Vorlage auf
    n=0
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            r,g_,b=shr.getpixel((min(319,max(0,xi+dx)),min(199,max(0,yi+dy)))); s+=.3*r+.55*g_+.15*b; n+=1
    return s/n
# Verlauf dunkel -> hell in Daniels Farben: Dunkelblau, Mittelblau, Hellblau, Weiss
RAMP=[(48,1),(100,3),(165,11),(215,15)]
BAY=[[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]
def ramp(l,x,y):
    t=(BAY[y&3][x&3]+.5)/16
    if l<=RAMP[0][0]: return RAMP[0][1]
    for (a,ca),(b,cb) in zip(RAMP,RAMP[1:]):
        if l<b: return cb if (l-a)/(b-a)>t else ca
    return 15
spans=[]                         # je Zeile: aussen von/bis, Nabe von/bis (Farbpunkte 0..41 ab Zelle 4)
RI=.20; RO=.955; RN=.155; RH=.095      # hub as seen by the cover, disc, ring of the hole, hole
for r in range(NR):
    y=Y0+r; dy=(y-CY)/RY
    def sp(R):
        if abs(dy)>=R: return None
        h=RX*math.sqrt(R*R-dy*dy); return (CX-h)/4,(CX+h)/4
    i=sp(RI); o=half(y,RX-5,RY-1.7)     # only colour dots that are inside of the ring as a whole
    a=math.ceil((CX-o)/4)-7; b=math.floor((CX+o+1)/4)-1-7
    if o<0 or b<a: spans.append((1,0,1,0)); continue
    if i: c,d=math.floor(i[0])-7,math.ceil(i[1])-7
    else: c,d=1,0
    spans.append((a,b,c,d))
def inside(r,x):
    a,b,c,d=spans[r]; return a<=x<=b and not (c<=d and c<=x<=d)
def cells(bits):
    return [sum(bits[c*7+k]<<k for k in range(7)) for c in range(80)]
frames=bytearray()
for f in range(NF):
    th=2*math.pi*f/NF; co,si=math.cos(th),math.sin(th)
    for r in range(NR):
        y=Y0+r; L=P[y][:]
        for x in range(2,42):
            ax=(x+7)*4+1.5; dx=(ax-CX)/RX; dy=(y-CY)/RY
            if math.hypot(dx,dy)<RN+.02: continue
            # Drehung im Uhrzeigersinn: rueckwaerts abtasten
            sx=dx*co+dy*si; sy=-dx*si+dy*co
            c=ramp(lum(62.3+sx*39,66.3+sy*38),x,y)
            for k in range(4): L[(x+7)*4+k]=c>>k&1
        edge(L,y,th)
        for x in range(80,140):                     # the hole and its ring
            q=math.hypot((x-CX)/RX,(y-CY)/RY)
            if q<RN: L[x]=int(q>RH and light(x,y,th))
        ce=cells(L)[C0:C0+NC]
        frames+=bytes(ce[c] for c in range(NC) if (C0+c)%2==0)+bytes(ce[c] for c in range(NC) if (C0+c)%2==1)
open(B+'frames.bin','wb').write(frames)
# Hintergrund: Daniels Bild ohne die veraenderlichen Teile
def wipe(x0,x1,y0,y1):
    for y in range(y0,y1+1):
        for x in range(x0,x1+1): P[y][x]=0
for b in ((286,470,50,78),(286,559,96,107),(286,559,112,124),(0,186,112,138),(186,559,140,151)): wipe(*b)
wipe(14,545,155,165)
def text(x,y,s,dbl=True):
    for ch in s:
        G=glyph(ord(ch),9); w=FW[ord(ch)]
        for r in range(9):
            for k in range(min(w,12)):
                if G[r][k]:
                    for q in range(2 if dbl else 1): P[y+r][x+k*(2 if dbl else 1)+q]=1
        x+=w*(2 if dbl else 1)
    return x
text(276-2*sum(FW[ord(c)] for c in 'album:')+4,129,'album:')
out=[bytearray(8192),bytearray(8192)]
for y in range(192):
    ce=cells(P[y]); o=(y&7)*1024+((y>>3)&7)*128+(y>>6)*40
    for c in range(80): out[c&1][o+c//2]=ce[c]
# Bild 0 der CD gleich einsetzen
for r in range(NR):
    y=Y0+r; o=(y&7)*1024+((y>>3)&7)*128+(y>>6)*40
    for k in range(11): out[0][o+3+k]=frames[r*22+k]; out[1][o+2+k]=frames[r*22+11+k]
open(B+'bg.bin','wb').write(out[0]+out[1])
# Farbtafel: RGB 4:4:4 -> naechste DHR-Farbe, zwei je Byte
def near(r,g_,b): return min(range(16),key=lambda k:3*(PAL[k][0]-r)**2+5*(PAL[k][1]-g_)**2+2*(PAL[k][2]-b)**2)
T=[near((i>>8)*17,(i>>4&15)*17,(i&15)*17) for i in range(4096)]
open(B+'rgb.bin','wb').write(bytes(T[i]|T[i+1]<<4 for i in range(0,4096,2)))
open(B+'CD.DATA','wb').write(frames+open(B+'rgb.bin','rb').read())
import sys,glob
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools'))
from pack import pack,unpack
def packed(n,d):
    p=pack(d); assert unpack(p)==d; open(B+n,'wb').write(p)
packed('CD.SCREEN',bytes(out[0]+out[1]))
packed('CD.SPLASH',open(glob.glob(B+'art/SPLASH.A2FC*')[0],'rb').read().ljust(16384,b'\0'))
# Schrift: ASCII 32..127, dann Latin-1 $C0..$FF aus dem Mac-Zeichensatz
sub={'Ì':'I','Í':'I','Î':'I','Ï':'I','Ð':'D','Ý':'Y','Þ':'P','ð':'d','ý':'y','þ':'p','×':'x','È':'E','Ê':'E','Ë':'E','Á':'A','Â':'A','Ò':'O','Ó':'O','Ô':'O','Ù':'U','Ú':'U','Û':'U'}
fo=bytearray(); fw=bytearray()
for c in list(range(32,128))+list(range(0xC0,0x100)):
    ch=bytes([c]).decode('latin-1'); ch=sub.get(ch,ch)
    try: m=ch.encode('mac_roman')[0]
    except UnicodeEncodeError: m=ord('?')
    if c==127: m=32
    G=glyph(m,9); w=min(FW[m],9)
    if all(G[r][:3]==[1,1,1] for r in (0,)) and m>0xD8: G=glyph(ord('?'),9)
    fw.append(w); fo+=bytes(sum(G[r][k]<<k for k in range(8)) for r in range(9))
def asm(n,b): return f'{n}:\n'+''.join('        .byte '+','.join('$%02X'%v for v in b[i:i+16])+'\n' for i in range(0,len(b),16))
with open(B+'font.inc','w') as f: f.write(asm('_font',fo)+asm('_fwid',fw))
# Druck des Bildes auf die CD: Schrittweiten 8.8 fuer 12 Stellungen, Quelle 64 x 64
S=[]
for f in range(NF):
    th=2*math.pi*f/NF; co,si=math.cos(th),math.sin(th); K=31.5/RO
    ux,vx=4/RX*co*K,-4/RX*si*K; uy,vy=si/RY*K,co/RY*K
    dx,dy=((7*4+1.5)-CX)/RX,(Y0-CY)/RY
    u0=32+(dx*co+dy*si)*K; v0=32+(-dx*si+dy*co)*K
    S.append([round(v*256)&0xFFFF for v in (ux,vx,uy,vy,u0,v0)])
with open(B+'rot.inc','w') as f:
    for k,n in enumerate(('rt_ux','rt_vx','rt_uy','rt_vy','rt_u0','rt_v0')):
        f.write(asm(n+'l',[s[k]&255 for s in S])+asm(n+'h',[s[k]>>8 for s in S]))
    for k,n in enumerate(('sp_a','sp_b','sp_c','sp_d')): f.write(asm(n,[s[k]&255 for s in spans]))
    f.write(asm('rowlo',[((y&7)*1024+((y>>3)&7)*128+(y>>6)*40)&255 for y in range(192)]))
    f.write(asm('rowhi',[32+(((y&7)*1024+((y>>3)&7)*128+(y>>6)*40)>>8) for y in range(192)]))
print(len(frames),len(fo),spans[0],spans[37])
