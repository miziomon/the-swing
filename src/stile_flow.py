"""Prova di stile «vicino a Flow»: le stesse scene del film, ma dipinte a macchie e rese con EEVEE.

blender -b --factory-startup -P src/stile_flow.py -- [1C 4B 5D 6B 7C] [w=960 spp=16 zoom=z,x,y suff=_x]     in render/flow/
    movimento      dodici fotogrammi consecutivi attorno alla 5D: render/flow/mov_00.png e seguenti
.venv/Scripts/python.exe src/stile_flow.py consegna      le JPG in bozze/prove/flow/
.venv/Scripts/python.exe src/stile_flow.py filmato       movimento.mp4

Come funziona. Le lampade non illuminano: misurano. Il sole e' rosso, la luce di riempimento verde, il cielo blu, quindi in ogni
punto i tre canali dicono quanto sole, quanto riempimento e quanto cielo arrivano, ombre comprese. Lo shader legge le tre misure, le
riduce a due o tre toni con il bordo rotto dalle pennellate e solo allora sceglie i colori. Tutte le pennellate leggono coordinate
a riposo, mai lo schermo: girano con l'oggetto.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DOVE, CONSEGNE = "render/flow", "bozze/prove/flow"
TAVOLE = {"1C": "1C", "4B": "4B", "5D": "5D", "6B": "6B", "7C": "scena-7-volo"}
# Per ogni luce di parco.LUCI. ombra, sole: per quanto si moltiplica il colore nei due estremi; riempi: quanto si aggiunge all'ombra dal lato
# della camera. nebbia: colore lontano, colore verso il sole, metri. cielo: tappe sull'altezza. nuvole: al sole, a mezza luce, in ombra
LUCI = {
    "giorno": dict(ombra=(.40, .48, .55), sole=(1.24, 1.15, .93), riempi=(.22, .20, .16), nebbia=("#b9ced1", "#dde3d2", 130),
                   cielo=((0, "#cddad6"), (.10, "#b5ced4"), (.30, "#8db3c6"), (1, "#6795b4")), nuvole=("#f1ede0", "#d8dcd8", "#b3c4cb")),
    "ombra": dict(ombra=(.46, .53, .56), sole=(1.05, 1.06, .95), riempi=(.32, .29, .23), nebbia=("#adc3c7", "#c9d5cf", 130),
                  cielo=((0, "#c3d1d1"), (.10, "#aac3cb"), (.30, "#86a9bb"), (1, "#6790aa")), nuvole=("#dfe2dc", "#c6d0d0", "#a6b8c0")),
    "ritmo": dict(ombra=(.43, .44, .48), sole=(1.22, 1.00, .70), riempi=(.24, .20, .16), nebbia=("#bfc6bd", "#ead7ae", 110),
                  cielo=((0, "#ead9b6"), (.10, "#d9d7c0"), (.28, "#a9c2c6"), (1, "#7199b0")), nuvole=("#f5e2bf", "#dccdb8", "#b4b9b9")),
    "sorriso": dict(ombra=(.44, .41, .42), sole=(1.34, .98, .62), riempi=(.34, .27, .20), nebbia=("#c8bba2", "#efd09a", 95),
                    cielo=((0, "#efd3a0"), (.10, "#e2cfa9"), (.28, "#bcc2b4"), (1, "#839fa8")), nuvole=("#f8dfb4", "#ead0a6", "#d6c19d")),
    "oro": dict(ombra=(.40, .35, .37), sole=(1.55, 1.02, .56), riempi=(.56, .45, .33), nebbia=("#c4a786", "#f3c57f", 60),
                cielo=((0, "#f2c27c"), (.10, "#edca90"), (.28, "#d3c3a2"), (1, "#93a4a4")), nuvole=("#fbdca4", "#efc98f", "#dcb684")),
}
# materiale (inizio del nome): colore di fondo, tinta delle macchie, grandezza della pennellata (cm sui vestiti, metri sugli oggetti)
TINTE = {
    "Twill": ("#c6b18d", "#b9a27c", (3.2, 3.2, 6.0)), "Filo": ("#a98f6b", "#a98f6b", (2, 2, 2)),
    "Tela": ("#526b8b", "#496181", (1.6, 2.6, 1.6)), "Gomma": ("#e2dacb", "#cfc4b2", (2, 2, 2)), "Fettuccia": ("#e2dacb", "#cfc4b2", (2, 2, 2)),
    "Maglia dei calzini": ("#efe8da", "#e2dacb", (1.8, 1.8, 3.5)), "Righe": ("#516b8e", "#415879", (2, 2, 2)),
    "Corallo": ("#cf6a50", "#b95743", (.30, .05, .05)), "Acciaio bianco": ("#d5d6d0", "#bcc3c2", (.25, .25, .25)),
    "Acciaio": ("#8d9698", "#747f84", (.05, .05, .05)), "Zinco": ("#8d9698", "#747f84", (.05, .05, .05)),
    "Corda": ("#b39a70", "#93794f", (.02, .02, .06)), "Corteccia": ("#6f5c4a", "#54483d", (.09, .09, .40)),
    "Smalto": ("#f1e9da", "#f1e9da", (.05, .05, .05)), "Gengiva": ("#8f4a42", "#8f4a42", (.01, .01, .01)), "Lingua": ("#9c5048", "#9c5048", (.01, .01, .01)),
    "Petalo bianco": ("#ece6d4", "#d9d5c4", (.02, .02, .02)), "Petalo giallo": ("#d9b445", "#c79a36", (.02, .02, .02)),
    "Petalo lilla": ("#c6bdd0", "#b0a7c0", (.02, .02, .02)), "Bottone": ("#c9992f", "#b07f28", (.02, .02, .02)), "Petali al vento": ("#dfa393", "#cf8f80", (.02, .02, .02)),
}
LEGNO = {"Larice lamellare": ("#bf9a6b", "#9d7a50"), "Larice seduta": ("#b98f5e", "#94703f"), "Larice arredi": ("#a48a68", "#83705a")}
CAPELLI = ("#33241f", "#5d4334")
PRATO = ("#58703f", "#6f8246", "#8b954f", "#a7a562")
FOGLIE = {"Foglie cespuglio": ("#4b6640", "#6f8549"), "Foglie lontane": ("#5a7350", "#82935c"), "Foglie": ("#4d6a3c", "#84934c")}


# --- pennellate -------------------------------------------------------------

def _tocchi(N, P):
    """Dove P vale circa una pennellata per unita': (caso della macchia, un secondo caso, setole) da 0 a 1."""
    onda = N.nodo("ShaderNodeTexNoise", P)
    onda.inputs["Scale"].default_value = 1.4
    storta = N.v("ADD", P, N.v("SCALE", N.v("SUBTRACT", onda.outputs["Color"], (.5, .5, .5)), scala=1.5))
    pelo = N.nodo("ShaderNodeTexNoise", N.v("MULTIPLY", P, (6, 6, 1.6)))
    storta = N.v("ADD", storta, N.v("SCALE", N.v("SUBTRACT", pelo.outputs["Color"], (.5, .5, .5)), scala=.55))
    v = N.nodo("ShaderNodeTexVoronoi", storta)
    v.inputs["Scale"].default_value = 1.0
    r, g, _ = N.nodo("ShaderNodeSeparateColor", v.outputs["Color"]).outputs
    return r, g, N.rum(N.v("MULTIPLY", P, (4.5, 4.5, .8)), 1.3, 3.0, .65)


