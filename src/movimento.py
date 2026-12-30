"""Prova di movimento: colori piatti e quello che alle pose ferme mancava (ricci in ritardo, battiti di ciglia). La usa animatic.py con piatto=1.

bash src/animatic.sh piatto=1 passo=1 spp=8 dove=render/movimento 4 4b 4c 5a 5b 6 7, poi animatic_video.py render/movimento uscita.mp4 409 936
"""
import json
import math

import numpy as np

import taglio as tg

# inizio del nome del materiale: colore. Il primo che combacia; occhi, denti e lingua restano i loro
COLORI = [("Pelle", "#e0a27c"), ("Unghie", "#e0a27c"), ("Felpa", "#6f9482"), ("Twill", "#cdb58c"), ("Filo", "#cdb58c"), ("Tela", "#3f62a0"), ("Gomma", "#f1ede4"), ("Righe", "#f1ede4"),
          ("Fettuccia", "#f1ede4"), ("Maglia", "#f1ede4"), ("Ricci", "#3a241b"), ("Sopracciglia", "#3a241b"), ("Ciglia", "#1f1512"), ("Larice", "#d3a168"), ("Corda", "#a98458"), ("Corallo", "#e0664b"),
          ("Acciaio", "#c9ced2"), ("Zinco", "#8d9296"), ("Terreno", "#a9bd88"), ("Anticaduta", "#dcc3a0"), ("Corteccia", "#8c6f5a"), ("Foglie nel vento", "#7f9a34"), ("Foglia d'oro", "#f0a020"), ("Petali nel vento", "#e79a92"), ("Foglie", "#7fa562")]
VIA = ("Prato", "Fiori", "Sassi", "Nuvola", "Polline", "Petali", "Peluria")
BATTITI = (165, 229, 262, 335, 397, 421, 533, 571, 649, 727, 818)                 # quando chiude gli occhi
CHIUSO = .80                                             # oltre, la riga delle ciglia finisce sotto la palpebra e l'occhio sembra cancellato
MENO = {262: .66, 818: .72}                               # qui il viso sorride e la palpebra sale anche da sotto: basta meno
PALPEBRA = (.5, 1, .9, .55, .25, .08)                    # scende in due fotogrammi, risale in quattro


def piatto(sc, te):
    """Toglie erba, fiori, nuvole e trame; una luce sola, uguale in tutte le scene."""
    import bpy
    import bl
    for o in list(sc.objects):
        if o.name.startswith(VIA) and "vento" not in o.name:
            bpy.data.objects.remove(o)
        elif o.type == "LIGHT" and o.name not in ("Sole", "Luce occhi", "Dentro la maglietta"):
            o.hide_render = True
    if te:                                               # nell'apertura Leonardo non c'e'
        I = np.zeros(len(te["testa"].data.vertices), np.float32)
        I[te["testa_dati"].toppe["bocca", 0][0][18:].ravel()] = 1
        te["testa"].data.attributes.new("interno", "FLOAT", "POINT").data.foreach_set("value", I)
    for m in bpy.data.materials:
        colore = next((c for n, c in COLORI if m.name.startswith(n)), None)
        if not colore:
            continue
        a = m.node_tree
        a.nodes.clear()
        b, u = a.nodes.new("ShaderNodeBsdfPrincipled"), a.nodes.new("ShaderNodeOutputMaterial")
        b.inputs["Base Color"].default_value = bl.rgb(colore)
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .9, .1
        a.links.new(b.outputs[0], u.inputs[0])
        if m.name in ("Pelle", "Pelle sottile"):         # la testa: stesso materiale anche dentro la bocca, che deve restare scura
            t, mx = a.nodes.new("ShaderNodeAttribute"), a.nodes.new("ShaderNodeMix")
            t.attribute_name, mx.data_type = "interno", "RGBA"
            mx.inputs[6].default_value, mx.inputs[7].default_value = bl.rgb(colore), bl.rgb("#6b2f2c")
            a.links.new(t.outputs["Fac"], mx.inputs[0])
            a.links.new(mx.outputs[2], b.inputs["Base Color"])
    w = sc.world = bpy.data.worlds.new("Cielo piatto")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = bl.rgb("#c4dcea")
    s = bpy.data.objects["Sole"]
    s.rotation_euler = bl_verso((-.55, -.60, .75))
    s.data.energy, s.data.color, s.data.angle = 2.2, (1, .96, .9), math.radians(6)
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Standard", "None", 0
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 2


def bl_verso(v):
    from mathutils import Vector
    return Vector(v).to_track_quat("Z", "Y").to_euler()


