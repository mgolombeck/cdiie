from a2e import *
import neta
NM=['First Light','Über den Wolken','The Very Long Title That Never Seems To End Really','Café del Mar','Sample Song','Night Drive','Tape Loops','Modem Dreams','Goodnight //e']
def go(kind,hs=False,apple=False,slot=2):
    disk={}; m=Machine(disk); cd=CD(m,TR,END,apple); sc=SCSI(m,{3:cd},hs); m.scsi(5,sc)
    n=neta.make(NM,'Die Ärzte','Le Frisur','6c098b09')
    if kind=='uth': d=neta.Uth(n); m.card(slot,{},d)
    elif kind=='cogs': d=neta.Cog(n); m.card(slot,{},d)
    elif kind=='fuji': d=neta.Fuji(n); m.card(slot,{1:0x20,3:0,5:3,7:0,0xFF:0x0A},d); m.traps[0xC000+slot*256+0x0D]=1
    elif kind=='modem': d=neta.SSC(m,n); m.card(slot,{5:0x38,7:0x18,0xB:1,0xC:0x31},d)
    return m,cd,sc,n,d,disk
if __name__=='__main__':
    for k in sys.argv[1:] or ['uth','cogs','fuji','modem']:
        m,cd,sc,n,d,disk=go(k)
        t=m.run(120,until=lambda:m.b('printed')==1); a=m.cyc/MHZ; m.run(1)
        print(k,'gedruckt',t,'%.1f s'%a,'Karte',m.b('ncard'),'Fehler',m.b('nerr'))
        ti=[m.cstr('titles',i*61) for i in range(9)]
        check(m.cstr('artist')=='Die Ärzte' and m.cstr('album')=='Le Frisur','%s: Interpret, Album'%k)
        check(ti==[x[:60] for x in NM],'%s: Titel'%k) or print(ti)
        check(bool(t),'%s: Bild auf der CD'%k)
        check('CDDB/T6c098b09' in disk and len(disk.get(CF+'6c098b09',b''))==CL,'%s: auf Disk gemerkt'%k)
        check(not sc.viol and not m.badw.value,'%s: Bus und Speicher sauber'%k)
        if k=='modem': check(d.over==0,'modem: kein Zeichen verloren'); print(d.md.log)
        if not t: print(n.q,n.log[-12:],m.cstr('ln') if '_ln' in m.lbl else '')
        m.type(' '); m.run(6); m.shot(HERE_+'/out/%s.png'%k)
    done()
