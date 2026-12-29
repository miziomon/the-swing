"""Prova dei due capi nuovi, con le spalle vere. Si accende con CAPO=maglietta oppure CAPO=felpa2; senza, niente di questo file
viene usato e la felpa e' quella di sempre.

    CAPO=maglietta .venv/Scripts/python.exe src/capi.py      forma e tappe, in render/.cache/<capo>

Il capo resta "felpa" per chi lo usa: `indossa` cambia dentro vestiti.py forma, materiale e maschera, il resto (scheletro, chiavi,
luci, pose) e' quello di oggi. Centimetri e riferimento di corpo.py.
"""
import functools
import hashlib
import os
import pickle
import sys
import time

import numpy as np

import corpo
import vestiti as v
from corpo import _direz, _griglia, _normali
from geo import *

CAPO = os.environ["CAPO"]
CORTA = CAPO == "maglietta"
assert CAPO in ("maglietta", "felpa2"), CAPO

# --- forma ----------------------------------------------------------------------------------------
# quota, mezza larghezza, davanti (y), dietro (y): fino in cima il busto non si stringe, le spalle le taglia `_tetto`
if CORTA:
    BUSTO = np.array([(42.2, 11.9, -9.3, 8.9), (46.0, 11.7, -9.1, 8.7), (50.0, 11.4, -8.7, 8.4), (54.0, 11.0, -8.2, 8.1), (58.0, 10.7, -7.7, 8.0), (62.0, 10.5, -7.1, 8.0),
                      (66.0, 10.6, -6.6, 8.0), (70.0, 11.2, -6.2, 7.9), (74.0, 11.8, -6.0, 7.8), (80.0, 11.8, -6.0, 7.6)])
    MANICA_R = [(0, 4.8), (3.0, 4.5), (6.0, 4.15), (9.0, 3.95), (12.0, 3.95)]
    ORLO, FONDO, ALTE_COSTE, RIGHE_ORLO = 42.2, 6.9, 1.6, 3          # FONDO: cm dalla spalla a cui finisce la manica
else:
    BUSTO = np.array([(43.8, 11.4, -9.1, 8.5), (46.6, 11.8, -9.8, 8.9), (48.5, 12.2, -10.3, 9.3), (52.0, 12.1, -10.1, 9.1), (56.0, 11.6, -9.4, 8.8), (60.0, 11.2, -8.6, 8.7),
                      (64.0, 11.1, -7.9, 8.6), (70.0, 11.5, -6.8, 8.3), (74.0, 12.0, -6.5, 8.1), (80.0, 12.0, -6.4, 8.0)])
    MANICA_R = [(0, 5.2), (4.0, 5.05), (8.0, 4.8), (12.0, 4.6), (15.0, 4.55), (18.0, 4.3), (22.0, 4.2)]
    ORLO, FONDO, ALTE_COSTE, RIGHE_ORLO = 43.8, 9.6, 3.0, 6
SCOLLO = dict(centro=(0, .95), mezzi=(5.35, 4.8), alto=77.6, davanti=1.7, coste=.85, chiude=(.195, .085))
GIRO = dict(centro=(1.0, 68.6), mezzi=(4.7, 6.1))                    # giromanica: y e quota
N = v.N_BUSTO
RIGHE_SOTTO, RIGHE_FORO, RIGHE_SOPRA, RIGHE_COLLO, MEZZO_FORO = 34, 19, 12, 4, 7
N_MANICA = 2 * (2 * MEZZO_FORO + RIGHE_FORO)
RIGHE_CORTE, RIGHE_LUNGHE, RIGHE_POLSINO = 13, 21, 6


def _tab(z, k, T=BUSTO):
    c = corpo._profilo(tuple(T[:, 0]), tuple(T[:, k]))
    return np.interp(z, c[:, 0], c[:, 1])


def _tetto(P):
    """La linea delle spalle: dal collo quasi piana, scende verso il punto della spalla e tonda davanti e dietro."""
    x = np.maximum(np.sqrt(P[:, 0] ** 2 + .3) - 5.0, 0)
    return P[:, 2] - (77.5 - .18 * x - .022 * x ** 2 - .045 * (P[:, 1] - 1.4) ** 2)


def forma(P):
    return smin(smax(v._busto(P), _tetto(P), 2.6), v._maniche(P), 1.8)


