# CR-8005 (Marcs Video, 30.12.): nach FF und REW spielt es richtig, meldet aber etwas anderes
from tlimit import *
class R(M):
    """art: 'pause' = meldet weiter Pause; 'alt' = zaehlt von der alten Stelle weiter"""
    art='pause'; falsch=False; alt0=0
    def cmd(s,c):
        o=c[0]; p=s.now(); vor=s.state; r=super().cmd(c)
        if o in(0x45,0xA5) and not r[0]: s.falsch=True; s.alt0=p; s.t1=s.m.cyc; s.vor=vor
        elif o in(0x47,0x48,0x1B) or o==0x4B and c[8]&1: s.falsch=False if o!=0x4B or s.art=='pause' else s.falsch
        elif o==0x42 and s.falsch and not r[0]:
            d=bytearray(r[1])
            if s.art=='pause' and d[1]==0x11: d[1]=0x12
            if s.art=='alt': q=s.alt0+int((s.m.cyc-s.t1)*75/MHZ); d[9:12]=bytes(msf(q)); d[13:16]=bytes(msf(abs(q-s.start(s.track(q)))))
            r=(0,bytes(d))
        return r
if __name__=='__main__':
    for art in('pause','alt'):
        for a5 in(False,True):
            m=Machine({}); cd=R(m,T,E); cd.jumps=[]; cd.art=art; cd.a5=a5; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(5); m.type('3'); m.run(6); cd.jumps.clear()
            t0=m.cyc/MHZ; m.type('f'); m.run(12); n=len(cd.jumps); p=(cd.now()-T[2])/75; z=m.b('rm')*60+m.b('rs')
            check(n==1 and m.b('st')==1 and abs(p-z)<3,'%s, $%s: FF spielt ohne Unterbrechung (%s), Stelle %.0f, Anzeige %d'%(art,'A5' if a5 else '45',[round(j[0]-t0,1) for j in cd.jumps],p,z))
            cd.jumps.clear(); m.type('f'); m.run(5); m.type('f'); m.run(1); m.type('f'); m.run(9); q=(cd.now()-T[2])/75; z=m.b('rm')*60+m.b('rs'); check(len(cd.jumps)==3 and 33<q-p<50 and abs(q-z)<3 and m.b('trk')==3,'  dreimal FF kurz nacheinander (%.0f, Anzeige %d)'%(q,z))
            cd.jumps.clear(); m.type('r'); m.run(8); z=m.b('rm')*60+m.b('rs'); check(len(cd.jumps)==1 and m.b('st')==1 and abs((cd.now()-T[2])/75-z)<3,'  REW ebenso')
            cd.jumps.clear(); m.type('n'); m.run(5); check(m.b('trk')==4 and cd.track(cd.now())==4 and len(cd.jumps)==1 and m.b('rs')>1,'  NEXT danach')
            m.type('f'); m.run(5); m.type(' '); m.run(3); a=cd.state; m.type(' '); m.run(3); check(a=='pause' and cd.state=='play' and m.b('st')==1,'  FF, Pause, weiter')
        m=Machine({}); cd=R(m,T,E); cd.jumps=[]; cd.art=art; cd.a5=True; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(5); m.type('3'); m.run(5); m.type('f'); m.run(150); check(m.b('trk')==4 and abs((cd.now()-T[3])/75-m.b('rm')*60-m.b('rs'))<5 and len(cd.jumps)==2,'%s: nach FF weiter in den naechsten Titel, Anzeige stimmt'%art)
    done()
