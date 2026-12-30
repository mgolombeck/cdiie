# Pruefstand: Apple IIe mit SCSI-Karte, CD-Laufwerk, Netzwerkkarten und nachgebildeten ProDOS-Aufrufen
import ctypes,struct,sys,os
HERE_=os.path.dirname(os.path.abspath(__file__)); os.makedirs(HERE_+'/out',exist_ok=True)
sys.path.insert(0,HERE_+'/sim'); sys.path.insert(0,HERE_+'/../tools')
from PIL import Image
import dhr
HERE=os.path.dirname(os.path.abspath(__file__)); B=HERE+'/../build/'
GS=bool(os.environ.get('GS')); MHZ=2800000 if GS else 1020484
if GS: B=HERE+'/../build/gs/'
KL,GR,CF,CL=('&w=80&h=80','&w=216&h=180','CDDB/G',7172) if GS else ('&w=64&h=64','&w=98&h=180','CDDB/C',4612)
LIB='/cpu816.so' if GS else '/cpu.so'
bcd=lambda v:(v//10)<<4|v%10
unb=lambda b:(b>>4)*10+(b&15)
msf=lambda f:(f//4500,f//75%60,f%75)
class CD:
    """CD-Laufwerk am SCSI-Bus. apple=True: AppleCD SC (nur Apple-Befehle), sonst SCSI-2"""
    def __init__(s,m,tracks,end,apple=False,data=()):
        s.m=m; s.tr=tracks; s.end=end; s.apple=apple; s.data=set(data); s.disc=True
        s.state='idle'; s.pos=150; s.stopat=end; s.t0=0; s.log=[]; s.ua=True; s.sense=(0,0); s.spin=True; s.no47=False
        s.name=b'SONY    CD-ROM CDU-8002 ' if apple else b'MATSHITACD-ROM CR-8004  '
    def now(s):
        if s.state=='play':
            p=s.pos+(s.m.cyc-s.t0)*75//MHZ
            if p>=s.stopat: s.state='end'; s.pos=s.stopat; return s.stopat
            return p
        return s.pos
    def play(s,a,b): s.pos=a; s.stopat=b; s.t0=s.m.cyc; s.state='play'
    def track(s,p):
        n=1
        for i,t in enumerate(s.tr):
            if p>=t: n=i+1
        return n
    def start(s,n): return s.tr[n-1] if n<=len(s.tr) else s.end
    def err(s,k,c): s.sense=(k,c); return 2,b''
    def cmd(s,c):
        s.log.append(bytes(c)); op=c[0]
        if op==0x03: k,a=s.sense; s.sense=(0,0); return 0,bytes([0x70,0,k,0,0,0,0,10,0,0,0,0,a,0,0,0,0,0])
        if op==0x12: return 0,(bytes([5,0x80,1 if s.apple else 2,1,31,0,0,0])+s.name+b'1.0f')[:c[4]]
        if s.ua: s.ua=False; return s.err(6,0x29)
        if op in (0x1E,): return 0,b''
        if op==0x1B:
            if c[4]&2:
                if s.apple: return s.err(5,0x20)
                s.disc=bool(c[4]&1); s.state='idle'
            else: s.spin=bool(c[4]&1); s.state='idle'
            return 0,b''
        if op==0xC0 and s.apple: s.disc=False; s.state='idle'; return 0,b''
        if not s.disc: return s.err(2,0xB0 if s.apple else 0x3A)
        if op==0: return (0,b'') if s.spin else s.err(2,4)
        if not s.spin: return s.err(2,4)
        p=s.now(); t=s.track(p)
        if not s.apple:
            if op==0x43:
                assert c[1]&2; L=c[7]<<8|c[8]; fr=c[6]; d=b''
                for n in range(1,len(s.tr)+1):
                    if n>=fr: d+=bytes([0,0x14 if n in s.data else 0x10,n,0,0,*msf(s.start(n))])
                d+=bytes([0,0x10,0xAA,0,0,*msf(s.end)])
                return 0,(struct.pack('>H',len(d)+2)+bytes([1,len(s.tr)])+d)[:L]
            if op==0x42:
                au={'play':0x11,'pause':0x12,'end':0x13,'idle':0x15}[s.state]
                if s.state=='end': s.state='idle'
                return 0,bytes([0,au,0,12,1,0x10,t,1,0,*msf(p),0,*msf(abs(p-s.start(t)))])[:c[8]]
            if op==0x47:
                if s.no47: return s.err(5,0x20)
                a=(c[3]*60+c[4])*75+c[5]; b=(c[6]*60+c[7])*75+c[8]
                if a>=b or a>=s.end: return s.err(5,0x21)
                s.play(a,b); return 0,b''
            if op==0x45:
                a=(c[2]<<24|c[3]<<16|c[4]<<8|c[5])+150; s.play(a,a+(c[7]<<8|c[8])); return 0,b''
            if op==0x4B:
                if s.state not in('play','pause'): return s.err(5,0x2C)
                if c[8]&1: s.t0=s.m.cyc; s.state='play'
                else: s.pos=p; s.state='pause'
                return 0,b''
            return s.err(5,0x20)
        ty=c[9]&0xC0
        def ad(): return (unb(c[5])*60+unb(c[6]))*75+unb(c[7]) if ty==0x40 else s.start(unb(c[5])) if ty==0x80 else (c[2]<<24|c[3]<<16|c[4]<<8|c[5])+150
        if op==0xC1:
            L=c[7]<<8|c[8]
            if ty==0: d=bytes([1,bcd(len(s.tr)),0,0])
            elif ty==0x40: d=bytes(bcd(v) for v in msf(s.end))+b'\0'
            else:
                d=b''; n=unb(c[5])
                while len(d)<L: d+=bytes([4 if n in s.data else 0])+bytes(bcd(v) for v in msf(s.start(min(n,len(s.tr)+1)))); n+=1
            return 0,d[:L]
        if op==0xCC: return 0,bytes([{'play':0,'pause':1,'end':3,'idle':5}[s.state],9,0,*(bcd(v) for v in msf(p))])[:c[8]]
        if op==0xC2: return 0,bytes([0,bcd(t),1,*(bcd(v) for v in msf(p-s.start(t))),*(bcd(v) for v in msf(p))])[:c[8]]
        if op==0xCB:
            if ty==0 and not any(c[2:6]): s.state='idle'
            else: s.stopat=ad()
            return 0,b''
        if op==0xC8:
            a=ad(); s.play(a,s.stopat)
            if not c[1]&0x10: s.state='pause'
            return 0,b''
        if op==0xCA:
            if c[1]&0x10: s.pos=p; s.state='pause'
            else: s.t0=s.m.cyc; s.state='play'
            return 0,b''
        return s.err(5,0x20)
class SCSI:
    """NCR 5380 mit Zielgeraeten; hs = High-Speed-Karte"""
    def __init__(s,m,devs,hs=False,own=7):
        s.m=m; s.d=devs; s.hs=hs; s.own=own; s.r=[0]*8; s.tgt=None; s.phase=None; s.req=0; s.hsr=[0]*16; s.hsr[12]=0x2B; s.hsr[9]=0x33; s.block=False; s.n=0
        s.viol=[]
    def bus(s):
        v=0
        if s.r[1]&0x80: v|=0x80
        if s.r[1]&4: v|=2
        if s.tgt is not None: v|=0x40|(0x20 if s.req else 0)|{'cmd':8,'in':4,'st':12,'mi':0x1C,None:0}[s.phase]
        return v
    def rd(s,r):
        s.n+=1
        if r==0:
            if s.phase in('in','st','mi') and s.tgt is not None: return s.q[0] if s.q else 0
            return s.r[0] if s.r[1]&1 else 0
        if r in(1,2,3): return s.r[r]
        if r==4: return s.bus()
        if r<8: return 0
        if s.hs: return ((~s.own&7)<<5) if r==14 else s.hsr[r]
        return (1<<s.own) if r==9 else 0xFF
    def wr(s,r,v):
        if r>7:
            if s.hs: s.hsr[r]=v
            elif r==12: s.block=True
            elif r in(13,10,11): s.block=False
            return
        if r==1:
            old=s.r[1]; s.r[1]=v
            if v&0x80: s.tgt=None; s.phase=None; return
            if v&4 and not old&4 and s.tgt is None:
                assert v&1; ids=[i for i in range(8) if s.r[0]>>i&1 and i!=s.own]
                assert len(ids)==1 and s.r[0]>>s.own&1,'Auswahl %02X'%s.r[0]
                if ids[0] in s.d: s.tgt=ids[0]; s.phase=None; s.sel=True
            if old&4 and not v&4 and s.tgt is not None and s.phase is None: s.phase='cmd'; s.c=[]; s.req=1
            if v&0x10 and not old&0x10 and s.tgt is not None:
                if s.phase=='cmd':
                    if not v&1 or s.r[3]!=2: s.viol.append(('TCR',s.r[3]))
                    s.c.append(s.r[0])
                elif s.r[3]!={'in':1,'st':3,'mi':7}[s.phase]: s.viol.append(('TCR',s.phase,s.r[3]))
                s.req=0
            if old&0x10 and not v&0x10 and s.tgt is not None: s.step()
            return
        s.r[r]=v
    def step(s):
        s.req=1
        if s.phase=='cmd':
            if len(s.c)<(6 if s.c[0]<0x20 else 12 if 0xA0<=s.c[0]<0xC0 else 10): return
            s.stat,d=s.d[s.tgt].cmd(s.c); s.q=list(d); s.phase='in' if s.q else 'st'
            if not s.q: s.q=[s.stat]
        elif s.phase=='in':
            s.q.pop(0)
            if not s.q: s.phase='st'; s.q=[s.stat]
        elif s.phase=='st': s.phase='mi'; s.q=[0]
        else: s.tgt=None; s.phase=None; s.req=0
class Machine:
    def poweron(s):
        # memory is not empty after switching on
        pat=b'\xff\xff\0\0'*16384
        for b in ((2,3,4,5,6,0xE1) if GS else (1,)): ctypes.memmove(s.ram[b],pat,65536)
        ctypes.memmove(ctypes.addressof(s.ram[0])+0x800,pat,0x3800)
    def __init__(s,disk=None,room=10**7):
        s.L=L=ctypes.CDLL(HERE+LIB)
        # je Rechner eine eigene Kopie der Bibliothek
        import shutil,tempfile; f=tempfile.mktemp('.so'); shutil.copy(HERE+LIB,f); s.L=L=ctypes.CDLL(f); os.unlink(f)
        g=lambda n,t:t.in_dll(L,n)
        s.ram=((ctypes.c_ubyte*65536)*(256 if GS else 2)).in_dll(L,'ram'); s.poweron(); s.srom=(ctypes.c_ubyte*2048).in_dll(L,'slotrom'); s.rom=(ctypes.c_ubyte*65536).in_dll(L,'rom')
        s.sw=(ctypes.c_ubyte*64).in_dll(L,'sw'); s.traps=(ctypes.c_ubyte*65536).in_dll(L,'traps'); s._cyc=g('cyc',ctypes.c_uint64); s.PC=g('PC',ctypes.c_ushort); s.S=g('S',ctypes.c_ubyte); s.P=g('P',ctypes.c_ubyte)
        s.A,s.X,s.Y=(g(n,ctypes.c_ubyte) for n in 'AXY'); s.keyb=g('keyb',ctypes.c_ubyte); s.stop=g('stop_',ctypes.c_int); s.badw=g('badw',ctypes.c_uint64); s.badpc=g('badpc',ctypes.c_uint32 if GS else ctypes.c_ushort)
        L.rd.restype=ctypes.c_ubyte
        CB=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_int,ctypes.c_int); T=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_int)
        s._io=CB(s.io); s._tr=T(s.trap); ctypes.c_void_p.in_dll(L,'io_cb').value=ctypes.cast(s._io,ctypes.c_void_p).value; ctypes.c_void_p.in_dll(L,'trap_cb').value=ctypes.cast(s._tr,ctypes.c_void_p).value
        L.run.argtypes=[ctypes.c_uint64]
        if GS:
            s._gs=CB(s.gsio); ctypes.c_void_p.in_dll(L,'gs_cb').value=ctypes.cast(s._gs,ctypes.c_void_p).value
            s.own=(ctypes.c_ubyte*256).in_dll(L,'owned'); s.wild=g('wild',ctypes.c_uint64); s.r16={n:g(n,ctypes.c_ushort) for n in('rA','rX','rY','rS')}
            s.traps[0]=1; s.mq=[]; s.mph=0; s.handles={}; s.banks=[2,3,4,5,6]; s.tools=[]; s.nomem=False; s.sccnext=0; s.sccafter=2; s.noid=False; s.mdn=0; s.mpos=[100,188]
        s.slots={}; s.fs=disk if disk is not None else {}; s.room=room; s.open={}; s.quit=False; s.mlilog=[]; s.fnjsr=None; s.exc=None; s.keys=[]
        for i in range(2048): s.srom[i]=0xA0 if i>=256 else 0
        for i in range(65536): s.rom[i]=0x60
        for n in ('CD.NET','CD.PANEL','CD.TITLE','CD.COVER','CD.FIND')+(('GS.SPLASH','GS.SCREEN','GS.FRAMES') if GS else ('CD.DATA','CD.SPLASH','CD.SCREEN')): s.fs.setdefault(n,open(B+n,'rb').read())
        s.lcc=0xD39A; s.traps[0xBF00]=1; s.traps[s.lcc]=1; s.lbl={}
        for l in open(B+'cd.lbl'):
            p=l.split(); s.lbl[p[2][1:]]=int(p[1],16)
        d=open(B+'CD.as','rb').read()[58:]
        for i,b in enumerate(d): s.ram[0][0x4000+i]=b
        m=s.ram[0]; m[0xBF98]=0xB3; m[0xBF10]=0; m[0xBF11]=0xFE; m[0xBF26]=0; m[0xBF27]=0xFF; m[0xBF31]=1; m[0xBF32]=0x60; m[0xBF33]=0xBF
        m[0xBF00]=0x4C; m[0xFF00]=0x60; m[0xBF6F]=1; s.sw[9]=1; s.PC.value=0x4000; s.S.value=0xFF; GS and L.put_regs(); s.P.value=0x30
    @property
    def cyc(s): return s._cyc.value
    def card(s,slot,rom,dev): 
        for o,v in rom.items(): s.srom[slot*256+o]=v
        s.slots[slot]=dev
    def smartport(s,pc):
        # Firmware einer SmartPort-Karte: Aufruf JSR $CnXX / Befehl / Liste
        sl=(pc>>8)-0xC0; m=s.ram[0]; ra=s.pops(); c=m[ra]; cl=s.w(ra+1); s.PC.value=ra+3
        d=s.slots.get(sl); f=getattr(d,'sp',None)
        s._cyc.value+=2000
        if f: e,n=f(s,c,cl)
        else:
            e,n=0x21,0; b=s.w(cl+2)
            if c==0 and m[cl+4]==0 and m[cl+1]==0: m[b]=1; e,n=0,8
            elif c==0 and m[cl+4]==3 and m[cl+1]==1: m[b+21]=7; e,n=0,25
        s.X.value=n&255; s.Y.value=n>>8; s.A.value=e; s.P.value=(s.P.value&~3)|(1 if e else 2); return 2
    @property
    def mem(s): return s.ram[0]
    # ---- Apple IIgs ----
    def tool(s):
        '''Tool Locator $E10000: MMStartUp, GetNewID, NewHandle, DisposeHandle'''
        L=s.L; m=s.ram[0]; S=s.r16['rS'].value; f=s.r16['rX'].value; s.tools.append(f); e=0; E_=ctypes.c_ubyte.in_dll(L,'E').value; assert not E_ and not s.P.value&0x30,'Werkzeug nicht im 16-Bit-Betrieb'
        w=lambda o:m[S+o]|m[S+o+1]<<8
        def pw(o,v): m[S+o]=v&255; m[S+o+1]=v>>8&255
        ret=[m[S+1+i] for i in range(3)]; n=0
        if f==0x0202: e=0x207 if s.noid else 0; pw(4,0x1001)
        elif f==0x2003: n=2; assert w(4)==0x1000; pw(6,0x1002)
        elif f==0x0902:
            n=12; sz=w(12)|w(14)<<16; assert sz==0x10000 and w(8)==0xC01C and w(10) in(0x1001,0x1002),[hex(w(i)) for i in range(4,20,2)]
            if s.nomem and len(s.handles)>=s.nomem-1 or not s.banks: e=0x201; pw(16,0); pw(18,0)
            else:
                b=s.banks.pop(0); h=0x1000+b*16; s.handles[h]=b; s.own[b]=1; s.ram[0xE1][h]=0; s.ram[0xE1][h+1]=0; s.ram[0xE1][h+2]=b; s.ram[0xE1][h+3]=0; pw(16,h); pw(18,0xE1)
        elif f==0x1002: n=4; h=w(4); assert w(6)==0xE1; s.own[s.handles.pop(h)]=0
        else: raise Exception('Werkzeug %04X'%f)
        for i in range(3): m[S+1+n+i]=ret[i]
        s.r16['rS'].value=S+n; s.r16['rA'].value=e; s.P.value=(s.P.value&~1)|(1 if e else 0)
        S+=n; s.PC.value=((m[S+1]|m[S+2]<<8)+1)&0xFFFF; ctypes.c_ubyte.in_dll(L,'PB').value=m[S+3]; s.r16['rS'].value=S+3; return 2
    def gsio(s,a,v):
        try:
            if a==0xC027: s.gmouse(); return (0x80 if s.mq else 0)|(2 if s.mph else 0)
            if a==0xC024:
                if not s.mq: return 0
                s.mph^=1
                return s.mq[0][0] if s.mph else s.mq.pop(0)[1]
            md=getattr(s,'sccm',None)
            if not md: return 4 if a<0xC03A and v<0 else 0
            r=a-0xC000
            if v>=0: md.io_wr(r,v); return 0
            if r in(0x38,0x39) and s.cyc<s.sccnext: return md.io_rd(r)&~1       # one character per ms (9600)
            if r&2==0:                                       # RTS aus: zwei Zeichen kommen noch nach
                if md.ch[r&1].wr[5]&2: s.sccafter=2
                elif s.sccafter<=0: return md.io_rd(r)&~1
            x=md.io_rd(r)
            if r in(0x3A,0x3B): s.sccafter-=1; s.sccnext=s.cyc+MHZ//2000
            return x
        except Exception as e: s.exc=s.exc or e; import traceback; traceback.print_exc(); s.stop.value=1; return 0
    def gmouse(s):
        # the test bench sets x, y, dn of s.ms: turned into movements of the ADB mouse
        k=getattr(s,'ms',None)
        if not k or s.mq: return
        dx,dy=k['x']-s.mpos[0],k['y']-s.mpos[1]; dn=k['dn']
        if dx or dy or dn!=s.mdn:
            dx=max(-60,min(60,dx)); dy=max(-60,min(60,dy)); s.mpos[0]+=dx; s.mpos[1]+=dy; s.mdn=dn; b=0 if dn else 0x80; s.mq.append(((dx&127)|0x80,(dy&127)|b))
    def shr(s):
        e=s.ram[0xE1]; m=bytes(e[0x2000:0xA000]); pal=[[((w>>8&15)*17,(w>>4&15)*17,(w&15)*17) for w in (m[0x7E00+p*32+2*k]|m[0x7E01+p*32+2*k]<<8 for k in range(16))] for p in range(16)]
        im=Image.new('RGB',(640,400)); d=[]
        for y in range(200):
            c=m[0x7D00+y]; P=pal[c&15]; l=[]
            for b in m[y*160:y*160+160]:
                if c&128: l+=[P[8+(b>>6)],P[12+(b>>4&3)],P[b>>2&3],P[4+(b&3)]]
                else: l+=[P[b>>4]]*2+[P[b&15]]*2
            d+=l+l
        im.putdata(d); return im
    def nibs(s,x0,y0,x1,y1): e=s.ram[0xE1]; return [[e[0x2000+y*160+x//2]>>(0 if x&1 else 4)&15 for x in range(x0,x1)] for y in range(y0,y1)]
    def mouse(s,slot):
        if GS: s.ms=dict(x=100,y=188,dn=0); return
        '''AppleMouse-Karte: Einspruenge $Cn12..$Cn19 -> $Cn80..$Cn87'''
        for o,v in {5:0x38,7:0x18,0xB:1,0xC:0x20,0xFB:0xD6}.items(): s.srom[slot*256+o]=v
        for i in range(8): s.srom[slot*256+0x12+i]=0x80+i; s.traps[0xC080+slot*256+i]=1
        s.ms=dict(slot=slot,x=0,y=0,mode=0,cl=[0,1023,0,1023],dn=0,was=0,log=[])
    def mousefw(s,pc):
        k=s.ms; n=k['slot']; f=(pc&15)+0x12; r=s.ram[0]; h=lambda b:r[b+n]; k['log'].append(f)
        assert s.X.value==0xC0|n and s.Y.value==n<<4 and s.P.value&4 and not s.sw[4],'Maus: Register/ROM'
        assert not s.sw[7],'Maus: PAGE2 an'
        if f==0x19: k.update(x=0,y=0,mode=0)
        elif f==0x12: k['mode']=s.A.value
        elif f==0x17:
            a=s.A.value; k['cl'][2*a]=r[0x478]|r[0x578]<<8; k['cl'][2*a+1]=r[0x4F8]|r[0x5F8]<<8
        elif f==0x16: k['x']=h(0x478)|h(0x578)<<8; k['y']=h(0x4F8)|h(0x5F8)<<8
        elif f==0x14:
            assert k['mode']==1
            c=k['cl']; k['x']=min(max(k['x'],c[0]),c[1]); k['y']=min(max(k['y'],c[2]),c[3])
            r[0x478+n]=k['x']&255; r[0x578+n]=k['x']>>8; r[0x4F8+n]=k['y']&255; r[0x5F8+n]=k['y']>>8
            r[0x778+n]=(0x80 if k['dn'] else 0)|(0x40 if k['was'] else 0); k['was']=k['dn']
        s._cyc.value+=600; s.P.value&=~1; return 1
    def click(s,x,y):
        s.ms.update(x=x if GS else x//2,y=y); s.run(.15 if not GS else .4); s.ms['dn']=1; s.run(.1); s.ms['dn']=0; s.run(.15)
    def joy(s,x=None,y=None,b=None):
        J=(ctypes.c_int*2).in_dll(s.L,'joy'); Bt=(ctypes.c_int*2).in_dll(s.L,'btn')
        if x is not None: J[0]=x
        if y is not None: J[1]=y
        Bt[0]=b==0; Bt[1]=b==1
    def scsi(s,slot,card):
        s.traps[0xC000+slot*256+0x0D]=1
        s.card(slot,{0:0xA2,1:0x20,2:0,3:0,5:3,7:0,0xFB:0x82,0xFF:0x0A},card)
    def io(s,a,v):
        try:
            sl=(a>>4)-0xC08; r=a&15; d=s.slots.get(sl)
            if d is None: return 0xFF if v<0 else 0
            if v<0: return d.rd(r)
            d.wr(r,v); return 0
        except Exception as e: s.exc=s.exc or e; import traceback; traceback.print_exc(); s.stop.value=1; return 0
    def trap(s,pc):
        try:
            if pc==0xBF00: return s.mli()
            if GS and pc>>16==0xE1: return s.tool()
            if pc==s.lcc:
                if s.sw[4]: return 0
                lc=((ctypes.c_ubyte*4096)*2*2).in_dll(s.L,'lc'); lo,hi,ds=s.w(0x9B),s.w(0x96),s.w(0x94)
                assert s.sw[5] and s.sw[6]
                for i in range(hi-lo): lc[0][1][ds-(hi-lo)+i-0xD000]=s.ram[0][lo+i]
                s.traps[s.lcc]=0; return 1
            if not GS and getattr(s,'ms',None) and pc>>8==0xC0|s.ms['slot']: return s.mousefw(pc)
            if 0xC100<=pc<0xC800: return s.smartport(pc)
            if s.fnjsr: return s.fnjsr(s,pc)
        except Exception as e: s.exc=s.exc or e; import traceback; traceback.print_exc(); return -1
        return -1
    def w(s,a): return s.ram[0][a]|s.ram[0][a+1]<<8
    def pops(s):
        S=s.S.value; r=(s.ram[0][0x100+((S+1)&255)]|s.ram[0][0x100+((S+2)&255)]<<8)+1; s.S.value=(S+2)&255; return r
    def mli(s):
        m=s.ram[0]; assert s.sw[1]==0 and s.sw[2]==0 and s.sw[3]==0,'MLI mit falscher Speicherwahl'
        ra=s.pops(); c=m[ra]; pb=s.w(ra+1); s.PC.value=ra+3; e=0
        nm=lambda: bytes(m[s.w(pb+1)+1+i] for i in range(m[s.w(pb+1)])).decode()
        s._cyc.value+=3000
        if c==0x65: s.quit=True; s.stop.value=1; return 2
        s.mlilog.append((c,nm() if c in(0xC0,0xC1,0xC8) else m[pb+1]))
        if c==0xC8:
            n=nm(); assert s.w(pb+3)==0x0800
            if n not in s.fs or s.fs[n] is None: e=0x46
            elif s.open: e=0x42
            else: s.open[1]=[n,0]; m[pb+5]=1
        elif c==0xCC: s.open.pop(m[pb+1],None)
        elif c in(0xCA,0xCB):
            f=s.open.get(m[pb+1])
            if not f: e=0x43
            else:
                a,n=s.w(pb+2),s.w(pb+4); d=s.fs[f[0]]; s._cyc.value+=n*8
                if c==0xCA:
                    q=d[f[1]:f[1]+n]
                    for i,b in enumerate(q): s.ram[1 if (0x2000<=a+i<0x4000 and s.sw[0] and s.sw[7]) else 0][a+i]=b
                    f[1]+=len(q); k=len(q); e=0x4C if n and not q else 0
                else:
                    if sum(len(x or b'') for x in s.fs.values())+n>s.room: e=0x48; k=0
                    else: s.fs[f[0]]=d[:f[1]]+bytes(m[a+i] for i in range(n)); f[1]+=n; k=n
                m[pb+6]=k&255; m[pb+7]=k>>8
        elif c==0xC0:
            n=nm(); 
            if n in s.fs: e=0x47
            elif '/' in n and n.split('/')[0] not in s.fs: e=0x44
            else: s.fs[n]=None if m[pb+4]==0x0F else b''
        elif c==0xC1: e=0 if s.fs.pop(nm(),None) is not None else 0x46
        else: raise Exception('MLI %02X von %04X'%(c,ra))
        s.A.value=e; s.P.value=(s.P.value&~3)|(1 if e else 2); return 2
    def run(s,sec=None,until=None,key=None):
        """sec Sekunden Rechnerzeit laufen lassen (oder bis until() wahr wird)"""
        if key is not None: s.type(key)
        end=s.cyc+int((sec or 60)*MHZ)
        while s.cyc<end and not s.quit:
            if s.keys and not s.keyb.value&128: s.keyb.value=s.keys.pop(0)|128
            r=s.L.run(min(end,s.cyc+20000))
            if s.exc: raise s.exc
            if r<0 and not s.quit: raise Exception('Halt %d bei %04X'%(r,s.PC.value))
            if until and until(): return True
        return until is None
    def type(s,k): s.keys+=[ord(c) for c in k] if isinstance(k,str) else list(k)
    def sym(s,n): return s.lbl['_'+n]
    def b(s,n,i=0): return s.ram[0][s.sym(n)+i]
    def cstr(s,n,o=0):
        a=s.sym(n)+o; r=b''
        while s.ram[0][a]: r+=bytes([s.ram[0][a]]); a+=1
        return r.decode('latin-1')
    def shot(s,fn,mono=False):
        if GS: return s.shr().save(fn)
        (dhr.mono if mono else dhr.color)(bytes(s.ram[1][0x2000:0x4000]),bytes(s.ram[0][0x2000:0x4000]),fn)
    def text(s,x,y,w):
        """liest eine Textzeile vom Schirm zurueck (doppelt oder einfach breit)"""
        import re
        P=[r for r in dhr.rows(bytes(s.ram[1][0x2000:0x4000]),bytes(s.ram[0][0x2000:0x4000]))][y:y+9]
        F=[s.ram[0][0]]; return P
OK=[0,0]
def check(c,t):
    OK[0 if c else 1]+=1; print(('ok     ' if c else 'FEHLER ')+t); return c
def done(): print('ALLES OK (%d)'%OK[0] if not OK[1] else '%d FEHLER'%OK[1]); sys.exit(1 if OK[1] else 0)
TR=[150,15239+0,33010,52025,70400,92120,110400,131600,150700]; END=183400
