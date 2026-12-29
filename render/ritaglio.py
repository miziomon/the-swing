import sys
from PIL import Image
x,y,w,h=map(int,sys.argv[1].split(",")); n=sys.argv[2:]
k=840/h; o=Image.new("RGB",(int(w*k)*len(n),840))
for i,a in enumerate(n): o.paste(Image.open(f"render/sorriso/{a}.png").convert("RGB").crop((x,y,x+w,y+h)).resize((int(w*k),840),3),(int(w*k)*i,0))
o.save("render/sorriso/c.jpg")
