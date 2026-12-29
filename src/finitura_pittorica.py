"""Ridipinge una tavola a gouache e matita dalle passate di stile_pittorico.py. Solo CPU: numpy e OpenCV del .venv.

    .venv/Scripts/python.exe src/finitura_pittorica.py render/pittorico/4B.npz bozze/prove/pittorico/4B.jpg

Le pennellate non nascono dai pixel. Il punto a riposo di ogni superficie cade in una cella di una griglia 3D: ogni cella visibile e' una
pennellata, con forma, tono e ordine estratti dal numero della cella. Finche' la cella si vede, la pennellata resta la stessa e si
sposta con la superficie. I ricci sono disegnati uno per uno sulla linea di centro delle ciocche.
Misure in pixel dell'immagine finale larga 1600; `u` le porta alla risoluzione di lavoro.
"""
import os
import sys
import time

import cv2
import numpy as np

CARTA = np.array([.975, .955, .915], np.float32)
MATITA = np.array([.30, .17, .13], np.float32)
# Dal fondo al primo piano. misura: passo delle pennellate in pixel; lungo: rapporto lunghezza/larghezza; sfora: di quanto il colore
# esce dal bordo; scarto: quanto cambia il tono da una pennellata all'altra; copre: opacita'.
STRATI = {
    "cielo": dict(classi=("cielo",), misura=(70, 38), lungo=2.6, sfora=0, scarto=.016, copre=.45, verso="orizzonte", punta="piatto"),
    "lontano": dict(classi=("terreno", "erba", "foglie", "tronco", "fiori", "sabbia"), da=16, misura=(38, 20), lungo=1.8, sfora=5, scarto=.035, copre=.75, verso="macchia", punta="macchia"),
    "arredi": dict(classi=("arredi",), misura=(16, 8), lungo=2.6, sfora=1.5, scarto=.04, copre=.7, verso="asse", punta="piatto"),
    "terra": dict(classi=("terreno", "sabbia", "erba"), a=16, misura=(42, 20), lungo=2.6, sfora=4, scarto=.03, copre=.8, verso="orizzonte", punta="piatto"),
    "erba": dict(classi=("erba",), a=16, misura=(24, 13), lungo=5.0, sfora=5, scarto=.07, copre=.8, verso="erba", punta="filo", fondo=False),
    "tronco": dict(classi=("tronco",), a=16, misura=(20, 9), lungo=3.2, sfora=2, scarto=.05, copre=.75, verso="asse", punta="piatto"),
    "foglie": dict(classi=("foglie",), a=16, misura=(30, 15), lungo=1.5, sfora=4, scarto=.06, copre=.85, verso="macchia", punta="macchia"),
    "fiori": dict(classi=("fiori", "granelli"), a=16, misura=(9, 5), lungo=1.3, sfora=2, scarto=.03, copre=.95, verso="macchia", punta="macchia", fondo=False),
    "altalena": dict(classi=("legno", "metallo"), misura=(34, 15), lungo=5.0, sfora=1.5, scarto=.05, copre=.6, verso="asse", punta="piatto"),
    "corda": dict(classi=("corda",), misura=(9,), lungo=2.2, sfora=1, scarto=.10, copre=.6, verso="treccia", punta="piatto"),
    "scarpe": dict(classi=("scarpe",), figura=True, misura=(18,), lungo=2.2, sfora=.8, scarto=.03, copre=.4, verso="forma", punta="piatto"),
    "calze": dict(classi=("chiaro",), figura=True, misura=(18,), lungo=2.2, sfora=.8, scarto=.02, copre=.4, verso="forma", punta="piatto"),
    "vestiti": dict(classi=("felpa", "pantaloni"), figura=True, misura=(40, 20), lungo=2.8, sfora=1, scarto=.022, copre=.5, verso="forma", punta="piatto"),
    "pelle": dict(classi=("pelle", "unghie", "ciglia", "bocca", "occhio"), figura=True, misura=(34,), lungo=2.2, sfora=.6, scarto=.012, copre=.28, verso="forma", punta="piatto"),
}
# erba e margherite che stanno davanti a Leonardo si ripassano per ultime: dipinte prima, il bordo della figura le mangia
STRATI["erba davanti"], STRATI["fiori davanti"] = dict(STRATI["erba"], davanti=True), dict(STRATI["fiori"], davanti=True)
TRATTO = {"scarpe": np.array([.70, .72, .84], np.float32), "calze": np.array([.80, .77, .82], np.float32), "vestiti": np.array([.76, .79, .82], np.float32), "pelle": np.array([.90, .66, .62], np.float32)}
OMBRA = {"pelle": (.90, .75, .72), "unghie": (.90, .75, .72), "felpa": (.72, .77, .78), "pantaloni": (.72, .66, .72), "scarpe": (.66, .68, .80), "chiaro": (.82, .79, .84)}


