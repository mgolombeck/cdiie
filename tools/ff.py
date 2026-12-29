import os,sys; R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'
import glob
from PIL import Image
d=open(glob.glob(R+'build/art/FASTFONT*')[0],'rb').read()
W=[d[0x12+c] for c in range(256)]
def g(c,rows=12):
    o=[]
    for r in range(rows):
        b=d[0x312+r*768+c*3:0x312+r*768+c*3+3]
        o.append([0 if (b[x//4]>>(6-2*(x%4)))&3 else 1 for x in range(12)])
    return o
if __name__=='__main__':
    im=Image.new('L',(16*14,16*14),70)
    for c in range(256):
        for y,r in enumerate(g(c)):
            for x,v in enumerate(r): im.putpixel((c%16*14+x,c//16*14+y),255*v)
    im.resize((im.width*4,im.height*4),0).save(R+'build/art/ff.png')