def _misura(N, normale):
    """Quanto sole, riempimento e cielo arrivano qui, da 0 a 1."""
    d = N.nodo("ShaderNodeBsdfDiffuse", "#ffffff")
    N.metti(d.inputs["Normal"], normale)
    return N.nodo("ShaderNodeSeparateColor", N.nodo("ShaderNodeShaderToRGB", d.outputs[0]).outputs[0]).outputs


def _toni(N, x, a, b, morbido, peso=.5):
    """Due gradini al posto di una sfumatura."""
    k = [N.mappa(x, s - morbido, s + morbido) for s in (a, b)]
    return N.m("ADD", N.m("MULTIPLY", k[0], peso), N.m("MULTIPLY", k[1], 1 - peso))


def _per(N, colore, k):
    """Colore per terna o per numero."""
    return N.v("SCALE", colore, scala=k) if not isinstance(k, tuple) else N.v("MULTIPLY", colore, k)


def dipingi(m, L, colore, P, normale=None, sole=None, rottura=.28, morbido=.03, varia=.16, caldo=False, contatto=0.0, riempi=1.0, tocchi=None, controluce=.8, acceso=None, massa=None, setola=.9):
    """Riscrive l'uscita del materiale. colore e P: funzioni (Nodi) -> presa. sole: funzione che calcola il sole da se', senza ombre portate.
    contatto: metri entro cui un'altra superficie scurisce; caldo: ombre rosate, per la pelle; controluce: forza del
    bordo acceso col sole dietro, che prende il colore `acceso` se c'e'."""
    import bpy
    from natura import Nodi
    m.use_nodes = True
    m.node_tree.nodes.clear()
    N = Nodi(m.node_tree)
    normale = normale(N) if normale else None
    caso, altro, setole = tocchi(N) if tocchi else _tocchi(N, P(N))
    rotto = N.m("ADD", N.m("MULTIPLY", N.m("SUBTRACT", caso, .5), .55), N.m("MULTIPLY", N.m("SUBTRACT", setole, .5), setola))
    rotto = N.m("MULTIPLY", rotto, rottura)
    s, f, c = _misura(N, normale)
    if sole:
        s = sole(N)
    k, fondo = _toni(N, N.m("ADD", s, rotto), .16, .50, morbido, .55), colore(N, caso)
    if controluce:                                       # col sole dietro, un bordo acceso stacca la figura dal fondale
        g = N.nodo("ShaderNodeNewGeometry").outputs
        di_taglio = lambda n: N.m("ADD", N.m("SUBTRACT", 1.0, N.m("ABSOLUTE", N.v("DOT_PRODUCT", g["Incoming"], n))), rotto)
        filo = N.mappa(di_taglio(g["Normal"]), *((.35, .55) if massa else (.68, .78)))
        if massa:
            filo = N.m("MULTIPLY", filo, N.mappa(di_taglio(massa(N)), .84, .92))
        contro = N.mappa(N.m("MULTIPLY", N.v("DOT_PRODUCT", g["Incoming"], L["verso"]), -1.0), .45, .85)
        filo = N.m("MULTIPLY", filo, N.mappa(N.v("DOT_PRODUCT", g["Normal"], L["verso"]), -.30, .05))
        filo = N.m("MULTIPLY", N.m("MULTIPLY", filo, contro), controluce)
        k = N.m("MAXIMUM", k, filo)
        if acceso:
            fondo = N.mix(filo, fondo, acceso)
    ombra = L["ombra"]
    if caldo:                                            # nelle ombre della pelle resta il sangue, non il cielo
        ombra = tuple(a * b for a, b in zip(ombra, (1.15, .99, .89)))
    su = _toni(N, N.m("ADD", c, rotto), .38, .72, morbido * 2)
    if contatto:
        ao = N.nodo("ShaderNodeAmbientOcclusion", samples=8)
        ao.inputs["Distance"].default_value = contatto
        N.metti(ao.inputs["Normal"], normale)
        su = N.m("MULTIPLY", su, N.mappa(N.m("ADD", ao.outputs["AO"], rotto), .35, .60, .25, 1.0))
    buio = N.v("SCALE", ombra, scala=N.mappa(su, 0, 1, .74, 1.12, liscio=False))
    chiaro = N.v("SCALE", L["riempi"], scala=N.m("MULTIPLY", _toni(N, N.m("ADD", f, rotto), .30, .68, morbido * 2), riempi))
    luce = N.nodo("ShaderNodeMix", k, data_type="VECTOR")
    N.metti(luce.inputs[4], N.v("ADD", buio, chiaro))
    luce.inputs[5].default_value = L["sole"]
    # ogni pennellata pesca un colore appena diverso, un po' piu' caldo o piu' freddo
    col = N.v("MULTIPLY", fondo, N.v("ADD", (1, 1, 1), N.v("SCALE", (1.1, .9, .5), scala=N.m("MULTIPLY", N.m("SUBTRACT", altro, .5), varia))))
    _foschia(N, L, N.nodo("ShaderNodeEmission", N.v("MULTIPLY", col, luce.outputs[1])).outputs[0])


