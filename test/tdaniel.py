# Daniels IIe: High-Speed-SCSI-Karte, AppleCD 300, Uthernet II, dazu Disk II und Super Serial Card
from tnet import *
class CD300(CD):
    """nach dem Einlegen und nach START erst nach einigen Sekunden bereit"""
    ready=0
    def insert(s): s.disc=s.ua=s.spin=True; s.ready=s.m.cyc+int(6*MHZ); s.state='idle'
    def cmd(s,c):
        if c[0] not in(3,0x12,0x1B,0x1E) and s.disc and s.m.cyc<s.ready and not s.ua: s.log.append(bytes(c)); return s.err(2,4)
        return super().cmd(c)
class Untouched:
    def __init__(s): s.w=[]
    def rd(s,r): s.w.append(r); return 0
    def wr(s,r,v): s.w.append((r,v))
for sl,ut in ((7,3),(5,3),(7,4),(7,1),(4,7),(2,5)):
    m=Machine({}); cd=CD300(m,TR,END); cd.ready=int(5*MHZ); sc=SCSI(m,{3:cd},True); m.scsi(sl,sc)
    n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09'); m.card(ut,{},neta.Uth(n)); d2=Untouched(); m.card(6,{1:0x20,3:0,5:3,7:0x3C,0xFF:0},d2)
    if 2 not in(sl,ut): m.card(2,{5:0x38,7:0x18,0xB:1,0xC:0x31},Untouched())
    t=m.run(60,until=lambda:m.b('printed')==1); a=m.cyc/MHZ; m.run(1); m.type('' if m.b('st') else ' '); m.run(3)
    k='SCSI %d, Uthernet %d: '%(sl,ut)
    check(t and cd.state=='play' and m.cstr('titles',4*61)=='Sample Song',k+'Titel, Bild, Wiedergabe nach %.0f s'%a)
    m.type('e'); m.run(4); g=not cd.disc; cd.insert(); m.run(14); check(g and cd.state=='play' and m.b('disc')==1,k+'Auswerfen, Einlegen mit Anlaufzeit')
    m.type('s'); m.run(3); cd.disc=False; m.run(3); check(m.b('disc')==0,k+'im Stillstand entnommen erkannt')
    check(not d2.w and not sc.viol and sc.hsr[12]==0x2B,k+'Diskettenkarte nicht beruehrt, SCSI-Karte wie vorgefunden')
done()
