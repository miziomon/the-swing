"""Leonardo, costruito da codice. Questa tappa: testa in argilla, occhi, palpebre, sopracciglia.

Si modella in centimetri con l'origine fra gli occhi (x = sua sinistra, y = verso la nuca, z = alto);
il passaggio a metri e alla quota vera avviene solo alla fine.

La pelle e' una mesh unica, con gli stessi vertici per qualunque valore di PAR (cambiano solo
ritoccando `_testa_nuda`, FORI o M: corpo, ricci ed espressioni contano su numero e ordine): una sfera a quad con sei fori (occhi, bocca, orecchie,
collo) riempiti da toppe ad anelli concentrici. Gli anelli di occhi e bocca sono funzioni di
`chiusura` e `apertura`: le shape key si ottengono ricalcolando la toppa, non deformandola.
"""
import hashlib
import inspect
import os
import pickle
import sys

import numpy as np

import geo
from geo import *

if "bpy" in sys.modules:
    import bl            # manca solo quando si prepara la cache fuori da Blender

QUOTA_OCCHI = 0.915   # metri: mento a 0,815, sommita' dei ricci a 1,10
PERNO_COLLO = (0.0, 0.45, -10.0)   # cm, stesso riferimento della testa

PAR = dict(
    # occhi (gradi per tutto cio' che sta sulla sfera dell'occhio)
    occhio=(4.10, -5.45, 0.05), raggio=2.65, divergenza=16.5, convergenza=-0.9,
    iride=29.2, pupilla=0.44, bombatura=0.03,
    # palpebre: mezza larghezza, sopra, sotto; quote degli angoli e della linea a occhio chiuso
    apertura_sx=(48.8, 27.9, 51.8), apertura_dx=(48.8, 26.4, 51.8), angoli=-3.7, chiusa=-21.6,
    spalanca=(18.5, 4.5),      # quanto salgono e scendono in piu' per lo stupore
    spessore=(0.10, 0.08), aria=0.018,      # palpebra di sopra e di sotto
    arretra=0.48,      # cm: a palpebra chiusa il bulbo, nascosto, rientra e la cupola si appiattisce
    # bocca
    bocca_z=-6.03, bocca_l=2.35, sorriso=0.30, storta=0.07,
    mento=0.40,      # quanto arretra sotto le labbra
    # orecchie: angolo di sporgenza dalla testa
    orecchio=(9.0, 1.7, -2.7), sporge_sx=56.0, sporge_dx=49.0, orecchio_scala=(1.13, 1.1, 1.1),
    # sopracciglia: quota
    ciglio_sx=3.70, ciglio_dx=3.50,
)
VARIANTE = os.environ.get("LEONARDO", "")      # "cinque" = il Leonardo piu' piccolo di cinque_anni.py; vuoto = questo
if VARIANTE:
    import cinque_anni
    PAR.update(cinque_anni.PAR)
CHIUSURE = (20, 45, 66, 84, 100)     # piu' fitte verso la fine, dove la palpebra corre di piu'
POSE = (("spalanca", -1.0), ("spalanca_meta", -0.5), *((str(k), k / 100) for k in CHIUSURE))      # shape key di ogni palpebra
# posizione di occhi e bocca con cui si scelgono i vertici dei fori: non segue PAR, altrimenti cambierebbe la topologia
FORI = dict(occhio=(4.10, -5.45, 0.14), orecchio=(9.0, 1.7, -2.7), bocca_z=-6.03, sorriso=0.42, storta=0.07)
PIENO = 0.85           # a occhio chiuso la pelle rientra verso la palpebra solo in questa misura: niente «palline»
RAGGIO_ORBITA = 11.0   # cm dall'occhio entro cui vale lo spostamento della pelle: oltre e' gia' nullo
M = 84                 # suddivisioni per lato della sfera a quad


NARICE = [(0.91, -10.66, -3.95), (0.88, -10.50, -3.40)]      # asse dell'incavo sinistro, da sotto in su
NARICE_R = [0.26, 0.22]


