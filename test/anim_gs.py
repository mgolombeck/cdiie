import os; os.environ['GS']='1'
from tnet import *
from PIL import Image
fr=[]
def cap(m,n):
    for i in range(n): m.run(4/60); fr.append(m.shr().convert('P',palette=Image.ADAPTIVE,colors=48))
m=Machine({}); cd=CD(m,TR,END); m.scsi(7,SCSI(m,{3:cd},True)); n=neta.make(['First Light','Night Drive','Tape Loops']*3,'SAMPLE ARTIST','SAMPLE ALBUM','6c098b09'); m.card(3,{},neta.Uth(n))
m.run(30,until=lambda:m.b('have')==1); m.type(' '); m.run(60,until=lambda:m.b('printed')==1); m.run(2); m.type('a'); m.run(3); cap(m,32); m.type('a'); m.run(12,until=lambda:m.b('printed')==1); m.run(4); cap(m,48)
fr[0].save(HERE_+'/../docs/preview_gs.gif',save_all=True,append_images=fr[1:],duration=70,loop=0); m.shr().save(HERE_+'/out/gs_preview.png')
