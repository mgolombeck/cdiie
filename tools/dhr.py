import sys
from PIL import Image
# bit 0 = left dot. Apple IIe Technical Note 3: magenta 08 11 22 44, dark blue 11 22 44 08 ...
PAL=[(0,0,0),(0,0,153),(0,119,34),(34,34,255),(136,85,0),(170,170,170),(17,221,0),(68,255,153),(221,0,51),(221,34,221),(85,85,85),(102,170,255),(255,102,0),(255,153,136),(255,255,0),(255,255,255)]
def rows(aux,main):
    for y in range(192):
        o=(y&7)*1024+((y>>3)&7)*128+(y>>6)*40
        b=[]
        for x in range(40):
            for by in (aux[o+x],main[o+x]):
                b+=[(by>>k)&1 for k in range(7)]
        yield b
def mono(aux,main,fn):
    im=Image.new('L',(560,192)); im.putdata([v*255 for r in rows(aux,main) for v in r]); im.resize((1120,768),0).save(fn)
def color(aux,main,fn):
    im=Image.new('RGB',(140,192)); im.putdata([PAL[r[i]|r[i+1]<<1|r[i+2]<<2|r[i+3]<<3] for r in rows(aux,main) for i in range(0,560,4)]); im.resize((1120,768),0).save(fn)
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read()+bytes(16)
    a,m=d[:8192],d[8192:16384]
    mono(a,m,'mono.png'); color(a,m,'color.png')
