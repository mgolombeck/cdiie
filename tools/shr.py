import os,sys; R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'
import glob
from PIL import Image
s=open(glob.glob(R+'build/art/MAINSHR*')[0],'rb').read(); o=bytearray(); i=0
while i<len(s) and len(o)<32768:
    f=s[i]; i+=1; n=(f&63)+1; k=f>>6
    if k==0: o+=s[i:i+n]; i+=n
    elif k==1: o+=bytes([s[i]])*n; i+=1
    elif k==2: o+=s[i:i+4]*n; i+=4
    else: o+=bytes([s[i]])*(4*n); i+=1
print(len(o),i,len(s))
o+=bytes(32768-len(o))
pal=lambda p:[((w>>8&15)*17,(w>>4&15)*17,(w&15)*17) for w in (o[0x7E00+p*32+2*k]|o[0x7E01+p*32+2*k]<<8 for k in range(16))]
scb=o[0x7D00:0x7DC8]; print(set(scb)); print(pal(0))
im=Image.new('RGB',(320 if not scb[0]&128 else 640,200))
for y in range(200):
    P=pal(scb[y]&15)
    for x in range(160):
        b=o[y*160+x]
        if scb[y]&128:
            for k in range(4): im.putpixel((x*4+k,y),P[[8,12,0,4][k]+(b>>(6-2*k)&3)])
        else: im.putpixel((2*x,y),P[b>>4]); im.putpixel((2*x+1,y),P[b&15])
im.save(R+'build/art/shr.png'); pass