def _foschia(N, L, shader):
    fredda, calda, metri = L["nebbia"]
    d = N.m("MAXIMUM", N.m("SUBTRACT", N.nodo("ShaderNodeCameraData").outputs["View Distance"], 7.0), 0.0)
    f = N.m("SUBTRACT", 1.0, N.m("EXPONENT", N.m("DIVIDE", d, -metri)))
    guarda = N.v("SCALE", N.nodo("ShaderNodeNewGeometry").outputs["Incoming"], scala=-1.0)
    k = N.m("POWER", N.m("MAXIMUM", N.v("DOT_PRODUCT", guarda, L["verso"]), 0.0), 3.0)
    nebbia = N.nodo("ShaderNodeEmission", N.mix(k, fredda, calda)).outputs[0]
    N.nodo("ShaderNodeOutputMaterial", N.nodo("ShaderNodeMixShader", N.m("MULTIPLY", f, .84), shader, nebbia).outputs[0])


def _nel_mondo(N, v):
    return N.nodo("ShaderNodeVectorTransform", v, vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD").outputs[0]


def _due(a, b):
    """Colore di fondo con una macchia su tre dell'altra tinta."""
    return lambda N, caso: N.mix(N.mappa(caso, .55, .72), a, b)


def _oggetto(passo):
    return lambda N: N.v("DIVIDE", N.nodo("ShaderNodeTexCoord").outputs["Object"], passo)


def _riposo(passo):
    return lambda N: N.v("DIVIDE", N.attr("p_riposo", uscita="Vector"), passo)


# --- materiali --------------------------------------------------------------

def _colore_prato(N, P):
    """Chiazze larghe di quattro verdi, funzione del solo punto del prato: terreno e ciuffi pescano dalla stessa, e si fondono."""
    piano = N.v("MULTIPLY", P, (1, 1, 0))
    caso, _, _ = _tocchi(N, N.v("DIVIDE", piano, (.55, .38, 1)))
    x = N.m("ADD", N.m("MULTIPLY", N.rum(piano, .32, 3.0, .55), .9), N.m("MULTIPLY", caso, .22))
    vicino = N.rampa(N.mappa(x, .30, .82, liscio=False), *zip((0, .34, .62, 1), PRATO))
    # sulle colline le stesse chiazze diventano campi e boschi
    campi, _, _ = _tocchi(N, N.v("DIVIDE", piano, (70.0, 45.0, 1)))
    lontano = N.rampa(campi, (0, "#4a6237"), (.40, "#6f8246"), (.70, "#98a05a"), (1, "#b3a96a"))
    return N.mix(N.mappa(N.v("LENGTH", piano), 60.0, 140.0), vicino, lontano)


def _sopracciglio(N, p):
    """0-1 dove passa la pennellata del sopracciglio: l'arco di leonardo.arco_ciglio letto sulla posizione a riposo, quindi si muove con la fronte."""
    import leonardo
    import pelle
    x, y, z = N.xyz(N.v("SCALE", N.attr("p_riposo", uscita="Vector"), scala=1 / pelle.SCALA))
    A = np.array(leonardo.arco_ciglio(0.0))
    a, b = A[0, 0] - .25, A[-1, 0] + .1
    u = N.mappa(N.m("ABSOLUTE", x), a, b, liscio=False)

    def curva(punti):
        n = N.nodo("ShaderNodeFloatCurve")
        c = n.mapping.curves[0].points
        while len(c) < len(punti):
            c.new(.5, .5)
        for q, (i, j) in zip(c, punti):
            q.location = i, j
        n.mapping.update()
        N.metti(n.inputs["Value"], u)
        return n.outputs[0]
    centro = N.m("SUBTRACT", N.m("MULTIPLY", curva([((i - a) / (b - a), (j + 1) / 2) for i, j in A]), 2.0), 1.0)
    quota = N.mix(N.m("GREATER_THAN", x, 0.0), *((p[k],) * 3 + (1,) for k in ("ciglio_dx", "ciglio_sx")))
    mezza = N.m("MULTIPLY", curva([(0, .16), (.04, .52), (.16, .74), (.45, .80), (.78, .52), (1, .02)]), .62)
    setole = N.rum(N.vet(N.m("MULTIPLY", x, 1.2), 0.0, N.m("MULTIPLY", z, 6.0)), 1.6, 3.0, .6)
    d = N.m("ADD", N.m("ABSOLUTE", N.m("SUBTRACT", N.m("SUBTRACT", z, quota), N.m("ADD", centro, .14))), N.m("MULTIPLY", N.m("SUBTRACT", setole, .5), .22))
    dentro = N.m("MULTIPLY", N.m("LESS_THAN", y, 0.0), N.m("MULTIPLY", N.m("GREATER_THAN", u, .001), N.m("LESS_THAN", u, .999)))
    return N.m("MULTIPLY", dentro, N.mappa(N.m("SUBTRACT", mezza, d), -.02, .03))


def _pelle(m, L, p):
    # il neo e' un tratto di Leonardo: resta, un po' piu' largo; il posto lo sa il materiale di pelle.py
    neo = next((tuple(n.inputs[1].default_value) for n in m.node_tree.nodes if n.type == "VECT_MATH" and n.operation == "DISTANCE"), None)

    def colore(N, caso):
        c = N.nodo("ShaderNodeHueSaturation", .5, .82, 1.10, 1.0, N.attr("p_colore", uscita="Color")).outputs[0]
        c = N.mix(N.mappa(caso, .6, .75, 0, .10), c, "#c98a6c")
        if neo:
            c = N.mix(N.mappa(N.v("DISTANCE", N.attr("p_riposo", uscita="Vector"), neo), .17, .12, 0, .85), c, "#6a3d29")
        return N.mix(_sopracciglio(N, p), c, "#3d2a22")
    dipingi(m, L, colore, _riposo((2.4, 2.4, 3.4)), rottura=.20, morbido=.05, varia=.06, caldo=True, contatto=.035, controluce=0, setola=.12)      # sul viso le setole sembrano barba e il bordo acceso disegna il naso


def _occhio(m, L, p):
    """Tutto l'occhio sulla pellicola: un disco d'iride a due toni, la pupilla e un punto di luce dipinto."""
    ang = math.radians(p["iride"])

    def colore(N, caso):
        q = N.v("NORMALIZE", N.nodo("ShaderNodeTexCoord").outputs["Object"])
        x, y, z = N.xyz(q)
        r = N.m("DIVIDE", N.v("LENGTH", N.vet(x, 0.0, z)), math.sin(ang))
        davanti = N.m("LESS_THAN", y, 0.0)
        r = N.mix(davanti, (9, 9, 9, 1), r)
        c = N.mix(N.mappa(N.m("ADD", z, N.m("MULTIPLY", caso, .05)), -.02, -.06), "#4a2d1c", "#7d5030")
        c = N.mix(N.mappa(r, .80, .90), c, "#2c1a12")
        c = N.mix(N.mappa(r, p["pupilla"] + .10, p["pupilla"] + .05), c, "#120b09")
        c = N.mix(N.mappa(r, .97, 1.03), c, "#ddd3c4")
        c = N.mix(N.mappa(N.attr("ombra"), .42, .26, 0, .55), c, "#3a2620")       # l'ombra della palpebra, netta
        # il punto di luce sta sempre in alto a sinistra di chi guarda, uguale nei due occhi
        cam = lambda v: N.nodo("ShaderNodeVectorTransform", v, vector_type="NORMAL", convert_from="OBJECT", convert_to="CAMERA").outputs[0]
        dx, dy, _ = N.xyz(N.v("SUBTRACT", N.v("NORMALIZE", cam(q)), N.v("NORMALIZE", cam((0.0, -1.0, 0.0)))))
        punto = N.v("LENGTH", N.vet(N.m("ADD", dx, .36 * math.sin(ang)), N.m("SUBTRACT", dy, .36 * math.sin(ang)), 0.0))
        # solo sull'iride: di profilo finirebbe sul bianco e l'occhio parrebbe vuoto
        punto = N.m("MULTIPLY", N.mappa(punto, .20 * math.sin(ang), .16 * math.sin(ang)), N.mappa(r, 1.0, .92))
        return N.mix(punto, c, (2.2, 2.1, 1.95, 1))
    dipingi(m, L, colore, _oggetto((.006, .006, .006)), rottura=0, varia=0, morbido=.12, controluce=0)


def _capelli(m, L):
    def colore(N, caso):
        return N.mix(N.mappa(N.m("ADD", N.m("MULTIPLY", caso, .35), N.attr("tinta")), .22, .55, 0, .55), *CAPELLI)

    def massa(N):
        return N.v("NORMALIZE", _nel_mondo(N, N.attr("massa", uscita="Vector")))

    def normale(N):
        # la luce legge la massa della chioma, poco il singolo ricciolo
        g = N.nodo("ShaderNodeNewGeometry").outputs["Normal"]
        return N.v("NORMALIZE", N.v("ADD", N.v("SCALE", g, scala=.38), N.v("SCALE", massa(N), scala=.8)))
    dipingi(m, L, colore, lambda N: N.attr("setole", uscita="Vector"), normale, rottura=.34, varia=.10, contatto=.02, riempi=1.3, controluce=.75, acceso="#8f5f40", massa=massa)      # il bordo acceso gira attorno alla chioma, non a ogni ciocca


def _felpa(m, L):
    def colore(N, caso):
        c = N.mix(N.mappa(caso, .55, .72), "#879c82", "#7f957d")
        return N.mix(N.m("MULTIPLY", N.attr("coste"), .35), c, "#657c66")
    dipingi(m, L, colore, _riposo((4.2, 4.2, 8.0)), rottura=.26, varia=.07, contatto=.05)


def _legno(m, L, chiaro, scuro):
    passo = (.05, .05, .42)

    def colore(N, caso):
        return N.mix(N.mappa(caso, .50, .72), chiaro, scuro)
    dipingi(m, L, colore, lambda N: N.v("DIVIDE", N.attr("fibra", uscita="Vector"), passo), rottura=.24, varia=.22, contatto=.05)


def _terreno(m, L):
    dipingi(m, L, lambda N, caso: _per(N, _colore_prato(N, N.nodo("ShaderNodeNewGeometry").outputs["Position"]), .86),
            _oggetto((.30, .30, .30)), lambda N: _verso_sole(N, L, .75), rottura=.22, varia=.10, controluce=0)


def _verso_sole(N, L, quanto):
    """Normale quasi puntata al sole: il prato legge l'ombra portata e poco altro, come una sola superficie."""
    g = N.nodo("ShaderNodeNewGeometry").outputs["Normal"]
    return N.v("NORMALIZE", N.v("ADD", N.v("SCALE", g, scala=1 - quanto), tuple(x * quanto for x in L["verso"])))


def _erba(m, L):
    def colore(N, caso):
        h, s = N.attr("quota"), N.attr("seme")
        c = _colore_prato(N, N.attr("radice", True, "Vector"))
        return _per(N, c, N.m("ADD", N.mappa(h, 0, 1, .80, 1.10, liscio=False), N.m("MULTIPLY", N.m("SUBTRACT", s, .5), .26)))
    mezzo = lambda N: (N.attr("seme"), N.attr("tinta", True), .5)
    dipingi(m, L, colore, None, lambda N: N.v("NORMALIZE", L["verso"]), rottura=.10, varia=.14, tocchi=mezzo, controluce=0)


def _foglie(m, L, scura, chiara, lontane):
    """Una foglia, una pennellata: tutta di un tono, deciso dalla massa della chioma e da un po' di caso."""
    seme = lambda N: N.attr("seme")

    def massa(N):
        v = _nel_mondo(N, N.attr("massa", uscita="Vector")) if lontane else N.attr("massa", True, "Vector")
        return N.v("NORMALIZE", v)

    def sole(N):
        return N.m("ADD", N.m("MULTIPLY", N.v("DOT_PRODUCT", massa(N), L["verso"]), .75), N.m("MULTIPLY", N.m("SUBTRACT", seme(N), .5), .55))
    dipingi(m, L, lambda N, caso: N.mix(N.mappa(seme(N), .2, .9), scura, chiara), None, massa, sole, rottura=0, varia=.16,
            tocchi=lambda N: (seme(N), seme(N), .5), controluce=0)


def _luminoso(m, colore, forza):
    from natura import Nodi
    m.node_tree.nodes.clear()
    N = Nodi(m.node_tree)
    N.nodo("ShaderNodeOutputMaterial", N.nodo("ShaderNodeEmission", colore, forza).outputs[0])


def _nuvola(m, L):
    """Stessa nuvola di cielo.py, riletta a pennellate: ogni macchia prende luce e bordo dal suo centro."""
    from natura import Nodi
    im = next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
    m.node_tree.nodes.clear()
    N = Nodi(m.node_tree)
    cartone = N.nodo("ShaderNodeTexCoord").outputs["UV"]
    uv = N.v("MULTIPLY", cartone, (2, 1, 1))
    # due rumori: quello largo piega le macchie, quello fine ne rompe i lati, che altrimenti sul contorno sono tagli dritti
    p = uv
    for scala, forza in ((2.0, .16), (7.0, .08)):
        rumore = N.nodo("ShaderNodeTexNoise", N.v("SCALE", uv, scala=scala)).outputs["Color"]
        p = N.v("ADD", p, N.v("SCALE", N.v("SUBTRACT", rumore, (.5, .5, .5)), scala=forza))
    v = N.nodo("ShaderNodeTexVoronoi", p)
    v.inputs["Scale"].default_value = 13.0
    centro = N.v("DIVIDE", N.mix(.45, v.outputs["Position"], p), (2, 1, 1))
    legge = lambda dove: N.nodo("ShaderNodeSeparateColor", N.nodo("ShaderNodeTexImage", dove, image=im, interpolation="Cubic", extension="CLIP").outputs[0]).outputs
    r, _, b = legge(centro)
    # la sagoma vera pesa per meta': da sole le macchie squadrano i cumuli
    b = N.mix(.5, b, legge(N.v("DIVIDE", p, (2, 1, 1)))[2])
    # la base finisce a pochi centesimi dal lato del cartone: sfuma prima
    y = N.xyz(cartone)[1]
    b = N.m("MULTIPLY", b, N.mappa(N.m("ADD", y, N.m("MULTIPLY", N.m("SUBTRACT", N.xyz(p)[1], y), 1.5)), .02, .10))
    chiara, media, scura = L["nuvole"]
    col = N.mix(N.mappa(r, .10, .22), scura, N.mix(N.mappa(r, .34, .50), media, chiara))
    em = N.nodo("ShaderNodeEmission", col)
    N.nodo("ShaderNodeOutputMaterial", N.nodo("ShaderNodeMixShader", N.mappa(b, .30, .62, 0, .92), N.nodo("ShaderNodeBsdfTransparent").outputs[0], em.outputs[0]).outputs[0])


def _cielo(sc, L, alone):
    """Alla camera un cielo a larghe stesure; a tutto il resto solo il canale blu, piu' forte dall'alto."""
    import bpy
    from natura import Nodi
    w = sc.world = bpy.data.worlds.new("Cielo dipinto")
    w.use_nodes = True
    N = Nodi(w.node_tree)
    fondo = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    d = N.nodo("ShaderNodeTexCoord").outputs["Generated"]
    caso, altro, setole = _tocchi(N, N.v("DIVIDE", d, (.17, .17, .05)))
    z = N.m("MAXIMUM", N.xyz(d)[2], 0.0)
    z = N.m("ADD", z, N.m("MULTIPLY", N.m("ADD", N.m("SUBTRACT", caso, .5), N.m("SUBTRACT", setole, .5)), N.mappa(z, 0, .3, .012, .07)))
    col = N.rampa(z, *L["cielo"])
    k = N.m("POWER", N.m("MAXIMUM", N.v("DOT_PRODUCT", d, L["verso"]), 0.0), 9.0)
    col = N.mix(N.m("MULTIPLY", k, .7), col, L["nebbia"][1])
    if alone:                                            # il sole basso nel quadro: tre stesure concentriche dal bordo rotto
        a = N.m("ADD", N.v("DOT_PRODUCT", d, L["verso"]), N.m("MULTIPLY", N.m("SUBTRACT", altro, .5), .006))
        for coseno, c in ((.955, "#f4cd8a"), (.975, "#f7d79c"), (.989, "#fae3b3"), (.9965, "#fdefcb"), (.9992, "#fffaea")):
            col = N.mix(N.mappa(a, coseno - .004 * (1 - coseno) / .02, coseno + .004 * (1 - coseno) / .02, 0, .8), col, c)
    camera = N.nodo("ShaderNodeLightPath").outputs["Is Camera Ray"]
    blu = N.vet(0.0, 0.0, N.mappa(N.xyz(d)[2], -.6, .8, .05, 1.5, liscio=False))
    N.metti(fondo.inputs[0], N.mix(camera, blu, col))
    fondo.inputs[1].default_value = 1.0


# --- forme ------------------------------------------------------------------

def ciocche(r, testa):
    """I ricci come nastri pieni: la forma e' quella di ricci.py (assi, eliche, sezioni), ma ogni ciocca e' un solo corpo a punta."""
    import bl
    from geo import gradino
    from leonardo import _metri
    from ricci import NG
    H, E, B, K = (x[:, ::2] for x in r._ciocche(r.assi))
    n, k, _ = H.shape
    t = np.linspace(0, 1, NG)[::2]
    lati = 12
    a = np.arange(lati) / lati * 2 * np.pi
    g = r.g
    dentro = np.arange(n) >= r.n
    # la punta: larga fin quasi alla fine, poi si chiude in fretta, come una pennellata
    chiude = (.62 + .38 * gradino(t, 0, .3)) * np.sqrt(np.clip(1 - np.clip((t - .55) / .45, 0, 1) ** 2, .0008, 1))
    x = np.cos(a)[None, None] * (g["spesso"][:, None] * chiude)[..., None]
    y = np.sin(a)[None, None] * (1.12 * g["largo"][:, None] * chiude)[..., None]
    piega = np.maximum(x * K[..., :1] + y * K[..., 1:], 0)
    stringe = 1 / np.sqrt(1 + (piega / .8) ** 2)
    P = H[:, :, None] + (E[:, :, None] * x[..., None] + B[:, :, None] * y[..., None]) * stringe[..., None]
    forma = P.shape
    P = r._fuori(r._fuori(P.reshape(-1, 3), .30), .30)
    _, massa = r.cranio(P)
    s = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(H, axis=1), axis=2), 1)], 1)
    i, j, q = np.arange(n)[:, None, None], np.arange(k - 1)[None, :, None], np.arange(lati)[None, None]
    v = lambda j, q: i * k * lati + j * lati + q % lati
    F = np.stack(np.broadcast_arrays(v(j, q), v(j, q + 1), v(j + 1, q + 1), v(j + 1, q)), -1).reshape(-1, 4)
    # una ciocca che passa per l'orecchio uscirebbe dalla conca: li' le facce si tolgono
    w = P.reshape(-1, 3)
    vicino = np.flatnonzero((np.abs(w[:, 0]) > 6.5) & (w[:, 2] < 2) & (w[:, 1] > -2) & (w[:, 1] < 8))
    fora = np.zeros(len(w), bool)
    fora[vicino] = np.minimum(testa._sdf_orecchio(w[vicino], 1), testa._sdf_orecchio(w[vicino], -1)) < .55
    F = F[~fora[F].any(1)]
    ob = bl.mesh("ricci", _metri(P), F)
    # le setole corrono lungo la ciocca; ogni ciocca ha le sue
    larga = np.broadcast_to((1.6 * np.abs(np.sin(a / 2)))[None, None], forma[:3])
    setole = np.stack([larga, np.broadcast_to((np.arange(n) * 3.7)[:, None, None], forma[:3]), np.broadcast_to(s[..., None] / 3.2, forma[:3])], -1)
    caso = np.random.default_rng(3).random(n) * .35 - .25 * dentro
    for nome, tipo, dati in (("setole", "FLOAT_VECTOR", setole), ("massa", "FLOAT_VECTOR", massa), ("radice", "FLOAT_VECTOR", _metri(np.repeat(r.assi[:, 0], k * lati, 0))),
                             ("tinta", "FLOAT", np.repeat(caso, k * lati)), ("lungo", "FLOAT", np.tile(np.repeat(t, lati), n))):
        ob.data.attributes.new(nome, tipo, "POINT").data.foreach_set("vector" if "V" in tipo else "value", np.asarray(dati, np.float32).ravel())
    import bpy
    ob.data.materials.append(bpy.data.materials.new("Ciocche"))
    return dict(mossi=ob)


