"""Leonardo (testa e ricci) seduto sull'altalena nel parco vero, in primo piano a 85 mm: qui si leggono i valori di pelle.py.

bash src/gpu.sh src/lookdev_pelle_parco.py ombra|ritmo|oro [opzioni]
    w=1920 spp=64 suff= dove=render/pelle, livello= (riempimento, al posto di quello di pelle.RIEMPI; 0 = spento; piu' valori separati da virgole), da=<cartella src>
Ombra e' l'inquadratura 4 dello storyboard, ritmo la 6; oro la stessa 6 con la luce della 7. Il corpo tiene la testa alla sua
quota ma non si vede: i vestiti non ci sono ancora.
"""
import math
import os
import sys
import time

QUI = os.path.dirname(os.path.abspath(__file__))
# luce: espressione, posa, gradi della camera attorno al viso (0 = di fronte, positivo verso la sua sinistra), quota della camera sugli occhi
VISTE = {"ombra": ("delusione", "seduto", -28, -0.06), "ritmo": ("sorriso", "seduto", 24, -0.10), "oro": ("sorriso", "seduto", 24, -0.10)}
DISTANZA = 2.6


def main(arg):
    luce = next(a for a in arg if a in VISTE)
    opz = dict(a.split("=", 1) for a in arg if "=" in a)
    if "da" in opz:
        sys.path.insert(0, opz["da"])
    sys.path.append(QUI)
    import bpy
    from mathutils import Vector
    import bl
    bl.ROOT = os.path.dirname(QUI)
    import altalena
    import corpo
    import espressioni
    import leonardo
    import lookdev_pelle
    import parco
    import pelle
    import ricci
    esp, posa, gradi, quota = VISTE[luce]
    t0 = time.time()
    sc = bl.reset()
    w = int(opz.get("w", 1920))
    bl.imposta_render(sc, int(opz.get("spp", 64)), w, round(w * 804 / 1920), blur=False)
    alt = altalena.costruisci()
    oc = corpo.costruisci()
    ob = oc["testa"]
    espressioni.prepara(ob)
    chioma = list(ricci.costruisci(ricci.Ricci(ob["testa_dati"])).values())
    for o in [*ob.values(), *chioma]:
        if isinstance(o, bpy.types.Object) and o.parent is None:
            o.parent = oc["Testa"]
    pelle.testa(ob)
    corpo.applica_posa(oc, posa, alt)
    espressioni.espressione(ob, esp)
    for n, o in oc.items():
        if isinstance(o, bpy.types.Object) and o.type == "MESH":
            o.hide_render = True
    bpy.context.view_layer.update()

    M = ob["testa"].matrix_world
    c = M @ Vector((0, 0, leonardo.QUOTA_OCCHI))
    a = math.radians(gradi)
    pos = c + Vector((math.sin(a), -math.cos(a), 0)) * DISTANZA + Vector((0, 0, quota))
    mira = c + Vector((0, 0, -0.01))
    parco.costruisci(luce, camera=(tuple(pos), tuple(mira), 85), sgombra=True)
    cam = bl.camera(sc, pos, mira, 85, 2.8, (pos - c).length - 0.12)
    cam.data.clip_start, cam.data.clip_end = 0.05, 5000
    pelle.luce_occhi(ob, cam)
    print(f"COSTRUZIONE {time.time() - t0:.0f}s, occhi a {c.z:.2f} m", flush=True)
    for livello in opz.get("livello", "").split(","):
        if livello != "0":
            pelle.riempi_viso(ob, cam, luce, chioma, float(livello) if livello else None)
        bl.render(sc, "parco_" + luce + opz.get("suff", "") + livello, opz.get("dove", "render/pelle"))
        lookdev_pelle.misura(sc, ob, cam, sc.render.filepath)
    if "tempi" in arg:                     # il secondo fotogramma ha gia' scena e kernel pronti, come in animazione
        t0 = time.time()
        bpy.ops.render.render()
        print(f"TEMPO secondo fotogramma {time.time() - t0:.1f}s", flush=True)


main(sys.argv[sys.argv.index("--") + 1:])