def ricci(k, f, prima=30, hertz=1.7, smorza=.32, aria=.016, raggio=1.35):
    """Di quanti metri le punte dei ricci restano indietro (positivo = verso le spalle). Molla spinta dall'aria, quindi dalla
    velocita' della testa; ricalcolata ogni volta da poco prima della scena, cosi' ogni fotogramma si rende da solo."""
    if k in ("1", "2a"):                                 # qui e' in piedi: l'altalena oscilla senza di lui
        return 0.0
    w, dt, x, v = 2 * math.pi * hertz, 1 / tg.FPS / 4, 0.0, 0.0
    for q in np.arange(tg.SCENE[k][0][0] - prima, f + 1e-6, .25):
        testa = math.radians(tg.angolo(min(q + .5, tg.ESTREMI[k][-1][0]), k) - tg.angolo(q - .5, k)) * tg.FPS * raggio
        v += (w * w * (-aria * testa - x) - 2 * smorza * w * v) * dt
        x += v * dt
    return x


# Gradi in piu' a "bacino", "colonna", "petto" e alle spalle "clavicola.L" e ".R" (positivi = su), centimetri all'"anca", e quanto sono
# aperte le dita (0-1, "dita.L" e ".R"): corpo.py li riceve prima di cercare la corda con le braccia. Con `gira`, che viene dopo, le mani se ne staccherebbero. Lo riempie `posa` di animatic.py.
PIU = {}


def morbido():
    """Fra le tre pose del dondolio gli angoli erano spezzate: passando dal centro la testa cambiava velocita' di colpo. Qui lo
    spigolo si arrotonda, al massimo di un grado. Non si tocca corpo.py: le forme dei vestiti sono calcolate su quel codice."""
    import cammino
    import corpo
    posa_altalena, braccio, lato_di = corpo.posa_altalena, corpo._braccio, {}

    def posa(fase, dita, corda, lato=1, **m):
        lato_di["ora"] = "clavicola.L" if lato > 0 else "clavicola.R"
        chiuse = 1 - PIU.get("dita.L" if lato > 0 else "dita.R", 0)
        return posa_altalena(fase, {n: cammino.verso(np.eye(3), R, chiuse) for n, R in dita.items()} if chiuse < 1 else dita, corda, lato=lato, **m)

    def spalla(D, corda, giro):
        g = PIU.get(lato_di.get("ora"), 0)            # in piedi (2a) il braccio si cerca senza passare da `posa`
        if not g:
            return braccio(D, corda, giro)
        P, C = D["petto"][:3, :3], D["clavicola"].copy()
        capo, R = corpo.OSSA["clavicola"][0], corpo._rot((0, 1, 0), -g)
        C[:3, 3] += C[:3, :3] @ (capo - R @ capo)
        C[:3, :3] = C[:3, :3] @ R
        rel, info = braccio({**D, "clavicola": C}, corda, giro)
        return {**rel, "clavicola": P.T @ C[:3, :3]}, info
    corpo.posa_altalena, corpo._braccio = posa, spalla

    def angolo(nome, t, r=.3):
        a, b, c = (corpo.POSE[f][nome] for f in corpo.FASI)
        u = np.asarray(t, float) - 1
        return b + np.where(u < 0, b - a, c - b) * u + (c - 2 * b + a) * np.where(np.abs(u) < r, (r - np.abs(u)) ** 2 / (4 * r), 0) + PIU.get(nome, 0)
    corpo._angolo = angolo


# Le spinte della 5a e della 5b, ognuna preparata a modo suo: il punto piu' indietro, la forza (gambe, busto), quando si raccoglie (da, a), quando le
# gambe si distendono (dal punto piu' indietro: da, a) e quando le segue il busto. La prima e' una prova: raccolto e fermo in attesa, poi
# le gambe, e solo dopo il busto. Nella seconda sa gia' quando partire. Nella terza tira con tutto il corpo, e le gambe seguono.
SPINTE = ((596, (1.95, 1.45), (570, 588), (1, 17), (5, 24)), (664, (2.0, 1.6), (636, 658), (-2, 13), (0, 18)), (732, (2.0, 1.65), (701, 727), (0, 21), (-3, 20)))