def vento_nelle_ciocche(forza, verso):
    """La stessa piega di storyboard.vento_nei_ricci, sui nastri."""
    import bpy
    from natura import fbm
    d = bpy.data.objects["ricci"].data
    n = len(d.vertices)
    P, R, u = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n, np.float32)
    d.vertices.foreach_get("co", P)
    d.attributes["radice"].data.foreach_get("vector", R)
    d.attributes["lungo"].data.foreach_get("value", u)
    R = R.reshape(-1, 3)
    onda = .8 + .9 * fbm(R[:, 0] * 22, R[:, 1] * 22, R[:, 2] * 22, 2, seme=5)
    d.vertices.foreach_set("co", (P.reshape(-1, 3) + (forza * u ** 1.4 * onda)[:, None] * np.array(verso)).astype(np.float32).ravel())
    d.update()


def _punti(ob):
    P = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", P)
    return P.reshape(-1, 3)


def _per_istanza(ob, nome, v):
    """Attributo di ogni punto di una semina: arriva allo shader dell'istanza."""
    ob.data.attributes.new(nome, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(v, np.float32).ravel())


def _dirada(ob, tieni, ingrandisci, rng):
    import bmesh
    n = len(ob.data.vertices)
    via = rng.random(n) > tieni
    m = np.empty(n * 3, np.float32)
    ob.data.attributes["misura"].data.foreach_get("vector", m)
    ob.data.attributes["misura"].data.foreach_set("vector", (m.reshape(-1, 3) * np.array(ingrandisci, np.float32)).ravel())
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(via)], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def _scambia(ob, M, materiali):
    """Nuova mesh al posto della vecchia: le istanze la seguono."""
    import bpy
    x = M.oggetto("x", materiali, collega=False)
    ob.data = x.data
    bpy.data.objects.remove(x)


