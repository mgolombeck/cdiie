# Nur IIgs: Memory Manager, Bildmodus, ADB-Maus, eingebauter Modemanschluss, Farben, Tafeln, Ende
import os; os.environ['GS']='1'
from tnet import *
import random,io,collections
def boot(net='uth',mouse=True,disk=None,prep=None,wait=True):
    m=Machine(disk if disk is not None else {}); cd=CD(m,TR,END); sc=SCSI(m,{3:cd},True); m.scsi(7,sc); n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09')
    if net=='uth': m.card(3,{},neta.Uth(n))
    if net in('modem','drucker'):
        from modemsim import Modem
        m.sccm=Modem(n,2 if net=='modem' else 1); ctypes.c_ubyte.in_dll(m.L,'c02d').value=0xF8
        for s in(1,2): m.card(s,{5:0x38,7:0x18,0xB:1,0xC:0x31},Tabu())     # the firmware of the ports looks like a card
    if mouse: m.mouse(4)
    if prep: prep(m)
    if wait: m.run(60,until=lambda:m.b('printed')==1) if net else m.run(6); m.run(1.5)
    return m,cd,sc,n
class Tabu:
    n=0
    def rd(s,r): Tabu.n+=r>=8; return 0      # (the 6551 is at 8-11; the search for a CoGS reads 5)
    def wr(s,r,v): Tabu.n+=1
reg=lambda m,n:ctypes.c_ubyte.in_dll(m.L,n).value
scr=lambda m:bytes(m.ram[0xE1][0x2000:0x9D00])
def cells(m,l):
    '''Zeile l einer Tafel zuruecklesen: Muster der Zeichen gegen die Schrift'''
    C=m.b('bnk',2); fa=0; out=''
    F=m.lbl['fnt'] if 'fnt' in m.lbl else None
    base=m.w(F+4)+160; G={}
    for i in range(96): G.setdefault(bytes(v|(v>>1&~(v<<1)&255) for v in (m.ram[C][base+i*16+2*r+1] for r in range(8))),chr(32+i))
    for c in range(80):
        g=[]
        for r in range(8):
            a=0x2000+(4+l*8+r)*160+c*2; w=m.ram[0xE1][a]<<8|m.ram[0xE1][a+1]; g.append(sum((1 if (w>>(14-2*k)&3)==3 else 0)<<(7-k) for k in range(8)))
        out+=G.get(bytes(g),'~')
    return out.rstrip()
m,cd,sc,n=boot()
check(m.tools[:4]==[0x202,0x902,0x902,0x902] and len(m.handles)==3,'drei Baenke vom Memory Manager'); check(reg(m,'c029')==0xC1 and not m.wild.value and not m.badw.value and not sc.viol,'Super-Hi-Res an, kein Schreibzugriff in fremden Speicher (%d)'%m.wild.value)
check(m.b('ms_page')==0,'Zeiger erst nach der ersten Bewegung'); m.ms.update(x=120,y=100); m.run(.5); check((m.w(m.sym('px')),m.b('py'),m.b('pvis'))==(120,100,1),'ADB-Maus bewegt den Zeiger')
a=scr(m); random.seed(3)
for i in range(60): m.ms.update(x=random.randrange(320),y=random.randrange(200)); m.run(.06)
for x,y in((319,199),(319,0),(0,199),(0,0),(120,100)): m.ms.update(x=x,y=y); m.run(.4)
check(scr(m)==a,'nach 65 Bewegungen kein Bildpunkt beschaedigt')
m.click(96,188); m.run(2); check(cd.state=='play','Klick PLAY'); m.click(180,188); m.run(2); check(m.b('trk')==2 and cd.track(cd.now())==2,'Klick NEXT')
m.click(6+155,166); m.run(1.5); L=(TR[2]-TR[1])//75; p=(cd.now()-TR[1])//75; check(abs(p-L/2)<6,'Klick auf den Balken: Mitte des Titels (%d von %d s)'%(p,L)); m.shot(HERE_+'/out/gs_bar.png')
m.click(138,188); m.run(1); check(cd.state=='pause','Klick PAUSE'); m.click(60,60); m.run(1); check(cd.state=='play','Klick auf die CD: weiter')
fr=set()
for i in range(70): m.run(1/60); fr.add(bytes(b for r in m.nibs(30,40,90,100) for b in r))
check(len(fr)>=15,'CD dreht sich: %d Stellungen in 1,2 s'%len(fr))
m.click(200,102); m.run(2); check(m.b('scr')==1 and 'Track list' in cells(m,0) and ' 3. The Very Long' in cells(m,4) and '04:13' in cells(m,4),'Titelliste in 640 Punkten: %r'%cells(m,4)); check(m.ram[0xE1][0x9D00]==0x82,'Zeilentafel 640'); m.shot(HERE_+'/out/gs_list.png')
m.click(100,4+6*8+3); m.run(1); check(m.b('scr')==1,'Zeile gewaehlt'); m.click(100,4+6*8+3); m.run(2.5); check(m.b('trk')==5 and m.b('scr')==0,'zweiter Klick spielt Titel 5')
m.click(200,153); m.run(2); check('Settings' in cells(m,0),'Klick auf das Laufwerk: Einstellungen'); v=m.b('cf',9); m.click(200,4+12*8+2); m.run(.5); m.click(200,4+12*8+2); m.run(.5); check(m.b('cf',9)==1-v and ('No' if v else 'Yes') in cells(m,12),'Einstellung per Klick'); m.click(200,4+12*8+2); m.run(.5); m.shot(HERE_+'/out/gs_set.png'); m.click(100,4+22*8+2); m.run(2); check(m.b('scr')==0,'zurueck')
m.type('?'); m.run(2); check('NEXT' in ''.join(cells(m,i) for i in range(24)).upper(),'Hilfe'); m.shot(HERE_+'/out/gs_help.png'); m.type([27]); m.run(2)
m.click(200,118); m.run(28); check(m.b('scr')==2,'grosse Huelle'); q=neta.picture(216,180)
im=m.shr().resize((320,200),0).crop((52,0,268,180)); ref=q[1].convert('RGB') if hasattr(q[1],'convert') else Image.open(io.BytesIO(q[0])).convert('RGB')
from PIL import ImageChops,ImageStat,ImageFilter
d=ImageStat.Stat(ImageChops.difference(im.filter(ImageFilter.BoxBlur(2)),ref.resize((216,180)).filter(ImageFilter.BoxBlur(2)))).mean; check(max(d)<16,'grosse Huelle: Farbabweichung %s'%[round(x) for x in d]); m.shot(HERE_+'/out/gs_big.png')
m.click(100,100); m.run(3); check(m.b('scr')==0,'Klick schliesst sie'); m.shot(HERE_+'/out/gs_play.png')
im=m.shr().resize((320,200),0)
m.type('a'); m.run(3); check(m.b('printed')==0,'Bild aus: Daniels CD'); m.type('a'); m.run(12); check(m.b('printed')==1,'Bild wieder an')
m.click(296,188); m.run(3); check(not cd.disc,'Klick EJECT'); m.type('q'); m.run(2); check(m.quit and not m.handles and m.tools[-3:]==[0x1002]*3 and reg(m,'c029')==1 and reg(m,'c034')==6,'Ende: Speicher frei, Textbild, Rahmenfarbe zurueck')
# Farben: rein bleibt rein, auf der CD und in den Texten daneben
def farbe(rgb):
    def ws(r):
        g=io.BytesIO(); w,h=neta.size(r); i=Image.new('P',(w,h)); i.putpalette(list(rgb)*256); i.putdata([(x+y)&255 for y in range(h) for x in range(w)]); i.save(g,'GIF'); return b'HTTP/1.1 200 OK\r\n\r\n'+g.getvalue()
    m,cd,sc,n=boot(wait=False); g=n.pages.get
    class P(dict):
        def get(s,k,d=None): return ws if k[0]=='10.1.1.23' and k[2]!='*' else g(k,d)
    n.pages=P(n.pages); m.run(60,until=lambda:m.b('printed')==1); m.run(1); i=m.shr().resize((320,200),0); c=collections.Counter(i.getpixel((x,y)) for x in range(50,75) for y in range(33,45)).most_common(1)[0][0]; t=max(i.getpixel((x,y)) for x in range(166,300) for y in range(53,66)); return c,t
