# Lange Namen: 60 Zeichen in der Titelliste, alte Dateien mit gekuerzten Namen werden erneuert
from tnet import *
LONG='Billy Hendrix Pres. Crazy Fish / The Body Shine (Original Mix 1998 Remastered)'
KEY='CDDB/T6c098b09'
def go(net=True,old=None,typ=' '):
    m=Machine({}); cd=CD(m,TR,END); m.scsi(5,SCSI(m,{3:cd}))
    if old: m.fs[KEY]=old
    if net: n=neta.make([LONG,'Short','illi '*20]+['T']*6,'Artist','Album','6c098b09'); m.card(3,{},neta.Uth(n))
    m.run(9,until=lambda:m.b('disc')==1); m.run(60,until=lambda:m.b('printed')==1); m.run(3); return m
def names(m,w): return [m.cstr('titles',i*w) for i in range(3)]
soll=[LONG[:60],'Short',('illi '*20)[:60]]
m=go(); check(names(m,61)==soll,'60 Zeichen je Titel') or print(names(m,61))
neu=bytes(m.fs[KEY]); check(neu[:2]==b'T\2' and len(neu)==110+9*61,'Datei Fassung 2')
m.type('n'); m.type('n'); m.run(12); m.shot(HERE_+'/out/illi.png'); m.type('t'); m.run(2); m.shot(HERE_+'/out/names.png'); m.type([27]); m.run(1); check(m.b('scr')==0,'Titelliste auf und zu')
alt=b'T\1\0\0'+neu[4:110]+b''.join(x.encode()[:31].ljust(32,b'\0') for x in soll+['T']*6)
m=go(old=alt); check(names(m,61)==soll and bytes(m.fs[KEY])[:2]==b'T\2','alte Datei: Titel neu geholt')
m=go(False,neu); check(m.b('have')==1 and names(m,61)==soll,'ohne Netz aus der neuen Datei')
m=go(False,alt); check(m.b('have')==2 and names(m,32)==[x[:31] for x in soll] and bytes(m.fs[KEY])==alt,'ohne Netz: die alten Namen bleiben') or print(m.b('have'),names(m,32))
done()