def taglia():
    """Il capo cucito, a riposo: stesse voci di vestiti.felpa."""
    n, m = N, MEZZO_FORO
    righe = RIGHE_ORLO + RIGHE_SOTTO + RIGHE_FORO + RIGHE_SOPRA + RIGHE_COLLO + 1
    r0, r1 = RIGHE_ORLO + RIGHE_SOTTO, RIGHE_ORLO + RIGHE_SOTTO + RIGHE_FORO
    rc = r1 + RIGHE_SOPRA
    th = 2 * np.pi * np.arange(n) / n                     # 0 = fianco sinistro, 90 = schiena
    zc, zb = GIRO["centro"][1], GIRO["mezzi"][1]
    z = np.r_[np.linspace(ORLO, ORLO + ALTE_COSTE, RIGHE_ORLO + 1)[:-1], np.linspace(ORLO + ALTE_COSTE, zc - zb, RIGHE_SOTTO + 1)[:-1], np.linspace(zc - zb, 72.5, RIGHE_FORO + 1)]
    A = np.zeros((righe, n, 3))
    C = np.repeat(np.c_[np.zeros(len(z)), (_tab(z, 2) + _tab(z, 3)) / 2, z], n, 0)
    D = np.tile(np.c_[np.cos(th), np.sin(th), np.zeros(n)], (len(z), 1))
    A[:len(z)] = (C + lancia(v._busto, C, D, 4.0)[:, None] * D).reshape(len(z), n, 3)
    cx, cy = SCOLLO["mezzi"]
    giro = np.c_[cx * np.cos(th), SCOLLO["centro"][1] + cy * np.sin(th), SCOLLO["alto"] - SCOLLO["davanti"] * gradino(-np.sin(th), -.35, 1.0)]
    giro = proietta(forma, giro, 6)
    t = np.linspace(0, 1, RIGHE_SOPRA + 1)[:, None, None]
    A[r1:rc + 1] = A[r1] * (1 - t) + giro * t
    idx = np.arange(righe * n).reshape(righe, n)
    F = _griglia(righe, n)
    riga, col = np.divmod(np.arange(len(F)), n)
    foro = (riga >= r0) & (riga < r1) & (((col + m) % n < 2 * m) | ((col - n // 2 + m) % n < 2 * m))
    pezzi_F = [F[~foro]]
    giri_r, giri_c = riga[~foro, None] + [0, 0, 1, 1], col[~foro, None] + [0, 1, 1, 0]
    uv = [np.stack([giri_c * .60, giri_r * .58], -1)]
    fasi = [np.stack([giri_c * np.where(giri_r > r1, 1.0, 2.0), giri_r], -1).astype(float)]

    # giro del foro, visto da fuori, in senso antiorario partendo dal basso davanti
    bordo = [(r0, c) for c in range(-m, m)] + [(r, m) for r in range(r0, r1)] + [(r1, c) for c in range(m, -m, -1)] + [(r, -m) for r in range(r1, r0, -1)]
    ang = np.radians(-135) + 2 * np.pi * np.arange(N_MANICA) / N_MANICA                # 0 = dietro, 90 = sopra
    G0 = np.c_[np.full(N_MANICA, 11.4), GIRO["centro"][0] + GIRO["mezzi"][0] * np.cos(ang), zc + zb * np.sin(ang)]
    G0 = proietta(forma, G0, 30)
    # la manica: anelli dal giro all'orlo. Sotto l'ascella e' cortissima, come nelle magliette vere
    sotto = ((1 - np.sin(ang)) / 2) ** 2
    u = np.linspace(0, FONDO, RIGHE_CORTE + 1)[1:]
    if not CORTA:
        u = np.r_[u, np.linspace(FONDO, v.POLSINO[0], RIGHE_LUNGHE + 1)[1:], np.linspace(*v.POLSINO, RIGHE_POLSINO + 1)[1:]]
    su = np.zeros((len(u), N_MANICA))
    k = (np.arange(1, RIGHE_CORTE + 1) / RIGHE_CORTE)[:, None]
    fine = FONDO + (1.1 if CORTA else 3.4) * sotto
    parte0 = 1.6 + 5.4 * sotto                            # dove sta il giromanica, lungo il braccio
    su[:RIGHE_CORTE] = parte0 * (1 - k) + fine * k
    if not CORTA:
        q = (u[RIGHE_CORTE:, None] - FONDO) / (v.POLSINO[0] - FONDO)
        su[RIGHE_CORTE:] = np.where(q < 1, fine * (1 - q) + v.POLSINO[0] * q, u[RIGHE_CORTE:, None])
    assi, T = v._asse_braccio(su)
    dietro = _direz(np.array([0, 1.0, 0]) - T[..., 1:2] * T)
    sopra = np.cross(T, dietro)
    sopra *= np.sign(sopra[..., 2:3])
    raggio = np.interp(su, *np.array(MANICA_R).T)
    giro_m = lambda r, assi: assi + r[..., None] * (np.cos(ang)[None, :, None] * dietro + np.sin(ang)[None, :, None] * sopra)
    M = giro_m(raggio, assi)
    M[:RIGHE_CORTE] = G0 * (1 - k[..., None]) + M[RIGHE_CORTE - 1] * k[..., None]
    V, n_v, maniche = [A.reshape(-1, 3)], righe * n, []
    V[0] = V[0].copy()
    for segno in (1, -1):
        anello0 = np.array([idx[r, c % n] if segno > 0 else idx[r, (n // 2 - c) % n] for r, c in bordo])
        V[0][anello0] = G0 * [segno, 1, 1]
        G = np.vstack([anello0, n_v + np.arange(M.shape[0] * N_MANICA).reshape(-1, N_MANICA)])
        q = np.stack([G[:-1], np.roll(G[:-1], -1, 1), np.roll(G[1:], -1, 1), G[1:]], -1).reshape(-1, 4)
        V.append(M.reshape(-1, 3) * [segno, 1, 1])
        pezzi_F.append(q if segno > 0 else q[:, ::-1])
        qr, qc = np.divmod(np.arange(len(q)), N_MANICA)
        w = np.stack([(qc[:, None] + [0, 1, 1, 0]) * .60, np.r_[0, u][qr[:, None] + [0, 0, 1, 1]]], -1)
        uv.append(w if segno > 0 else w[:, ::-1])
        fasi.append(uv[-1] * [1 / .60, 1])
        maniche.append(G)
        n_v += len(V[-1])
    parte = np.r_[np.zeros(righe * n, int), np.ones(M.shape[0] * N_MANICA, int), np.full(M.shape[0] * N_MANICA, 2)]
    V, F = np.vstack(V), np.vstack(pezzi_F)
    usati = np.zeros(len(V), bool)
    usati[F] = True
    E = spigoli(F)
    liberi = usati.copy()
    liberi[idx[[0, *range(rc, righe)]]] = False
    for G in maniche:
        liberi[np.r_[G[0], G[RIGHE_CORTE:].ravel()]] = False
    V = rilassa(forma, V, E, liberi, 260, .5)
    if not CORTA:                                         # manica tirata su: pieghe sopra il polsino, come nella felpa di oggi
        for G, segno in zip(maniche, (1, -1)):
            dr, ds = v._pieghe_manica(su, np.tile(ang, (len(su), 1)), segno)
            fin = gradino(su, 9.5, 12.0) * (1 - gradino(su, v.POLSINO[0] - .9, v.POLSINO[0]))
            stretto = gradino(su, v.POLSINO[0] - .75, v.POLSINO[0] + .15)
            r = raggio * (1 - stretto) + v.POLSINO_R * stretto + .12 * gradino(su, v.POLSINO[0], v.POLSINO[0] + .3) + dr * fin
            W = giro_m(r, v._asse_braccio(su + ds * fin)[0]) * [segno, 1, 1]
            V[G[1 + RIGHE_CORTE:]] = W[RIGHE_CORTE:]
    # collo: la fascia a coste sale e stringe appena
    base = V[idx[rc]]
    for j in range(1, RIGHE_COLLO + 1):
        t = j / RIGHE_COLLO
        kx, ky = SCOLLO["chiude"]
        V[idx[rc + j]] = base * [1 - kx * t, 1, 1] + np.c_[np.zeros(n), -(base[:, 1] - SCOLLO["centro"][1]) * ky * t, np.full(n, SCOLLO["coste"] * t)]
    corsa, lungo = np.zeros((len(V), 2)), np.zeros(len(V))
    for G in maniche:
        lungo[G[1:]] = su
    if not CORTA:
        for G in maniche:
            corsa[G[1:]] = np.stack([np.repeat(u[:, None], N_MANICA, 1), su], -1)
    coste = np.zeros(len(V), int)
    coste[idx[rc:]] = 3
    if not CORTA:
        coste[idx[:RIGHE_ORLO + 1]] = 1
        for G in maniche:
            coste[G[-RIGHE_POLSINO - 1:]] = 2
    chiusa = lambda i: np.r_[i, i[-2:0:-1]]               # una cucitura aperta va e torna
    cuciture = [idx[rc], *(G[0] for G in maniche), *(chiusa(idx[r1:rc + 1, c]) for c in (0, n // 2)), *(chiusa(idx[:r0 + 1, c]) for c in (0, n // 2))]
    if not CORTA:
        cuciture += [idx[RIGHE_ORLO], *(G[-RIGHE_POLSINO - 1] for G in maniche)]
    orlo_m = [G[-RIGHE_POLSINO - 1:] for G in maniche] if not CORTA else [G[-3:] for G in maniche]
    V_, F_, mappa = compatta(V, F)
    tieni = np.flatnonzero(mappa >= 0)
    return dict(V=V_, F=F_, parte=parte[tieni], coste=coste[tieni], corsa=corsa[tieni], lungo=lungo[tieni], cuciture=[mappa[c] for c in cuciture],
                collo=[mappa[idx[j]] for j in range(rc, righe)], orlo=[mappa[idx[j]] for j in range(RIGHE_ORLO + 1)],
                polsini=[[mappa[g] for g in G] for G in orlo_m], maniche=[mappa[G] for G in maniche],
                uv=np.concatenate(uv), coste_uv=np.concatenate(fasi))


# --- stoffa ---------------------------------------------------------------------------------------
def pesi(capo):
    """Come vestiti._pesi, ma la manica non si avvita col braccio: tenendo la corda l'omero gira su se stesso di 90 gradi, la stoffa no.
    Quella lunga lo segue solo dal gomito in giu'."""
    W = v._pesi(capo, "felpa")
    sciolta = 1.0 if CORTA else (1 - gradino(capo["lungo"], 3.0, 13.0))[:, None]
    giu = [corpo.IO[k] for k in ("omero", "avambraccio", "torsione", "mano")]
    for lato in (0, v.NB):
        i = [lato + k for k in giu]
        W[:, lato + corpo.IO["braccio"]] += (sciolta * W[:, i]).sum(1)
        W[:, i] *= 1 - sciolta
    return W


def ferma(capo):
    """Quanto ogni punto resta dov'e' stato cucito. Le spalle del corpo sono strette e cadenti e la stoffa, pesando, ci si
    accascerebbe: li' la tiene su il taglio, e piu' in basso e' libera."""
    k = v._ferma_felpa(capo)
    if CORTA:
        for p in capo["polsini"]:
            k[np.concatenate(p)] = 0
    return np.maximum(k, TIENE * gradino(capo["V"][:, 2], 67.5, 73.0))


TIENE = .10
PREME, PIEGA = {.95: .55, .45: .18}, .42                  # lungo i fili e in diagonale: la stoffa che avanza non si accorcia, fa una piega
BRACCIA_GIU = 24.0                                        # gradi: come in storyboard.in_piedi


@functools.lru_cache
def _in_piedi():
    """Le ossa con le braccia lungo i fianchi. A riposo stanno aperte a 39 gradi e nel film non succede mai: il capo si taglia e si
    adagia cosi', altrimenti sotto le ascelle avanzerebbe un palmo di stoffa."""
    return corpo.muovi({"braccio": corpo._rot((0, 1, 0), BRACCIA_GIU), "avambraccio": corpo._rx(-16)}, np.eye(4))


@functools.lru_cache
def _verso_seduto(s):
    """Come vestiti._verso_seduto, ma parte dalle braccia lungo i fianchi."""
    A, B, out = _in_piedi(), v._seduto(), {}
    for n in corpo.NOMI:
        a, _, padre, _ = corpo.OSSA[n]
        Ma, Mb = ((np.linalg.inv(D[padre]) if padre else np.eye(4)) @ D[n] for D in (A, B))
        q = corpo._quat(Ma[:3, :3].T @ Mb[:3, :3])
        q = q * (1 if q[0] >= 0 else -1)
        gradi = np.degrees(2 * np.arctan2(np.linalg.norm(q[1:]), q[0]))
        X = np.eye(4)
        X[:3, :3] = Ma[:3, :3] @ corpo._rot(q[1:] if gradi > 1e-4 else (1, 0, 0), gradi * s)
        X[:3, 3] = a - X[:3, :3] @ a
        if not padre:
            X[:3, 3] += s * (Mb[:3, :3] @ a + Mb[:3, 3] - a)
        out[n] = (out[padre] if padre else np.eye(4)) @ X
    return np.array([out[n] for n in corpo.NOMI] + [v.S4 @ out[n] @ v.S4 for n in corpo.NOMI])


# Dove la stoffa comincia a piegarsi, e perche'. GREMBO, da seduto: lato (-1 davanti, 1 dietro), centro x, z, mezza lunghezza, pendenza,
# altezza, larghezza. ASCELLA, che tira quando le mani vanno alle corde (e un po' anche a braccia giu'), e CADE, in piedi, dal petto e dalle
# scapole verso il fondo: lato, partenza, fine, altezza, larghezza. Centimetri sul capo cucito. Sono inviti: altezza e forma le trova il
# calcolo. Nessuna e' simmetrica e nessuna attraversa il disegno sul petto.
GREMBO = [(-1, -3.0, 54.0, 6.5, .17, 1.5, 1.7), (-1, 4.6, 50.0, 5.5, -.24, 1.35, 1.7), (1, 2.0, 51.5, 7.0, -.10, 1.1, 1.8), (1, -4.5, 56.5, 5.0, .22, .9, 1.7)]
ASCELLA = [(-1, (9.8, 65.5), (5.2, 52.5), 1.5, 1.5), (-1, (-10.0, 66.0), (-6.4, 57.0), 1.15, 1.4), (-1, (-10.6, 61.5), (-7.6, 49.5), 1.2, 1.5),
           (1, (9.8, 66.0), (3.6, 57.5), 1.1, 1.5), (1, (-9.8, 65.0), (-5.0, 54.5), 1.2, 1.5)]
CADE = [(-1, (6.6, 58.0), (8.4, 41.0), 1.1, 1.7), (-1, (-4.6, 53.0), (-6.4, 41.0), .9, 1.8), (1, (4.6, 62.0), (6.6, 41.0), 1.0, 1.8), (1, (-5.0, 56.0), (-5.2, 41.0), .8, 1.7)]


def pieghe(capo):
    """Altezza delle pieghe lungo la normale: (del grembo, dell'ascella, di quando sta in piedi)."""
    x, y, z = capo["V"].T
    ny = _direz(np.c_[x, y - (_tab(z, 2) + _tab(z, 3)) / 2])[:, 1]
    onda = lambda d: campana(d, 1.0) - .55 * campana(d + 1.6, .9) - .35 * campana(d - 1.6, .9)
    grembo, ascella, cade = np.zeros((3, len(x)))
    for lato, x0, z0, mezza, pende, alta, larga in GREMBO:
        d = (z - z0 - pende * (x - x0) - .02 * (x - x0) ** 2) / larga
        grembo += alta * onda(d) * campana(x - x0, mezza * .62) * gradino(ny * lato, .05, .55)
    for alto, righe in ((ascella, ASCELLA), (cade, CADE)):
        for lato, a, b, alta, larga in righe:
            a, b = np.array(a), np.array(b)
            L = np.linalg.norm(b - a)
            u, q = (b - a) / L, np.c_[x, z] - a
            s, d = q @ u / L, (q @ [-u[1], u[0]]) / larga
            lungo = gradino(s, -.05, .2) * (1 - gradino(s, .5, 1.1)) if alto is ascella else gradino(s, -.2, .9)
            alto += alta * onda(d - .4 * s ** 2) * lungo * gradino(ny * lato, -.2, .3)
    return np.array([grembo, ascella, cade]) * (capo["parte"] == 0)


class Tela(v.Stoffa):
    """La stoffa di vestiti.py con le misure prese a braccia giu' e le pieghe gia' nella curvatura."""

    def __init__(self, capo, W):
        R, T = v._muovi(W, _verso_seduto(0.0))
        super().__init__(dict(capo, V=np.einsum("nij,nj->ni", R, capo["V"]) + T), "felpa")
        self.capo, self.piega, self.liscia = capo, PIEGA, self.h0
        lunga = (capo["lungo"] > 0) & (not CORTA)        # la manica tirata su ha gia' le sue pieghe
        self.molle = [(i, j, L, riserva, tira, np.where(lunga[i] | lunga[j], preme, np.maximum(preme, PREME[tira])), teso)
                      for i, j, L, riserva, tira, preme, teso in self.molle]
        self.inviti = [h - self.A @ h for h in pieghe(capo)]

    def curva(self, X, N):
        t, (grembo, ascella, cade) = self.quanto, self.inviti
        self.h0 = self.liscia + t * grembo + (.4 + .6 * t) * ascella + (1 - t) * (1.0 if CORTA else .3) * cade       # il fondo a coste tiene raccolta la felpa
        super().curva(X, N)


ACCENTO = 1.0


def accenta(s, X, N, fondo):
    """Le pieghe del busto un po' piu' profonde di quelle che lascia il calcolo: sotto un cielo chiaro, senza ombre nette, quelle vere
    si perderebbero. Cresce solo cio' che nella tela cucita non c'era; intorno al disegno sul petto e agli orli meno. `fondo`: di quanti
    cm puo' affondare (poi il corpo la rispinge fuori solo da seduto)."""
    def rilievo(P):
        Q = P.copy()
        for _ in range(50):
            Q = s.A @ Q
        return P - Q
    x, y, z = s.capo["V"].T
    disegno = campana(np.hypot(x / 6.5, (z - 63.6) / 5.5), .8) * (y < 0)
    quanto = (s.capo["parte"] == 0) * gradino(z, ORLO + .5, ORLO + 5) * (1 - gradino(z, 64, 70)) * (1 - .7 * disegno)
    h = ((rilievo(X) * N).sum(1) - (rilievo(s.capo["V"]) * _normali(s.capo["V"], s.capo["F"])).sum(1)) * quanto
    for _ in range(3):
        h = s.A @ h
    return X + ACCENTO * np.clip(h, -fondo, .9)[:, None] * N


def adagia(fel, W, film, F_sotto, **opz):
    """{tappa: vertici in posa}; "riposo" torna alle braccia aperte, cioe' alla forma da cui parte lo scheletro."""
    s = Tela(fel, W)
    s.fermo, s.F_sotto = ferma(fel), F_sotto
    P, _ = v.rilassa_capo(s, W, v.Sagoma(), film, **opz)
    P = {t: accenta(s, X, _normali(X, fel["F"]), .1 if t == "riposo" else .5) for t, X in P.items()}
    R, T = v._muovi(W, _verso_seduto(0.0))
    P["riposo"] = np.einsum("nji,nj->ni", R, P["riposo"] - T)
    return P


def film_pantaloncini():
    """I pantaloncini passo per passo, che la prima volta vanno ricalcolati: vestiti.py tiene solo le tappe."""
    def calcola():
        sagoma, pant = v.Sagoma(), v.pantaloncini()
        W = v._pesi(pant, "pantaloncini")
        s = v.Stoffa(pant, "pantaloncini")
        s.fermo[pant["bacino"][:3]] = .25
        P, film = v.rilassa_capo(s, W, sagoma, racconta=True)
        v._liscia_nel_tempo(W, P, pant, "pantaloncini", sagoma)
        return dict(capo=pant, W=W, P=P), np.array(film, np.float32)
    return _in_cache("film_pantaloncini", "", calcola)


def _sul_braccio(fel, P):
    """Intorno al giromanica il busto cede al braccio, che qui sotto si vede: vestiti.py lo appoggia solo al torace."""
    sagoma, x, z = v.Sagoma(), np.abs(fel["V"][:, 0]), fel["V"][:, 2]
    A, b = v._vicini_grafo(spigoli(fel["F"]), len(x)), sagoma.braccio
    i = np.flatnonzero((fel["parte"] == 0) & (x > 6) & (z > 56) & (z < 75))
    for t in v.TAPPE:
        X = P[t]
        Q, NQ = sagoma.posa(v._pose(t), sagoma.in_fase(t))
        for _ in range(8):
            Z = X.copy()
            v._spingi(X, v._vicini(X, i, Q[b], NQ[b], 3.0), .22, .6)
            X[:] = Z + .5 * (X - Z) + .5 * (A @ (X - Z))
        v._spingi(X, v._vicini(X, i, Q[b], NQ[b], 3.0), .15)


def calcola(racconta=False):
    pant, film = film_pantaloncini()
    fel = taglia()
    W = pesi(fel)
    P = adagia(fel, W, film, pant["capo"]["F"], racconta=racconta)
    v._liscia_nel_tempo(W, P, fel, "felpa", v.Sagoma(), (pant["P"], pant["capo"]["F"]))
    if CORTA:
        _sul_braccio(fel, P)
    return dict(pantaloncini=pant, felpa=dict(capo=fel, W=W, P=P))


# --- vestizione -----------------------------------------------------------------------------------
def scoperta(d):
    """Come vestiti._scoperta; con la manica corta si vede quasi tutto il braccio, che dentro la manica continua fino alla spalla."""
    if not CORTA:
        return SCOPERTA(d)
    p = corpo.pelle_pronta()
    fel = d["felpa"]["capo"]
    tieni, risale = SCOPERTA(dict(d, felpa=dict(d["felpa"], capo=dict(fel, polsini=[G[-3:] for G in fel["maniche"]]))))
    return tieni | (p["m"]["parte"] == 1), risale


STAMPA = dict(centro=(0.0, 63.6), alto=8.6, mezza=7.0)    # cm: x e quota sul petto, altezza del disegno, mezza misura dell'immagine


def impacchetta(d):
    from scipy.spatial import cKDTree
    out, c = v._impacchetta(d), d["felpa"]["capo"]
    V, f = c["V"], out["felpa"]
    # il disegno sta sulla tela cucita, vista da davanti: la terza coordinata lo spegne dietro e dove l'attributo manca
    f["stampa"] = np.c_[V[:, 0] - STAMPA["centro"][0], V[:, 2] - STAMPA["centro"][1], (c["parte"] == 0) * gradino(-V[:, 1], .5, 2.0)]
    f["orli"] = np.zeros(len(V))
    if CORTA:
        bordi = np.vstack([curva(V[g], 1500, True) for g in (c["orlo"][0], *(G[-1] for G in c["maniche"]))])
        f["orli"] = np.maximum(4 - cKDTree(bordi).query(V)[0], 0)
        f["uv"] = f["uv"] * 1.5                          # il jersey ha la maglia piu' fine
    return out


# --- cache ----------------------------------------------------------------------------------------
def _in_cache(nome, cartella, calcola, fino_a=None):
    """Il risultato di calcola() finche' non cambiano vestiti.py, corpo.py, geo.py e, con `fino_a`, questo file fino al segno dato."""
    qui = os.path.dirname(os.path.abspath(__file__))
    leggi = lambda n: open(os.path.join(qui, n), encoding="utf-8").read().split("\n# --- blender")[0]
    testo = leggi("vestiti.py") + leggi("corpo.py") + leggi("geo.py") + (leggi("capi.py").split("\n# --- " + fino_a)[0] if fino_a else "")
    dove = os.path.join(os.path.dirname(qui), "render", ".cache", cartella)
    file = os.path.join(dove, f"{nome}_{hashlib.sha1(testo.encode()).hexdigest()[:12]}.pkl")
    if not os.path.exists(file):
        if "bpy" in sys.modules:                          # Blender non ha scipy: calcola il Python del progetto
            import subprocess
            subprocess.run([os.path.join(os.path.dirname(qui), ".venv", "Scripts", "python.exe"), os.path.join(qui, "capi.py")], check=True)
        else:
            t, d = time.time(), calcola()
            os.makedirs(dove, exist_ok=True)
            for x in os.listdir(dove):
                if x.startswith(nome + "_"):
                    os.remove(os.path.join(dove, x))
            with open(file, "wb") as h:
                pickle.dump(d, h)
            print(f"calcolato {nome} in {time.time() - t:.0f}s", flush=True)
    with open(file, "rb") as h:
        return pickle.load(h)


@functools.lru_cache
def pronti():
    return _in_cache("capi", CAPO, lambda: impacchetta(_in_cache("tappe", CAPO, lambda: calcola(True), "vestizione")), "blender")


# --- aggancio --------------------------------------------------------------------------------------
SCOPERTA = v._scoperta


def indossa():
    """Cambia vestiti.py perche' cucia, calcoli e vesta questo capo al posto della felpa."""
    v._tab, v.MANICA_R, v._busto_seduto, v._verso_seduto, v._scoperta, v.pronti = _tab, MANICA_R, lambda capo, t: np.zeros_like(capo["V"]), _verso_seduto, scoperta, pronti
    v.RIGHE_ORLO, v.costruisci, v._risvolti, v._materiale_felpa = RIGHE_ORLO, costruisci, _risvolti, _materiale
    if CORTA:
        v.SPESSORE["felpa"], v.MARGINE["felpa"], v.SOPRA_PANT = .13, .34, .20
        v._peluria = lambda *a: None                      # il jersey non e' garzato


# --- blender --------------------------------------------------------------------------------------
COSTRUISCI, RISVOLTI, MATERIALE = v.costruisci, v._risvolti, v._materiale_felpa
CREMA = "#f4e8cf"


def dinosauro(punti=1024):
    """Un cucciolo di sauropode di profilo, che guarda verso la sinistra di chi lo vede: distanza dal bordo in cm (negativa = dentro) su
    una griglia di 2 x `mezza`. Contorno un po' tremolante, come fatto a mano; occhio, sorriso, macchie e dita lasciano vedere la stoffa."""
    t = np.linspace(-STAMPA["mezza"], STAMPA["mezza"], punti)
    x, y = (a.ravel() for a in np.meshgrid(t, t))
    P = np.stack([x + .07 * np.sin(1.9 * y + .6) + .04 * np.sin(4.3 * y + 2), y + .07 * np.sin(1.7 * x + 1.1) + .04 * np.sin(3.9 * x), 0 * x], 1)
    piatto = lambda *A: [(*a, 0) for a in A]
    ovale = lambda cx, cy, a, b: ellissoide(P, (cx, cy, 0), (a, b, 9))
    f = ovale(.75, -1.25, 2.95, 2.0)
    for a, b, r in (((-1.15, -2.0), (-1.35, -3.75), .80), ((2.35, -2.0), (2.55, -3.75), .80)):
        f = smin(f, tubo(P, piatto(a, b), [r + .1, r]), .7)
    f = smin(f, tubo(P, curva(piatto((-.9, -.5), (-2.0, .9), (-2.55, 2.3), (-3.0, 3.35)), 24), np.linspace(1.35, .85, 24)), 1.2)       # collo
    f = smin(f, tubo(P, curva(piatto((2.9, -1.3), (4.1, -1.35), (5.1, -.75), (5.55, .35)), 24), np.linspace(1.15, .16, 24)), 1.0)       # coda
    f = smin(f, smin(ovale(-3.55, 3.35, 1.45, 1.05), ovale(-4.35, 3.05, .95, .70), .7), .6)                                         # testa
    f = smax(f, -4.35 - y, .25)                          # piedi piatti
    # creste: triangoli tondi lungo il dorso, piu' piccoli verso la testa e verso la coda
    for cx, cy, gira, m in ((-1.95, 4.05, -48, .52), (-1.18, 2.62, -64, .66), (-.38, 1.22, -48, .78), (1.05, .98, -2, .86), (2.62, .42, -24, .76), (3.98, -.38, -20, .56)):
        a = np.radians(gira)
        u, w = (x - cx) * np.cos(a) + (y - cy) * np.sin(a), (y - cy) * np.cos(a) - (x - cx) * np.sin(a)
        c = smax(smax(.86 * u + .5 * w, -.86 * u + .5 * w, .25), -w, .25) - .52 * m
        f = np.minimum(f, smax(c, .17 - f, .08))
    buchi = [ovale(-3.85, 3.60, .27, .33), ovale(1.6, -.75, .50, .42), ovale(.35, -.35, .34, .30), ovale(2.35, -1.55, .30, .27),
             tubo(P, curva(piatto((-4.85, 2.78), (-4.35, 2.58), (-3.75, 2.80)), 12), np.full(12, .085))]
    for b in buchi:
        f = np.maximum(f, -b)
    return f.reshape(punti, punti).astype(np.float32)


def _materiale():
    """Il materiale della felpa, piu' la stampa sul petto e, sulla maglietta, gli orli cuciti a due aghi."""
    import bpy
    from natura import Nodi
    m = MATERIALE()
    N, b = Nodi(m.node_tree), m.node_tree.nodes["Principled BSDF"]
    tinta, normale = (b.inputs[k].links[0].from_socket for k in ("Base Color", "Normal"))
    if CORTA:
        b.inputs["Sheen Weight"].default_value, b.inputs["Roughness"].default_value = .08, .88
        d = N.m("SUBTRACT", 4.0, N.attr("orli"))
        u, w, _ = v._mappa_uv(N, "tela")
        punto = N.mappa(N.m("ABSOLUTE", N.m("SUBTRACT", N.m("FRACT", N.m("MULTIPLY", u, 1 / .5)), .5)), .42, .34)
        riga = N.m("MAXIMUM", *(N.mappa(N.m("ABSOLUTE", N.m("SUBTRACT", d, k)), .055, .02) for k in (1.12, 1.42)))
        filo = N.m("MULTIPLY", riga, punto)
        tinta = N.mix(N.m("MULTIPLY", riga, .35), tinta, "#4d6a55")
        tinta = N.mix(N.m("MULTIPLY", filo, .6), tinta, "#93a690")
        normale = N.rilievo(N.m("SUBTRACT", N.mappa(d, 1.55, 1.45), N.m("MULTIPLY", N.m("SUBTRACT", riga, filo), .6)), .8, .0007, normale)
    f = dinosauro()
    im = bpy.data.images.new("Dinosauro", *f.shape, float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.repeat(f[..., None], 4, 2).ravel())
    im.pack()
    x, z, davanti = N.xyz(N.attr("stampa", uscita="Vector"))
    q = N.vet(*(N.m("ADD", N.m("MULTIPLY", c, .5 / STAMPA["mezza"]), .5) for c in (x, z)), 0.0)
    dist = N.nodo("ShaderNodeTexImage", q, image=im, extension="EXTEND").outputs["Color"]
    P = N.attr("p_riposo", uscita="Vector")
    inchiostro = N.m("MULTIPLY", N.mappa(dist, .025, -.025), N.m("GREATER_THAN", davanti, .5))
    # serigrafia ad acqua: coprente ma non del tutto, un filo in rilievo
    velo = N.m("MULTIPLY", inchiostro, N.mappa(N.rum(P, 9.0, 4.0, .7), .25, .6, .84, .97))
    N.metti(b.inputs["Base Color"], N.mix(velo, tinta, CREMA))
    N.metti(b.inputs["Normal"], N.rilievo(inchiostro, .5, .0002, normale))
    return m


def _risvolti(ob):
    RISVOLTI(ob)
    if CORTA:                                             # l'orlo e' liscio anche da dentro
        me = ob["felpa_fondo"].data
        me.attributes["coste"].data.foreach_set("value", np.zeros(len(me.vertices), np.float32))


def _gomito(ob):
    """Il gomito finora era coperto: molto piegato, la pelle dell'incavo si chiudeva in un taglio e fuori sporgeva a punta. Li' si spiana."""
    c, p = ob["corpo"], corpo.pelle_pronta()
    w = (p["m"]["parte"] == 1) * campana(p["m"]["s"] - corpo.L_BRACCIO, 3.4)
    w = np.r_[w, w[ob["dati"]["gemelli"]]]
    g = c.vertex_groups.new(name="_gomito")
    for i in np.flatnonzero(w > .02):
        g.add([int(i)], float(w[i]), "REPLACE")
    m = c.modifiers.new("Gomito", "CORRECTIVE_SMOOTH")
    m.use_only_smooth, m.vertex_group, m.factor, m.iterations = True, "_gomito", .8, 70
    c.modifiers.move(c.modifiers.find("Gomito"), c.modifiers.find("Scheletro") + 1)


def _fianchi(ob):
    """La piega che scende dall'ascella ha la cresta affilata: di lato, col sole, diventava una riga chiara che pare uno strappo."""
    x, f = ob["felpa"], pronti()["felpa"]
    V = f["V"]
    w = (f["parte"] == 0) * gradino(np.abs(V[:, 0]), 5.5, 8.5) * gradino(V[:, 2], 46, 50) * (1 - gradino(V[:, 2], 66, 69))
    g = x.vertex_groups.new(name="_fianchi")
    for i in np.flatnonzero(w > .02):
        g.add([int(i)], float(w[i]), "REPLACE")
    m = x.modifiers.new("Fianchi", "SMOOTH")
    m.vertex_group, m.factor, m.iterations = g.name, .5, 90
    x.modifiers.move(x.modifiers.find("Fianchi"), x.modifiers.find("Scheletro") + 1)


def costruisci(ob, scarpe=True, peluria=True):
    COSTRUISCI(ob, scarpe, peluria)
    f, me = pronti()["felpa"], ob["felpa"].data
    v._attr(me, "stampa", f["stampa"])
    v._attr(me, "orli", f["orli"])
    if CORTA:
        _gomito(ob)
        _fianchi(ob)
    return ob


if __name__ == "__main__":
    import capi                                           # vestiti.py lo ha gia' caricato con questo nome
    capi.pronti()