def _versore(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _specchio(P):
    """|x| smussato: con il valore assoluto le coppie simmetriche lascerebbero una cresta sulla mezzeria."""
    X = P.copy()
    X[:, 0] = np.sqrt(X[:, 0] ** 2 + 0.12)
    return X


class Testa:
    def __init__(self, **par):
        self.p = {**PAR, **par}
        self.chiusura = {1: 0.0, -1: 0.0}
        self.apertura = 0.0
        self.narici = True
        self.arretra = {1: 0.0, -1: 0.0}
        self.palpebra = {1: (0.0, 0.0, 0.0), -1: (0.0, 0.0, 0.0)}      # gradi in su: sopra verso il naso, sopra verso la tempia, sotto
        self._occhi()
        self._orbite()
        self._orecchie()
        self._mesh()

    # --- occhio: coordinate angolari ---------------------------------------------------------------
    def _occhi(self):
        p = self.p
        self.E, self.asse, self.sguardo = {}, {}, {}
        for s in (1, -1):
            self.E[s] = np.array(p["occhio"]) * [s, 1, 1]
            a = np.radians(p["divergenza"])
            fuori = np.array([s * np.cos(a), np.sin(a), 0])
            self.asse[s] = np.stack([fuori, [0, 0, 1], [s * np.sin(a), -np.cos(a), 0]])
            c = np.radians(p["convergenza"])
            self.sguardo[s] = np.array([-s * np.sin(c), -np.cos(c), 0])

    def _ang(self, P, s, centro=None):
        """Punti -> (azimut verso la tempia, elevazione) in gradi attorno all'asse dell'occhio."""
        q = (P - (self.E[s] if centro is None else centro)) @ self.asse[s].T
        r = np.linalg.norm(q, axis=1)
        rho = np.degrees(np.arccos(np.clip(q[:, 2] / np.maximum(r, 1e-9), -1, 1)))
        h = np.maximum(np.hypot(q[:, 0], q[:, 1]), 1e-9)
        return np.stack([q[:, 0] / h * rho, q[:, 1] / h * rho], 1)

    def _dir(self, a, s):
        rho = np.maximum(np.linalg.norm(a, axis=1), 1e-9)
        k = np.radians(rho)
        l = np.stack([a[:, 0] / rho * np.sin(k), a[:, 1] / rho * np.sin(k), np.cos(k)], 1)
        return l @ self.asse[s]

    def _r_occhio(self, D, s):
        """Raggio di bulbo e cornea nella direzione D: la palpebra lo segue anche sopra la cornea."""
        p = self.p
        ang = np.degrees(np.arccos(np.clip(D @ self.sguardo[s], -1, 1)))
        h = self.arretra[s]
        if h:      # stessa sfera spostata di h dentro la testa, vista dal centro di prima
            q = -h * (D @ self.asse[s][2])
            return q + np.sqrt((p["raggio"] + self._cornea(ang)) ** 2 - h * h + q * q)
        return p["raggio"] + self._cornea(ang)

    def _arretra(self, c):
        """Rientro del bulbo per una chiusura: comincia quando la fessura e' ormai sottile."""
        return self.p["arretra"] * np.interp(c, [0.66, 0.84, 1], [0, 0.35, 1])

    def _cornea(self, gradi):
        """Sporgenza della cornea sul bulbo: calotta che si spegne poco oltre il bordo dell'iride."""
        x = np.clip(gradi / (1.2 * self.p["iride"]), 0, 1)
        return self.p["bombatura"] * (1 - x * x) ** 2

    def _rima(self, s, th, c):
        """Contorno dell'apertura (punta della palpebra); th=0 angolo esterno, pi angolo interno. c < 0 spalanca."""
        p = self.p
        L, su, giu = p["apertura_sx" if s > 0 else "apertura_dx"]
        su, giu = su + p["spalanca"][0] * max(-c, 0), giu + p["spalanca"][1] * max(-c, 0)
        c, a = max(c, 0), p["angoli"]
        cos, sin = np.cos(th), np.abs(np.sin(th))
        # colmo spostato verso il naso sopra e verso la tempia sotto: evita l'occhio a mandorla simmetrica
        sopra = a + (su - a) * sin ** 0.95 * (1 - 0.08 * cos)
        sotto = a - (giu + a) * sin ** 0.95 * (1 + 0.07 * cos)
        dentro, fuori, basso = self.palpebra[s]
        sopra = sopra + (dentro * (1 - cos) + fuori * (1 + cos)) / 2 * sin
        sotto = sotto + basso * sin
        # le palpebre si chiudono in basso, quasi tutto il lavoro e' di quella sopra
        incontro = a + (p["chiusa"] - a) * sin ** 0.92 * (1 + 0.07 * cos)
        # a meta' corsa il bordo resta arcuato e pende verso la tempia: dritto darebbe un'aria annoiata
        arco = 4 * c * (1 - c) * sin * (6.5 - 9.0 * cos)
        y = np.where(np.sin(th) >= 0, sopra + (incontro - sopra) * c + arco, sotto + (incontro - sotto) * c)
        return np.stack([L * cos, y], 1)

    @staticmethod
    def _contorno_occhio(th):
        """Raggio angolare della toppa: stretto verso il naso, dove le due toppe non devono toccarsi."""
        sin = np.sin(th)
        return 59.5 + 6 * np.cos(th) + 7.5 * sin + 5.0 * np.minimum(sin, 0) ** 2

    def _orbite(self):
        """Quanto la pelle deve rientrare (o sporgere), lungo i raggi dall'occhio, per posarsi sulle palpebre.

        E' tabulato in coordinate angolari: cosi' la superficie resta esatta e la SDF ben fatta anche dove
        fra il volto e l'occhio incassato c'e' piu' di un centimetro."""
        self.passo = 1.0
        g = np.arange(-90, 90.1, self.passo)
        a = np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)
        a *= np.minimum(1, 100 / np.maximum(np.linalg.norm(a, axis=1), 1e-9))[:, None]
        self.rientro = {}

        def dislivello(a, s):
            D = self._dir(a, s)
            return lancia(self._volto, self.E[s], D, self.p["raggio"]) - self._r_occhio(D, s) - self.p["aria"] - self._spessore(a)

        # spalancando (1) anche l'orbita si allarga verso l'alto; a occhio chiuso (-1) la pelle attorno torna piena
        for s, stato in ((1, 0), (1, 1), (1, -1), (-1, 0), (-1, 1), (-1, -1)):
            L, su, giu = self.p["apertura_sx" if s > 0 else "apertura_dx"]
            su += (stato > 0) * self.p["spalanca"][0]
            self.arretra[s] = self._arretra(1.0) if stato < 0 else 0.0
            # attorno all'apertura la pelle sta sul guscio e poi risale: verso il naso finisce alla mezzeria
            rho = np.maximum(np.hypot(a[:, 0], a[:, 1]), 1e-6)
            orlo = rho / np.maximum(np.hypot(a[:, 0] / L, a[:, 1] / np.where(a[:, 1] > 0, su, giu)), 1e-6)
            tempia = gradino(a[:, 0], -35.0, 20.0)      # verso la tempia c'e' spazio, verso naso e bocca no
            largo = 13 + 14 * tempia + 14 * gradino(a[:, 1], -10.0, 40.0) + 10 * tempia * gradino(-a[:, 1], 5.0, 40.0)
            w = 1 - gradino((rho - orlo) / largo, 0.0, 1.0)
            # il dislivello non supera di molto quello sull'orlo: lungo i raggi obliqui crescerebbe fino a scavare la guancia
            sull_orlo = np.minimum(1, orlo / rho)[:, None] * a
            d = (smin(dislivello(a, s), dislivello(sull_orlo, s) + 0.35, 0.7) * w).reshape(len(g), len(g)) * (PIENO if stato < 0 else 1)
            if stato:      # al bordo della toppa deve gia' coincidere con quella a riposo
                bordo = self._contorno_occhio(np.arctan2(a[:, 1], a[:, 0]))
                d0 = self.rientro[s, 0]
                d = d0 + (d - d0) * (1 - gradino(rho, bordo - (10 if stato < 0 else 16), bordo - (0 if stato < 0 else 3))).reshape(d.shape)
            self.rientro[s, stato] = d
            self.arretra[s] = 0.0

    def _spessore(self, a):
        su, giu = self.p["spessore"]
        return giu + (su - giu) * gradino(a[:, 1], -30.0, 10.0)

    def _volto(self, P, rientra=False):
        """Testa e gusci degli occhi uniti; con `rientra` la pelle e' adagiata sulle palpebre."""
        raggi = {}
        for s in (1, -1):
            m = np.flatnonzero(np.linalg.norm(P - self.E[s], axis=1) < RAGGIO_ORBITA)
            v = P[m] - self.E[s]
            r = np.linalg.norm(v, axis=1)
            raggi[s] = m, r, v / np.maximum(r, 1e-9)[:, None]
        P = P.copy()
        # sotto le labbra il mento arretra: solo in y e solo vicino alla mezzeria, la sagoma di fronte non cambia
        P[:, 1] -= self.p["mento"] * gradino(-P[:, 2], 6.7, 8.9) * campana(P[:, 0], 3.6) * gradino(-P[:, 1], 1.5, 7.5)
        if rientra:
            for s, (m, r, D) in raggi.items():
                c, a = self.chiusura[s], (self._ang(P[m], s) + 90) / self.passo
                k = -c if c < 0 else gradino(c, 0.3, 1.0)
                d = bicubica(self.rientro[s, 0] * (1 - k) + self.rientro[s, 1 if c < 0 else -1] * k, a)
                raggi[s] = m, r + d, D
                P[m] += D * d[:, None]
        f = self._testa_nuda(P)
        for s, (m, r, D) in raggi.items():
            f[m] = smin(f[m], r - self._r_occhio(D, s) - self.p["aria"] - self._spessore(self._ang(P[m], s)), 1.7)
        return f

    # --- orecchio: riferimento locale --------------------------------------------------------------
    def _orecchie(self):
        self.O = {}
        for s in (1, -1):
            d = np.radians(self.p["sporge_sx" if s > 0 else "sporge_dx"])
            u = np.array([np.sin(d), np.cos(d), 0.0])
            n = np.array([np.cos(d), -np.sin(d), 0.0])
            v = _versore([0.10, 0.16, 1.0])                      # punta un po' in fuori e all'indietro
            v = _versore(v - (v @ n) * n * 0.4)
            u = _versore(u - (u @ v) * v)
            n = np.cross(u, v)
            B = np.stack([u, v, n]) * [s, 1, 1]
            self.O[s] = (np.array(self.p["orecchio"]) * [s, 1, 1], B)

        def cuna(uv):   # il padiglione e' una coppa: il bordo sta piu' in fuori del centro
            return 0.06 * ((uv[:, 0] - 2.0) ** 2 + 0.9 * uv[:, 1] ** 2)
        self.cuna = cuna

        def linea(pt, n, quota):
            c = curva(pt, n)
            return np.c_[c[:, 0], c[:, 1], cuna(c) + np.interp(np.linspace(0, 1, n), *quota)]
        self.elice = linea([(1.15, 0.00), (0.65, 0.45), (0.45, 1.20), (0.95, 2.00), (2.00, 2.35), (3.20, 2.05),
                            (4.10, 1.15), (4.35, 0.00), (4.00, -1.15), (3.10, -2.05), (2.00, -2.55)], 64,
                           ([0, .12, .3, 1], [-0.45, 0.10, 0.22, 0.10]))
        self.elice_r = np.interp(np.linspace(0, 1, 64), [0, .15, .4, .7, 1], [.16, .30, .37, .33, .38])
        self.antelice = linea([(2.10, 1.05), (2.85, 0.65), (3.10, -0.10), (2.90, -0.90), (2.30, -1.55)], 20,
                              ([0, .3, 1], [-0.14, -0.04, 0.02]))
        self.antelice_r = np.interp(np.linspace(0, 1, 20), [0, .4, 1], [.16, .27, .27])

    def _sdf_orecchio(self, P, s):
        C, B = self.O[s]
        k = np.array(self.p["orecchio_scala"])
        q = (P - C) @ B.T / k            # k: una scala per asse, piu' lungo che alto
        lobo = ellissoide(q, (1.10, -2.35, 0.25), (1.25, 0.85, 0.45))
        n0 = self.cuna(q) - 0.50 * campana(np.hypot((q[:, 0] - 1.75) / 1.2, (q[:, 1] + 0.25) / 1.25), 0.95)
        # dietro il padiglione s'ispessisce verso la testa: e' il dorso della conca, e fa da attaccatura
        dorso = self.cuna(q) - 0.20 - 1.5 * (1 - gradino(q[:, 0], 0.0, 3.6)) * campana(q[:, 1] + 0.2, 2.2)
        piatto = smax(smax(q[:, 2] - n0 - 0.17, dorso - q[:, 2], 0.3),
                      ellissoide(q * [1, 1, 0], (2.05, -0.10, 0), (2.25, 2.45, 1)), 0.9)
        f = smin(piatto, tubo(q, self.elice, self.elice_r), 0.42)
        f = smin(f, tubo(q, self.antelice, self.antelice_r), 0.40)
        f = smin(f, lobo, 0.7)
        # trago e attacco del lobo in un pezzo solo, disteso sulla guancia
        trago = ellissoide(q, (0.10, -1.15, 0.15), (0.60, 1.25, 0.35))
        return smin(f, trago, 0.8) * k[1]

    # --- volto -------------------------------------------------------------------------------------
    def _bocca_z(self, x):
        p = self.p
        t = x / p["bocca_l"]
        return p["bocca_z"] + p["sorriso"] * np.abs(t) ** 2.2 + p["storta"] * t

    def _labbra(self, P):
        """Spostamento lungo la normale (positivo = scava) attorno alla linea della bocca."""
        x, z = P[:, 0], P[:, 2]
        L = self.p["bocca_l"]
        t = np.clip(np.abs(x) / L, 0, 1)
        apre = self.apertura * np.sqrt(1 - t ** 2)
        d = z - self._bocca_z(x)
        su, giu = d - 0.4 * apre, d + 0.6 * apre
        dentro = 1 - gradino(np.abs(x), 0.55 * L, 1.10 * L)
        f = -0.08 * campana(su - 0.32, 0.25) * dentro - 0.08 * campana(giu + 0.42, 0.42) * dentro
        solco = np.where(su > 0, su, np.where(giu < 0, giu, 0))
        f += 0.14 * campana(solco, 0.085) * (1 - gradino(np.abs(x), 0.75 * L, 1.12 * L))
        f += 0.04 * campana(d + 1.35, 0.55) * campana(x, 1.7)                      # solco sopra il mento
        f += 0.035 * campana(x, 0.30) * campana(d - 1.05, 0.55)                     # filtro
        r = np.hypot(np.abs(x) - 1.05 * L, (d - 0.03) * 0.8)
        f += 0.10 * campana(r, 0.30)                                               # fossetta agli angoli
        return f

    def _testa_nuda(self, P):
        # il volto e' avvolto, non piatto: allontanandosi dalla mezzeria la pelle arretra (solo in y, cosi' la
        # sagoma di fronte non cambia), dalla bocca alle sopracciglia. Sui fianchi, dove la pelle gira verso
        # l'orecchio, lo spostamento si spegne e guance e tempie restano piene.
        P, X = P.copy(), _specchio(P)
        b = np.sqrt(1 + (P[:, 0] / 2.6) ** 2) - 1
        b *= (0.45 + 0.55 * gradino(P[:, 2], -6.5, 0.0)) * gradino(P[:, 2], -11.0, -5.0) * (1 - gradino(P[:, 2], 1.0, 9.0))
        b += 0.40 * campana(P[:, 0], 3.2) * campana(P[:, 2] - 0.2, 2.8)          # radice del naso bassa e larga
        # conca larga attorno a ogni occhio: senza, la pelle dovrebbe scendere alla palpebra in poco spazio
        b += 0.65 * campana(np.hypot(X[:, 0] - 3.9, P[:, 2] + 1.5), 3.0)
        # gli angoli della bocca girano indietro, le guance ai lati tornano piene
        b += 0.80 * (1 - campana(P[:, 0], 2.2)) * campana(P[:, 0], 4.2) * campana(P[:, 2] + 6.2, 2.4)
        P[:, 1] -= b * gradino(-P[:, 1], 2.8, 9.2)
        X = _specchio(P)
        f = ellissoide(P, (0, 1.0, 4.5), (9.9, 10.1, 9.5))                      # cranio
        f = smin(f, ellissoide(P, (0, 3.6, 1.8), (8.4, 7.6, 6.8)), 3.0)          # nuca
        f = smin(f, ellissoide(P, (0, -1.9, -1.9), (9.0, 7.8, 7.4)), 4.0)        # viso
        f = smin(f, ellissoide(X, (3.4, -3.85, -5.05), (4.85, 4.95, 4.30)), 3.0)      # guance e mandibola
        f = smin(f, ellissoide(X, (4.2, -5.7, -4.3), (3.1, 2.6, 2.4)), 4.0)      # pomelli
        f = smin(f, ellissoide(X, (5.9, -4.3, 0.0), (2.5, 2.9, 3.2)), 4.0)      # zigomi: la pelle oltre l'occhio
        f = smin(f, ellissoide(P, (0, -6.3, -7.0), (4.7, 3.4, 2.9)), 3.0)        # mento
        f = smin(f, ellissoide(P, (0, -8.3, -5.6), (3.2, 1.8, 2.1)), 3.0)        # attorno alla bocca
        f = smin(f, tubo(P, [(0, 1.4, -5), (0, 0.5, -10), (0, 0.3, -20)], [3.2, 2.7, 2.85]), 2.2)
        return f

    def sdf(self, P, orecchie=True):
        p = self.p
        f = self._volto(P, True)
        for s in (1, -1):
            m = np.flatnonzero(np.linalg.norm(P - self.E[s], axis=1) < RAGGIO_ORBITA)
            f[m] += self._palpebre(P[m], s)
        X = _specchio(P)
        m = np.flatnonzero((P[:, 1] < -5) & (X[:, 0] < 8) & (np.abs(P[:, 2]) < 11))
        if len(m):
            Q, XQ, g = P[m], X[m], f[m]
            # naso a bottone
            n = smin(ellissoide(Q, (0, -10.00, -2.59), (1.52, 1.45, 1.36)),
                     ellissoide(XQ, (1.12, -9.60, -2.64), (0.72, 0.85, 0.80)), 0.9)
            n = smin(n, ellissoide(Q, (0, -8.45, -1.27), (1.35, 1.1, 1.6)), 1.8)     # attacco in alto, basso e morbido
            g = smin(g, n, 1.2)
            if self.narici:
                g = smax(g, -tubo(XQ, NARICE, NARICE_R), 0.11)
            f[m] = g + self._labbra(Q)
        for s in (1, -1) if orecchie else ():
            m = np.flatnonzero((np.abs(P - self.O[s][0] - [s * 1.2, 1.6, 0]) < [4.6, 5.0, 5.4]).all(1))
            if len(m):
                f[m] = smin(f[m], self._sdf_orecchio(P[m], s), 2.2)
        return f

    def _palpebre(self, P, s):
        """Piega sopra l'occhio e accenno di borsa sotto: spostamento lungo la normale (positivo = scava)."""
        p, c = self.p, self.chiusura[s]
        a = self._ang(P, s)
        L, su, giu = p["apertura_sx" if s > 0 else "apertura_dx"]
        k = max(-c, 0)
        su += p["spalanca"][0] * k           # spalancando, la piega sale con il bordo e si distende
        D = (P - self.E[s]) / np.maximum(np.linalg.norm(P - self.E[s], axis=1), 1e-9)[:, None]
        t = np.clip(np.abs(a[:, 0]) / (1.25 * L), 0, 1)
        arco = np.sqrt(1 - t ** 2)
        fin = (1 - gradino(np.abs(a[:, 0]), 0.6 * L, 1.35 * L)) * gradino(D @ self.asse[s][2], 0.0, 0.3)
        piega = a[:, 1] - (su + 9.0) * arco
        f = fin * (1 - 0.55 * max(c, 0) - 0.85 * k) * (0.10 * campana(piega, 3.2) - 0.07 * campana(piega - 9, 7.0))
        borsa = a[:, 1] + (giu + 9.0) * arco
        return f - 0.02 * fin * campana(borsa, 5.0)

    # --- toppe -------------------------------------------------------------------------------------
    def toppa_occhio(self, s, th):
        """Anelli dal contorno fisso alla rima, giro attorno al bordo, risvolto contro il bulbo."""
        p, c = self.p, self.chiusura[s]
        fuori = self._contorno_occhio(th)[:, None] * np.stack([np.cos(th), np.sin(th)], 1)
        punta = self._rima(s, th, c)
        m = -np.stack([0.75 * np.cos(th) ** 3, np.sin(th)], 1)
        m /= np.linalg.norm(m, axis=1, keepdims=True)
        semi = np.degrees(0.5 * self._spessore(punta) / p["raggio"])[:, None]
        orlo = punta - m * semi
        u = np.linspace(0, 1, 15)
        anelli = []
        for w in 1 - (1 - u) ** 1.45:
            D = self._dir(fuori + (orlo - fuori) * w, s)
            t = lancia(self.sdf, self.E[s], D, p["raggio"])
            anelli.append(self.E[s] + t[:, None] * D)
        for psi in np.radians([30, 60, 90, 120, 150, 180]):
            D = self._dir(orlo + m * semi * np.sin(psi), s)
            ri = self._r_occhio(D, s) + p["aria"] * (0.3 + 0.7 * gradino(punta[:, 1], -35.0, -15.0))     # sotto aderisce
            anelli.append(self.E[s] + (ri + (t - ri) * 0.5 * (1 + np.cos(psi)))[:, None] * D)
        for k in (3.0, 8.0, 15.0):
            D = self._dir(orlo - m * k, s)
            anelli.append(self.E[s] + (self._r_occhio(D, s) - 0.012)[:, None] * D)     # sigilla la fessura
        return np.array(anelli)

    @staticmethod
    def _contorno_bocca(x):
        """Quota del centro della toppa: segue la riga anche oltre gli angoli, cosi' gli anelli non si scavalcano."""
        t = np.clip(x / 3.5, -1.1, 1.1)
        return FORI["bocca_z"] + FORI["sorriso"] * np.abs(t) ** 2.2 + FORI["storta"] * t + 0.30 * t ** 6

    def toppa_bocca(self, th):
        p = self.p
        L = p["bocca_l"]
        fuori = 3.0 * np.cos(th)
        fuori = np.stack([fuori, self._contorno_bocca(fuori) + 1.34 * np.sin(th)], 1)
        x = L * np.cos(th)
        sin = np.sin(th)
        apre = self.apertura * np.where(sin >= 0, 0.4, 0.6) * sin
        riga = np.stack([x, self._bocca_z(x) + apre], 1)

        def pelle(q):
            O = np.stack([q[:, 0], np.full(len(q), -5.0), q[:, 1]], 1)
            D = np.tile([0.0, -1.0, 0.0], (len(q), 1))
            return O + lancia(self.sdf, O, D, 0.0)[:, None] * D
        u = np.linspace(0, 1, 17)
        anelli = [pelle(fuori + (riga - fuori) * w) for w in 1 - (1 - u) ** 1.7]
        # interno: per ora una sacca chiusa, pronta per denti e lingua
        for prof, alto, largo in ((0.10, 0.0, 1), (0.30, 0.03, .98), (0.7, 0.35, .95), (1.3, 0.6, .9), (2.0, 0.55, .8)):
            q = anelli[16].copy()
            q[:, 0] *= largo
            q[:, 1] = q[:, 1] * (1 - 0.3 * min(prof, 1)) + 0.3 * min(prof, 1) * q[:, 1].min() + prof
            q[:, 2] += alto * sin
            anelli.append(q)
        return np.array(anelli)

    def _toppa_orecchio(self, s, th, giro):
        """Bozza degli anelli: dietro del padiglione, orlo, faccia anteriore. La rifiniscono proiezione e rilassamento."""
        C, B = self.O[s]
        B = B * np.array(self.p["orecchio_scala"])[:, None]         # coordinate locali -> cm
        centro = np.array([1.9, -0.2])
        raggi = np.stack([np.cos(th), np.sin(th)], 1)

        def sagoma(P):      # P porta (u, v): la quota e' quella della coppa
            return self._sdf_orecchio(C + np.c_[P[:, :2], self.cuna(P) + 0.12] @ B, s)
        t = lancia(lambda P: -sagoma(P), np.c_[centro + 6 * raggi, raggi[:, 0] * 0], np.c_[-raggi, raggi[:, 0] * 0], 0.0)
        fo = centro + (6 - t[:, None]) * raggi

        def loc(uv, h):
            return C + np.c_[uv, self.cuna(uv) + h] @ B

        def di_fronte(uv):      # quota letta dalla SDF guardando il padiglione di fronte: niente pieghe
            q = C + np.c_[uv, np.full(len(uv), 2.8)] @ B
            D = np.tile(-self.O[s][1][2], (len(q), 1))
            return q + lancia(lambda P: -self.sdf(P), q, D, 0.0)[:, None] * D

        # davanti il padiglione nasce dalla guancia, dietro si stacca e il giro passa per la piega
        dietro = gradino(np.cos(th), -0.60, 0.10)[:, None]
        # il dietro si legge guardando dalla bisettrice fra testa e padiglione, da dove si vedono entrambi
        v = self.O[s][1][1]
        b = _versore(_versore(np.array([0, 1.0, 0]) - v[1] * v) + self.O[s][1][0])
        a = np.cross(v, b)

        def da_dietro(q):
            D = np.tile(-b, (len(q), 1))
            inizio = C + ((q - C) @ a)[:, None] * a + ((q - C) @ v)[:, None] * v + 7.5 * b
            x = inizio + lancia(lambda P: -self.sdf(P), inizio, D, 0.0)[:, None] * D
            # molto lontano = il raggio e' passato fra lobo e guancia: si torna al punto di partenza, senza salti
            return x + (q - x) * gradino(np.linalg.norm(x - q, axis=1, keepdims=True), 2.6, 5.0)

        orlo = loc(fo, 0.12)
        uv0 = ((giro - C) @ B.T)[:, :2] / np.array(self.p["orecchio_scala"][:2]) ** 2
        anelli = []
        for t in np.linspace(0, 1, 17)[1:]:
            q = da_dietro(giro + (orlo - giro) * t) if t < 1 else orlo
            anelli.append(q * dietro + di_fronte(uv0 + (centro + (fo - centro) * 0.97 - uv0) * t) * (1 - dietro))
        # dove i raggi saltano da una superficie all'altra resterebbe una piega: si media sulla griglia, bordi fermi
        A = np.array([giro] + anelli)
        for _ in range(120):
            A[1:-1] = (A[:-2] + A[2:] + np.roll(A, 1, 1)[1:-1] + np.roll(A, -1, 1)[1:-1]) / 4
        anelli = list(A[1:])
        anelli += [di_fronte(centro + (fo - centro) * t) for t in np.linspace(0.93, 0.06, 18)]
        return np.array(anelli)

    # --- mesh completa -----------------------------------------------------------------------------
    def _mesh(self):
        p = self.p
        self.narici = False             # si aprono alla fine, su una mesh gia' distesa
        D, F = sfera_quad(M)
        D = D + np.array([0, -0.38, -0.12])            # piu' fitta sul volto
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        punta = _versore([0, -9.8, -4.0])              # e ancora di piu' sul naso
        D += 0.30 * campana(np.linalg.norm(D - punta, axis=1), 0.27)[:, None] * punta
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        O = np.array([0, -0.5, 1.5])
        V = O + lancia(lambda P: self.sdf(P, False), O, D, 5.0)[:, None] * D

        # I fori si scelgono sulla testa nuda e con i valori di PAR: cosi' il naso non fa ombra agli occhi e,
        # cambiando i parametri, i vertici restano gli stessi e le shape key continuano a valere.
        R = O + lancia(self._testa_nuda, O, D, 5.0)[:, None] * D
        fori = {}
        for s in (1, -1):
            a = self._ang(R, s, FORI["occhio"] * np.array([s, 1, 1]))
            th = np.arctan2(a[:, 1], a[:, 0])
            lim = 63.5 + 6 * np.cos(th) + 7.5 * np.sin(th)
            fori["occhio", s] = (np.hypot(a[:, 0], a[:, 1]) < lim) & (R[:, 1] < -3) & (R[:, 0] * s > 0.6)
        c = FORI["orecchio"]
        fori["bocca", 0] = (np.hypot(R[:, 0] / 3.2, (R[:, 2] - self._contorno_bocca(R[:, 0])) / 1.5) < 1) & (R[:, 1] < 0)
        for s in (1, -1):
            fori["orecchio", s] = (np.hypot((R[:, 1] - c[1] - 1.5) / 3.5, (R[:, 2] - c[2] - 0.6) / 3.2) < 1) & (R[:, 0] * s > 0)
        fori["collo", 0] = (np.hypot(R[:, 0], R[:, 1] - 0.7) < 3.3) & (R[:, 2] < -4)

        for s in (1, -1):      # la palpebra inferiore scende oltre il foro: la pelle sotto le fa posto
            m = np.flatnonzero((np.linalg.norm(V - self.E[s], axis=1) < 7) & (V[:, 1] < -5))
            a = self._ang(V[m], s)
            a[:, 1] -= 5.5 * campana(a[:, 0], 35) * campana(a[:, 1] + 56, 9)
            D = self._dir(a, s)
            V[m] = self.E[s] + lancia(lambda P: self.sdf(P, False), self.E[s], D, p["raggio"])[:, None] * D

        self.toppe, liberi = {}, np.ones(len(V), bool)
        for (nome, s), dentro in fori.items():
            F, g = buca(F, np.r_[dentro, np.zeros(len(V) - len(dentro), bool)])
            n = len(g)
            assert n % 2 == 0
            P = R[g]
            if nome == "occhio":
                a = self._ang(P, s, FORI["occhio"] * np.array([s, 1, 1]))
            elif nome == "orecchio":
                a = np.stack([P[:, 1] - c[1] - 1.5, P[:, 2] - c[2] - 0.6], 1)
            elif nome == "bocca":
                a = np.stack([P[:, 0], (P[:, 2] - self._contorno_bocca(P[:, 0])) * 2], 1)
            else:
                a = np.stack([P[:, 0], P[:, 1] - 0.7], 1)
            ang = np.arctan2(a[:, 1], a[:, 0])
            verso = np.sign(np.sum((np.diff(np.r_[ang, ang[0]]) + np.pi) % (2 * np.pi) - np.pi))
            g = np.roll(g, -int(np.argmin(np.abs(ang))))
            th = verso * 2 * np.pi * np.arange(n) / n

            if nome == "occhio":
                A = self.toppa_occhio(s, th)
            elif nome == "bocca":
                A = self.toppa_bocca(th)
            elif nome == "orecchio":
                A = self._toppa_orecchio(s, th, V[g])
            else:
                z = np.r_[np.linspace(-9.0, -13.6, 14), -13.9, -14.0, -14.0, -14.0]
                r = np.r_[np.linspace(3.3, 2.8, 14), 2.65, 2.3, 1.4, 0.5]
                A = np.stack([np.stack([ri * np.cos(th), 0.45 + ri * np.sin(th), np.full(n, zi)], 1) for ri, zi in zip(r, z)])
            i0 = len(V)
            V = np.vstack([V, A.reshape(-1, 3)])
            I = i0 + np.arange(A.shape[0] * n).reshape(-1, n)
            giri = [g] + list(I)
            nuovi = [fascia(x, y) for x, y in zip(giri[:-1], giri[1:])]
            if nome != "occhio":
                nuovi.append(cerniera(I[-1]))
            F = np.vstack([F] + nuovi)
            lib = np.zeros(A.shape[:2], bool)
            if nome in ("occhio", "bocca"):
                lib[:8] = True
            if nome == "orecchio":
                lib[:] = True
                lib[15, np.cos(th) > -0.2] = False      # l'orlo resta fermo: rilassandosi scivolerebbe dentro la coppa
            elif nome == "collo":
                lib[:14] = True
            liberi = np.r_[liberi, lib.ravel()]
            self.toppe[nome, s] = (I, th)

        V, F, mappa = compatta(V, F)
        liberi = liberi[mappa >= 0]
        self.toppe = {k: (mappa[I], th) for k, (I, th) in self.toppe.items()}
        E = spigoli(F)
        V[liberi] = proietta(self.sdf, V[liberi], 6)
        V = rilassa(self.sdf, V, E, liberi, 100)
        # le orecchie partono da una bozza grossolana e i fianchi del naso da quad stirati: qualche giro in piu' li'
        punti = [self.O[s][0] + [s * 1.2, 1.4, 0] for s in (1, -1)] + [np.array([0, -10.0, -2.2])]
        vicino = np.min([np.linalg.norm(V - q, axis=1) for q in punti], 0) < 5.5
        V = rilassa(self.sdf, V, E, liberi & vicino, 220)
        V = self._apri_narici(V, E, liberi)
        self.V, self.F = V, F
        # controllo: facce della pelle visibile con la normale opposta al gradiente (0 = nessuna piega). Non conta il quad
        # che chiude il fondo di una narice: il suo centro e' in aria e li' il gradiente non dice niente
        n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
        g, d = gradiente(self.sdf, V[F].mean(1), valore=True)
        nascosti = np.concatenate([I[14:].ravel() for (nome, _), (I, _) in self.toppe.items() if nome != "orecchio"])
        fuori = ~np.isin(F, nascosti).any(1)
        self.rovesce = V[F].mean(1)[fuori & (np.abs(d) < 0.08) & ((n * g).sum(1) < 0)]

    def _apri_narici(self, V, E, liberi):
        """Addensa i vertici dove si aprono gli incavi (larghi appena quattro quad) e ce li fa scendere un po' per volta."""
        for s in (1, -1):
            v = V - np.array(NARICE[0]) * [s, 1, 1]
            V = V - (0.60 * campana(np.linalg.norm(v, axis=1), 0.75) * liberi)[:, None] * v
        self.narici = True
        m = liberi & (np.linalg.norm(V - [0, -10.2, -3.3], axis=1) < 2.6)
        V[m] = proietta(self.sdf, V[m], 8)
        return rilassa(self.sdf, V, E, m, 20)

    def posa(self, sx=0.0, dx=0.0, bocca=0.0, palpebre=None):
        """Vertici con le palpebre chiuse di sx/dx (0-1, -1 = spalancate) e la bocca aperta di `bocca` cm.
        `palpebre` = {lato: (dentro, fuori, sotto)} inclina i bordi, in gradi (vedi `self.palpebra`)."""
        riposo, palpebre = self.palpebra, palpebre or {}
        prima = self.chiusura, self.apertura
        self.chiusura, self.apertura = {1: sx, -1: dx}, bocca
        V = self.V.copy()
        for s, c in ((1, sx), (-1, dx)):
            if c or s in palpebre:
                I, th = self.toppe["occhio", s]
                self.palpebra = {**riposo, **palpebre}
                self.arretra[s] = self._arretra(c)
                nuova = self.toppa_occhio(s, th)
                self.chiusura[s] = self.arretra[s] = 0.0
                self.palpebra = riposo
                V[I] += nuova - self.toppa_occhio(s, th)       # differenza: la base e' stata rilassata
                self.chiusura[s], self.arretra[s] = c, self._arretra(c)
                V[I[:14]] = proietta(self.sdf, V[I[:14]].reshape(-1, 3), 4).reshape(14, -1, 3)     # di nuovo sulla pelle
                self.chiusura[s] = self.arretra[s] = 0.0
        if bocca:
            I, th = self.toppe["bocca", 0]
            nuova = self.toppa_bocca(th)
            self.apertura = 0.0
            V[I] += nuova - self.toppa_bocca(th)
        self.chiusura, self.apertura = prima
        return V