def _tocco(rng, C, D, U, misura, largo=.62):
    """Pennellate ovali e un po' storte, una per riga di C (centro), D (verso) e U (fuori). Sei vertici, due facce."""
    n = len(C)
    D = D / np.linalg.norm(D, axis=1, keepdims=True)
    W = np.cross(D, U)
    W /= np.linalg.norm(W, axis=1, keepdims=True) + 1e-9
    U = np.cross(W, D)
    u = np.array([-.5, -.22, .24, .5, .20, -.26])
    w = np.array([0, .5, .42, .02, -.5, -.40]) * largo
    V = C[:, None] + misura[:, None, None] * ((u + rng.normal(0, .05, (n, 6)))[..., None] * D[:, None] + (w * rng.uniform(.75, 1.2, (n, 6)))[..., None] * W[:, None]
                                              - (.5 * u ** 2)[None, :, None] * U[:, None])
    o = np.arange(n)[:, None] * 6
    return V.reshape(-1, 3), np.concatenate([o + [0, 1, 2, 5], o + [5, 2, 3, 4]])


def semplifica():
    """Ciuffi, fiori e foglie: meno pezzi, piu' grandi. I punti dove crescono restano quelli del film."""
    import bpy
    import parco
    from natura import Maglia
    ob = bpy.data.objects
    rng = np.random.default_rng(12)
    for nome in ("Peluria", "Sassi", "menisco_sx", "menisco_dx", "ciglia_sx", "ciglia_dx", "peli_ribelli_sx", "peli_ribelli_dx", "sopracciglio_sx", "sopracciglio_dx", "occhio_sx", "occhio_dx"):
        if nome in ob:
            ob[nome].hide_render = True
    for o in ob:
        if o.name.startswith("Ciuffi."):
            i = int(o.name[-3:])
            alto = i in range(9, 14)
            V, F, at = parco._fili(rng, 5 if alto else 7, .06, .12 if alto else .064, .021, .62 if alto else .5, 0, 4)
            _scambia(o, Maglia().aggiungi(V, F, **at), o.data.materials[:])
        elif o.name.startswith("Zolle."):
            V, F, at = parco._fili(rng, 16, .34, .17, .05, .6, 0, 3)
            _scambia(o, Maglia().aggiungi(V, F, **at), o.data.materials[:])
        elif o.name.startswith("Rametti"):
            piccolo, n = "cespuglio" in o.name, 5
            C = np.c_[rng.normal(0, .05, (n, 2)), rng.uniform(.04, .28, n)] * (.6 if piccolo else 1)
            D = np.c_[rng.normal(0, 1, (n, 2)), rng.uniform(-.3, .9, n)]
            V, F = _tocco(rng, C, D, rng.normal(0, 1, (n, 3)), rng.uniform(.10, .20, n) * (.6 if piccolo else 1))
            _scambia(o, Maglia().aggiungi(V, F, 0, seme=np.repeat(rng.random(n), 6)), o.data.materials[:])
        elif o.name.startswith("Alberi lontani."):
            _albero_lontano(o, rng)
    for nome, tieni, k in (("Prato", .75, (1.25, 1.25, 1)), ("Prato esterno", .6, (1.2, 1.2, 1)), ("Fiori", .55, (1.2, 1.2, 1))):
        _dirada(ob[nome], tieni, k, rng)
    for nome in ("Prato", "Prato esterno"):
        _per_istanza(ob[nome], "radice", _punti(ob[nome]))
    for o in ob:                                         # verso della massa: dal centro della chioma in fuori, con le gobbe
        if o.name.endswith("chioma") or o.name.startswith("Cespuglio "):
            P = _punti(o)
            _per_istanza(o, "massa", _massa(P, P.mean(0)))


