"""Bozze per il cliente: un comando per immagine, tutto rigenerato da zero.

bash src/gpu.sh src/bozze.py -- NOME [w=960 spp=32 zoom=z,x,y suff=_x]     in bozze/; con una delle opzioni e' una prova e va in render/bozze/
    leonardo-360, espressioni, parco-vuoto, scena-3-tentativi, scena-4-delusione, scena-5b-ritmo, scena-6-sorriso, scena-7-volo
bash src/gpu.sh src/bozze.py -- mosso       scena 7 in corsa con motion blur, piu' lo stesso fotogramma fermo: render/vestiti/prova_mosso*.png
bash src/gpu.sh src/bozze.py -- tempi NOME  secondi a 64 e a 128 campioni, 1920x804 (la VRAM e i watt li stampa gpu.sh)
"""
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lookdev_pelle
import lookdev_vestiti
from lookdev_corpo import ROOT

PROVE = "render/bozze"
# Dove sta la camera: `vista` (voce di lookdev_parco.VISTE), `camera` (voce di parco.CAMERE) o `viso` = gradi attorno al viso
# (positivi = verso la sua sinistra), quota sugli occhi, distanza e quota del punto mirato rispetto agli occhi, in metri, con l'85.
# Posa: `fase` e `modo` di vestiti.applica_posa, poi `gira` = (osso, asse, gradi) come in lookdev_camere.gira; `perno` = gradi
# dell'altalena (X indietro, Z storta). esp: argomenti di espressioni.espressione.
SCENE = {
    "parco-vuoto": dict(vista="largo_giorno"),
    # il gesto sbagliato: busto in avanti e gambe che scalciano una per volta. Le corde sono attorcigliate: lui si gira un po' verso la
    # camera e quella vicina gli lascia libero il viso. `stretta` = focale e punto mirato, piu' vicini della vista del parco.
    # Di profilo lo sforzo pieno sembra rabbia: un po' di delusione alza la coda interna del sopracciglio
    "scena-3-tentativi": dict(vista="laterale_giorno", stretta=(72, (0, -.12, .74)), fase=.2, modo=dict(asimmetria=.6, verso=1.0), perno=(4, -9), ginocchio=2.0,
                              gira=[("stinco.R", "X", -85), ("coscia.R", "X", -12), ("testa", "Z", -14), ("testa", "X", 4)],
                              esp=("sforzo", .6, "delusione"), sguardo=(-8, -10)),
    "scena-4-delusione": dict(luce="ombra", viso=(-28, -.06, 2.9, -.05), fstop=2.8, licenze=dict(sgombra=True), fase=1.0,
                              modo=dict(asimmetria=.4), perno=(1, 0), gira=[("testa", "X", 9)], esp=("delusione",)),
    # il corpo arriva alla spinta poco prima che l'altalena sia all'apice: `prima` = gradi che le mancano. Cosi' la scarpa sta fuori
    # dal montante
    "scena-5b-ritmo": dict(camera="scena_5b", prima=3, fase=2.0,
                           gira=[("stinco.L", "X", 11), ("stinco.R", "X", 11)], esp=("sorriso", .35, "concentrazione"), sguardo=(-18, 2)),
    "scena-6-sorriso": dict(luce="sorriso", viso=(19, -.10, 2.9, -.05), fstop=2.8, licenze=dict(sgombra=True), solidale=True, fase=1.35,
                            modo=dict(asimmetria=.4), perno=(-7, 0), gira=[], esp=("sorriso",)),
    "scena-7-volo": dict(camera="scena_7", fase=2.0, gira=[], esp=("gioia",)),
}


