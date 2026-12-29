"""Prova di stile «disegnato»: monta una tavola come lo storyboard, ne ricava le passate e le ridipinge finitura_pittorica.py.

    GPU_LOCK=C:/.../render/.gpu blender -b --factory-startup -P src/stile_pittorico.py -- [w=1600 spp=48 dove=bozze/prove/pittorico] 1C 4B 5D 6B 7C
    ... -- movimento w=960 [vento=0.3 quanti=12]     12 fotogrammi attorno alla 5D, in render/pittorico/mov_NN.png
    con solo=1 si ferma alle passate, che poi finitura_pittorica.py ridipinge senza Blender

Due render: `colore` (la luce di oggi, senza sfocatura e senza riflessi) e `guida` (un campione, bordi netti, risoluzione doppia), con
classe del materiale, punto a riposo, normale e profondita'. Le pennellate si ancorano al punto a riposo, quindi seguono le superfici.
"""
import math
import os
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bozze
import storyboard

# classe di finitura = la prima voce con una parola contenuta nel nome del materiale; 0 e' il cielo
CLASSI = {
    "cielo": ("nuvola",), "occhio": ("cornea", "sclera", "iride", "pellicola", "menisco", "lacrima", "occhio"), "bocca": ("smalto", "denti", "gengiv", "lingua", "bocca"),
    "ciglia": ("ciglia",), "ricci": ("ricci",), "unghie": ("unghie",), "pelle": ("pelle",), "felpa": ("felpa",), "corda": ("corda", "peluria"),
    "pantaloni": ("twill", "filo"), "scarpe": ("tela", "gomma", "suola", "fettuccia", "righe", "calzin"), "arredi": ("larice arredi", "bianco"), "legno": ("larice",),
    "metallo": ("corallo", "acciaio", "zinco"), "sabbia": ("anticaduta", "sass"), "terreno": ("terreno",), "erba": ("erba", "steli"),
    "foglie": ("foglie",), "tronco": ("corteccia",), "fiori": ("petal", "bottone"), "granelli": ("polline",),
}
PIANTE = [list(CLASSI).index(k) for k in ("erba", "foglie", "fiori")]
NOMI = {"7C": "scena-7-volo"}
LAVORO = "render/pittorico"
_ricci = []                                              # l'ultima chioma costruita: bozze.monta non la restituisce


def classe(nome):
    """Numero della classe di finitura per un materiale: la prima voce di CLASSI con una parola contenuta nel nome."""
    for i, (k, parole) in enumerate(CLASSI.items()):
        if any(p in nome.lower() for p in parole):
            return i
    if "Argilla" not in nome:                            # l'argilla e' il ripiego di corpo.py, coperto dai vestiti
        print("  materiale senza classe:", nome, flush=True)
    return 0