def spinta(f, busto=False):
    """Il gesto della 5a e della 5b: 0 raccolto, 2 disteso; quello delle gambe o, con `busto`, quello del busto. Resta disteso fin
    dopo il punto piu' avanti, cedendo appena, e si raccoglie tornando."""
    s, r = tg.tratto, 3 * busto                          # anche raccogliendosi il busto arriva dopo
    g = (1.0 if busto else 1.25) * (1 - s(f, SPINTE[0][2][0] + r, SPINTE[0][2][1] + r))
    for i, (q, forza, _, *parte) in enumerate(SPINTE):
        da, a = parte[busto]
        via = SPINTE[i + 1][2] if i < 2 else (770, 795)
        g += (forza[busto] - .15 * s(f, q + a, q + 40)) * s(f, q + da, q + a) * (1 - s(f, via[0] + r, via[1] + r))
    if not busto:                                        # un attimo prima di partire le gambe si caricano ancora un po'
        g -= .16 * s(f, 588, 596) * (1 - s(f, 596, 602))
    return float(g)


def gambe(busto, sx, dx, piede_sx, piede_dx):
    """Stinchi e piedi con un tempo loro, diverso da quello del busto (tutti in fasi 0-2): i gradi da aggiungere con `gira`."""
    import corpo
    A = corpo._angolo
    caviglia = lambda t: A("piede", t) - A("stinco", t)
    return [(o, "X", float(g)) for o, g in (
        ("stinco.L", A("stinco", sx) - A("stinco", busto)), ("stinco.R", A("stinco", dx) - A("stinco", busto)),
        ("piede.L", caviglia(piede_sx) - caviglia(busto)), ("piede.R", caviglia(piede_dx) - caviglia(busto)))]


def ride(f):
    """Il ritmo della risata, 0-1: tre scoppi di «ah ah ah», presi a ogni dondolio, e in mezzo il fiato."""
    out = 0.0
    for q, n in ((862, 4), (885, 5), (921, 4), (953, 5), (989, 4), (1021, 4), (1057, 3)):
        for i in range(n):
            u = (f - q - 5.5 * i) / 5.5
            if 0 < u < 1:
                out += math.sin(math.pi * u) ** 2 * (1 - .13 * i)
    return out


def guarda_su(f):
    """0-1: quando l'altalena e' in alto davanti (902, 1038) apre gli occhi per vedere quanto e' alto; a 970 no, sarebbe un'abitudine."""
    if 936 < f < 1004:
        return 0.0
    u = (f - 902 + 34) % 68 - 34
    return tg.tratto(u, -11, -4) * (1 - tg.tratto(u, 7, 15))


# i calci inutili della 3: quando (dalla partenza della scena), gamba, forza. Sempre piu' fitti e forti, una pausa, un ultimo svogliato
CALCI = ((15, "R", .55), (28, "L", .75), (39, "R", .95), (47, "L", 1.0), (55, "R", 1.0), (75, "L", .32))


def calcio(t, gamba):
    """Da -.2 (carica) a 1: parte in cinque fotogrammi e ricade in dieci."""
    s = tg.tratto
    return sum(F * (s(t, q - 5, q) * (1 - s(t, q + 1, q + 11)) - .24 * s(t, q - 11, q - 6) * (1 - s(t, q - 5, q - 2))) for q, g, F in CALCI if g == gamba)


def torce(t):
    """Gradi di cui il calcio fa girare la seduta: le corde la riportano, in poco piu' di un secondo."""
    out = 0.0
    for q, g, F in CALCI:
        u = t - (q - 4)
        if u > 0:
            out -= (1 if g == "R" else -1) * F * 8.5 * tg.tratto(u, 0, 7) * math.exp(-u / 15) * math.sin(2 * math.pi * u / 28)
    return out


def palpebre(f, valori):
    """Chiusura dei due occhi (sx, dx) durante un battito, altrimenti niente."""
    for q in BATTITI:
        if 0 <= f - q < len(PALPEBRA):
            c = PALPEBRA[f - q]
            return {o: valori[o] + (MENO.get(q, CHIUSO) - valori[o]) * c for o in ("sx", "dx")}
    return {}


def traccia(nome, k, f, cam, te):
    """Dove sono testa, mani e piedi, nel mondo e nel quadro: serve a cercare gli scatti con i numeri."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    r = bpy.data.objects["Scheletro"]
    P = {o: r.matrix_world @ r.pose.bones[o].tail for o in ("stinco.L", "stinco.R", "coscia.L", "coscia.R") if o in r.pose.bones} | {"testa": te["testa"].matrix_world.translation}
    sc = bpy.context.scene
    with open(nome, "a", encoding="utf-8") as h:
        h.write(json.dumps(dict(k=k, f=f, **{o: [*p, *world_to_camera_view(sc, cam, p)[:2]] for o, p in P.items()})) + "\n")
