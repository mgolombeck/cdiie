# CD-Tontest fuer den IIgs (sound/): Lesen ueber SCSI auf drei Wegen, Ensoniq nachgebildet, Ton Punkt fuer Punkt verglichen
import os,sys,random; os.environ['GS']='1'; sys.argv=sys.argv[:1]
import a2e
a2e.B=a2e.HERE+'/../build/cdsound/' if hasattr(a2e,'HERE') else '../build/cdsound/'
from a2e import *
for n in('CD.NET','CD.PANEL','CD.TITLE','CD.COVER','CD.FIND','GS.SPLASH','GS.SCREEN','GS.FRAMES'): open(a2e.B+n,'wb').close()
random.seed(5)
class Doc:
    '''ES5503: 26320 Schritte je Sekunde; Sperre ($C03C Bit 7) kurz nach jedem Zugriff'''
    def __init__(s,m): s.m=m; s.r=[0]*256; s.ram=bytearray(65536); s.ctl=0; s.adr=0; s.old=0; s.t=0; s.acc=[0]*32; s.irq=[]; s.out=[[],[]]; s.busy=0; s.viol=0; s.rec=0
    def adv(s):
        n=int(s.m.cyc*26320.2/MHZ); k=n-s.t
        while k>0:
            st=min(k,64); k-=st; s.t+=st
            for o in range(6):
                c=s.r[0xA0+o]
                if c&1: continue
                f=s.r[o]|s.r[0x20+o]<<8; z=s.r[0xC0+o]; sz=256<<(z>>3&7); res=9+(z&7); sh=res+8-((z>>3&7)+8) if 0 else None
                span=1<<(17+(z&7)); a=s.acc[o]; b=a+f*st; unit=span//sz
                base=s.r[0x80+o]<<8&~(sz-1)
                if o in(0,1,2,3):
                    for i in range(-(-a//unit),min(-(-b//unit),sz)):
                        v=s.ram[base+i]
                        if v==0: s.viol+=1
                        s.out[o>>1].append(v)
                if b>=span:
                    b-=span
                    if c&8: s.irq.append(o); s.viol+=1   # hier soll nichts unterbrechen
                    if c>>1&3==3:
                        s.r[0xA0+o]|=1; q=o^1; s.r[0xA0+q]&=~1; s.acc[q]=0; b=0
                s.acc[o]=b
    def io(s,a,v):
        s.adv(); a&=3; g=s.m.cyc
        if a==0:
            if v>=0: s.ctl=v; return 0
            return (s.ctl&0x7F)|(0x80 if g<s.busy else 0)
        if a==1:
            if g<s.busy: s.viol+=1
            s.busy=g+6
            if s.ctl&0x40:
                if v>=0: s.ram[s.adr]=v
                x=s.old; s.old=s.ram[s.adr]
                if s.ctl&0x20: s.adr=(s.adr+1)&0xFFFF
                return x
            q=s.adr&255
            if v>=0:
                if 0xA0<=q<0xC0 and s.r[q]&1 and not v&1: s.acc[q-0xA0]=0
                s.r[q]=v; return 0
            x=s.old
            if q==0xE0: s.old=(s.irq.pop(0)<<1|0x41) if s.irq else 0xFF      # auch dieser Zugriff loescht die Meldung
            else: s.old=s.r[q]
            return x
        if v>=0: s.adr=(s.adr&0xFF00|v) if a==2 else (s.adr&255|v<<8); return 0
        return s.adr>>(8*(a-2))&255
class CDA(CD):
    ops=(0xD8,); rate=2; be=False
    def cmd(s,c):
        if c[0] in(0xD8,0xBE):
            s.log.append(bytes(c))
            if c[0] not in s.ops: return s.err(5,0x20)
            a=int.from_bytes(bytes(c[2:6]),'big'); n=int.from_bytes(bytes(c[6:10]),'big') if c[0]==0xD8 else c[6]<<16|c[7]<<8|c[8]
            s.at=(a,n); return 0,Lazy(s,a,n)
        return super().cmd(c)
    def sector(s,a):
        r=random.Random(a); v=r.randrange(-9000,9000); w=r.randrange(-9000,9000); o=b''
        for i in range(588):
            v=max(-32768,min(32767,v+r.randrange(-600,601))); w=max(-32768,min(32767,w+r.randrange(-600,601))); o+=struct.pack('>hh' if s.be else '<hh',v,w)
        return o
class Lazy:
    '''Daten, wie das Laufwerk sie liefert: rate-fache Geschwindigkeit, 100 ms bis zum Anfang, 64 KB Puffer'''
    def __init__(s,cd,a,n): s.cd=cd; s.a=a; s.n=n*2352; s.i=0; s.t=cd.m.cyc+(MHZ//10 if a!=getattr(cd,'nxt',None) else MHZ//200); cd.nxt=a+n; s.buf=b''; s.k=-1
    def ready(s): 
        k=(s.cd.m.cyc-s.t)*176400*s.cd.rate/MHZ; 
        if k-s.i>65536: s.t+=int((k-s.i-65536)*MHZ/(176400*s.cd.rate))
        return s.i<k
    def left(s): return s.n-s.i
    def cur(s):
        k=s.i//2352
        if k!=s.k: s.k=k; s.buf=s.cd.sector(s.a+k)
        return s.buf[s.i%2352]
class Card(SCSI):
    '''High-Speed-Karte mit Pseudo-DMA und echtem DMA (nach MAME a2hsscsi)'''
    dma=False; dead=False; lz=None; act=False; drq=0; t0=0; atn=False
    def step(s):
        if s.phase=='cmd':
            s.req=1
            if len(s.c)<(6 if s.c[0]<0x20 else 12 if s.c[0]>=0xA0 else 10): return
            s.stat,d=s.d[s.tgt].cmd(s.c)
            if isinstance(d,Lazy): s.lz=d; s.phase='in'; s.q=[0]; s.req=0; return
            s.q=list(d); s.phase='in' if s.q else 'st'; s.lz=None
            if not s.q: s.q=[s.stat]
        elif s.phase=='in' and s.lz: s.adv1(); s.req=1 if s.phase=='st' else 0
        elif s.phase=='mo': s.ab=s.r[0]; s.tgt=None; s.phase=None; s.req=0
        else: super().step()
    def adv1(s):
        s.lz.i+=1
        if not s.lz.left(): s.lz=None; s.phase='st'; s.q=[s.stat]; s.req=1
    def pump(s):
        if s.phase=='in' and s.r[1]&2: s.phase='mo'; s.lz=None; s.req=1
        if s.lz and not s.req and s.lz.ready() and not s.r[1]&0x10: s.req=1; s.q=[s.lz.cur()]
        if s.act and s.r[2]&2 and not s.drq and s.req and s.phase=='in' and s.r[3]==1: s.drq=1
        # echtes DMA: ein Byte je Mikrosekunde, der Prozessor steht so lange
        while s.act and s.hsr[12]&2 and s.drq and s.dma:
            a=s.hsr[8]|s.hsr[9]<<8; n=s.hsr[10]|s.hsr[11]<<8
            if not n: break
            s.m.ram[0][a]=s.take(); a=a+1&0xFFFF; n=n+1&0xFFFF; s.hsr[8]=a&255; s.hsr[9]=a>>8; s.hsr[10]=n&255; s.hsr[11]=n>>8; s.m._cyc.value+=3
            if s.lz and not s.req and s.lz.ready(): s.req=1; s.q=[s.lz.cur()]
            if s.req and s.phase=='in': s.drq=1
            if not n: s.act=False; s.drq=0
    def take(s):
        b=s.q[0]; s.drq=0
        if s.lz: s.adv1(); s.req=1 if s.phase=='st' else 0
        else: SCSI.step(s)
        return b
    def bus(s):
        v=super().bus() if s.phase!='mo' else 0x40|(0x20 if s.req else 0)|0x18
        return v
    def rd(s,r):
        s.pump()
        if r==5: return (0x40 if s.drq else 0)|(8 if s.phase=={0:None,1:'in',3:'st',2:'cmd',7:'mi',6:'mo'}[s.r[3]&7] else 0)
        if r==6: 
            if s.dead: return 0
            assert s.hsr[12]&1 and s.drq,'Pseudo-DMA ohne DRQ'; b=s.take(); return b
        if r==12: return s.hsr[12]&0x2B|(0x40 if s.dma else 0)
        return super().rd(r)
    def wr(s,r,v):
        s.pump()
        if r==7: s.act=True; return
        if r==2 and not v&2: s.act=False; s.drq=0
        if r==1 and s.phase=='mo':
            o=s.r[1]; s.r[1]=v
            if v&0x10 and not o&0x10: s.req=0
            if o&0x10 and not v&0x10: s.step()
            return
        super().wr(r,v)
def go(ops=(0xD8,),dma=False,rate=2,be=False,hs=True,drive=True,dead=False,fast=1):
    m=Machine({}); m.S.value=0xFF; doc=Doc(m); old=m.gsio
    def gs(a,v): return doc.io(a,v) if a>=0xC03C else old(a,v)
    CB=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_int,ctypes.c_int); m._gs=CB(gs); ctypes.c_void_p.in_dll(m.L,'gs_cb').value=ctypes.cast(m._gs,ctypes.c_void_p).value
    ctypes.c_int.in_dll(m.L,'acc').value=fast; m.ram[0xE1][0xCA]=9; m.ram[0xE1][0xC0]=0
    cd=CDA(m,TR,END); cd.ops=ops; cd.rate=rate; cd.be=be; cd.name=b'SONY    CD-ROM CDU-8003A '
    sc=None
    if drive: sc=Card(m,{3:cd},hs); sc.dma=dma; sc.dead=dead; m.scsi(5,sc)
    return m,doc,cd,sc
def scr(m):
    r=m.ram[0]; return [''.join(chr(r[0x400+(y&7)*128+(y>>3)*40+x]&127) for x in range(40)).rstrip() for y in range(24)]
def show(m): print('\n'.join('   |'+l for l in scr(m)))
def want(cd,a,n,ch,be=False,mean=False):
    o=[]
    for k in range(n):
        d=struct.unpack('>1176h' if be else '<1176h',cd.sector(a+k))[ch::2]
        for i in range(0,588,2):
            v=(((d[i]+32768)>>1)+((d[i+1]+32768)>>1)+(d[i+1]&1))>>8 if mean else ((d[i]>>8)+128)
            o.append(v or 1)
    return o

def play(m,doc,sec=None,keys='P'):
    """spielt; liefert die Punkte, die zu hoeren waren (links, rechts)"""
    doc.out[0].clear(); doc.out[1].clear(); m.type(keys); m.run(.3)
    m.run(sec or 60,until=(lambda: m.b('psecs') and not m.b('playing') and scr(m)[21]=='') if not sec else None); sec or m.run(.3)
    return doc.out
def cmpr(o,w):
    """groesstes gemeinsames Stueck ab dem Anfang"""
    for i,(x,y) in enumerate(zip(o,w)):
        if x!=y: return i
    return min(len(o),len(w))
def kbs(m,i): return m.b('kb',2*i)|m.b('kb',2*i+1)<<8
def w(m,n): return m.b(n)|m.b(n,1)<<8
if __name__=='__main__':
    A=TR[0]-150
    m,doc,cd,sc=go(fast=5); m.run(2); check('CD SOUND TEST' in scr(m)[0] and 'High-Speed, slot 5, DMA off' in scr(m)[3] and 'CDU-8003A' in scr(m)[4] and '1 of 9' in scr(m)[5],'Karte, Laufwerk, Titel erkannt'); show(m)
    m.type('R'); m.run(1); m.run(40,until=lambda: scr(m)[21]==''); show(m)
    check(m.b('op')==0xD8 and not m.b('bige') and m.b('way')==1 and kbs(m,1)>kbs(m,0)>0,'Beschleuniger: beide Wege gemessen, Pseudo-DMA gewaehlt: %d, %d KB/s'%(kbs(m,0),kbs(m,1)))
    check(280<kbs(m,1)<360,'nicht schneller als das Laufwerk')
    for fi,k in ((m.b('fine'),''),(1-m.b('fine'),'Q')):
        if k: m.type(k); m.run(.3)
        o=play(m,doc); n=[cmpr(o[c],want(cd,A,2250,c,mean=bool(fi))) for c in(0,1)]; show(m)
        check(n[0]>=661500-20 and n[1]>=661500-20,'30 s stereo, %s: jeder Punkt stimmt (%d, %d)'%('fein' if fi else 'schnell',*n))
        check(w(m,'pgaps')==0 and 28<=w(m,'psecs')<=31,'keine Aussetzer, %d s, Reserve %d %%'%(w(m,'psecs'),w(m,'pres'))); check(not doc.viol,'Ensoniq: nie 0, nie zu schnell')
    m.type('S'); m.run(.3); o=play(m,doc,4); m.type(' '); m.run(3); check(o[0][:60000]==o[1][:60000] and len(o[0])>60000 and w(m,'pgaps')==0,'Mono: beide Seiten gleich'); check(sc.ab==6 and sc.tgt is None,'Abbruch: Laufwerk mit ABORT angehalten, Bus frei')
    check(doc.r[0xA0]&1 and doc.r[0xA1]&1 and doc.r[0xA2]&1 and doc.r[0xA3]&1,'danach still')
    m.type([21]); m.type('S'); m.run(.5); o=play(m,doc,3); m.type(' '); m.run(3); check(cmpr(o[0],want(cd,TR[1]-150,60,0,mean=m.b('fine')))>=60*294,'Titel 2 von seinem Anfang an'); m.type([27]); m.run(2); check(m.quit and not sc.viol and not m.badw.value and all(doc.r[0xA0+i]&1 for i in range(4)),'Ende: zurueck zu ProDOS, sauber')
    m,doc,cd,sc=go(); m.run(2); m.type('R'); m.run(1); m.run(60,until=lambda: scr(m)[21]==''); check(0<kbs(m,1)<177,'ohne Beschleuniger: Pseudo-DMA zu langsam (%d KB/s)'%kbs(m,1)); play(m,doc); show(m); check(w(m,'pgaps')>0,'zu langsam: Aussetzer gemeldet (%d)'%w(m,'pgaps')); check(not doc.viol,'Ensoniq sauber')
    m.type('D'); m.run(.5); check('DMA switch' in scr(m)[21],'DMA-Schalter aus: Hinweis')
    m,doc,cd,sc=go(dma=True); m.run(2); m.type('D'); m.run(1); check('AppleSqueezer' in scr(m)[21],'DMA: Warnung'); m.type('Y'); m.run(1); m.run(40,until=lambda: scr(m)[21]==''); show(m); check(kbs(m,2)>200 and m.b('way')==2,'echtes DMA: %d KB/s'%kbs(m,2))
    o=play(m,doc); show(m); n=[cmpr(o[c],want(cd,A,2250,c,mean=bool(m.b('fine')))) for c in(0,1)]; check(min(n)>=661480 and w(m,'pgaps')==0,'DMA ohne Beschleuniger, 30 s stereo: jeder Punkt stimmt (%d, %d), Reserve %d %%'%(*n,w(m,'pres')))
    o=play(m,doc,3); m.type(' '); m.run(2); check(sc.tgt is None and doc.r[0xA0]&1 and w(m,'pgaps')==0,'DMA: Abbruch sauber')
    m.type('S'); m.run(.3); o=play(m,doc); show(m); W=[]
    for k in range(2250):
        d=struct.unpack('<1176h',cd.sector(A+k)); W+=[((d[i]>>8)+128+(d[i+1]>>8)+128)>>1 or 1 for i in range(0,1176,4)]
    check(cmpr(o[0],W)>=661480 and w(m,'pgaps')==0,'DMA ohne Beschleuniger, 30 s mono: jeder Punkt stimmt (%d), Reserve %d %%'%(cmpr(o[0],W),w(m,'pres')))
    m,doc,cd,sc=go(ops=(0xBE,),be=True,fast=5); m.run(2); m.type('R'); m.run(1); m.run(40,until=lambda: scr(m)[21]==''); o=play(m,doc,3); m.type(' '); m.run(2); check(m.b('op')==0xBE and m.b('bige')==1 and cmpr(o[0],want(cd,A,80,0,be=True))>=80*294 and cmpr(o[1],want(cd,A,80,1,be=True))>=80*294,'Befehl BE, hohes Byte zuerst')
    m,doc,cd,sc=go(ops=(),fast=5); m.run(2); m.type('R'); m.run(3); show(m); check('sends no sound' in scr(m)[21],'Laufwerk ohne Tonausgabe: Meldung')
    m,doc,cd,sc=go(dead=True,fast=5); m.run(2); m.type('R'); m.run(12); check(m.b('ok',1)==2 and m.b('way')==0 and 'does not work here' in scr(m)[10],'Pseudo-DMA liefert Falsches: erkannt, nicht benutzt')
    m,doc,cd,sc=go(hs=False,fast=5); m.run(2); m.type('R'); m.run(1); m.run(40,until=lambda: scr(m)[21]==''); check(kbs(m,0)>0 and m.b('ok',1)==2,'Rev. C: nur Byte fuer Byte')
    m,doc,cd,sc=go(drive=False); m.run(2); show(m); o=play(m,doc,5); m.type(' '); m.run(2); check(len(o[0])>80000 and len(set(o[0]))>40 and o[0][:588]==o[0][588:1176] and w(m,'pgaps')==0,'ohne Karte: Prueftoene'); m.type([27]); m.run(1); check(m.quit,'Ende')
    m,doc,cd,sc=go(fast=5); cd.disc=False; m.run(3); check('audio CD' in scr(m)[21],'keine CD: Hinweis'); cd.disc=True; cd.ua=True; m.type(' '); m.run(2); check(m.b('t1')==9,'CD eingelegt')
    done()
