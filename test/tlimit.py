# AppleCD 300 mit MATSHITA CR-8004 (Daniels Foto, 29.12.): $47 abgelehnt (5/24), $45 spielt hoechstens 16384 Bloecke
from tnet import *
class M(CD):
    a5=False; kurz=False
    def play(s,a,b): s.jumps.append((round(s.m.cyc/MHZ,1),round((s.now()-150)/75,1),s.state,round((a-150)/75,1),round((b-150)/75,1),s.op)); super().play(a,b)
    def cmd(s,c):
        s.op=c[0]
        if s.disc and s.spin and not s.ua:
            if c[0]==0x47 and not (s.kurz and (c[6]*60+c[7])*75+c[8]<s.end): s.log.append(bytes(c)); return s.err(5,0x24)
            if c[0]==0x45:
                s.log.append(bytes(c)); a=int.from_bytes(bytes(c[2:6]),'big')+150; s.play(a,min(s.end,a+(c[7]<<8|c[8])%16384)); return 0,b''
            if c[0]==0xA5:
                s.log.append(bytes(c)); assert len(c)==12
                if not s.a5: return s.err(5,0x20)
                a=int.from_bytes(bytes(c[2:6]),'big')+150; s.play(a,min(s.end,a+int.from_bytes(bytes(c[6:10]),'big'))); return 0,b''
            if c[0]==0x48:
                s.log.append(bytes(c)); s.play(s.start(c[4]),s.start(c[7]+1)); return 0,b''
        return super().cmd(c)
T=[150+75*x for x in(0,290,560,700,980)]; E=150+75*1240
def go(keys=' ',**k):
    m=Machine({}); cd=M(m,T,E); cd.jumps=[]; [setattr(cd,a,b) for a,b in k.items()]; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(5); cd.jumps.clear(); m.type(keys); return m,cd
if __name__=='__main__':
    ops=lambda cd:[hex(j[5]) for j in cd.jumps]
    m,cd=go(); m.run(700); check(ops(cd)==['0x48'] and m.b('trk')==3 and cd.state=='play' and (cd.now()-150)/75>650,'spielt 11 Minuten ohne Unterbrechung, ein Befehl')
    m.run(900,until=lambda:not m.b('st')); m.run(3); check(len(cd.jumps)==1 and m.b('trk')==1 and cd.now()>=cd.end-75,'bis zum Ende der CD, dann Stopp')
    m,cd=go(); m.run(5); n=len([c for c in cd.log if c[0]==0x47]); m.type('n'); m.run(4); a=m.b('trk'),(cd.now()-150)/75; m.type('n'); m.run(4); m.type('p'); m.run(4); check(a[0]==2 and 290<=a[1]<296 and m.b('trk')==3 and ops(cd)==['0x48']*4 and n==1 and len([c for c in cd.log if c[0]==0x47])==1,'NEXT, NEXT, PREV mit $48; der abgelehnte Befehl kommt nur einmal')
    m,cd=go(); m.run(5); m.type('f'); m.run(4); p=(cd.now()-150)/75; check(12<p<22 and ops(cd)==['0x48','0x45'] and m.b('st')==1,'10 s vor: genau dort (%.0f s)'%p)
    m.run(330); q=(cd.now()-150)/75; check(ops(cd)==['0x48','0x45','0x45','0x48'] and all(abs(j[3]-j[1])<1.5 for j in cd.jumps[2:]) and m.b('trk')==2 and cd.state=='play' and q>330,'danach weiter ueber die Grenze von 218 s und in den naechsten Titel, nichts wiederholt (%s)'%[j[1:4:2] for j in cd.jumps[2:]])
    m,cd=go(a5=True); m.run(5); m.type('f'); m.run(330); check(ops(cd)==['0x48','0xa5'] and m.b('trk')==2 and cd.state=='play','kennt das Laufwerk $A5: nach dem Vorspulen ohne Luecke')
    m,cd=go(keys='x3'); m.run(145); check(ops(cd)==['0x48','0x48'] and cd.stopat==T[3] and m.b('trk')==3 and cd.state=='play','Titel wiederholen')
    m,cd=go(); m.run(5); m.type(' '); m.run(3); p=cd.now(); m.type(' '); m.run(3); check(len(cd.jumps)==1 and cd.state=='play' and 0<cd.now()-p<4*75,'Pause und weiter')
    done()
