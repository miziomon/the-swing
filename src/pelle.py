"""Materiali definitivi di Leonardo: pelle, occhi, ciglia, sopracciglia, denti, unghie. Tutto procedurale.

    ob = leonardo.costruisci(); espressioni.prepara(ob)
    pelle.testa(ob)                    # dopo prepara, se c'e': cosi' trova anche denti, gengive e lingua
    pelle.corpo(ob_corpo)              # il dizionario di corpo.costruisci(): pelle e unghie
    pelle.riempi_viso(ob, camera, "oro")   # la luce morbida sul viso, con un livello per ogni luce del parco
    pelle.luce_occhi(ob, camera)       # il riflesso negli occhi; da rifare quando cambiano inquadratura o sguardo

Le macchie larghe (rossore, labbra, palpebre) sono colori per vertice calcolati qui; lentiggini, neo e grana stanno nello
shader e leggono la posizione a riposo in centimetri veri, quindi non scivolano quando il viso si muove e hanno la stessa
misura sulla testa, ingrandita in montaggio, e sul corpo.

Attributi scritti sulla pelle: p_riposo (posizione), p_colore, p_dati (lucida, subsurface, lentiggini, umida).
"""
import os

import bpy
import numpy as np

import bl
import leonardo
from geo import *
from natura import Nodi, fbm

LATI = (("sx", 1), ("dx", -1))
SCALA = 1.3                                # quanto corpo.py ingrandisce la testa in montaggio
NEO = (5.95, -3.75)                        # x e z in cm della testa: sotto l'occhio, verso lo zigomo
RIEMPI = {                                 # colore e livello (W/m2 sul viso) per ogni luce di parco.LUCI
    "giorno": ("#f4eee4", 0.35), "ombra": ("#fbeedd", 1.4), "ritmo": ("#eef0ea", 1.2), "oro": ("#dcebf2", 1.1)}
SSS = dict(scala=0.0040, raggio=(1.0, 0.36, 0.20))      # metri: cammino medio nel rosso, poi verde e blu in proporzione
COLORI = dict(
    base="#eb9d72", chiara="#efb28a", fredda="#dfa482", rossa="#d85c3a", labbra="#c4584a", riga="#7d322b", bocca="#5c1f1c", gola="#8a3a30",
    rima="#d58474", ciglia="#4a2a20", cuoio="#2a1a14", ombra_ciglio="#8a5a41", narice="#4e1f18", neo="#4a281b", lentiggine="#ad4a2b")


def _rgb(h):
    return np.array(bl.rgb(h)[:3])


def _verso(C, colore, peso):
    C += (_rgb(COLORI[colore]) - C) * np.clip(peso, 0, 1)[:, None]


def _macchie(P, passo, seme):
    """Rumore morbido attorno a 1: il rossore non e' mai una macchia tonda."""
    return 1 + fbm(P[:, 0] / passo, P[:, 1] / passo, P[:, 2] / passo, 3, 0.55, seme)


