"""Vestiti di Leonardo: felpa, pantaloncini, tessuti di scarpe e calzini.

    .venv/Scripts/python.exe src/vestiti.py          prima di tutto: forma e tappe finiscono in render/.cache
    ob = corpo.costruisci(...)
    vestiti.costruisci(ob)                           aggiunge ob["felpa"], ob["pantaloncini"], maschera la pelle coperta, veste le scarpe
    vestiti.applica_posa(ob, fase, altalena, ...)    stessi argomenti di corpo.applica_posa, che chiama lei
    vestiti.verifica(ob, altalena)                   misura compenetrazioni e continuita'

Tecnica: pesi dello scheletro piu' una shape key correttiva per tappa, come il corpo. La forma a riposo e' scolpita sul concept
(sezioni piu' pieghe scritte a mano); i correttivi vengono da un rilassamento della stoffa (XPBD) che parte dal seduto e scorre
con continuita' verso le due pose estreme: le pieghe si trasformano l'una nell'altra e nel render non si simula niente.

Qui si lavora in centimetri nel riferimento di corpo.py; i metri arrivano solo in `costruisci`.
"""
import functools
import hashlib
import os
import pickle
import sys
import time

import numpy as np

import corpo
from corpo import IO, _direz, _griglia
from geo import *

# --- forma ----------------------------------------------------------------------------------------
# Sezioni misurate sulle sagome di concept/leonardo-B-viste.png: quota, mezza larghezza, davanti (y), dietro (y)
FELPA = np.array([
    (43.0, 11.5, -9.0, 8.3), (44.0, 11.6, -9.3, 8.6), (45.6, 11.9, -9.7, 8.9), (46.7, 12.1, -10.0, 9.1), (47.8, 12.55, -10.5, 9.5), (49.5, 12.75, -10.7, 9.6),
    (52.0, 12.55, -10.6, 9.4), (55.0, 11.95, -10.3, 9.1), (58.0, 11.45, -9.95, 8.9), (62.0, 11.2, -9.2, 8.85), (66.0, 11.3, -8.3, 8.75),
    (70.0, 11.4, -7.1, 8.4), (72.0, 11.3, -6.4, 8.05), (74.0, 10.75, -5.45, 7.6), (76.0, 9.3, -4.5, 6.95), (77.5, 7.3, -3.95, 6.4), (79.0, 5.4, -3.6, 5.9), (82.0, 4.8, -3.4, 5.5)])
# giro cucito del collo; da li' le coste salgono di `coste` e rientrano verso il collo di `chiude` (quota di ogni semiasse): stese
# sulle spalle, non in piedi
SCOLLO = dict(centro=(0, .95), mezzi=(5.3, 4.8), alto=77.9, davanti=1.9, coste=.80, chiude=(.195, .085))
ORLO_FELPA, ALTE_COSTE = 43.8, 3.0
MANICA_R = [(0, 5.85), (4.0, 5.4), (8.0, 4.95), (12.0, 4.65), (15.0, 4.6), (18.0, 4.3), (22, 4.2)]      # raggio lungo il braccio, da spalla
POLSINO = (18.7, 21.3)                    # cm dalla spalla: dove comincia e dove finisce
POLSINO_R = 3.35

N_BUSTO, RIGHE_SOTTO, RIGHE_FORO, RIGHE_SOPRA, RIGHE_COLLO, RIGHE_ORLO = 120, 25, 17, 12, 4, 6
MEZZO_FORO = 6                            # colonne ai lati della mezzeria del foro
N_MANICA = 2 * (2 * MEZZO_FORO + RIGHE_FORO)
RIGHE_MANICA, RIGHE_POLSINO = 46, 6


def _tab(z, k, T=FELPA):
    c = corpo._profilo(tuple(T[:, 0]), tuple(T[:, k]))
    return np.interp(z, c[:, 0], c[:, 1])


def _asse_braccio(s):
    """Punto e tangente lungo il braccio a riposo, a s cm dalla spalla: il gomito e' raccordato."""
    a, b = corpo.OSSA["braccio"][3][1], corpo.OSSA["avambraccio"][3][1]
    u = np.linspace(-3, 27, 601)
    w = gradino(u - corpo.L_BRACCIO, -4, 4)[:, None]
    T = _direz(a * (1 - w) + b * w)
    P = np.cumsum(T, 0) * (u[1] - u[0])
    P += corpo.SPALLA - (0, 0, .7) - P[60]
    # la manica pende: la stoffa sta appoggiata sopra il braccio e abbonda sotto
    P += np.array([-.62, 0, -.55]) * (gradino(u, 6.5, 12.5) * (1 - .55 * gradino(u, 16, 20)))[:, None]
    return (np.stack([np.interp(s, u, P[:, j]) for j in range(3)], -1), _direz(np.stack([np.interp(s, u, T[:, j]) for j in range(3)], -1)))


def _busto(P):
    z = P[:, 2]
    a, da, die = _tab(z, 1), _tab(z, 2), _tab(z, 3)
    c, b = (da + die) / 2, (die - da) / 2
    k = (np.abs(P[:, 0] / a) ** 2.35 + np.abs((P[:, 1] - c) / b) ** 2.35) ** (1 / 2.35)
    return (k - 1) * np.minimum(a, b)


_S = np.linspace(0, 24, 49)
_ASSE = _asse_braccio(_S)[0]


def _maniche(P):
    q = np.c_[np.sqrt(P[:, 0] ** 2 + .01), P[:, 1:]]
    r = corpo._profilo(tuple(x[0] for x in MANICA_R), tuple(x[1] for x in MANICA_R))
    return tubo(q, _ASSE[::2], np.interp(_S[::2], r[:, 0], r[:, 1]))


def forma_felpa(P):
    return smin(_busto(P), _maniche(P), 2.6)


def _pieghe_manica(u, th, lato):
    """Maniche tirate su: la stoffa in piu' si arrotola sopra il polsino in tre pieghe. Restituisce scarto radiale e lungo il braccio
    (cm); u = cm dalla spalla, th = giro (0 = dietro, 90 = fuori-sopra). Ogni piega corre storta e muore su un lato."""
    r, s = np.zeros_like(u), np.zeros_like(u)
    #          dove  inclina verso  alta  larga  dove sfuma
    pieghe = [(17.0, .55, -40, .85, 1.05, 200), (14.7, -.75, 30, .66, 1.10, 30), (12.4, .9, 60, .42, 1.2, 270)]
    if lato < 0:
        pieghe = [(17.1, -.45, 10, .82, 1.05, 120), (14.9, .80, 70, .64, 1.10, 300), (12.3, -.7, 20, .42, 1.25, 270)]
    for u0, incl, verso, alta, larga, sfuma in pieghe:
        d = (u - u0 - incl * np.cos(th - np.radians(verso))) / larga
        k = alta * (.62 + .38 * np.cos(th - np.radians(sfuma + 180)))
        r += k * (campana(d, .95) - .62 * campana(d + 1.45, .75) - .35 * campana(d - 1.45, .6))
        s += k * .60 * campana(d - .15, 1.0)               # la piega si affaccia su quella sotto
    return r, s


def _obliquo(u, ang):
    """Distanza dalla spalla dei punti di ogni anello della manica: sotto, fino al gomito, la manica e' addossata al fianco, quindi
    li' gli anelli partono gia' fuori dal busto e si infittiscono; sopra restano dritti."""
    sotto = ((1 - np.sin(ang)) / 2) ** 2
    return u[:, None] + sotto * (12.8 - 4.6) * np.clip((15.8 - u) / (15.8 - 4.6), 0, 1)[:, None]


