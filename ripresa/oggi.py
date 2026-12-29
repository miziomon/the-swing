# gli stessi 12 fotogrammi con il look di oggi, per confronto
import sys, math
R="C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/wt/flow"
sys.path.insert(0,R+"/src")
import bpy, bl, bozze, storyboard, tavole, pelle, lookdev_vestiti
storyboard.prepara()
sc,cam,ob,te,alt,s,c=bozze.monta("5D",{"w":960,"spp":96})
for i in range(12):
    bozze.posa(ob,alt,s,c,1+math.cos(2*math.pi*i/tavole.T))
    lookdev_vestiti.riflesso(te,cam); pelle.riempi_viso(te,cam,"ritmo")
    storyboard.in_esclusiva(lambda: bl.render(sc,f"oggi_{i:02d}","render/flow"))
