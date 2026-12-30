# Laufwerke, die von selbst anhalten: an jeder Titelgrenze (SOTC) oder wegen eines Lesefehlers
from tnet import *
class Halt(CD):
    sotc=False; bad=None; bcode=0x14
    def now(s):
        if s.state=='play':
            p=s.pos+(s.m.cyc-s.t0)*75//MHZ
            if s.sotc:
                e=next((t for t in s.tr+[s.end] if t>s.pos),s.end)
                if p>=e and e<s.stopat: s.state='end'; s.pos=e; return e
            if s.bad and s.pos<s.bad[1] and p>=s.bad[0]: s.state='err'; s.pos=s.bad[0]; return s.pos
        return super().now()
    def cmd(s,c):
        if s.now() is not None and s.state=='err' and c[0] in(0x42,0xCC):
            st=s.state; s.state='idle'; r=super().cmd(c); d=bytearray(r[1])
            if c[0]==0x42: d[1]=s.bcode
            else: d[0]=4
            return 0,bytes(d)
        return super().cmd(c)
KURZ=[150+i*75*20 for i in range(9)]; KEND=150+9*75*20
def go(apple,**k):
    m=Machine({}); cd=Halt(m,KURZ,KEND,apple); [setattr(cd,a,b) for a,b in k.items()]; m.scsi(7,SCSI(m,{3:cd},True)); m.run(12,until=lambda:m.b('disc')==1); m.run(5); return m,cd
if __name__=='__main__':
  for apple in(False,True):
    t='AppleCD SC: ' if apple else 'CD300: '
    m,cd=go(apple,sotc=True); m.type(' '); seen=[]
    for i in range(170):
        m.run(2)
        if not m.b('st'): m.run(1)              # (gerade beim Anstossen des naechsten Titels?)
        k=(m.b('trk') if m.b('st') else 0)
        if not seen or seen[-1]!=k: seen.append(k)
        if len(seen)>2 and k==0: break
    check([x for x in seen if x][:9]==list(range(1,10)) and m.b('st')==0 and m.b('trk')==1,t+'haelt an jeder Titelgrenze an: spielt trotzdem bis zum Ende, dann Stopp %s'%seen)
    a=75*(20*2+9)+150; m,cd=go(apple,bad=(a,a+75*3)); m.type('3'); m.run(31); check(cd.state=='play' and m.b('st')==1 and m.b('trk')==3 and cd.now()>a+75*3,t+'Kratzer von 3 s: springt darueber hinweg')
    m,cd=go(apple,bad=(a,KEND)); m.type('3'); m.run(130); check(m.b('st')==0 and m.b('disc')==1,t+'Rest der CD unlesbar: gibt nach einigen Versuchen auf'); n=len(cd.log); m.run(3); m.type(' '); m.run(4); check(cd.state=='play' and m.b('trk')==1,t+'danach wieder bedienbar')
    m,cd=go(apple,sotc=True); m.type('xx'); m.type('9'); m.run(28); check(cd.state=='play' and m.b('trk')==1,t+'CD wiederholen mit Halt an der Grenze: Titel 1')
    m,cd=go(apple,sotc=True); m.type('x'); m.type('4'); m.run(48); check(cd.state=='play' and m.b('trk')==4,t+'Titel wiederholen')
    m,cd=go(apple); m.type(' '); m.run(6); m.type('s'); m.run(4); check(cd.state!='play' and m.b('st')==0,t+'STOP bleibt STOP')
  done()
