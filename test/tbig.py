# Das grosse Bild mit einer CoGS, die nur 24K fuer einen langsamen Leser aufhebt:
# der IIgs holt es in vier Streifen, der IIe am Stueck (klein genug)
from tnet import *
import random,io
from PIL import Image,ImageFilter
def pic(w,h):
    random.seed(5); im=Image.new('RGB',(250,250)); im.putdata([tuple(random.randrange(256) for _ in range(3)) for _ in range(62500)])
    im=im.filter(ImageFilter.GaussianBlur(1 if GS else 2.5)).resize((w,h),Image.LANCZOS).convert('P',palette=Image.ADAPTIVE,colors=256); b=io.BytesIO(); im.save(b,'GIF',interlace=0); return b.getvalue(),im.convert('RGB')
old=neta.picture
def go(what,bing=False,flaky=False,card='cogs'):
    m=Machine({}); m.scsi(5,SCSI(m,{3:CD(m,TR,END)})); n=neta.make(['A']*9,'Various','Turn up the bass 15','6c098b09')
    k=neta.Cog(n) if card=='cogs' else neta.Uth(n); m.card(3,{},k)
    if card=='cogs': k.c.room=24000
    P=n.pages; G=type(P).get
    if bing or flaky:
        bad=set()
        def get(s,key,d=None):
            f=G(s,key,d)
            if not callable(f): return f
            def h(req):
                if bing and b'/search/album' in req: return b'HTTP/1.1 200 OK\r\n\r\n{"data":[],"total":0}'
                a=f(req)
                if flaky and b'&cy=' in req and req not in bad: bad.add(req); return a[:len(a)//2]   # jeder Streifen bricht einmal ab
                return a
            return h
        type(P).get=get
    m.run(60,until=lambda:m.b('printed')==1); check(m.b('printed')==1,'%s: kleines Bild da'%what); m.type(' '); m.run(3)
    scb=lambda:bytes(m.ram[0xE1][0x9D00:0x9D00+180])
    for i in range(3):
        a=len(n.q); m.type('c'); m.run(90,until=lambda:min(scb())>2) if GS else m.run(60); m.run(3); q=n.q[a:]
        m.shot(HERE_+'/out/big_%s%d.png'%(what.split()[0],i))
        if GS and card=='cogs': check(scb()==b'\3'*45+b'\4'*45+b'\5'*45+b'\6'*45 and len(q)==(8 if flaky and i==0 else 4),'%s, Bild %d: vier Streifen, alles fein (%d Anfragen)'%(what,i+1,len(q)))
        elif GS: check(scb()==b'\3'*180 and len(q)==1,'%s, Bild %d: am Stueck'%(what,i+1))
        else: check(not hasattr(k.c,'lost') and len(q)==1,'%s, Bild %d: passt in die Karte'%(what,i+1))
        if bing: check(all('bing.net' in x for x in q),'%s: ueber die Bildersuche'%what)
        m.type([27]); m.run(3); check(m.b('scr')==0 and m.b('st')==1,'%s, Bild %d: zurueck, Musik laeuft'%(what,i+1))
neta.picture=pic
go('Deezer'); go('Bing',bing=True)
if GS: go('wacklig',flaky=True); go('Uthernet',card='uth'); neta.picture=old; go('Muster')
done()
