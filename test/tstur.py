# Stoerrische Laufwerke: nehmen PLAY waehrend der Wiedergabe an und tun nichts, oder lehnen es ab
from tseek import *
class Stur(Slow):
    '''kind: was erst geschehen muss, damit ein PLAY waehrend der Wiedergabe wirkt'''
    kind='pause'; laut=False; frei=False; muted=0
    def cmd(s,c):
        op=c[0]; busy=s.state=='play' and s.m.cyc>=s.until
        if op in(0x47,0x45,0xC8,0x48) and busy or op in(0x47,0x45) and s.kind in('seek','index','stop') and s.state=='pause' and not s.frei:
            if not s.frei and not(s.kind=='index' and op==0x48):
                s.muted+=1; s.log.append(bytes(c))
                return s.err(*s.laut) if s.laut else (0,b'')
        if op==0x48:
            if s.apple: return s.err(5,0x20)
            e=s.start(c[7]+1); s.frei=False; return super().cmd([0x47,0,0,*msf(s.start(c[4])),*msf(e),0])
        if op==0x2B:
            s.log.append(bytes(c)); 
            if s.kind=='seek': s.frei=True; s.pos=s.now(); s.state='idle'
            return 0,b''
        if op==0x1B and not c[4]&1 and s.kind=='stop': s.frei=True
        if op==0xCB and s.apple and s.kind!='pause': s.frei=True
        r=super().cmd(c)
        if op in(0x47,0x45,0xC8) and not r[0]: s.frei=False
        return r
class Abbruch(Slow):
    '''sucht lag Sekunden; wird es in dieser Zeit angesprochen, bleibt der Laser unterwegs stehen und spielt dort'''
    kind='alt'; n=0
    def cmd(s,c):
        if s.m.cyc<s.until and c[0] in(0x42,0xCC,0xC2,0):
            a=s.old[0]; f=1-(s.until-s.m.cyc)/(s.lag*MHZ); s.pos=int(a+(s.pos-a)*f); s.t0=s.m.cyc; s.until=0; s.n+=1
        return CD.cmd(s,c) if s.m.cyc>=s.until and c[0] not in(0x47,0x45,0xC8) else super().cmd(c)
def go(kind,laut,apple=False):
    m=Machine({}); cd=Stur(m,TR,END,apple); cd.kind=kind; cd.laut=laut; cd.lag=.8; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(6); return m,cd
if __name__=='__main__':
  for kind in('pause','seek','index','stop'):
    for laut in(False,(0,0),(5,0x2C)):
        t='PLAY wirkt erst nach %s, %s: '%(kind,'Sense %d/%02X'%laut if laut else 'schweigt'); m,cd=go(kind,laut); m.type(' '); m.run(4); a=cd.track(cd.now()); ok=[]
        for n in(2,3,4):
            m.type('n'); m.run(16 if kind!='pause' else 5); ok.append((cd.track(cd.now()),m.b('trk'),cd.state))
        check(a==1 and ok==[(n,n,'play') for n in(2,3,4)],t+'dreimal NEXT %s'%ok)
  for apple in(False,True):
    for lag in(.3,.9,1.6,2.8):
        t='%s bricht das Suchen bei Nachfrage ab, %.1f s: '%('AppleCD SC' if apple else 'CD300',lag)
        m=Machine({}); cd=Abbruch(m,TR,END,apple); cd.lag=lag; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(6); m.type(' '); m.run(12); ok=[]
        for n in range(2,8): m.type('n'); m.run(2+lag*6); ok.append((cd.track(cd.now()),m.b('trk')))
        check(ok==[(n,n) for n in range(2,8)] and cd.now()-TR[6]<75*20,t+'sechsmal NEXT %s, %d Abbrueche'%(ok,cd.n))
  m.type('v'); m.run(3)
  if GS:
      m.shot(HERE_+'/out/log.png')
  else:
      from tui import t80
      print('\n'.join(t80(m)))
  done()