# --- mappe della testa -------------------------------------------------------------------------------
def mappe_testa(t, capelli=True):
    """Colore (n, 3) e dati (n, 4) = lucida, subsurface, densita' delle lentiggini, umida. Coordinate a riposo in cm."""
    V = t.V
    x, y, z = V.T
    ax, n = np.abs(x), len(V)
    davanti = gradino(-y, 1.0, 5.5)
    C = np.tile(_rgb(COLORI["base"]), (n, 1))
    lucida, sss, lenti, umida = np.zeros(n), np.ones(n), np.zeros(n), np.zeros(n)

    # tinta di fondo: fronte piu' chiara, contorno della mandibola appena piu' freddo, mai uniforme
    _verso(C, "chiara", 0.45 * davanti * gradino(z, 0.0, 5.0))
    _verso(C, "fredda", 0.30 * gradino(-z, 6.5, 9.5))
    C *= (0.985 + 0.05 * (_macchie(V, 3.1, 5) - 1))[:, None]

    # attorno agli occhi la pelle e' sottile: piu' chiara e fredda sotto, un velo rosato sulla palpebra di sopra
    for _, s in LATI:
        m = np.flatnonzero(np.linalg.norm(V - t.E[s], axis=1) < 7)
        a = t._ang(V[m], s)
        fuori = np.hypot(a[:, 0] / 50, a[:, 1] / np.where(a[:, 1] > 0, 30, 52))
        dist = np.linalg.norm(V[m] - t.E[s], axis=1)              # in cm: in gradi le sfumature lontane dall'occhio si strizzano
        alone = (1 - gradino(dist, 2.9, 5.4)) * gradino(-V[m, 1], 2, 5)
        k = np.zeros(n)
        k[m] = alone * (0.55 - 0.40 * gradino(a[:, 1], -30, 25))
        _verso(C, "fredda", k)
        k[m] = alone * gradino(a[:, 1], 0, 25) * 0.17 + 0.16 * alone * gradino(np.abs(a[:, 0]), 38, 58) * campana(a[:, 1] + 5, 25)
        _verso(C, "rossa", k)
        lucida[m] = np.maximum(lucida[m], 0.5 * alone * gradino(a[:, 1], 5, 28) * gradino(fuori, 1.2, 1.5))
        sss[m] = 1 - 0.86 * (1 - gradino(dist, 3.7, 5.6)) * gradino(-V[m, 1], 2, 5)

    # rossore: guance basse e larghe, naso leggero, un'ombra sul mento
    r = 1 + 0.65 * (_macchie(V, 1.9, 11) * 0.75 + _macchie(V, 0.8, 12) * 0.25 - 1)
    guance = np.exp(-((ax - 6.2) / 2.5) ** 2 - ((z + 4.0 + 0.12 * (ax - 6.0)) / 1.75) ** 2) * davanti
    naso = np.exp(-(np.linalg.norm((V - [0, -11.2, -2.75]) / [1.75, 1.8, 1.35], axis=1)) ** 2)
    ponte = np.exp(-(x / 3.4) ** 2 - ((z + 1.9) / 1.0) ** 2) * davanti
    mento = np.exp(-(x / 1.8) ** 2 - ((z + 8.4) / 0.9) ** 2) * davanti
    _verso(C, "rossa", 0.70 * guance * r + 0.62 * naso * (0.6 + 0.4 * r) + 0.10 * ponte * r + 0.12 * mento * r
           + 0.17 * davanti * campana(x, 3.8) * campana(z + 5.0, 1.6))
    lucida = np.maximum(lucida, 0.9 * naso)
    lucida = np.maximum(lucida, 0.30 * davanti * campana(x, 3.0) * gradino(z, 3.0, 5.5))
    lenti = np.clip(1.25 * np.maximum(1.0 * np.exp(-((ax - 4.7) / 2.0) ** 2 - ((z + 3.5) / 1.0) ** 2), 0.95 * np.exp(-(x / 1.7) ** 2 - ((z + 1.4) / 0.9) ** 2)), 0, 1) * gradino(-y, 4.5, 7.5)
    lenti *= lenti > 0.3

    # orecchie: sangue vicino alla superficie, di piu' sull'orlo e nella conca
    for _, s in LATI:
        I = t.toppe["orecchio", s][0]
        k = np.zeros(n)
        k[I] = (np.interp(np.arange(len(I)), [0, 6, 15, 20, 26, 33], [0, 0.10, 0.20, 0.13, 0.18, 0.24]))[:, None]
        # sottili: con il cammino pieno in controluce diventano lampadine; la conca meno dell'orlo, che e' il primo a prendere luce
        sss[I] = np.interp(np.arange(len(I)), [0, 7, 18, 26, 33], [1, 0.10, 0.10, 0.06, 0.055])[:, None]
        _verso(C, "rossa", k * (0.65 + 0.35 * r))

    # labbra: il bordo sfuma nella pelle, agli angoli il colore si perde
    L = t.p["bocca_l"]
    d = z - t._bocca_z(np.clip(x, -1.2 * L, 1.2 * L))
    u = np.clip(ax / (1.02 * L), 0, 1)
    pieno = np.sqrt(1 - u ** 2)
    alto = 0.36 * pieno * (1 - 0.18 * campana(x, 0.28))                 # l'arco di Cupido
    labbro = np.where(d > 0, 1 - gradino(d, 0.35 * alto, 1.25 * alto + 0.10), 1 - gradino(-d, 0.45 * 0.48 * pieno, 1.2 * 0.48 * pieno + 0.12))
    labbro = labbro * gradino(pieno, 0.05, 0.6) * davanti * (ax < 1.05 * L)
    _verso(C, "labbra", 0.66 * labbro * (0.75 + 0.25 * r))
    lucida = np.maximum(lucida, 0.7 * labbro)
    I = t.toppe["bocca", 0][0]
    k = np.zeros(n)
    for riga, w in ((14, .12), (15, .35), (16, .75), (17, 1.0)):
        k[I[riga]] = w
    _verso(C, "riga", k * 0.8)
    sss = np.minimum(sss, 1 - 0.55 * davanti * campana(d, 0.55) * (1 - gradino(ax, L, 1.5 * L)))
    k[:] = 0
    k[I[17:]] = np.array([0.55, 0.9, 1, 1, 1])[:, None]
    _verso(C, "bocca", k)
    umida[I[17:]] = 0.6
    sss[I[18:]] = 0.15                 # le pareti interne sono a contatto: con il subsurface pieno la luce passerebbe da una all'altra

    # narici: rosso scuro, non nero
    narici = (tubo(np.c_[np.sqrt(x * x + 0.12), y, z], leonardo.NARICE, np.array(leonardo.NARICE_R) + 0.13) < 0) * gradino(z - 0.4 * y, 0.55, 0.95)
    _verso(C, "narice", 0.95 * narici)
    sss *= 1 - 0.7 * narici
    sss *= 1 - 0.5 * naso * gradino(-z, 2.9, 3.9)

    # bordo delle palpebre: roseo e umido sotto; sopra scuro alla radice delle ciglia, come nel concept
    for _, s in LATI:
        I, th = t.toppe["occhio", s]
        su = gradino(np.sin(th), -0.02, 0.40)
        angolo = 1 - 0.75 * gradino(-np.cos(th), 0.55, 0.98)
        k = np.zeros(n)
        for riga, w in ((11, .10), (12, .25), (13, .45), (14, .65), (15, .8), (16, .9), (17, 1), (18, 1), (19, 1), (20, 1), (21, 1), (22, 1), (23, 1)):
            k[I[riga]] = w
        _verso(C, "rima", k * 0.8)
        k[:] = 0
        for riga, w in ((11, .12), (12, .35), (13, .75), (14, 1), (15, 1), (16, 1), (17, .9), (18, .6)):
            k[I[riga]] = w * su * angolo
        _verso(C, "ciglia", k * 0.9)
        for riga, w in ((16, .4), (17, .9), (18, 1), (19, 1), (20, 1)):
            umida[I[riga]] = np.maximum(umida[I[riga]], w * (1 - su))
        sss[I[14:]] = 0.12

    # sotto le sopracciglia la pelle e' un po' piu' scura: toglie l'effetto di pelo incollato su un viso pulito
    for l, s in LATI:
        arco = np.c_[curva(leonardo.arco_ciglio(t.p["ciglio_" + l]), 60), np.zeros(60)]
        m = np.flatnonzero(davanti * (x * s > 1) * (z > 0) * (z < 6))
        q = np.c_[s * x[m], z[m], np.zeros(len(m))]
        k = np.zeros(n)
        k[m] = 0.42 * campana(np.maximum(tubo(q, arco, np.interp(np.linspace(0, 1, 60), [0, .1, .4, .8, 1], [.02, .16, .20, .10, 0])), 0), 0.22)
        k[t.toppe["occhio", s][0][2:]] *= 0.3            # battendo le ciglia questa parte scende e la macchia si vedrebbe
        _verso(C, "ombra_ciglio", k)

    if capelli:
        import ricci
        m = gradino(ricci.attaccatura(V), 0.1, 1.6) * (z > -9)
        for _, s in LATI:
            m[t.toppe["orecchio", s][0][2:]] = 0
        _verso(C, "cuoio", m)
        sss *= 1 - gradino(m, 0, 0.4)            # la luce rossa filtrerebbe lungo tutta l'attaccatura
        lucida *= 1 - m
    return C, np.stack([lucida, sss, lenti, umida], 1)


# --- mappe del corpo ---------------------------------------------------------------------------------
def mappe_corpo(V, N, lato):
    """Come mappe_testa, per i vertici del lato sinistro specchiati: V e N sempre con x positivo, `lato` = +1 o -1."""
    import corpo as c
    n = len(V)
    C = np.tile(_rgb(COLORI["base"]), (n, 1))
    W = V * np.stack([lato, np.ones(n), np.ones(n)], 1)          # il caso non e' specchiato: i due lati sono diversi
    C *= (0.985 + 0.05 * (_macchie(W, 4.0, 5) - 1))[:, None]
    _verso(C, "chiara", 0.20 * gradino(_macchie(W, 7.0, 6), 0.8, 1.4))
    _verso(C, "fredda", 0.30 * gradino(V[:, 2], 68, 74) * (V[:, 0] < 6))              # il collo come sotto il mento
    r = _macchie(W, 1.6, 11)
    k = np.zeros(n)

    def giuntura(p, verso, raggio, peso):
        d = np.linalg.norm(V - p, axis=1)
        k[:] = np.maximum(k, peso * campana(d, raggio) * gradino(N @ np.asarray(verso, float), -0.15, 0.6))
    for nome in c.NOMI_DITA:
        for j, (raggio, peso) in enumerate(((1.15, 0.42), (0.95, 0.40), (0.80, 0.30))):
            a, b, _, B = c.OSSA[f"{nome}_{j + 1}"]
            giuntura(a + 0.6 * B[2], B[2], raggio, peso)
        k[:] = np.maximum(k, 0.34 * campana(np.linalg.norm(V - b, axis=1), 1.25))                       # polpastrelli
    mano = gradino(-np.linalg.norm(V - (c.POLSO + 5 * c.MANO_D), axis=1), -7.5, -5.0)
    k[:] = np.maximum(k, 0.24 * mano * gradino(-(N @ c.MANO_N), 0.1, 0.8))                               # palmo
    giuntura(c.GOMITO + [0.5, 1.8, -0.6], (0.35, 0.9, -0.2), 2.6, 0.42)
    giuntura(c.GINOCCHIO + [0, -2.8, 0.4], (0, -1, 0), 2.9, 0.40)
    _verso(C, "rossa", k * (0.45 + 0.55 * r))
    return C, np.stack([0.25 * k, np.ones(n), np.zeros(n), np.zeros(n)], 1)


