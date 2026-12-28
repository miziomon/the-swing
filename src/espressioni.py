"""Espressioni di Leonardo: shape key del viso, sopracciglia agganciate alla pelle, denti e lingua, sei espressioni.

    ob = leonardo.costruisci()           # testa neutra
    espressioni.prepara(ob)              # aggiunge chiavi, denti, lingua; vale anche se la testa e' gia' appesa al corpo
    espressioni.espressione(ob, "sorriso", 0.7)

.venv/Scripts/python.exe src/espressioni.py            prepara la cache delle chiavi senza occupare la GPU
bash src/gpu.sh src/lookdev_testa.py espressioni       bozze di tutte, di fronte e a tre quarti (vedi li' le opzioni)

Le chiavi si sommano fra loro e accettano anche valori negativi (angolo_alto = -1 abbassa l'angolo della bocca).
Lavorano sui vertici di leonardo.py senza aggiungerne: la pelle scorre lungo le superfici di livello della SDF,
quindi una bocca che si allarga gira attorno alla guancia invece di staccarsene.
"""
import hashlib
import inspect
import os
import pickle

import numpy as np

import leonardo
from geo import *

LATI = (("sx", 1), ("dx", -1))
APRE = 1.25            # cm fra le labbra con `apertura` a 1
CARDINE = np.array([0.0, 1.0, -2.5])      # la mandibola ruota attorno all'asse x che passa di qui


# --- campi di spostamento ---------------------------------------------------------------------------
def _lembi(t):
    """Per ogni vertice: distanza verticale dalla riga della bocca, se sta sopra, quanto e' libero dal bordo delle palpebre."""
    x, z = t.V[:, 0], t.V[:, 2]
    d = z - t._bocca_z(np.clip(x, -1.3 * t.p["bocca_l"], 1.3 * t.p["bocca_l"]))
    sopra = d > 0
    I, th = t.toppe["bocca", 0]
    sopra[I[8:]] = np.sin(th) >= 0
    d[I[14:]] = 0.0        # riga e interno: si muovono come il bordo del labbro
    libero = np.ones(len(x))
    for l, s in LATI:
        m = np.flatnonzero(np.linalg.norm(t.V - t.E[s], axis=1) < 8)
        a = t._ang(t.V[m], s)
        L, su, giu = t.p["apertura_" + l]
        libero[m] *= gradino(np.hypot(a[:, 0] / L, a[:, 1] / np.where(a[:, 1] > 0, su, giu)), 1.03, np.where(a[:, 1] > 0, 1.7, 1.28))
    return d, sopra, libero