for nme,rgb in(('Rot',(230,20,20)),('Blau',(20,20,230)),('Gruen',(20,210,20)),('Orange',(250,140,20))):
    c,t=farbe(rgb); check(all(abs(a-b)<20 for a,b in zip(c,rgb)) and t==(255,255,255),'%s: auf der CD %s, Schrift weiss'%(nme,c))
# Start ohne eigene Nummer, zu wenig Speicher
def p(m): m.noid=True
m,cd,sc,n=boot(None,prep=p); check(m.tools[:2]==[0x202,0x2003] and m.b('disc')==1,'ohne Kennung gestartet: eigene geholt')
def p(m): m.nomem=3
m,cd,sc,n=boot(None,prep=p,wait=False); m.run(1); tx=bytes(m.ram[0][0x628+i]&127 for i in range(40)); check(b'needs an Apple IIgs' in tx and not m.handles,'zu wenig Speicher: Hinweis %r, alles zurueckgegeben'%tx); m.type(' '); m.run(.5); check(m.quit,'Taste beendet')
# eingebaute Anschluesse
Tabu.n=0; m,cd,sc,n=boot('modem'); check(m.b('ncard')==4 and m.b('ac_scc')==2 and m.b('printed')==1 and m.cstr('titles',61)=='Über den Wolken','Modem am eingebauten Anschluss: Titel und Bild'); check(m.sccm.baud()==9600 and Tabu.n==0,'9600 Baud, keine 6551 angesprochen')
def p(m): c=bytearray(m.ram[0][m.sym('cf')+i] for i in range(99)); c[4]=4; c[5]=1; c[6]=1; m.fs['CD.CONF']=bytes(c)
m,cd,sc,n=boot('drucker',prep=p); check(m.b('ac_scc')==1 and m.b('printed')==1 and m.sccm.baud()==19200,'Druckeranschluss gewaehlt, 19200 Baud')
# Joystick
m,cd,sc,n=boot(None,False); m.joy(1400,1400); m.run(4); m.joy(b=0); m.run(.3); m.joy(); m.run(2); check(cd.state=='play','Joystick: Knopf 0 drueckt PLAY')
for i in(0,1): m.joy(2800,1400); m.run(.12); m.joy(1400,1400); m.run(.3)
m.joy(b=0); m.run(.2); m.joy(); m.run(2); check(m.b('trk')==2,'zweimal rechts, Knopf 0: NEXT'); m.joy(b=1); m.run(.2); m.joy(); m.run(1); check(cd.state=='pause' and reg(m,'c036')==0x80,'Knopf 1: Pause, danach wieder schneller Takt')
done()