# --- shader della pelle ------------------------------------------------------------------------------
def materiale_pelle(neo=None, sottile=False):
    """`sottile`: le orecchie, dove la luce deve attraversare. Li' il subsurface e' tracciato davvero; altrove basta la
    diffusione di superficie, che a parita' di aspetto costa la meta' del tempo."""
    m = bpy.data.materials.new("Pelle sottile" if sottile else "Pelle")
    m.use_nodes = True
    N = Nodi(m.node_tree)
    b = m.node_tree.nodes["Principled BSDF"]
    P = N.attr("p_riposo", uscita="Vector")
    dati = N.nodo("ShaderNodeAttribute", attribute_name="p_dati")
    lucida, sss, lenti = N.xyz(dati.outputs["Vector"])
    umida = dati.outputs["Alpha"]

    chiazze = N.rum(P, 1.3, 3.0, 0.6)
    col = N.mix(1.0, N.attr("p_colore", uscita="Color"), N.mix(N.mappa(chiazze, 0.3, 0.7), "#fcf6f4", "#ffffff"), "MULTIPLY")
    # lentiggini: una cella ogni 6 mm, accesa di rado; la grandezza cambia da una all'altra
    px, _, pz = N.xyz(P)
    vor = N.nodo("ShaderNodeTexVoronoi", N.vet(px, pz, 0.0), voronoi_dimensions="2D")      # viste di fronte: servono solo sul viso
    vor.inputs["Scale"].default_value = 1.55
    caso = N.nodo("ShaderNodeSeparateColor", vor.outputs["Color"]).outputs
    accesa = N.m("LESS_THAN", caso[0], N.m("MULTIPLY", lenti, 0.46))
    raggio = N.mappa(caso[1], 0, 1, 0.085, 0.165, liscio=False)
    bordo = N.m("ADD", vor.outputs["Distance"], N.m("MULTIPLY", N.m("SUBTRACT", N.rum(P, 9.0, 3.0), 0.5), 0.22))
    macchia = N.m("MULTIPLY", N.m("SUBTRACT", 1.0, N.mappa(N.m("DIVIDE", bordo, raggio), 0.15, 1.05)), accesa)
    col = N.mix(N.m("MULTIPLY", macchia, N.mappa(caso[2], 0, 1, 0.35, 0.75)), col, COLORI["lentiggine"])
    altezza = N.rum(P, 9.0, 3.0, 0.65)
    if neo is not None:
        d = N.v("DISTANCE", N.v("ADD", P, N.v("SCALE", N.vet(altezza, altezza, altezza), scala=0.02)), tuple(np.asarray(neo) + 0.01))
        k = N.m("SUBTRACT", 1.0, N.mappa(d, 0.055, 0.125))
        col = N.mix(N.m("MULTIPLY", k, 0.9), col, COLORI["neo"])
        altezza = N.m("ADD", altezza, N.m("MULTIPLY", k, 1.5))
    N.metti(b.inputs["Base Color"], col)

    b.subsurface_method = "RANDOM_WALK" if sottile else "BURLEY"
    # dove la pelle e' un foglio (palpebre, labbra) si accorcia il cammino: passando dall'altra parte il rosso si perde
    N.metti(b.inputs["Subsurface Weight"], N.mappa(sss, 0.0, 0.10))
    N.metti(b.inputs["Subsurface Scale"], N.m("MULTIPLY", sss, SSS["scala"]))
    r = SSS["raggio"]                      # nei fogli sottili passa anche un po' di verde: in controluce arancio, non rosso puro
    N.metti(b.inputs["Subsurface Radius"], N.v("ADD", (r[0], r[1], r[2]), N.v("SCALE", (0.0, 0.50 if sottile else 0.34, 0.16 if sottile else 0.10), scala=N.mappa(sss, 0.6, 0.2))))
    rug = N.m("ADD", N.mappa(lucida, 0, 1, 0.56, 0.38, liscio=False), N.m("MULTIPLY", N.m("SUBTRACT", N.rum(P, 5.0, 3.0), 0.5), 0.16))
    N.metti(b.inputs["Roughness"], N.mappa(umida, 0, 1, rug, 0.12, liscio=False))
    b.inputs["Specular IOR Level"].default_value = 0.42
    N.metti(b.inputs["Coat Weight"], N.m("MAXIMUM", umida, N.m("MULTIPLY", lucida, 0.18)))
    N.metti(b.inputs["Coat Roughness"], N.mappa(umida, 0, 1, 0.26, 0.06, liscio=False))
    # la peluria finissima dei bambini: un velo chiaro solo di taglio
    b.inputs["Sheen Weight"].default_value = 0.04
    b.inputs["Sheen Roughness"].default_value = 0.35
    b.inputs["Sheen Tint"].default_value = bl.rgb("#ffe2cc")
    pori = N.m("ADD", N.m("MULTIPLY", altezza, 0.7), N.m("MULTIPLY", N.rum(P, 26.0, 2.0), 0.5))
    N.metti(b.inputs["Normal"], N.rilievo(pori, 0.35, 0.00022))
    return m


def _scrivi(me, nome, tipo, dati):
    a = me.attributes.get(nome) or me.attributes.new(nome, tipo, "POINT")
    a.data.foreach_set({"FLOAT_COLOR": "color", "FLOAT_VECTOR": "vector", "FLOAT": "value", "INT": "value"}[tipo],
                       np.asarray(dati, np.int32 if tipo == "INT" else np.float32).ravel())


def _vesti(ob, riposo, C, dati, sottili=None, neo=None):
    """`sottili`: vertici le cui facce prendono il materiale delle parti attraversate dalla luce."""
    _scrivi(ob.data, "p_riposo", "FLOAT_VECTOR", riposo)
    _scrivi(ob.data, "p_colore", "FLOAT_COLOR", np.c_[C, np.ones(len(C))])
    _scrivi(ob.data, "p_dati", "FLOAT_COLOR", dati)
    me = ob.data
    me.materials.clear()
    me.materials.append(materiale_pelle(neo))
    if sottili is None:
        return
    me.materials.append(materiale_pelle(neo, True))
    vertici, inizio = np.empty(len(me.loops), np.int32), np.empty(len(me.polygons), np.int32)
    me.loops.foreach_get("vertex_index", vertici)
    me.polygons.foreach_get("loop_start", inizio)
    me.polygons.foreach_set("material_index", np.minimum.reduceat(sottili[vertici].astype(np.int32), inizio))


