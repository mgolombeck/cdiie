from tnet import *
def boot(apple=False,hs=False,data=(),kind='none',disk=None,room=10**7,own=7,tr=TR,end=END):
    m=Machine(disk if disk is not None else {},room); cd=CD(m,tr,end,apple,data); sc=SCSI(m,{3:cd},hs,own); m.scsi(5,sc)
    m.run(12,until=lambda:m.b('disc')==1); m.run(6); return m,cd,sc
for apple in (False,True):
  for hs in (False,True):
    t='%s, %s: '%('AppleCD SC' if apple else 'SCSI-2','High-Speed' if hs else 'Rev. C')
    m,cd,sc=boot(apple,hs,own=6 if hs else 7)
    check(m.b('disc')==1 and m.b('t1')==9 and m.b('mode')==(1 if apple else 2),t+'Laufwerk und Verzeichnis')
    check([m.b('tm',i)*4500+m.b('ts',i)*75+m.b('tf',i) for i in range(1,11)]==TR+[END],t+'Anfangszeiten')
    m.type(' '); m.run(4); check(cd.state=='play' and cd.track(cd.now())==1,t+'spielt Titel 1')
    a=cd.now(); m.type('f'); m.run(1); check(9*75<cd.now()-a<12*75,t+'10 s vor')
    a=cd.now(); m.type('r'); m.run(1); check(-10.5*75<cd.now()-a<-7*75,t+'10 s zurueck')
    m.type(' '); m.run(1); p=cd.now(); m.run(2); check(cd.state=='pause' and cd.now()==p and m.b('st')==2,t+'Pause')
    m.type(' '); m.run(1); check(cd.state=='play' and cd.now()>p,t+'weiter')
    m.type('n'); m.run(1); check(cd.track(cd.now())==2 and m.b('trk')==2,t+'naechster')
    m.run(2); m.type('p'); m.run(1); check(cd.track(cd.now())==1,t+'voriger')
    m.type('7'); m.run(1); check(cd.track(cd.now())==7,t+'Zifferntaste 7')
    # Uebergang zum naechsten Titel ohne Zutun
    m.run(2); cd.play(TR[7]-150,cd.stopat); m.run(4); check(m.b('trk')==8,t+'Titelwechsel angezeigt')
    m.type('s'); m.run(2); check(m.b('st')==0 and cd.state!='play' and m.b('disc')==1,t+'Stop')
    m.type(' '); m.run(2); check(cd.state=='play',t+'spielt nach Stop wieder')
    # Titel wiederholen
    m.type('x'); m.run(1); check(m.b('rep')==1,t+'Wiederholen Titel'); n=m.b('trk')
    e=cd.start(n+1); check(cd.stopat==e,t+'spielt nur bis zum Titelende'); m.run(2); cd.play(e-75,e); m.run(4); check(cd.state=='play' and m.b('trk')==n and cd.now()<TR[n-1]+75*5,t+'Titel beginnt von vorn')
    m.type('x'); m.run(3); cd.play(END-75,END); m.run(4); check(cd.state=='play' and m.b('trk')==1,t+'CD beginnt von vorn')
    m.type('x'); m.run(3); cd.play(END-75,END); m.run(4); check(m.b('st')==0 and m.b('trk')==1,t+'Ende der CD: Stopp')
    # Zufall
    m.type('z '); m.run(2); seen=[]
    for i in range(9):
        k=m.b('trk'); seen.append(k); q=cd.start(k+1); m.run(2); cd.play(q-150,q); m.run(4)
    check(sorted(seen)==list(range(1,10)),t+'Zufall: jeder Titel einmal %s'%seen); check(m.b('st')==0,t+'Zufall endet'); m.type('z'); m.run(1)
    # Auswerfen, neue CD
    m.type('e'); m.run(3); check(not cd.disc and m.b('disc')==0,t+'ausgeworfen')
    cd.disc=True; cd.ua=True; cd.spin=True; cd.tr=[182,20000,41000]; cd.end=60000; m.run(8)
    check(m.b('t1')==3 and cd.state=='play',t+'neue CD: spielt von selbst'); check(not sc.viol and not m.badw.value and any(m.run(.003) and m.w(0x80)==0xBF00 for _ in range(40)),t+'sauber')
    if hs: check(sc.hsr[12]==0x2B and sc.hsr[9]==0x33,t+'Einstellung der Karte erhalten')
    else: check(not sc.block,t+'Blockmodus aus')
# Laufwerk ohne PLAY AUDIO MSF, gemischte CD mit Datentitel 1
m,cd,sc=boot(data=(1,)); cd.no47=True; m.type(' '); m.run(3)
check(cd.state=='play' and m.b('trk')==2,'Datentitel uebersprungen, PLAY AUDIO(10) als Ersatz')
# von Hand entnommen waehrend der Wiedergabe
cd.disc=False; cd.state='idle'; m.run(5); check(m.b('disc')==0,'CD entnommen erkannt')
# 99 Titel
tr=[150+i*3000 for i in range(99)]; m,cd,sc=boot(tr=tr,end=150+99*3000); check(m.b('t1')==99 and m.b('tm',99)*4500+m.b('ts',99)*75+m.b('tf',99)==tr[98],'99 Titel (SCSI-2)')
m,cd,sc=boot(apple=True,tr=tr,end=150+99*3000); check(m.b('t1')==99 and m.b('tm',99)*4500+m.b('ts',99)*75+m.b('tf',99)==tr[98],'99 Titel (Apple)')
m.type('99'); m.run(3); check(m.b('trk')==99 and cd.state=='play','Titel 99 mit zwei Ziffern')
m.type('t'); m.run(3); m.type([11]*3+[13]); m.run(3); check(m.b('trk')==96,'aus der Titelliste gestartet')
# Beenden: Musik laeuft weiter, /RAM wieder da
m.type('q'); m.run(2); check(m.quit and cd.state=='play' and m.ram[0][0xBF31]==1 and m.ram[0][0xBF33]==0xBF,'Beenden: CD spielt weiter, /RAM zurueck')
check(m.sw[0]==0 and m.sw[3]==0 and m.sw[9]==1,'Beenden: Textschirm')
# keine Karte / kein Laufwerk: Vorfuehrung
m=Machine({}); m.run(12); m.type('d'); m.run(3); m.type(' '); m.run(3); check(m.b('demo')==1 and m.b('st')==1 and m.b('trk')==5,'Vorfuehrung ohne Laufwerk'); m.shot(HERE_+'/out/demo.png')
done()
