# Meldung vom 31.12.: "Connecting to the network" bleibt stehen, O hilft nicht
from tnet import *
class Laut(neta.Cog):
    """eine CoGS, die ohne Ende etwas anderes liefert (art 0: Nullen, 1: fremde Ereignisse, 2: DATA eines anderen Sockets)"""
    art=0; i=0
    def rd(s,r):
        if r==1: return 0xC0
        if r==0:
            f=[bytes(3),bytes([0x97,2,0,1,2]),bytes([0x91,3,0,1,9,9])][s.art]; b=f[s.i%len(f)]; s.i+=1; return b
        return super().rd(r)
class Stumm(neta.Cog):
    def rd(s,r): return 0 if r==1 else super().rd(r)
def mk(cls,art=0):
    m=Machine({}); cd=CD(m,TR,END); m.scsi(5,SCSI(m,{3:cd},True)); n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09'); d=cls(n); d.art=art; m.card(7,{1:0x20,3:0,5:3,7:0,0xFF:0x0A},d); m.traps[0xC70D]=1; d.sp=lambda *a:(0x28,0); return m,d
if __name__=='__main__':
    for nm,cls,art in(('Nullen',Laut,0),('fremde Ereignisse',Laut,1),('fremde Daten',Laut,2),('stumm',Stumm,0)):
        m,d=mk(cls,art); m.run(20,until=lambda:m.b('disc')==1); t=m.run(60,until=lambda:m.b('nerr')!=0)
        check(bool(t),'%s: die Suche endet (%.0f s)'%(nm,m.cyc/MHZ)); m.run(12); m.type('o'); m.run(4); check(m.b('scr')==1,'  danach geht O')
    # Esc waehrend der Suche
    m,d=mk(Laut,1); m.run(20,until=lambda:m.b('disc')==1); m.run(20,until=lambda:m.b('ncard')==2); m.run(2); m.type('\x1b'); m.run(3); m.type('o'); m.run(4); check(m.b('scr')==1,'Esc beendet die Suche, dann geht O')
    # O schon beim Startbild
    m,d=mk(Laut,1); m.run(1.2); m.type('o'); m.run(12); check(m.b('scr')==1 and m.b('ncard')==0,'O beim Startbild: Einstellungen vor jeder Suche')
    done()
