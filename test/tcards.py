from tnet import *
class RamFAST:
    """Firmware laut Programmer's Specifications: STATUS $01, READ $08, WRITE $09"""
    def __init__(s,devs): s.d=devs; s.n=0; s.bad=[]
    def rd(s,r): s.bad.append(('rd',r)); return 0xFF
    def wr(s,r,v): s.bad.append(('wr',r,v))
    def sp(s,m,c,cl):
        r=m.ram[0]; u=r[cl+1]; s.n+=1
        if c==0:
            if u==0x80 and r[cl+4]==1:
                b=m.w(cl+2)
                for i,x in enumerate(b'CVT3\x51\x22'+bytes(250)): r[b+i]=x
                return 0,256
            return 0x21,0
        assert c in(8,9) and r[cl]==4 and 0x80<=u<=0x87 and r[cl+4]==0xFF,(c,bytes(r[cl:cl+9]).hex())
        p,n,b=m.w(cl+2),m.w(cl+5),m.w(cl+7); cdb=[r[p+i] for i in range(12)]; d=s.d.get(u&7)
        if d is None: return 0x2F,0
        st,q=d.cmd(cdb[:6 if cdb[0]<0x20 else 10])
        if st:
            _,q=d.cmd([3,0,0,0,18,0])
            for i,x in enumerate(q): r[p+12+i]=x
            return 0x27,len(q)
        assert bool(q)==(c==8),'Datenrichtung %02X'%cdb[0]
        for i,x in enumerate(q[:n]): r[b+i]=x
        return 0,min(n,len(q))
class CMS(SCSI):
    def __init__(s,m,devs): super().__init__(m,devs); s.bad=[]
    def rd(s,r):
        if r>7: s.bad.append(r); return 1
        return super().rd(r)
    def wr(s,r,v):
        if r>7 and r!=13: s.bad.append((r,v))
        if r<8: super().wr(r,v)
def boot(kind,apple,ident=3,conf=None,net=None,slot=5):
    m=Machine({}); cd=CD(m,TR,END,apple)
    if conf is not None: m.fs['CD.CONF']=conf
    if kind=='ram': c=RamFAST({ident:cd}); m.card(slot,{1:0x20,3:0,5:3,7:0,0xFF:0x0A},c); m.traps[0xC000+slot*256+13]=1
    else: c=CMS(m,{ident:cd}); m.card(slot,{1:0x20,3:0,5:3,7:0x3C,0xFF:0x20},c)
    n=None
    if net: n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09'); f=neta.Fuji(n) if net=='fuji' else neta.Uth(n); m.card(2,{1:0x20,3:0,5:3,7:0,0xFF:0x0A} if net=='fuji' else {},f); m.traps[0xC20D]=1
    m.run(12,until=lambda:m.b('disc')==1); m.run(5); return m,cd,c,n
def conf(slot):
    m=Machine({}); m.run(4); a=m.sym('cf'); n=99; c=bytearray(m.ram[0][a+i] for i in range(n)); return m,c,a
def play(m,cd,t,apple):
    check(m.b('disc')==1 and m.b('ndrv')==1 and m.b('t1')==9 and m.b('mode')==(1 if apple else 2),t+'Laufwerk, Verzeichnis')
    m.type(' '); m.run(3); check(cd.state=='play' and m.b('trk')==1,t+'spielt')
    m.type('n'); m.run(1.5); m.type(' '); m.run(1); check(cd.state=='pause' and m.b('trk')==2,t+'naechster, Pause'); m.type(' '); m.run(1)
    m.type('x'); m.run(3); e=cd.start(3); cd.play(e-60,e); m.run(4); check(cd.state=='play' and m.b('trk')==2,t+'Titel wiederholt')
    m.type('s'); m.run(3); m.type(' '); m.run(3); check(cd.state=='play',t+'Stop und wieder Start')
    m.type('e'); m.run(3); ok=not cd.disc; cd.disc=cd.ua=cd.spin=True; m.run(8); check(ok and cd.state=='play',t+'Auswerfen, Einlegen')
for apple in(False,True):
    n='AppleCD SC' if apple else 'SCSI-2'
    m,cd,c,_=boot('ram',apple,7 if apple else 2); play(m,cd,'RamFAST, %s: '%n,apple); check(not c.bad,'RamFAST: keine direkten Registerzugriffe %s'%c.bad[:3])
# CMS: ohne Einstellung nicht angetastet, ueber die Einstellung gefunden
m,cd,c,_=boot('cms',False); check(not m.b('ndrv') and not c.bad and c.n==0,'CMS ohne Einstellung: nicht angetastet'); m.shot(HERE_+'/out/nocard.png')
m.type('o'); m.run(3); m.type([10]*6+[21]*5+[27]); m.run(12)
check(m.b('ndrv')==1 and m.b('disc')==1,'CMS: nach Wahl von Steckplatz 5 gefunden'); play(m,cd,'CMS, SCSI-2: ',False)
check(not c.bad and not c.viol,'CMS: nur die 5380-Register benutzt %s'%c.bad[:3])
k=m.fs['CD.CONF']; m,cd,c,_=boot('cms',True,conf=k); play(m,cd,'CMS (Einstellung gemerkt), AppleCD SC: ',True)
# RamFAST zusammen mit FujiNet: beide ueber SmartPort-Firmware, Abfragen verschraenkt
m,cd,c,n=boot('ram',False,net='fuji'); m.type(' '); t=m.run(60,until=lambda:m.b('printed')==1); check(t and m.cstr('titles',32)=='Über den Wolken','RamFAST + FujiNet: Titel und Bild'); m.run(2); check(m.b('disc')==1 and not c.bad,'RamFAST + FujiNet: CD laeuft weiter')
m,cd,c,n=boot('ram',False,net='uth'); t=m.run(60,until=lambda:m.b('printed')==1); check(bool(t) and not c.bad,'RamFAST + Uthernet II')
done()
