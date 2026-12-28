"""Corpo in argilla: stessa luce da studio della testa, viste e misure.

.venv/Scripts/python.exe src/corpo.py                       prima di tutto: calcola corpo, pose e scarpe senza tenere la GPU
.venv/Scripts/python.exe src/leonardo.py                    lo stesso per la testa, che si vede nelle figure intere
bash src/gpu.sh src/lookdev_corpo.py                        bozze di tutte le viste
bash src/gpu.sh src/lookdev_corpo.py presa scala=.5 spp=24  solo alcuni gruppi (nomi in GRUPPI)
    altra opzione: senza_testa
blender -b --factory-startup -P src/lookdev_corpo.py -- misure      solo le misure: niente render, quindi niente GPU da prenotare
bash src/gpu.sh src/lookdev_corpo.py finale                 piena risoluzione, con le misure
.venv/Scripts/python.exe src/lookdev_corpo.py               compone le consegne in render/corpo/
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARTELLA = f"{ROOT}/render/corpo"
# gruppo: posa, dimensioni in pixel, {vista: (azimut, elevazione, punto mirato in metri, altezza inquadrata in metri)}
# il punto puo' essere il nome di un osso: ci si centra li', nella posa
FIGURA, ALTO = (0, 0, .595), 1.30      # la testa ingrandita con i ricci arriva a 1,185
GRUPPI = {
    "foglio": ("riposo", (800, 1240), {"fronte": (0, 2, FIGURA, ALTO), "trequarti": (-38, 3, FIGURA, ALTO), "profilo": (-90, 1, FIGURA, ALTO), "retro": (180, 3, FIGURA, ALTO)}),
    "mano": ("riposo", (1000, 1100), {"dorso": (69, 12, "medio_1.L", .175), "palmo": (-111, -4, "medio_1.L", .175)}),
    "presa": ("seduto", (1000, 1100), {"fuori": (62, 8, "medio_1.L", .165), "dentro": (-38, 6, "medio_1.L", .165)}),
    "seduto": ("seduto", (1100, 1300), {"trequarti": (-35, 6, (0, -.03, .70), 1.25), "lato": (-90, 2, (0, -.06, .70), 1.25)}),
    "spinta": ("spinta", (1100, 1300), {"trequarti": (-35, 6, (0, 0, .68), 1.25), "lato": (-90, 2, (0, -.02, .68), 1.30)}),
    "raccolte": ("raccolte", (1100, 1300), {"trequarti": (-35, 6, (0, -.03, .70), 1.25), "lato": (-90, 2, (0, -.10, .70), 1.25)}),
    "scarpa": ("riposo", (1000, 760), {"trequarti": (-38, 16, (.078, -.035, .07), .20), "fianco": (76, 6, (.078, -.035, .07), .20),
                                       "alto": (14, 44, (.078, -.035, .06), .23), "tacco": (150, 12, (.078, -.035, .07), .20)}),
}


def incolla(nomi, file, colonne):
    from PIL import Image
    ims = [Image.open(f"{CARTELLA}/viste/{n}.png").convert("RGB") for n in nomi]
    w, h = ims[0].size
    out = Image.new("RGB", (w * colonne, h * -(-len(ims) // colonne)))
    for i, im in enumerate(ims):
        out.paste(im, (i % colonne * w, i // colonne * h))
    out.save(f"{CARTELLA}/{file}", **({"quality": 93} if file.endswith("jpg") else {}))


# concept/leonardo-B-viste.png ridotto a 1500 px: mezzeria di ogni figura fra i due piedi, terra e mento
CONCEPT = dict(largo=1500, terra=787, mento=281, fronte=272, trequarti=632, profilo=934, retro=1274)


def confronto():
    """Concept sopra, modello sotto: stessa scala, presa fra terra e mento."""
    from PIL import Image
    w, h, passo = 640, 1000, 1000 / ALTO                 # pixel a metro, come nel foglio
    im = Image.new("RGB", (w * 4, h * 2))
    c = Image.open(f"{ROOT}/concept/leonardo-B-viste.png").convert("RGB")
    c = Image.fromarray(np.pad(np.asarray(c), ((0, 0), (0, 200), (0, 0)), "edge"))      # l'ultimo riquadro esce dal foglio
    k = (c.width - 200) / CONCEPT["largo"]
    s = .815 * passo / ((CONCEPT["terra"] - CONCEPT["mento"]) * k)        # da pixel del concept a pixel qui
    terra = h / 2 + FIGURA[2] * passo
    # riquadri stretti: nel concept le figure sono vicine e in quelli larghi entrerebbe la mano di quella accanto
    for i, n in enumerate(GRUPPI["foglio"][2]):
        x, y = CONCEPT[n] * k - w / 2 / s, CONCEPT["terra"] * k - terra / s
        im.paste(c.transform((w, h), Image.AFFINE, (1 / s, 0, x, 0, 1 / s, y), Image.BICUBIC), (i * w, 0))
        q = Image.open(f"{CARTELLA}/viste/foglio_{n}.png").convert("RGB")
        q = q.resize((round(q.width * h / q.height), h), Image.LANCZOS)
        im.paste(q.crop(((q.width - w) // 2, 0, (q.width + w) // 2, h)), (i * w, h))
    im.save(f"{CARTELLA}/confronto.jpg", quality=93)


def componi():
    for g, (_, _, viste) in GRUPPI.items():
        nomi = [f"{g}_{v}" for v in viste]
        if all(os.path.exists(f"{CARTELLA}/viste/{n}.png") for n in nomi):
            incolla(nomi, "foglio.jpg" if g == "foglio" else g + ".png", 4 if g == "foglio" else 2)
            if g == "foglio":
                confronto()


def studio(sc):
    """Le quattro luci della testa su un perno che gira con la camera e si scala con cio' che si guarda."""
    import bpy
    from bl import luce, principled
    giro = bpy.data.objects.new("Giro", None)
    sc.collection.objects.link(giro)
    luci = []
    for pos, e, col, m in (((-0.55, -0.92, 0.55), 12.5, "#fff1e2", 0.36), ((0.95, -0.7, 0.1), 2.4, "#eef1ff", 0.9),
                           ((0.55, 0.85, 0.65), 13, "#ffe9d2", 0.4), ((-0.7, 0.9, 0.3), 6, "#ffffff", 0.5)):
        l = luce(sc, "AREA", pos, (0, 0, 0), e, col, m)
        l.parent, l.data.shape = giro, "DISK"
        luci.append((l.data, e))
    me = bpy.data.meshes.new("Fondo")
    me.from_pydata([(-6, 2.2, -4), (6, 2.2, -4), (6, 2.2, 4), (-6, 2.2, 4)], [], [(0, 1, 2, 3)])
    fondo = bpy.data.objects.new("Fondo", me)
    sc.collection.objects.link(fondo)
    fondo.parent = giro
    me.materials.append(principled("Fondo", "#d8cfc8", Roughness=1.0))

    def punta(centro, azimut, scala):
        giro.location, giro.rotation_euler, giro.scale = centro, (0, 0, azimut), (scala,) * 3
        for l, e in luci:                 # l'area si scala con il perno: per la stessa luce serve l'energia al quadrato
            l.energy = e * scala ** 2
    return punta