# --- attrezzi ---------------------------------------------------------------
def gradino(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def codifica(x):
    x = np.clip(x, 0, 1)
    return np.where(x < .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055).astype(np.float32)


def vista(x, esposizione):
    """Dalla luce della scena al foglio: curva morbida, neri alzati come il pigmento asciutto."""
    d = codifica(1 - np.exp(-1.3 * 2 ** esposizione * np.maximum(x, 0)))
    g = d @ np.array([.3, .59, .11], np.float32)
    acceso = gradino(.30, .80, d.max(-1) - d.min(-1))    # i colori gia' accesi si smorzano: l'erba in controluce diventava fluorescente
    return np.clip(.07 + .92 * (g[..., None] + (1.12 - .32 * acceso)[..., None] * (d - g[..., None])), 0, 1)


def sfoca(x, s):
    return cv2.GaussianBlur(x, (0, 0), s) if s > .2 else x


def caso(k, n):
    """n-esimo numero fra 0 e 1 legato alla chiave k: sempre lo stesso per la stessa cella."""
    h = (k.astype(np.uint64) + np.uint64(n * 7919 + 1)) * np.uint64(0x9E3779B97F4A7C15)
    h = (h ^ (h >> np.uint64(29))) * np.uint64(0xBF58476D1CE4E5B9)
    return ((h ^ (h >> np.uint64(32))) & np.uint64(0xFFFFFF)).astype(np.float64) / 0xFFFFFF


_r, _trame = np.random.default_rng(3), {}


def trama(h, w, passo, seme=0):
    """Rumore morbido in [-1, 1]."""
    if (h, w, passo, seme) in _trame:
        return _trame[h, w, passo, seme]
    r = np.random.default_rng(seme)
    g = r.normal(0, 1, (int(h / passo) + 4, int(w / passo) + 4)).astype(np.float32)
    x = cv2.resize(g, (int(g.shape[1] * passo), int(g.shape[0] * passo)), interpolation=cv2.INTER_CUBIC)[:h, :w]
    _trame[h, w, passo, seme] = np.clip(x / 1.6, -1, 1)
    return _trame[h, w, passo, seme]


def _punte():
    """Impronte del pennello, 48x144: setole lungo x, estremita' irregolari."""
    H, W, fuori = 48, 144, {}
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v, s = (y + .5) / H * 2 - 1, (x + .5) / W * 2 - 1
    for nome in ("piatto", "macchia", "filo", "matita"):
        serie = []
        for _ in range(10):
            setole = sfoca(_r.normal(0, 1, (H, W)).astype(np.float32), .1)
            setole = cv2.GaussianBlur(setole, (0, 0), sigmaX=26, sigmaY=1.3)
            setole /= np.abs(setole).max()
            fine = cv2.GaussianBlur(_r.normal(0, 1, (H, 2)).astype(np.float32), (0, 0), sigmaX=.1, sigmaY=2.0)
            fine = fine / np.abs(fine).max() * .16
            if nome == "piatto":
                a = gradino(1.0, .86, np.abs(v)) * gradino(.99, .90, s + fine[:, 1:] + .1 * v * v) * gradino(.99, .92, -s + fine[:, :1] + .1 * v * v)
                a = a * (.80 + .35 * setole)
            elif nome == "macchia":
                f = _r.normal(0, 1, 5)
                th = np.arctan2(v, s)
                bordo = .82 + .06 * sum(c * np.cos((i + 2) * th + 7 * c) for i, c in enumerate(f))
                a = gradino(1.0, .84, np.hypot(v, s) / np.clip(bordo, .55, .98)) * (.88 + .25 * setole)
            elif nome == "filo":
                largo = np.clip(1 - np.abs(s) ** 1.6, 0, 1) * .9 * gradino(-1, -.3, -s + .4)
                a = gradino(1.0, .7, np.abs(v - .5 * (s * s - .4)) / np.maximum(largo * .55, .02))
            else:
                a = gradino(1.0, .4, np.abs(v) / np.clip(.7 * (1 - s ** 4), .05, 1)) * (.55 + .8 * setole)
            serie.append(np.clip(a, 0, 1).astype(np.float32))
        fuori[nome] = serie
    return fuori


PUNTE = _punte()


def stendi(tela, x, y, lungo, largo, ang, colore, copre, punta, quale):
    """Una pennellata per riga, nell'ordine dato."""
    H, W = PUNTE["piatto"][0].shape
    alto, ampio = tela.shape[:2]
    cs, sn = np.cos(ang), np.sin(ang)
    R = np.ceil(np.hypot(lungo, largo) / 2 + 1).astype(int)
    serie = PUNTE[punta]
    for i in range(len(x)):
        r = R[i]
        x0, y0 = int(x[i]) - r, int(y[i]) - r
        a0, b0, a1, b1 = max(x0, 0), max(y0, 0), min(x0 + 2 * r, ampio), min(y0 + 2 * r, alto)
        if a1 <= a0 or b1 <= b0:
            continue
        a, b = lungo[i] / W, largo[i] / H
        M = np.array([[a * cs[i], -b * sn[i], x[i] - a0 - a * cs[i] * W / 2 + b * sn[i] * H / 2],
                      [a * sn[i], b * cs[i], y[i] - b0 - a * sn[i] * W / 2 - b * cs[i] * H / 2]])
        k = cv2.warpAffine(serie[quale[i]], M, (a1 - a0, b1 - b0), flags=cv2.INTER_AREA if a < .5 else cv2.INTER_LINEAR)
        k = (k * copre[i])[..., None]
        z = tela[b0:b1, a0:a1]
        z += (colore[i] - z) * k


class Tavola:
    def __init__(self, file):
        d = np.load(file)
        self.nomi = [str(x) for x in d["classi"]]
        self.C, self.tinta = d["colore"].astype(np.float32), d["tinta"].astype(np.float32)
        self.posto, self.z, self.N, self.anc = d["posto"], d["z"], d["normale"].astype(np.float32), d["ancora"].astype(np.float32)
        self.tinta2 = d["tinta2"].astype(np.float32)
        cl = d["classe"].astype(np.float32)
        self.cl = np.where(cl[..., 1] > .5, np.round(cl[..., 0]), 0).astype(np.uint8)
        # la cute che traspare fra i capelli e i capelli isolati sulla fronte sarebbero schegge: decide la maggioranza attorno
        r, k = self.nomi.index("ricci"), 4 * (self.cl.shape[1] // 800) + 1
        piena = cv2.medianBlur((self.cl == r).astype(np.uint8), k) > 0
        cute = self.cl == self.nomi.index("pelle")
        self.cl[piena & cute] = r
        # e le macchioline isolate prendono il colore di cio' che le circonda: pelle fra i ricci, cielo fra le dita
        for da, a in (("pelle", "ricci"), ("cielo", "pelle")):
            da, a = self.nomi.index(da), self.nomi.index(a)
            _, pezzi, stat, _ = cv2.connectedComponentsWithStats((self.cl == da).astype(np.uint8))
            for i in np.flatnonzero(stat[:, 4] < 1500 * (self.cl.shape[1] / 3200) ** 2):
                x, y, w, h, area = stat[i]
                q = slice(max(y - 3, 0), y + h + 3), slice(max(x - 3, 0), x + w + 3)
                orlo = cv2.dilate((pezzi[q] == i).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                if (self.cl[q][orlo & (pezzi[q] != i)] == a).mean() > .6:
                    self.cl[q][pezzi[q] == i] = a
        # calzini, suola e lacci: campiture a parte, o il blu della tela ci sbava sopra
        self.nomi.append("chiaro")
        self.cl[(self.cl == self.nomi.index("scarpe")) & (self.tinta2.sum(-1) > 1.1)] = len(self.nomi) - 1
        self.occhi = d["occhi"]
        self.vista, self.W, self.ciocche = d["vista"], d["proietta"], d["ciocche"]
        self.espo = float(d["esposizione"]) if "esposizione" in d else .3
        self.h, self.w = self.z.shape
        self.u = self.w / 1600
        self.su = lambda x: cv2.resize(x, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        self.Nc = self.N @ self.vista[:3, :3].T.astype(np.float32)      # normale vista dalla camera: x a destra, y in alto
        self.f = float(np.linalg.norm(self.W[0, :3])) * self.w / 2      # pixel per metro a un metro di distanza
        # 1 su testa e collo, 0 su mani e gambe: conta la distanza dagli occhi, che non cambia con l'inquadratura
        centri = self.occhi.mean(1)
        d = np.linalg.norm(self.posto - centri.mean(0), axis=-1) / np.linalg.norm(centri[0] - centri[1])
        self.viso = (gradino(2.7, 2.5, d) * self.di("pelle")).astype(np.float32)

    def di(self, *nomi):
        return np.isin(self.cl, [self.nomi.index(n) for n in nomi])

    def proietta(self, P):
        q = P @ self.W[:, :3].T + self.W[:, 3]
        return (q[..., 0] / q[..., 3] + 1) * self.w / 2, (1 - q[..., 1] / q[..., 3]) * self.h / 2, q[..., 3]


# --- colore da stendere -----------------------------------------------------
def bersaglio(T, tarature):
    """Il colore da dare a ogni punto. Fondo: la luce del render. Figura: tinta piatta con ombra, mezzo tono e luce."""
    D = T.su(vista(T.C, T.espo))
    pesi = np.array([.3, .59, .11], np.float32)
    luce = (T.C @ pesi) / np.maximum(T.tinta @ pesi, .015)
    luce = T.su(np.log(np.maximum(luce, 1e-3)))
    figura = T.di(*OMBRA)
    if "tono" not in tarature and figura.any():          # il colore della luce si legge sulle tinte poco sature: le altre lo falserebbero
        a = T.su(T.tinta)
        a, c = a[figura], T.su(T.C)[figura]
        k = a.max(1) - a.min(1) < .25 * a.max(1) + .10
        t = np.median((c / np.maximum(a, .03))[k], 0) if k.sum() > 60 else np.ones(3)
        tarature["tono"] = t / t.max()
        tarature["grande"] = float(np.sqrt(np.median(T.f / np.maximum(T.z[figura], .3)) / T.u / 1100))
    viso = T.viso
    # dove una parte del viso passa dietro a un'altra (l'orecchio dietro la guancia) il tono scende: senza, si fondono
    z = np.where(viso > 0, T.z, 0)
    dietro = gradino(.006, .045, z - sfoca(z, 9 * T.u) / np.maximum(sfoca((viso > 0).astype(np.float32), 9 * T.u), .02)) * viso
    F, T.tono, T.rossore = D.copy(), np.ones((T.h, T.w), np.float32), np.zeros((T.h, T.w), np.float32)
    for nome in OMBRA:
        m = T.di(nome)
        if m.sum() < 60:
            continue
        if nome not in tarature:
            a, b = np.percentile(luce[m], (12, 88))
            c = (a + b) / 2
            k = max(b - a, .75) / 2
            tarature[nome] = c - k, c + k
        (a, b), tono = tarature[nome], tarature["tono"]
        t = (luce[m] - a) / (b - a) + .05 * onda(T.anc[m] * 40)
        base = codifica(T.tinta2[m])
        T.tono[m] = t
        if nome == "pelle":                              # le guance: dove la tinta e' piu' rossa della pelle attorno
            rosso = base[:, 0] - base[:, 1]
            medio = tarature.setdefault("rosso", float(np.median(rosso)))
            T.rossore[m] = gradino(.05, .16, rosso - medio) * (base[:, 0] > .6)
        base = np.clip(.05 + .97 * base * (.45 + .55 * tono ** .45), 0, 1)
        if nome == "pelle" and tarature["grande"] > .8:  # nei primi piani bocca, neo e lentiggini piu' decisi, come ripassati a matita
            g = T.tinta2 @ np.array([.3, .59, .11], np.float32) * T.di("pelle")
            attorno = sfoca(g, 7 * T.u) / np.maximum(sfoca(T.di("pelle").astype(np.float32), 7 * T.u), .05)
            base = base * (1 - 1.15 * gradino(.05, .45, 1 - (g / np.maximum(attorno, 1e-3))[m]))[:, None].clip(.42, 1)
        if nome in ("pelle", "unghie"):                  # incarnato piu' chiaro e rosato: sul foglio l'arancio della pelle vera e' troppo
            base = base + (np.array([.99, .84, .72], np.float32) - base) * .38 * (1 - T.rossore[m][:, None])
        ombra = base * np.array(OMBRA[nome], np.float32)
        lume = base + (np.array([1, .96, .86], np.float32) - base) * .30
        c = ombra + (base - ombra) * gradino(.22, .46, t)[:, None]
        if nome == "pelle":                              # il viso non ha tratteggio: ombra piu' sfumata, guance e pieghe a campitura
            v = viso[m][:, None]
            piano = ombra + (base - ombra) * gradino(.10, .60, t)[:, None]
            c = c + (piano * (1 - .4 * T.rossore[m][:, None] * (1 - TRATTO["pelle"])) - c) * v
            c = c * (1 - dietro[m][:, None] * (1 - np.array(OMBRA["pelle"], np.float32)) * .9)
        c = c + (lume - c) * gradino(.78, 1.0, t)[:, None]
        F[m] = c
    return D, F


def onda(P):
    """Rumore morbido ed economico di un punto nello spazio, in [-1, 1]."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    return (np.sin(x + 1.7 * np.sin(y * .9 + z)) + np.sin(1.3 * y + 1.9 * np.sin(z * .8 + x * .7)) + np.sin(.9 * z + 1.5 * np.sin(x * 1.1 - y))) / 3


def riempi(F, m, s):
    """Tinta sfumata solo dentro la maschera, estesa di poco fuori."""
    k, n = m.astype(np.float32), 4 if s > 6 else 1          # sfocature larghe a un quarto della misura: non si vede e costa sedici volte meno
    A = np.dstack([F * k[..., None], k])
    if n > 1:
        A = cv2.resize(A, None, fx=1 / n, fy=1 / n, interpolation=cv2.INTER_AREA)
    A = sfoca(A, s / n)
    A = A[..., :3] / np.maximum(A[..., 3:], 1e-4)
    return cv2.resize(A, (m.shape[1], m.shape[0])) if n > 1 else A


# --- pennellate -------------------------------------------------------------
def pennella(T, tela, m, F, p, nome, tarature, freno=None):
    """Copre la maschera di pennellate, dalle grandi alle piccole."""
    u, passo = T.u, 2
    yy, xx = np.nonzero(m[::passo, ::passo])
    if len(yy) < 20:
        return
    Y, X = yy * passo, xx * passo
    z = T.z[Y, X]
    fisso = nome.split()[0] in ("cielo", "lontano", "terra", "erba", "tronco", "foglie", "fiori", "arredi")
    if nome == "cielo":
        q = np.stack([X / T.w * 1600, Y / T.w * 1600 * 2.2, 0 * X], -1).astype(np.float64)
        scala = None
    else:
        q = (T.posto if fisso else T.anc)[Y, X].astype(np.float64)
        # pixel per metro: per gli oggetti uno solo, o avvicinandosi le celle cambierebbero misura a meta' della corsa
        if fisso:
            scala = T.f / np.maximum(z, .3)
        else:
            scala = tarature.setdefault("scala " + nome, float(np.median(T.f / np.maximum(z, .3))))
    ingrandita = tarature.setdefault("figura " + nome, float(np.clip(np.sqrt(np.median(T.f / np.maximum(z, .3)) / T.u / 1100), .35, 1.2))) if p.get("figura") else 1
    n2 = T.Nc[Y, X]
    if p["verso"] == "asse":                             # pali, tronchi, corde: il pennello corre lungo il pezzo, letto dai suoi bordi
        k = cv2.resize(m.astype(np.float32), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
        gx, gy = cv2.Sobel(k, cv2.CV_32F, 1, 0), cv2.Sobel(k, cv2.CV_32F, 0, 1)
        a, b, c_ = (sfoca(v, 9 * u) for v in (gx * gx, gy * gy, gx * gy))
        asse = (.5 * np.arctan2(2 * c_, a - b) + np.pi / 2)
    col = F[Y, X]
    tinta = T.cl[Y, X].astype(np.int64)                  # felpa e pantaloni mai nella stessa pennellata
    for giro, misura in enumerate(p["misura"]):
        px = misura * ingrandita * u
        if scala is None:
            c = np.full(len(q), px / u)
        else:
            c = px / scala
            c = 2 ** (np.round(np.log2(c) * 2) / 2)
        g = q / (c[:, None] if np.ndim(c) else c)
        g = g + .45 * np.sin(g[:, [1, 2, 0]] * 1.9 + 1.3 * giro)      # celle storte: niente griglia visibile
        i = np.floor(g).astype(np.int64)
        k = (i[:, 0] * 73856093) ^ (i[:, 1] * 19349663) ^ (i[:, 2] * 83492791)
        k = k ^ (tinta * 40503001) if p.get("figura") else k
        if np.ndim(c):
            k = k ^ (np.round(np.log2(c) * 2).astype(np.int64) * 2654435761)
        k, inv, quanti = np.unique(k, return_inverse=True, return_counts=True)
        media = lambda a: np.bincount(inv, a, len(k)) / quanti
        cx, cy = media(X.astype(float)), media(Y.astype(float))
        co = np.stack([media(col[:, j]) for j in range(3)], -1)
        nx, ny = media(n2[:, 0]), media(n2[:, 1])
        area = quanti * passo ** 2
        r = [caso(k, j) for j in range(6)]
        lato = np.full(len(k), px) if scala is None or not np.ndim(c) else np.minimum(np.sqrt(area) * 1.3, px * 1.4)
        largo = lato * (1.25 / np.sqrt(p["lungo"])) * (.8 + .5 * r[0]) * 1.15
        lungo = largo * p["lungo"] * (.8 + .4 * r[1])
        # una cella che appena spunta o sparisce fa una pennellata trasparente: niente scatti
        piena = np.clip(area / (.30 * px * px), 0, 1) if nome.split()[0] not in ("erba", "fiori") else np.clip(area / (.05 * px * px), 0, 1)
        verso = p["verso"]
        forma = np.arctan2(nx, ny)                       # lungo il contorno: perpendicolare alla normale, con la y dello schermo in giu'
        forza = np.clip(np.hypot(nx, ny) * 2.2, 0, 1)
        if verso == "orizzonte":
            ang = (r[2] - .5) * .5
        elif verso == "erba":
            ang = -np.pi / 2 + (r[2] - .42) * 1.0
        elif verso == "macchia":
            ang = r[2] * np.pi
        elif verso == "tratto":
            ang = -.95 + (r[2] - .5) * .22
        elif verso == "asse":
            iy, ix = (np.clip((v / 4).astype(int), 0, n - 1) for v, n in ((cy, asse.shape[0]), (cx, asse.shape[1])))
            ang = asse[iy, ix] + (r[2] - .5) * .16
        elif verso == "treccia":
            ang = np.full(len(k), -.75) + (r[2] - .5) * .3
        else:
            base = -1.0
            d = (forma - base + np.pi / 2) % np.pi - np.pi / 2
            ang = base + d * forza + (r[2] - .5) * .45
        tono = 1 + p["scarto"] * 2 * (r[3] - .5)[:, None] + p["scarto"] * .8 * (np.stack([r[4], .5 + 0 * r[4], 1 - r[4]], -1) - .5)
        co = np.clip(co * tono, 0, 1).astype(np.float32)
        copre = p["copre"] * piena * (.7 + .3 * r[5])
        if freno is not None:
            copre = copre * freno[np.clip(cy.astype(int), 0, T.h - 1), np.clip(cx.astype(int), 0, T.w - 1)]
        o = np.argsort(r[1] + (cy / T.h * 40 if verso == "erba" else 0), kind="stable")
        o = o[copre[o] > .02]
        stendi(tela, cx[o], cy[o], lungo[o], largo[o], ang[o], co[o], copre[o].astype(np.float32), p["punta"], (r[4][o] * 9.99).astype(int))


def sagoma(T, m, q, sfora, seme, segue):
    """La maschera nel rettangolo q, con il bordo dipinto a mano: un po' piu' larga e tremolante. segue: il tremolio si sposta con la figura."""
    u, k = T.u, sfoca(m[q].astype(np.float32), max(1.1, .5 * sfora) * T.u)
    y, x = (float(a.mean()) for a in np.nonzero(m[::4, ::4])) if segue else (T.h / 4, T.w / 4)
    M = np.array([[1, 0, x * 4 - T.w - q[1].start], [0, 1, y * 4 - T.h - q[0].start]])
    r = cv2.warpAffine(trama(T.h * 2, T.w * 2, 14 * u, seme) + .6 * trama(T.h * 2, T.w * 2, 5 * u, seme + 1), M, k.shape[::-1])
    soglia = .5 - .16 * min(sfora, 2.2) + .17 * r * min(sfora + .3, 1)
    return gradino(-.10, .10, k - np.maximum(soglia, .1))


# --- ricci ------------------------------------------------------------------
def ricci(T, tela, tarature):
    """Ogni ciocca e' un nastro: ombra da un lato, una pennellata di luce dall'altro, a pezzi dal piu' lontano al piu' vicino. Poche righe: incise sembravano trucioli."""
    m = T.di("ricci")
    if m.sum() < 60:
        return None
    u = T.u
    Q = T.ciocche[:len(T.ciocche) // 2]
    x, y, z = T.proietta(Q[..., :3])
    ng = Q.shape[1]
    t = np.linspace(0, 1, ng)
    r = Q[..., 3] * T.f / z * (.65 + .35 * gradino(0, .35, t)) * (1 - .90 * gradino(.55, 1.0, t)) * .95
    ix, iy = np.clip(x.astype(int), 0, T.w - 1), np.clip(y.astype(int), 0, T.h - 1)
    zm = T.z.copy()
    zm[~m] = 1e3
    vede = (z < zm[iy, ix] + Q[..., 3] * 1.5 + .006) & (T.cl[iy, ix] == T.nomi.index("ricci")) | (z < T.z[iy, ix])
    # luce sui ricci: piu' morbida della ciocca, cosi' il tono e' della massa e non del singolo capello
    L = sfoca(T.su(T.C @ np.array([.3, .59, .11], np.float32)) * m, 5 * u) / np.maximum(sfoca(m.astype(np.float32), 5 * u), .02)
    if "ricci" not in tarature:
        a, b = np.percentile(np.log(L[m] + 1e-4), (15, 92))
        col = np.median(T.su(T.C)[m], 0)
        tarature["ricci"] = a, max(b, a + .8), (col / col.max()) ** .25
    a, b, tono = tarature["ricci"]
    tn = (np.log(L[iy, ix] + 1e-4) - a) / (b - a)
    tn = cv2.blur(tn.astype(np.float32), (9, 1))
    scuro, medio, chiaro = (np.array(c) * (.6 + .4 * tono) for c in ((.215, .135, .125), (.36, .225, .18), (.62, .41, .29)))
    chiave = np.arange(len(Q))
    j1, j2 = caso(chiave, 1), caso(chiave, 2)
    grande = np.median(r[vede]) / u if vede.any() else 0
    # la massa: due toni piatti, su cui poi si disegnano i riccioli
    im, fatti = (np.clip(tela, 0, 1) * 255).astype(np.uint8), np.zeros((T.h, T.w), np.uint8)
    q = np.clip((np.log(np.maximum(sfoca(L, 12 * u), 1e-4)) - a) / (b - a), 0, 1)[..., None]
    massa = scuro * .80 + (medio - scuro) * .75 * gradino(.20, .85, q)
    dentro = sfoca(m.astype(np.float32), 3 * u) > .06
    im[dentro] = (massa[dentro] * 255).astype(np.uint8)
    dx, dy = np.gradient(x, axis=1), np.gradient(y, axis=1)
    l = np.maximum(np.hypot(dx, dy), 1e-3)
    nx, ny = -dy / l, dx / l
    su = np.where(cv2.blur(ny.astype(np.float32), (7, 1)) > 0, -1.0, 1.0)      # il lato del nastro che guarda in alto
    # dove la ciocca passa sotto un'altra il nastro si assottiglia: un segno di pennello, non un taglio
    v = cv2.blur(vede.astype(np.float32), (9, 1))
    r = r * gradino(.12, .85, v) * (1 - .35 * gradino(.10, 0, t))
    alto = gradino(.25, .95, np.abs(ny))
    passo = 2
    pezzi = [(z[c, s:s + passo + 2].mean(), c, s) for c in range(len(Q)) for s in range(0, ng - passo - 1, passo) if v[c, s + 1] > .12 and r[c, s + 1] > 1.1 * u]
    pezzi.sort(reverse=True)

    def nastro(c, s, da, a, colore):
        # il contorno finisce prima del ripieno: altrimenti a ogni giunta resterebbe un trattino scuro di traverso
        e = slice(s, s + passo + 2) if da < -1 else slice(max(s - 1, 0), s + passo + 3)
        A = np.stack([x[c, e] + nx[c, e] * r[c, e] * da, y[c, e] + ny[c, e] * r[c, e] * da], -1)
        B = np.stack([x[c, e] + nx[c, e] * r[c, e] * a, y[c, e] + ny[c, e] * r[c, e] * a], -1)
        P = [np.round(np.vstack([A, B[::-1]]) * 16).astype(np.int32)]
        cv2.fillPoly(im, P, tuple(float(v) * 255 for v in np.clip(colore, 0, 1)), cv2.LINE_AA, 4)
        if da <= -1:
            cv2.fillPoly(fatti, P, 255, cv2.LINE_AA, 4)
    for _, c, s in pezzi:
        q = float(tn[c, s:s + passo + 2].mean()) + .45 * (j1[c] - .5)
        base = scuro + (medio - scuro) * gradino(.05, .65, q)
        largo, k = max(r[c, s + 1], .6), su[c, s + 1]
        base = base * (.86 + .34 * j1[c])                      # anche nell'ombra un ricciolo si distingue dal vicino
        segno = j2[c] > .30                                    # due riccioli su tre si staccano dalla massa, gli altri sono macchie di tono
        base = base * (.90 if segno else .55) + massa[iy[c, s + 1], ix[c, s + 1]] * (.10 if segno else .45)
        if segno:                                              # contorno solo sul lato in ombra, e spezzato lungo la ciocca
            calca = gradino(-.75, .25, np.sin(s * .55 + 6.3 * j1[c]))
            orlo = 1 + (1.7 if grande > 8 else 1.0) * u / largo * calca
            nastro(c, s, -orlo if k > 0 else -1.02, orlo if k < 0 else 1.02, base * .56)
        nastro(c, s, -1 if segno else -.99, 1, base)           # le macchie non allargano la sagoma
        if grande > 3 and segno:
            nastro(c, s, -k * .30, -k * .97, base * .80)       # ombra sotto
            luce_ = alto[c, s + 1] * (.24 + .76 * gradino(.15, .85, q))      # luce solo dove il ricciolo guarda in alto, in una pennellata larga
            if luce_ > .12:
                nastro(c, s, k * (.42 - .34 * luce_), k * (.42 + .34 * luce_), base + (chiaro - base) * (.20 + .42 * luce_))
    # inchiostro bagnato: il disegno si scioglie un po' nella sua massa, come il fondale
    a_, k = im.astype(np.float32), fatti.astype(np.float32)[..., None] / 255
    largo = min(grande, 14) * .45 * u
    mosso = sfoca(a_ * k, largo) / np.maximum(sfoca(k[..., 0], largo), .02)[..., None]
    a_ += (sfoca(a_, .6 * u) * .84 + mosso * .16 - a_) * k * m[..., None]
    tela[:] = a_ / 255
    # la massa ha un bordo morbido; oltre il bordo escono solo i riccioli disegnati, mai davanti a cio' che li copre
    libero = sfoca((m | (T.z > np.median(z) + .12)).astype(np.float32), .8 * u)
    fronte = sfoca((m | (T.z > np.median(z) - .20) & T.di("pelle")).astype(np.float32), .8 * u)
    vicino = sfoca(m.astype(np.float32), 5 * u) > .10
    return np.maximum(gradino(.40, .60, sfoca(m.astype(np.float32), 3.2 * u)), fatti / 255 * np.maximum(libero, fronte) * vicino)


def occhi_piccoli(T, tela):
    """Nei campi larghi l'occhio sono pochi pixel e il riflesso lo sbianca: si ridisegna l'iride, scura, con un punto di luce."""
    dove = sfoca(T.di("occhio").astype(np.float32), .5 * T.u)
    for giro in T.occhi:                                 # contorno dell'iride nel mondo, (n, 3)
        x, y, _ = T.proietta(giro)
        alto = y.max() - y.min()
        if alto > 24 * T.u or alto < 1:
            continue
        forza = float(gradino(24, 16, alto / T.u))
        for k, colore in ((1.0, (.30, .17, .11)), (.55, (.10, .06, .06))):
            a = np.zeros((T.h, T.w), np.uint8)
            P = np.stack([x.mean() + (x - x.mean()) * k, y.mean() + (y - y.mean()) * k], -1)
            cv2.fillPoly(a, [np.round(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            tela += (np.array(colore, np.float32) - tela) * (a / 255 * dove * forza)[..., None].astype(np.float32)
        a = np.zeros((T.h, T.w), np.uint8)
        cv2.circle(a, (int(16 * (x.mean() - .12 * alto)), int(16 * (y.mean() - .22 * alto))), int(16 * max(.11 * alto, .8 * T.u)), 255, -1, cv2.LINE_AA, 4)
        tela += (1 - tela) * (a / 255 * dove * forza)[..., None].astype(np.float32)


# --- matita -----------------------------------------------------------------
def matita(T, tela, grana):
    """Contorni a matita colorata sulla sola figura e, piu' leggeri, su altalena e corde. La pressione cambia lungo il segno."""
    u = T.u
    pelle = T.di("pelle", "unghie", "ciglia", "bocca", "occhio")
    figura = pelle | T.di("felpa", "pantaloni", "scarpe", "chiaro")
    if not figura.any():
        return
    ricci_ = sfoca(T.di("ricci").astype(np.float32), 1.5 * u) > .45
    y, x = (float(a.mean()) for a in np.nonzero(figura[::4, ::4]))
    press = trama(T.h * 2, T.w * 2, 34 * u, 11) + .5 * trama(T.h * 2, T.w * 2, 11 * u, 12)
    press = np.clip(.62 + .55 * cv2.warpAffine(press, np.array([[1, 0, x * 4 - T.w], [0, 1, y * 4 - T.h]]), (T.w, T.h)), .08, 1.25)
    k = np.clip(np.median(T.f / np.maximum(T.z[figura], .3)) / u / 1100, .45, 1.15) ** .5

    def bordo(m, largo, forza):
        """Linea lungo il contorno della maschera, larga in media `largo` pixel."""
        q = sfoca(m.astype(np.float32), 1.3 * u)
        gx, gy = cv2.Sobel(q, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(q, cv2.CV_32F, 0, 1, scale=.125)
        d = np.abs(q - .5) / np.maximum(np.hypot(gx, gy), 1e-3)
        l = largo * k * u * press * .5
        return np.clip(l - d + .5 * u, 0, u) / u * forza * np.clip(press + .25, 0, 1) * (np.abs(q - .5) < .49)
    linee = np.zeros((T.h, T.w), np.float32)
    for nomi, largo, forza in ((("felpa",), 2.0, .8), (("pantaloni",), 1.9, .75), (("scarpe",), 1.6, .7), (("chiaro",), 1.6, .7), (("occhio",), 2.2, .85), (("bocca",), 1.5, .6)):
        linee = np.maximum(linee, bordo(T.di(*nomi), largo, forza))
    tutta = bordo(pelle, 1.9, .8)
    tutta[sfoca(ricci_.astype(np.float32), 2 * u) > .15] = 0         # verso i capelli il bordo lo fanno i ricci
    linee = np.maximum(linee, tutta)
    # pieghe dentro la stessa superficie: dita, orecchio, braccio davanti al busto
    z, N, viso = np.where(figura, T.z, 0), T.N, T.viso
    salto, stoffa = np.zeros_like(linee), np.where(pelle, .010, .035)      # sulla stoffa solo i salti veri: una piega lieve faceva una riga isolata
    for asse in (0, 1):
        z2, n2, f2 = np.roll(z, -1, asse), np.roll(N, -1, asse), np.roll(figura, -1, asse)
        salto = np.maximum(salto, (figura & f2 & ((np.abs(z2 - z) > stoffa) | pelle & ((N * n2).sum(-1) < .72))).astype(np.float32))
        salto = np.maximum(salto, 2.2 * ((np.abs(z2 - z) > .05) & (viso > 0) & (np.roll(viso, -1, asse) > 0)))      # l'orecchio dietro la guancia: segno pieno
    salto[T.di("occhio", "bocca", "ciglia")] = 0
    pieghe = sfoca(salto.astype(np.float32), .75 * u)
    linee = np.maximum(linee, gradino(.16, .42, pieghe) * .7 * np.clip(press, 0, 1))
    for nomi, forza in ((("legno", "metallo"), .34), (("corda",), .42)):
        fuori = bordo(T.di(*nomi), 1.6, forza)
        linee = np.maximum(linee, fuori * (1 - figura))
    a = np.clip(linee * (1 + .55 * grana), 0, 1)[..., None]
    sotto = sfoca(tela, 3 * u)
    tinta = sotto * .30 + MATITA * .62                   # matita colorata: lo stesso colore che ha sotto, piu' scuro
    tela += (tinta - tela) * a


def carta(h, w, u, seme=5):
    """Grana della carta da acquerello, media 0."""
    r = np.random.default_rng(seme)
    g = sum(sfoca(r.normal(0, 1, (h, w)).astype(np.float32), s * u) * s * u * k for s, k in ((.7, .7), (1.5, 1.0), (3.2, .8)))
    return np.clip(g / g.std() / 2.5, -1, 1)


# --- tavola -----------------------------------------------------------------
def dipingi(T, tarature):
    u, h, w = T.u, T.h, T.w
    D, F = bersaglio(T, tarature)
    grana = carta(h, w, u)
    tela = np.empty((h, w, 3), np.float32)
    tela[:] = CARTA
    for n, (nome, p) in enumerate(STRATI.items()):
        m = T.di(*p["classi"])
        if "da" in p:
            m &= T.z >= p["da"]
        if "a" in p:
            m &= T.z < p["a"]
        if "davanti" in p:
            figura = T.di("pelle", "felpa", "pantaloni", "scarpe", "chiaro")
            if not figura.any():
                continue
            m &= (T.z < np.median(T.z[figura]) - .05) & (sfoca(figura.astype(np.float32), 8 * u) > .02)
        if m.sum() < 60:
            continue
        # tutto cio' che riguarda lo strato si calcola solo nel rettangolo che lo contiene
        ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        o = int(20 * u)
        q = slice(max(ys[0] - o, 0), ys[-1] + o), slice(max(xs[0] - o, 0), xs[-1] + o)
        S = F if p.get("figura") else D
        if nome in ("altalena", "arredi", "corda"):      # il legno al sole caldo diventa giallo acceso: qui si smorza
            g = (D @ np.array([.3, .59, .11], np.float32))[..., None]
            S = D + (g * np.array([1.10, .99, .84], np.float32) - D) * .24 * (1 - T.di("metallo"))[..., None]
        if nome == "cielo":
            foglio = riempi(D, m, 9 * u)
            pennella(T, foglio, m, foglio, p, nome, tarature)
            # velatura: il pigmento si raccoglie e lascia intravedere la carta
            vel = np.clip(.80 + .16 * trama(h, w, 170 * u, 31) + .07 * trama(h, w, 45 * u, 32) + .05 * grana, 0, 1)[..., None]
            tela = CARTA + (foglio - CARTA) * vel
            continue
        elif p.get("fondo", True):
            fondo = {"pelle": 1.0, "vestiti": 1.5}.get(nome, 6)
            foglio = tela.copy()
            fuori = sfoca(m[q].astype(np.float32), fondo * u) < 1e-3
            foglio[q] = np.where(fuori[..., None], tela[q], riempi(S[q], m[q], fondo * u))
            freno = None
            if nome == "pelle":
                vivo = T.di("occhio", "bocca", "ciglia")
                lontano = cv2.distanceTransform((~vivo).astype(np.uint8), cv2.DIST_L2, 3) if vivo.any() else np.full((h, w), 1e3, np.float32)
                freno = gradino(4 * u, 26 * u, lontano)
            pennella(T, foglio, m & ~vivo if nome == "pelle" else m, S, p, nome, tarature, freno)
            a = sagoma(T, m, q, p["sfora"], 40 + 3 * n, p.get("figura") or nome == "corda")
        else:
            pennella(T, tela, m, S, p, nome, tarature)
            continue
        tela[q] += (foglio[q] - tela[q]) * a[..., None]
        if p.get("figura"):                              # tratteggio a matita nell'ombra, e sulle guance
            zona = gradino(.42, .18, T.tono) * (1 - T.viso) * (m & ~vivo if nome == "pelle" else m)
            if nome == "pelle":
                zona = np.maximum(zona * .7, T.rossore * (1 - T.viso))
                zona = zona * gradino(6 * u, 40 * u, lontano)
            segni = tela.copy()
            pennella(T, segni, zona > .05, S * TRATTO[nome], dict(p, misura=(13,), lungo=11.0, copre=.36, punta="matita", verso="tratto"), nome + " tratto", tarature, zona)
            tela[q] += (segni[q] - tela[q]) * (sfoca(m[q].astype(np.float32), .8 * u) * (1 - T.viso[q]))[..., None]
        if nome == "vestiti":
            chioma = tela.copy()
            r = ricci(T, chioma, tarature)
            if r is not None:
                tela += (chioma - tela) * r[..., None]
    # occhi, bocca e ciglia restano puliti: tinta del render, senza pennellate
    bianco = D + (np.array([.97, .94, .90], np.float32) - D) * (gradino(.30, .10, D.max(-1) - D.min(-1)) * gradino(.35, .6, D.min(-1)) * .65)[..., None]
    for nomi, S in ((("ciglia",), F), (("bocca", "occhio"), bianco)):
        a = sfoca(T.di(*nomi).astype(np.float32), .6 * u)[..., None]
        tela += (S - tela) * a
    occhi_piccoli(T, tela)
    matita(T, tela, grana)
    g = tela @ np.array([.3, .59, .11], np.float32)
    tela *= 1 + grana[..., None] * (.022 + .035 * (1 - g[..., None]))
    return np.clip(tela, 0, 1)


def una(file, uscita, tarature):
    t = time.time()
    T = Tavola(file)
    im = dipingi(T, tarature)
    im = cv2.resize(im, (T.w // 2, T.h // 2), interpolation=cv2.INTER_AREA)
    os.makedirs(os.path.dirname(uscita) or ".", exist_ok=True)
    _, dati = cv2.imencode(os.path.splitext(uscita)[1], (im[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92] if uscita.endswith("jpg") else [])
    dati.tofile(uscita)
    print(f"FINITURA {os.path.basename(uscita)} {time.time() - t:.1f}s", flush=True)
    return tarature


def main(coppie):
    """Piu' coppie = una ripresa: soglie dei toni e misura delle celle si decidono sul primo fotogramma e valgono per tutti."""
    coppie = list(zip(coppie[::2], coppie[1::2]))
    tarature = una(*coppie[0], {})
    if coppie[1:]:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(3) as p:
            list(p.map(una, *zip(*coppie[1:]), [tarature] * (len(coppie) - 1)))


if __name__ == "__main__":
    main(sys.argv[1:])
