def pack(d):
    '''run lengths: 0-127 = that many + 1 bytes follow, 130-255 = the next byte, n - 127 times'''
    o=bytearray(); lit=bytearray(); i=0
    def flush():
        while lit: k=lit[:128]; o.append(len(k)-1); o.extend(k); del lit[:128]
    while i<len(d):
        n=1
        while i+n<len(d) and n<128 and d[i+n]==d[i]: n+=1
        if n>2: flush(); o.extend((127+n,d[i])); i+=n
        else: lit.extend(d[i:i+n]); i+=n
    flush(); return bytes(o)
def unpack(p):
    o=bytearray(); i=0
    while i<len(p):
        c=p[i]; i+=1
        if c<128: o+=p[i:i+c+1]; i+=c+1
        else: o+=bytes([p[i]])*(c-127); i+=1
    return bytes(o)
