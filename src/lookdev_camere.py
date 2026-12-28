"""Prove delle camere con Leonardo sull'altalena, in colori piatti: i vestiti non ci sono ancora e la felpa sara' piu' larga del busto.

bash src/gpu.sh src/lookdev_camere.py VISTA [fase=2] [w=960 spp=32 suff= dove=render/camere]
VISTA e' un nome di parco.CAMERE (o di un file json con le stesse voci: prove=percorso). fase: una o piu' separate da virgole; l'angolo dell'altalena la segue (vedi `angolo`).
"""
import math
import os
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)


def angolo(fase, ampiezza):
    """Gradi del perno in quella fase: gambe raccolte (0) tutto indietro, seduto (1) in basso, spinta (2) tutto avanti."""
    return ampiezza * (1 - fase)


def leonardo_piatto(espressione="sorriso", livello=0.3):
    """Corpo con testa, pelle, espressioni e ricci leggeri; felpa e pantaloncini sono solo un colore sulla pelle."""
    import bpy
    import numpy as np
    import bl
    import corpo
    import espressioni
    import pelle
    import ricci
    oc = corpo.costruisci()
    te = oc["testa"]
    espressioni.prepara(te)
    chioma = list(ricci.costruisci(ricci.Ricci(te["testa_dati"], livello)).values())
    for o in [*te.values(), *chioma]:
        if isinstance(o, bpy.types.Object) and o.parent is None:
            o.parent = oc["Testa"]
    pelle.testa(te)
    espressioni.espressione(te, espressione)

    d, me = oc["dati"], oc["corpo"].data
    doppio = lambda x: np.concatenate([x, x[d["gemelli"]]])
    parte, s, z = doppio(d["m"]["parte"]), doppio(d["m"]["s"]), doppio(d["V"][:, 2])
    veste = np.zeros(len(parte), int)
    veste[((parte == 0) & (z > 43)) | ((parte == 1) & (s < corpo.L_BRACCIO + 5))] = 1
    veste[((parte == 0) & (z <= 43)) | ((parte == 2) & (z > corpo.ORLO * 100))] = 2
    veste[(parte == 0) & (z > 75)] = 0
    me.materials.clear()
    for c in ("#e2a27c", "#7f9f86", "#c9ad82"):
        me.materials.append(bl.principled("Piatto " + c, c, Roughness=0.75))
    me.polygons.foreach_set("material_index", [int(np.median(veste[list(p.vertices)])) for p in me.polygons])
    tela = bl.principled("Piatto tela", "#4f6f9f", Roughness=0.75)
    bianco = bl.principled("Piatto bianco", "#f1ece0", Roughness=0.75)
    for n, o in oc.items():
        if isinstance(o, bpy.types.Object) and o.type == "MESH" and n != "corpo":
            o.data.materials.clear()
            o.data.materials.append(me.materials[0] if n == "unghie" else tela if n.split("_")[0] in ("tomaia", "quarti", "linguetta", "tallone") else bianco)
    return oc, chioma


def gira(oc, osso, asse, gradi):
    """Aggiunge a un osso gia' in posa una rotazione attorno al suo attacco, con gli assi del corpo a riposo."""
    from mathutils import Matrix
    b = oc["scheletro"].pose.bones[osso]
    L, p = b.bone.matrix_local, b.bone.head_local
    R = Matrix.Translation(p) @ Matrix.Rotation(math.radians(gradi), 4, asse) @ Matrix.Translation(-p)
    b.matrix_basis = b.matrix_basis @ L.inverted() @ R @ L


def metti(oc, alt, fase, c):
    """Mette in scena la fase con le voci di parco.CAMERE: ampiezza (gradi dell'altalena), gesto (quanto del movimento si fa, 0-1,
    indietro e in avanti), testa (gradi in piu' alle fasi 0, 1 e 2: positivi = mento verso il petto), gambe (gradi alla fase 2:
    quanto si aprono e quanto si abbassano gli stinchi)."""
    import bpy
    import numpy as np
    import corpo
    corpo.applica_posa(oc, fase, alt, ampiezza=c["gesto"][fase > 1], asimmetria=0.4)
    alt["perno"].rotation_euler.x = math.radians(angolo(fase, c["ampiezza"]))
    gira(oc, "testa", "X", np.interp(fase, (0, 1, 2), c.get("testa", (0, 0, 0))))
    k = max(fase - 1, 0)
    for lato, s in ((".L", -1), (".R", 1)):
        gira(oc, "coscia" + lato, "Y", s * k * c.get("gambe", (0, 0))[0])
        gira(oc, "stinco" + lato, "X", k * c.get("gambe", (0, 0))[1])
    bpy.context.view_layer.update()


def main(arg):
    opz = dict(a.split("=", 1) for a in arg[1:])
    import json
    import bpy
    import numpy as np
    import altalena
    import bl
    import lookdev_parco
    import parco
    import pelle
    c = (json.load(open(opz["prove"])) if "prove" in opz else parco.CAMERE)[arg[0]]
    luce, pos, mira, focale = c["luce"], c["pos"], c["mira"], c["focale"]
    sc = bl.reset()
    w = int(opz.get("w", 960))
    bl.imposta_render(sc, int(opz.get("spp", 32)), w, round(w * 804 / 1920), blur=False)
    parco.costruisci(luce, camera=(pos, mira, focale), **c["licenze"])
    alt = altalena.costruisci()
    oc, chioma = leonardo_piatto(c.get("espressione", "sorriso"))
    if luce == "oro":
        lookdev_parco.ritocco_oro(sc, alt)
    fuoco = c["fuoco"] if isinstance(c["fuoco"], (tuple, list)) else [c["fuoco"]] * 3       # uno solo, o alle fasi 0, 1 e 2
    cam = bl.camera(sc, pos, mira, focale, c["fstop"], fuoco[2])
    cam.data.clip_start, cam.data.clip_end = 0.05, 5000
    pezzi = [o for o in oc.values() if isinstance(o, bpy.types.Object) and o.type == "MESH"]
    for fase in opz.get("fase", "2").split(","):
        metti(oc, alt, float(fase), c)
        cam.data.dof.focus_distance = float(np.interp(float(fase), (0, 1, 2), fuoco))
        pelle.luce_occhi(oc["testa"], cam)
        pelle.riempi_viso(oc["testa"], cam, luce, [*chioma, *pezzi])
        bl.render(sc, arg[0] + opz.get("suff", "") + (f"_{fase}" if "," in opz.get("fase", "") else ""), opz.get("dove", "render/camere"))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
