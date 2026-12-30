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
PALPEBRA = (.5, 1, .9, .55, .25, .08)                    # scende in due fotogrammi, risale in quattro


def piatto(sc, te):
    """Toglie erba, fiori, nuvole e trame; una luce sola, uguale in tutte le scene."""
    import bpy
    import bl
    for o in list(sc.objects):
        if o.name.startswith(VIA) and "vento" not in o.name:
            bpy.data.objects.remove(o)
        elif o.type == "LIGHT" and o.name not in ("Sole", "Luce occhi"):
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


def morbido():
    """Fra le tre pose del dondolio gli angoli erano spezzate: passando dal centro la testa cambiava velocita' di colpo. Qui lo
    spigolo si arrotonda, al massimo di un grado. Non si tocca corpo.py: le forme dei vestiti sono calcolate su quel codice."""
    import corpo

    def angolo(nome, t, r=.3):
        a, b, c = (corpo.POSE[f][nome] for f in corpo.FASI)
        u = np.asarray(t, float) - 1
        return b + np.where(u < 0, b - a, c - b) * u + (c - 2 * b + a) * np.where(np.abs(u) < r, (r - np.abs(u)) ** 2 / (4 * r), 0)
    corpo._angolo = angolo


def spinta(f):
    """Il gesto della 5a e della 5b: 0 raccolto, 2 disteso. Appena l'altalena lascia il punto piu' indietro (596, 664, 732) si
    distende, resta disteso fin dopo il punto piu' avanti, e si raccoglie tornando."""
    g = 1.1 * (1 - tg.tratto(f, 568, 591))
    for q, forza in ((596, 1.9), (664, 2.0), (732, 2.0)):
        g += forza * (tg.tratto(f, q + 1, q + 23) - tg.tratto(f, q + 38, q + 63))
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
            return {o: valori[o] + (CHIUSO - valori[o]) * c for o in ("sx", "dx")}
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
