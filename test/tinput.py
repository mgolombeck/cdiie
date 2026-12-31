from tnet import *
from tui import t80
def scr(m): return bytes(m.ram[1][0x2000:0x4000])+bytes(m.ram[0][0x2000:0x4000])
def boot(net=False,mouse=4):
    m=Machine({}); cd=CD(m,TR,END); m.scsi(7,SCSI(m,{3:cd},True)); n=None
    if net: n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09'); m.card(3,{},neta.Uth(n))
    if mouse: m.mouse(mouse)
    m.run(12,until=lambda:m.b('disc')==1); m.run(30,until=lambda:m.b('printed')==1) if net else m.run(6); m.run(6); return m,cd,n
m,cd,n=boot(True)
check(m.b('ms_page')==0xC4 and m.b('pvis')==1,'Maus gefunden, Zeiger da'); m.shot(HERE_+'/out/m1.png')
# Zeiger ueberall hin: das Bild darunter bleibt unversehrt
ref=Machine({k:v for k,v in m.fs.items()}); c2=CD(ref,TR,END); ref.scsi(7,SCSI(ref,{3:c2},True)); ref.run(30,until=lambda:ref.b('printed')==1); ref.run(8)
import random; random.seed(1)
for i in range(60): m.ms.update(x=random.randrange(280),y=random.randrange(192)); m.run(.05)
m.ms.update(x=279,y=191); m.run(.1); m.ms.update(x=279,y=0); m.run(.1); m.shot(HERE_+'/out/m2.png')
m.traps[m.sym('pshow')]=1; m.fnjsr=lambda mm,pc:1            # Zeiger ab jetzt aus
m.ms.update(x=10,y=10); m.run(.2); a,b=scr(m),scr(ref)
hole=lambda i:(i&127)>=120
check(all(x==y or hole(i) for i,(x,y) in enumerate(zip(a,b))),'nach 60 Bewegungen kein Bildpunkt beschaedigt'); m.traps[m.sym('pshow')]=0
m.click(170,182); m.run(2); check(cd.state=='play','Klick PLAY')
for i in range(30): m.ms.update(x=random.randrange(280),y=random.randrange(192)); m.run(.1)
m.click(320,182); m.run(2); check(m.b('trk')==2,'Klick NEXT')
m.click(14+266,160); m.run(1.5); L=(TR[2]-TR[1])//75; p=(cd.now()-TR[1])//75; check(abs(p-L/2)<4,'Klick auf den Balken: Mitte des Titels (%d von %d s)'%(p,L))
m.click(240,182); m.run(1); check(cd.state=='pause','Klick PAUSE'); m.click(100,60); m.run(1); check(cd.state=='play','Klick auf die CD: weiter')
m.click(350,100); m.run(3); check(m.sw[9]==1 and 'Track list' in t80(m)[0],'Klick auf den Titel: Titelliste')
m.click(200,6*8+3); m.run(1); check(m.b('scr')==1,'Listenzeile gewaehlt'); m.click(200,6*8+3); m.run(3); check(m.b('trk')==5 and m.sw[9]==0,'zweiter Klick spielt Titel 5')
m.click(350,145); m.run(3); check('Settings' in t80(m)[0],'Klick auf das Laufwerk: Einstellungen'); v=m.b('cf',9)
m.click(300,12*8+2); m.run(.5); m.click(300,12*8+2); m.run(.5); check(m.b('cf',9)==1-v,'Einstellung per Klick geaendert'); m.click(300,12*8+2); 
print('\n'.join(t80(m)[18:24])); m.click(300,22*8+2); m.run(3); check(m.sw[9]==0 and m.b('scr')==0,'Klick unten: zurueck')
m.click(400,118); m.run(25); check(m.b('scr')==2,'Klick auf den Interpreten: grosse Huelle'); m.click(100,100); m.run(3); check(m.b('scr')==0,'Klick schliesst sie'); m.shot(HERE_+'/out/m3.png')
m.click(520,182); m.run(3); check(not cd.disc,'Klick EJECT')
# Joystick
m,cd,n=boot(False,None); m.run(1); check(m.b('ms_page')==0 and m.b('pvis')==0,'ohne Maus kein Zeiger'); m.joy(b=0); m.run(1); check(cd.state!='play','ohne Joystick: Apfeltaste tut nichts'); m.joy()
m.joy(1400,1400); m.run(4); m.joy(1400,1400,0); m.run(.3); m.joy(1400,1400); m.run(2); check(cd.state=='play','Joystick: Knopf 0 drueckt PLAY')
def push(x,y,t=.18): m.joy(x,y); m.run(t); m.joy(1400,1400); m.run(.3)
s0=m.b('sel') if '_sel' in m.lbl else None
push(2800,1400); push(2800,1400); m.joy(1400,1400,0); m.run(.2); m.joy(1400,1400); m.run(2); check(m.b('trk')==2,'zweimal rechts, Knopf 0: NEXT')
m.joy(1400,1400,1); m.run(.2); m.joy(1400,1400); m.run(1); check(cd.state=='pause','Knopf 1: Pause'); m.joy(1400,1400,1); m.run(.2); m.joy(1400,1400); m.run(1)
push(1400,2800); m.run(1); check(m.b('trk')==3,'nach unten: naechster Titel')
m.type('t'); m.run(3); m.joy(1400,2800); m.run(1.5); m.joy(1400,1400); m.run(.3); m.joy(1400,1400,0); m.run(.3); m.joy(1400,1400); m.run(3); check(m.b('trk')>=6 and m.sw[9]==0,'Titelliste mit Joystick, Wiederholung beim Halten (Titel %d)'%m.b('trk'))
m.type('o'); m.run(3); m.joy(1400,1400,1); m.run(.3); m.joy(1400,1400); m.run(3); check(m.b('scr')==0,'Knopf 1: zurueck'); check(m.run(1,until=lambda:m.w(0x80)==0xBF00) and not m.badw.value,'sauber')
done()
