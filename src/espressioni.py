"""Espressioni di Leonardo: shape key del viso, sopracciglia agganciate alla pelle, denti e lingua, sette espressioni.

    ob = leonardo.costruisci()           # testa neutra
    espressioni.prepara(ob)              # aggiunge chiavi, denti, lingua; vale anche se la testa e' gia' appesa al corpo
    espressioni.espressione(ob, "sorriso", 0.7)                  # da neutro
    espressioni.espressione(ob, "gioia", 0.4, da="sorriso")      # da un'espressione all'altra, gli occhi un po' prima della bocca

.venv/Scripts/python.exe src/espressioni.py            prepara la cache delle chiavi senza occupare la GPU
bash src/gpu.sh src/lookdev_testa.py espressioni       bozze di tutte, di fronte e a tre quarti (vedi li' le opzioni)

Le chiavi si sommano fra loro e accettano anche valori negativi (angolo_alto = -1 abbassa l'angolo della bocca).
Lavorano sui vertici di leonardo.py senza aggiungerne: la pelle scorre lungo le superfici di livello della SDF,
quindi una bocca che si allarga gira attorno alla guancia invece di staccarsene.
"""
import copy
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
LATTE = os.environ.get("DENTI") == "latte"      # denti da latte e le tre gioie di sorriso.py; senza, tutto resta com'era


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


def _maniglie(t, punti, ferme=None):
    """[(x, z, dx, dz)] sulla pelle del volto -> funzione liscia che da' lo spostamento (x, z) in ogni punto dello spazio.
    Fuori dal gruppo di maniglie tutto resta fermo: naso, orbite, fronte, orecchie, mandibola e nuca hanno le loro, a zero
    (`ferme` = [(x, z)] le sostituisce)."""
    if ferme is None:
        ferme = [(0, -2.6), (0, -4.1), (0, 1), (0, 4), (0, 8)] + [(s * x, z) for s in (1, -1) for x, z in (
            (1.5, -2.6), (1.35, -3.9), (1.7, 0), (3, 4), (6, 4.5), (4, 8), (7.8, 1), (4.2, 0), (2.4, -1.4), (4.2, -1.9), (6.2, -1.2), (8.3, -2.5), (8.2, -5.2))]
        ferme += [(0, -9.6), (3, -9.6), (-3, -9.6), (6, -8.6), (-6, -8.6)]
    Q = np.array([*punti, *((x, z, 0, 0) for x, z in ferme)], float)
    A = np.stack([Q[:, 0], Q[:, 0] * 0 - 2, Q[:, 1]], 1)
    A[:, 1] -= lancia(lambda P: t._volto(P, True), A, np.tile([0.0, -1.0, 0.0], (len(A), 1)), 0.0)
    dietro = np.array([(0, 8, 0), (9, 3, 0), (-9, 3, 0), (0, 5, 8), (0, 3, -9), (5, 0, -9), (-5, 0, -9)], float)
    A, B = np.vstack([A, dietro]), np.vstack([Q[:, 2:], np.zeros((len(dietro), 2))])
    n = len(A)
    nucleo = lambda P: np.linalg.norm(P[:, None] - A[None], axis=2) ** 3
    M = np.zeros((n + 4, n + 4))
    M[:n, :n] = nucleo(A)
    M[:n, n], M[:n, n + 1:] = 1, A
    M[n:, :n] = M[:n, n:].T
    c = np.linalg.solve(M, np.vstack([B, np.zeros((4, 2))]))
    return lambda P: np.hstack([nucleo(P), np.ones((len(P), 1)), P]) @ c


def _cotangenti(t):
    """Lati e pesi di diffusione della mesh a riposo; ogni quadrilatero conta con tutte e due le diagonali."""
    F = t.F
    T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]], F[:, [0, 1, 3]], F[:, [1, 2, 3]]])
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    E, W = [], []
    for i in range(3):
        o, a, b = T[:, i], T[:, i - 2], T[:, i - 1]
        u, v = t.V[a] - t.V[o], t.V[b] - t.V[o]
        area = np.linalg.norm(np.cross(u, v), axis=1)
        E.append(np.sort(np.stack([a, b], 1), 1))
        W.append((u * v).sum(1) / np.maximum(area, 1e-9))
    E, dove = np.unique(np.vstack(E), axis=0, return_inverse=True)
    return E, np.bincount(dove.ravel(), np.clip(np.concatenate(W), -5, 5)).clip(1e-3)


