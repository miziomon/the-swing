"""Blender che resta aperto per provare le forme: rilegge sorriso.py/espressioni.py ed esegue render/cmd.txt."""
import importlib, os, sys, time, traceback
import numpy as np
sys.path.insert(0, "src")
sys.path.insert(0, os.path.abspath("src"))
import bpy, bl, espressioni, leonardo, lookdev_camere, lookdev_vestiti, storyboard, sorriso, pelle, prove_sorriso
capelli = "capelli" in sys.argv
sc, ob, te, alt, inquadra = lookdev_vestiti.in_studio(32, 1.0, peluria=False, capelli=capelli)
sc.render.use_persistent_data = False
print("PRONTO", flush=True)
CMD = "render/cmd_c.txt" if capelli else "render/cmd.txt"
while True:
    if not os.path.exists(CMD):
        time.sleep(.5); continue
    arg = open(CMD).read().split(); os.remove(CMD)
    if arg == ["esci"]: break
    try:
        importlib.reload(espressioni); importlib.reload(sorriso); importlib.reload(prove_sorriso)
        if os.path.exists("render/esp.py"): exec(open("render/esp.py").read(), vars(espressioni))
        t = te["testa_dati"]
        K = sorriso.chiavi_pronte(t)
        sk = te["testa"].data.shape_keys.key_blocks
        for n, D in K.items():
            if n not in sk:
                sk_ = te["testa"].shape_key_add(name=n); sk_.slider_min, sk_.slider_max = -1.5, 1.5
            sk[n].data.foreach_set("co", leonardo._metri(t.V + D).astype(np.float32).ravel())
        for nome, V, F, ombra, S in sorriso.pezzi(t):
            v = te[nome]; mat, M = v.data.materials[0], v.matrix_world.copy(); pi = v.matrix_parent_inverse.copy()
            o = te[nome] = bl.mesh(nome, leonardo._metri(V), F, mat)
            o.parent, o.matrix_parent_inverse, o.matrix_basis = v.parent, pi, v.matrix_basis.copy()
            for c in v.users_collection:
                if c.name != o.users_collection[0].name and o.name not in c.objects: c.objects.link(o)
            for c in bpy.data.collections:
                if v.name in c.objects and o.name not in c.objects: c.objects.link(o)
            o.data.attributes.new("ombra", "FLOAT", "POINT").data.foreach_set("value", ombra.astype(np.float32))
            o.shape_key_add(name="Base")
            for ch, G in S.items():
                k = o.shape_key_add(name=ch); k.slider_max = 1.5
                k.data.foreach_set("co", leonardo._metri(G).astype(np.float32).ravel())
                espressioni._pilota(k, 0, te["testa"].data.shape_keys, ch)
            bpy.data.objects.remove(v)
        opz = dict(a.split("=", 1) for a in arg if "=" in a)
        m = te["denti_sopra"].data.materials[0]; next(x for n in m.node_tree.nodes if n.type=="MIX" for x in n.inputs if x.type=="RGBA").default_value = bl.rgb("#f4dbb0")
        sc.cycles.samples = int(opz.get("spp", 32))
        prove_sorriso.gira_studio(sc, ob, te, inquadra, [a for a in arg if "=" not in a], opz)
        print("FATTO", flush=True)
    except Exception:
        traceback.print_exc(); print("FATTO con errore", flush=True)
