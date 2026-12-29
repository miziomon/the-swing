"""Pose dell'animatic: sei al secondo dove qualcosa si muove, le tavole ferme altrove. Il video lo monta animatic_video.py.

blender -b --factory-startup -P src/animatic.py -- [w=1280 spp=24 passo=4 riprendi=1] 1 3 4 5a 5b 6 7
Con riprendi=1 salta le pose gia' rese alla larghezza chiesta.
Non e' l'animazione: niente inerzia dei ricci e dei vestiti, niente curve di velocita', cammino approssimato.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bozze
import storyboard as sb
import tavole as tv

DOVE = "render/animatic"
# scena: tavola da cui si monta, primo fotogramma che si muove
BASE = {"1": ("1B", 1), "3": ("3B", 169), "4": ("4C", tv.VENTO), "5a": ("5B", 349), "5b": ("5D", 409), "6": ("6B", 469), "7": ("scena-7-volo", 529)}


def onda(f):
    return math.cos(2 * math.pi * (f - 357) / tv.T)       # +1 tutto indietro, -1 tutto avanti


def tratto(f, a, b):
    k = min(max((f - a) / (b - a), 0), 1)
    return k * k * (3 - 2 * k)


def cammino(f):
    """Ascissa, ordinata e gamba avanti: entra da sinistra, rallenta e si ferma prima del montante."""
    x = float(np.interp(f, (1, 10, 35, 52, 64), (-3.75, -3.45, -2.50, -2.02, -1.86)))
    fermo = tratto(f, 52, 66)
    return x, float(np.interp(x, (-3.75, -2.50, -1.86), (-.18, -.38, -.53))), math.cos(math.pi * (x + 2.50) / .30) * .9 * (1 - fermo)


def fatta(f, w):
    """La posa c'e' gia' ed e' della larghezza giusta (le prove rade usano gli stessi nomi, piu' piccole)."""
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), DOVE, f"{f:03d}.png")
    if not os.path.exists(p):
        return False
    with open(p, "rb") as h:
        testa = h.read(24)
        h.seek(-12, 2)                                   # un render interrotto non ha il blocco finale
        return int.from_bytes(testa[16:20], "big") == w and h.read(12)[4:8] == b"IEND"


