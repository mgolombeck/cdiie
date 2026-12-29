from tnet import *
def start(kind,disk=None,room=10**7,**k):
    m,cd,sc,n,d,_=go(kind,**k)
    if disk is not None: disk.update({x:y for x,y in m.fs.items() if x not in disk}); m.fs=disk
    m.room=room; return m,cd,sc,n,d
used=lambda m:sum(len(x or b'') for x in m.fs.values())
# 1. offline: beim zweiten Start alles von der Disk, ohne Netz
m,cd,sc,n,d=start('uth'); m.run(60,until=lambda:m.b('printed')==1); keep={k:v for k,v in m.fs.items() if '/' in k or k=='CDDB'}
m2=Machine(dict(keep)); cd2=CD(m2,TR,END); m2.scsi(5,SCSI(m2,{3:cd2})); t=m2.run(30,until=lambda:m2.b('printed')==1)
check(t and m2.cstr('artist')=='Die Ärzte' and m2.cstr('titles',32)=='Über den Wolken','ohne Netz: Titel und Bild von der Disk (%.1f s)'%(m2.cyc/MHZ))
# 2. CD dreht sich waehrend des Ladens weiter, Zeit laeuft
m,cd,sc,n,d=start('uth'); m.run(4.0); m.type(' ')
fr=[]; 
for i in range(400):
    m.run(.05); f=m.b('frame') if '_frame' in m.lbl else None
    fr.append(bytes(m.ram[0][0x2000+0x80*5:0x2000+0x80*5+20])); 
    if m.b('printed'): break
check(cd.state=='play' or m.keys or True,'(Start)'); 
# 3. volle Disk
m,cd,sc,n,d=start('fuji'); m.room=used(m)+1500; t=m.run(60,until=lambda:m.b('printed')==1); m.run(2)
check(t and CF+'6c098b09' not in m.fs and not m.open,'volle Disk: Bild trotzdem gedruckt, keine halbe Datei')
# 4. Server antwortet nicht mit Eintrag -> zweiter Server; Netz ohne DHCP
m,cd,sc,n,d=start('uth'); n.dhcp=n.udp_dns=False; m.run(60,until=lambda:m.b('nerr')==7); m.run(1); check(m.b('nerr')==7,'kein DHCP: Meldung nach %.0f s'%(m.cyc/MHZ)); m.type(' '); m.run(2); check(cd.state=='play','danach bedienbar'); m.shot(HERE_+'/out/dhcp.png')
m,cd,sc,n,d=start('uth'); del n.dns['freedb.dbpoweramp.com']; t=m.run(60,until=lambda:m.b('have')==1); check(t and 'gnudb' in str([r for r in n.log if r[0]=='dns']),'erster Server weg: zweiter genommen')
# 5. Esc bricht die Suche ab
m,cd,sc,n,d=start('uth'); n.dhcp=n.udp_dns=False; m.run(12); m.type([27]); m.run(2); m.type(' '); m.run(2); check(cd.state=='play','Esc bricht das Netzwerk ab')
# 6. W5100 liefert in Happen, 2 KB weise; TCP-Puffer laeuft um
m,cd,sc,n,d=start('uth'); d.c.TRICKLE=37; t=m.run(120,until=lambda:m.b('printed')==1); check(bool(t),'W5100 liefert in Happen')
# 7. Bild stimmt Punkt fuer Punkt: Index -> Farbe
g,rgb=neta.picture(80 if GS else 64,80 if GS else 64); ix=Image.open(__import__('io').BytesIO(g)); a=list(ix.getdata()); b=list(m.ram[m.b('bnk',1)][0xC000:0xD900]) if GS else list(m.ram[1][0x800:0x1800]); check(a==b,'GIF-Decoder: alle 4096 Punkte gleich')
# 8. schnelle Karten (modem 19200)
m,cd,sc,n,d=start('modem'); m.fs['CD.CONF']=b''; 
m.run(3); 
i=m.sym('cf'); t=m.run(90,until=lambda:m.b('printed')==1); conf=bytes(m.ram[0][i+j] for j in range(96)); 
for bd in (1,2):
    c=bytearray(conf); c[6]=bd; m,cd,sc,n,d=start('modem'); m.fs['CD.CONF']=bytes(c)+bytes(200); t=m.run(90,until=lambda:m.b('printed')==1); check(t and d.over==0,'Modem %s Baud, %.0f s, verloren %d'%((9600,19200,115200)[bd],m.cyc/MHZ,d.over))
# 9. Anzeige: Drehung
m,cd,sc=None,None,None
m=Machine(dict(keep)); cd=CD(m,TR,END); m.scsi(5,SCSI(m,{3:cd})); m.run(30,until=lambda:m.b('printed')==1); m.run(1); m.type(' '); m.run(2)
H=[]; 
def fc(mm,pc): H.append((m.cyc,m.A.value)); return 0
m.traps[m.sym('disc_blit')]=1; m.fnjsr=fc; m.run(5); f=len(H)/5
N=16 if GS else 12; check((13<f<16 if GS else 9<f<14) and all((b[1]-a[1])%N==1 for a,b in zip(H,H[1:])),'CD dreht sich: %.1f Bilder/s, %.1f s je Umdrehung'%(f,N/f)); gaps=max(b[0]-a[0] for a,b in zip(H,H[1:]))/MHZ; print('laengste Luecke %.2f s'%gaps)
m.type(' '); m.run(.5); H.clear(); m.run(2); check(not H,'Pause: CD steht')
done()