def campi(t):
    """{chiave: (scorre (n, 3), sporge (n,), libero (n, 3))}: moto lungo la pelle, lungo la normale, rigido."""
    x, y, z = t.V.T
    L, n = t.p["bocca_l"], len(x)
    d, sopra, sciolto = _lembi(t)
    ax = np.abs(x)
    zero = np.zeros(n)
    davanti = gradino(-y, 0.5, 5.0)
    C = {}

    def chiave(nome, dx=zero, dz=zero, sporge=zero, libero=None, maschera=davanti):
        m = maschera * sciolto
        C[nome] = (np.stack([dx * m, zero, dz * m], 1), sporge * m, zero[:, None] * t.V if libero is None else libero)

    # fessura fra le labbra: a lente vicino alla riga, piu' distesa sul mento
    lente = np.sqrt(np.clip(1 - (x / L) ** 2, 0, 1))
    vicino = np.exp(-np.abs(d) / 0.7)
    lente = lente * vicino + campana(x, 3.4) * (1 - vicino)

    # mandibola: rotazione rigida del labbro di sotto e del mento, il labbro di sopra sale appena
    r = t.V - CARDINE
    ang = APRE / 10.0
    giu = np.stack([zero, r[:, 1] * (np.cos(ang) - 1) - r[:, 2] * np.sin(ang), r[:, 1] * np.sin(ang) + r[:, 2] * (np.cos(ang) - 1)], 1)
    peso = np.where(sopra, 0.0, lente) * gradino(-y, -0.5, 5.5) * gradino(-z, 3.0, 5.5)
    chiave("apertura", dz=np.where(sopra, 0.14 * APRE * lente * campana(d, 1.0), 0), libero=giu * peso[:, None])

    # labbra scostate sui denti, mandibola ferma
    chiave("denti", dz=np.where(sopra, 0.20 * lente * campana(d, 0.9), -0.62 * lente * campana(d, 1.3)),
           sporge=-0.05 * campana(d, 0.7) * campana(x, L))
    chiave("labbra_strette", dz=-0.55 * d * campana(d, 0.75) * campana(x, 3.0),
           sporge=(-0.13 * campana(d, 0.50) + 0.07 * campana(np.abs(d) - 1.15, 0.45)) * (1 - gradino(ax, 0.8 * L, 1.5 * L)))
    chiave("labbra_avanti", dx=-0.55 * x * campana(d, 2.3) * campana(np.maximum(ax - L, 0), 2.2),
           dz=(0.30 * d * campana(d, 0.6) - np.where(sopra, 0.26, 0) * lente * campana(d, 0.8)) * campana(x, 2.0), sporge=0.38 * campana(x, 2.0) * campana(d, 1.5))
    # bocca a «o»: piu' stretta, il labbro di sopra si inarca e quello di sotto scende
    chiave("bocca_o", dx=-0.24 * x * campana(d, 2.3) * campana(np.maximum(ax - L, 0), 2.2),
           dz=np.where(sopra, 0.50, -0.30) * lente ** 1.5 * campana(d, 1.6))
    chiave("mento_su", dz=0.30 * campana(x, 1.7) * campana(d, 1.0),
           sporge=campana(x, 1.5) * (0.13 * campana(d + 0.40, 0.45) + 0.10 * campana(d + 1.8, 0.7) - 0.06 * campana(d + 1.1, 0.3)))
    chiave("bocca_lato", dx=0.70 * campana(x, 3.6) * campana(d, 2.0))
    for l, s in LATI:
        sx = s * x
        alza = np.clip(sx / L, 0, 1) ** 1.8 * campana(np.maximum(sx - L, 0), 1.6) * campana(d, 1.9)
        chiave("angolo_alto_" + l, dz=0.80 * alza)
        fuori = np.clip(sx / L, 0, 1) ** 1.3 * campana(np.maximum(sx - L, 0), 2.3) * campana(d, 2.0)
        chiave("angolo_largo_" + l, dx=s * 1.05 * fuori)
        # la guancia sale, si gonfia e spinge la palpebra di sotto; fra naso e angolo della bocca resta un solco leggero
        g = np.exp(-((sx - 4.5) / 2.2) ** 2 - ((z + 3.9) / 1.7) ** 2)
        solco = np.exp(-((sx - 2.75) / 0.40) ** 2 - ((z + 4.6) / 1.0) ** 2)
        chiave("guancia_" + l, dz=0.42 * g, sporge=0.36 * g - 0.07 * solco)
        # sopracciglio: tre punti, verso il basso la pelle si ammucchia sopra la palpebra
        q = t.p["ciglio_" + l]
        alto = np.where(z > q, campana(z - q, 2.6), campana(z - q, 1.75))
        fronte = davanti * gradino(sx, -0.6, 0.8)
        for nome, c, largo, quota in (("dentro", 2.2, 1.45, 1.0), ("centro", 4.3, 1.35, 1.0), ("fuori", 6.4, 1.5, 0.8)):
            chiave(f"ciglio_{nome}_{l}", dz=0.85 * quota * campana(sx - c, largo) * alto, maschera=fronte)
    # corrugare: le teste delle sopracciglia si avvicinano e scendono, in mezzo due pieghe corte
    q = z - t.p["ciglio_sx"]
    chiave("corruga", dx=-0.42 * np.sign(x) * campana(ax - 2.3, 1.25) * campana(q, 1.5) * gradino(ax, 0.2, 1.4),
           dz=-0.25 * campana(ax - 1.8, 1.3) * campana(q, 1.5),
           sporge=0.10 * campana(ax - 1.35, 0.55) * campana(q + 0.1, 0.8) - 0.07 * campana(ax - 0.55, 0.28) * campana(q + 0.1, 0.9))
    return C


