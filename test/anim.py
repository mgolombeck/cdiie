from tnet import *
fr=[]
def cap(m,n):
    for i in range(n): m.run(5/60*1.0); m.shot(HERE_+'/out/f.png'); fr.append(Image.open(HERE_+'/out/f.png').resize((560,384),Image.NEAREST).convert('P',palette=Image.ADAPTIVE,colors=16))
m=Machine({}); cd=CD(m,TR,END); m.scsi(5,SCSI(m,{3:cd})); n=neta.make(['First Light','Night Drive','Tape Loops']*3,'SAMPLE ARTIST','SAMPLE ALBUM','6c098b09'); d=neta.Uth(n); m.card(3,{},d)
m.run(9,until=lambda:m.b('disc')==1); m.run(30,until=lambda:m.b('have')==1); m.type(' ')
n0=len(fr)
# zuerst Daniels CD (Bild auf der CD aus), dann mit Bild
m.run(60,until=lambda:m.b('printed')==1); m.run(2)
m.type('a'); m.run(20,until=lambda:m.b('printed')==0); m.run(3); cap(m,30); m.shot(HERE_+'/out/e1.png'); m.shot(HERE_+'/out/e1m.png',True)
m.type('a'); m.run(1); 
for i in range(60):
    cap(m,1)
    if m.b('printed'): break
cap(m,30); m.shot(HERE_+'/out/e2.png')
fr[0].save(HERE_+'/out/preview.gif',save_all=True,append_images=fr[1:],duration=85,loop=0); print(len(fr),m.b('st'))