def main(arg):
    import bpy
    import bl
    import espressioni
    import leonardo
    import lookdev_parco
    import lookdev_vestiti
    import pelle
    from mathutils import Vector
    opz = {"w": 1280, "spp": 24, **dict(a.split("=", 1) for a in arg if "=" in a)}
    passo = int(opz.get("passo", 4))
    sb.prepara()
    for k in [a for a in arg if "=" not in a]:
        base, primo = BASE[k]
        s = bozze.SCENE[base]
        sc, cam, ob, te, alt, _, c = bozze.monta(base, opz)
        luce = c["luce"] if c else lookdev_parco.VISTE[s["vista"]][0] if "vista" in s else s["luce"]
        ricci = bpy.data.objects["ricci"].data
        P = np.empty(len(ricci.points) * 3, np.float32)
        ricci.attributes["position"].data.foreach_get("vector", P)
        scarto = None
        if k == "6":                                     # la camera segue la testa senza ruotare
            occhi = lambda: te["testa"].matrix_world @ Vector((0, 0, leonardo.QUOTA_OCCHI))
            scarto = cam.location - occhi()
        fredda = []
        if k == "7":                                     # come `pannello` nelle tavole
            fredda = [(bpy.data.objects["Sotto la felpa"].data, "energy"), (ob["felpa"].data.materials[0].node_tree.nodes["Contro il giallo"].outputs[0], "default_value")]
            fredda = [(d, a, getattr(d, a)) for d, a in fredda]
        a, b = tv.SCENE[k]["f"]
        for f in range(primo, b + 1, passo):
            if opz.get("riprendi") and fatta(f, int(opz["w"])):
                continue
            fase = 1 - onda(f)
            esp, sguardo, vento, p = ("sorriso", 1.0, "neutro"), None, 0.0, dict(s, fase=fase)
            if k == "1":
                x, y, gamba = cammino(f)
                p["in_piedi"] = sb.in_piedi((x, y), 80 - 8 * tratto(f, 35, 64), gamba)
                esp = ("curiosita", .7 + .15 * tratto(f, 35, 75), "neutro")
                _, pos, mira, *_ = sb.largo(1.06 - .13 * (f - a) / (b - a))
                cam.location = pos
                cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            elif k == "3":                               # cinque calci, una gamba per volta ogni 13 fotogrammi, poi si arrende
                calcio = math.cos(2 * math.pi * (f - 184) / 26) * tratto(f, 171, 180) * (1 - tratto(f, 238, 248))
                dx, sx, resa = max(calcio, 0), max(-calcio, 0), tratto(f, 246, 268)
                p.update(fase=.5 - .3 * max(dx, sx), perno=(tv.angolo(f), 1.5 * (dx + sx) - 7.5 * calcio - 5 * resa), ginocchio=.9 + dx,
                         gira=[("stinco.R", "X", -20 - 62 * dx), ("coscia.R", "X", -12 * dx), ("stinco.L", "X", -18 - 70 * sx), ("coscia.L", "X", -14 * sx),
                               ("testa", "X", 10 * resa), ("testa", "Z", -15)])
                esp = ("delusione", .4 + .4 * resa, "concentrazione") if f > 246 else ("sforzo", .6 * tratto(f, 184, 236), "concentrazione")
                sguardo = (-8, -10 - 6 * resa)
            elif k == "4":
                su = tratto(f, 313, 325) * (1 - tratto(f, 334, 346))         # alza gli occhi, poi li abbassa sulle gambe
                p.update(fase=1.0, perno=(tv.angolo(f), 0), gira=[("testa", "X", 9 - 9 * su), ("testa", "Z", -6 * su)])
                esp = ("curiosita", .55 * tratto(f, 313, 325), "delusione") if f < 331 else ("sorriso", .45 * tratto(f, 331, 346), "curiosita")
                sguardo = (-5 + 20 * su, -17 + 26 * su)
                vento = .034 * tratto(f, 311, 321) * (1 - tratto(f, 326, 344))
            else:
                avanti = fase / 2
                sfalsa = [(o, x, g * avanti) for o, x, g in sb.SFALSATE] if k in ("5a", "5b") else []
                p["gira"] = sfalsa
                if k == "5a":
                    esp = ("concentrazione", 1.0, "neutro")
                elif k == "5b":
                    esp, sguardo = ("sorriso", .3 + .35 * tratto(f, 415, 462), "concentrazione"), (-10 - 8 * avanti, 2)
                elif k == "6":
                    p.update(perno=(tv.angolo(f), 0), gira=[("testa", "X", -.6 * max(tv.angolo(f), 0) + .9 * max(-8 - tv.angolo(f), 0))])
                    esp = ("curiosita", tratto(f, 469, 482), "sorriso") if f < 488 else ("sorriso", .3 + .7 * tratto(f, 488, 508), "curiosita")
                    sguardo = (-8, 4)
                    vento = .018 * abs(math.sin(2 * math.pi * (f - 357) / tv.T))
                else:
                    esp = ("gioia", 1.0, "neutro")
            bozze.posa(ob, alt, p, c, p["fase"])
            if k == "1":
                alt["perno"].rotation_euler = (math.radians(tv.angolo(f)), 0, 0)
            bpy.context.view_layer.update()
            if scarto is not None:
                cam.location = occhi() + scarto
            if c and isinstance(c["fuoco"], tuple):
                cam.data.dof.focus_distance = float(np.interp(fase, (0, 1, 2), c["fuoco"]))
            for d, n, v in fredda:
                setattr(d, n, v * float(np.interp(fase, (0, 1, 2), (.22, .6, 1))))
            ricci.attributes["position"].data.foreach_set("vector", P)
            ricci.update_tag()
            if vento:
                sb.vento_nei_ricci(vento, (.80, -.50, .22) if k == "4" else (.1, math.copysign(1, -math.sin(2 * math.pi * (f - 357) / tv.T)), .1))
            espressioni.espressione(te, *esp, **({"sguardo": sguardo} if sguardo else {}))
            bpy.context.view_layer.update()
            lookdev_vestiti.riflesso(te, cam)
            pelle.riempi_viso(te, cam, luce)
            sb.in_esclusiva(lambda: bl.render(sc, f"{f:03d}", DOVE))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