def _distendi(t, D, giri, m):
    """Diffonde lo spostamento sulla mesh, dove m: scioglie bozzi e pieghe. Bordi di labbra e palpebre restano dove sono;
    fra labbro di sopra e di sotto non passa niente, perche' li' la mesh e' aperta. I pesi sono le cotangenti: con la media
    semplice, dove le maglie hanno passo irregolare, uno spostamento gia' liscio si riempirebbe di pieghe."""
    E, W, n = *_cotangenti(t), len(D)
    m = m.copy()
    for (nome, _), (I, _) in t.toppe.items():
        if nome in ("occhio", "bocca"):
            m[I[14:]] = False
    grado = np.maximum(np.bincount(E[:, 0], W, n) + np.bincount(E[:, 1], W, n), 1e-9)[:, None]
    for _ in range(giri):
        S = np.stack([np.bincount(E[:, 0], W * D[E[:, 1], j], n) + np.bincount(E[:, 1], W * D[E[:, 0], j], n) for j in range(D.shape[1])], 1) / grado
        D = np.where(m[:, None], 0.4 * D + 0.6 * S, D)
    return D


def _mela(x, z):
    """Guancia che si raccoglie sotto l'occhio (rilievo in cm, su coordinate del lato)."""
    return 0.60 * np.exp(-((x - 5.1) / 2.2) ** 2 - ((z + 3.75) / 1.65) ** 2) + 0.34 * np.exp(-((x - 6.9) / 1.8) ** 2 - ((z + 5.1) / 2.2) ** 2)


def sorrisi(t):
    """{chiave: spostamento}: la mezzaluna a labbra chiuse (bocca_sorriso) e quella aperta (bocca_gioia), un lato per volta.
    larga = semilarghezza della bocca, zc e za = quota del centro e degli angoli, su e giu = quanto si scostano le labbra."""
    x, z = t.V[:, 0], t.V[:, 2]
    L = t.p["bocca_l"]
    d, sopra, sciolto = _lembi(t)
    davanti = gradino(-t.V[:, 1], 0.5, 5.0) * sciolto
    f = lambda P: t._volto(P, True)
    out = {}
    for nome, larga, zc, za, su, giu in (("sorriso", 3.80, -6.14, -4.92, 0.0, 0.0), ("gioia", 4.36, -6.00, -4.58, 0.20, 1.00)):
        u = np.linspace(-1, 1, 15)
        riga = [(L * a, t._bocca_z(L * a), (larga - L) * a, zc + (za - zc) * abs(a) ** 2.2 + 0.05 * a - t._bocca_z(L * a)) for a in u]
        if nome == "gioia":                                      # verso l'angolo la riga smette di salire: niente punta all'insu'
            riga = [(a, b, c, e - 0.17 * gradino(abs(a) / L, 0.70, 1.0)) for a, b, c, e in riga]
        k = min((larga - L) / 1.9, 1.0)
        # oltre l'angolo lo spostamento cala piano piano: senza, la pelle si ammucchierebbe a meta' guancia
        riga += [(s * a, b, s * c * k, e * k) for s in (1, -1) for a, b, c, e in ((3.0, -4.1, 0.55, 0.42), (4.6, -3.7, 0.30, 0.35), (6.2, -4.3, 0.22, 0.32), (3.2, -5.65, 1.70, 1.12), (4.5, -5.6, 1.05, 0.70), (5.8, -5.7, 0.55, 0.45), (3.0, -7.1, 0.95, 0.45), (4.8, -7.3, 0.60, 0.28), (6.6, -7.0, 0.25, 0.15))]
        m = np.flatnonzero(davanti > 1e-4)
        w = _maniglie(t, riga)(t.V[m]) * davanti[m, None]
        q = np.clip(1 - np.abs(x / L) ** 3, 0, 1) ** 0.85             # alta quasi uguale per due terzi, poi si chiude fino all'angolo
        apre = np.where(sopra, su * np.exp(-np.abs(d) / 0.9), -giu * np.exp(-np.abs(d) / 1.7)) * q
        scorre = np.zeros_like(t.V)
        scorre[m, 0], scorre[m, 2] = w[:, 0], w[:, 1] + apre[m] * davanti[m]

        # la spinta della guancia si ferma prima del bordo della palpebra, che altrimenti mostrerebbe il risvolto
        lontano = np.min([gradino(np.hypot(x - t.E[s][0], z - t.E[s][2]), 3.0, 4.2) for s in (1, -1)], 0)

        def rilievo(P):
            a, b = np.abs(P[:, 0]), P[:, 2]
            Q = np.stack([a, b, 0 * a], 1)
            piega = tubo(Q, [(larga - 0.9, za + 0.95, 0), (larga - 0.1, za + 0.62, 0), (larga + 0.38, za + 0.12, 0), (larga + 0.38, za - 0.45, 0)], [0, 0, 0, 0])
            r = -(0.10 if nome == "sorriso" else 0.22) * campana(piega, 0.55) * gradino(a, larga - 1.4, larga)
            r -= (0.17 * campana(np.hypot(a - larga - 0.12, b - za), 0.55) if nome == "sorriso"
                  else 0.26 * campana(np.hypot(a - larga - 0.30, b - za - 0.10), 0.85))          # l'angolo si infossa nella guancia
            if nome == "gioia":          # la guancia sale a premere sotto la palpebra
                return r + 1.45 * k * _mela(a, b) + lontano[np.abs(scorre).max(1) > 1e-5] * (0.35 * _mela(a, b - 0.5) + 0.16 * np.exp(-((a - 4.7) / 1.9) ** 2 - ((b + 2.6) / 0.8) ** 2))
            return r + 1.45 * k * _mela(a, b)          # la guancia raccolta sopra l'angolo
        scorre = _distendi(t, scorre, 25, davanti > 0)
        D = _scorri(t, scorre, lambda P: rilievo(P) * davanti[np.abs(scorre).max(1) > 1e-5], 0 * t.V, (1, 1, 1, 0.95, 0.85))
        for l, s in LATI:
            out[f"bocca_{nome}_{l}"] = D * gradino(s * x, -1.6, 1.6)[:, None]
    # la guancia: scorre in su e si raccoglie in una mela che spinge la palpebra di sotto
    for l, s in LATI:
        g = _maniglie(t, [(s * a, b, s * c, e) for a, b, c, e in ((5.0, -4.2, 0.06, 0.40), (6.6, -4.4, 0.08, 0.28), (3.6, -3.7, 0.0, 0.25), (4.6, -3.0, 0, 0.38), (6.0, -3.0, 0, 0.30))]
                      + [(L * a, t._bocca_z(L * a), 0, 0) for a in np.linspace(-1, 1, 9)] + [(s * 4.5, -7.0, 0, 0.1)])
        lato = davanti * gradino(s * x, 0.6, 2.4)
        m = np.flatnonzero(lato > 1e-4)
        scorre = np.zeros_like(t.V)
        scorre[m[:, None], [0, 2]] = g(t.V[m]) * lato[m, None]
        out["guancia_" + l] = _scorri(t, scorre, lambda P: _mela(s * P[:, 0], P[:, 2]) * lato[np.abs(scorre).max(1) > 1e-5], 0 * t.V)
    return out


