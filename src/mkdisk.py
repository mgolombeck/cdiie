#!/usr/bin/env python3
# ProDOS-Disk bauen: mkdisk.py ziel.po bloecke volume bootdisk
# Startbloecke und die Datei PRODOS kommen aus bootdisk (ein startfaehiges Abbild)
import sys,datetime
out,blocks,vol,bootf=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4]
GS=sys.argv[5:]==['gs']                  # version for the IIgs
B='../build/gs/' if GS else '../build/'
rd=lambda f:open(f,'rb').read()
def prodos(f):
    d=rd(f); B=lambda n:d[n*512:n*512+512]; b=2
    while b:
        k=B(b)
        for e in range(13):
            x=k[4+e*39:43+e*39]
            if x[0]>>4==2 and x[1:1+(x[0]&15)]==b'PRODOS':
                i=B(x[17]|x[18]<<8); n=int.from_bytes(x[21:24],'little')
                return b''.join(B(i[j]|i[256+j]<<8) for j in range((n+511)//512))[:n]
        b=k[2]|k[3]<<8
    sys.exit('kein PRODOS auf '+f)
import glob,os
LOADER=([os.environ['LOADER']] if 'LOADER' in os.environ else [])+glob.glob('/usr/share/cc65/target/apple2enh/util/loader.system')+glob.glob('/opt/homebrew/share/cc65/target/apple2enh/util/loader.system')+glob.glob('/usr/local/share/cc65/target/apple2enh/util/loader.system')
if not LOADER: sys.exit('loader.system von cc65 nicht gefunden: Pfad in LOADER angeben')
files=[('PRODOS',0xFF,0,prodos(bootf)),
 ('CD.SYSTEM',0xFF,0x2000,rd(LOADER[0])),
 ('CD',0x06,0x4000,rd(B+'CD.as')[58:]),
 *([('GS.SPLASH',0x06,0,rd(B+'GS.SPLASH')),('GS.SCREEN',0x06,0,rd(B+'GS.SCREEN')),('GS.FRAMES',0x06,0,rd(B+'GS.FRAMES'))] if GS else [('CD.SPLASH',0x06,0,rd(B+'CD.SPLASH')),('CD.SCREEN',0x06,0,rd(B+'CD.SCREEN')),('CD.DATA',0x06,0x4000,rd(B+'CD.DATA'))]),
 ('CD.PANEL',0x06,0x2000 if GS else 0x9500,rd(B+'CD.PANEL')),('CD.NET',0x06,0x2000 if GS else 0x9500,rd(B+'CD.NET')),
 ('CD.TITLE',0x06,0xB3E0,rd(B+'CD.TITLE')),('CD.COVER',0x06,0xB3E0,rd(B+'CD.COVER')),
 ('CD.FIND',0x06,0xB3E0,rd(B+'CD.FIND')),
 ('CDDB',0x0F,0,None)]
if sys.argv[5:]==['sound']:              # the CD sound test
    B='../build/cdsound/'
    files=[files[0],('CDSOUND.SYSTEM',0xFF,0x2000,rd(LOADER[0])),('CDSOUND',0x06,0x4000,rd(B+'CD.as')[58:])]
img=bytearray(blocks*512); img[:1024]=rd(bootf)[:1024]
bm=(blocks+4095)//4096; nxt=6+bm
def alloc():
    global nxt
    if nxt>=blocks: sys.exit('Disk voll')
    nxt+=1; return nxt-1
def put(b,d): img[b*512:b*512+len(d)]=d
n=datetime.date(2026,12,29); date=((n.year%100)<<9|n.month<<5|n.day).to_bytes(2,'little')+bytes([0,18])
w2=lambda v:v.to_bytes(2,'little')
ents=[]
for name,ty,aux,d in files:
    i=len(ents)
    if d is None:
        k=alloc(); h=bytearray(512); nm=name.encode()
        h[4]=0xE0|len(nm); h[5:5+len(nm)]=nm; h[20]=0x75; h[28:32]=date; h[34]=0xC3; h[35]=39; h[36]=13; h[39:41]=w2(2); h[41]=i+2; h[42]=39
        put(k,h); st,used,eof=0xD,1,512
    elif len(d)<=512: k=alloc(); put(k,d); st,used,eof=1,1,len(d)
    else:
        assert len(d)<=131072; k=alloc(); ix=bytearray(512); used=1
        for j in range(0,len(d),512):
            b=alloc(); put(b,d[j:j+512]); ix[j//512]=b&255; ix[256+j//512]=b>>8; used+=1
        put(k,ix); st,eof=2,len(d)
    nm=name.encode(); e=bytes([st<<4|len(nm)])+nm.ljust(15,b'\0')+bytes([ty])+w2(k)+w2(used)+eof.to_bytes(3,'little')+date+bytes([0,0,0xC3])+w2(aux)+date+w2(2)
    assert len(e)==39; ents.append(e)
assert len(ents)<=12 or len(ents)<=50
v=vol.encode(); h=bytes([0xF0|len(v)])+v.ljust(15,b'\0')+bytes(8)+date+bytes([0,0,0xC3,39,13])+w2(len(ents))+w2(6)+w2(blocks)
assert len(h)==39
for b in range(2,6): put(b,w2(b-1 if b>2 else 0)+w2(b+1 if b<5 else 0))
put(2,w2(0)+w2(3)+h+b''.join(ents[:12]))
for k in range(12,len(ents),13): put(3+(k-12)//13,w2(2+(k-12)//13)+w2(4+(k-12)//13 if 3+(k-12)//13<5 else 0)+b''.join(ents[k:k+13]))
for b in range(nxt,blocks): img[6*512+b//8]|=0x80>>(b&7)
open(out,'wb').write(img); print(out,'belegt',nxt,'von',blocks,'frei',blocks-nxt)
