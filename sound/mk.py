# test tone: one CD sector, left 450 Hz, right 525 Hz (both fit exactly), high bytes only
import math
v=[]
for i in range(588): v+=[round(70*math.sin(2*math.pi*i*6/588)),round(70*math.sin(2*math.pi*i*7/588))]
open('../build/cdsound/tone.s','w').write('.export _tone\n.rodata\n_tone:\n'+''.join('.byte '+','.join(str(x&255) for x in v[k:k+16])+'\n' for k in range(0,1176,16)))