def aggrotta(t, s):
    """Sopracciglio aggrottato: ruota quasi rigido attorno al terzo esterno, la testa scende verso il naso e la coda sale un po'.
    A 1 la corda scende verso il naso di circa 11 gradi. In mezzo una piega corta e morbida."""
    q = t.p["ciglio_sx" if s > 0 else "ciglio_dx"]
    muovi = ((2.05, 0.36, -0.28, -1.88), (3.2, 0.47, -0.14, -1.62), (4.6, 0.25, 0.0, -1.12), (5.9, -0.22, 0.0, -0.46), (6.9, -0.90, 0.0, 0.28),
             (1.0, 0.3, -0.10, -1.0), (2.2, 2.0, -0.10, -0.95), (4.4, 2.0, 0.0, -0.40), (6.4, 1.2, 0.0, 0.25))
    ferme = [(-s * 1.4, 3), (-s * 4, 4), (0, -1), (0, 9)] + [(s * x, z) for x, z in ((3, 7.5), (6, 7), (8.3, 2.5), (7.9, 0.5), (4.2, 0.6), (2.6, 0.2), (1.6, -0.3), (5.8, 0.4), (4, -2), (7, -3))]
    w = _maniglie(t, [(s * x, q + z, s * dx, dz) for x, z, dx, dz in muovi], ferme)
    _, _, sciolto = _lembi(t)
    peso = gradino(-t.V[:, 1], 0.5, 5.0) * sciolto * gradino(s * t.V[:, 0], -1.2, 1.2) * gradino(t.V[:, 2], -0.8, 1.2)
    m = np.flatnonzero(peso > 1e-4)
    scorre = np.zeros_like(t.V)
    scorre[m[:, None], [0, 2]] = w(t.V[m]) * peso[m, None]
    scorre = _distendi(t, scorre, 25, peso > 1e-4)
    # fra sopracciglio e palpebra lo spostamento cala in modo uniforme: dove cala di colpo la pelle si scavalca e fa un taglio
    I = t.toppe["occhio", s][0]
    scorre[I[14:]] = 0          # bordo e risvolto della palpebra fermi, altrimenti il risvolto spunta sull'iride
    x, z = s * t.V[:, 0], t.V[:, 2]
    cala = (t.V[:, 1] < -3) & (x > 0.9) & (x < 7.6) & (z > -0.6) & (z < q - 0.45 + np.interp(x, *np.transpose(leonardo.arco_ciglio(0))))
    scorre = _distendi(t, scorre, 900, cala)

    def rilievo(P):
        a, b = s * P[:, 0], P[:, 2] - q + 1.0
        return (0.10 * campana(a - 1.35, 0.6) - 0.09 * campana(a - 0.6, 0.32)) * campana(b, 0.9) * gradino(a, -0.3, 0.5)
    return _scorri(t, scorre, lambda P: rilievo(P) * peso[np.abs(scorre).max(1) > 1e-5], 0 * t.V)