def _scorri(t, scorre, sporge, libero):
    """Vertici spostati restando alla stessa quota della SDF del volto (senza naso ne' labbra, che viaggiano con la pelle)."""
    m = np.flatnonzero((np.abs(scorre).max(1) > 1e-5) | (np.abs(sporge) > 1e-5))
    f = lambda P: t._volto(P, True)
    A = t.V[m]
    P = A + scorre[m]
    f0 = f(A)
    for _ in range(4):
        g, v = gradiente(f, P, valore=True)
        P -= (np.clip(v - f0, -0.4, 0.4) / np.maximum((g * g).sum(1), 0.05))[:, None] * g
    g = gradiente(f, P)
    P += sporge[m, None] * g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
    D = libero.copy()
    D[m] += P - A
    # l'interno della bocca segue il bordo del labbro, sempre meno verso il fondo
    I = t.toppe["bocca", 0][0]
    for k, w in zip(range(17, 22), (1.0, 0.95, 0.85, 0.7, 0.5)):
        D[I[k]] = D[I[16]] * w
    return D


def chiavi(t):
    """{nome: spostamento (n, 3) in cm rispetto alla testa neutra}."""
    out = {nome: _scorri(t, *c) for nome, c in campi(t).items()}
    for l, s in LATI:
        for nome, gradi in (("dentro", (12.0, 0, 0)), ("fuori", (0, 12.0, 0)), ("sotto", (0, 0, 14.0))):
            out[f"palpebra_{nome}_{l}"] = t.posa(palpebre={s: gradi}) - t.V
    return out


def chiavi_pronte(t):
    """Come chiavi(), da cache se testa e codice sono gli stessi."""
    codice = [inspect.getsource(x) for x in (_lembi, campi, _scorri, chiavi)]
    firma = hashlib.sha1(repr((codice, APRE)).encode() + t.V.tobytes()).hexdigest()[:12]
    cartella = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", ".cache")
    file = os.path.join(cartella, f"espressioni_{firma}.pkl")
    if os.path.exists(file):
        with open(file, "rb") as h:
            return pickle.load(h)
    K = {k: v.astype(np.float32) for k, v in chiavi(t).items()}
    os.makedirs(cartella, exist_ok=True)
    for vecchio in os.listdir(cartella):
        if vecchio.startswith("espressioni_"):
            os.remove(os.path.join(cartella, vecchio))
    with open(file, "wb") as h:
        pickle.dump(K, h)
    return K


# --- denti e lingua ---------------------------------------------------------------------------------
# (larghezza, altezza) dal centro verso il fondo, in cm
SOPRA = ((.88, .92), (.70, .82), (.66, .80), (.72, .70), (.72, .60))
SOTTO = ((.54, .62), (.56, .62), (.60, .62), (.70, .56))
FESSURA = 0.09         # fra i due incisivi di sopra
INCASSO = 0.42         # dalla pelle delle labbra alla faccia dei denti