# --- cose appese alle palpebre -------------------------------------------------------------------------
def _gn(ob, nome):
    nt = bpy.data.node_groups.new(nome, "GeometryNodeTree")
    nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = Nodi(nt)
    ob.modifiers.new(nome, "NODES").node_group = nt
    return N, N.nodo("NodeGroupInput").outputs[0], N.nodo("NodeGroupOutput")


def _campo(N, nome, tipo):
    n = N.nodo("GeometryNodeInputNamedAttribute", data_type=tipo)
    n.inputs["Name"].default_value = nome
    return next(o for o in n.outputs if o.name == "Attribute" and o.enabled)


def _dal_vivo(N, oggetto):
    """Geometria di un altro oggetto dopo shape key e modificatori, e funzione indice -> posizione del punto. Sulla testa la
    suddivisione lascia in cima alla lista i vertici di partenza, quindi gli indici di `toppe` restano validi."""
    g = N.nodo("GeometryNodeObjectInfo", transform_space="RELATIVE")
    g.inputs["Object"].default_value = oggetto
    p = N.nodo("GeometryNodeInputPosition").outputs[0]

    def leggi(i):
        n = N.nodo("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT", clamp=True)
        N.metti(n.inputs["Geometry"], g.outputs["Geometry"])
        N.metti(next(s for s in n.inputs if s.name == "Value" and s.enabled), p)
        N.metti(n.inputs["Index"], i)
        return next(o for o in n.outputs if o.enabled)
    return g.outputs["Geometry"], leggi


def _appendi(ob, testa, E, s, indici, w, scarto):
    """Ogni punto di `ob` sta sul bordo di una palpebra, fra due vertici, spostato di `scarto` (cm) lungo la terna locale:
    bordo verso l'angolo interno sopra e verso quello esterno sotto, raggio dell'occhio, fuori dall'apertura.
    La terna gira con la palpebra, quindi battendo le ciglia si abbassano da sole."""
    for nome, i in zip(("i0", "i1", "j0", "j1"), indici):
        _scrivi(ob.data, nome, "INT", i)
    _scrivi(ob.data, "w", "FLOAT", w)
    _scrivi(ob.data, "scarto", "FLOAT_VECTOR", np.asarray(scarto) * 0.01)
    ob.parent = testa
    N, entra, esce = _gn(ob, "Segue la palpebra")
    _, leggi = _dal_vivo(N, testa)
    a, b, c, d = (leggi(_campo(N, k, "INT")) for k in ("i0", "i1", "j0", "j1"))
    p = N.v("ADD", a, N.v("SCALE", N.v("SUBTRACT", b, a), scala=_campo(N, "w", "FLOAT")))
    R = N.v("NORMALIZE", N.v("SUBTRACT", p, tuple(leonardo._metri(E))))
    T = N.v("NORMALIZE", N.v("SUBTRACT", d, c))
    U = N.v("SCALE", N.v("NORMALIZE", N.v("CROSS_PRODUCT", T, R)), scala=float(s))
    x, y, z = N.xyz(_campo(N, "scarto", "FLOAT_VECTOR"))
    for asse, k in ((T, x), (R, y), (U, z)):
        p = N.v("ADD", p, N.v("SCALE", asse, scala=k))
    muovi = N.nodo("GeometryNodeSetPosition")
    N.metti(muovi.inputs["Geometry"], entra)
    N.metti(muovi.inputs["Position"], p)
    N.metti(esce.inputs[0], muovi.outputs[0])


def _sul_bordo(t, s, riga, angoli):
    """Angoli lungo il bordo -> indici dei due vertici vicini, dei due per la tangente e peso, in ordine crescente di angolo."""
    I, th = t.toppe["occhio", s]
    th = th % (2 * np.pi)
    ordine = np.argsort(th)
    n = len(th)
    q = np.interp(np.asarray(angoli) % (2 * np.pi), np.r_[th[ordine], 2 * np.pi], np.arange(n + 1))
    k = np.floor(q).astype(int)
    riga = I[riga][ordine]
    return [riga[(k + j) % n] for j in (0, 1, -4, 5)], q - k


def _ciglia(t, testa, s, lato, mat):
    """Corte e morbide: fitte in alto verso l'esterno, appena accennate sotto. Definiscono lo sguardo, non lo truccano."""
    rng = np.random.default_rng(50 + s)
    k = 9
    u = np.linspace(0, 1, k)
    pezzi = []
    for sotto, n in ((False, 155), (True, 46)):
        # f = 0 angolo esterno, 1 interno
        # sopra si fermano prima dell'angolo interno, dove due peli isolati sembrano un granello di sporco;
        # un pelo per ogni fetta della distribuzione: a caso resterebbero dei buchi
        f = np.quantile(rng.beta(1.15, 1.45, 20000), (np.arange(n) + rng.random(n)) / n) * (0.84 if sotto else 0.72) + 0.05
        ciuffo = np.round(f * n / 3.2)
        th = np.where(sotto, 2 * np.pi - f * np.pi, f * np.pi)
        lung = np.interp(f, [0, .15, .4, .75, 1], [.30, .40, .36, .24, .15]) * rng.uniform(0.7, 1.12, n) * (0.42 if sotto else 1)
        centro = np.array([f[ciuffo == c].mean() for c in ciuffo])
        ventaglio = np.radians(np.interp(f, [0, .4, 1], [38, 12, -22]) + rng.normal(0, 6, n)) + (centro - f) * -4.0
        a0 = np.radians((2 if not sotto else 25) + rng.normal(0, 6, n))
        curl = np.radians((62 if not sotto else 25) + rng.normal(0, 9, n))
        # integrazione della curva nel piano raggio-fuori, poi il ventaglio la inclina verso la tempia
        a = a0[:, None] + curl[:, None] * u
        dr, du = np.cos(a), np.sin(a)
        passo = (lung / (k - 1))[:, None]
        r = np.cumsum(dr * passo, 1) - dr[:, :1] * passo
        z = np.cumsum(du * passo, 1) - du[:, :1] * passo
        tempia = np.sqrt(r ** 2 + z ** 2) * np.tan(ventaglio)[:, None]
        scarto = np.stack([tempia * (1 if sotto else -1), r * np.cos(ventaglio)[:, None], z], -1)
        indici, w = _sul_bordo(t, s, 16, th)
        raggio = 0.0085 * rng.uniform(0.75, 1.1, n)[:, None] * (1 - 0.88 * u ** 1.4) * (0.6 if sotto else 1)
        pezzi.append(([np.repeat(i, k) for i in indici], np.repeat(w, k), scarto.reshape(-1, 3), raggio))
    raggio = np.vstack([p[3] for p in pezzi]) * 0.01
    ob = bl.capelli("ciglia_" + lato, np.zeros((*raggio.shape, 3)), raggio, mat)
    _appendi(ob, testa, t.E[s], s, [np.concatenate([p[0][j] for p in pezzi]) for j in range(4)],
             np.concatenate([p[1] for p in pezzi]), np.vstack([p[2] for p in pezzi]))
    return ob