def palpebra_ride(t, s, gradi=36.0):
    """La palpebra di sotto sale di `gradi` spinta dalla guancia: attorno la pelle si riadagia sull'occhio come se l'apertura
    fosse nata cosi', invece di lasciare un gradino dove stava il bordo."""
    n = "apertura_sx" if s > 0 else "apertura_dx"
    a, b, c = t.p[n]
    r = copy.copy(t)
    r.p = {**t.p, n: (a, b, c - gradi)}
    r._orbite()
    I, th = t.toppe["occhio", s]
    D = np.zeros_like(t.V)
    D[I[14:]] = (r.toppa_occhio(s, th) - t.toppa_occhio(s, th))[14:]
    u = (1 - (1 - np.linspace(0, 1, 15)[:14]) ** 1.45)[:, None, None]
    D[I[:14]] = u * D[I[14]]          # gli anelli si distribuiscono fra il contorno, che resta fermo, e il bordo salito
    dist = np.linalg.norm(t.V - t.E[s], axis=1)
    m = (dist < 6.5) & (t.V[:, 1] < -3) & (t.V[:, 0] * s > 0.3)
    for (nome, _), (J, _) in t.toppe.items():
        m[J[14:] if nome == "occhio" else J] = False
    m = np.flatnonzero(m)
    P = t.V[m] + D[m]
    f, f0 = lambda Q: r._volto(Q, True), t._volto(t.V[m], True)
    for _ in range(8):
        g, v = gradiente(f, P, valore=True)
        P -= (np.clip(v - f0, -0.15, 0.15) / np.maximum((g * g).sum(1), 0.05))[:, None] * g
    D[m] = D[m] + (P - t.V[m] - D[m]) * (1 - gradino(dist[m], 3.3, 5.8))[:, None]
    quali = np.zeros(len(D), bool)
    quali[m] = True
    return _distendi(t, D, 20, quali)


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
        # guancia gonfia d'aria, tesa e tonda di fianco alla bocca
        chiave("guancia_gonfia_" + l, dx=s * 0.12 * campana(sx - 4.6, 1.8) * campana(z + 5.9, 1.8),
               sporge=1.30 * np.exp(-((sx - 5.4) / 2.2) ** 2 - ((z + 5.0) / 1.9) ** 2))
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


def _scorri(t, scorre, sporge, libero, sacca=(1.0, 0.95, 0.85, 0.7, 0.5)):
    """Vertici spostati restando alla stessa quota della SDF del volto (senza naso ne' labbra, che viaggiano con la pelle).
    `sporge` puo' essere una funzione dei punti gia' spostati; `sacca` = quanto l'interno della bocca segue il labbro."""
    rilievo = sporge if callable(sporge) else None
    m = np.flatnonzero((np.abs(scorre).max(1) > 1e-5) | (False if rilievo else np.abs(sporge) > 1e-5))
    f = lambda P: t._volto(P, True)
    A = t.V[m]
    P = A + scorre[m]
    f0 = f(A)
    for _ in range(7):
        g, v = gradiente(f, P, valore=True)
        e = g * [0.1, 1, 0.1]          # quasi solo avanti e indietro: di fronte il punto resta dove lo si e' messo
        P -= (np.clip(v - f0, -0.5, 0.5) / np.maximum((g * e).sum(1), 0.02))[:, None].clip(-1.5, 1.5) * e
    g = gradiente(f, P)
    P += (rilievo(P) if rilievo else sporge[m])[:, None] * g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
    D = libero.copy()
    D[m] += P - A
    # l'interno della bocca segue il bordo del labbro, sempre meno verso il fondo
    I = t.toppe["bocca", 0][0]
    for k, w in zip(range(17, 22), sacca):
        D[I[k]] = D[I[16]] * w
    return D


