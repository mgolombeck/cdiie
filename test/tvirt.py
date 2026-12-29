# Uthernet II ohne DHCP, wie in GSSquared: Adresse selbst nehmen, oeffentlicher DNS-Server; echte Netze unveraendert
from tnet import *
for slot in(1,2,3,4,7):
    m,cd,sc,n,d,_=go('uth',slot=slot); n.dhcp=False; t=m.run(60,until=lambda:m.b('printed')==1); ip=bytes(m.ram[0][m.sym('ipa')+i] for i in range(16))
    check(t and m.b('ncard')==1 and ip[:2]==b'\xa9\xfe' and ip[12:]==b'\1\1\1\1' and m.cstr('titles',32)=='Über den Wolken','Steckplatz %d ohne DHCP: Titel und Bild nach %.0f s'%(slot,m.cyc/MHZ))
m,cd,sc,n,d,_=go('uth'); t=m.run(60,until=lambda:m.b('printed')==1); check(t and m.ram[0][m.sym('ipa')]==10 and not [r for r in n.log if r[0]=='udp' and r[1]=='1.1.1.1'],'mit DHCP: wie bisher, 1.1.1.1 wird nicht gefragt')
m,cd,sc,n,d,_=go('uth'); n.dhcp=False; n.udp_dns=False; m.run(40,until=lambda:any(r[0]=='udp' and r[1]=='1.1.1.1' for r in n.log)); m.run(.7); n.dhcp=True; n.udp_dns=True; t=m.run(60,until=lambda:m.b('printed')==1); check(t and m.ram[0][m.sym('ipa')]==10,'DHCP antwortet erst spaeter: seine Adresse gilt')
m,cd,sc,n,d,_=go('uth'); n.dhcp=False; n.udp_dns=False; m.run(60,until=lambda:m.b('nerr')==7); check(m.b('nerr')==7,'weder DHCP noch DNS: Meldung wie bisher')
done()
