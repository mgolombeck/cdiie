# Startet von der fertigen Disk: Lader -> Programm; Dateien kommen aus dem Disk-Abbild
from tnet import *
import glob
def fromdisk(img):
    d=open(img,'rb').read(); B=lambda n:d[n*512:n*512+512]; fs={}; b=2; first=1
    while b:
        k=B(b)
        for e in range(13):
            if first: first=0; continue
            x=k[4+e*39:43+e*39]; st=x[0]>>4
            if not st: continue
            n=x[1:1+(x[0]&15)].decode(); key=x[17]|x[18]<<8; eof=int.from_bytes(x[21:24],'little')
            if st==13: fs[n]=None
            elif st==1: fs[n]=B(key)[:eof]
            else: i=B(key); fs[n]=b''.join(B(i[j]|i[256+j]<<8) for j in range((eof+511)//512))[:eof]
        b=k[2]|k[3]<<8
    return fs
for img in sys.argv[1:]:
    fs=fromdisk(img); m=Machine(fs); cd=CD(m,TR,END); m.scsi(5,SCSI(m,{3:cd})); n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09'); m.card(3,{},neta.Uth(n))
    r=m.ram[0]
    for i in range(0x4000,0xBF00): r[i]=0xEE
    for i,b in enumerate(fs['CD.SYSTEM']): r[0x2000+i]=b
    nm=b'/CDIIE/CD.SYSTEM'; r[0x280]=len(nm)
    for i,b in enumerate(nm): r[0x281+i]=b
    m.PC.value=0x2000; m.sw[4]=0; old=m.mli; pre=[]
    def mli():
        ra=(r[0x100+((m.S.value+1)&255)]|r[0x100+((m.S.value+2)&255)]<<8)+1; c=r[ra]; pb=m.w(ra+1)
        if c in(0xC4,0xC7,0xD1,0xC8,0xCA,0xCC) and m.PC.value==0xBF00:
            g=lambda:bytes(r[m.w(pb+1)+1+i] for i in range(r[m.w(pb+1)])).decode()
            if c==0xC4:
                pre.append(('info',g())); f=g().split('/')[-1]; e=0 if f in fs else 0x46
                if not e: r[pb+4]=6; r[pb+5]=0; r[pb+6]=0x40
            elif c==0xC7: a=m.w(pb+1); r[a]=0; e=0; pre.append('prefix')
            elif c==0xD1: a=m.w(pb+2); r[a]=len(fs['CD'])&255 if 0 else 0; r[pb+2],r[pb+3],r[pb+4]=(len(m.fs[m.open[1][0]])&255,len(m.fs[m.open[1][0]])>>8,0); e=0
            elif c==0xC8 and '/' in g() and not g().startswith('CDDB'):
                pre.append(('open',g())); m.open[1]=[g().split('/')[-1],0]; r[pb+5]=1; e=0
            else: return old()
            m.pops(); m.PC.value=ra+3; m.A.value=e; m.P.value=(m.P.value&~3)|(1 if e else 2); return 2
        return old()
    m.mli=mli
    m.run(4); t=m.run(80,until=lambda:m.b('printed')==1); print(pre[:6])
    check(bool(t) and m.cstr('titles',4*61)=='Sample Song',img.split('/')[-1]+': Lader, Programm, Titel und Bild (Uthernet II in Steckplatz 3), %.0f s'%(m.cyc/MHZ))
    m.type(' '); m.run(7); m.shot(HERE_+'/out/final.png'); m.shot(HERE_+'/out/finalm.png',True)
done()