def felpa():
    """V, F e attributi: parte (0 busto, 1 manica sinistra, 2 destra), uv in cm, coste, cuciture."""
    n = N_BUSTO
    righe = RIGHE_ORLO + RIGHE_SOTTO + RIGHE_FORO + RIGHE_SOPRA + RIGHE_COLLO + 1
    r0, r1 = RIGHE_ORLO + RIGHE_SOTTO, RIGHE_ORLO + RIGHE_SOTTO + RIGHE_FORO
    rc = r1 + RIGHE_SOPRA                                 # cucitura del collo
    th = 2 * np.pi * np.arange(n) / n                     # 0 = fianco sinistro, 90 = schiena
    z = np.r_[np.linspace(ORLO_FELPA, ORLO_FELPA + ALTE_COSTE, RIGHE_ORLO + 1)[:-1], np.linspace(ORLO_FELPA + ALTE_COSTE, 62.0, RIGHE_SOTTO + 1)[:-1],
              np.linspace(62.0, 73.2, RIGHE_FORO + 1)]
    A = np.zeros((righe, n, 3))
    C = np.c_[np.zeros(len(z)), (_tab(z, 2) + _tab(z, 3)) / 2, z]
    D = np.c_[np.cos(th), np.sin(th), np.zeros(n)]
    A[:len(z)] = (np.repeat(C, n, 0) + lancia(_busto, np.repeat(C, n, 0), np.tile(D, (len(z), 1)), 4.0)[:, None] * np.tile(D, (len(z), 1))).reshape(len(z), n, 3)
    cx, cy = SCOLLO["mezzi"]
    giro = np.c_[cx * np.cos(th), SCOLLO["centro"][1] + cy * np.sin(th), np.zeros(n)]
    davanti = gradino(-np.sin(th), -.35, 1.0)
    giro[:, 2] = SCOLLO["alto"] - SCOLLO["davanti"] * davanti
    giro = proietta(forma_felpa, giro, 6)
    t = np.linspace(0, 1, RIGHE_SOPRA + 1)[:, None, None]
    A[r1:rc + 1] = A[r1] * (1 - t) + giro * t
    idx = np.arange(righe * n).reshape(righe, n)
    F = _griglia(righe, n)
    riga, col = np.divmod(np.arange(len(F)), n)
    m = MEZZO_FORO
    foro = (riga >= r0) & (riga < r1) & (((col + m) % n < 2 * m) | ((col - n // 2 + m) % n < 2 * m))
    pezzi_V, pezzi_F = [A.reshape(-1, 3)], [F[~foro]]
    # uv della tela in cm e fase delle coste, angolo per angolo cosi' il giro si chiude senza strappi
    giri_r, giri_c = riga[~foro, None] + [0, 0, 1, 1], col[~foro, None] + [0, 1, 1, 0]
    uv = [np.stack([giri_c * .60, giri_r * .58], -1)]
    fasi = [np.stack([giri_c * np.where(giri_r > r1, 1.0, 2.0), giri_r], -1).astype(float)]

    # giro del foro, visto da fuori, in senso antiorario partendo dal basso
    bordo = [(r0, c) for c in range(-m, m)] + [(r, m) for r in range(r0, r1)] + [(r1, c) for c in range(m, -m, -1)] + [(r, -m) for r in range(r1, r0, -1)]
    fa = np.array([np.arctan2((r - (r0 + r1) / 2) / (RIGHE_FORO / 2), c / m) for r, c in bordo])        # 0 = dietro, 90 = sopra
    fa = np.unwrap(fa)
    regolare = fa[0] + 2 * np.pi * np.arange(N_MANICA) / N_MANICA
    n_v = righe * n
    u = np.r_[np.linspace(4.6, 10.0, 12)[:-1], np.linspace(10.0, POLSINO[0], RIGHE_MANICA - 11), np.linspace(*POLSINO, RIGHE_POLSINO + 1)[1:]]
    su = np.zeros((len(u), N_MANICA))
    info = {1: None, 2: None}
    for lato, segno in ((1, 1), (2, -1)):
        anello0 = np.array([idx[r, c % n] if segno > 0 else idx[r, (n // 2 - c) % n] for r, c in bordo])
        T = _asse_braccio(u)[1]
        dietro = np.tile([0, 1.0, 0], (len(u), 1))
        dietro = _direz(dietro - (dietro * T).sum(1, keepdims=True) * T)
        sopra = np.cross(T, dietro)
        sopra *= np.sign(sopra[:, 2:3])
        k = gradino(np.arange(len(u)), 0, 10)[:, None]
        ang = fa[None] * (1 - k) + regolare[None] * k
        lungo = _obliquo(u, ang)
        raggio = np.interp(lungo, *np.array(MANICA_R).T)
        V = _asse_braccio(lungo)[0] + raggio[..., None] * (np.cos(ang)[..., None] * dietro[:, None] + np.sin(ang)[..., None] * sopra[:, None])
        if segno < 0:
            V = V * [-1, 1, 1]
        nuovi = n_v + np.arange(len(u) * N_MANICA).reshape(len(u), N_MANICA)
        G = np.vstack([anello0[None], nuovi])
        q = np.stack([G[:-1], np.roll(G[:-1], -1, 1), np.roll(G[1:], -1, 1), G[1:]], -1).reshape(-1, 4)
        pezzi_V.append(V.reshape(-1, 3))
        pezzi_F.append(q if segno > 0 else q[:, ::-1])
        qr, qc = np.divmod(np.arange(len(q)), N_MANICA)
        w = np.stack([(qc[:, None] + [0, 1, 1, 0]) * .60, np.r_[u[0] - .6, u][qr[:, None] + [0, 0, 1, 1]]], -1)
        uv.append(w if segno > 0 else w[:, ::-1])
        fasi.append(uv[-1] * [1 / .60, 1])
        info[lato] = dict(G=G, ang=ang, lungo=lungo, dietro=dietro, sopra=sopra)
        n_v += V.shape[0] * V.shape[1]
    V, F = np.vstack(pezzi_V), np.vstack(pezzi_F)
    usati = np.zeros(len(V), bool)
    usati[F] = True
    parte = np.r_[np.zeros(righe * n, int), np.ones(len(u) * N_MANICA, int), np.full(len(u) * N_MANICA, 2)]

    # adagiata sulla forma e uniformata; orlo, collo e parte bassa delle maniche restano al loro posto
    E = spigoli(F)
    liberi = usati.copy()
    liberi[idx[[0, *range(rc, righe)]]] = False
    for x in info.values():
        liberi[x["G"][13:]] = False
    V = rilassa(forma_felpa, V, E, liberi, 220, .5)

    # pieghe e polsino
    for lato, x in info.items():
        G, ang, lungo = x["G"][1:], x["ang"], x["lungo"]
        segno = 1 if lato == 1 else -1
        dr, ds = _pieghe_manica(lungo, ang, segno)
        fin = gradino(u, 9.0, 11.0)[:, None] * (1 - gradino(lungo, POLSINO[0] - .9, POLSINO[0]))
        P2, _ = _asse_braccio(lungo + ds * fin)
        raggio = np.interp(lungo, *np.array(MANICA_R).T)
        # sopra il polsino la stoffa si raccoglie, il polsino stringe
        stretto = gradino(lungo, POLSINO[0] - .75, POLSINO[0] + .15)
        raggio = raggio * (1 - stretto) + POLSINO_R * stretto + .12 * gradino(lungo, POLSINO[0], POLSINO[0] + .3)
        R = raggio + dr * fin
        W = P2 + R[..., None] * (np.cos(ang)[..., None] * x["dietro"][:, None] + np.sin(ang)[..., None] * x["sopra"][:, None])
        if segno < 0:
            W = W * [-1, 1, 1]
        k = gradino(u, 9.0, 11.0)[:, None, None]
        V[G] = V[G] * (1 - k) + W * k
    # collo: coste che salgono e stringono appena, con il bordo arrotondato in dentro
    base = V[idx[rc]]
    for j in range(1, RIGHE_COLLO + 1):
        t = j / RIGHE_COLLO
        kx, ky = SCOLLO["chiude"]
        V[idx[rc + j]] = base * [1 - kx * t, 1, 1] + np.c_[np.zeros(n), -(base[:, 1] - SCOLLO["centro"][1]) * ky * t, np.full(n, SCOLLO["coste"] * t)]
    # sbuffo sopra le coste in fondo: meno regolare, con la stoffa che ricade a onde larghe
    P = V[parte == 0]
    a = np.arctan2(P[:, 1], P[:, 0])
    giu = campana(P[:, 2] - 49.0, 2.6)
    onda = .22 * np.sin(5 * a + .7) + .16 * np.sin(8 * a + 2.1) + .10 * np.sin(3 * a - 1.0)
    fuori = _direz(np.c_[P[:, 0], P[:, 1] + .5, np.zeros(len(P))])
    V[parte == 0] += (giu * onda)[:, None] * fuori

    # quanta stoffa c'e' davvero lungo la manica (u) e quanta se ne vede a braccia basse (lungo)
    corsa = np.zeros((len(V), 2))
    for x in info.values():
        corsa[x["G"][1:]] = np.stack([np.repeat(u[:, None], N_MANICA, 1), x["lungo"]], -1)

    # attributi per vertice: coste (0 fuori, 1 fondo, 2 polsini, 3 collo) e distanza dalle cuciture
    coste = np.zeros(len(V), int)
    coste[idx[:RIGHE_ORLO + 1]] = 1
    coste[idx[rc:]] = 3
    for x in info.values():
        coste[x["G"][-RIGHE_POLSINO - 1:]] = 2
    cuciture = dict(giro=[idx[RIGHE_ORLO], idx[rc], *(x["G"][0] for x in info.values()), *(x["G"][-RIGHE_POLSINO - 1] for x in info.values())])
    V_, F_, mappa = compatta(V, F)
    tieni = np.flatnonzero(mappa >= 0)
    return dict(V=V_, F=F_, parte=parte[tieni], coste=coste[tieni], corsa=corsa[tieni], cuciture=[mappa[c] for c in cuciture["giro"]],
                collo=[mappa[idx[j]] for j in range(rc, righe)], orlo=[mappa[idx[j]] for j in range(RIGHE_ORLO + 1)],
                polsini=[[mappa[g] for g in x["G"][-RIGHE_POLSINO - 1:]] for x in info.values()], maniche=[mappa[x["G"]] for x in info.values()],
                uv=np.concatenate(uv), coste_uv=np.concatenate(fasi))


# --- pantaloncini ---------------------------------------------------------------------------------
BACINO = np.array([(28.0, 11.4, -7.4, 6.6), (34.0, 11.8, -7.0, 6.7), (38.0, 11.95, -7.4, 7.6), (40.0, 11.85, -7.9, 8.1), (42.0, 11.6, -8.3, 8.4), (44.0, 11.05, -8.2, 8.25), (46.0, 10.4, -7.9, 7.9),
                   (48.6, 9.8, -7.4, 7.5), (52, 9.6, -7.2, 7.4)])
# gamba: quota, centro x, mezza larghezza, davanti, dietro
GAMBA = np.array([(26.0, 6.85, 6.15, -6.7, 6.1), (30.0, 6.80, 6.10, -6.7, 6.1), (33.0, 6.62, 6.02, -6.75, 6.25), (36.0, 6.30, 5.85, -6.95, 6.6), (40.0, 5.6, 5.4, -7.1, 7.1), (48.0, 5.2, 5.0, -7.2, 7.4)])
ORLO_PANT, VITA, CAVALLO, ALTO_RISVOLTO = 29.55, 48.4, 35.7, 2.1
MEZZO_GIRO, RIGHE_BACINO, PONTE, RIGHE_GAMBA = 52, 22, 12, 13


def _gambe(P):
    z, x = P[:, 2], np.sqrt(P[:, 0] ** 2 + .002)
    cx, a, da, die = (_tab(z, k, GAMBA) for k in range(1, 5))
    c, b = (da + die) / 2, (die - da) / 2
    k = (np.abs((x - cx) / a) ** 2.4 + np.abs((P[:, 1] - c) / b) ** 2.4) ** (1 / 2.4)
    return smax((k - 1) * np.minimum(a, b), z - 38.0, 5.0)


def _sedere(P):
    z = P[:, 2]
    a, da, die = (_tab(z, k, BACINO) for k in range(1, 4))
    c, b = (da + die) / 2, (die - da) / 2
    k = (np.abs(P[:, 0] / a) ** 2.35 + np.abs((P[:, 1] - c) / b) ** 2.35) ** (1 / 2.35)
    return smax((k - 1) * np.minimum(a, b), CAVALLO - z, 2.0)


def forma_pantaloncini(P):
    return smin(_sedere(P), _gambe(P), 1.6)


def pantaloncini():
    m = MEZZO_GIRO
    n = 2 * m
    th = -np.pi / 2 + np.pi * np.arange(n) / m                              # 0 = davanti al centro, m = dietro al centro
    z = np.linspace(VITA, CAVALLO + 1.2, RIGHE_BACINO)
    D = np.c_[np.cos(th), np.sin(th), np.zeros(n)]
    O = np.repeat(np.c_[np.zeros(len(z)), np.zeros(len(z)), z], n, 0)
    DD = np.tile(D, (len(z), 1))
    A = O + lancia(forma_pantaloncini, O, DD, 3.0)[:, None] * DD
    F = [_griglia(len(z), n)[:, ::-1]]
    qr, qc = np.divmod(np.arange(len(F[0])), n)
    uv = [np.stack([(qc[:, None] + [0, 1, 1, 0]) * .60, -(qr[:, None] + [1, 1, 0, 0]) * .56], -1)]
    ultimo = (len(z) - 1) * n + np.arange(n)
    a, b = A[ultimo[0]], A[ultimo[m]]
    t = np.arange(1, PONTE)[:, None] / PONTE
    ponte = a * (1 - t) + b * t
    ponte[:, 2] = CAVALLO + 1.2 * (2 * t[:, 0] - 1) ** 2
    ip = len(A) + np.arange(PONTE - 1)
    V, nv = [A, ponte], len(A) + len(ponte)
    f0 = np.radians(180 + 180 * PONTE / (m + PONTE))
    fi = f0 + np.r_[np.linspace(0, 2 * np.pi - 2 * (f0 - np.pi), m + 1), 2 * np.pi - 2 * (f0 - np.pi) + 2 * (f0 - np.pi) * np.arange(1, PONTE) / PONTE]
    gambe = []
    zz = np.linspace(CAVALLO + .2, ORLO_PANT, RIGHE_GAMBA + 1)[1:]
    for segno in (1, -1):
        giro = np.r_[np.arange(m + 1), ] if segno > 0 else np.r_[0, np.arange(n - 1, m - 1, -1)]
        anello0 = np.r_[ultimo[giro], ip[::-1]]
        C = np.c_[_tab(zz, 1, GAMBA), (_tab(zz, 3, GAMBA) + _tab(zz, 4, GAMBA)) / 2, zz]
        d = np.c_[np.cos(fi), np.sin(fi), np.zeros(len(fi))]
        O, DD = np.repeat(C, len(fi), 0), np.tile(d, (len(zz), 1))
        P = O + lancia(lambda Q: _gambe(np.c_[Q[:, 0], Q[:, 1:]]), O, DD, 2.0)[:, None] * DD
        P *= [segno, 1, 1]
        G = np.vstack([anello0, nv + np.arange(len(P)).reshape(len(zz), -1)])
        q = np.stack([G[:-1], np.roll(G[:-1], -1, 1), np.roll(G[1:], -1, 1), G[1:]], -1).reshape(-1, 4)
        F.append(q[:, ::-1] if segno > 0 else q)
        qr, qc = np.divmod(np.arange(len(q)), len(fi))
        w = np.stack([(qc[:, None] + [0, 1, 1, 0]) * .60 * segno, -12.0 - (qr[:, None] + [0, 0, 1, 1]) * .5], -1)
        uv.append(w[:, ::-1] if segno > 0 else w)
        V.append(P)
        gambe.append(G)
        nv += len(P)
    V, F = np.vstack(V), np.vstack(F)
    E = spigoli(F)
    liberi = np.ones(len(V), bool)
    liberi[:n] = False
    for G in gambe:
        liberi[G[-1]] = False
    V = rilassa(forma_pantaloncini, V, E, liberi, 160, .5)
    parte = np.zeros(len(V), int)
    parte[gambe[0][1:]], parte[gambe[1][1:]] = 1, 2
    return dict(V=V, F=F, parte=parte, gambe=gambe, bacino=np.arange(len(z) * n).reshape(len(z), n), ponte=ip, uv=np.concatenate(uv))


# --- pesi e pose ----------------------------------------------------------------------------------
NB = len(corpo.NOMI)                       # le colonne dei pesi sono le ossa sinistre e centrali, poi le destre
BRACCIO = [IO[n] for n in ("braccio", "omero", "avambraccio", "torsione", "mano")]
S4 = np.diag([-1.0, 1, 1, 1])


def _vicini_grafo(E, n):
    from scipy.sparse import csr_matrix
    A = csr_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n))
    return csr_matrix(A.multiply(1 / np.maximum(np.asarray(A.sum(1)), 1)))


def _specchia_pesi(W):
    X = np.zeros_like(W)
    X[:, :NB], X[:, NB:] = W[:, NB:], W[:, :NB]
    c = [IO[n] for n in corpo.CENTRALI]
    X[:, c] = W[:, c]
    X[:, [NB + k for k in c]] = 0
    return X


def _pesi(capo, quale):
    """Pesi presi dalla pelle vicina, parte per parte, e stesi sulla stoffa: un capo largo si muove piu' morbido del corpo."""
    from scipy.spatial import cKDTree
    d, o = corpo.pelle_pronta(), corpo.pose_pronte()
    Vb, pb, Wb = d["V"], d["m"]["parte"], o["W"]
    V, n = capo["V"], len(capo["V"])
    W = np.zeros((n, 2 * NB))
    A = _vicini_grafo(spigoli(capo["F"]), n)

    def prendi(i, zone, segno):
        j = np.flatnonzero(np.isin(pb, zone) & (Vb[:, 2] < 79))
        dist, k = cKDTree(Vb[j]).query(V[i] * [segno, 1, 1], 24)
        p = 1 / (dist + .6) ** 2
        return np.einsum("ij,ijk->ik", p / p.sum(1, keepdims=True), Wb[j][k])
    for segno in (1, -1):
        lato = V[:, 0] * segno >= 0
        X = np.zeros_like(W)
        zone = {0: [0], 1: [1], 2: [1]} if quale == "felpa" else {0: [0, 2], 1: [2], 2: [2]}
        for p, z in zone.items():
            i = np.flatnonzero(lato & (capo["parte"] == p))
            X[i, :NB] = prendi(i, z, segno)
        W[lato] = (X if segno > 0 else _specchia_pesi(X))[lato]
    # la stoffa sulla mezzeria appartiene ai due lati
    vieta = ["coscia", "stinco", "piede", "punta", "testa"] if quale == "felpa" else ["stinco", "piede", "punta", "petto"]
    for x in vieta:
        W[:, [IO[x], NB + IO[x]]] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    for _ in range(60 if quale == "felpa" else 30):
        W = .5 * W + .5 * (A @ W)
    if quale == "felpa":                     # lo scollo sta sul petto: segue il collo solo un poco
        c = IO["collo"]
        W[:, IO["petto"]] += .75 * W[:, c]
        W[:, c] *= .25
    W[W < .004] = 0
    # Blender tiene i pesi in singola precisione
    return W / W.sum(1, keepdims=True)


def _pose(fase, **modo):
    """Matrici delle 2 x NB ossa in una fase del dondolio."""
    o = corpo.pose_pronte()
    D = corpo.posa_altalena(fase, o["dita"], o["corda"], **modo)[0]
    Dd = corpo.posa_altalena(fase, o["dita"], o["corda"], lato=-1, **modo)[0] if modo.get("asimmetria") else D
    return np.array([D[n] for n in corpo.NOMI] + [S4 @ Dd[n] @ S4 for n in corpo.NOMI])


@functools.lru_cache
def _seduto():
    o = corpo.pose_pronte()
    return corpo.posa_altalena(1, o["dita"], o["corda"])[0]


def _verso_seduto(s):
    """Dalla posa in piedi (s=0) al seduto (s=1), osso per osso."""
    D = _seduto()
    out = {}
    for n in corpo.NOMI:
        a, _, padre, _ = corpo.OSSA[n]
        M = (np.linalg.inv(D[padre]) if padre else np.eye(4)) @ D[n]
        R = M[:3, :3]
        q = corpo._quat(R)
        q = q * (1 if q[0] >= 0 else -1)
        ang = 2 * np.arctan2(np.linalg.norm(q[1:]), q[0])
        Rs = corpo._rot(q[1:] if ang > 1e-6 else (1, 0, 0), np.degrees(ang) * s)
        X = np.eye(4)
        X[:3, :3], X[:3, 3] = Rs, a - Rs @ a
        if not padre:
            X[:3, 3] += s * (R @ a + M[:3, 3] - a)
        out[n] = (out[padre] if padre else np.eye(4)) @ X
    return np.array([out[n] for n in corpo.NOMI] + [S4 @ out[n] @ S4 for n in corpo.NOMI])


def _muovi(W, M):
    """Come corpo.pelle, ma su tutte e due le meta': rotazione e spostamento di ogni vertice (quaternioni duali)."""
    q = np.array([corpo._quat(m[:3, :3]) for m in M])
    d = corpo._qp(np.c_[np.zeros(len(M)), M[:, :3, 3]], q) / 2
    segno = np.where(q[W.argmax(1)] @ q.T < 0, -1.0, 1.0)
    Q, T = (W * segno) @ q, (W * segno) @ d
    n = np.linalg.norm(Q, axis=1, keepdims=True)
    Q, T = Q / n, T / n
    T = T - Q * (Q * T).sum(1, keepdims=True)
    w, x, y, z = Q.T
    R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z),
                  2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
    return R, 2 * corpo._qp(T, Q * [1, -1, -1, -1])[:, 1:]


# --- corpo contro cui la stoffa si appoggia -------------------------------------------------------
class Sagoma:
    """Corpo di collisione intero, in qualunque fase: vertici e normali, con gli stessi correttivi sfumati che usa Blender."""

    def __init__(self):
        k = corpo.collisione_pronta()
        V, F, gemelli = corpo._due_lati(k["V"], k["F"], k["mezzeria"])
        n = len(k["V"])
        W = np.zeros((len(V), 2 * NB))
        W[:n, :NB] = k["W"]
        W[n:] = _specchia_pesi(np.c_[k["W"], np.zeros((n, NB))])[gemelli]
        m = np.array(sorted(k["mezzeria"]))
        # sulla mezzeria le ossa pari pesano meta' per lato
        W[m] = (W[m] + _specchia_pesi(W[m])) / 2
        W[m] /= W[m].sum(1, keepdims=True)
        self.V, self.F, self.W, self.gemelli, self.n, self.k = V, F, W, gemelli, n, k
        b = W[:, BRACCIO].sum(1) + W[:, [NB + x for x in BRACCIO]].sum(1)
        self.braccio = b > .35
        self.busto = b < .65

    def in_fase(self, t, t_gamba=None, s=1.0):
        """Forma a riposo piu' i correttivi alla fase t; quelli del ginocchio destro alla loro fase."""
        k = self.k
        d = lambda q: sum(w * x for w, x in zip(corpo.pesi_tappe(q), k["delta"]) if w)
        a = d(t)
        g = k["gamba"][:, None]
        b = a if t_gamba is None else a * (1 - g) + d(t_gamba) * g
        return self.V + s * np.vstack([a, b[self.gemelli] * [-1, 1, 1]])

    def posa(self, M, base):
        R, t = _muovi(self.W, M)
        P = np.einsum("nij,nj->ni", R, base) + t
        return P, corpo._normali(P, self.F)


# --- stoffa ---------------------------------------------------------------------------------------
SEDUTA_C, SEDUTA_H = corpo.ALTALENA["seduta"]
SPESSORE = {"felpa": .22, "pantaloncini": .13}          # cm, verso l'interno: la superficie simulata e' quella esterna
MARGINE = {"felpa": .46, "pantaloncini": .36}           # dalla superficie esterna al corpo: spessore piu' oltre 2 mm d'aria
SOPRA_PANT = .28                           # felpa sopra i pantaloncini


def _colora(E, n):
    """Divide gli spigoli in gruppi senza vertici in comune: dentro un gruppo si correggono tutti insieme."""
    usati, colore = [set() for _ in range(n)], np.empty(len(E), int)
    for k, (a, b) in enumerate(E.tolist()):
        c = 0
        while c in usati[a] or c in usati[b]:
            c += 1
        usati[a].add(c), usati[b].add(c)
        colore[k] = c
    return [np.flatnonzero(colore == c) for c in range(colore.max() + 1)]


class Stoffa:
    def __init__(self, capo, quale):
        self.capo, self.quale = capo, quale
        V, F = capo["V"], capo["F"]
        n = self.n = len(V)
        E = spigoli(F)
        D = np.vstack([F[:, [0, 2]], F[:, [1, 3]]])
        self.A = _vicini_grafo(E, n)
        self.F, self.E = F, E
        # inguine: da seduti avanza un palmo di stoffa; li' il telo si accorcia e resta teso fra pancia e cosce, invece di
        # accartocciarsi in pieghe che si attraversano
        self.teso = np.zeros(n)
        if quale == "pantaloncini":
            self.teso = gradino(V[:, 2], 32.5, 35.5) * (1 - gradino(V[:, 2], 44.0, 48.0)) * (1 - gradino(V[:, 1], 1.0, 6.0))
        # il cavallo: in piedi il peso della stoffa lo farebbe calare di tre centimetri e la pelle lo spingerebbe giu' (li' si
        # ritira, vedi la chiave "Cavallo" in `costruisci`)
        self.cavallo = np.zeros(n)
        if quale == "pantaloncini":
            self.cavallo = (1 - gradino(np.abs(V[:, 0]), 1.2, 4.5)) * (1 - gradino(np.abs(V[:, 1] - .5), 2.5, 6.0)) * (1 - gradino(V[:, 2], 38.0, 41.0)) * gradino(V[:, 2], 31.0, 34.0)
        self.quanto = 0.0                              # in piedi 0, da seduti 1
        self.molle = []
        coste = capo.get("coste", np.zeros(n, int))

        def riserva(e, L):
            """Stoffa che in piedi sta ripiegata sotto il braccio e che si distende quando il braccio si alza."""
            if "corsa" not in capo:
                return np.zeros(len(e))
            d = np.abs(capo["corsa"][e[:, 0]] - capo["corsa"][e[:, 1]])
            stessa = (capo["corsa"][e] > 0).all((1, 2))
            return np.where(stessa, np.maximum(np.sqrt(np.maximum(L ** 2 - d[:, 1] ** 2, 0) + d[:, 0] ** 2) - L, 0), 0)
        for X, tira, preme in ((E, .95, .40), (D, .45, .12)) if quale == "felpa" else ((E, .95, .22), (D, .40, .08)):
            for c in _colora(X, n):
                e = X[c]
                rigido = np.where(np.minimum(coste[e[:, 0]], coste[e[:, 1]]) > 0, 1.0, 0.0)
                L = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
                self.molle.append((e[:, 0], e[:, 1], L, riserva(e, L), tira, preme + (.8 * tira - preme) * rigido, np.minimum(self.teso[e[:, 0]], self.teso[e[:, 1]])))
        N = corpo._normali(V, F)
        self.h0 = ((V - self.A @ V) * N).sum(1)
        self.fermo = np.zeros(n)                       # quanto ogni vertice resta dov'e' sul corpo
        self.piega = .35
    def elastico(self, X, giri):
        for i, j, L0, riserva, tira, preme, teso in giri:
            d = X[i] - X[j]
            L = np.sqrt((d * d).sum(1)) + 1e-9
            c = (L - L0 - self.quanto * riserva) / L
            d *= (np.where(c > 0, tira, preme * (1 - self.quanto * teso)) * c * .5)[:, None]
            X[i] -= d
            X[j] += d

    def curva(self, X, N):
        r = np.clip(self.h0 - ((X - self.A @ X) * N).sum(1), -.15, .15)[:, None] * N
        X += self.piega * (r - self.A @ r)
        if self.teso.any():
            X += .22 * self.quanto * self.teso[:, None] * (self.A @ X - X)


def _vicini(X, i, P, N, lontano=9.0, k=4):
    """Per ogni vertice i, i punti piu' vicini della superficie (P, N): si cercano una volta per passo."""
    from scipy.spatial import cKDTree
    d, j = cKDTree(P).query(X[i], k, distance_upper_bound=lontano, workers=4)
    ok = np.isfinite(d[:, -1])
    d, j = d[ok], j[ok]
    w = 1 / (d + .05) ** 2
    w /= w.sum(1, keepdims=True)
    return i[ok], j, w, _direz(np.einsum("ij,ijk->ik", w, N[j])), P


def _spingi(X, vicini, margine, forza=1.0, massimo=9.0, peso=None):
    """Porta fuori dalla superficie i vertici che stanno piu' vicini del margine. Restituisce lo scostamento applicato."""
    q, j, w, n, P = vicini
    dist = np.einsum("ij,ijk,ik->i", w, X[q][:, None] - P[j], n)
    if peso is not None:
        forza = forza * peso[q]
    s = np.clip((margine - dist) * forza, 0, massimo)
    X[q] += s[:, None] * n
    return q[s > 0], j[s > 0], w[s > 0], (s[:, None] * n)[s > 0]


def _seduta(X, alto=0.0, aria=.12):
    """La superficie esterna non entra nell'asse, che ha i bordi tondi."""
    r = .9
    c, h = SEDUTA_C + (0, 0, alto), SEDUTA_H - r * np.array([1, 1, .8])
    q = X - c
    v = q - np.clip(q, -h, h)
    l = np.linalg.norm(v * [1, 1, 1 / .8], axis=1)
    dentro = l < 1e-6
    d = l - r
    i = np.flatnonzero((d < aria) & ~dentro)
    X[i] += (aria - d[i])[:, None] * _direz(v[i])
    X[dentro, 2] = c[2] + SEDUTA_H[2] + aria


def _corde(X):
    for lato in (-1, 1):
        d = X[:, :2] - (26.0 * lato, 0)
        r = np.hypot(*d.T)
        i = np.flatnonzero((r < corpo.CORDA_R + .06) & (X[:, 2] > 56))
        X[i, :2] += d[i] * ((corpo.CORDA_R + .06) / np.maximum(r[i], 1e-6) - 1)[:, None]


TAPPE = tuple(np.arange(17) / 8)          # tutte le fasi in cui la stoffa ha un correttivo suo


def _percorso():
    """Elenco di passi (s, t, tappa da salvare): in piedi -> seduto, poi seduto -> spinta e, ripartendo dal seduto, -> raccolte."""
    p = [(0.0, 1.0, None)] * 30 + [(0.0, 1.0, "riposo")]
    p += [(float(x), 1.0, None) for x in gradino(np.linspace(0, 1, 91)[1:], 0, 1)] + [(1.0, 1.0, None)] * 60 + [(1.0, 1.0, 1.0)]
    for verso in (1, -1):
        for k in range(8):
            a = 1 + verso * k / 8
            p += [(1.0, a + verso * x / 8, None) for x in np.linspace(0, 1, 17)[1:]] + [(1.0, a + verso / 8, None)] * 11 + [(1.0, a + verso / 8, a + verso / 8)]
    return p


def rilassa_capo(st, W, sagoma, sotto=None, gravita=.016, giri=10, smorza=.86, racconta=False, percorso=None, q0=None):
    """Scorre il percorso; ad ogni passo la stoffa viene portata dallo scheletro, poi pesa, si tende e si appoggia.
    Restituisce {tappa: vertici in posa} e, per ogni passo, i vertici (servono al capo che ci sta sopra)."""
    from scipy.spatial import cKDTree
    capo, felpa_ = st.capo, st.quale == "felpa"
    X0 = capo["V"].copy()
    q, vel = (X0 if q0 is None else q0).copy(), np.zeros_like(X0)
    out, film, salvo = {}, [], None
    tutti = np.arange(st.n)
    busto = np.flatnonzero(capo["parte"] == 0) if felpa_ else tutti
    maniche = [np.flatnonzero(capo["parte"] == k) for k in (1, 2)] if felpa_ else []
    if felpa_:
        # vicino al giro manica i due pezzi si toccano per forza: li' non si respingono
        lontano = np.full(st.n, 99.0)
        for k in (1, 2):
            G = capo["maniche"][k - 1][0]
            lontano = np.minimum(lontano, cKDTree(X0[G]).query(X0)[0])
        bl = busto[lontano[busto] > 2.6]
        ml = [m[lontano[m] > 2.6] for m in maniche]
    ultimo_s, ultimo_t = None, None
    for passo, (s, t, salva) in enumerate(percorso or _percorso()):
        if ultimo_t is not None and abs(t - ultimo_t) > .2:         # si riparte dal seduto
            q, vel = salvo.copy(), np.zeros_like(X0)
        if (s, t) != (ultimo_s, ultimo_t):
            M = _verso_seduto(s) if s < 1 else _pose(t)
            R, T = _muovi(W, M)
            P, N = sagoma.posa(M, sagoma.in_fase(t, s=s))
        X = np.einsum("nij,nj->ni", R, q) + T
        casa = np.einsum("nij,nj->ni", R, X0) + T
        if felpa_:
            Y = sotto[passo]
            Ny = corpo._normali(Y, st.F_sotto)
        v = np.einsum("nij,nj->ni", R, vel)
        X += v * smorza + [0, 0, -gravita * (1 if s > 0 else .35)]
        prima = X - v * smorza
        Nx = corpo._normali(X, st.F)
        st.quanto = gradino(s, .1, .6)
        if felpa_:
            b_, u_ = sagoma.braccio, sagoma.busto
            urti = [(_vicini(X, m, P[b_], N[b_]), MARGINE["felpa"]) for m in maniche]
            urti += [(_vicini(X, busto, P[u_], N[u_]), MARGINE["felpa"]), (_vicini(X, busto, Y, Ny, 5.0), SOPRA_PANT)]
        else:
            urti = [(_vicini(X, tutti, P, N), MARGINE["pantaloncini"])]
        # fra le cosce e l'asse non c'e' posto per la stoffa: li' la pelle, che non si vede, non spinge e la stoffa sta sull'asse
        poggia = None
        if s > .9 and not felpa_:
            poggia = gradino(X[:, 2], 42.35, 43.3)
            poggia[np.abs(X[:, 1]) > 10.6] = 1
        elif not felpa_:
            poggia = 1 - (1 - st.quanto) * st.cavallo
        fermo = st.fermo + .4 * (1 - st.quanto) * st.cavallo
        for giro in range(giri):
            st.elastico(X, st.molle)
            if giro % 2 == 0:
                st.curva(X, Nx)
            X += fermo[:, None] * (casa - X)
            if giro % 3 == 2 or giro == giri - 1:
                for u, margine in urti:
                    _spingi(X, u, margine, .8, peso=poggia)
                if felpa_:
                    if giro == 2:
                        Nx = corpo._normali(X, st.F)
                        fianchi = []
                        for m in ml:                     # solo dove le due superfici si guardano
                            i, j, w, n, _ = _vicini(X, m, X[bl], Nx[bl], 4.0)
                            k = (Nx[i] * n).sum(1) < -.25
                            fianchi.append((i[k], j[k], w[k], n[k]))
                    for i, j, w, n in fianchi:
                        i, j, w, d = _spingi(X, (i, j, w, n, X[bl]), .30, .45, .12)
                        for c in range(3):               # la reazione schiaccia il fianco del busto
                            X[:, c] -= np.bincount(bl[j].ravel(), (w * d[:, c:c + 1]).ravel(), st.n)
                    _corde(X)
                if s > .3:
                    _seduta(X, -30 * (1 - s))
        dv = np.clip(X - prima, -.25, .25)
        # attrito: vicino al corpo la stoffa non scivola via
        vel = np.einsum("nji,nj->ni", R, dv)
        q = np.einsum("nji,nj->ni", R, X - T)
        film.append(X.copy())
        if salva is not None:
            out[salva] = X.copy()
            if salva == 1.0:
                salvo = q.copy()
            if racconta:
                print(f"  {st.quale} {salva}: moto residuo {np.quantile(np.linalg.norm(dv, axis=1), .99):.4f} cm", flush=True)
        ultimo_s, ultimo_t = s, t
    return out, film


def _ferma_felpa(capo):
    k = np.zeros(len(capo["V"]))
    for j, g in enumerate(capo["collo"]):
        k[g] = .10
    for p in capo["polsini"]:
        for g in p:
            k[g] = .22
    return k


def _calcola(racconta=False):
    sagoma = Sagoma()
    pant, fel = pantaloncini(), felpa()
    Wp, Wf = _pesi(pant, "pantaloncini"), _pesi(fel, "felpa")
    sp, sf = Stoffa(pant, "pantaloncini"), Stoffa(fel, "felpa")
    sp.fermo[pant["bacino"][:3]] = .25
    sf.fermo = _ferma_felpa(fel)
    Pp, film = rilassa_capo(sp, Wp, sagoma, racconta=racconta)
    sf.F_sotto = pant["F"]
    Pf, _ = rilassa_capo(sf, Wf, sagoma, film, racconta=racconta)
    _liscia_nel_tempo(Wp, Pp, pant, "pantaloncini", sagoma)
    _liscia_nel_tempo(Wf, Pf, fel, "felpa", sagoma, (Pp, pant["F"]))
    return dict(pantaloncini=dict(capo=pant, W=Wp, P=Pp), felpa=dict(capo=fel, W=Wf, P=Pf))


# Pieghe del busto da seduto, sulla forma a riposo (cm). In grembo: lato (-1 davanti, 1 dietro), centro x, z, mezza lunghezza,
# pendenza, altezza, larghezza. Dall'ascella: lato, punto di partenza, punto in cui muore, altezza, larghezza. Nessuna e' simmetrica.
GREMBO = [(-1, -2.6, 49.9, 6.5, .10, .78, 1.15), (-1, 3.8, 53.0, 5.5, -.17, .66, 1.15), (-1, -4.8, 56.2, 4.0, .24, .40, 1.2),
          (1, 2.2, 50.4, 7.0, -.07, .55, 1.25), (1, -4.0, 54.2, 5.0, .15, .35, 1.2)]
ASCELLA = [(-1, (10.4, 65.5), (2.6, 57.2), .42, 1.0), (-1, (-10.4, 66.0), (-3.8, 61.2), .34, .95), (-1, (-10.8, 62.0), (-6.2, 53.5), .34, 1.0),
           (1, (9.8, 65.0), (3.4, 58.4), .34, 1.0), (1, (-9.8, 64.0), (-5.2, 56.0), .34, 1.0)]


def _busto_seduto(capo, t):
    """Scostamento (nel riferimento dello scheletro) che da' al busto il peso del seduto: meno campana davanti, reni appena rientrate,
    pieghe in grembo e dall'ascella. Le pieghe stanno ferme sulla stoffa e cambiano solo di altezza con la fase, quindi non corrono;
    a gambe raccolte (0) la stoffa e' gia' accumulata e non si tocca niente, in spinta (2) sul davanti tira e si spianano."""
    V, N = capo["V"], corpo._normali(capo["V"], capo["F"])
    x, y, z = V.T
    busto = (capo["parte"] == 0) * (1 - gradino(z, 66.0, 71.0))
    k = float(gradino(t, .1, .8))
    tira = 1 - .45 * float(gradino(t, 1.2, 2.0))
    D = np.zeros_like(V)
    c = (_tab(z, 2) + _tab(z, 3)) / 2
    ny = _direz(np.c_[x, y - c])[:, 1]
    D[:, 1] += 2.3 * gradino(-ny, .0, .8) * (1 - gradino(z, 49.0, 67.0))
    D[:, 1] -= 1.2 * gradino(ny, .0, .8) * campana(z - 54.0, 5.0)
    onda = lambda d: campana(d, 1.0) - .60 * campana(d + 1.5, .8) - .25 * campana(d - 1.6, .8)
    alto = np.zeros(len(V))
    for lato, x0, z0, mezza, pende, alta, larga in GREMBO:
        d = (z - z0 - pende * (x - x0) - .018 * (x - x0) ** 2) / larga
        alto += alta * (tira if lato < 0 else 1) * onda(d) * campana(x - x0, mezza * .62) * gradino(ny * lato, .05, .55)
    for lato, a, b, alta, larga in ASCELLA:
        a, b = np.array(a), np.array(b)
        L = np.linalg.norm(b - a)
        u = (b - a) / L
        q = np.c_[x, z] - a
        s, d = q @ u / L, (q @ [-u[1], u[0]]) / larga
        alto += alta * onda(d - .5 * s ** 2) * gradino(s, -.08, .18) * (1 - gradino(s, .45, 1.1)) * gradino(ny * lato, -.15, .35)
    alto *= gradino(z, 46.8, 48.4)                     # le coste in fondo restano lisce
    return k * busto[:, None] * (D + alto[:, None] * N)


def _liscia_nel_tempo(W, P, capo, quale, sagoma, sotto=None):
    """Una piega che scatta da un lato all'altro in un ottavo di fase si vede: le tappe si mediano con le vicine nel riferimento
    dello scheletro, poi si rimette fuori dalla pelle quel poco che ci e' rientrato."""
    moti = [_muovi(W, _pose(t)) for t in TAPPE]
    q = np.array([np.einsum("nji,nj->ni", R, P[t] - T) for t, (R, T) in zip(TAPPE, moti)])
    for _ in range(2):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    felpa_ = quale == "felpa"
    A = _vicini_grafo(spigoli(capo["F"]), len(capo["V"]))
    if felpa_:
        q += np.array([_busto_seduto(capo, t) for t in TAPPE])
    for t, x, (R, T) in zip(TAPPE, q, moti):
        X = np.einsum("nij,nj->ni", R, x) + T
        Ps, Ns = sagoma.posa(_pose(t), sagoma.in_fase(t))
        poggia = None
        if not felpa_:
            poggia = gradino(X[:, 2], 42.35, 43.3)
            poggia[np.abs(X[:, 1]) > 10.6] = 1
        zone = [(np.flatnonzero(capo["parte"] > 0), sagoma.braccio), (np.flatnonzero(capo["parte"] == 0), sagoma.busto)] if felpa_ else [(np.arange(len(X)), slice(None))]
        for i, z in zone:
            _spingi(X, _vicini(X, i, Ps[z], Ns[z]), MARGINE[quale], .8, peso=poggia)
        if felpa_:
            # il busto si e' mosso: lo si riappoggia su pancia, grembo e asse, stendendo la spinta sui vicini per non fare gobbe
            i, Y = zone[1][0], sotto[0][t]
            Ny = corpo._normali(Y, sotto[1])
            for _ in range(8):
                Z = X.copy()
                _spingi(X, _vicini(X, i, Ps[zone[1][1]], Ns[zone[1][1]]), MARGINE[quale], .6)
                _spingi(X, _vicini(X, i, Y, Ny, 5.0), SOPRA_PANT, .6)
                X = Z + .5 * (X - Z) + .5 * (A @ (X - Z))
            _spingi(X, _vicini(X, i, Y, Ny, 5.0), SOPRA_PANT)
            _seduta(X)
        else:
            # a filo dell'asse la pelle non ha spinto: l'interno della coscia sporgerebbe dall'orlo. Qui spinge, ma solo di lato
            for _ in range(5):
                q_, j, w, n, S = _vicini(X, zone[0][0], Ps, Ns)
                orizzontale = np.hypot(n[:, 0], n[:, 1])
                dist = np.einsum("ij,ijk,ik->i", w, X[q_][:, None] - S[j], n)
                D = np.zeros_like(X)
                D[q_] = (np.clip(MARGINE[quale] - dist, 0, 1) * (1 - poggia[q_]) * gradino(orizzontale, .3, .7) * .6)[:, None] * _direz(n * [1, 1, 0])
                X += .5 * D + .5 * (A @ D)
            _seduta(X)
        P[t] = X


# --- cuciture e tasche ----------------------------------------------------------------------------
def _triangoli(F):
    return np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def _aggancia(Q, V, F):
    """Lega i punti Q alla superficie: triangolo piu' vicino, coordinate baricentriche e altezza lungo la normale liscia."""
    from scipy.spatial import cKDTree
    T, N = _triangoli(F), corpo._normali(V, F)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    k = cKDTree((A + B + C) / 3).query(Q, 10)[1]
    ab, ac, ap = B[k] - A[k], C[k] - A[k], Q[:, None] - A[k]
    d = lambda x, y: (x * y).sum(-1)
    aa, bb, cc, pa, pc = d(ab, ab), d(ab, ac), d(ac, ac), d(ap, ab), d(ap, ac)
    den = aa * cc - bb ** 2
    v, w = (cc * pa - bb * pc) / den, (aa * pc - bb * pa) / den
    b = np.clip(np.stack([1 - v - w, v, w], -1), 0, 1)
    b /= b.sum(-1, keepdims=True)
    piede = np.einsum("qkj,qkjc->qkc", b, V[T[k]])
    m = np.linalg.norm(piede - Q[:, None], axis=2).argmin(1)
    i, q = T[k[np.arange(len(Q)), m]], b[np.arange(len(Q)), m]
    n = _direz(np.einsum("qj,qjc->qc", q, N[i]))
    return i, q, ((Q - np.einsum("qj,qjc->qc", q, V[i])) * n).sum(1)


def _segui(lega, P, F):
    i, b, h = lega
    return np.einsum("qj,qjc->qc", b, P[i]) + h[:, None] * _direz(np.einsum("qj,qjc->qc", b, corpo._normali(P, F)[i]))


def _colpisci(V, F, xz, verso):
    """Punto della superficie vista da davanti (verso -1) o da dietro (1), alle coordinate x, z."""
    T = _triangoli(F)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    T = T[n[:, 1] * verso > 0]
    A, ab, ac = V[T[:, 0]][:, [0, 2]], (V[T[:, 1]] - V[T[:, 0]])[:, [0, 2]], (V[T[:, 2]] - V[T[:, 0]])[:, [0, 2]]
    den = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    out = []
    for p in np.atleast_2d(xz):
        q = p - A
        v, w = (q[:, 0] * ac[:, 1] - q[:, 1] * ac[:, 0]) / den, (ab[:, 0] * q[:, 1] - ab[:, 1] * q[:, 0]) / den
        k = np.flatnonzero((v >= -1e-6) & (w >= -1e-6) & (v + w <= 1 + 1e-6))
        y = V[T[k, 0], 1] + v[k] * (V[T[k, 1], 1] - V[T[k, 0], 1]) + w[k] * (V[T[k, 2], 1] - V[T[k, 0], 1])
        out.append((p[0], y[(y * verso).argmax()], p[1]))
    return np.array(out)


TASCA = [(7.2, 47.6), (8.1, 44.6), (9.4, 42.4), (11.0, 41.1)]                  # bocca della tasca davanti
PATTA = [(2.1, 47.6), (2.1, 43.0), (1.65, 41.2), (.15, 40.0)]
TASCA_DIETRO = dict(centro=6.0, mezza=2.75, alto=43.1, basso=38.9, punta=37.8)


def _dettagli(pant, V):
    """Tasche applicate, cuciture e distanza dalle linee di cucitura dei pantaloncini, sulla forma a riposo V."""
    F = pant["F"]
    N = corpo._normali(V, F)
    punti = [[], [], 0]
    linee = {}

    def normale(P):
        i, b, _ = _aggancia(P, V, F)
        return _direz(np.einsum("qj,qjc->qc", b, N[i]))

    def cuci(P, alza=.012):
        M = normale(P)
        v, f = corpo._cuciture(P + M * alza, M, .36, .25)
        punti[0].append(v), punti[1].append(f + punti[2])
        punti[2] += len(v)

    def accanto(P, quanto):
        """Curva parallela sulla superficie."""
        P = P + quanto * _direz(np.cross(np.gradient(P, axis=0), normale(P)))
        i, b, _ = _aggancia(P, V, F)
        return np.einsum("qj,qjc->qc", b, V[i])
    linee["tasche"] = []
    for segno in (1, -1):
        c = curva(TASCA, 60) * [segno, 1]
        P = _colpisci(V, F, c, -1)
        linee["tasche"].append(P)
        for d in (.22, .52):
            cuci(accanto(P, -segno * d))
    P = _colpisci(V, F, curva(PATTA, 60), -1)
    linee["patta"] = [P]
    for d in (-.12, .16):
        cuci(accanto(P, d))
    # orlo: la riga cucita gira attorno a ogni gamba alla stessa altezza da terra
    linee["orlo"] = []
    for G in pant["gambe"]:
        A = V[G]
        k = (A[:, :, 2] > ORLO_PANT + ALTO_RISVOLTO).sum(0) - 1
        a, b = A[k, np.arange(A.shape[1])], A[k + 1, np.arange(A.shape[1])]
        t = ((a[:, 2] - ORLO_PANT - ALTO_RISVOLTO) / (a[:, 2] - b[:, 2]))[:, None]
        P = curva(a * (1 - t) + b * t, 400, True)
        linee["orlo"].append(P)
        cuci(np.vstack([P, P[:1]]) - [0, 0, .18])
    m = MEZZO_GIRO
    B = pant["bacino"]
    linee["centro"] = [V[np.r_[B[:, 0], pant["ponte"], B[::-1, m]]]]
    linee["fianchi"] = [V[np.r_[B[:, c], G[1:, 26]]] for c, G in zip((26, 78), pant["gambe"])]
    # tasche dietro: toppa a punta, con l'orlo in alto
    tv, tf, nt = [], [], 0
    q = TASCA_DIETRO
    for segno in (1, -1):
        x = np.linspace(-1, 1, 17)
        t = np.linspace(0, 1, 15)
        fondo = q["punta"] + (q["basso"] - q["punta"]) * np.abs(x)
        X = np.stack([np.broadcast_to(segno * q["centro"] + x * q["mezza"], (15, 17)), q["alto"] + (fondo - q["alto"]) * t[:, None]], -1)
        P = _colpisci(V, F, X.reshape(-1, 2), 1).reshape(15, 17, 3)
        v, f = corpo._lamina(P[::-1], .10, -.02, False, .03)
        n = corpo._normali(P.reshape(-1, 3), F_ := corpo._griglia(15, 17, False))
        if n[:, 1].mean() < 0:                             # la lamina deve guardare indietro
            v, f = corpo._lamina(P, .10, -.02, False, .03)
        tv.append(v), tf.append(f + nt)
        nt += len(v)
        dentro = lambda a, b: _colpisci(V, F, [(segno * q["centro"] + a * q["mezza"], b)], 1)[0]
        giro = [dentro(-.92, q["alto"] - .05), dentro(-.92, q["basso"] + .12), dentro(0, q["punta"] + .24), dentro(.92, q["basso"] + .12), dentro(.92, q["alto"] - .05)]
        for a, b in zip(giro[:-1], giro[1:]):
            k = np.linspace(0, 1, 30)[:, None]
            r = a * (1 - k) + b * k
            cuci(_colpisci(V, F, r[:, [0, 2]], 1), .115)
        for h in (.55, .85):
            r = np.linspace(-.9, .9, 40)
            cuci(_colpisci(V, F, np.c_[segno * q["centro"] + r * q["mezza"], np.full(40, q["alto"] - h)], 1), .115)
    pezzi = {"filo": (np.vstack(punti[0]), np.vstack(punti[1])), "tasche": (np.vstack(tv), np.vstack(tf))}
    from scipy.spatial import cKDTree
    dist = {}
    for nome, L in linee.items():
        fitti = np.vstack([curva(p, 1500) for p in L])
        dist[nome] = np.minimum(cKDTree(fitti).query(V)[0], 4.0)
    # la distanza con segno passa per lo zero anche oltre la fine della cucitura: accanto resta quella vera, che dice dove finisce
    dist["vera"] = np.minimum(dist["tasche"], dist["patta"])
    # contorno delle tasche dietro, visto da dietro: negativo dentro la toppa
    x = np.abs(V[:, 0]) - q["centro"]
    d = np.maximum.reduce([np.abs(x) - q["mezza"], V[:, 2] - q["alto"],
                           (q["punta"] + (q["basso"] - q["punta"]) * np.abs(x) / q["mezza"] - V[:, 2]) * q["mezza"] / np.hypot(q["mezza"], q["basso"] - q["punta"])])
    dist["toppe"] = np.where(V[:, 1] > 1, np.clip(d, -4, 4), 4.0)
    # con segno, cosi' fra un vertice e l'altro la distanza passa per lo zero nel punto giusto
    dist["orlo"] = np.where(pant["parte"] > 0, V[:, 2] - ORLO_PANT - ALTO_RISVOLTO, 4.0)
    for nome, verso in (("tasche", -1), ("patta", -1)):
        for L in linee[nome]:
            fitta = curva(L, 1500)
            tang = _direz(np.gradient(fitta, axis=0))
            d, k = cKDTree(fitta).query(V)
            vicino = d < 3
            fuori = np.cross(tang[k], N)
            dist[nome] = np.where(vicino & (N[:, 1] < .3), np.sign(((V - fitta[k]) * fuori).sum(1)) * d, dist[nome])
    return pezzi, dist


def _scoperta(d):
    """Vertici della pelle (due lati) da tenere. L'orlo risale in modo diverso davanti, dietro e all'interno: per ogni direzione
    attorno all'osso si prende la tappa in cui arriva piu' in alto e da li' si tengono ancora due o tre centimetri nascosti."""
    p = corpo.pelle_pronta()
    V, parte = p["V"], p["m"]["parte"]
    tieni = parte >= 10
    SPICCHI, risale = 36, {}
    for osso, capo, quale, extra in (("coscia", "pantaloncini", 2, 2.6), ("avambraccio", "felpa", 1, 2.2)):
        o, k = corpo.OSSA[osso], IO[osso]
        asse = o[3][1]
        e1 = _direz(np.cross(asse, [0, 1.0, 0] if abs(asse[1]) < .8 else [1.0, 0, 0]))
        e2 = np.cross(asse, e1)

        def cilindro(P):
            q = P - o[0]
            return q @ asse, np.arctan2(q @ e2, q @ e1)
        orli = [G[-1] for G in d[capo]["capo"]["gambe" if osso == "coscia" else "polsini"]]
        giro = np.linspace(-np.pi, np.pi, SPICCHI, endpoint=False)
        alto = np.full(SPICCHI, 99.0)
        for t in ("riposo", *TAPPE):
            D = np.tile(np.eye(4), (2 * NB, 1, 1)) if t == "riposo" else _pose(t)
            for lato, g in enumerate(orli):
                M = np.linalg.inv(D[k + NB * lato])
                h, a = cilindro((d[capo]["P"][t][g] @ M[:3, :3].T + M[:3, 3]) * [1 - 2 * lato, 1, 1])
                i = a.argsort()
                alto = np.minimum(alto, np.interp(giro, a[i], h[i], period=2 * np.pi))
        alto = np.minimum.reduce([np.roll(alto, k_) for k_ in (-2, -1, 0, 1, 2)])
        h, a = cilindro(V)
        tieni |= (parte == quale) & (h > np.interp(a, giro, alto, period=2 * np.pi) - extra)
        risale[osso] = (alto.min(), np.median(alto))
    tieni |= (parte == 0) & (V[:, 2] > 73.6)
    return tieni, risale


# --- cache ----------------------------------------------------------------------------------------
def pronti():
    """Forma, pesi e correttivi da render/.cache; se mancano si calcolano (circa sei minuti, senza GPU)."""
    qui = os.path.dirname(os.path.abspath(__file__))
    leggi = lambda n: open(os.path.join(qui, n), encoding="utf-8").read().split("\n# --- blender")[0]
    firma = hashlib.sha1((leggi("vestiti.py") + leggi("corpo.py") + leggi("geo.py")).encode()).hexdigest()[:12]
    cartella = os.path.join(os.path.dirname(qui), "render", ".cache")
    file = os.path.join(cartella, f"vestiti_{firma}.pkl")
    if not os.path.exists(file):
        if "bpy" in sys.modules:                          # Blender non ha scipy: calcola il Python del progetto
            import subprocess
            subprocess.run([os.path.join(os.path.dirname(qui), ".venv", "Scripts", "python.exe"), os.path.join(qui, "vestiti.py")], check=True)
        else:
            t = time.time()
            d = _impacchetta(_calcola(True))
            os.makedirs(cartella, exist_ok=True)
            for v in os.listdir(cartella):
                if v.startswith("vestiti_"):
                    os.remove(os.path.join(cartella, v))
            with open(file, "wb") as h:
                pickle.dump(d, h)
            print(f"calcolati i vestiti in {time.time() - t:.0f}s", flush=True)
    with open(file, "rb") as h:
        return pickle.load(h)


def _impacchetta(d):
    """Dai vertici in posa alle coordinate locali che lo scheletro poi muove, per i capi e per cio' che ci e' cucito sopra."""
    from scipy.spatial import cKDTree
    pose = {t: _pose(t) for t in TAPPE}

    def locali(W, P):
        q = []
        for t in TAPPE:
            R, T = _muovi(W, pose[t])
            q.append(np.einsum("nji,nj->ni", R, P[t] - T).astype(np.float32))
        return q
    out = {}
    for nome, x in d.items():
        c = x["capo"]
        out[nome] = dict(V=x["P"]["riposo"], F=c["F"], W=x["W"], q=locali(x["W"], x["P"]), uv=c["uv"], parte=c["parte"])
    f, V = d["felpa"]["capo"], d["felpa"]["P"]["riposo"]
    vicino = np.minimum.reduce([cKDTree(curva(V[g], 1500, True)).query(V)[0] for g in f["cuciture"]])
    vicino[np.concatenate(f["cuciture"])] = 0
    out["felpa"].update(coste=(f["coste"] > 0).astype(float), coste_uv=f["coste_uv"], cucitura=np.minimum(vicino, 4))
    p = d["pantaloncini"]
    V, F = p["P"]["riposo"], p["capo"]["F"]
    pezzi, dist = _dettagli(p["capo"], V)
    out["pantaloncini"]["linee"] = dist
    for nome, (Q, G) in pezzi.items():
        lega = _aggancia(Q, V, F)
        W = np.einsum("qj,qjk->qk", lega[1], p["W"][lega[0]])
        out["pantaloncini_" + nome] = dict(V=_segui(lega, V, F), F=G, W=W, q=locali(W, {t: _segui(lega, p["P"][t], F) for t in TAPPE}))
    out["scoperta"], out["risale"] = _scoperta(d)
    return out


# --- blender --------------------------------------------------------------------------------------
# Le tinte chieste (#7f9f86, #c9ad82, #4f6f9f) sono quelle che si devono vedere: esposizione e tono del render le schiariscono e le
# accendono, percio' felpa e tela partono piu' scure e piu' grigie. Due valori = variazione larga appena percettibile.
COLORI = dict(felpa=("#697b6a", "#718471"), pantaloncini=("#bfa377", "#c8ad83"), tela="#50607f", panna="#efe6d6", gomma="#ece4d6", filo="#e9dcc2")


def _osso(k):
    n = corpo.NOMI[k % NB]
    return n if n in corpo.CENTRALI else n + (".L" if k < NB else ".R")


def _oggetto(ob, nome, d, mat, suddividi):
    import bl
    x = ob[nome] = bl.mesh(nome, d["V"] * .01, d["F"], mat)
    for k in np.flatnonzero(d["W"].max(0) > 0):
        g = x.vertex_groups.new(name=_osso(k))
        for i in np.flatnonzero(d["W"][:, k] > 0):
            g.add([int(i)], float(d["W"][i, k]), "REPLACE")
    x.shape_key_add(name="Base")
    for t, q in zip(TAPPE, d["q"]):
        k = x.shape_key_add(name=f"fase_{t:g}")
        k.data.foreach_set("co", (q * .01).astype(np.float32).ravel())
        k.slider_min = -1                                  # l'interpolazione usa anche pesi appena negativi
    a = x.modifiers.new("Scheletro", "ARMATURE")
    a.object, a.use_deform_preserve_volume = ob["scheletro"], True
    x.parent = ob["scheletro"]
    if suddividi:
        s = x.modifiers.new("Suddivisione", "SUBSURF")
        s.levels = s.render_levels = suddividi
    return x


def _uv(me, nome, uv):
    me.uv_layers.new(name=nome).data.foreach_set("uv", uv.astype(np.float32).ravel())


def _attr(me, nome, v):
    v = np.asarray(v, np.float32)
    tipo = "FLOAT" if v.ndim == 1 else "FLOAT_VECTOR"
    me.attributes.new(nome, tipo, "POINT").data.foreach_set("value" if v.ndim == 1 else "vector", v.ravel())


def _spessore(x, quanto, prima):
    s = x.modifiers.new("Spessore", "SOLIDIFY")
    s.thickness, s.offset = quanto * .01, -1
    s.use_rim = True
    while x.modifiers.find("Spessore") > x.modifiers.find(prima):
        x.modifiers.move(x.modifiers.find("Spessore"), x.modifiers.find("Spessore") - 1)


def _mappa_uv(N, nome):
    return N.xyz(N.nodo("ShaderNodeUVMap", uv_map=nome).outputs[0])


def _materiale_felpa():
    from natura import materiale
    m, N, b, _ = materiale("Felpa")
    u, v, _ = _mappa_uv(N, "tela")
    P = N.attr("p_riposo", uscita="Vector")
    coste, cuc = N.attr("coste"), N.attr("cucitura")
    fase, _, _ = _mappa_uv(N, "fase_coste")
    # maglia: colonnine di punti a V, sfumate dalla garzatura
    col = N.m("MULTIPLY", u, 1 / .135)
    zig = N.m("ABSOLUTE", N.m("SUBTRACT", N.m("FRACT", col), .5))
    punto = N.m("SINE", N.m("MULTIPLY", N.m("ADD", N.m("MULTIPLY", v, 1 / .115), N.m("MULTIPLY", zig, 1.5)), 2 * np.pi))
    maglia = N.m("ADD", N.m("MULTIPLY", punto, .35), N.m("MULTIPLY", N.m("COSINE", N.m("MULTIPLY", col, 2 * np.pi)), .5))
    pelo = N.rum(P, 16.0, 4.0, .7)
    costa = N.m("MULTIPLY", N.m("ADD", N.m("COSINE", N.m("MULTIPLY", fase, 2 * np.pi)), 1.0), .5)
    # colore: melange fine piu' chiazze larghe appena percettibili; fondo delle coste e delle cuciture piu' scuro
    tinta = N.mix(N.mappa(N.rum(P, .55, 3.0, .6), .25, .75), *COLORI["felpa"])
    tinta = N.mix(N.mappa(pelo, .3, .75, 0.0, .28), tinta, "#8da18a")
    solco = N.m("MULTIPLY", coste, N.m("SUBTRACT", 1.0, costa))
    tinta = N.mix(N.m("MULTIPLY", solco, .42), tinta, "#4d6a55")
    riga = N.m("SUBTRACT", 1.0, N.mappa(cuc, .02, .13))
    tinta = N.mix(N.m("MULTIPLY", riga, .45), tinta, "#4d6a55")
    # spento (0) finche' non lo accende sole_felpa: cio' che guarda in basso riflette meno rosso
    contro = N.nodo("ShaderNodeValue")
    contro.name = "Contro il giallo"
    contro.outputs[0].default_value = 0
    giu = N.mappa(N.xyz(N.nodo("ShaderNodeNewGeometry").outputs["Normal"])[2], .25, -.6)
    tinta = N.mix(N.m("MULTIPLY", contro.outputs[0], giu), tinta, "#3f7c86")
    N.metti(b.inputs["Base Color"], tinta)
    b.inputs["Roughness"].default_value = .95
    b.inputs["Specular IOR Level"].default_value = .12
    b.inputs["Sheen Weight"].default_value = .16
    b.inputs["Sheen Roughness"].default_value = .45
    from bl import rgb
    b.inputs["Sheen Tint"].default_value = rgb("#dfeadb")
    # rilievo in centimetri, poi in metri nella distanza: coste, solco della cucitura con le due file di punti accanto, maglia, peluria
    dolce = N.m("MULTIPLY", costa, coste)
    cordolo = N.m("SUBTRACT", N.mappa(cuc, .05, .28), N.m("MULTIPLY", N.mappa(cuc, .28, .62), .45))
    fila = N.m("SUBTRACT", 1.0, N.mappa(N.m("ABSOLUTE", N.m("SUBTRACT", cuc, .30)), .02, .07))
    libera = N.m("SUBTRACT", 1.0, coste)
    grande = N.m("ADD", N.m("MULTIPLY", dolce, .9), N.m("SUBTRACT", N.m("MULTIPLY", cordolo, .8), N.m("MULTIPLY", N.m("MULTIPLY", fila, libera), .35)))
    n1 = N.rilievo(grande, .9, .0011)
    fine = N.m("ADD", N.m("MULTIPLY", N.m("MULTIPLY", maglia, libera), .45), N.m("MULTIPLY", pelo, 1.3))
    N.metti(b.inputs["Normal"], N.rilievo(fine, .55, .00022, n1))
    return m


def _materiale_twill(nome="Twill", linee=True):
    from natura import materiale
    m, N, b, _ = materiale(nome)
    P = N.attr("p_riposo", uscita="Vector")
    if linee:
        u, v, _ = _mappa_uv(N, "tela")
    else:
        u, _, v = N.xyz(P)
    diag = N.m("SINE", N.m("MULTIPLY", N.m("ADD", N.m("MULTIPLY", u, 1 / .12), N.m("MULTIPLY", v, 1 / .15)), 2 * np.pi))
    filo = N.rum(N.vet(N.m("MULTIPLY", u, 3.0), N.m("MULTIPLY", v, 14.0), 0.0), 1.0, 3.0, .6)
    tinta = N.mix(N.mappa(N.rum(P, .45, 3.0, .6), .25, .75), *COLORI["pantaloncini"])
    tinta = N.mix(N.mappa(filo, .35, .7, 0.0, .22), tinta, "#e0c9a4")
    tinta = N.mix(N.mappa(diag, -1, 1, .16, 0.0), tinta, "#8d7450")
    alto = N.m("ADD", N.m("MULTIPLY", diag, .5), N.m("MULTIPLY", filo, .8))
    n1 = None
    if linee:
        orlo, tasche, patta = N.xyz(N.attr("linee", uscita="Vector"))
        fianchi, toppe, vera = N.xyz(N.attr("linee2", uscita="Vector"))
        qui = N.m("SUBTRACT", 1.0, N.mappa(vera, .45, .75))
        solco = None
        for d, quanto in ((orlo, 1.0), (tasche, qui), (patta, qui), (fianchi, .8), (toppe, 1.0)):
            s = N.m("MULTIPLY", N.m("SUBTRACT", 1.0, N.mappa(N.m("ABSOLUTE", d), .01, .10)), quanto)
            solco = s if solco is None else N.m("MAXIMUM", solco, s)
        tinta = N.mix(N.m("MULTIPLY", solco, .55), tinta, "#6f5a3c")
        # da un lato della riga la stoffa e' doppia: un gradino, piu' un filo di ondulazione lungo la cucitura
        gradini = N.m("ADD", N.mappa(orlo, .05, -.05), N.m("MULTIPLY", qui, N.m("SUBTRACT", N.mappa(tasche, -.06, .06), N.mappa(patta, -.05, .05))))
        n1 = N.rilievo(N.m("SUBTRACT", gradini, solco), .9, .0009)
    N.metti(b.inputs["Base Color"], tinta)
    b.inputs["Roughness"].default_value = .88
    b.inputs["Specular IOR Level"].default_value = .2
    b.inputs["Sheen Weight"].default_value = .06
    b.inputs["Sheen Roughness"].default_value = .4
    N.metti(b.inputs["Normal"], N.rilievo(alto, .45, .00016, n1))
    return m


def _materiale_tela(nome, colore, chiaro, scuro):
    """Tela di cotone: ordito e trama letti sulla posizione a riposo, vista dai tre assi e scelta con la normale."""
    from natura import materiale
    m, N, b, _ = materiale(nome)
    P = N.attr("p_riposo", uscita="Vector")
    x, y, z = N.xyz(P)
    k = 2 * np.pi / .13
    s = [N.m("SINE", N.m("MULTIPLY", c, k)) for c in (x, y, z)]
    nx, ny, nz = N.xyz(N.v("ABSOLUTE", N.attr("n_riposo", uscita="Vector")))
    trama = N.m("ADD", N.m("ADD", N.m("MULTIPLY", N.m("MULTIPLY", s[1], s[2]), nx), N.m("MULTIPLY", N.m("MULTIPLY", s[0], s[2]), ny)), N.m("MULTIPLY", N.m("MULTIPLY", s[0], s[1]), nz))
    grana = N.rum(P, 9.0, 4.0, .65)
    tinta = N.mix(N.mappa(N.rum(P, .8, 3.0, .6), .3, .7), scuro, colore)
    tinta = N.mix(N.mappa(N.m("ADD", trama, N.m("MULTIPLY", grana, .8)), -.2, 1.1, 0.0, .5), tinta, chiaro)
    N.metti(b.inputs["Base Color"], tinta)
    b.inputs["Roughness"].default_value = .86
    b.inputs["Specular IOR Level"].default_value = .22
    b.inputs["Sheen Weight"].default_value = .08
    N.metti(b.inputs["Normal"], N.rilievo(N.m("ADD", trama, grana), .5, .00018))
    return m


def _materiale_semplice(nome, colore, scuro, ruvido, lucido=.3, grana=(6.0, .0002), velluto=0.0):
    """Gomma, fettuccia e maglia dei calzini: tinta appena mossa e grana leggera."""
    from natura import materiale
    m, N, b, _ = materiale(nome)
    P = N.attr("p_riposo", uscita="Vector")
    r = N.rum(P, grana[0], 4.0, .6)
    tinta = N.mix(N.mappa(N.rum(P, .7, 3.0, .6), .35, .75, 0.0, .8), colore, scuro)
    N.metti(b.inputs["Base Color"], tinta)
    N.metti(b.inputs["Roughness"], N.mappa(r, .3, .7, ruvido - .06, ruvido + .06))
    b.inputs["Specular IOR Level"].default_value = lucido
    b.inputs["Sheen Weight"].default_value = velluto
    N.metti(b.inputs["Normal"], N.rilievo(r, .4, grana[1]))
    return m


def _calza(ob):
    """Tessuti di scarpe e calzini sulla geometria di corpo.py."""
    tela = _materiale_tela("Tela", COLORI["tela"], "#6c7b97", "#485776")
    gomma = _materiale_semplice("Gomma", COLORI["gomma"], "#d9cfbd", .55, .4)
    panna = _materiale_semplice("Fettuccia", COLORI["panna"], "#ddd1bd", .9, .15, (22.0, .0003), .1)
    maglia = _materiale_semplice("Maglia dei calzini", "#f1eade", "#e2d8c8", .95, .1, (18.0, .0003), .2)
    riga = _materiale_semplice("Righe", "#46618f", "#3c5680", .5, .4)
    quali = {"suola": gomma, "puntale": gomma, "lacci": panna, "calzino": maglia, "tomaia": tela, "quarti": tela, "linguetta": tela, "tallone": tela,
             "filetto": gomma, "riga": riga, "occhielli": panna, "cucitura": panna}
    for nome, x in ob.items():
        mat = quali.get(nome.split("_")[0])
        if mat is None or nome == "corpo":
            continue
        me = x.data
        me.materials.clear()
        me.materials.append(mat)
        V, N = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", V)
        me.vertices.foreach_get("normal", N)
        _attr(me, "p_riposo", V.reshape(-1, 3) * 100)
        _attr(me, "n_riposo", N.reshape(-1, 3))


def _peluria(ob, f, quanti=30, lunga=.17):
    """La garzatura: peli di un millimetro e mezzo, dello stesso verde, che di fronte spariscono e in controluce fanno il bordo.
    Stanno legati ai quattro vertici della loro faccia e seguono la stoffa gia' posata, quindi non sfarfallano."""
    import bl
    from pelle import _campo, _dal_vivo, _gn, _scrivi
    rng = np.random.default_rng(5)
    V, F = f["V"], f["F"]
    area = np.linalg.norm(np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]), axis=1) / 2
    area *= 1 - .75 * f["coste"][F].mean(1)
    n = int(area.sum() * quanti)
    i = np.searchsorted(np.cumsum(area) / area.sum(), (np.arange(n) + rng.random(n)) / n).clip(0, len(F) - 1)
    a, b = rng.random(n), rng.random(n)
    w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], 1)
    k, u = 4, np.linspace(0, 1, 4)
    alto = lunga * rng.uniform(.45, 1.1, n)[:, None] * u - .012
    piega = lunga * rng.normal(0, .5, (n, 2, 1)) * u ** 1.6
    mat = bl.principled("Peluria della felpa", "#80967f", Roughness=.8)
    mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .1
    x = bl.capelli("felpa_peluria", np.zeros((n, k, 3)), .00003 * (1 - .75 * u)[None], mat)
    for c in range(4):
        _scrivi(x.data, f"i{c}", "INT", np.repeat(F[i, c], k))
        _scrivi(x.data, f"w{c}", "FLOAT", np.repeat(w[:, c], k))
    _scrivi(x.data, "scarto", "FLOAT_VECTOR", np.stack([piega[:, 0], piega[:, 1], alto], -1).reshape(-1, 3) * .01)
    x.parent = ob["scheletro"]
    N, entra, esce = _gn(x, "Segue la felpa")
    g, leggi = _dal_vivo(N, ob["felpa"])
    normale = N.nodo("GeometryNodeInputNormal").outputs[0]
    P = Q = None
    angoli = []
    for c in range(4):
        j, peso = _campo(N, f"i{c}", "INT"), _campo(N, f"w{c}", "FLOAT")
        p = leggi(j)
        angoli.append(p)
        s = N.nodo("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT", clamp=True)
        N.metti(s.inputs["Geometry"], g)
        N.metti(next(v for v in s.inputs if v.name == "Value" and v.enabled), normale)
        N.metti(s.inputs["Index"], j)
        m = next(o for o in s.outputs if o.enabled)
        p, m = N.v("SCALE", p, scala=peso), N.v("SCALE", m, scala=peso)
        P, Q = (p, m) if P is None else (N.v("ADD", P, p), N.v("ADD", Q, m))
    Q = N.v("NORMALIZE", Q)
    T = N.v("NORMALIZE", N.v("SUBTRACT", angoli[1], angoli[0]))
    assi = (T, N.v("CROSS_PRODUCT", Q, T), Q)
    for asse, q in zip(assi, N.xyz(_campo(N, "scarto", "FLOAT_VECTOR"))):
        P = N.v("ADD", P, N.v("SCALE", asse, scala=q))
    muovi = N.nodo("GeometryNodeSetPosition")
    N.metti(muovi.inputs["Geometry"], entra)
    N.metti(muovi.inputs["Position"], P)
    N.metti(esce.inputs[0], muovi.outputs[0])
    ob["felpa_peluria"] = x


