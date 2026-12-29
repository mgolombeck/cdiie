# Laufwerk mit Suchzeit: nach PLAY meldet es eine Weile die alte Stelle / keinen Zustand / nicht bereit
from tnet import *
class Slow(CD):
    art='alt'; lag=1.2; old=None; until=0; refuse=0
    def cmd(s,c):
        if c[0] in(0x47,0x45,0xC8):
            if s.refuse: s.refuse-=1; return s.err(0,0)
            p=s.now(); st=s.state; r=super().cmd(c)
            if not r[0]: s.old=(p,st); s.until=s.m.cyc+int(s.lag*MHZ); s.t0=s.until
            return r
        if s.m.cyc<s.until and c[0] in(0x42,0xCC,0xC2):
            if s.art=='nichtbereit': return s.err(2,4)
            if s.art=='kein' and c[0]!=0xC2: 
                return 0,(bytes([0,0x15,0,12,1,0x10,1,1])+bytes(8))[:c[8]] if c[0]==0x42 else (bytes([5,9,0,0,0,0]))
            k=(s.pos,s.state,s.t0); s.pos,_=s.old; s.state='pause'; r=super().cmd(c); s.pos,s.state,s.t0=k
            if c[0]==0x42: r=(0,bytes([r[1][0],0x11])+r[1][2:])
            if c[0]==0xCC: r=(0,b'\0'+r[1][1:])
            return r
        return super().cmd(c)
    def now(s): return s.pos if s.state=='play' and s.m.cyc<s.t0 else super().now()
def go(apple,art,refuse=0):
    m=Machine({}); cd=Slow(m,TR,END,apple); cd.art=art; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(6); return m,cd
def sec(cd): return cd.now()//75
if __name__=='__main__':
  for apple in(False,True):
    for art in('alt','kein','nichtbereit'):
        t='%s, meldet %s: '%('AppleCD SC' if apple else 'CD300',art); m,cd=go(apple,art)
        m.type(' '); m.run(4); check(cd.state=='play' and m.b('st')==1 and m.b('trk')==1,t+'PLAY')
        seen=set(); m.type('n')
        for i in range(30): m.run(.1); seen.add((m.b('trk'),m.b('st')))
        check(cd.track(cd.now())==2 and seen<={(1,1),(2,1)} and m.b('trk')==2 and list(seen).count((2,1))==1,t+'NEXT -> 2 %s'%sorted(seen))
        m.type('nnn'); m.run(4); check(cd.track(cd.now())==5 and m.b('trk')==5,t+'dreimal schnell NEXT -> 5 (ist %d/%d)'%(cd.track(cd.now()),m.b('trk')))
        a=sec(cd); m.type('f'); m.run(.35); d=m.b('rm')*60+m.b('rs'); m.run(3); b=sec(cd); check(9<=b-a<=14,t+'FF: %d s weiter'%(b-a)); check(d>=10,t+'FF: Anzeige springt sofort (%d s)'%d)
        a=sec(cd); m.type('fff'); m.run(4); b=sec(cd); check(28<=b-a<=36,t+'dreimal FF: %d s weiter'%(b-a))
        a=sec(cd); m.type('r'); m.run(3); check(-11<=sec(cd)-a<=-5,t+'REW: %d s'%(sec(cd)-a))
        m.type('p'); m.run(3); check(m.b('trk')==5 and cd.now()-TR[4]<75*5,t+'PREV: Anfang des Titels'); 
        q=cd.start(6)-75*6; cd.play(q,cd.stopat); cd.until=0; m.run(2); m.type('f'); m.run(3); check(cd.track(cd.now())==6 and m.b('trk')==6 and m.b('disc')==1,t+'FF ueber das Titelende: Titel 6')
  m,cd=go(False,'alt'); cd.refuse=2; m.type(' '); m.run(5); check(cd.state=='play' and m.b('st')==1,'PLAY zweimal ohne Grund abgelehnt: neuer Versuch')
  m,cd=go(False,'alt'); m.type(' '); m.run(4); cd.disc=False; cd.state='idle'; m.run(3); check(m.b('disc')==0,'CD entnommen')
  done()
