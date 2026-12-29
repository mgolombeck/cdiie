from tnet import *
H='2bea643b92a8fc6b19a23756f718cbd4'
def j(a,b,k,h): return ''.join('"%s_%s":"https:\\/\\/cdn-images.dzcdn.net\\/images\\/%s\\/%s\\/%dx%d-000000-80-0-0.jpg",'%(a,n,b,h,s,s) for n,s in(('small',56),('medium',250),('big',500),('xl',1000)))
REAL=('{"data":[{"id":12114248,"title":"The Wall","link":"https:\\/\\/www.deezer.com\\/album\\/12114248","cover":"https:\\/\\/api.deezer.com\\/album\\/12114248\\/image",'+j('cover','cover',0,H)+'"md5_image":"'+H+'","genre_id":152,"nb_tracks":26,"record_type":"album","tracklist":"https:\\/\\/api.deezer.com\\/album\\/12114248\\/tracks","explicit_lyrics":false,"artist":{"id":860,"name":"Pink Floyd","link":"https:\\/\\/www.deezer.com\\/artist\\/860",'+j('picture','artist',0,'0aaad29662a33e33350f999d6b26e517')+'"type":"artist"},"type":"album"}],"total":95,"next":"https:\\/\\/api.deezer.com\\/search"}').encode()
HD=b'Server: Apache\r\nDate: Sun, 27 Dec 2026 19:30:00 GMT\r\nContent-Type: application/json; charset=utf-8\r\nP3P: policyref="/w3c/p3p.xml" CP="IDC DSP COR CURa ADMa OUR IND PHY ONL COM STA"\r\nX-Content-Type-Options: nosniff\r\nAccess-Control-Allow-Origin: *\r\nAccess-Control-Max-Age: 86400\r\nAccess-Control-Allow-Methods: POST, GET, OPTIONS, DELETE, PUT\r\nAccess-Control-Allow-Headers: X-Requested-With, Content-Type, Authorization, Origin, Accept, Accept-Encoding\r\nX-Org: FR\r\nSet-Cookie: dzr_uniq_id=dzr_uniq_id_frabcdef0123456789; expires=Fri, 25-Jun-2027 19:30:00 GMT; Max-Age=15552000; path=/; domain=.deezer.com\r\n'
ch=lambda b,n: b''.join(b'%x\r\n'%len(b[i:i+n])+b[i:i+n]+b'\r\n' for i in range(0,len(b),n))+b'0\r\n\r\n'
V={'echt':b'HTTP/1.1 200 OK\r\n'+HD+b'Connection: close\r\n\r\n'+REAL,
 'gestueckelt':b'HTTP/1.1 200 OK\r\n'+HD+b'Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n'+ch(REAL,1200),
 'Umleitung':b'HTTP/1.1 301 Moved Permanently\r\nLocation: https://api.deezer.com/\r\nContent-Length: 0\r\n\r\n',
 'abgelehnt':b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n','leer':b'HTTP/1.1 200 OK\r\n'+HD+b'\r\n{"data":[],"total":0}','nichts':b''}
import tnet
NF=b'HTTP/1.1 404 Not Found\r\n\r\n'
def lauf(v,wsv=None,art='The Beatles',alb='Rubber Soul (Remastered)'):
    m=Machine({}); cd=CD(m,TR,END); m.scsi(7,SCSI(m,{3:cd},True)); n=neta.make(NM,art,alb,'6c098b09'); m.card(3,{},neta.Uth(n))
    g=n.pages.get; req=[]
    def ws(r):
        req.append(r.split(b'\r\n')[0].decode())
        if wsv is not None: return wsv
        return b'HTTP/1.1 200 OK\r\n\r\n'+neta.picture(*neta.size(r))[0]
    class P(dict):
        def get(s,key,d=None):
            if key[0]=='10.1.1.22' and key[2]!='*': return lambda r:(req.append(r.split(b'\r\n')[0].decode()),v)[1]
            if key[0]=='10.1.1.23' and key[2]!='*': return ws
            return g(key,d)
    n.pages=P(n.pages); msgs=[]
    def f(mm,pc):
        a=m.A.value|m.X.value<<8; s=b''
        while m.ram[0][a]: s+=bytes([m.ram[0][a]]); a+=1
        msgs.append(s.decode('latin-1')); return 0
    m.traps[m.sym('msg')]=1; m.fnjsr=f
    t=m.run(60,until=lambda:m.b('printed')==1 or any('No cover' in x for x in msgs)); m.run(1.5)
    return m,m.b('printed')==1,req,msgs
B='GET /?url=ssl:tse1.mm.bing.net/th%3Fq%3DThe+Beatles+Rubber+Soul++Remastered++album+cover%26w%3D250%26h%3D250%26c%3D7'+KL+'&fit=fill&output=gif&n=1 HTTP/1.0'
for k,v in V.items():
    m,ok,req,msgs=lauf(v); bing=k not in('echt','gestueckelt')
    check(ok and (req[-1]==B)==bing and not m.b('nerr'),'Deezer %s: Bild ueber %s'%(k,'Bildersuche' if bing else 'Deezer'))
    if k=='abgelehnt':
        m.type('c'); m.run(25); check(GR in req[-1] and 'bing' in req[-1],'grosse Huelle ueber Bildersuche'); m.type(' '); m.run(3); check(m.b('scr')==0 and not m.badw.value,'zurueck, sauber')
m,ok,req,msgs=lauf(V['abgelehnt'],NF); print(msgs[-1]); check(not ok and msgs[-1]=='No cover. Deezer: 403, search: 404','beide verweigert: Grund steht da')
m,ok,req,msgs=lauf(V['nichts'],b''); print(msgs[-1]); check('Deezer: no answer, search: no answer' in msgs[-1],'keine Antwort: Grund steht da')
m,ok,req,msgs=lauf(V['echt'],NF); print(msgs[-1]); check('Deezer: 404' in msgs[-1] or 'Deezer: nothing' in msgs[-1],'Bildwandler verweigert')
m,ok,req,msgs=lauf(V['leer'],None,'Die Ärzte','Le Frisur'); check('Die+%C3%84rzte+Le+Frisur+album' in req[-1],'Umlaute in der Suche')
m=None
import neta as N
roh=[]
o=N.make
def mk(*a):
    n=o(*a); g=n.pages.get
    class P(dict):
        def get(s,k,d=None):
            f=g(k,d); return (lambda r:(roh.append(r),f(r))[1]) if callable(f) else f
    n.pages=P(n.pages); return n
m=Machine({}); cd=CD(m,TR,END); m.scsi(7,SCSI(m,{3:cd},True)); n=mk(NM,'The Beatles','Rubber Soul','6c098b09'); m.card(3,{},N.Uth(n)); m.run(60,until=lambda:m.b('printed')==1)
d=[r for r in roh if b'deezer' in r][0]; print(d)
check(d==b'GET /search/album?q=The+Beatles+++Rubber+Soul&limit=1 HTTP/1.0\r\nHost: api.deezer.com\r\nUser-Agent: GSOS95/2.18 (Apple IIgs)\r\n\r\n','Kopfzeilen wie beim IIgs')
done()