def segna():
    """Scrive su ogni maglia il punto a riposo e su ogni materiale le uscite per la passata di guida."""
    import bpy
    for me in bpy.data.meshes:
        if len(me.vertices) and "ancora" not in me.attributes:
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            me.attributes.new("ancora", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", co)
    d = bpy.data.objects["ricci"].data
    if "ciocca" not in d.attributes:
        d.attributes.new("ciocca", "FLOAT", "CURVE").data.foreach_set("value", (_ricci[-1].di + 1).astype(np.float32))
    vl = bpy.context.view_layer
    for nome in ("ancora", "classe"):
        a = vl.aovs.add()
        a.name, a.type = nome, "COLOR"
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        N, L = m.node_tree.nodes, m.node_tree.links
        for nome in ("ancora", "classe"):
            o = N.new("ShaderNodeOutputAOV")
            o.aov_name = nome
            if nome == "ancora":
                a = N.new("ShaderNodeAttribute")
                a.attribute_name = "ancora"
                if classe(m.name) in PIANTE:             # erba, chiome e fiori sono istanze: con il vento la pennellata segue il suo ciuffo
                    a.attribute_type, a.attribute_name = "INSTANCER", "tinta"
                L.new(a.outputs["Vector"], o.inputs["Color"])
            else:
                c, a = N.new("ShaderNodeCombineColor"), N.new("ShaderNodeAttribute")
                a.attribute_name = "ciocca"
                c.inputs[0].default_value = classe(m.name)
                c.inputs[1].default_value = 1
                L.new(a.outputs["Fac"], c.inputs[2])
                L.new(c.outputs[0], o.inputs["Color"])
        for b in N:                                      # niente riflessi: nel dipinto li mette il pennello
            if b.type == "BSDF_PRINCIPLED" and not any(p in m.name.lower() for p in ("cornea", "pellicola")):
                for k in ("Specular IOR Level", "Coat Weight", "Sheen Weight"):
                    for l in b.inputs[k].links:
                        L.remove(l)
                    b.inputs[k].default_value = 0


def _leggi(file, vuole):
    """EXR a piu' strati -> dizionario di matrici."""
    import OpenImageIO as oiio
    im, nomi, P = oiio.ImageInput.open(file), [], []
    while im.seek_subimage(len(P), 0):                   # Blender scrive una parte per ogni passata
        nomi += im.spec().channelnames
        P.append(np.atleast_3d(im.read_image("float")))
    im.close()
    P = np.concatenate(P, 2)
    fuori = {}
    for chiave, passata in vuole.items():
        i = [k for k, n in enumerate(nomi) if f".{passata}." in n or n.startswith(passata + ".")]
        if not i:
            raise RuntimeError(f"manca {passata}: {nomi}")
        ordine = {c: j for j, c in enumerate("RXVGYBZA")}
        i.sort(key=lambda k: ordine.get(nomi[k][-1], 9))
        fuori[chiave] = P[..., i[:3]] if len(i) > 1 else P[..., i[0]]
    return fuori


def _rendi(file):
    import bpy
    sc = bpy.context.scene
    im = sc.render.image_settings
    im.media_type = "MULTI_LAYER_IMAGE"
    im.file_format, im.color_depth, im.exr_codec = "OPEN_EXR_MULTILAYER", "32", "ZIPS"
    sc.render.filepath = file
    preso = []                                           # il tempo si conta dal lock in poi, non mentre si aspetta la scheda
    storyboard.in_esclusiva(lambda: (preso.append(time.time()), bpy.ops.render.render(write_still=True)))
    return time.time() - preso[0]


def passate(nome, w, spp, scala=2):
    """I due render e i centri delle ciocche: tutto cio' che serve alla finitura in LAVORO/<nome>.npz."""
    import bpy
    sc = bpy.context.scene
    vl, c, r = bpy.context.view_layer, sc.cycles, sc.render
    cam = sc.camera
    cam.data.dof.use_dof = False
    h = round(w * 804 / 1920)
    base = os.path.join(bozze.ROOT, LAVORO, nome).replace("\\", "/")
    os.makedirs(os.path.dirname(base), exist_ok=True)
    vl.use_pass_z = vl.use_pass_normal = vl.use_pass_position = vl.use_pass_diffuse_color = True
    r.resolution_x, r.resolution_y, c.samples, c.use_denoising = w, h, spp, True
    c.pixel_filter_type, c.filter_width = "BLACKMAN_HARRIS", 1.5
    t1 = _rendi(base + "_c.exr")
    r.resolution_x, r.resolution_y, c.samples, c.use_denoising = w * scala, h * scala, 1, False
    c.pixel_filter_type = "BOX"
    c.filter_width = .01
    t2 = _rendi(base + "_g.exr")
    C = _leggi(base + "_c.exr", dict(colore="Combined", tinta="Diffuse Color"))
    G = _leggi(base + "_g.exr", dict(z="Depth", normale="Normal", posto="Position", tinta2="Diffuse Color", ancora="ancora", classe="classe"))
    for x in ("_c.exr", "_g.exr"):
        os.remove(base + x)
    M = np.array(cam.matrix_world.inverted())
    W = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=w, y=h)) @ M
    np.savez(base + ".npz", vista=M, proietta=W, ciocche=ciocche(), occhi=occhi(), classi=list(CLASSI), esposizione=sc.view_settings.exposure,
             vento=bpy.data.node_groups["Semina"].nodes["Vento"].outputs[0].default_value,
             **{k: v.astype(np.float32 if k in ("posto", "z", "ancora") else np.float16) for k, v in {**C, **G}.items()})
    print(f"PASSATE {nome} colore {t1:.1f}s guida {t2:.1f}s", flush=True)
    return base + ".npz"


_vento = [None]


def ciocche():
    """Centro di ogni ciocca nel mondo e mezza larghezza in metri: (n, NG, 4)."""
    import bpy
    import leonardo
    r, ob = _ricci[-1], bpy.data.objects["ricci"]
    H = leonardo._metri(r._ciocche(r.assi)[0]).reshape(len(r.assi), -1, 3)
    if _vento[0]:                                        # lo stesso spostamento di storyboard.vento_nei_ricci, sulla linea di centro
        from natura import fbm
        (forza, verso), u, R = _vento[0], np.linspace(0, 1, H.shape[1])[None], H[:, 0]
        H = H + (forza * u ** 1.4 * (.8 + .9 * fbm(R[:, 0] * 22, R[:, 1] * 22, R[:, 2] * 22, 2, seme=5))[:, None])[..., None] * np.array(verso)
    M = np.array(ob.matrix_world)
    k = np.linalg.norm(M[:3, 0])
    larga = np.repeat((r.g["largo"] * .01 * k)[:, None], H.shape[1], 1)
    return np.concatenate([H @ M[:3, :3].T + M[:3, 3], larga[..., None]], -1)


