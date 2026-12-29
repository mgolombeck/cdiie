# Extracts all files of a ProDOS disk image: extract.py image folder
import sys,os
d=open(sys.argv[1],'rb').read()
if d[:4]==b'2IMG': d=d[int.from_bytes(d[24:28],'little'):]
B=lambda n:d[n*512:n*512+512]
def fdata(st,key,eof):
    if st==1: o=B(key)
    elif st==2:
        i=B(key);o=b''.join(B(n) if (n:=i[k]|i[256+k]<<8) else bytes(512) for k in range(256))
    elif st==3:
        m=B(key);o=b''
        for j in range(128):
            p=m[j]|m[256+j]<<8
            if j*131072>=eof:break
            i=B(p) if p else bytes(512)
            o+=b''.join(B(n) if (n:=i[k]|i[256+k]<<8) else bytes(512) for k in range(256))
    else:o=b''
    return o[:eof]
def walk(b,path):
    first=True
    while b:
        k=B(b)
        for e in range(13):
            if first: first=False; print('DIR',path,k[5:5+(k[4]&15)]); continue
            x=k[4+e*39:4+e*39+39]; st=x[0]>>4
            if not st: continue
            n=x[1:1+(x[0]&15)].decode(); key=x[17]|x[18]<<8; eof=int.from_bytes(x[21:24],'little'); aux=x[31]|x[32]<<8
            print(f'{path}{n:16} st{st} t${x[16]:02X} aux${aux:04X} eof {eof} blk {x[19]|x[20]<<8}')
            if st==13: walk(key,path+n+'/')
            else:
                os.makedirs(sys.argv[2],exist_ok=True); open(sys.argv[2]+'/'+(path+n).replace('/','_')+f'#{x[16]:02x}{aux:04x}','wb').write(fdata(st,key,eof))
        b=k[2]|k[3]<<8
walk(2,'')
