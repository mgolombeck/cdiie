from tnet import *
def t80(m):
    L=[]
    for l in range(24):
        b=0x400+(l&7)*128+(l>>3)*40; r=''
        for c in range(80):
            v=m.ram[1-(c&1)][b+c//2]; r+=chr((v&127) if v&127>=32 else (v&127)+64)
        L.append(r.rstrip())
    return L
if __name__=='__main__':
    m,cd,sc,n,d,disk=go('cogs')
    m.run(60,until=lambda:m.b('printed')==1); m.run(3)
    m.type([21,13]); m.run(1); m.type('n'); m.run(3)      # Pause-Knopf, dann naechster
    print(m.b('st'),m.b('trk')); m.type('n'); m.run(3); m.shot(HERE_+'/out/p1.png'); m.run(4); m.shot(HERE_+'/out/p2.png')
    m.type('t'); m.run(3); print('\n'.join(t80(m))); print(m.sw[9])
    m.type([10,10,ord('p'),ord('p')]); m.run(2); print('\n'.join(t80(m)[2:12]))
    m.type([27]); m.run(3); m.type('o'); m.run(3); m.type('t'); m.run(4); print('\n'.join(t80(m)))
    m.type([27]); m.run(3); m.type('?'); m.run(2); print('\n'.join(t80(m)))
    m.type(' '); m.run(2); m.type('zx'); m.run(3); m.shot(HERE_+'/out/p3.png'); print(m.b('prog'),m.b('pn'),m.b('on'),m.b('st'))
    m.type('c'); m.run(40,until=lambda:len(n.q)>5 and not m.keyb.value); m.run(25); m.shot(HERE_+'/out/p4.png'); print(n.q[-1]); print('C-Stapel',hex(m.w(0x80)))