def denti_e_lingua(t):
    """[(nome, V, F, si muove con la mandibola)] in cm."""
    zb = t.p["bocca_z"]
    f = lambda P: t._volto(P, True)
    xs = np.linspace(0, 4.4, 75)
    ys = -5 - lancia(f, np.stack([xs, xs * 0 - 5, xs * 0 + zb], 1), np.tile([0.0, -1, 0], (75, 1)), 0.0)
    ys = ys + INCASSO + 0.035 * xs ** 2          # l'arcata curva un po' piu' delle labbra
    arco = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
    S, FS = sfera_quad(8)
    S = S / (np.abs(S) ** 5).sum(1, keepdims=True) ** 0.2      # superellissoide: mattoncino dai bordi tondi

    def fila(misure, fessura, taglio, verso, dietro):
        V, F, u = [], [], fessura / 2
        for largo, alto in misure:
            c = u + largo / 2
            u += largo - 0.05                 # appena sovrapposti: fra un dente e l'altro resta un solco, non un vuoto
            p = np.array([np.interp(c, arco, xs), np.interp(c, arco, ys)])
            q = np.array([np.interp(c + .05, arco, xs), np.interp(c + .05, arco, ys)]) - p
            q /= np.linalg.norm(q)
            for s in (1, -1):
                b = S * [largo / 2, 0.17, alto / 2]
                b[:, 0] *= 1 - 0.10 * (0.5 + 0.5 * verso * S[:, 2])            # piu' stretto alla gengiva
                b[:, 1] += 0.17 + dietro - 0.05 * S[:, 0] ** 2 * -1
                P = np.stack([s * (p[0] + b[:, 0] * q[0] - b[:, 1] * q[1]), p[1] + b[:, 0] * q[1] + b[:, 1] * q[0],
                              taglio + 0.060 * p[0] ** 2 + verso * alto / 2 + b[:, 2]], 1)      # l'arcata sale verso i lati, come il sorriso
                F.append((FS if s > 0 else FS[:, ::-1]) + sum(map(len, V)))
                V.append(P)
        return np.vstack(V), np.vstack(F)

    def gengiva(quota, dietro):
        """Cordone lungo l'arcata, sopra o sotto i denti."""
        c = np.linspace(-1, 1, 41) * arco[np.searchsorted(xs, 3.5)]
        P = np.stack([np.sign(c) * np.interp(np.abs(c), arco, xs), np.interp(np.abs(c), arco, ys) + 0.2 + dietro, quota + 0.060 * np.interp(np.abs(c), arco, xs) ** 2], 1)
        th = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        T = np.gradient(P, axis=0)
        N = np.stack([T[:, 1], -T[:, 0], T[:, 2]], 1) / np.linalg.norm(T, axis=1, keepdims=True)
        V = P[:, None] + 0.20 * np.cos(th)[None, :, None] * N[:, None] + 0.30 * np.sin(th)[None, :, None] * np.array([0, 0, 1.0])
        I = np.arange(41 * 16).reshape(41, 16)
        return V.reshape(-1, 3), np.vstack([np.stack([a, np.roll(a, -1), np.roll(b, -1), b], 1) for a, b in zip(I[:-1], I[1:])])
    sotto = zb - 0.82
    B, FB = sfera_quad(12)
    lingua = B * [1.45, 1.9, 0.34]
    lingua[:, 2] -= 0.12 * campana(B[:, 0], 0.18) * (B[:, 2] > 0)                # solco al centro
    lingua += [0, ys[0] + 2.35, zb - 0.52]
    return [("denti_sopra", *fila(SOPRA, FESSURA, zb - 0.52, 1, 0.0), False), ("gengiva_sopra", *gengiva(zb + 0.66, 0.0), False),
            ("denti_sotto", *fila(SOTTO, 0.02, sotto, -1, 0.26), True), ("gengiva_sotto", *gengiva(sotto - 0.70, 0.26), True),
            ("lingua", lingua, FB, True)]


# --- nella scena ------------------------------------------------------------------------------------
def _pilota(presa, indice, chiavi_blender, nome, scala=1.0):
    """Lega un valore a una shape key della testa: chi anima muove solo le chiavi."""
    d = (presa.driver_add("default_value") if indice is None else presa.driver_add("value")).driver
    v = d.variables.new()
    v.name = "k"
    v.targets[0].id_type, v.targets[0].id = "KEY", chiavi_blender
    v.targets[0].data_path = f'key_blocks["{nome}"].value'
    d.expression = f"k * {scala}" if scala != 1.0 else "k"


