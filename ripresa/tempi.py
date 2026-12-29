# secondi a 1920x804: primo (compila gli shader e carica), poi con una posa diversa ogni volta, come in una sequenza
import sys, math, time
R="C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/wt/flow"
sys.path.insert(0,R+"/src")
import bpy, bl, bozze, storyboard, tavole, stile_flow as sf, subprocess
sf.prima()
sc,cam,ob,te,alt,s,c=sf.monta("5D",{"w":1920,"spp":32})
def giro():
    for spp in (32,64):
        sc.eevee.taa_render_samples=spp
        for i in range(4):
            t=time.time(); bozze.posa(ob,alt,s,c,1+math.cos(2*math.pi*i/tavole.T)); bpy.context.view_layer.update(); p=time.time()-t
            t=time.time(); bpy.ops.render.render(); r=time.time()-t
            v=subprocess.run(["nvidia-smi","--query-gpu=memory.used,power.draw,utilization.gpu","--format=csv,noheader"],capture_output=True,text=True).stdout.strip()
            print(f"TEMPO spp {spp} giro {i}: posa {p:.1f}s render {r:.1f}s  {v}",flush=True)
storyboard.in_esclusiva(giro)