def _massa(P, centro):
    from natura import fbm
    v = (P - centro) / (np.ptp(P, axis=0) + 1e-6)
    v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-6
    q = P / (np.ptp(P) / 7)
    v += .75 * np.stack([fbm(*q.T, 2, seme=80 + i) for i in range(3)], 1)
    return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6)


def _albero_lontano(o, rng):
    """Una foglia ogni sette, molto piu' grande; il legno resta."""
    from natura import Maglia
    me = o.data
    quale, inizio, tot = (np.empty(len(me.polygons), np.int32) for _ in range(3))
    me.polygons.foreach_get("material_index", quale)
    me.polygons.foreach_get("loop_start", inizio)
    me.polygons.foreach_get("loop_total", tot)
    giri = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", giri)
    P = _punti(o)
    M = Maglia()
    for k in np.unique(tot[quale > 0]):
        s = np.flatnonzero((quale > 0) & (tot == k))
        F = giri[inizio[s][:, None] + np.arange(k)]
        u, G = np.unique(F, return_inverse=True)
        M.aggiungi(P[u], G.reshape(F.shape), 1, seme=0.0, massa=np.zeros((len(u), 3)))
    foglie = giri[inizio[np.flatnonzero(quale == 0)]]
    foglie = foglie[rng.random(len(foglie)) < 1 / 7]
    C = P[foglie]
    m = _massa(C, C.mean(0))
    V, F = _tocco(rng, C, rng.normal(0, 1, C.shape), m + rng.normal(0, .5, C.shape), rng.uniform(.35, .75, len(C)))
    M.aggiungi(V, F, 0, seme=np.repeat(rng.random(len(C)), 6), massa=np.repeat(m, 6, 0))
    _scambia(o, M, me.materials[:])


