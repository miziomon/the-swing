# banco: monta e salva; poi riapre e applica solo trasforma.  args: 4B w= spp= zoom= suff=
import sys, os, time, math
R="C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/wt/flow"
sys.path.insert(0,R+"/src")
import warnings; warnings.filterwarnings("ignore")
import bpy, bl, bozze, storyboard, stile_flow as sf, lookdev_vestiti
arg=sys.argv[sys.argv.index("--")+1:]
opz=dict(a.split("=",1) for a in arg if "=" in a)
sf.prima()
for n in [a for a in arg if "=" not in a]:
    f=f"{R}/render/flow/banco_{n}.blend"
    nome=sf.TAVOLE[n]; t=bozze.SCENE[nome]; tt=time.time()
    if not os.path.exists(f) or "rifai" in opz:
        sc,cam,ob,te,alt,s,c=bozze.monta(nome,{"w":1600,"spp":8})
        if "libera" in t and "in_piedi" in t: alt["perno"].rotation_euler=[math.radians(g) for g in (t["perno"][0],0,t["perno"][1])]
        if "ricci" in t: sf.vento_nelle_ciocche(*t["ricci"])
        bpy.context.view_layer.update()
        os.makedirs(os.path.dirname(f),exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=f,compress=False)
        print("MONTATO",time.time()-tt,flush=True)
    bpy.ops.wm.open_mainfile(filepath=f)
    sc=bpy.context.scene
    w=int(opz.get("w",960)); sc.render.resolution_x,sc.render.resolution_y=w,round(w*804/1920)
    sf.trasforma(sc,sf.luce_di(nome),int(opz.get("spp",12)))
    if "zoom" in opz: lookdev_vestiti.ingrandisci(sc.camera,opz["zoom"])
    print("PRONTA",time.time()-tt,flush=True)
    storyboard.in_esclusiva(lambda: bl.render(sc,n+opz.get("suff",""),"render/flow"))
