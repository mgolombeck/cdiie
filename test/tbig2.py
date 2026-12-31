# Grosse Huelle (Taste C) mehrmals: jedes Mal kommt das feine Bild aus dem Netz
import os,sys
from tnet import *
K=sys.argv[1] if len(sys.argv)>1 else 'cogs'
m,cd,sc,n,d,disk=go(K)
m.run(120,until=lambda:m.b('printed')==1); m.run(1.5)
from a2e import GR
def big(): return [q for q in n.q if GR in q and ('&cy=' not in q or '&cy=000&' in q)]   # (IIgs with CoGS: four strips)
m.type('c'); m.run(40); check(m.b('scr')==2 and len(big())==1,'erster Aufruf: feines Bild geholt (%d)'%len(big()))
m.type(' '); m.run(3); check(m.b('scr')==0,'zu')
m.type('c'); m.run(40); check(m.b('scr')==2 and len(big())==2,'zweiter Aufruf: wieder geholt (%d)'%len(big()))
m.type(' '); m.run(3)
for T in (1.5,5,9,14):
    m.type('c'); m.run(T); m.type([27]); m.run(5)
    if m.b('scr'): m.type(' '); m.run(3)      # (the picture was complete already: Esc ended the wait for a key)
    k=len(big()); check(m.b('scr')==0,'Esc nach %.1f s: zu'%T)
    m.type('c'); m.run(40); check(m.b('scr')==2 and len(big())==k+1,'danach kommt das feine Bild wieder (%d -> %d, nerr %d)'%(k,len(big()),m.b('nerr')))
    m.type(' '); m.run(3)
done()
