import sys
from PIL import Image, ImageDraw
out,col,l,*n=sys.argv[1:]; col,l=int(col),int(l)
im=Image.new("RGB",(col*l,-(-len(n)//col)*l))
for i,x in enumerate(n):
    q=Image.open(f"render/sorriso/{x}.png").convert("RGB"); q.thumbnail((l,l),Image.LANCZOS); im.paste(q,(i%col*l,i//col*l)); ImageDraw.Draw(im).text((i%col*l+8,i//col*l+8),x,"black")
im.save(f"render/sorriso/{out}.jpg",quality=92)
