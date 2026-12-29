# Colours against the table of Apple IIe Technical Note 3, place of the text lines, old cached covers
from tnet import *
import io,collections
sys.path.insert(0,HERE_+'/../tools')
TN={'black':(0,0,0,0),'magenta':(8,0x11,0x22,0x44),'brown':(0x44,8,0x11,0x22),'orange':(0x4C,0x19,0x33,0x66),'dgreen':(0x22,0x44,8,0x11),'grey1':(0x2A,0x55,0x2A,0x55),'green':(0x66,0x4C,0x19,0x33),'yellow':(0x6E,0x5D,0x3B,0x77),'dblue':(0x11,0x22,0x44,8),'violet':(0x19,0x33,0x66,0x4C),'grey2':(0x55,0x2A,0x55,0x2A),'pink':(0x5D,0x3B,0x77,0x6E),'mblue':(0x33,0x66,0x4C,0x19),'lblue':(0x3B,0x77,0x6E,0x5D),'aqua':(0x77,0x6E,0x5D,0x3B),'white':(0x7F,)*4}
nr={}
for k,v in TN.items():
    b=[v[i//7]>>(i%7)&1 for i in range(28)]; q={b[i]|b[i+1]<<1|b[i+2]<<2|b[i+3]<<3 for i in range(0,28,4)}; assert len(q)==1; nr[k]=q.pop()
P=dhr.PAL; hue=lambda n:P[nr[n]]
check(sorted(nr.values())==list(range(16)),'Tabelle vollstaendig')
check(hue('magenta')[0]>hue('magenta')[2] and hue('orange')[0]>200>hue('orange')[2] and hue('dblue')[2]>hue('dblue')[0] and hue('mblue')[2]>200 and hue('green')[1]>200 and hue('brown')[2]<hue('brown')[0] and hue('aqua')[1]>200 and min(hue('yellow')[:2])>200>hue('yellow')[2],'Farbtafel wie bei Apple')
def disc(m):
    p=list(dhr.rows(bytes(m.ram[1][0x2000:0x4000]),bytes(m.ram[0][0x2000:0x4000]))); return p,collections.Counter(sum(p[y][x*4+k]<<k for k in range(4)) for y in range(35,50) for x in range(20,34))
def lauf(rgb,old=None):
    def pic(r):
        g=io.BytesIO(); w,h=neta.size(r); im=Image.new('P',(w,h)); im.putpalette(list(rgb)*256); im.putdata([(x+y)&255 for y in range(h) for x in range(w)]); im.save(g,'GIF'); return b'HTTP/1.1 200 OK\r\n\r\n'+g.getvalue()
    m=Machine(dict(old or {})); cd=CD(m,TR,END); m.scsi(7,SCSI(m,{3:cd},True)); n=neta.make(['Drive My Car']*9,'beatles','Rubber Soul','6c098b09'); m.card(3,{},neta.Uth(n)); req=[]; g=n.pages.get
    class Q(dict):
        def get(s,key,d=None):
            if key[0]=='10.1.1.23' and key[2]!='*': return lambda r:(req.append(r),pic(r))[1]
            return g(key,d)
    n.pages=Q(n.pages)
    m.run(90,until=lambda:m.b('printed')==1); m.run(1); return m,req
for name,rgb,ok in(('Rot',(230,20,20),('magenta','orange','brown')),('Blau',(20,20,230),('dblue','mblue')),('Gruen',(20,210,20),('green','dgreen')),('Gelb',(250,250,30),('yellow',))):
    m,req=lauf(rgb); p,c=disc(m); t=c.most_common(1)[0][0]; s=sum(c[nr[k]] for k in ok); check(s>.75*sum(c.values()),'%s bleibt %s (%d von %d)'%(name,name,s,sum(c.values())))
    m.shot(HERE_+'/out/col_%s.png'%name)
def ys(x0,x1,a,b): r=[y for y in range(a,b) if any(p[y][x0:x1])]; return r[0],r[-1]
check(ys(230,276,94,110)==ys(286,310,94,110),'title: Schild und Text gleich hoch'); check(ys(200,276,112,125)==ys(286,559,112,125),'artist: gleich hoch'); check(ys(196,276,127,138)==ys(286,559,127,138),'album: gleich hoch')
m.run(12); p,_=disc(m); b=ys(200,559,139,152); check(b[1]<=149 and b[0]>=140,'untere Zeile frei zwischen album und Balken %s'%(b,))
k=CF+'6c098b09'; dk=dict(m.fs); check(dk[k][1]==2 and len(dk[k])==CL,'Huelle gespeichert, neue Kennung')
m,req=lauf((20,20,230),dk); check(not req and m.b('printed')==1,'gespeicherte Huelle ohne Netz da')
alt=dict(dk); alt[k]=bytes([dk[k][0],1])+bytes(dk[k][2:4])+bytes(4096)+bytes([0x11])*512
m,req=lauf((230,20,20),alt); p,c=disc(m); check(len(req)>=1 and m.fs[k][1]==2 and c[nr['magenta']]+c[nr['orange']]+c[nr['brown']]>.7*sum(c.values()),'alte Huelle mit falschen Farben wird neu geholt')
done()