def testa_pronta(**par):
    """Testa con le pose delle shape key, da cache se codice e parametri non sono cambiati (il calcolo dura qualche minuto)."""
    codice = [inspect.getsource(x) for x in (geo, Testa, _specchio, _versore)]
    firma = hashlib.sha1(repr((codice, M, POSE, FORI, NARICE, NARICE_R, PIENO, RAGGIO_ORBITA, sorted({**PAR, **par}.items()))).encode())
    cartella = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", ".cache", VARIANTE)
    file = os.path.join(cartella, f"testa_{firma.hexdigest()[:12]}.pkl")
    if os.path.exists(file):
        with open(file, "rb") as h:
            stato, pose = pickle.load(h)
        t = Testa.__new__(Testa)
        t.__dict__.update(stato)
        t._orecchie()
        return t, pose
    t = Testa(**par)
    pose = {f"palpebra_{n}_{k}": t.posa(sx * c, dx * c) for n, sx, dx in (("sx", 1, 0), ("dx", 0, 1)) for k, c in POSE}
    os.makedirs(cartella, exist_ok=True)
    for vecchio in os.listdir(cartella):
        if vecchio.startswith("testa_"):
            os.remove(os.path.join(cartella, vecchio))
    stato = {k: v for k, v in t.__dict__.items() if not callable(v)}
    with open(file, "wb") as h:
        pickle.dump((stato, pose), h)
    return t, pose