def chiavi(t):
    """{nome: spostamento (n, 3) in cm rispetto alla testa neutra}."""
    out, davanti = {}, t.V[:, 1] < -2
    for nome, (scorre, sporge, libero) in campi(t).items():
        # si liscia il moto e solo dopo si rimette la pelle sul volto: al contrario la diffusione la increspa
        if nome.startswith(("ciglio", "corruga", "labbra_avanti", "bocca", "guancia")):
            A = _distendi(t, np.column_stack([scorre, sporge, libero]), 30, davanti)
            scorre, sporge, libero = A[:, :3], A[:, 3], A[:, 4:]
        out[nome] = _scorri(t, scorre, sporge, libero)
    out |= sorrisi(t)
    for l, s in LATI:
        for nome, gradi in (("dentro", (12.0, 0, 0)), ("fuori", (0, 12.0, 0)), ("sotto", (0, 0, 14.0))):
            out[f"palpebra_{nome}_{l}"] = t.posa(palpebre={s: gradi}) - t.V
        out["palpebra_ride_" + l] = palpebra_ride(t, s)
        out["aggrotta_" + l] = aggrotta(t, s)
    return out


def chiavi_pronte(t):
    """Come chiavi(), da cache se testa e codice sono gli stessi."""
    codice = [inspect.getsource(x) for x in (_lembi, _maniglie, _cotangenti, _distendi, _mela, sorrisi, aggrotta, palpebra_ride, campi, _scorri, chiavi)]
    firma = hashlib.sha1(repr((codice, APRE)).encode() + t.V.tobytes()).hexdigest()[:12]
    cartella = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", ".cache", leonardo.VARIANTE)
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
SOPRA = (.96, .83, .80, .86, 1.05)          # larghezza dei denti di sopra dal centro: una fascia sola, i solchi appena accennati
SOTTO = ((.54, .62), (.56, .62), (.60, .62), (.70, .56))
INCASSO = 0.42         # dalla pelle delle labbra alla faccia dei denti