def _risvolto(ob, nome, capo, bordo, dentro, sopra, fondo, mat, aria=.2):
    """L'interno della stoffa dove da un'apertura si vedrebbe il vuoto (la pelle coperta non c'e'): dal `bordo` una fascia entra per
    `fondo` cm e si chiude a imbuto fino a `aria` cm da cio' che sta `sopra` (collo, cosce, pantaloncini). L'imbuto
    guarda fuori, percio' prende luce. Segue stoffa e pelle gia' in posa. `bordo` e `dentro`: vertici del capo, orlo e giro piu' interno, che da' la
    direzione in cui si entra (None = perpendicolare al piano del bordo). `fondo` puo' cambiare lungo il giro."""
    import bl
    from pelle import _campo, _dal_vivo, _gn, _scrivi
    n, t = len(bordo), np.linspace(0, 1, 9)
    # per riga: quanto e' entrata (in parti di `fondo`) e quanto si e' avvicinata (0-1); le ultime due vanno lungo la pelle, cosi'
    # non si vede il taglio
    scende, stringe = np.r_[.15 + .85 * t, 1.3, 1.6], np.r_[t, 1, 1]
    righe = len(scende)
    F = _griglia(righe, n)
    V = ob[capo].data.vertices
    riposo = np.tile([V[int(i)].co[:] for i in bordo], (righe, 1))
    x = ob[nome] = bl.mesh(nome, riposo, F, mat)
    x.parent = ob["scheletro"]
    _scrivi(x.data, "i", "INT", np.tile(bordo, righe))
    if dentro is not None:
        _scrivi(x.data, "j", "INT", np.tile(dentro, righe))
    _scrivi(x.data, "scende", "FLOAT", (scende[:, None] * (fondo * np.ones(n))).ravel() * .01)
    _scrivi(x.data, "stringe", "FLOAT", np.repeat(stringe, n))
    riga, col = np.divmod(np.arange(len(F)), n)
    giri_r, giri_c = riga[:, None] + [0, 0, 1, 1], col[:, None] + [0, 1, 1, 0]
    _uv(x.data, "tela", np.stack([giri_c * .60, scende[giri_r]], -1))
    _uv(x.data, "fase_coste", np.stack([giri_c * 1.0, giri_r], -1))
    _attr(x.data, "p_riposo", riposo * 100 + np.c_[np.zeros((len(riposo), 2)), -np.repeat(scende, n)])
    _attr(x.data, "coste", np.ones(len(riposo)))
    _attr(x.data, "cucitura", np.full(len(riposo), 4.0))
    _attr(x.data, "linee", np.full((len(riposo), 3), 9.0))
    _attr(x.data, "linee2", np.full((len(riposo), 3), 9.0))
    N, entra, esce = _gn(x, "Segue " + nome)
    _, leggi = _dal_vivo(N, ob[capo])
    bersaglio, _ = _dal_vivo(N, sopra)
    posto, normale = (N.nodo(k).outputs[0] for k in ("GeometryNodeInputPosition", "GeometryNodeInputNormal"))

    def pelle(p, valore):
        s = N.nodo("GeometryNodeSampleNearestSurface", data_type="FLOAT_VECTOR")
        N.metti(s.inputs["Mesh"], bersaglio)
        N.metti(next(v for v in s.inputs if v.name == "Value" and v.enabled), valore)
        N.metti(s.inputs["Sample Position"], p)
        return next(o for o in s.outputs if o.name == "Value" and o.enabled)

    def distanza(p):
        """Verso dalla pelle al punto e distanza con segno (negativa = dentro), in metri."""
        d = N.v("SUBTRACT", p, pelle(p, posto))
        segno = N.m("SIGN", N.v("DOT_PRODUCT", d, pelle(p, normale)))
        return N.v("SCALE", N.v("NORMALIZE", d), scala=segno), N.m("MULTIPLY", N.v("LENGTH", d), segno)
    P = leggi(_campo(N, "i", "INT"))
    fuori, vuoto = distanza(P)
    if dentro is None:
        a, b, c, d = (leggi(int(bordo[k * n // 4])) for k in range(4))
        giu = N.v("NORMALIZE", N.v("CROSS_PRODUCT", N.v("SUBTRACT", a, c), N.v("SUBTRACT", d, b)))
    else:
        giu = N.v("SUBTRACT", leggi(_campo(N, "j", "INT")), P)
        giu = N.v("NORMALIZE", N.v("SUBTRACT", giu, N.v("SCALE", fuori, scala=N.v("DOT_PRODUCT", giu, fuori))))

    def verso_la_pelle(quanto):
        """Spostamento verso la pelle, senza mai tornare indietro verso l'orlo: con la testa reclinata il punto piu' vicino e' la
        mandibola e la fascia uscirebbe dallo scollo."""
        d = N.v("SCALE", fuori, scala=N.m("MULTIPLY", quanto, -1.0))
        return N.v("SUBTRACT", d, N.v("SCALE", giu, scala=N.m("MINIMUM", N.v("DOT_PRODUCT", d, giu), 0.0)))
    # dove l'orlo tocca gia' non c'e' niente da chiudere: la fascia si accorcia fino a sparire. Parte a meta' dello spessore
    entrata = N.m("MULTIPLY", _campo(N, "scende", "FLOAT"), N.mappa(vuoto, .0025, .0075))
    P = N.v("ADD", N.v("ADD", P, N.v("SCALE", giu, scala=entrata)), verso_la_pelle(SPESSORE[capo] * .005))
    fuori, vuoto = distanza(P)
    vuoto = N.m("SUBTRACT", vuoto, aria * .01)
    passo = N.m("MULTIPLY", N.m("MAXIMUM", vuoto, 0.0), _campo(N, "stringe", "FLOAT"))
    P = N.v("ADD", P, verso_la_pelle(passo))
    muovi = N.nodo("GeometryNodeSetPosition")
    N.metti(muovi.inputs["Geometry"], entra)
    N.metti(muovi.inputs["Position"], P)
    N.metti(esce.inputs[0], muovi.outputs[0])


def _risvolti(ob):
    """Collo e fondo della felpa, orli dei pantaloncini."""
    # nel busto gli anelli sono in fila: prima le coste in fondo, per ultime quelle del collo
    n = int((pronti()["felpa"]["parte"] == 0).sum())
    orlo, collo = np.arange((RIGHE_ORLO + 1) * N_BUSTO).reshape(-1, N_BUSTO), np.arange(n - (RIGHE_COLLO + 1) * N_BUSTO, n).reshape(-1, N_BUSTO)
    lana, tela = (ob[k].data.materials[0] for k in ("felpa", "pantaloncini"))
    _risvolto(ob, "felpa_collo", "felpa", collo[-1], None, ob["testa"]["testa"], .42, lana, aria=.1)      # le coste sono stese: verso il basso si allargano
    # in fondo solo ai fianchi e dietro: davanti la felpa sta in grembo e una fascia le uscirebbe da sotto
    dietro = gradino(np.sin(2 * np.pi * np.arange(N_BUSTO) / N_BUSTO), -.55, -.2)
    _risvolto(ob, "felpa_fondo", "felpa", orlo[0], orlo[2], ob["pantaloncini"], 1.2 * dietro, lana)
    for lato, G in zip("LR", pantaloncini()["gambe"]):
        _risvolto(ob, "pantaloncini_gamba." + lato, "pantaloncini", G[-1], G[-4], ob["corpo"], 1.2, tela)


def costruisci(ob, scarpe=True, peluria=True):
    """Veste il dizionario di corpo.costruisci(): aggiunge "felpa", "pantaloncini", "pantaloncini_filo", "pantaloncini_tasche",
    nasconde la pelle coperta e mette i tessuti a scarpe e calzini. Il corpo si deforma solo dove i vestiti lo coprono, con cinque
    chiavi: "Sotto lo scollo" (il collo rientra sotto quello della testa), "Testa indietro", "Testa avanti" e "Testa di lato" (gola, nuca e trapezi si ritirano),
    "Cavallo" (in piedi rientra l'attacco delle cosce). corpo.applica_posa le azzera, `segui` le riaccende."""
    import bl
    d = pronti()
    f, p = d["felpa"], d["pantaloncini"]
    x = _oggetto(ob, "felpa", f, _materiale_felpa(), 2)
    _uv(x.data, "tela", f["uv"])
    _uv(x.data, "fase_coste", f["coste_uv"])     # non "coste": UV e attributi condividono i nomi
    _attr(x.data, "p_riposo", f["V"])
    _attr(x.data, "coste", f["coste"])
    _attr(x.data, "cucitura", f["cucitura"])
    # con la testa reclinata all'indietro la base della gola spinge in avanti contro il collo della felpa: davanti la stoffa cede
    V = f["V"]
    davanti = gradino(V[:, 2], 71.0, 76.5) * gradino(-_direz(V[:, :2] - [0, .95])[:, 1], -.1, .75)
    k = x.shape_key_add(name="Testa indietro", from_mix=False)
    k.data.foreach_set("co", ((V + davanti[:, None] * [0, -1.1, 0]) * .01).astype(np.float32).ravel())
    _spessore(x, SPESSORE["felpa"], "Suddivisione")
    if peluria:
        _peluria(ob, f)
    x = _oggetto(ob, "pantaloncini", p, _materiale_twill(), 2)
    _uv(x.data, "tela", p["uv"])
    _attr(x.data, "p_riposo", p["V"])
    l = p["linee"]
    _attr(x.data, "linee", np.c_[l["orlo"], l["tasche"], l["patta"]])
    _attr(x.data, "linee2", np.c_[np.minimum(l["fianchi"], l["centro"]), l["toppe"], l["vera"]])
    _spessore(x, SPESSORE["pantaloncini"], "Suddivisione")
    x = _oggetto(ob, "pantaloncini_filo", d["pantaloncini_filo"], bl.principled("Filo", COLORI["filo"], Roughness=.7), 1)
    x = _oggetto(ob, "pantaloncini_tasche", d["pantaloncini_tasche"], _materiale_twill("Twill tasche", False), 1)
    _attr(x.data, "p_riposo", d["pantaloncini_tasche"]["V"])
    c = ob["corpo"]
    # il collo del corpo rientra di due millimetri, poi di sei: quello della testa gli passa davanti e la giunzione scende sotto lo
    # scollo, anche quando la mandibola aperta («curiosita'») tira indietro la gola
    k = c.shape_key_add(name="Sotto lo scollo", from_mix=False)
    P = np.empty(len(c.data.vertices) * 3, np.float32)
    k.data.foreach_get("co", P)
    P = P.reshape(-1, 3)
    w = (gradino(P[:, 2], .764, .772) * .0022 + gradino(P[:, 2], .761, .772) * .0040)[:, None]
    P[:, :2] -= w * _direz(P[:, :2] - [0, .0095])
    # e la pelle attorno scende sotto il risvolto della felpa: di lato se ne vedeva una scheggia
    P[:, 2] -= .013 * gradino(P[:, 2], .745, .765)
    k.data.foreach_set("co", P.ravel())
    # con la testa indietro la gola esce dallo scollo: sotto il bordo si ritira, mentre la felpa cede in avanti
    k = c.shape_key_add(name="Testa indietro", from_mix=False)
    k.data.foreach_get("co", P := np.empty(len(c.data.vertices) * 3, np.float32))
    P = P.reshape(-1, 3)
    P[:, 1] += .009 * gradino(P[:, 2], .72, .75) * gradino(-_direz(P[:, :2] - [0, .0095])[:, 1], -.1, .75)
    k.data.foreach_set("co", P.ravel())
    # col mento sul petto nuca e trapezi salgono e bucano la felpa da dietro: rientrano
    k = c.shape_key_add(name="Testa avanti", from_mix=False)
    k.data.foreach_get("co", P := np.empty(len(c.data.vertices) * 3, np.float32))
    P = P.reshape(-1, 3)
    P += (gradino(P[:, 2], .715, .745) * gradino(P[:, 1], -.005, .012))[:, None] * [0, -.021, -.011]
    k.data.foreach_set("co", P.ravel())
    # girandola di lato i trapezi si sollevano anche ai fianchi del collo: scendono e si stringono verso il collo
    k = c.shape_key_add(name="Testa di lato", from_mix=False)
    k.data.foreach_get("co", P := np.empty(len(c.data.vertices) * 3, np.float32))
    P = P.reshape(-1, 3)
    dietro = gradino(P[:, 1], -.005, .012)
    P += (gradino(P[:, 2], .710, .742) * gradino(P[:, 1], -.028, -.008))[:, None] * np.c_[-.012 * np.tanh(P[:, 0] / .02), -.021 * dietro, np.full(len(P), -.014)]
    k.data.foreach_set("co", P.ravel())
    # in piedi il cavallo dei pantaloncini sta piu' su di quello del corpo, che non si vede: l'attacco delle cosce rientra
    k = c.shape_key_add(name="Cavallo", from_mix=False)
    k.data.foreach_get("co", P := np.empty(len(c.data.vertices) * 3, np.float32))
    P = P.reshape(-1, 3)
    P[:, 2] += .017 * (1 - gradino(np.abs(P[:, 0]), .008, .04)) * gradino(P[:, 2], .315, .347) * (1 - gradino(P[:, 2], .36, .42))
    k.data.foreach_set("co", P.ravel())
    # pelle coperta
    n, gemelli = len(d["scoperta"]), ob["dati"]["gemelli"]
    tieni = np.r_[d["scoperta"], d["scoperta"][gemelli]]
    c.vertex_groups.new(name="_scoperta").add(np.flatnonzero(tieni).tolist(), 1, "ADD")
    m = c.modifiers.new("Sotto i vestiti", "MASK")
    m.vertex_group = "_scoperta"
    c.modifiers.move(c.modifiers.find("Sotto i vestiti"), 0)
    _risvolti(ob)
    if scarpe:
        _calza(ob)
    return ob


SOLE_FELPA = {"ritmo": ("#e4d59b", 1.12)}     # luce di parco.LUCI: colore del sole sulla felpa, quanto piu' forte
SOTTO_FELPA = {"oro": ("#7fa6e0", 3.6, .24)}   # luce da sotto, solo sulla felpa: colore, watt; quanto si toglie il rosso dal basso


def sole_felpa(ob, luce):
    """Nella luce calda del «ritmo» il salvia al sole diventa oliva e si perde nel prato. Il colore della stoffa non cambia: la felpa
    prende un sole suo, uguale all'altro ma meno arancione e appena piu' forte (il bordo in controluce). L'ombra resta com'e'.
    All'«oro» aggiunge invece un pannello da sotto. Da chiamare dopo parco.costruisci e prima di pelle.luce_occhi."""
    import bl
    import bpy
    stoffa = [ob[k] for k in ("felpa", "felpa_peluria", "felpa_collo", "felpa_fondo") if k in ob]
    if luce in SOTTO_FELPA:
        # all'«oro» il prato illuminato rimanda da sotto un giallo cosi' saturo che la parte bassa delle maniche sembra sporca: un
        # pannello freddo e una stoffa che li' riflette meno rosso la riportano verso il salvia. Il pannello sta appeso allo scheletro e
        # oscilla con lui
        colore, watt, contro = SOTTO_FELPA[luce]
        ob["felpa"].data.materials[0].node_tree.nodes["Contro il giallo"].outputs[0].default_value = contro
        o = bpy.data.objects.new("Sotto la felpa", bpy.data.lights.new("Sotto la felpa", "AREA"))
        bpy.context.scene.collection.objects.link(o)
        o.data.shape, o.data.size, o.data.color, o.data.energy = "DISK", 1.0, bl.rgb(colore)[:3], watt
        o.parent, o.location, o.rotation_euler = ob["scheletro"], (0, -.35, -.25), (np.pi, 0, 0)
        o.visible_camera = False
        o.light_linking.receiver_collection = bpy.data.collections.new("Solo felpa")
        for x in stoffa:
            o.light_linking.receiver_collection.objects.link(x)
    if luce not in SOLE_FELPA:
        return
    colore, forza = SOLE_FELPA[luce]
    sole = bpy.data.objects["Sole"]
    suo = sole.copy()
    suo.data = sole.data.copy()
    suo.name = "Sole felpa"
    suo.data.color, suo.data.energy = bl.rgb(colore)[:3], sole.data.energy * forza
    bpy.context.scene.collection.objects.link(suo)
    solo, tranne = (bpy.data.collections.new(n) for n in ("Sole felpa", "Sole senza felpa"))
    for x in stoffa:
        solo.objects.link(x)
    # anche le cornee: pelle.luce_occhi le toglie solo alle luci che non hanno gia' una lista loro
    for x in (*stoffa, ob["testa"]["cornea_sx"], ob["testa"]["cornea_dx"]):
        tranne.objects.link(x)
    for x in tranne.collection_objects:
        x.light_linking.link_state = "EXCLUDE"
    suo.light_linking.receiver_collection, sole.light_linking.receiver_collection = solo, tranne


# Gradi della testa rispetto al collo (positivi = indietro) fra cui scollo e nuca si adattano. Nelle pose del solo corpo si resta fra
# -10 e -2 e non serve quasi niente; le inquadrature del film (parco.CAMERE, voce "testa") vanno molto oltre.
INDIETRO, AVANTI = (2.0, 20.0), (-8.0, -33.0)
DI_LATO = (4.0, 18.0)                      # testa girata o piegata di lato, in tutti e due i versi: anche cosi' il trapezio buca la schiena


def _testa(ob):
    """Gradi della testa rispetto al collo: quanto e' reclinata all'indietro, quanto e' girata e piegata di lato."""
    p = ob["scheletro"].pose.bones
    asse = lambda n: (p[n].matrix @ p[n].bone.matrix_local.inverted()).to_3x3()
    M = asse("collo").inverted() @ asse("testa")
    return np.degrees(np.arctan2(-M[2][1], M[2][2])), np.degrees(np.hypot(np.arctan2(M[1][0], M[0][0]), np.arcsin(M[2][0])))


CAPI = ("felpa", "pantaloncini", "pantaloncini_filo", "pantaloncini_tasche")


def applica_posa(ob, fase="riposo", altalena=None, **modo):
    """Muove corpo e vestiti insieme: stessi argomenti di corpo.applica_posa."""
    corpo.applica_posa(ob, fase, altalena, **modo)
    segui(ob, fase, **modo)


def segui(ob, fase="riposo", **modo):
    """Solo i vestiti, per quando il corpo l'ha gia' messo in posa qualcun altro (lookdev_camere.metti): stessa fase, stessa
    ampiezza. Le rotazioni aggiunte a mano alle ossa le segue lo scheletro."""
    import bpy
    ob["corpo"].data.shape_keys.key_blocks["Sotto lo scollo"].value = 1            # il corpo azzera le chiavi che non conosce
    ob["corpo"].data.shape_keys.key_blocks["Cavallo"].value = fase == "riposo"
    bpy.context.view_layer.update()
    gradi, di_lato = _testa(ob)
    for x, chiave, (da, a) in (("felpa", "Testa indietro", INDIETRO), ("corpo", "Testa indietro", INDIETRO), ("corpo", "Testa avanti", AVANTI)):
        ob[x].data.shape_keys.key_blocks[chiave].value = np.clip((gradi - da) / (a - da), 0, 1)
    chiavi = ob["corpo"].data.shape_keys.key_blocks
    chiavi["Testa di lato"].value = gradino(di_lato, *DI_LATO)
    chiavi["Testa avanti"].value *= 1 - chiavi["Testa di lato"].value               # la nuca rientra gia' con l'altra
    pesi = np.zeros(len(TAPPE))
    if fase != "riposo":
        # curva di Catmull-Rom fra le quattro tappe attorno: passa per tutte e non cambia velocita' di colpo
        n = len(TAPPE)
        u = np.interp(corpo.fasi_vere(fase, **modo)[0], TAPPE, np.arange(n))
        k = int(min(u, n - 2))
        u -= k
        for j, w in zip(range(k - 1, k + 3), (-u + 2 * u ** 2 - u ** 3, 2 - 5 * u ** 2 + 3 * u ** 3, u + 4 * u ** 2 - 3 * u ** 3, u ** 3 - u ** 2)):
            pesi[min(max(j, 0), n - 1)] += w / 2
    for nome in CAPI:
        for t, w in zip(TAPPE, pesi):
            ob[nome].data.shape_keys.key_blocks[f"fase_{t:g}"].value = w
    bpy.context.view_layer.update()


# --- verifica -------------------------------------------------------------------------------------
def _dentro(albero, P):
    """Distanza con segno (cm, negativa = dentro) di ogni punto dalla superficie."""
    out = np.empty(len(P))
    for i, p in enumerate(P.tolist()):
        q, n, _, _ = albero.find_nearest(p)
        out[i] = (p[0] - q[0]) * n[0] + (p[1] - q[1]) * n[1] + (p[2] - q[2]) * n[2]
    return out


def _buca(P, T, V, F, esterne):
    """(cm, punto): di quanto la superficie P, T esce dalla faccia esterna del capo V, F (le prime `esterne` facce: Solidify le mette
    in testa). Si parte dai triangoli che si tagliano davvero; la profondita' si legge sui vertici li' attorno."""
    from mathutils.bvhtree import BVHTree
    E = BVHTree.FromPolygons(V.tolist(), F[:esterne].tolist())
    tagli = sorted({a for a, _ in BVHTree.FromPolygons(P.tolist(), T.tolist()).overlap(E)})
    if not tagli:
        return 0.0, None
    vicini = np.isin(T, np.unique(T[tagli])).any(1)               # i triangoli tagliati e quelli che li toccano
    peggio, dove = 0.0, None
    for p in P[np.unique(T[vicini])].tolist():
        q, m, _, dist = E.find_nearest(p)
        if dist > peggio and sum((a - b) * c for a, b, c in zip(p, q, m)) > .9 * dist:
            peggio, dove = dist, p
    return peggio, dove


def verifica(ob, alt, passo=5):
    """Misura sulla geometria valutata da Blender (chiavi, scheletro, spessore, suddivisione). Distanze in mm, negative = compenetrazione.
    Pelle intera, anche dove la maschera la nasconde; la zona schiacciata fra cosce e asse e' contata a parte."""
    from mathutils.bvhtree import BVHTree
    albero = lambda v, t: BVHTree.FromPolygons(v.tolist(), t.tolist())
    maschera = ob["corpo"].modifiers["Sotto i vestiti"]
    for k in CAPI:
        for m in ob[k].modifiers:
            if m.type == "SUBSURF":
                m.levels = 1
    asse, corde, giunti = (albero(*corpo._valutata(alt["mobili"][i])) for i in (0, 1, 3))
    casi = [(f, dict(ampiezza=a)) for a in (1.0, .5) for f in np.linspace(0, 2, 9)]
    casi += [(f, dict(asimmetria=a, verso=v)) for a in (.6, 1.0) for f in (0, .5, 1, 1.5, 2) for v in (-1, 1)]
    casi += [(f, {}) for f in (.0625, .4375, .8125, 1.1875, 1.5625, 1.9375)]             # fra una tappa e l'altra
    peggio, d = {}, pronti()
    print("mm; 'fuori' = quanto sporge oltre la faccia esterna del capo, il resto sono distanze (negative = dentro)")
    for fase, modo in [("riposo", {})] + casi:
        applica_posa(ob, fase, alt if fase != "riposo" else None, **modo)
        capi = {k: corpo._valutata(ob[k]) for k in ("felpa", "pantaloncini")}
        maschera.show_viewport = True
        Vs, Ts = corpo._valutata(ob["corpo"])
        maschera.show_viewport = False
        V, T = corpo._valutata(ob["corpo"])
        maschera.show_viewport = True
        pelle_, r = albero(V, T), {}
        for k, (P, F) in capi.items():
            Q = P[::passo]
            q = _dentro(pelle_, Q)
            q[Q[:, 2] > 82] = 9
            sotto = (Q[:, 2] < 43.4) & (np.abs(Q[:, 1]) < 11) & (fase != "riposo")
            r["stoffa " + k] = q[~sotto].min()
            if k == "pantaloncini" and sotto.any():
                r["sull'asse"] = q[sotto].min()
            if fase != "riposo":
                b = Q[(Q[:, 2] < 43.5)]
                if len(b):
                    r["asse"] = min(r.get("asse", 9), _dentro(asse, b).min())
                x = P[(P[:, 2] > 69)]
                r["corde"] = min(r.get("corde", 9), (np.hypot(np.abs(x[:, 0]) - 26, x[:, 1]).min() if len(x) else 9) - corpo.CORDA_R)
                r["urti con corde e giunti"] = r.get("urti con corde e giunti", 0) + len(albero(P, F).overlap(corde)) + len(albero(P, F).overlap(giunti))
        # cio' che si vede bucare
        buchi = {"pelle fuori da " + k: _buca(Vs, Ts, *capi[k], 8 * len(d[k]["F"])) for k in capi}
        buchi["pantaloncini fuori da felpa"] = _buca(*capi["pantaloncini"], *capi["felpa"], 8 * len(d["felpa"]["F"]))
        r.update({k: v[0] for k, v in buchi.items()})
        nome = f"{fase if fase == 'riposo' else format(fase, '.3f')} " + " ".join(f"{k} {v:g}" for k, v in modo.items())
        print(f"{nome:32s}" + "  ".join(f"{k} {v if 'urti' in k else v * 10:+.1f}" for k, v in r.items()),
              {k: np.round(v[1], 1).tolist() for k, v in buchi.items() if v[0] > .02} or "", flush=True)
        for k, v in r.items():
            m = max if "urti" in k or "fuori" in k else min
            peggio[k] = m(peggio.get(k, v), v)
    print("PEGGIORE", {k: round(float(v if "urti" in k else v * 10), 2) for k, v in peggio.items()})
    # continuita': accelerazione dei vertici nel riferimento dello scheletro alla fase piu' veloce (pendolo da 68 fotogrammi)
    for k in ("felpa", "pantaloncini"):
        q = np.array(d[k]["q"]) * 10
        f = 2 * np.pi / 68 / .125                            # tappe per fotogramma
        v = np.linalg.norm(np.diff(q, axis=0), axis=2) * f
        a = np.linalg.norm(np.diff(q, 2, axis=0), axis=2) * f ** 2
        print(f"CONTINUITA {k}: moto proprio al massimo {v.max():.1f} mm a fotogramma (99% sotto {np.quantile(v, .99):.1f}); "
              f"variazione da un fotogramma all'altro al massimo {a.max():.1f} mm (99% sotto {np.quantile(a, .99):.1f})")
    applica_posa(ob)


if os.environ.get("CAPO") and __name__ == "vestiti":      # i capi di prova: vedi capi.py
    import capi
    capi.indossa()


if __name__ == "__main__":
    d = pronti()
    print({k: v["V"].shape[0] for k, v in d.items() if isinstance(v, dict) and "V" in v}, "orli lungo l'osso, tappa peggiore:", d["risale"])
