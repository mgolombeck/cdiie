# Titelserver: abgelehnte, leere und unsinnige Antworten; der zweite Server wird immer gefragt
from tnet import *
H=b'HTTP/1.1 200 OK\r\n\r\n'; NO=H+b'202 No match\r\n'; R4=b'HTTP/1.1 403 Forbidden\r\n\r\nno'; R5=b'HTTP/1.1 503 Busy\r\n\r\n'
def srv(first,second):
    m,cd,sc,n,d,disk=go('uth',slot=3); seen=[]; o=n.pages
    class P(dict):
        def get(s,k,dd=None):
            r={'10.1.1.20':first,'10.1.1.21':second}.get(k[0])
            if k[2]!='*' and k[0] in('10.1.1.20','10.1.1.21'): seen.append(k[0][-2:])
            return (lambda q,r=r:r) if r is not None and k[2]!='*' else o.get(k,dd)
    n.pages=P(o); return m,cd,disk,seen
for name,a in (('403',R4),('leer',b''),('202',NO),('Unsinn',H+b'500 internal\r\n')):
    m,cd,disk,seen=srv(a,None); m.run(60,until=lambda:m.b('have')); m.run(1)
    check(m.b('have') and m.cstr('titles',4*61)=='Sample Song' and 'CDDB/T6c098b09' in disk and seen==['20','21','21'],'erster Server %s: der zweite liefert die Titel'%name)
for name,a,b,txt in (('202/202',NO,NO,'Disc 6c098b09 not in the database'),('403/503',R4,R5,'Title servers do not answer: 403, 503'),('leer/leer',b'',b'','Title servers do not answer: 000, 000'),('202/403',NO,R4,'Disc 6c098b09 not in the database')):
    m,cd,disk,seen=srv(a,b); t=m.run(60,until=lambda:m.cstr('mtext')==txt)
    check(bool(t) and seen==['20','21'] and not m.b('have'),'%s: "%s"'%(name,txt)) or print(m.cstr('mtext'))
    m.run(.5); m.shot(HERE_+'/out/srv_%s.png'%name.replace('/','_'))
# FABRICLIVE & Co.: viele Titel
for N in (1,21,30,99):
    L=330000; tr=[150+i*6110 for i in range(N)]; q=sum(sum(map(int,str(t//75))) for t in tr); d='%02x%04x%02x'%(q%255,L//75-2,N)
    m=Machine({}); cd=CD(m,tr,L); m.scsi(7,SCSI(m,{3:cd},True)); n=neta.make(['Artist %d / Title'%i for i in range(N)],'Various','FABRICLIVE.46',d); m.card(3,{},neta.Uth(n))
    m.run(90,until=lambda:m.b('have')); e='+'.join([d,str(N)]+[str(x) for x in tr]+[str(L//75)])+'&hello'
    check(m.b('have') and e in n.q[0] and m.cstr('titles',(31 if N>51 else 61)*(N-1))=='Artist %d / Title'%(N-1),'%d Titel: Anfrage und Titel richtig'%N)
done()