def _menisco(t, testa, s, lato, mat):
    """Il filo di lacrima fra palpebra di sotto e occhio: e' lui a dare il bordo umido."""
    n, k, r = 90, 10, 0.030
    f = np.linspace(0.03, 0.97, n)
    indici, w = _sul_bordo(t, s, 18, 2 * np.pi - f * np.pi)
    g = np.linspace(0, 2 * np.pi, k, endpoint=False)
    largo = r * np.sin(np.pi * f) ** 0.35
    scarto = np.stack([np.zeros((n, k)), largo[:, None] * np.cos(g) - 0.006, largo[:, None] * np.sin(g) - 0.012], -1)
    I = np.arange(n * k).reshape(n, k)
    F = np.concatenate([np.stack([a, np.roll(a, -1), np.roll(b, -1), b], 1) for a, b in zip(I[:-1], I[1:])])
    ob = bl.mesh("menisco_" + lato, np.random.default_rng(0).random((n * k, 3)), F, mat)
    _appendi(ob, testa, t.E[s], s, [np.repeat(i, k) for i in indici], np.repeat(w, k), scarto.reshape(-1, 3))
    return ob


def _ombra_palpebra(bulbo, testa, lato):
    """Sul bulbo l'attributo `ombra` = centimetri dal bordo della palpebra di sopra, ricalcolato a ogni posa."""
    N, entra, esce = _gn(bulbo, "Ombra della palpebra")
    viva, _ = _dal_vivo(N, testa)
    separa = N.nodo("GeometryNodeSeparateGeometry", domain="POINT")
    N.metti(separa.inputs["Geometry"], viva)
    N.metti(separa.inputs["Selection"], N.nodo("FunctionNodeCompare", _campo(N, "p_rima_" + lato, "FLOAT"), 0.95, data_type="FLOAT", operation="GREATER_THAN").outputs[0])
    vicino = N.nodo("GeometryNodeProximity", target_element="POINTS")
    N.metti(vicino.inputs[0], separa.outputs[0])
    scrive = N.nodo("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    N.metti(scrive.inputs["Geometry"], entra)
    scrive.inputs["Name"].default_value = "ombra"
    N.metti(next(p for p in scrive.inputs if p.name == "Value" and p.enabled), N.m("MULTIPLY", vicino.outputs["Distance"], 100.0))
    N.metti(esce.inputs[0], scrive.outputs[0])


# --- occhi -----------------------------------------------------------------------------------------------
def _materiale(nome):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    b, out = nt.nodes["Principled BSDF"], nt.nodes["Material Output"]
    return m, Nodi(nt), b, out


def _ombreggia(N, col, forza):
    """Scurisce il colore vicino alla palpebra di sopra, dove le ciglia tolgono luce."""
    k = N.mappa(N.attr("ombra"), 0.0, 0.62, forza, 0.0)
    return N.mix(k, col, N.mix(1.0, col, "#5a3d36", "MULTIPLY"))


def materiale_sclera(t, testa):
    m, N, b, _ = _materiale("Sclera")
    # angolo orizzontale nello spazio della testa: gli angoli rosei restano fermi quando l'occhio gira
    x, y, z = N.xyz(N.nodo("ShaderNodeTexCoord", object=testa).outputs["Object"])
    E, a = leonardo._metri(t.E[1]), np.radians(t.p["divergenza"])
    q = N.v("NORMALIZE", N.vet(N.m("SUBTRACT", N.m("ABSOLUTE", x), E[0]), N.m("SUBTRACT", y, E[1]), N.m("SUBTRACT", z, E[2])))
    u = N.v("DOT_PRODUCT", q, (np.cos(a), np.sin(a), 0))
    bordo = N.m("MAXIMUM", N.mappa(u, 0.38, 0.80, 0, 0.75), N.mappa(u, -0.42, -0.78, 0, 1.0))
    col = N.mix(bordo, "#e6d8ca", "#c08a7d")
    col = N.mix(N.mappa(z, E[2] - 0.010, E[2] - 0.021, 0, 0.35), col, "#cfa596")
    # il limbo sfuma nell'iride
    P = N.nodo("ShaderNodeTexCoord").outputs["Object"]
    px, py, pz = N.xyz(N.v("NORMALIZE", P))
    lim = np.radians(t.p["iride"])
    limbo = N.mappa(N.m("MULTIPLY", py, -1.0), np.cos(lim + np.radians(4.2)), np.cos(lim - np.radians(0.4)))
    col = N.mix(limbo, col, "#2c1710")
    N.metti(b.inputs["Base Color"], _ombreggia(N, col, 0.78))
    N.metti(b.inputs["Subsurface Weight"], N.mappa(limbo, 0.0, 0.3, 0.35, 0.0))
    b.inputs["Subsurface Scale"].default_value = 0.0018
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.6, 0.45)
    b.inputs["Roughness"].default_value = 0.7
    b.inputs["Specular IOR Level"].default_value = 0.0             # il lucido e' tutto della pellicola davanti
    return m