def luce_del_sorriso():
    """La luce della scena 6: il «ritmo» con il sole gia' piu' basso e dorato, a meta' strada verso l'«oro» della 7."""
    import parco
    import pelle
    R, O = parco.LUCI["ritmo"], parco.LUCI["oro"]
    meta = lambda k: (R[k] + O[k]) / 2
    parco.LUCI["sorriso"] = dict(
        R, sole=tuple((np.array(R["sole"]) + O["sole"]) / 2), energia=meta("energia"), angolo=meta("angolo"), esposizione=meta("esposizione"),
        cielo=meta("cielo"), vista=meta("vista"), colore="#ffbb6d", riempi=("#d4c2ac", .69), nuvole=(R["nuvole"][0], "#ffdba8", "#c9b4aa", 1.45),
        tappe=((0.0, "#ffc060"), (0.07, "#ffcd80"), (0.19, "#d6cfb8"), (0.38, "#86b0d0"), (1.0, "#4280c0")),
        nebbia=dict(R["nebbia"], distanza=450.0, calda="#ffca80"))
    colori = [int(pelle.RIEMPI[k][0][i:i + 2], 16) for i in (1, 3, 5) for k in ("ritmo", "oro")]
    pelle.RIEMPI["sorriso"] = "#%02x%02x%02x" % tuple((a + b) // 2 for a, b in zip(colori[::2], colori[1::2])), 1.2


def posa(ob, alt, s, c, fase):
    """Altalena, corpo e vestiti nella fase data."""
    if "in_piedi" in s:                                  # tavole dello storyboard fuori dall'altalena: vedi storyboard.in_piedi
        return s["in_piedi"](ob, alt)
    import corpo
    import lookdev_camere
    import vestiti
    if c:
        lookdev_camere.metti(ob, alt, fase, c)
        alt["perno"].rotation_euler.x += math.radians(s.get("prima", 0))
        modo = dict(ampiezza=c["gesto"][fase > 1], asimmetria=.4)
    else:
        modo = s["modo"]
        corpo.applica_posa(ob, fase, alt, **modo)
        alt["perno"].rotation_euler = [math.radians(g) for g in (s["perno"][0], 0, s["perno"][1])]
    for osso, asse, gradi in s["gira"]:
        lookdev_camere.gira(ob, osso, asse, gradi)
    if "ginocchio" in s:       # la gamba destra qui e' distesa da `gira`: senza il correttivo giusto il ginocchio resta gonfio come da piegato
        for x in ("corpo", "collisione"):
            chiavi = ob[x].data.shape_keys.key_blocks if x in ob else {}
            for t, w in zip(corpo.TAPPE, corpo.pesi_tappe(s["ginocchio"])):
                if f"destra_{t:g}" in chiavi:
                    chiavi[f"destra_{t:g}"].value = w
    vestiti.segui(ob, fase, **modo)


def camera_sul_viso(sc, te, alt, viso, fstop, solidale):
    """Primo piano a 85 mm. Solidale: si piazza ad altalena ferma e poi oscilla con lei, quindi il viso resta fermo nel quadro."""
    import bpy
    from mathutils import Vector
    import bl
    import leonardo
    gradi, quota, distanza, mira = viso
    perno, giro = alt["perno"], alt["perno"].rotation_euler.copy()
    if solidale:
        perno.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
    c = te["testa"].matrix_world @ Vector((0, 0, leonardo.QUOTA_OCCHI))
    a = math.radians(gradi)
    pos = c + Vector((math.sin(a) * distanza, -math.cos(a) * distanza, quota))
    cam = bl.camera(sc, pos, c + Vector((0, 0, mira)), 85, fstop, (pos - c).length - .12)
    if solidale:
        cam.parent, cam.matrix_parent_inverse = perno, perno.matrix_world.inverted()
        perno.rotation_euler = giro
    bpy.context.view_layer.update()
    return cam, tuple(c)


def sgombra_viso(te, cam, raggio=.42):
    """Toglie polline e petali fra camera e testa, mani comprese. Gli altri restano dove sono: ogni istanza ha i suoi attributi."""
    import bmesh
    import bpy
    from mathutils import Vector
    import leonardo
    o = cam.matrix_world.translation
    d = te["testa"].matrix_world @ Vector((0, 0, leonardo.QUOTA_OCCHI)) - o
    for nome in ("Polline", "Petali"):
        me = bpy.data.objects[nome].data
        bm = bmesh.new()
        bm.from_mesh(me)
        via = [v for v in bm.verts if 0 < (k := (v.co - o).dot(d) / d.length_squared) < 1 and (v.co - o - k * d).length < raggio * k]
        print(f"  {nome}: tolti {len(via)} di {len(bm.verts)}", flush=True)
        bmesh.ops.delete(bm, geom=via, context="VERTS")
        bm.to_mesh(me)
        bm.free()


def monta(nome, opz):
    """Costruisce la scena del film: (scena, camera, corpo, testa, altalena, voci di SCENE, voci di parco.CAMERE)."""
    import bpy
    import altalena
    import bl
    import lookdev_parco
    import natura
    import parco
    import pelle
    import vestiti
    s = SCENE[nome]
    sc = bl.reset()
    natura._caso_fibra = np.random.default_rng(77)       # altrimenti la seconda scena dello stesso avvio avrebbe altre venature nel legno
    w = int(opz.get("w", 1920))
    bl.imposta_render(sc, int(opz.get("spp", 128)), w, round(w * 804 / 1920), blur=False)
    luce_del_sorriso()
    alt = altalena.costruisci()
    c = parco.CAMERE[s["camera"]] if "camera" in s else None
    ob = te = None
    if "fase" in s:
        ob, te, chioma = lookdev_vestiti.completo()
        posa(ob, alt, s, c, s["fase"])
    if "vista" in s:
        luce, pos, mira, focale, fstop, fuoco, licenze = lookdev_parco.VISTE[s["vista"]]
        focale, mira = s.get("stretta", (focale, mira))
        cam = bl.camera(sc, pos, mira, focale, fstop, fuoco)
    elif c:
        luce, licenze, mira = c["luce"], c["licenze"], c["mira"]
        fuoco = c["fuoco"] if isinstance(c["fuoco"], tuple) else (c["fuoco"],) * 3
        cam = bl.camera(sc, c["pos"], c["mira"], c["focale"], c["fstop"], float(np.interp(s["fase"], (0, 1, 2), fuoco)))
    else:
        luce, licenze = s["luce"], s["licenze"]
        cam, mira = camera_sul_viso(sc, te, alt, s["viso"], s["fstop"], s.get("solidale"))
    cam.data.clip_start, cam.data.clip_end = .05, 5000
    bpy.context.view_layer.update()                      # prima, la camera risulta ancora nell'origine
    parco.costruisci(luce, camera=(tuple(cam.matrix_world.translation), mira, cam.data.lens), **licenze)
    if s.get("vista") == "laterale_giorno":
        lookdev_parco.ritocco(sc, [alt["sx"]], (-10, .7, 1.7), .17, "#ff8a4a", 60)       # come in lookdev_parco: toglie il verde dal legno
    if luce == "oro":
        lookdev_parco.ritocco_oro(sc, alt)
        sgombra_viso(te, cam)
    if te:
        import espressioni
        n, k, da = (*s["esp"], *(1.0, "neutro")[len(s["esp"]) - 1:])
        vestiti.sole_felpa(ob, luce)
        espressioni.espressione(te, n, k, da, **({"sguardo": s["sguardo"]} if "sguardo" in s else {}))
        bpy.context.view_layer.update()
        lookdev_vestiti.riflesso(te, cam)
        pelle.riempi_viso(te, cam, luce, [*chioma, *(o for o in ob.values() if isinstance(o, bpy.types.Object) and o.type in ("MESH", "CURVES"))])
    if "zoom" in opz:
        lookdev_vestiti.ingrandisci(cam, opz["zoom"])
    return sc, cam, ob, te, alt, s, c


def tavola(nome):
    """Fuori da Blender, dove c'e' PIL: compone le viste gia' renderizzate."""
    from PIL import Image, ImageDraw, ImageFont
    ap = lambda n: Image.open(f"{ROOT}/{PROVE}/{n}.png").convert("RGB")
    if nome == "leonardo-360":
        ims = [ap("360_" + v) for v in lookdev_vestiti.GRUPPI["foglio"][2]]
        w, h = ims[0].size
        im = Image.new("RGB", (w * 4, h))
        for i, x in enumerate(ims):
            im.paste(x, (i * w, 0))
    else:
        l, riga = 1000, 90
        im = Image.new("RGB", (l * 4, (l + riga) * 2), "#f3efe9")
        for i, (n, titolo) in enumerate(lookdev_pelle.CLIENTE.items()):
            x, y = (i * l, 0) if i < 4 else ((i - 4) * l + l // 2, l + riga)          # quattro sopra e tre sotto, centrate
            im.paste(ap("espressione_" + n).resize((l, l), Image.LANCZOS), (x, y))
            ImageDraw.Draw(im).text((x + l // 2, y + l + riga // 2), titolo, "#3a2c24", ImageFont.truetype("segoeui.ttf", 42), "mm")
    im.save(f"{ROOT}/bozze/{nome}.jpg", quality=94)


def pavimento(azimut):
    """Fondale curvo da studio al posto della parete: senza ombra a terra Leonardo galleggia."""
    import bpy
    import bl
    vecchio = bpy.data.objects.get("Pavimento")
    if vecchio:
        bpy.data.objects.remove(vecchio)
    fondo = bpy.data.objects["Fondo"]
    fondo.hide_render = True
    a = np.radians(np.linspace(-90, 0, 24))
    y = np.r_[-6, 3.4 + 1.6 * np.cos(a), 5.0]
    z = np.r_[0, 1.6 + 1.6 * np.sin(a), 9]
    V = [(x, q, h) for q, h in zip(y, z) for x in (-9, 9)]
    o = bl.mesh("Pavimento", V, [(i, i + 1, i + 3, i + 2) for i in range(0, len(V) - 2, 2)], bl.principled("Pavimento", "#9d9088", Roughness=1.0))
    o.data.shade_smooth()
    o.rotation_euler.z = math.radians(azimut)


def studio(nome, opz):
    import bl
    import espressioni
    prova = bool(opz)
    sc, ob, te, alt, inquadra = lookdev_vestiti.in_studio(int(opz.get("spp", 128)), float(opz.get("scala", 1)))
    if nome == "leonardo-360":
        _, (w, h), viste = lookdev_vestiti.GRUPPI["foglio"]
        for n, v in viste.items():
            inquadra("riposo", {}, *v, w, h)
            pavimento(v[0])
            bl.render(sc, "360_" + n + opz.get("suff", ""), PROVE)
    else:
        for n in lookdev_pelle.CLIENTE:
            espressioni.espressione(te, n)
            inquadra("riposo", {}, 0, 2, (0, 0, .885), .66, 1000, 1000)
            bl.render(sc, "espressione_" + n + opz.get("suff", ""), PROVE)
    if not prova:
        subprocess.run([f"{ROOT}/.venv/Scripts/python.exe", __file__, nome], check=True)


def mosso(opz):
    """Scena 7 a 24 fps mentre l'altalena corre in avanti (all'apice sarebbe ferma): chiavi su perno, ossa e shape key."""
    import bl
    import lookdev_camere
    sc, cam, ob, te, alt, s, c = monta("scena-7-volo", opz)
    PERIODO, F = 68, 100                                 # fotogrammi di un'oscillazione con corde di 2 m
    vivi = [o.data.shape_keys for o in ob.values() if getattr(getattr(o, "data", None), "shape_keys", None)]
    fase = lambda f: 1 - math.cos(2 * math.pi * (f - F + PERIODO * .31) / PERIODO)
    for f in (F - 1, F, F + 1):
        posa(ob, alt, s, c, fase(f))
        alt["perno"].keyframe_insert("rotation_euler", frame=f)
        for b in ob["scheletro"].pose.bones:
            b.rotation_mode = "QUATERNION"
            for k in ("location", "rotation_quaternion"):
                b.keyframe_insert(k, frame=f)
        for K in vivi:
            for k in K.key_blocks[1:]:
                k.keyframe_insert("value", frame=f)
    sc.frame_set(F)
    print(f"MOSSO fase {fase(F):.2f}, {lookdev_camere.angolo(fase(F + .5), c['ampiezza']) - lookdev_camere.angolo(fase(F), c['ampiezza']):.2f} gradi con l'otturatore aperto", flush=True)
    dove = "render/vestiti" if not opz else PROVE
    for blur, n in ((False, "prova_mosso_fermo"), (True, "prova_mosso")):
        sc.render.use_motion_blur = blur
        bl.render(sc, n + opz.get("suff", ""), dove)


def tempi(nome):
    """Primo = fotogramma da solo, con il caricamento della scena; seguente = dentro una sequenza, con la scena gia' sulla scheda."""
    import time
    import bpy
    sc = monta(nome, {})[0]

    def rendi():
        t = time.time()
        bpy.ops.render.render()
        return time.time() - t
    sc.cycles.samples = 1
    rendi()                                              # prepara i kernel
    for spp in (64, 128):
        # con i dati persistenti la sessione si tiene i campioni di prima: un render senza la chiude
        sc.render.use_persistent_data = False
        rendi()
        sc.render.use_persistent_data, sc.cycles.samples = True, spp
        primo, seguente = rendi(), rendi()
        print(f"TEMPO {nome} {spp} campioni: primo {primo:.1f}s, seguente {seguente:.1f}s", flush=True)


def main(arg):
    import bl
    opz = dict(a.split("=", 1) for a in arg if "=" in a)
    nomi = [a for a in arg if "=" not in a and a != "--"]
    if "tempi" in nomi:
        return tempi(nomi[-1])
    for nome in nomi:
        if nome == "mosso":
            mosso(opz)
        elif nome in SCENE:
            sc = monta(nome, opz)[0]
            bl.render(sc, nome + opz.get("suff", ""), PROVE if opz else "bozze")
        else:
            studio(nome, opz)


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    else:
        tavola(sys.argv[1])