def _metri(V):
    return (cinque_anni.viso(V) if VARIANTE else np.asarray(V)) * 0.01 + [0, 0, QUOTA_OCCHI]


def _cm(P):
    """L'inverso di `_metri`."""
    P = (P - [0, 0, QUOTA_OCCHI]) * 100
    return cinque_anni.viso_inverso(P) if VARIANTE else P


def _tinta(ob, C):
    a = ob.data.color_attributes.new("tinta", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[C, np.ones(len(C))].astype(np.float32).ravel())


def _mat_tinta(nome, **ingressi):
    m = bl.principled(nome, "#ffffff", **ingressi)
    nt = m.node_tree
    n = nt.nodes.new("ShaderNodeVertexColor")
    n.layer_name = "tinta"
    b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    nt.links.new(n.outputs[0], b.inputs["Base Color"])
    return m


def _rivoluzione(phi, r, n):
    """Superficie attorno a -Y dati angolo polare e raggio di ogni anello; il primo anello e' il polo."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.stack([np.stack([ri * np.sin(p) * np.cos(th), np.full(n, -ri * np.cos(p)), ri * np.sin(p) * np.sin(th)], 1)
                  for p, ri in zip(phi, r)])
    I = np.arange(V.shape[0] * n).reshape(-1, n)
    F = np.vstack([np.stack([a, b, np.roll(b, -1), np.roll(a, -1)], 1) for a, b in zip(I[:-1], I[1:])])
    return V.reshape(-1, 3), F, th


def _occhio(testa, s, mat):
    """Bulbo con iride incassata (una mesh) e cornea separata. Origine nel centro: lo sguardo e' una rotazione."""
    p = testa.p
    R, n = p["raggio"], 192
    lim = np.radians(p["iride"])
    # iride: conca dietro la cornea, dal centro della pupilla al limbo
    q = np.linspace(0.004, 1, 60)
    rx = q * R * np.sin(lim)
    y = R * np.cos(lim) - 0.10 - 0.16 * (1 - q ** 2) - 0.12 * (1 - gradino(q, p["pupilla"] - 0.03, p["pupilla"] + 0.03))
    phi_i, r_i = np.arctan2(rx, y), np.hypot(rx, y)
    phi_s = np.r_[lim + np.radians([0, 0.5, 1.2, 2.2]), np.linspace(lim + np.radians(4), np.pi - 0.004, 70)]
    r_s = np.r_[R - 0.075, R - 0.035, R - 0.010, R - 0.002, np.full(70, R)]
    V, F, th = _rivoluzione(np.r_[phi_i, phi_s], np.r_[r_i, r_s], n)

    rng = np.random.default_rng(11 + s)
    fibre = np.zeros(n)
    for k in (9, 17, 31, 47, 70):
        fibre += np.cos(k * th + rng.uniform(0, 6.28)) * rng.uniform(0.5, 1)
    fibre = fibre / np.abs(fibre).max()
    scuro, medio, chiaro = (np.array(bl.rgb(h)[:3]) for h in ("#120803", "#351c10", "#80502c"))
    bianco, rosa = np.array(bl.rgb("#e0d9cf")[:3]), np.array(bl.rgb("#d9b3a4")[:3])
    Q, T = np.meshgrid(q, th, indexing="ij")
    luce = np.clip(0.42 - 0.42 * np.sin(T) * Q + 0.22 * fibre[None] * Q, 0, 1)       # piu' chiara in basso
    C = medio + (chiaro - medio) * luce[..., None]
    C = C + (scuro - C) * gradino(Q, 0.80, 0.99)[..., None] * 0.92
    C = C + (scuro - C) * (campana(Q - p["pupilla"], 0.07) * 0.6)[..., None]
    C = C * gradino(Q, p["pupilla"] - 0.015, p["pupilla"] + 0.02)[..., None] + 0.002
    lon = gradino(np.degrees(phi_s - lim), 0.0, 3.2)[:, None, None]
    lato = gradino(np.degrees(phi_s), 45, 80)[:, None, None] * 0.35
    Cs = np.broadcast_to(scuro + (bianco - scuro) * lon + (rosa - bianco) * lato, (len(phi_s), n, 3))
    lato_n = "sx" if s > 0 else "dx"
    bulbo = bl.mesh("occhio_" + lato_n, V * 0.01, F, mat["occhio"])
    bulbo.data.materials.append(mat["iride"])
    bulbo.data.polygons.foreach_set("material_index", (np.arange(len(F)) < 59 * n).astype(np.int32))
    _tinta(bulbo, np.vstack([C.reshape(-1, 3), Cs.reshape(-1, 3)]))

    phi = np.radians(np.linspace(0.02, 1.24 * p["iride"], 48))
    g = np.degrees(phi)
    r = R + 0.002 + testa._cornea(g)
    r[-1] = R - 0.01
    Vc, Fc, _ = _rivoluzione(phi, r, 128)
    cornea = bl.mesh("cornea_" + lato_n, Vc * 0.01, Fc, mat["cornea"])
    cornea.parent = bulbo
    bulbo.location = _metri(testa.E[s])
    if VARIANTE:
        bulbo.scale = [cinque_anni.INGRANDISCE] * 3
    d = testa.sguardo[s]
    bulbo.rotation_euler = (0, 0, np.arctan2(d[0], -d[1]))
    return bulbo, cornea