def denti_e_lingua(t):
    """[(nome, V, F, si muove con la mandibola)] in cm."""
    zb = t.p["bocca_z"]
    f = lambda P: t._volto(P, True)
    xs = np.linspace(0, 4.4, 75)
    ys = -5 - lancia(f, np.stack([xs, xs * 0 - 5, xs * 0 + zb], 1), np.tile([0.0, -1, 0], (75, 1)), 0.0)
    ys = ys + INCASSO + 0.004 * xs ** 2          # l'arcata curva un po' piu' delle labbra
    arco = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
    S, FS = sfera_quad(8)
    S = S / (np.abs(S) ** 8).sum(1, keepdims=True) ** (1 / 8)      # superellissoide: mattoncino dai bordi tondi

    def fila(misure, fessura, taglio, verso, dietro):
        V, F, u = [], [], fessura / 2
        for largo, alto in misure:
            c = u + largo / 2
            u += largo - 0.08                 # appena sovrapposti: fra un dente e l'altro resta un solco, non un vuoto
            p = np.array([np.interp(c, arco, xs), np.interp(c, arco, ys)])
            q = np.array([np.interp(c + .05, arco, xs), np.interp(c + .05, arco, ys)]) - p
            q /= np.linalg.norm(q)
            for s in (1, -1):
                b = S * [largo / 2, 0.17, alto / 2]
                b[:, 0] *= 1 - 0.05 * (0.5 + 0.5 * verso * S[:, 2])            # piu' stretto alla gengiva
                b[:, 1] += 0.17 + dietro - 0.05 * S[:, 0] ** 2 * -1
                a = p[0] + b[:, 0] * q[0]
                P = np.stack([s * (a - b[:, 1] * q[1]), p[1] + b[:, 0] * q[1] + b[:, 1] * q[0],
                              taglio + 0.085 * a ** 2 + verso * alto / 2 + b[:, 2]], 1)      # l'arcata sale verso i lati, come il sorriso, senza gradini
                F.append((FS if s > 0 else FS[:, ::-1]) + sum(map(len, V)))
                V.append(P)
        return np.vstack(V), np.vstack(F)

    def fascia(misure, alto, taglio):
        """I denti di sopra in un pezzo solo: contati uno a uno sembrano una dentiera. Il bordo segue il labbro di sotto della gioia."""
        fine = sum(misure)
        c = np.linspace(-fine, fine, 401)
        x, a = np.sign(c) * np.interp(np.abs(c), arco, xs), np.abs(c)
        solco = 0.022 * np.exp(-(c / 0.030) ** 2) + sum(0.007 * np.exp(-((a - u) / 0.035) ** 2) for u in np.cumsum(misure)[:-1])
        th = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        sez = np.stack([np.cos(th), np.sin(th)], 1)
        sez /= (np.abs(sez) ** 5).sum(1, keepdims=True) ** (1 / 5)
        punta = np.sqrt(np.clip(1 - ((a - fine + 0.75) / 0.75).clip(0) ** 2, 0.01, 1))             # le due estremita' si chiudono tonde
        P = np.stack([x, np.interp(a, arco, ys) + 0.17 + solco, taglio + 0.068 * x ** 2 + 0.0030 * x ** 4 + alto / 2], 1)
        T = np.gradient(P, axis=0)
        N = np.stack([T[:, 1], -T[:, 0], 0 * x], 1) / np.linalg.norm(T[:, :2], axis=1, keepdims=True)
        V = P[:, None] + 0.17 * (punta[:, None] * sez[None, :, 0])[..., None] * N[:, None] + alto / 2 * (punta[:, None] * sez[None, :, 1])[..., None] * np.array([0, 0, 1.0])
        I = np.arange(401 * 40).reshape(401, 40)
        return V.reshape(-1, 3), np.vstack([np.stack([p, np.roll(p, -1), np.roll(q, -1), q], 1) for p, q in zip(I[:-1], I[1:])])

    def gengiva(quota, dietro):
        """Cordone lungo l'arcata, sopra o sotto i denti."""
        c = np.linspace(-1, 1, 41) * arco[np.searchsorted(xs, 3.5)]
        P = np.stack([np.sign(c) * np.interp(np.abs(c), arco, xs), np.interp(np.abs(c), arco, ys) + 0.2 + dietro, quota + 0.085 * np.interp(np.abs(c), arco, xs) ** 2], 1)
        th = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        T = np.gradient(P, axis=0)
        N = np.stack([T[:, 1], -T[:, 0], T[:, 2]], 1) / np.linalg.norm(T, axis=1, keepdims=True)
        V = P[:, None] + 0.20 * np.cos(th)[None, :, None] * N[:, None] + 0.30 * np.sin(th)[None, :, None] * np.array([0, 0, 1.0])
        I = np.arange(41 * 16).reshape(41, 16)
        return V.reshape(-1, 3), np.vstack([np.stack([a, np.roll(a, -1), np.roll(b, -1), b], 1) for a, b in zip(I[:-1], I[1:])])
    sotto = zb - 0.82
    B, FB = sfera_quad(12)
    lingua = B * [1.35, 1.8, 0.28]
    lingua[:, 2] -= 0.12 * campana(B[:, 0], 0.18) * (B[:, 2] > 0)                # solco al centro
    lingua += [0, ys[0] + 2.45, zb - 0.50]
    return [("denti_sopra", *fascia(SOPRA, 1.30, zb - 0.52), False), ("gengiva_sopra", *gengiva(zb + 0.66, 0.0), False),
            ("denti_sotto", *fila(SOTTO, 0.02, sotto, -1, 0.26), True), ("gengiva_sotto", *gengiva(sotto - 0.40, 0.42), True),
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
        P = leonardo._cm(P.reshape(-1, 3))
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
    if leonardo.VARIANTE:
        leonardo.cinque_anni.ritira_risvolto(t, K)
    if LATTE:
        import sorriso
        K = {**K, **sorriso.chiavi_pronte(t)}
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
    for nome, V, F, ombra, spostati in sorriso.pezzi(t) if LATTE else ():
        o = ob[nome] = bl.mesh(nome, leonardo._metri(V), F, smalto if "denti" in nome else rosa)
        o.parent = te
        o.data.attributes.new("ombra", "FLOAT", "POINT").data.foreach_set("value", ombra.astype(np.float32))
        o.shape_key_add(name="Base")
        for chiave, G in spostati.items():
            k = o.shape_key_add(name=chiave)
            k.slider_max = 1.5
            k.data.foreach_set("co", leonardo._metri(G).astype(np.float32).ravel())
            _pilota(k, 0, te.data.shape_keys, chiave)
    for nome, V, F, mobile in () if LATTE else denti_e_lingua(t):
        o = ob[nome] = bl.mesh(nome, leonardo._metri(V), F, smalto if "denti" in nome else rosa)
        o.parent = te
        if mobile:
            q = r(V)
            G = np.stack([V[:, 0], V[:, 1] + q[:, 1] * (np.cos(ang) - 1) - q[:, 2] * np.sin(ang),
                          V[:, 2] + q[:, 1] * np.sin(ang) + q[:, 2] * (np.cos(ang) - 1)], 1)
            if nome == "lingua":
                G[:, 2] += 0.8                  # resta alta: scendendo con la mandibola spariva dietro il labbro e la bocca era un buco nero
            o.shape_key_add(name="Base")
            k = o.shape_key_add(name="apertura")
            k.data.foreach_set("co", leonardo._metri(G).astype(np.float32).ravel())
            _pilota(k, 0, te.data.shape_keys, "apertura")
            for l, _ in LATI:          # nella gioia la mandibola scende gia' nella chiave della bocca, meta' per lato
                k = o.shape_key_add(name="bocca_gioia_" + l)
                k.data.foreach_set("co", leonardo._metri(V + [0, 0.10 if nome == "lingua" else 0.55, -0.22 if nome == "lingua" else -0.36]).astype(np.float32).ravel())
                _pilota(k, 0, te.data.shape_keys, "bocca_gioia_" + l)
        else:
            # con le labbra a «o» i denti di sopra si ritirano: lo spazio dietro il labbro si accorcia
            o.shape_key_add(name="Base")
            # nella gioia scendono, meta' per lato, fin quasi a toccare il labbro di sotto: resta solo una riga d'ombra
            giu = (-6.92 - (t.p["bocca_z"] - 0.52)) / 2
            for nome_k, dietro, su in (("labbra_avanti", 0.25, 0.6), ("bocca_o", 0.25, 0.7), ("bocca_gioia_sx", 0, giu), ("bocca_gioia_dx", 0, giu)):
                k = o.shape_key_add(name=nome_k)
                k.data.foreach_set("co", leonardo._metri(V + [0, dietro, su]).astype(np.float32).ravel())
                _pilota(k, 0, te.data.shape_keys, nome_k)
    _aggancia_peli(ob, t, K)
    _proteggi_occhi(ob, t)
    return ob


# --- espressioni ------------------------------------------------------------------------------------
# `chiusura` (sx, dx) e `sguardo` vanno a leonardo.posa, il resto sono shape key: un numero per i due lati o (sx, dx)
ESPRESSIONI = {
    # attento, non assonnato: iride appena piu' bassa e palpebra di sotto appena piu' su, cosi' resta meno bianco sotto
    "neutro": dict(chiusura=(-0.02, -0.045), sguardo=(0, -3), palpebra_ride=0.045),
    "curiosita": dict(
        chiusura=(-0.50, -0.35), sguardo=(5, 13), ciglio_dentro=(0.70, 0.45), ciglio_centro=(1.15, 0.75), ciglio_fuori=(0.75, 0.40),
        apertura=0.45, labbra_avanti=0.55, bocca_o=0.75, angolo_alto=(-0.50, -0.60)),
    "sforzo": dict(
        chiusura=(0.0, 0.05), sguardo=(0, 0), corruga=1.0, aggrotta=(0.70, 0.76),
        palpebra_ride=(0.93, 1.0), guancia_gonfia=(1.0, 0.85), labbra_strette=0.9, labbra_avanti=0.85,
        angolo_alto=(-0.55, -0.45), mento_su=0.8),
    "delusione": dict(
        chiusura=(0.30, 0.33), sguardo=(-5, -17), corruga=0.35, ciglio_dentro=(0.95, 0.80), ciglio_centro=(-0.1, -0.15), ciglio_fuori=(-0.6, -0.65),
        palpebra_fuori=-0.6, palpebra_dentro=0.35, angolo_alto=(-0.60, -0.50), angolo_largo=-0.15, mento_su=0.55),
    "concentrazione": dict(
        chiusura=(0.03, 0.08), sguardo=(-2, -14), corruga=0.45, aggrotta=(0.74, 0.74),
        palpebra_ride=0.20, labbra_avanti=0.6, labbra_strette=0.4, bocca_lato=0.30, angolo_largo=(-0.34, -0.10), angolo_alto=(-0.75, -0.55)),
    "sorriso": dict(
        chiusura=(-0.12, -0.08), ciglio_dentro=(0.35, 0.25), ciglio_centro=(0.60, 0.50), ciglio_fuori=(0.30, 0.25),
        palpebra_ride=(0.69, 0.73), bocca_sorriso=(1.0, 0.94)),
    "gioia": dict(
        chiusura=(-0.16, -0.10), sguardo=(0, 3), palpebra_dentro=0.3, palpebra_fuori=0.3, ciglio_dentro=(0.65, 0.55), ciglio_centro=(0.75, 0.65), ciglio_fuori=(1.60, 1.45),
        palpebra_ride=(0.97, 1.0), bocca_gioia=(1.0, 0.96)),
}
# gli occhi arrivano prima della bocca: tratto del passaggio in cui ogni gruppo compie la sua corsa
TEMPI = {"sorriso": dict(occhi=(0.0, 0.7), bocca=(0.25, 1.0)), "gioia": dict(occhi=(0.0, 0.75), bocca=(0.2, 1.0))}
if LATTE:                  # le bocche stanno in sorriso.py
    ESPRESSIONI |= {
        # capisce: occhi grandi ma con la palpebra di sotto gia' tirata su, altrimenti sarebbe spavento
        "scoperta": dict(
            chiusura=(-0.36, -0.28), sguardo=(2, 5), ciglio_dentro=(0.75, 0.55), ciglio_centro=(1.35, 1.05), ciglio_fuori=(1.15, 0.85),
            palpebra_ride=(0.42, 0.46), apertura=0.38, bocca_scoperta=(1.0, 0.92)),
        # la guancia sinistra tira piu' della destra
        "felice": dict(
            chiusura=(-0.16, -0.12), sguardo=(0, 2), palpebra_dentro=(-0.15, -0.35), palpebra_fuori=(-0.1, -0.3), ciglio_dentro=(0.30, 0.12), ciglio_centro=(1.00, 0.72), ciglio_fuori=(1.15, 0.85),
            palpebra_luna=(0.72, 0.78), apertura=0.16, bocca_felice=(1.0, 0.90), angolo_alto=(0.18, 0.0)),
        "risata": dict(
            chiusura=(-0.10, -0.08), sguardo=(0, 0), palpebra_dentro=(-0.85, -0.95), palpebra_fuori=(-0.60, -0.75), palpebra_luna=(1.12, 1.05), ciglio_dentro=(0.32, 0.22), ciglio_centro=(1.00, 0.85), ciglio_fuori=(0.95, 0.80),
            apertura=0.95, bocca_risata=(1.0, 0.95)),
    }
    TEMPI |= {"scoperta": dict(occhi=(0.0, 0.65), bocca=(0.25, 1.0)), "felice": dict(occhi=(0.0, 0.75), bocca=(0.2, 1.0)), "risata": dict(occhi=(0.0, 0.8), bocca=(0.1, 1.0))}
# gradi della testa che accompagnano l'espressione: X (negativo = mento su) e Y (inclina verso una spalla). Li applica la scena
TESTA = {"scoperta": (-3, 0), "felice": (-2, 4), "risata": (-6, -4)}
DELLA_BOCCA = ("angolo", "labbra", "bocca", "denti", "apertura", "mento")
UNICHE = ("corruga", "bocca_lato", "bocca_o", "apertura", "denti", "mento_su", "labbra_strette", "labbra_avanti")


def _piena(nome):
    """L'espressione a piena intensita' come {argomento di leonardo.posa: numero}; lo sguardo in due voci."""
    out = {}
    for c, v in ESPRESSIONI[nome].items():
        if c in UNICHE:
            out[c] = v
            continue
        a, b = v if isinstance(v, tuple) else (v, v)
        voci = {"chiusura": ("sx", "dx"), "sguardo": ("sguardo_x", "sguardo_z")}.get(c, (c + "_sx", c + "_dx"))
        out[voci[0]], out[voci[1]] = a, b
    return out


def valori(nome, k=1.0, da="neutro"):
    """Argomenti per leonardo.posa a meta' strada fra `da` (k = 0) e `nome` (k = 1)."""
    A, B = _piena(da), _piena(nome)
    out = {}
    for c in {**A, **B}:
        a, b = TEMPI.get(nome, {}).get("bocca" if c.startswith(DELLA_BOCCA) else "occhi", (0.0, 1.0))
        q = float(np.clip((k - a) / (b - a), 0, 1))
        out[c] = float(A.get(c, 0.0) * (1 - q) + B.get(c, 0.0) * q)
    out["sguardo"] = out.pop("sguardo_x", 0.0), out.pop("sguardo_z", 0.0)
    return out


def espressione(ob, nome, k=1.0, da="neutro", **altro):
    """Mette il viso in un'espressione, o fra due: espressione(ob, "gioia", 0.4, da="sorriso").
    `altro` sostituisce singoli valori (es. sx, dx per una palpebra che batte)."""
    leonardo.posa(ob, **{**valori(nome, k, da), **altro})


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
    for nome, da in [*((n, "neutro") for n in ESPRESSIONI), ("gioia", "sorriso")]:
        for k in intensita:
            espressione(ob, nome, k, da)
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
            print(f"CONTROLLO {nome:15s} da {da:8s} {k:4.2f}  palpebre {gioco[0]:6.3f} {gioco[1]:6.3f}   denti fuori {fuori:5.2f}   coperti da {spessore:5.2f}", flush=True)


if __name__ == "__main__":
    dati, _ = leonardo.testa_pronta()
    print(f"espressioni: {len(chiavi_pronte(dati))} chiavi")