def materiale_iride(t):
    """Conca di fibre: la normale e' piu' concava della mesh, cosi' la luce si accende nella parte opposta a quella da cui
    arriva, come farebbe la caustica della cornea, e con qualunque luce."""
    m, N, b, out = _materiale("Iride")
    m.node_tree.nodes.remove(b)
    x, _, z = N.xyz(N.nodo("ShaderNodeTexCoord").outputs["Object"])
    d = N.vet(x, 0.0, z)
    rho = N.m("DIVIDE", N.v("LENGTH", d), t.p["raggio"] * 0.01 * np.sin(np.radians(t.p["iride"])))
    giro = N.v("NORMALIZE", d)
    gx, _, gz = N.xyz(giro)

    def fibre(k, lungo, dettaglio):
        v = N.vet(N.m("MULTIPLY", gx, k), N.m("MULTIPLY", gz, k), N.m("MULTIPLY", rho, lungo))
        return N.rum(v, 1.0, dettaglio, 0.6, 0.35)
    larghe, fini = fibre(4.5, 1.6, 2.0), fibre(17.0, 2.2, 3.0)
    f = N.m("ADD", N.m("MULTIPLY", larghe, 0.45), N.m("MULTIPLY", fini, 0.55))
    col = N.rampa(N.mappa(f, 0.30, 0.70, liscio=False), (0.0, "#21130b"), (0.45, "#412816"), (0.75, "#5d3c21"), (1.0, "#836038"))
    pup = t.p["pupilla"]
    # corona chiara e frastagliata attorno alla pupilla
    corona = N.m("ADD", rho, N.m("MULTIPLY", N.m("SUBTRACT", larghe, 0.5), 0.22))
    col = N.mix(N.m("MULTIPLY", N.mappa(corona, pup + 0.02, pup + 0.12), N.mappa(corona, pup + 0.26, pup + 0.12)), col,
                N.mix(1.0, col, "#ffd9a0", "SOFT_LIGHT"))
    esterno = N.m("ADD", rho, N.m("MULTIPLY", N.m("SUBTRACT", fini, 0.5), 0.16))
    col = N.mix(N.mappa(esterno, 0.66, 0.96, 0, 0.95), col, "#1c0c06")
    col = N.mix(N.mappa(rho, pup + 0.09, pup - 0.005, 0, 0.9), col, "#180a05")
    nera = N.mappa(rho, pup + 0.012, pup - 0.018)
    col = _ombreggia(N, N.mix(nera, col, "#000000"), 0.80)

    def conca(k):
        n = N.v("NORMALIZE", N.v("SUBTRACT", (0.0, -1.0, 0.0), N.v("SCALE", giro, scala=N.m("MULTIPLY", rho, k))))
        n = N.nodo("ShaderNodeVectorTransform", n, vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD").outputs[0]
        return N.v("NORMALIZE", n)
    # la cornea vera concentra sull'iride la luce dell'ambiente, che viene dall'alto, nella meta' bassa: qui e' la diffusa a
    # rendere piu' di quanto direbbe il colore
    resa = N.mappa(N.m("MULTIPLY", gz, N.mappa(rho, pup, 1.0)), 0.45, -0.45, 0.6, 3.4)
    base = N.nodo("ShaderNodeBsdfDiffuse", N.v("SCALE", col, scala=resa), 0.0, conca(0.3)).outputs[0]
    # non e' un vero riflesso: un lobo largo sulla conca mette la macchia di luce dal lato giusto anche a tre quarti
    luce = N.nodo("ShaderNodeBsdfAnisotropic", N.v("SCALE", N.mix(1.0, col, "#ffc270", "MULTIPLY"), scala=0.4), 0.44).outputs[0]
    N.metti(luce.node.inputs["Normal"], conca(0.62))
    somma = N.nodo("ShaderNodeAddShader", base, luce).outputs[0]
    N.metti(out.inputs[0], somma)
    return m


def materiale_pellicola(nome="Pellicola", sferica=True):
    """Cornea e velo di lacrima: vetro per la camera, trasparente per tutti gli altri raggi (senza caustiche l'occhio dietro
    resterebbe al buio, e l'iride perderebbe la luce del cielo appena si esce dallo studio). Con la normale di una sfera il riflesso e' tondo dovunque cada, anche sul bordo della cornea."""
    m, N, b, out = _materiale(nome)
    m.node_tree.nodes.remove(b)
    ior, normale = 1.38, None
    if sferica:
        normale = N.nodo("ShaderNodeVectorTransform", N.v("NORMALIZE", N.nodo("ShaderNodeTexCoord").outputs["Object"]),
                         vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD").outputs[0]
        normale = N.v("NORMALIZE", normale)
    # cielo e prato si specchiano a un quinto del vero: con la forza piena l'orizzonte taglierebbe in due la pupilla
    f = N.m("MULTIPLY", N.nodo("ShaderNodeFresnel", ior, normale).outputs[0], 0.2 if sferica else 1.0)
    dentro = N.nodo("ShaderNodeBsdfRefraction", "#ffffff", 0.0, ior, normale).outputs[0]
    fuori = N.nodo("ShaderNodeBsdfAnisotropic", "#ffffff", 0.05).outputs[0]
    N.metti(fuori.node.inputs["Normal"], normale)
    vetro = N.nodo("ShaderNodeMixShader", f, dentro, fuori).outputs[0]
    camera = N.nodo("ShaderNodeLightPath").outputs["Is Camera Ray"]
    N.metti(out.inputs[0], N.nodo("ShaderNodeMixShader", camera, N.nodo("ShaderNodeBsdfTransparent").outputs[0], vetro).outputs[0])
    return m


def materiale_pelo(nome, scuro="#2a1a14", chiaro="#6b3f26"):
    """Il castano dei ricci, ma opaco: con lo shader dei capelli i peli isolati si accendevano di arancione sulla pelle."""
    m, N, b, _ = _materiale(nome)
    info = N.nodo("ShaderNodeHairInfo").outputs
    k = N.m("ADD", N.m("MULTIPLY", info["Random"], 0.45), N.m("MULTIPLY", info["Intercept"], 0.35))
    N.metti(b.inputs["Base Color"], N.mix(k, scuro, chiaro))
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Specular IOR Level"].default_value = 0.35
    return m


def _sopracciglio(ob, t, s, lato, mat):
    """Bordi sfumati assottigliando i peli lontani dall'arco, piu' qualche pelo che va per conto suo. Le posizioni non cambiano."""
    rng = np.random.default_rng(70 + s)
    me = ob.data
    me.materials.clear()
    me.materials.append(mat)
    nc = len(me.curves)
    k = len(me.points) // nc
    P = np.empty(len(me.points) * 3, np.float32)
    me.attributes["position"].data.foreach_get("vector", P)
    P = leonardo._cm(P.reshape(nc, k, 3))
    arco = curva(leonardo.arco_ciglio(t.p["ciglio_" + lato]), 200)
    q = np.stack([s * P[:, 0, 0], P[:, 0, 2]], 1)
    D = np.linalg.norm(q[:, None] - arco[None], axis=2)
    i = D.argmin(1)
    f = i / 199
    # un decimo piu' spesse: ogni pelo si allontana dall'arco in proporzione a quanto gia' ne dista
    sposta = 0.12 * (q - arco[i])
    P += np.stack([s * sposta[:, 0], 0 * sposta[:, 0], sposta[:, 1]], 1)[:, None]
    me.attributes["position"].data.foreach_set("vector", leonardo._metri(P).astype(np.float32).ravel())
    larg = np.interp(f, [0, .10, .35, .7, 1], [.17, .28, .34, .23, .05]) * (leonardo.cinque_anni.FOLTO if leonardo.VARIANTE else 1)
    centro = 1 - gradino(D.min(1) / larg, 0.35, 1.15)
    testa_ = gradino(f, 0.0, 0.22)                               # l'attacco verso il naso e' il punto piu' rado
    pieno = np.clip(0.25 + 0.75 * centro, 0, 1) * (0.55 + 0.45 * testa_)
    tieni = rng.random(nc) < 0.16 + 0.84 * centro * (0.45 + 0.55 * testa_)
    r = np.empty(nc * k, np.float32)
    me.attributes["radius"].data.foreach_get("value", r)
    r = r.reshape(nc, k) * (pieno * tieni * 1.2)[:, None]
    me.attributes["radius"].data.foreach_set("value", r.astype(np.float32).ravel())

    # peli ribelli: copie di quelli del bordo, girate attorno alla radice nel piano della pelle
    scelti = rng.choice(np.flatnonzero(D.min(1) / larg > 0.15), 170, replace=False)
    A = P[scelti]
    Nn = np.array([t.V[np.linalg.norm(t.V - a, axis=1).argmin()] - [0, 1.0, 0] for a in A[:, 0]])
    Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
    g = np.radians(rng.normal(0, 24, len(A)))[:, None, None]
    v = (A - A[:, :1]) * rng.uniform(0.6, 1.05, len(A))[:, None, None]
    Nk = Nn[:, None]
    v = v * np.cos(g) + np.cross(Nk, v) * np.sin(g) + Nk * (v * Nk).sum(-1, keepdims=True) * (1 - np.cos(g))
    v += Nk * 0.035 * np.linspace(0, 1, k)[None, :, None] ** 2
    nuovi = bl.capelli("peli_ribelli_" + lato, leonardo._metri(A[:, :1] + v), 0.0085 * 0.01 * np.linspace(1, 0.2, k) * rng.uniform(.6, 1, (len(A), 1)), mat)
    nuovi.parent = ob.parent
    # seguono il pelo da cui sono copiati, che sa gia' come muoversi con la fronte ma non con la palpebra
    _scrivi(nuovi.data, "i0", "INT", np.repeat(scelti * k, k))
    _scrivi(nuovi.data, "p_da", "FLOAT_VECTOR", np.repeat(leonardo._metri(A[:, 0]), k, 0))
    N, entra, esce = _gn(nuovi, "Segue il sopracciglio " + lato)
    _, leggi = _dal_vivo(N, ob)
    muovi = N.nodo("GeometryNodeSetPosition")
    N.metti(muovi.inputs["Geometry"], entra)
    N.metti(muovi.inputs["Offset"], N.v("SUBTRACT", leggi(_campo(N, "i0", "INT")), _campo(N, "p_da", "FLOAT_VECTOR")))
    N.metti(esce.inputs[0], muovi.outputs[0])
    return nuovi


def _denti():
    m, N, b, _ = _materiale("Smalto")
    # un solo bianco caldo: i laterali scuriscono gia' per l'ombra delle guance, tinti sembrano grigi o gialli
    N.metti(b.inputs["Base Color"], "#fbead2")
    for k, v in {"Roughness": 0.28, "Subsurface Weight": 0.5, "Subsurface Scale": 0.0005, "Subsurface Radius": (1.0, 0.75, 0.5),
                 "Coat Weight": 0.35, "Coat Roughness": 0.08}.items():
        b.inputs[k].default_value = v
    return m


def _denti_latte():
    """Avorio; l'attributo `ombra` di sorriso.py scalda le valli fra i denti e il colletto, dove la luce da sola farebbe un taglio."""
    m, N, b, _ = _materiale("Smalto da latte")
    N.metti(b.inputs["Base Color"], N.mix(N.attr("ombra"), "#f7e6ca", "#c0946c"))
    for k, v in {"Roughness": 0.33, "Subsurface Weight": 0.6, "Subsurface Scale": 0.0009, "Subsurface Radius": (1.0, 0.7, 0.45),
                 "Coat Weight": 0.30, "Coat Roughness": 0.10}.items():
        b.inputs[k].default_value = v
    return m


def _mucosa(nome, colore, rugosita, grana):
    m, N, b, _ = _materiale(nome)
    P = N.nodo("ShaderNodeTexCoord").outputs["Object"]
    N.metti(b.inputs["Base Color"], bl.rgb(colore))
    for k, v in {"Roughness": rugosita, "Subsurface Weight": 0.7, "Subsurface Scale": 0.0022, "Subsurface Radius": (1.0, 0.3, 0.22),
                 "Coat Weight": 0.4, "Coat Roughness": 0.15}.items():
        b.inputs[k].default_value = v
    N.metti(b.inputs["Normal"], N.rilievo(N.rum(P, grana, 2.0), 0.3, 0.0003))
    return m


# --- da chiamare --------------------------------------------------------------------------------------------
def testa(ob, scala=SCALA, capelli=True):
    """Veste il dizionario di leonardo.costruisci(), con o senza espressioni.prepara(). `scala` = ingrandimento della testa in
    scena; `capelli` scurisce il cuoio sotto i ricci. Aggiunge a `ob` ciglia, menischi e peli ribelli."""
    t, te = ob["testa_dati"], ob["testa"]
    C, dati = mappe_testa(t, capelli)
    latte = os.environ.get("DENTI") == "latte"
    if latte:                                        # bocca aperta: dentro un buio caldo, senza i riflessi della bocca socchiusa
        I = t.toppe["bocca", 0][0]
        dati[I[17:], 3] = np.array([0.25, 0, 0, 0, 0])[:, None]
        _verso(C, "gola", np.isin(np.arange(len(C)), I[19:]) * 1.0)
    neo = lancia(t.sdf, np.array([[NEO[0], -4.0, NEO[1]]]), np.array([[0.0, -1, 0]]), 0.0)
    neo = np.array([NEO[0], -4.0 - neo[0], NEO[1]]) * scala
    orecchie = np.zeros(len(t.V), bool)
    for _, s in LATI:
        orecchie[t.toppe["orecchio", s][0][8:]] = True
    _vesti(te, t.V * scala, C, dati, orecchie, neo)
    for l, s in LATI:
        I, th = t.toppe["occhio", s]
        k = np.zeros(len(t.V))
        k[I[15:18][:, np.sin(th) > 0.05]] = 1
        _scrivi(te.data, "p_rima_" + l, "FLOAT", k)

    sclera, iride, pellicola, lacrima = materiale_sclera(t, te), materiale_iride(t), materiale_pellicola(), materiale_pellicola("Lacrima", False)
    pelo, ciglia = materiale_pelo("Sopracciglia definitive", "#50352b", "#966649"), materiale_pelo("Ciglia", "#2f1d16", "#5f4030")
    for l, s in LATI:
        bulbo = ob["occhio_" + l]
        bulbo.data.materials[0], bulbo.data.materials[1] = sclera, iride
        _ombra_palpebra(bulbo, te, l)
        # la pellicola copre tutto l'occhio visibile: con la sola cornea il riflesso si spezzava sul suo bordo
        phi = np.radians(np.linspace(0.02, 112, 150))
        Vc, Fc, _ = leonardo._rivoluzione(phi, t.p["raggio"] + 0.003 + t._cornea(np.degrees(phi)), 160)
        o = bl.mesh("pellicola_" + l, Vc * 0.01, Fc, pellicola)
        ob["cornea_" + l].data = o.data
        bpy.data.objects.remove(o)
        ob["ciglia_" + l] = _ciglia(t, te, s, l, ciglia)
        ob["menisco_" + l] = _menisco(t, te, s, l, lacrima)
        ob["peli_ribelli_" + l] = _sopracciglio(ob["sopracciglio_" + l], t, s, l, pelo)
    smalto, gengiva, lingua = _denti_latte() if latte else _denti(), _mucosa("Gengiva viva", "#b8483a" if latte else "#b0524e", 0.35, 260.0), _mucosa("Lingua viva", "#b85a56", 0.45, 700.0)
    # nella bocca socchiusa non entra luce: la lingua ne ha un filo sua, e riflette meno
    b = lingua.node_tree.nodes["Principled BSDF"].inputs
    b["Emission Color"].default_value, b["Emission Strength"].default_value, b["Coat Weight"].default_value = bl.rgb("#b85a56"), 0.3, 0.1
    for nome, o in ob.items():
        m = smalto if nome.startswith("denti") else gengiva if nome.startswith("gengiva") else lingua if nome == "lingua" else None
        if m:
            o.data.materials.clear()
            o.data.materials.append(m)
    return ob


def corpo(ob):
    """Veste corpo e unghie del dizionario di corpo.costruisci()."""
    o, n = ob["corpo"], len(ob["dati"]["V"])
    me = o.data
    V, Nn = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    me.vertices.foreach_get("normal", Nn)
    V, Nn = V.reshape(-1, 3) * 100, Nn.reshape(-1, 3)
    lato = np.where(np.arange(len(V)) < n, 1.0, -1.0)
    M = np.stack([lato, np.ones(len(V)), np.ones(len(V))], 1)
    C, dati = mappe_corpo(V * M, Nn * M, lato)
    _vesti(o, V + [0, 0, 100], C, dati)

    m, N, b, _ = _materiale("Unghie")
    u = ob["unghie"].data
    # lamine di 15 x 15 punti, la seconda coordinata corre verso la punta: bordo libero chiaro e lunetta
    v = np.linspace(-1, 1, 15)[np.arange(len(u.vertices)) % 15] if len(u.vertices) % 225 == 0 else np.zeros(len(u.vertices))
    Cu = np.tile(_rgb("#dd8d70"), (len(v), 1))
    Cu += (_rgb("#eebfa6") - Cu) * np.maximum(0.75 * gradino(v, 0.72, 0.95), 0.35 * gradino(-v, 0.45, 0.85))[:, None]
    _scrivi(u, "p_colore", "FLOAT_COLOR", np.c_[Cu, np.ones(len(Cu))])
    N.metti(b.inputs["Base Color"], N.attr("p_colore", uscita="Color"))
    # niente subsurface: in una lamina il rosso esce dall'altra parte e l'unghia diventa grigia
    for k, x in {"Roughness": 0.36, "Specular IOR Level": 0.4, "Coat Weight": 0.15, "Coat Roughness": 0.15}.items():
        b.inputs[k].default_value = x
    u.materials.clear()
    u.materials.append(m)
    return ob


def luce_occhi(ob, camera, dove=(-10.0, 10.5), energia=1.0, misura=13.0):
    """Il solo riflesso degli occhi. Una luce che agisce solo sulla pellicola, messa dove serve perche' il riflesso cada a
    `dove` gradi dal centro dell'iride (destra dello schermo, alto) qualunque sia l'inquadratura.
    `misura` = diametro apparente in gradi. Richiamata, sposta la stessa luce: in animazione va rifatta quando cambiano
    inquadratura o sguardo, mettendo le chiavi su posizione, rotazione e misure."""
    from mathutils import Matrix, Vector
    bpy.context.view_layer.update()
    occhi = [ob["occhio_" + l] for l, _ in LATI]
    c = sum((o.matrix_world.translation for o in occhi), Vector()) / 2
    guarda = sum(((o.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized() for o in occhi), Vector()).normalized()
    v = (camera.matrix_world.translation - c).normalized()
    destra, alto = (camera.matrix_world.to_3x3() @ Vector(a) for a in ((1, 0, 0), (0, 1, 0)))
    n = Matrix.Rotation(np.radians(dove[0]), 3, alto) @ (Matrix.Rotation(-np.radians(dove[1]), 3, destra) @ guarda)
    verso = 2 * n.dot(v) * n - v
    dist = 4.0
    o = bpy.data.objects.get("Luce occhi")
    nuova = o is None
    if nuova:
        o = bpy.data.objects.new("Luce occhi", bpy.data.lights.new("Luce occhi", "AREA"))
        bpy.context.scene.collection.objects.link(o)
    d = o.data
    # vista di sbieco una sfera schiaccia il riflesso: l'ellisse opposta lo riporta tondo sullo schermo
    di_lato, cos = n.cross(v), max(n.dot(v), 0.3)
    d.shape, d.size, d.size_y = "ELLIPSE", *(2 * dist * np.tan(np.radians(misura / 2)) * k for k in (cos, 1 / cos))
    d.energy = energia * 1300 * d.size * d.size_y
    o.location = c + verso * dist
    z, x = verso.normalized(), di_lato.normalized()
    o.rotation_euler = Matrix((x, z.cross(x), z)).transposed().to_euler()
    if nuova:
        o.visible_camera = o.visible_diffuse = False
        solo = bpy.data.collections.new("Riceve la luce occhi")
        o.light_linking.receiver_collection = solo
        d.use_shadow = False         # ricci e ciglia non devono spezzare il riflesso; lo shadow linking costerebbe 3 s a fotogramma
        for l, _ in LATI:
            solo.objects.link(ob["cornea_" + l])
    # le altre luci illuminano l'occhio ma non ci si specchiano: un solo riflesso
    tranne = bpy.data.collections.get("Tranne gli occhi")
    if tranne is None:
        tranne = bpy.data.collections.new("Tranne gli occhi")
        for l, _ in LATI:
            tranne.objects.link(ob["cornea_" + l])
        for x in tranne.collection_objects:
            x.light_linking.link_state = "EXCLUDE"
    for x in bpy.context.scene.objects:
        if x.type == "LIGHT" and x is not o and x.light_linking.receiver_collection is None:
            x.light_linking.receiver_collection = tranne
    return o


def riempi_viso(ob, camera, luce, oggetti=(), livello=None, gradi=35.0, alto=14.0):
    """Pannello grande e morbido dal lato della camera, spostato di `gradi` verso dove guarda il viso e poco sopra gli occhi.
    Illumina solo Leonardo: `ob` (testa) e gli `oggetti` in piu' (corpo, ricci, vestiti). Pellicola e menisco restano fuori,
    altrimenti il pannello sarebbe un secondo riflesso negli occhi. Richiamata, sposta la stessa luce."""
    from mathutils import Matrix, Vector
    bpy.context.view_layer.update()
    colore, base = RIEMPI[luce]
    M = ob["testa"].matrix_world
    c = M @ Vector((0, 0, leonardo.QUOTA_OCCHI))
    v = camera.matrix_world.translation - c
    v.z = 0
    v.normalize()
    avanti = M.to_3x3() @ Vector((0, -1, 0))
    v = max((Matrix.Rotation(k * np.radians(gradi), 3, "Z") @ v for k in (1, -1)), key=avanti.dot)
    verso = (v + Vector((0, 0, np.tan(np.radians(alto))))).normalized()
    dist, lato = 1.6, 1.3
    o = bpy.data.objects.get("Riempi viso")
    if o is None:
        o = bpy.data.objects.new("Riempi viso", bpy.data.lights.new("Riempi viso", "AREA"))
        bpy.context.scene.collection.objects.link(o)
        o.visible_camera = False
        o.light_linking.receiver_collection = bpy.data.collections.new("Solo Leonardo")
    o.data.shape, o.data.size = "DISK", lato
    o.data.color = bl.rgb(colore)[:3]
    o.data.energy = (base if livello is None else livello) * np.pi * dist ** 2
    o.location = c + verso * dist
    o.rotation_euler = verso.to_track_quat("Z", "Y").to_euler()
    solo = o.light_linking.receiver_collection
    for x in (*ob.values(), *oggetti):
        if isinstance(x, bpy.types.Object) and not x.name.startswith(("cornea", "menisco")) and x.name not in solo.objects:
            solo.objects.link(x)
    return o
