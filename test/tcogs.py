# CoGS mit Laufwerks-Firmware (SmartPort-Kennung $20/$00/$03/$00): im echten Geraet immer so
from tnet import *
import os
GSV=os.environ.get('GS')
class CogSP(neta.Cog):
    def __init__(s,n): super().__init__(n); s.spc=[]; s.w=[]
    def sp(s,m,c,cl): s.spc.append(c); return 0x28,0
    def wr(s,r,v): s.w.append((r,v)); super().wr(r,v)
def mk(slot,scsi=5,net=0,sig=True,fb=0,stale=b''):
    m=Machine({}); cd=CD(m,TR,END); m.scsi(scsi,SCSI(m,{3:cd},True)); n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09'); d=CogSP(n); d.c.rx+=stale
    m.card(slot,{1:0x20,3:0,5:3,7:0,0xFB:fb,0xFF:0x0A} if sig else {},d); m.traps[0xC00D+slot*256]=1
    return m,cd,n,d
for slot in (7,5,4,3,2,1):
    m,cd,n,d=mk(slot,5 if slot!=5 else 7); t=m.run(60,until=lambda:m.b('printed')==1); m.run(1)
    check(t and m.b('ncard')==2 and m.cstr('titles',4*61)=='Sample Song' and m.b('ndrv')==1 and not m.badw.value,'CoGS mit Laufwerks-Firmware in Slot %d: Titel und Huelle'%slot) or print(m.b('ncard'),m.b('nerr'),m.b('ndrv'))
    check(all(r in(0,4) for r,v in d.w),'  SCSI-Suche laesst die Karte in Ruhe')
m,cd,n,d=mk(7,fb=2); t=m.run(60,until=lambda:m.b('have')); check(t and m.b('ndrv')==1 and all(r in(0,4) for r,v in d.w),'auch wenn sie sich als SCSI-Karte ausgibt')
m,cd,n,d=mk(7,stale=bytes([0x91,4,0,0,1,2,3,0x93,2,0,0,5])); t=m.run(60,until=lambda:m.b('have')); check(bool(t),'Reste eines anderen Programms stoeren nicht')
m,cd,n,d=mk(7,sig=False); t=m.run(60,until=lambda:m.b('have')); check(bool(t),'ohne Firmware wie bisher')
done()