# --- tutto insieme ----------------------------------------------------------

def prima():
    """Da chiamare prima di costruire: i ricci nascono gia' pieni e la felpa senza peluria."""
    import ricci
    import storyboard
    import leonardo
    import vestiti
    storyboard.prepara()
    ricci.costruisci = lambda r: ciocche(r, leonardo.testa_pronta()[0])
    vestiti._peluria = lambda *a, **k: None
    storyboard.vento_nei_ricci = vento_nelle_ciocche


def trasforma(sc, luce, spp):
    """Dalla scena montata a quella dipinta: forme, lampade che misurano, materiali, cielo, motore."""
    import bpy
    import leonardo
    import pelle
    ob = bpy.data.objects
    sole = ob["Sole"]
    from mathutils import Vector
    L = dict(LUCI[luce], verso=tuple((sole.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()))
    semplifica()

    giro = ob["Riempi viso"].matrix_world.to_euler() if "Riempi viso" in ob else None
    for o in list(ob):
        if o.type == "LIGHT" and o is not sole:
            ob.remove(o)
    sole.light_linking.receiver_collection = None
    # col sole basso ciuffi e fiori si farebbero ombra a vicenda e il prato resterebbe tutto spento
    senza = sole.light_linking.blocker_collection = bpy.data.collections.new("Senza ombra")
    for o in ob:
        if o.name in ("Prato", "Prato esterno", "Fiori", "Polline", "Petali"):
            senza.objects.link(o)
    for x in senza.collection_objects:
        x.light_linking.link_state = "EXCLUDE"
    sole.data.color, sole.data.energy, sole.data.angle = (1, 0, 0), math.pi, math.radians(.6)
    if giro:
        r = ob.new("Riempi", bpy.data.lights.new("Riempi", "SUN"))
        sc.collection.objects.link(r)
        r.rotation_euler, r.data.color, r.data.energy, r.data.use_shadow = giro, (0, 1, 0), math.pi, False

    p = leonardo.testa_pronta()[0].p
    if "testa" in ob:
        for l, _ in pelle.LATI:
            pelle._ombra_palpebra(ob["cornea_" + l], ob["testa"], l)
    for m in bpy.data.materials:
        n = m.name
        if not m.users or not m.node_tree and n != "Ciocche":
            continue
        if n.startswith("Pelle") or n.startswith("Unghie"):
            _pelle(m, L, p) if n.startswith("Pelle") else dipingi(m, L, lambda N, c: N.mix(.45, N.attr("p_colore", uscita="Color"), "#f0c3a4"), _oggetto((.01, .01, .01)), varia=0, caldo=True)
        elif n.startswith("Pellicola"):
            _occhio(m, L, p)
        elif n == "Ciocche":
            _capelli(m, L)
        elif n.startswith("Felpa"):
            _felpa(m, L)
        elif n in LEGNO:
            _legno(m, L, *LEGNO[n])
        elif n == "Terreno":
            _terreno(m, L)
        elif n == "Anticaduta":
            dipingi(m, L, _due("#c6b189", "#b39c74"), _oggetto((.42, .26, .3)), lambda N: _verso_sole(N, L, .8), rottura=.2, varia=.16)
        elif n.startswith("Erba"):
            _erba(m, L)
        elif n in FOGLIE:
            _foglie(m, L, *FOGLIE[n], n == "Foglie lontane")
        elif n == "Steli":                               # del colore del prato in luce, o sembrano fili di ferro
            dipingi(m, L, lambda N, c: N.mix(.5, "#7d9048", "#8b954f"), None, lambda N: N.v("NORMALIZE", L["verso"]), rottura=0, varia=0, controluce=0, tocchi=lambda N: (.5, .5, .5))
        elif n == "Polline":
            _luminoso(m, "#ffe2a6", 1.0)
        elif n.startswith("Nuvola"):
            _nuvola(m, L)
        else:
            nome = next((k for k in TINTE if n.startswith(k)), None)
            if nome is None:
                print("  senza tinta:", n, flush=True)
                continue
            a, b, passo = TINTE[nome]
            stoffa = nome in ("Twill", "Tela", "Gomma", "Fettuccia", "Maglia dei calzini", "Righe")
            dipingi(m, L, _due(a, b), (_riposo if stoffa else _oggetto)(passo), rottura=.20 if stoffa else .28, contatto=.04 if stoffa else 0)
    _cielo(sc, L, luce == "oro")

    sc.render.engine = "BLENDER_EEVEE"
    e = sc.eevee
    e.taa_render_samples = spp
    e.use_shadows, e.use_raytracing = True, False
    e.shadow_pool_size = "512"
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"      # i colori sono gia' quelli del quadro
    sc.view_settings.exposure = 0
    sc.camera.data.dof.aperture_fstop *= 2.2             # il fondale e' dipinto: si deve vedere


def monta(nome, opz):
    """Come storyboard.main fino al render: scena del film nella posa della tavola, gia' trasformata."""
    import bpy
    import bozze
    t = bozze.SCENE[nome]
    r = bozze.monta(nome, opz)
    sc, cam, ob, te, alt, s, c = r
    if "libera" in t and "in_piedi" in t:
        alt["perno"].rotation_euler = [math.radians(g) for g in (t["perno"][0], 0, t["perno"][1])]
    if "ricci" in t:
        vento_nelle_ciocche(*t["ricci"])
    bpy.context.view_layer.update()
    trasforma(sc, luce_di(nome), int(opz.get("spp", 32)))
    return r


def luce_di(nome):
    import bozze
    import lookdev_parco
    import parco
    t = bozze.SCENE[nome]
    return t["luce"] if "luce" in t else parco.CAMERE[t["camera"]]["luce"] if "camera" in t else lookdev_parco.VISTE[t["vista"]][0]


def movimento(opz):
    """Scena 5D: dodici fotogrammi consecutivi del film a partire dall'apice, con la discesa che accelera fino a oltre un grado a fotogramma."""
    import bl
    import bozze
    import storyboard
    import tavole
    sc, cam, ob, te, alt, s, c = monta("5D", {**opz, "w": opz.get("w", 960)})

    def gira():
        for i in range(12):
            bozze.posa(ob, alt, s, c, 1 + math.cos(2 * math.pi * i / tavole.T))
            bl.render(sc, f"mov_{i:02d}", DOVE)
    storyboard.in_esclusiva(gira)


def consegna():
    """Fuori da Blender: le PNG in JPG, qualita' 92."""
    from PIL import Image
    from lookdev_corpo import ROOT
    os.makedirs(f"{ROOT}/{CONSEGNE}", exist_ok=True)
    for n in TAVOLE:
        Image.open(f"{ROOT}/{DOVE}/{n}.png").convert("RGB").save(f"{ROOT}/{CONSEGNE}/{n}.jpg", quality=92)


def filmato():
    """Andata e ritorno, quattro volte, a 24 fotogrammi al secondo."""
    import subprocess
    from lookdev_corpo import ROOT
    giro = [*range(12), *range(10, 0, -1)] * 4
    lista = f"{ROOT}/{DOVE}/mov.txt"
    with open(lista, "w") as f:
        f.writelines(f"file 'mov_{i:02d}.png'\nduration {1 / 24}\n" for i in giro)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", lista, "-r", "24", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
                    "-vf", "scale=960:-2", "-movflags", "+faststart", f"{ROOT}/{CONSEGNE}/movimento.mp4"], check=True)


def main(arg):
    import bl
    import storyboard
    opz = {"w": 1600, "spp": 32, **dict(a.split("=", 1) for a in arg if "=" in a)}
    prima()
    if "movimento" in arg:
        return movimento({k: v for k, v in opz.items() if k != "w"})
    for n in [a for a in arg if a in TAVOLE] or TAVOLE:
        sc = monta(TAVOLE[n], opz)[0]
        storyboard.in_esclusiva(lambda: bl.render(sc, n + opz.get("suff", ""), DOVE))


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    else:
        {"consegna": consegna, "filmato": filmato}[sys.argv[1]]()
