# Daniels Startbild: steht genau so auf dem Schirm, bleibt mindestens 2,5 s, danach kommt der Player heil
from tnet import *
import glob
sys.path.insert(0,HERE_+'/../tools')
from pack import unpack
def scr(m):
    if GS: return bytes(m.ram[0xE1][0x2000:0xA000])
    return bytes(m.ram[1][0x2000:0x4000])+bytes(m.ram[0][0x2000:0x4000])
B_=HERE_+'/../build/'
want=unpack(open(B_+('gs/GS.SPLASH' if GS else 'CD.SPLASH'),'rb').read())
if not GS: check(want[:16376]==open(glob.glob(B_+'art/SPLASH.A2FC*')[0],'rb').read(),'Bild unveraendert von Daniels Diskette')
def boot():
    m=Machine({}); cd=CD(m,TR,END); m.scsi(7,SCSI(m,{3:cd},True)); return m,cd
dirt=leer=0; m,cd=boot(); m.sw[9]=1; a=b=None
for i in range(300):
    m.run(.05); same=scr(m)==want
    if a is None and not same and not GS and not m.sw[9]:
        x=scr(m); q=sum(1 for i,v in enumerate(x) if v and v!=want[i]); dirt=max(dirt,q); leer+=not any(x)
    if same and a is None: a=m.cyc/MHZ; m.shot(HERE_+'/out/splash.png')
    if a and not same: b=m.cyc/MHZ; break
if not GS: check(dirt==0 and leer>3,'vorher schwarz, kein Speichermuster (%d falsche Bytes)'%dirt)
check(a is not None,'Startbild erscheint nach %.1f s'%(a or -1)); check(b and b-a>=2.4,'bleibt %.1f s stehen'%((b or 0)-(a or 0)))
m.run(12,until=lambda:m.b('disc')==1); m.run(10); m.shot(HERE_+'/out/nach.png'); x=scr(m); m.type('?'); m.run(2); m.type([27]); m.run(3); check(scr(m)==x,'Player danach vollstaendig, auch nach der Hilfe'); m.type(' '); m.run(3); check(cd.state=='play','und spielt'); check(m.badw.value==0,'kein Schreibzugriff daneben')
m,cd=boot(); m.run(a+.2); m.type('x'); m.run(4,until=lambda:scr(m)!=want); c=m.cyc/MHZ; check(c-a<(b-a)-.5,'Taste kuerzt ab: %.1f s'%(c-a)); m.run(6); check(m.b('rep')==0 and m.b('disc')==1,'die Taste loest sonst nichts aus')
done()
