# Titelende: Laufwerke mit Pause vor dem naechsten Titel (Index 0), mit falschen Auskuenften und Fehlern; Musik darf nicht springen
from tnet import *
class D(CD):
    gap=0; sotc=False; lie=None; errs=None; jumps=None
    # Titelnummer nach Q: der Vorlauf (Index 0) gehoert schon zum naechsten Titel
    def track(s,p):
        n=1
        for i,t in enumerate(s.tr):
            if p>=t-s.gap*75: n=i+1
        return n
    def now(s):
        if s.state=='play' and s.sotc:
            p=s.pos+(s.m.cyc-s.t0)*75//MHZ; n=s.track(s.pos)
            e=(s.tr[n]-s.gap*75) if n<len(s.tr) else s.end
            if p>=e and e<s.stopat: s.state='end'; s.pos=e; return e
        return super().now()
    def play(s,a,b): (s.jumps if s.jumps is not None else []).append((round(s.m.cyc/MHZ,1),round((s.now()-150)/75,1),s.state,round((a-150)/75,1))); super().play(a,b)
    def cmd(s,c):
        if c[0]==0x42:
            p=(s.now()-150)/75
            if s.errs and s.errs[0]<=p<s.errs[1]: return s.err(*s.errs[2])
            r=super().cmd(c)
            if s.lie and s.lie[0]<=p<s.lie[1]: d=bytearray(r[1]); d[1]=s.lie[2]; return 0,bytes(d)
            return r
        return super().cmd(c)
T=[150+i*75*40 for i in range(6)]; E=150+6*75*40
def go(sec,keys=' ',**k):
    m=Machine({}); cd=D(m,T,E); cd.jumps=[]; [setattr(cd,a,b) for a,b in k.items()]; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(5); cd.jumps.clear(); m.type(keys); m.run(sec); return m,cd
if __name__=='__main__':
  L=(('normal',{}),('Vorlauf von 3 s',dict(gap=3)),('meldet kurz "fertig"',dict(lie=(35,36,0x13))),('meldet 3 s "kein Status"',dict(lie=(35,38,0x15))),('meldet 3 s nichts',dict(lie=(35,38,0))),
     ('8 s Lesefehler bei der Abfrage',dict(errs=(33,41,(3,0x11)))),('8 s nicht bereit',dict(errs=(33,41,(2,4)))),('"Medium gewechselt"',dict(errs=(33,43,(2,0x28)))),('einmal "keine CD"',dict(errs=(35,35.6,(2,0x3A)))))
  for n,k in L:
    m,cd=go(100,**k); p=(cd.now()-150)/75; check(len(cd.jumps)==1 and p>95 and m.b('trk')==3 and m.b('st')==1,'%s: Musik laeuft ohne Eingriff weiter, Anzeige stimmt'%n)
  for g in(0,2,6):
    m,cd=go(110,sotc=True,gap=g); check(cd.state=='play' and m.b('trk')==3 and len(cd.jumps)==3 and all(j[3]>=j[1]-1 for j in cd.jumps),'haelt an jeder Titelgrenze an (Vorlauf %d s): geht dort weiter, nie zurueck'%g)
  m,cd=go(100,errs=(20,75,(3,0x11))); check(len(cd.jumps)==1 and cd.state=='play','55 s lang nur Fehler: Musik laeuft, kein Neustart bei Titel 1')
  for neu in(False,True):
    m,cd=go(20); cd.disc=False; m.run(5); a=m.b('disc'); cd.jumps.clear(); cd.disc=True; cd.state='idle'; cd.ua=True
    if neu: cd.end+=75*7
    m.run(12); check(a==0 and m.b('disc')==1 and len(cd.jumps)==neu,'andere CD eingelegt: startet von selbst' if neu else 'dieselbe CD taucht wieder auf: startet nicht von selbst')
  m,cd=go(20); m.type('e'); m.run(3); cd.jumps.clear(); cd.disc=True; cd.ua=True; m.run(12); check(len(cd.jumps)==1,'mit E ausgeworfen und wieder eingelegt: startet')
  m,cd=go(20,errs=(0,0,(3,1))); import random; random.seed(3)
  for i in range(300): m.joy(random.choice([0,700,1400,2000,2800,9**6]),random.choice([0,700,1400,2000,2800,9**6])); m.run(.1)
  check(len(cd.jumps)==1 and m.b('st')==1 and m.b('trk')==2,'leerer Joystick-Anschluss mit wilden Werten: kein Knopf wird gedrueckt'); m.joy()
  m,cd=go(55,keys='6'); check(m.b('st')==0 and m.b('trk')==1 and len(cd.jumps)==1,'Ende der CD: Stopp, Titel 1')
  done()