def occhi():
    """Contorno delle due iridi nel mondo, (2, 24, 3): nei campi larghi l'occhio si ridisegna."""
    import bpy
    fuori, a = [], np.linspace(0, 2 * math.pi, 24, endpoint=False)
    for lato in ("sx", "dx"):
        ob = bpy.data.objects["occhio_" + lato]
        r = max(v.co.length for v in ob.data.vertices)
        i = math.radians(29.2)                           # meta' ampiezza dell'iride, come in leonardo.PAR
        P = np.stack([r * math.sin(i) * np.cos(a), -r * math.cos(i) + 0 * a, r * math.sin(i) * np.sin(a)], -1)
        M = np.array(ob.matrix_world)
        fuori.append(P @ M[:3, :3].T + M[:3, 3])
    return np.array(fuori)


def monta(n, opz):
    """Come storyboard.main dopo prepara(): la scena della tavola, pronta da rendere."""
    import bpy
    import ricci
    vero = ricci.costruisci
    ricci.costruisci = lambda r, *a, **k: (_ricci.append(r), vero(r, *a, **k))[1]
    t = storyboard.TAVOLE.get(n, {})
    M = bozze.monta(NOMI.get(n, n), opz)
    ricci.costruisci = vero
    sc, cam, ob, te, alt, s, c = M
    if "libera" in t and "in_piedi" in t:
        alt["perno"].rotation_euler = [math.radians(g) for g in (t["perno"][0], 0, t["perno"][1])]
    _vento[0] = t.get("ricci")
    if "ricci" in t:
        storyboard.vento_nei_ricci(*t["ricci"])
    segna()
    bpy.context.view_layer.update()
    return M


def finisci(*coppie):
    subprocess.run([f"{bozze.ROOT}/.venv/Scripts/python.exe", f"{bozze.ROOT}/src/finitura_pittorica.py", *coppie], check=True)


def movimento(w, spp, vento, quanti):
    """Dodici fotogrammi della 5D fino al punto piu' avanti, con angolo e fase del film: passate in LAVORO/mov_NN.npz."""
    import bpy
    import lookdev_vestiti
    import natura
    import pelle
    import tavole
    sc, cam, ob, te, alt, s, c = monta("5D", {"w": w, "spp": spp})
    natura.vento(vento)
    chioma = [bpy.data.objects[n] for n in ("ricci", "ricci_corti")]
    coppie, nome = [], "mov_vento" if vento else "mov"
    for i, f in enumerate(range(460 - quanti, 460)):
        t = time.time()
        sc.frame_set(f)
        fase = 1 - math.cos(2 * math.pi * (f - 357) / tavole.T)
        bozze.posa(ob, alt, s, c, fase)
        bpy.context.view_layer.update()
        lookdev_vestiti.riflesso(te, cam)
        pelle.riempi_viso(te, cam, c["luce"], [*chioma, *(o for o in ob.values() if isinstance(o, bpy.types.Object) and o.type in ("MESH", "CURVES"))])
        print(f"f {f} fase {fase:.2f} altalena {math.degrees(alt['perno'].rotation_euler.x):+.1f} previsto {tavole.angolo(f):+.1f}, posa {time.time() - t:.1f}s", flush=True)
        coppie += [passate(f"{nome}_{i:02d}", w, spp), f"{bozze.ROOT}/{LAVORO}/{nome}_{i:02d}.png"]
    return coppie


def filmato(quadri, uscita, giri=6):
    """Andata e ritorno a 24 fps: all'apice l'altalena torna davvero sui suoi passi, quindi il giro e' credibile."""
    lista = os.path.splitext(quadri[0])[0] + "_lista.txt"
    with open(lista, "w") as f:
        f.writelines(f"file '{os.path.basename(q)}'\nduration {1 / 24:.6f}\n" for q in (quadri + quadri[-2:0:-1]) * giri)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", lista, "-r", "24", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", uscita], check=True)


def main(arg):
    opz = dict(a.split("=", 1) for a in arg if "=" in a)
    nomi = [a for a in arg if "=" not in a and a != "--"]
    dove = opz.pop("dove", "bozze/prove/pittorico")
    w, spp = int(opz.get("w", 1600)), int(opz.get("spp", 48))
    storyboard.prepara()
    if "movimento" in nomi:
        coppie = movimento(w, spp, float(opz.get("vento", 0)), int(opz.get("quanti", 12)))
        if "solo" not in opz:
            finisci(*coppie)
            filmato(coppie[1::2], os.path.join(bozze.ROOT, dove, "movimento.mp4"))
        return
    for n in nomi:
        monta(n, {"w": w, "spp": spp})
        f = passate(n, w, spp)
        if "solo" not in opz:
            finisci(f, os.path.join(bozze.ROOT, dove, n + ".jpg"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
