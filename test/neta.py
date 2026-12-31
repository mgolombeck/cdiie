# Kleines Internet: CDDB, Deezer-Suche, Bildwandler. Alles HTTP/1.0 ohne Verschluesselung
import io
from w5100sim import Net,W5100
from cogssim import CoGS
from fujisim import FujiNet
from modemsim import Modem
from PIL import Image,ImageDraw
import re
def size(req): return tuple(int(v) for v in re.search(rb'[&]w=(\d+)&h=(\d+)&fit',req).groups())
def picture(w,h):
    im=Image.new('RGB',(500,500),(20,40,120)); d=ImageDraw.Draw(im)
    for i in range(250): d.rectangle((0,i,500,i),fill=(20+i//2,40+i//4,120+i//3))
    d.ellipse((290,40,440,190),fill=(255,220,60)); d.polygon([(0,500),(180,190),(340,500)],fill=(30,110,50)); d.polygon([(200,500),(370,260),(500,470),(500,500)],fill=(20,70,40))
    d.rectangle((30,30,210,75),fill=(230,40,60)); d.rectangle((30,90,160,115),fill=(245,245,245))
    im=im.resize((w,h),Image.LANCZOS).convert('P',palette=Image.ADAPTIVE,colors=256); b=io.BytesIO(); im.save(b,'GIF',interlace=0); return b.getvalue(),im.convert('RGB')
def make(names,artist,album,disc):
    n=Net(); n.dns.update({'freedb.dbpoweramp.com':'10.1.1.20','gnudb.gnudb.org':'10.1.1.21','api.deezer.com':'10.1.1.22','wsrv.nl':'10.1.1.23'})
    H=b'HTTP/1.1 200 OK\r\nServer: test\r\nContent-Type: text/plain\r\n\r\n'
    n.q=[]
    def cddb(req):
        l=req.split(b'\r\n')[0].decode(); n.q.append(l)
        if 'cddb+query' in l: return H+(('200 rock %s %s / %s\r\n'%(disc,artist,album)).encode('utf-8') if disc in l else b'202 No match\r\n')
        t='210 rock %s CD database entry follows\r\n# xmcd\r\n#\r\nDISCID=%s\r\nDTITLE=%s / %s\r\nDYEAR=1984\r\nDGENRE=Synth\r\n'%(disc,disc,artist,album)
        return H+(t+''.join('TTITLE%d=%s\r\n'%(i,x) for i,x in enumerate(names))+'EXTD=\r\nPLAYORDER=\r\n.\r\n').encode('utf-8')
    def dz(req): n.q.append(req.split(b'\r\n')[0].decode()); return H+b'{"data":[{"id":"1","title":"X","cover":"https:\\/\\/api.deezer.com\\/album\\/1\\/image","cover_small":"https:\\/\\/a\\/56x56.jpg","cover_medium":"https:\\/\\/cdn-images.dzcdn.net\\/images\\/cover\\/0123456789abcdef0123456789abcdef\\/250x250-000000-80-0-0.jpg","cover_big":"x"}],"total":1}'
    def ws(req):
        l=req.split(b'\r\n')[0].decode(); n.q.append(l); import re
        assert 'url=ssl:tse1.mm.bing.net/th%3Fq%3D' in l or 'url=ssl:cdn-images.dzcdn.net/images/cover/0123456789abcdef0123456789abcdef/250x250-000000-80-0-0.jpg&' in l
        w,h=(int(re.search(r'&%s=(\d+)'%k,l)[1]) for k in 'wh'); g=picture(w,h)[0]; s=re.search(r'&cx=0&cw=(\d+)&ch=(\d+)&cy=(\d+)&',l)
        if not s: return H+g
        x,k,y=map(int,s.groups()); b=io.BytesIO(); Image.open(io.BytesIO(g)).convert('RGB').crop((0,y,x,y+k)).convert('P',palette=Image.ADAPTIVE,colors=256).save(b,'GIF',interlace=0); return H+b.getvalue()
    class P(dict):
        def get(s,k,d=None):
            f={'10.1.1.20':cddb,'10.1.1.21':cddb,'10.1.1.22':dz,'10.1.1.23':ws}.get(k[0])
            if f and k[2]!='*': return f
            return dict.get(s,k,d)
    n.pages=P({(ip,80,'/'):b'' for ip in ('10.1.1.20','10.1.1.21','10.1.1.22','10.1.1.23')})
    return n
class Uth:
    def __init__(s,net): s.c=W5100(net)
    def rd(s,r): return s.c.io_rd(r-4) if 4<=r<8 else 0
    def wr(s,r,v):
        if 4<=r<8: s.c.io_wr(r-4,v)
class Cog:
    def __init__(s,net): s.c=CoGS(net)
    def rd(s,r): return s.c.io_rd(r)
    def wr(s,r,v): s.c.io_wr(r,v)
class Fuji:
    def __init__(s,net): s.f=FujiNet(net,slot=0)
    def rd(s,r): return 0
    def wr(s,r,v): pass
    def sp(s,m,c,cl):
        if m.ram[0][cl+1]>8: return 0x28,0      # so viele Geraete gibt es am SmartPort nicht
        return s.f.sp(m,c,cl)
class SSC:
    """6551 mit WLAN-Modem. Takt je Zeichen, RTS haelt das Modem an (zwei Zeichen kommen noch nach)"""
    def __init__(s,m,net):
        s.m=m; s.hz=2800000 if __import__('os').environ.get('GS') else 1020484; s.md=Modem(net); s.md.ch[0].wr[5]=8; s.md.ch[0].wr[3]=1; s.cmd=0; s.ctl=0; s.last=0; s.rx=None; s.after=0; s.over=0; s.txfree=0; s.max=0
    def per(s): return {14:1042,15:521,0:87}[s.ctl&15]*s.hz//1020484
    def feed(s):
        if s.m.cyc-s.last<s.per(): return
        on=(s.cmd&12)==8
        if not on:
            if s.after<=0: return
            s.after-=1
        if s.md.io_rd(0x38)&1:
            b=s.md.io_rd(0x3A)
            if s.rx is not None and s.md.online and s.m.cyc-s.txfree>60000: s.over+=1
            s.rx=b; s.last=s.m.cyc
    def rd(s,r):
        s.feed()
        if r==9: return (8 if s.rx is not None else 0)|(16 if s.m.cyc>=s.txfree else 0)|(0 if s.md.online else 32)
        if r==8: b=s.rx or 0; s.rx=None; return b
        return [0,0,s.cmd,s.ctl][r&3]
    def wr(s,r,v):
        if r==8:
            assert (s.cmd&12)==8,'Sender aus'; assert s.m.cyc>=s.txfree; s.txfree=s.m.cyc+s.per(); s.md.io_wr(0x3A,v)
        elif r==10:
            if (s.cmd&12)==8 and (v&12)!=8: s.after=2
            s.cmd=v
        elif r==11: s.ctl=v