def _aggancia_peli(ob, t, K):
    """Sopracciglia: ogni punto dei peli porta con se' lo spostamento della pelle sotto per ciascuna chiave."""
    import bpy
    from mathutils.kdtree import KDTree
    pelle = KDTree(len(t.V))
    for i, p in enumerate(t.V):
        pelle.insert(p, i)
    pelle.balance()
    chiavi_blender = ob["testa"].data.shape_keys
    for l, _ in LATI:
        h = ob["sopracciglio_" + l]
        P = np.empty(len(h.data.points) * 3, np.float32)
        h.data.attributes["position"].data.foreach_get("vector", P)
        P = (P.reshape(-1, 3) - [0, 0, leonardo.QUOTA_OCCHI]) * 100
        vicini = np.array([[(j, dist) for _, j, dist in pelle.find_n(p, 8)] for p in P])
        i, w = vicini[..., 0].astype(int), 1 / (vicini[..., 1] ** 2 + 1e-4)
        w /= w.sum(1, keepdims=True)
        nt = bpy.data.node_groups.new("Segue la pelle " + l, "GeometryNodeTree")
        nt.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        nt.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        entra, esce, muovi = (nt.nodes.new(k) for k in ("NodeGroupInput", "NodeGroupOutput", "GeometryNodeSetPosition"))
        somma = None
        for nome, D in K.items():
            q = (D[i] * w[..., None]).sum(1) * 0.01
            if np.abs(q).max() < 2e-5:
                continue
            h.data.attributes.new(nome, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", q.astype(np.float32).ravel())
            a, s = nt.nodes.new("GeometryNodeInputNamedAttribute"), nt.nodes.new("ShaderNodeVectorMath")
            a.data_type, s.operation = "FLOAT_VECTOR", "SCALE"
            a.inputs["Name"].default_value = nome
            nt.links.new(next(o for o in a.outputs if o.name == "Attribute" and o.enabled), s.inputs[0])
            _pilota(s.inputs["Scale"], None, chiavi_blender, nome)
            if somma is None:
                somma = s
            else:
                piu = nt.nodes.new("ShaderNodeVectorMath")
                nt.links.new(somma.outputs[0], piu.inputs[0])
                nt.links.new(s.outputs[0], piu.inputs[1])
                somma = piu
        nt.links.new(entra.outputs[0], muovi.inputs["Geometry"])
        nt.links.new(somma.outputs[0], muovi.inputs["Offset"])
        nt.links.new(muovi.outputs[0], esce.inputs[0])
        h.modifiers.new("Segue la pelle", "NODES").node_group = nt


def _proteggi_occhi(ob, t):
    """L'occhio non puo' bucare la pelle: uno Shrinkwrap appoggia palpebra (file interne) e pelle attorno (con il suo
    spessore) a un guscio nascosto che gira con lo sguardo. A riposo non sposta niente."""
    import bl
    te = ob["testa"]
    for l, s in LATI:
        phi = np.radians(np.linspace(0.05, 179.95, 120))
        V, F, _ = leonardo._rivoluzione(phi, t.p["raggio"] + t._cornea(np.degrees(phi)), 128)
        g = ob["guscio_" + l] = bl.mesh("guscio_" + l, V * 0.01, F)
        g.parent, g.hide_render, g.display_type = ob["occhio_" + l], True, "WIRE"
        I = t.toppe["occhio", s][0]
        attorno = np.linalg.norm(t.V - t.E[s], axis=1) < 5.0
        attorno[np.concatenate([J[15:].ravel() if nome == "occhio" else J.ravel() for (nome, _), (J, _) in t.toppe.items()])] = False
        for nome, quali, scosta in (("palpebra_", I[15:21].ravel(), 0.004), ("contorno_occhio_", np.flatnonzero(attorno), 0.085)):
            gruppo = te.vertex_groups.new(name=nome + l)
            gruppo.add(quali.tolist(), 1.0, "REPLACE")
            m = te.modifiers.new(nome + l, "SHRINKWRAP")
            m.target, m.vertex_group = g, gruppo.name
            m.wrap_method, m.wrap_mode, m.offset = "NEAREST_SURFACEPOINT", "OUTSIDE", scosta * 0.01
            te.modifiers.move(len(te.modifiers) - 1, 0)          # prima della suddivisione


def prepara(ob, mat=None):
    """Aggiunge a una testa di leonardo.costruisci() le chiavi delle espressioni, denti e lingua. `mat` puo' dare
    i materiali "denti" e "gengiva" (anche per la lingua)."""
    import bl
    t, te = ob["testa_dati"], ob["testa"]
    K = chiavi_pronte(t)
    for nome, D in K.items():
        k = te.shape_key_add(name=nome)
        k.data.foreach_set("co", leonardo._metri(t.V + D).astype(np.float32).ravel())
        k.slider_min, k.slider_max = -1.5, 1.5
    # l'interno della bocca e' scuro: e' la sola parte di pelle che non si vede a riposo
    I = t.toppe["bocca", 0][0]
    c = np.empty(len(t.V) * 4, np.float32)
    tinta = te.data.color_attributes["tinta"].data
    tinta.foreach_get("color", c)
    c = c.reshape(-1, 4)
    for riga, w in ((17, .35), (18, .8), (19, 1), (20, 1), (21, 1)):
        c[I[riga], :3] += (np.array(bl.rgb("#7a4038")[:3]) - c[I[riga], :3]) * w
    tinta.foreach_set("color", c.ravel())

    mat = mat or {}
    smalto = mat.get("denti") or bl.principled("Denti", "#d9d0c2", Roughness=0.35)
    rosa = mat.get("gengiva") or bl.principled("Gengiva", "#8f5d55", Roughness=0.5)
    r = lambda V: V - CARDINE
    ang = APRE / 10.0
    for nome, V, F, mobile in denti_e_lingua(t):
        o = ob[nome] = bl.mesh(nome, leonardo._metri(V), F, smalto if "denti" in nome else rosa)
        o.parent = te
        if mobile:
            q = r(V)
            G = np.stack([V[:, 0], V[:, 1] + q[:, 1] * (np.cos(ang) - 1) - q[:, 2] * np.sin(ang),
                          V[:, 2] + q[:, 1] * np.sin(ang) + q[:, 2] * (np.cos(ang) - 1)], 1)
            o.shape_key_add(name="Base")
            k = o.shape_key_add(name="apertura")
            k.data.foreach_set("co", leonardo._metri(G).astype(np.float32).ravel())
            _pilota(k, 0, te.data.shape_keys, "apertura")
        else:
            # con le labbra a «o» i denti di sopra si ritirano: lo spazio dietro il labbro si accorcia
            o.shape_key_add(name="Base")
            for nome_k, su in (("labbra_avanti", 0.6), ("bocca_o", 0.7)):
                k = o.shape_key_add(name=nome_k)
                k.data.foreach_set("co", leonardo._metri(V + [0, 0.25, su]).astype(np.float32).ravel())
                _pilota(k, 0, te.data.shape_keys, nome_k)
    _aggancia_peli(ob, t, K)
    _proteggi_occhi(ob, t)
    return ob


# --- espressioni ------------------------------------------------------------------------------------
# `chiusura` (sx, dx) e `sguardo` vanno a leonardo.posa, il resto sono shape key: un numero per i due lati o (sx, dx)
ESPRESSIONI = {
    "neutro": {},
    "curiosita": dict(
        chiusura=(-0.50, -0.35), sguardo=(5, 13), ciglio_dentro=(0.70, 0.45), ciglio_centro=(1.15, 0.75), ciglio_fuori=(0.75, 0.40),
        apertura=0.45, labbra_avanti=0.9, bocca_o=0.9, angolo_alto=(-0.50, -0.60)),
    "sforzo": dict(
        chiusura=(0.10, 0.16), sguardo=(0, -2), corruga=1.0, ciglio_dentro=(-1.05, -1.20), ciglio_centro=(-0.35, -0.45), ciglio_fuori=(0.30, 0.15),
        palpebra_dentro=-0.8, palpebra_sotto=(1.40, 1.50), guancia=(1.10, 1.25), labbra_strette=1.3, angolo_largo=(0.30, 0.40),
        angolo_alto=(-0.60, -0.45), mento_su=0.35),
    "delusione": dict(
        chiusura=(0.18, 0.21), sguardo=(-5, -12), corruga=0.35, ciglio_dentro=(0.95, 0.80), ciglio_centro=(-0.1, -0.15), ciglio_fuori=(-0.6, -0.65),
        palpebra_fuori=-0.6, palpebra_dentro=0.35, angolo_alto=(-0.60, -0.50), angolo_largo=-0.15, mento_su=0.55),
    "concentrazione": dict(
        chiusura=(0.10, 0.16), sguardo=(-6, -9), corruga=0.8, ciglio_dentro=(-0.65, -1.15), ciglio_centro=(0.15, -0.45), ciglio_fuori=(0.35, 0.05),
        palpebra_dentro=-0.5, palpebra_sotto=0.45, labbra_avanti=1.0, labbra_strette=0.4, bocca_lato=0.85, angolo_alto=(-0.35, -0.55)),
    "sorriso": dict(
        chiusura=(0.06, 0.10), ciglio_dentro=(0.35, 0.25), ciglio_centro=(0.60, 0.50), ciglio_fuori=(0.30, 0.25),
        palpebra_sotto=(1.40, 1.50), guancia=(1.50, 1.35), angolo_alto=(1.0, 0.95), angolo_largo=(1.45, 1.38), denti=0.85, apertura=0.0),
}
# nel sorriso gli occhi arrivano prima: tratto dell'intensita' in cui ogni gruppo compie la sua corsa
TEMPI = {"sorriso": dict(occhi=(0.0, 0.7), bocca=(0.25, 1.0))}
DELLA_BOCCA = ("angolo", "labbra", "bocca", "denti", "apertura", "mento")


def valori(nome, k=1.0):
    """Argomenti per leonardo.posa dell'espressione `nome` a intensita' k (0 = neutro, 1 = piena)."""
    out = {}
    for c, v in ESPRESSIONI[nome].items():
        a, b = TEMPI.get(nome, {}).get("bocca" if c.startswith(DELLA_BOCCA) else "occhi", (0.0, 1.0))
        q = np.clip((k - a) / (b - a), 0, 1)
        if c == "chiusura":
            out["sx"], out["dx"] = (float(x * q) for x in v)
        elif c == "sguardo":
            out[c] = tuple(float(x * q) for x in v)
        elif c in ("corruga", "bocca_lato", "apertura", "denti", "mento_su", "labbra_strette", "labbra_avanti", "bocca_o"):
            out[c] = float(v * q)
        else:
            for (l, _), x in zip(LATI, v if isinstance(v, tuple) else (v, v)):
                out[f"{c}_{l}"] = float(x * q)
    return out


def espressione(ob, nome, k=1.0, **altro):
    """Mette il viso in un'espressione; `altro` sostituisce singoli valori (es. sx, dx per una palpebra che batte)."""
    leonardo.posa(ob, **{**valori(nome, k), **altro})


def controlla(ob, intensita=(0.25, 0.5, 0.75, 1.0)):
    """Stampa per ogni espressione, in mm: gioco minimo fra palpebra e occhio, quanto i denti escono dalle labbra (0 = mai)
    e quanta pelle li copre nel punto piu' sottile. Negativo nel primo numero = la palpebra entra nell'occhio."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t, te = ob["testa_dati"], ob["testa"]
    te.modifiers["Suddivisione"].show_viewport = False
    interno = np.isin(t.F, t.toppe["bocca", 0][0][17:]).any(1)
    F = [tuple(map(int, f)) for f in t.F[~interno]]
    F = [f[:3] if f[2] == f[3] else f for f in F]
    denti = [o for n, o in ob.items() if n.startswith("denti")]

    def vertici(o, dg):
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", V)
        e.to_mesh_clear()
        M = np.array(e.matrix_world)
        return V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    for nome in ESPRESSIONI:
        for k in intensita:
            espressione(ob, nome, k)
            dg = bpy.context.evaluated_depsgraph_get()
            dg.update()
            V = vertici(te, dg)
            gioco = []
            for l, s in LATI:
                M = np.linalg.inv(np.array(ob["occhio_" + l].evaluated_get(dg).matrix_world))
                P = V[t.toppe["occhio", s][0][:21].ravel()] @ M[:3, :3].T + M[:3, 3]
                r = np.linalg.norm(P, axis=1)
                g = np.degrees(np.arccos(np.clip(-P[:, 1] / r, -1, 1)))
                gioco.append(float((r * 100 - t.p["raggio"] - t._cornea(g)).min() * 10))
            pelle = BVHTree.FromPolygons(V.tolist(), F)
            fuori, spessore = 0.0, 9.0
            for o in denti:
                for p in map(Vector, vertici(o, dg).tolist()):
                    c, n, _, d = pelle.ray_cast(p, Vector((0, 1, 0)), 0.015)
                    if c is not None and n.y < 0:
                        fuori = max(fuori, d * 1000)
                    elif (c := pelle.ray_cast(p, Vector((0, -1, 0)), 0.03))[0] is not None:
                        spessore = min(spessore, c[3] * 1000)
            print(f"CONTROLLO {nome:15s} {k:4.2f}  palpebre {gioco[0]:6.3f} {gioco[1]:6.3f}   denti fuori {fuori:5.2f}   coperti da {spessore:5.2f}", flush=True)


if __name__ == "__main__":
    dati, _ = leonardo.testa_pronta()
    print(f"espressioni: {len(chiavi_pronte(dati))} chiavi")