def _mat_cornea():
    """Vetro per la camera, trasparente per ombre e luce diffusa: senza caustiche l'occhio dietro resterebbe scuro."""
    import bpy
    m = bpy.data.materials.new("Cornea")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    v, t, x, l, o, m1 = (nt.nodes.new(k) for k in (
        "ShaderNodeBsdfGlass", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath",
        "ShaderNodeOutputMaterial", "ShaderNodeMath"))
    m1.operation = "MAXIMUM"
    v.inputs["Roughness"].default_value, v.inputs["IOR"].default_value = 0.02, 1.36
    nt.links.new(l.outputs["Is Shadow Ray"], m1.inputs[0])
    nt.links.new(l.outputs["Is Diffuse Ray"], m1.inputs[1])
    nt.links.new(m1.outputs[0], x.inputs[0])
    nt.links.new(v.outputs[0], x.inputs[1])
    nt.links.new(t.outputs[0], x.inputs[2])
    nt.links.new(x.outputs[0], o.inputs[0])
    return m


def arco_ciglio(q):
    if VARIANTE:
        return cinque_anni.arco_ciglio(q)
    return [(2.05, q + 0.36), (3.2, q + 0.47), (4.6, q + 0.25), (5.9, q - 0.22), (6.9, q - 0.90)]


