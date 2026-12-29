# NEXT unter schlechten Umstaenden: langes Suchen, stumme und launische Laufwerke, Klicks waehrend gezeichnet wird
from tseek import *
class Bad(Slow):
    glitch=0; deny=0; dkey=(5,0x2C)
    def cmd(s,c):
        if c[0] in(0x47,0xC8) and s.deny: s.deny-=1; return s.err(*s.dkey)
        if c[0] in(0x42,0xCC) and s.glitch and s.m.cyc>=s.until:
            s.glitch-=1; return (0,(bytes([0,0x15,0,12,1,0x10,1,1])+bytes(8))[:c[8]]) if c[0]==0x42 else (0,bytes([5,9,0,0,0,0]))
        return super().cmd(c)
class Bus(SCSI):
    '''antwortet mute Sekunden lang nicht auf die Auswahl, nachdem PLAY kam'''
    deaf=0
    def wr(s,r,v):
        d=s.d
        if s.m.cyc<s.deaf: s.d={}
        try: super().wr(r,v)
        finally: s.d=d
def go(apple=False,art='alt',mouse=False):
    m=Machine({}); cd=Bad(m,TR,END,apple); cd.art=art; b=Bus(m,{3:cd},True); m.scsi(7,b)
    if mouse: m.mouse(4)
    m.run(12,until=lambda:m.b('disc')==1); m.run(6); return m,cd,b
def ist(m,cd,n): return cd.state=='play' and cd.track(cd.now())==n and m.b('trk')==n and m.b('st')==1
if __name__=='__main__':
  for apple in(False,True):
    for art in('alt','kein','nichtbereit'):
        t='%s, %s: '%('AppleCD SC' if apple else 'CD300',art); m,cd,b=go(apple,art); cd.lag=6
        m.type(' '); m.run(9); check(ist(m,cd,1),t+'PLAY, 6 s bis es laeuft')
        ok=True
        for n in range(2,6): m.type('n'); m.run(8); ok&=ist(m,cd,n)
        check(ok,t+'viermal NEXT mit je 6 s Suchzeit (Titel %d/%d)'%(cd.track(cd.now()),m.b('trk')))
    t='AppleCD SC: ' if apple else 'CD300: '
    m,cd,b=go(apple); m.type(' '); m.run(4); m.type('n'); m.run(3); cd.glitch=1; m.run(3); check(ist(m,cd,2),t+'einzelnes "spielt nicht" zaehlt nicht'); m.type('n'); m.run(3); check(ist(m,cd,3),t+'danach NEXT -> 3')
    for k in((5,0x2C),(0,0),(11,0),(2,4)):
        m,cd,b=go(apple); m.type(' '); m.run(4); cd.deny=2; cd.dkey=k; m.type('n'); m.run(5); check(ist(m,cd,2),t+'NEXT zweimal abgelehnt (%d/%02X) -> 2'%k)
    m,cd,b=go(apple); m.type(' '); m.run(4); b.deaf=m.cyc+int(1.5*MHZ); m.type('n'); m.run(8); check(ist(m,cd,2) and m.b('disc')==1,t+'Laufwerk antwortet 1,5 s nicht: NEXT -> 2')
    m,cd,b=go(apple); m.type(' '); m.run(4); m.type('n'); m.run(2.5); b.deaf=m.cyc+int(1.5*MHZ); m.run(6); check(ist(m,cd,2) and m.b('disc')==1,t+'Laufwerk schweigt spaeter: CD bleibt da')
  # kurze Klicks (60 ms) zu beliebigen Zeiten, auch waehrend die Titelzeile gezeichnet wird
  import random; random.seed(4)
  m,cd,b=go(mouse=True); cd.lag=.4; m.type(' '); m.run(4)
  X,Y=((180,186) if GS else (325,182)); m.ms.update(x=X//2 if not GS else X,y=Y); m.run(.5); n=1; bad=[]
  for i in range(24):
      m.ms['dn']=1; m.run(.06); m.ms['dn']=0; m.run(.12+random.random()*.5); n+=1
      if n==9: m.run(3); bad.append((n,m.b('trk'))); m.type('1'); m.run(3); n=1
  m.run(4); bad.append((n,m.b('trk'))); check(all(a==b for a,b in bad),'24 kurze Klicks auf NEXT, alle gezaehlt %s'%bad); check(ist(m,cd,n),'Laufwerk spielt den Titel')
  done()