def main(arg):
    import bpy
    from mathutils import Vector
    import altalena
    import corpo
    from bl import camera, imposta_render, mondo, render, reset

    opz = dict(a.split("=") for a in arg if "=" in a)
    finale = "finale" in arg
    scala = float(opz.get("scala", 1 if finale else .5))
    sc = reset()
    imposta_render(sc, int(opz.get("spp", 128 if finale else 32)), blur=False)
    sc.view_settings.exposure = 0.35
    mondo(sc, "#cfc8c2", 0.45)
    alt = altalena.costruisci()
    ob = corpo.costruisci(testa="senza_testa" not in arg)
    if "misure" in arg or finale:
        altalena.verifica(alt)
        corpo.verifica(ob, alt)
    if "misure" in arg:
        return
    punta = studio(sc)
    pezzi_alt = [o for v in alt.values() for o in (v if isinstance(v, list) else [v])]
    # per il palmo a riposo il busto e' in mezzo: si guarda il solo braccio
    solo = []
    for x in (ob["corpo"], ob["unghie"]):
        nomi = {g.index for g in x.vertex_groups if g.name.endswith(".L") and g.name[:-2].split("_")[0] in ("avambraccio", "torsione", "mano", *corpo.NOMI_DITA)}
        x.vertex_groups.new(name="_vista").add([v.index for v in x.data.vertices if any(g.group in nomi and g.weight > .02 for g in v.groups)], 1, "ADD")
        m = x.modifiers.new("Solo braccio", "MASK")
        m.vertex_group, m.show_render, m.show_viewport = "_vista", False, False
        solo.append(m)
    altri = [x for x in bpy.data.objects if x.type in ("MESH", "CURVES") and x not in pezzi_alt and x.name not in ("corpo", "unghie", "Fondo")]
    for g in [a for a in arg if a in GRUPPI] or GRUPPI:
        posa, (w, h), viste = GRUPPI[g]
        # nelle figure sedute un po' di asimmetria, come nell'animazione
        corpo.applica_posa(ob, posa, alt if posa != "riposo" else None, **({} if posa == "riposo" else dict(asimmetria=.6)))
        for x in pezzi_alt:
            x.hide_render = posa == "riposo" or x not in alt["mobili"]       # niente cavalletti: coprirebbero la figura
        for m in solo:
            m.show_render = g == "mano"
        for x in altri:
            x.hide_render = g == "mano"
        sc.render.resolution_x, sc.render.resolution_y = round(w * scala), round(h * scala)
        for n, (az, el, mira, alto) in viste.items():
            if isinstance(mira, str):
                mira = ob["scheletro"].matrix_world @ ob["scheletro"].pose.bones[mira].head
            a, e = math.radians(az), math.radians(el)
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            dist = alto * 85 / 36 * max(w, h) / h           # focale 85: l'altezza inquadrata riempie il fotogramma
            cam = camera(sc, Vector(mira) + d * dist, mira, 85)
            cam.data.clip_start = .01
            punta(mira, a, max(alto * 1.9, .55) if alto > .5 else alto * 2.4)
            render(sc, f"{g}_{n}", "render/corpo/viste")


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    else:
        componi()