def _sopracciglio(testa, s, mat):
    """Peli corti distesi lungo l'arco, piu' fitti al centro e sfumati alle estremita'."""
    rng = np.random.default_rng(30 + s)
    q = testa.p["ciglio_sx" if s > 0 else "ciglio_dx"]
    arco = curva(arco_ciglio(q), 200)
    n, k = 3200, 8
    t = np.clip(rng.beta(1.8, 1.3, n), 0.0, 0.97)            # radi all'attacco: niente bordo squadrato
    larg = np.interp(t, [0, .10, .35, .7, 1], [.17, .28, .34, .23, .05]) * (cinque_anni.FOLTO if VARIANTE else 1)
    d = np.gradient(arco, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    i = (t * 199).astype(int)
    lat = np.clip(rng.normal(0, 0.5, n), -1.8, 1.8)
    base = arco[i] + np.c_[-d[i, 1], d[i, 0]] * (lat * larg)[:, None]
    # pettinati verso la tempia, in su all'attacco e convergenti verso la coda
    incl = np.interp(t, [0, .25, 1], [0.95, 0.35, 0.0]) - lat * 0.25 + rng.normal(0, 0.16, n)
    dire = np.stack([d[i, 0] * np.cos(incl) - d[i, 1] * np.sin(incl), d[i, 0] * np.sin(incl) + d[i, 1] * np.cos(incl)], 1)
    lung = rng.uniform(0.55, 0.95, n) * np.interp(t, [0, .2, .8, 1], [.6, 1, .85, .6])
    u = np.linspace(0, 1, k)
    xz = base[:, None] + dire[:, None] * (lung[:, None] * u)[..., None]
    P = np.stack([s * xz[..., 0], np.full((n, k), -4.0), xz[..., 1]], -1).reshape(-1, 3)
    P[:, 1] -= lancia(testa.sdf, P, np.tile([0.0, -1.0, 0.0], (len(P), 1)), 0.0)
    N = gradiente(testa.sdf, P)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    alza = (0.015 + rng.uniform(0.02, 0.14, n)[:, None] * np.sin(u * 2.4)).reshape(-1)
    P = (P + N * alza[:, None]).reshape(n, k, 3)
    r = 0.0105 * rng.uniform(0.7, 1.15, n)[:, None] * np.linspace(1, 0.25, k)
    return bl.capelli("sopracciglio_" + ("sx" if s > 0 else "dx"), _metri(P), r * 0.01, mat)


def materiali_argilla():
    return dict(pelle=_mat_tinta("Argilla", Roughness=0.62),
                occhio=_mat_tinta("Occhio", Roughness=0.28, Coat_Weight=0.35, Coat_Roughness=0.05),
                iride=_mat_tinta("Iride", Roughness=0.8, Specular_IOR_Level=0.0),
                cornea=_mat_cornea(),
                ciglia=bl.principled("Sopracciglia", "#4d3528", Roughness=0.6))


def costruisci(mat=None, **par):
    """Crea gli oggetti nella scena corrente. Restituisce il dizionario {nome: oggetto} con in piu' `testa_dati`."""
    mat = mat or materiali_argilla()
    t, pose = testa_pronta(**par)
    ob = {"testa_dati": t}
    F = [f[:3] if f[2] == f[3] else f for f in t.F]
    ob["testa"] = te = bl.mesh("testa", _metri(t.V), F, mat["pelle"])
    # argilla uniforme; il bordo della palpebra superiore e' scuro come nel riferimento e segue le shape key
    C = np.tile(bl.rgb("#b3aca4")[:3], (len(t.V), 1))
    for s in (1, -1):
        I, th = t.toppe["occhio", s]
        for riga, forza in ((14, .45), (15, .9), (16, .9), (17, .7), (18, .3)):
            w = (forza * gradino(np.sin(th), -0.1, 0.45))[:, None]
            if riga < 17:      # verso il naso solo il risvolto: di profilo il bordo scuro sporgerebbe come una punta
                w *= (1 - 0.85 * gradino(-np.cos(th), -0.1, 0.6))[:, None]
            C[I[riga]] += (np.array(bl.rgb("#2a1a14")[:3]) - C[I[riga]]) * w
    # dentro le narici luce non ne arriva: nell'argilla chiara il rimbalzo le farebbe sparire
    w = 0.85 * (tubo(_specchio(t.V), NARICE, np.array(NARICE_R) + 0.10) < 0) * gradino(t.V[:, 2] - 0.4 * t.V[:, 1], 0.55, 0.95)
    C += (np.array(bl.rgb("#2a1a14")[:3]) - C) * w[:, None]
    _tinta(te, C)
    te.shape_key_add(name="Base")
    for nome, V in pose.items():
        if VARIANTE:
            V = cinque_anni.sfuma_orbita(t, V)
        te.shape_key_add(name=nome).data.foreach_set("co", _metri(V).astype(np.float32).ravel())
    m = te.modifiers.new("Suddivisione", "SUBSURF")
    m.levels = m.render_levels = 1
    for s, n in ((1, "sx"), (-1, "dx")):
        ob["occhio_" + n], ob["cornea_" + n] = _occhio(t, s, mat)
        ob["sopracciglio_" + n] = _sopracciglio(t, s, mat["ciglia"])
        # il bulbo rientra insieme alla palpebra che si chiude: seguendo le chiavi non serve animarlo a parte
        dietro = -t.asse[s][2] * 0.01 * (cinque_anni.INGRANDISCE if VARIANTE else 1)
        for i, x in enumerate(ob["occhio_" + n].location):
            d = ob["occhio_" + n].driver_add("location", i).driver
            for nome, c in (("a", CHIUSURE[-2]), ("b", CHIUSURE[-1])):
                v = d.variables.new()
                v.name = nome
                v.targets[0].id_type, v.targets[0].id = "KEY", te.data.shape_keys
                v.targets[0].data_path = f'key_blocks["palpebra_{n}_{c}"].value'
            ka, kb = (dietro[i] * t._arretra(c / 100) for c in CHIUSURE[-2:])
            d.expression = f"{x:.8f} + {ka:.8f} * a + {kb:.8f} * b"
    return ob


def chiudi_palpebre(ob, sx, dx=None):
    """Chiusura 0-1, da 0 a -1 spalanca. Passa per le chiavi intermedie: fra aperto e chiuso in linea retta la palpebra taglierebbe il bulbo."""
    chiavi = ob["testa"].data.shape_keys.key_blocks
    tappe = sorted([0.0, *(c for _, c in POSE)])
    for n, c in (("sx", sx), ("dx", sx if dx is None else dx)):
        for k, quota in POSE:
            chiavi[f"palpebra_{n}_{k}"].value = np.interp(c, tappe, [float(t == quota) for t in tappe])


def posa(ob, sx=0.0, dx=None, sguardo=(0.0, 0.0), **chiavi):
    """Mette il viso in posa. Senza argomenti e' il neutro, cioe' la forma `Base`: curioso, sincero, appena incerto.

    sx, dx = chiusura delle palpebre (vedi chiudi_palpebre); sguardo = gradi verso la sua sinistra e verso l'alto;
    chiavi = valore di altre shape key della testa (quelle di espressioni.py). Cio' che non si nomina torna a zero.
    Le palpebre seguono da sole lo sguardo che sale o scende."""
    blocchi = ob["testa"].data.shape_keys.key_blocks
    for k in blocchi[1:]:
        k.value = 0.0
    su = sguardo[1] / 20
    segue = lambda c: float(np.clip(c - 0.30 * su * (1 - max(c, 0)), -1, 1))
    chiudi_palpebre(ob, segue(sx), segue(sx if dx is None else dx))
    for n in ("sx", "dx"):
        if f"palpebra_sotto_{n}" in blocchi:
            chiavi[f"palpebra_sotto_{n}"] = chiavi.get(f"palpebra_sotto_{n}", 0.0) + 0.25 * su
    for nome, v in chiavi.items():
        blocchi[nome].value = v
    for s, n in ((1, "sx"), (-1, "dx")):
        d = ob["testa_dati"].sguardo[s]
        ob["occhio_" + n].rotation_euler = (-np.radians(sguardo[1]), 0, np.arctan2(d[0], -d[1]) + np.radians(sguardo[0]))


if __name__ == "__main__":
    # .venv/Scripts/python.exe src/leonardo.py : prepara la cache senza occupare la GPU
    dati, _ = testa_pronta()
    print(f"testa: {len(dati.V)} vertici, {len(dati.F)} facce, rovesciate {len(dati.rovesce)}")
