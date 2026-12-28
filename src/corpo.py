"""Corpo di Leonardo: mani, braccia, gambe, busto, scheletro, calzini e scarpe, in argilla.

Si modella in centimetri nel riferimento del mondo (x = sua sinistra, y = verso la schiena, z = alto, piedi a terra);
i metri arrivano solo in `costruisci`. Si calcola il lato sinistro e si specchia.

La forma e' una SDF fatta di pezzi appesi alle ossa: la stessa funzione descrive il corpo a riposo e in posa
(`Forma`). Serve a due cose: avvolgere la mesh a riposo e calcolare i correttivi delle pose, cioe' le shape key che
portano la pelle mossa dallo scheletro sulla forma giusta (pieghe pulite, nessuna strozzatura, polpastrelli
schiacciati sulla corda).
"""
import hashlib
import os
import pickle
import time

import numpy as np

import geo
from geo import *

# --- scheletro a riposo ---------------------------------------------------------------------------
SPALLA, GOMITO, POLSO = np.array([9.2, 1.2, 70.4]), np.array([18.4, 1.7, 59.2]), np.array([25.0, 0.3, 48.1])
ANCA, GINOCCHIO, CAVIGLIA = np.array([4.9, 1.4, 40.6]), np.array([5.8, 0.5, 25.2]), np.array([6.4, 1.5, 8.2])
MANO_D, MANO_N = np.array([0.47, -0.14, -0.87]), np.array([0.83, -0.32, 0.45])     # direzione delle dita e del dorso

# Riferimento della mano: origine al polso, x verso il pollice, y verso le dita, z verso il dorso.
# base = nocca; lung = tre falangi (l'ultima fino al centro del polpastrello); r = raggio a nocca, giunture, punta
DITA = {
    "mignolo": dict(base=(-2.42, 4.55, -0.12), lung=(2.45, 1.55, 1.15), r=(.81, .74, .67, .60), apre=-8, flette=(16, 20, 10), s0=1.45),
    "anulare": dict(base=(-0.88, 5.15, 0.05), lung=(3.05, 2.05, 1.32), r=(.89, .82, .75, .67), apre=-3, flette=(13, 19, 10), s0=1.55),
    "medio": dict(base=(0.78, 5.35, 0.12), lung=(3.30, 2.20, 1.38), r=(.91, .84, .77, .69), apre=1, flette=(10, 17, 10), s0=1.60),
    "indice": dict(base=(2.42, 5.10, 0.05), lung=(3.00, 1.98, 1.34), r=(.90, .83, .76, .68), apre=5, flette=(9, 15, 9), s0=1.60),
}
POLLICE = dict(base=(1.55, 1.15, -0.55), lung=(3.05, 2.15, 1.25), r=(1.05, .98, .90, .78), s0=2.40,
               d=(0.70, 0.66, -0.28), n=(0.62, -0.28, 0.73), flette=(0, 8, 10))
NOMI_DITA = (*DITA, "pollice")


def _versore(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _terna(d, n):
    """Righe: laterale (x), lungo l'osso (y), dorso (z)."""
    d = _versore(d)
    n = _versore(np.asarray(n, float) - (np.asarray(n, float) @ d) * d)
    return np.stack([np.cross(d, n), d, n])


def _rot(asse, gradi):
    """Rotazione di Rodrigues; positiva = antioraria attorno all'asse."""
    a, t = _versore(asse), np.radians(gradi)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def _mat(R, o):
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, o
    return M


MANO = _mat(_terna(MANO_D, MANO_N).T, POLSO)          # dalla mano al mondo


def _ossa_mano():
    """{osso: (testa, coda, padre, terna)} nel riferimento della mano."""
    out = {}
    for nome in NOMI_DITA:
        p = POLLICE if nome == "pollice" else DITA[nome]
        if nome == "pollice":
            B = _terna(p["d"], p["n"])
        else:
            a = np.radians(p["apre"])
            B = _terna((np.sin(a), np.cos(a), 0), (0, 0, 1))
        o, padre = np.array(p["base"], float), "mano"
        for k in range(3):
            B = B @ _rot(B[0], -p["flette"][k]).T        # flettere = piegare verso il palmo
            o2 = o + B[1] * p["lung"][k]
            out[f"{nome}_{k + 1}"] = (o, o2, padre, B)
            o, padre = o2, f"{nome}_{k + 1}"
    return out


OSSA_MANO = _ossa_mano()


def _scheletro():
    ossa = {}
    lato, su, avanti = np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, -1.0, 0])

    def osso(nome, a, b, padre, n):
        ossa[nome] = (np.asarray(a, float), np.asarray(b, float), padre, _terna(np.asarray(b, float) - a, n))
    osso("bacino", (0, 1.4, 40.0), (0, 1.4, 46.0), None, avanti)
    osso("colonna", (0, 1.4, 46.0), (0, 1.6, 56.0), "bacino", avanti)
    osso("petto", (0, 1.6, 56.0), (0, 1.3, 72.5), "colonna", avanti)
    osso("collo", (0, 1.3, 72.5), (0, 0.45, 81.5), "petto", avanti)
    osso("testa", (0, 0.45, 81.5), (0, 0.45, 100.0), "collo", avanti)
    osso("clavicola", (1.6, 0.6, 71.6), SPALLA, "petto", su)
    osso("braccio", SPALLA, GOMITO, "clavicola", lato)
    osso("avambraccio", GOMITO, POLSO, "braccio", MANO_N)
    # radio e ulna: la torsione della mano si spalma sull'avambraccio invece di strizzare il polso
    osso("torsione", GOMITO + (POLSO - GOMITO) * .45, POLSO, "avambraccio", MANO_N)
    osso("mano", POLSO, MANO[:3, :3] @ (0.2, 5.0, 0) + POLSO, "torsione", MANO_N)
    for nome, (a, b, padre, B) in OSSA_MANO.items():
        R = MANO[:3, :3]
        ossa[nome] = (R @ a + POLSO, R @ b + POLSO, padre, B @ R.T)
    osso("coscia", ANCA, GINOCCHIO, "bacino", avanti)
    osso("stinco", GINOCCHIO, CAVIGLIA, "coscia", avanti)
    osso("piede", CAVIGLIA, CAVIGLIA + 9.0 * VERSO_PIEDE + (0, 0, -5.4), "stinco", su)
    osso("punta", CAVIGLIA + 9.0 * VERSO_PIEDE + (0, 0, -5.4), CAVIGLIA + 13.6 * VERSO_PIEDE + (0, 0, -5.9), "piede", su)
    return ossa


PIEDE_FUORI = 14.0            # gradi: le punte guardano un po' in fuori, come nel concept
VERSO_PIEDE = np.array([np.sin(np.radians(PIEDE_FUORI)), -np.cos(np.radians(PIEDE_FUORI)), 0])
OSSA = _scheletro()
L_BRACCIO, L_AVAMBRACCIO = np.linalg.norm(GOMITO - SPALLA), np.linalg.norm(POLSO - GOMITO)
L_COSCIA, L_STINCO = np.linalg.norm(GINOCCHIO - ANCA), np.linalg.norm(CAVIGLIA - GINOCCHIO)
CENTRALI = ("bacino", "colonna", "petto", "collo", "testa")


# --- forma ----------------------------------------------------------------------------------------
def contatto(f, g, aria=0.0, k=0.06):
    """Dove f e g si toccano, f si ferma a meta' strada: la carne si schiaccia invece di attraversare."""
    return smax(f, (f - g) / 2 + aria, k)


class Forma:
    """SDF del lato sinistro. D: {osso: matrice 4x4 riposo -> posa}; senza, e' la posa di riposo."""

    def __init__(self, D=None, corda=None, seduta=None):
        self.corda, self.seduta = corda, seduta
        self.M = {}
        for n, (a, _, _, B) in OSSA.items():
            M = np.linalg.inv(D[n]) if D else np.eye(4)
            self.M[n] = M, B @ M[:3, :3], B @ (M[:3, 3] - a)

        def piega(a, b):              # quanto e' flesso il giunto fra due ossa, 0-1: la piega interna della carne si riempie
            R = self.M[a][0][:3, :3] @ self.M[b][0][:3, :3].T
            return gradino(np.degrees(np.arccos(np.clip(OSSA[a][3][1] @ R @ OSSA[b][3][1], -1, 1))), 30, 100)
        self.k_gomito, self.k_ginocchio = 1.3 + 2.4 * piega("braccio", "avambraccio"), 1.5 + 2.6 * piega("coscia", "stinco")

    def loc(self, P, osso):
        """Coordinate nella terna dell'osso: laterale, lungo l'osso, dorso."""
        _, R, t = self.M[osso]
        return P @ R.T + t

    def rip(self, P, osso):
        """Coordinate del mondo a riposo, seguendo l'osso."""
        M = self.M[osso][0]
        return P @ M[:3, :3].T + M[:3, 3]

    def punto(self, osso, p):
        """Dove finisce in posa un punto: del mondo a riposo per la mano, della terna dell'osso per gli altri."""
        a, _, _, B = OSSA[osso]
        p = np.asarray(p, float) if osso == "mano" else a + np.asarray(p, float) @ B
        M = np.linalg.inv(self.M[osso][0])
        return M[:3, :3] @ p + M[:3, 3]

    def mano(self, P):
        return (self.rip(P, "mano") - POLSO) @ MANO[:3, :3]

    def dito(self, P, nome, falangi=(0, 1, 2)):
        p = POLLICE if nome == "pollice" else DITA[nome]
        f = None
        for k in falangi:
            q = self.loc(P, f"{nome}_{k + 1}")
            L, r0, r1 = p["lung"][k], p["r"][k], p["r"][k + 1]
            y = np.array([0, .18, .4, L / 2, L - .4, L - .18, L])
            vita = 0.02 * np.sin(np.pi * y / L) ** 2                  # appena piu' sottile fra le giunture
            # dove due falangi si sovrappongono l'unione morbida gonfia di k/6: si toglie prima, o ogni giuntura fa un anello
            vita += .055 * ((k > 0) * np.exp(-(y / .3) ** 2) + (k < 2) * np.exp(-((L - y) / .3) ** 2))
            g = tubo(q, np.c_[y * 0, y, y * 0], r0 + (r1 - r0) * y / L - vita)
            if k < 2:       # cuscinetto palmare fra una piega e l'altra; testa della falange, che a dito piegato fa la nocca
                g = smin(g, ellissoide(q, (0, L + .02, .07), (.80 * r1, .85 * r1, .90 * r1)), .5)
                g = smin(g, ellissoide(q, (0, L * (.60 if k == 0 else .5), -0.27 * r1), (.76 * r1, .42 * L, .82 * r1)), .4)
            else:           # polpastrello pieno sotto, dorso appena piatto dove sta l'unghia
                g = smin(g, ellissoide(q, (0, L * .80, -0.20 * r1), (.93 * r1, 1.18 * r1, .93 * r1)), .35)
                g = smax(g, q[:, 2] - 0.80 * r1 - 0.10 * (L - q[:, 1]), .45)
            f = g if f is None else smin(f, g, 0.34)
        return f

    def dita(self, P, falangi=(0, 1, 2), quali=(0, 1, 2, 3)):
        """Le dita chieste, ognuna fermata contro le vicine."""
        serve = {j for i in quali for j in (i - 1, i, i + 1) if 0 <= j < 4}
        g = {j: self.dito(P, NOMI_DITA[j], falangi) for j in serve}
        out = []
        for i in quali:
            f = g[i]
            for j in (i - 1, i + 1):
                if j in g:
                    f = contatto(f, g[j], 0.004)
            out.append(f)
        return out

    def palmo(self, P):
        q = self.mano(P)
        f = None
        for n, x, r in (("mignolo", -1.35, 1.0), ("anulare", -0.5, 1.12), ("medio", .45, 1.14), ("indice", 1.3, 1.1)):
            b, a = np.array(DITA[n]["base"]), np.radians(DITA[n]["apre"])
            b = b + np.array([np.sin(a), np.cos(a), -.10]) * .75          # oltre la nocca: e' la pelle fra le dita
            g = tubo(q, [(x, 0.2, 0.0), (b[0] * .86, 3.0, 0.10), b], [1.25, r + .14, r - .20])
            f = g if f is None else smin(f, g, 1.3)
        # cuscino sotto le nocche, eminenza del mignolo
        f = smin(f, tubo(q, [(2.1, 5.3, -.52), (0.2, 5.55, -.55), (-2.2, 4.9, -.62)], [.86, .84, .80]), .9)
        f = smin(f, tubo(q, [(-1.15, 0.9, -.60), (-1.80, 2.7, -.68), (-2.30, 4.2, -.50)], [1.0, 1.12, .95]), 1.0)
        # conca del palmo
        f = smax(f, -ellissoide(q, (0.1, 3.3, -2.55), (1.5, 1.9, 1.35)), 1.0)
        # polso, che segue la mano
        return smin(f, ellissoide(q, (0, 0.0, 0), (2.25, 1.6, 1.80)), 1.0)

    def tenar(self, P):
        q = self.loc(P, "pollice_1")
        f = tubo(q, [(0.25, 0.25, -.35), (0.1, 1.5, -.42), (0, 2.7, -.12)], [1.12, 1.30, 1.0])
        # la pelle fra pollice e indice: un cordone teso fra i due, che segue entrambi
        a, b = self.punto("pollice_1", (0, 2.1, .1)), self.punto("mano", MANO[:3, :3] @ (2.0, 4.0, -.15) + POLSO)
        return smin(f, tubo(P, [a, (a + b) / 2, b], [.85, .62, .85]), 1.3)

    def avambraccio(self, P):
        q = self.loc(P, "avambraccio")
        L = np.linalg.norm(POLSO - GOMITO)
        q = q * [1 / 1.10, 1, 1.0]            # appena piu' largo che spesso
        return tubo(q, [(0, 0, 0), (0, 2.2, .05), (0, 5.0, .05), (0, 9.0, 0), (0, 12.0, 0), (0, L, 0)],
                    [2.16, 2.60, 2.74, 2.42, 2.13, 2.02])

    def braccio(self, P):
        q = self.loc(P, "braccio")
        return tubo(q, [(0, 0, 0), (0, 4.0, 0), (0, 9.0, 0), (0, 12.5, 0), (0, L_BRACCIO, 0)], [3.15, 3.02, 2.74, 2.46, 2.16])

    def coscia(self, P):
        q = self.loc(P, "coscia")
        return tubo(q, [(0, 0, 0), (0, 4.0, 0), (0, 9.0, 0), (0, 13.0, 0), (0, L_COSCIA, 0)], [4.55, 4.50, 4.12, 3.56, 3.00])

    def gamba(self, P):
        q, f = self.loc(P, "coscia"), self.coscia(P)
        f = smin(f, ellissoide(q, (0, L_COSCIA - .4, .55), (2.4, 2.4, 2.80)), 1.2)       # rotula, meta' della coscia...
        q = self.loc(P, "stinco")
        g = tubo(q, [(0, 0, 0), (0, 3.0, 0), (0, 7.0, 0), (0, 11.5, 0), (0, 15.0, 0), (0, L_STINCO + 1.5, 0)],
                 [2.98, 3.06, 3.10, 2.80, 2.45, 2.40])
        g = smin(g, ellissoide(q, (0, .5, .50), (2.3, 2.4, 2.70)), 1.2)                  # ...e meta' dello stinco
        g = smin(g, ellissoide(q, (.15, 5.4, -1.15), (2.75, 4.7, 2.55)), 1.6)            # polpaccio
        return smin(f, g, self.k_ginocchio)

    def busto(self, P):
        def m(osso):                                      # simmetrico: |x| smussato, senza cresta sulla mezzeria
            q = self.rip(P, osso)
            return np.c_[np.sqrt(q[:, 0] ** 2 + .05), q[:, 1:]]
        q = m("bacino")
        f = smin(ellissoide(q, (0, 1.1, 42.6), (8.8, 6.1, 7.0)), ellissoide(q, (3.6, 3.8, 39.9), (4.0, 3.9, 4.2)), 2.5)
        f = smin(f, ellissoide(m("colonna"), (0, .55, 49.0), (8.3, 6.5, 9.5)), 4.5)      # pancia di bambino
        q = m("petto")
        f = smin(f, ellissoide(q, (0, 1.2, 61.5), (8.4, 6.0, 12.0)), 4.5)
        f = smin(f, tubo(q, [(0, 1.4, 75.4), (5.2, 1.5, 72.0)], [3.1, 2.7]), 2.5)         # trapezio
        f = smin(f, tubo(m("clavicola"), [(2.5, 1.1, 70.2), SPALLA], [3.0, 2.9]), 2.5)
        return smin(f, tubo(m("collo"), [(0, 1.3, 72.0), (0, .85, 77.0), (0, .6, 78.6), (0, .45, 80.5)], [3.2, 2.95, 2.7, 2.1]), 1.8)

    def pelle_corpo(self, parte, s, inciso=0.0):
        """Come `pelle_mano`, per busto (0), braccio (1), gamba (2)."""
        n, gruppi = len(parte), [np.flatnonzero(parte == i) for i in range(3)]

        def f(P):
            volte, out = len(P) // n, np.empty(len(P))
            for i, g in enumerate(gruppi):
                if not len(g):
                    continue
                j = (g[None] + n * np.arange(volte)[:, None]).ravel()
                Q, sj = P[j], np.tile(s[g], volte)
                if i == 0:
                    v = smin(smin(self.busto(Q), self.braccio(Q), 3.4), self.gamba(Q), 2.2)
                else:
                    v = smin(self.braccio(Q), self.palmo_pieno(Q), self.k_gomito) if i == 1 else self.gamba(Q)
                    # lontano dalla radice il busto non conta: un gomito vicino al fianco non ci si fonde
                    lontano = gradino(sj, *((3.0, 8.0) if i == 1 else (5.0, 11.0)))
                    v = smin(v, self.busto(Q) + 8 * lontano, np.maximum((3.4 if i == 1 else 2.2) * (1 - lontano), 1e-3))
                out[j] = self.ferma(v, Q)
            return out
        return f

    def palmo_pieno(self, P):
        """Mano senza dita: palmo, polso, avambraccio, base del pollice."""
        f = smin(self.palmo(P), self.avambraccio(P), 1.2)
        return smin(f, self.tenar(P), 1.1)

    def pelle_mano(self, parte, s, inciso=0.0):
        """Funzione SDF per i vertici dati: ogni dito vede il palmo solo vicino alla radice, cosi' chiudendosi non ci si fonde.
        Accetta anche piu' copie in fila degli stessi vertici (il gradiente di geo valuta quattro punti alla volta)."""
        gruppi = [np.flatnonzero(parte == i) for i in range(6)]
        n = len(parte)
        inciso = np.broadcast_to(inciso, n)

        def f(P):
            volte = len(P) // n
            out = np.empty(len(P))
            for i, g in enumerate(gruppi):
                if not len(g):
                    continue
                j = (g[None] + n * np.arange(volte)[:, None]).ravel()
                Q, sj = P[j], np.tile(s[g], volte)
                pal = self.palmo_pieno(Q)
                if i == 0:
                    v = pal
                    for d in self.dita(Q, (0,)):
                        v = np.minimum(v, smin(pal, d, .50))
                    v = smin(v, self.dito(Q, "pollice", (0, 1)), .9)
                elif i < 5:
                    s0 = DITA[NOMI_DITA[i - 1]]["s0"]
                    d = self.dita(Q, quali=(i - 1,))[0]
                    lontano = gradino(sj, s0 + .2, s0 + 1.5)
                    d = np.where(lontano > .5, contatto(d, pal), d)
                    v = smin(d, pal + 4 * lontano, np.maximum(.50 * (1 - lontano), 1e-3))
                else:
                    d = self.dito(Q, "pollice")
                    lontano = gradino(sj, 2.9, 4.4)
                    ind = np.minimum(self.dito(Q, "indice"), self.dito(Q, "medio"))
                    d = np.where(lontano > .3, smax(d, .02 - ind, .06), d)         # cede solo lui, le dita stringono la corda
                    v = smin(d, pal + 4 * lontano, np.maximum(1.0 * (1 - lontano), 1e-3))
                out[j] = self.ferma(v + np.tile(inciso[g], volte), Q)
            return out
        return f

    def ferma(self, f, P):
        """Corda e seduta: la pelle si appoggia, non entra."""
        if self.corda is not None:
            x, y, r = self.corda
            f = smax(f, r - np.hypot(P[:, 0] - x, P[:, 1] - y), .05)
        if self.seduta is not None:                       # (centro, mezze misure): la carne poggia sulla faccia di sopra
            d = np.abs(P - self.seduta[0]) - self.seduta[1]
            f = smax(f, -(np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0)), .10)
        return f


# --- topologia ------------------------------------------------------------------------------------
DK, DM, DV = 8, 6, 2                     # facce di un dito in larghezza e spessore, facce fra un dito e l'altro
RIGHE, R_DITO, R_POLLICE = 24, 40, 28    # righe del palmo, anelli delle dita e del pollice
FORO = (4, 4 + DK)                       # righe da cui nasce il pollice
LARGO = 4 * DK + 3 * DV
GIRO = 2 * (LARGO + DM)                  # vertici attorno al polso e a tutto il braccio


def scocca(occ):
    """Facce esterne di un insieme di celle: vertici interi e quad orientati verso l'esterno."""
    o, F = np.pad(occ, 1), []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (1, -1):
            q = np.repeat(np.argwhere(o & ~np.roll(o, -s, a))[:, None] - 1, 4, 1)
            q[:, :, a] += s > 0
            q[:, 1:3, b] += 1
            q[:, 2:, c] += 1
            F.append(q if s > 0 else q[:, ::-1])
    V, inv = np.unique(np.concatenate(F).reshape(-1, 3), axis=0, return_inverse=True)
    return V, inv.reshape(-1, 4)


def perimetro(x, z, k, m):
    """Posizione lungo il bordo di una sezione k x m, dal centro del lato x=k girando verso z=m."""
    p = np.where(z >= m, m / 2 + k - x, np.where(x <= 0, m / 2 + k + m - z, np.where(z <= 0, m * 1.5 + k + x, z - m / 2)))
    return p % (2 * (k + m))


def _anelli(p, n):
    """Ascisse degli anelli da s0 al centro del polpastrello, fitti alle due giunture; poi angoli polari della punta."""
    L = np.cumsum(p["lung"])
    s = np.linspace(p["s0"], L[2], 400)
    dens = 1 + 1.3 * campana(s - L[0], .38) + 1.3 * campana(s - L[1], .36) + .4 * gradino(s, L[1], L[2])
    c = np.r_[0, np.cumsum(dens[1:] + dens[:-1])]
    return np.interp(np.linspace(0, c[-1], n), c, s)


def _asse_dito(nome, s):
    """Punto e terna (mano) alla distanza s dalla nocca: alle giunture la sezione sta sul piano bisettore."""
    p = POLLICE if nome == "pollice" else DITA[nome]
    L = np.r_[0, np.cumsum(p["lung"])]
    J = np.array([OSSA_MANO[f"{nome}_1"][0]] + [OSSA_MANO[f"{nome}_{k}"][1] for k in (1, 2, 3)])
    C = np.stack([np.interp(s, L, J[:, i]) for i in range(3)], 1)
    B = [OSSA_MANO[f"{nome}_{k}"][3] for k in (1, 2, 3)]
    w1, w2 = gradino(s, L[1] - .5, L[1] + .5)[:, None, None], gradino(s, L[2] - .45, L[2] + .45)[:, None, None]
    T = B[0] + (B[1] - B[0]) * w1 + (B[2] - B[1]) * w2
    return C, T / np.linalg.norm(T, axis=2, keepdims=True)


def costruisci_mano(forma):
    """Mesh della mano nel mondo. Restituisce V, F e gli attributi per vertice: parte (0 palmo, 1-4 dita, 5 pollice),
    s (cm dalla nocca), giro (angolo della sezione), riga; piu' l'anello del polso."""
    occ = np.zeros((LARGO + R_POLLICE, RIGHE + R_DITO, DM), bool)
    occ[:LARGO, :RIGHE] = True
    for i in range(4):
        occ[i * (DK + DV):i * (DK + DV) + DK, RIGHE:] = True
    occ[LARGO:, FORO[0]:FORO[1]] = True
    G, F = scocca(occ)
    F = F[~(G[F][:, :, 1] == 0).all(1)]                 # il polso resta aperto
    G, F, _ = compatta(G, F)
    x, y, z = G.T
    n = len(G)
    parte, s, giro = np.zeros(n, int), np.zeros(n), np.zeros(n)
    V = np.zeros((n, 3))
    R, o = MANO[:3, :3], MANO[:3, 3]

    for i, nome in enumerate(NOMI_DITA):
        pol = nome == "pollice"
        p = POLLICE if pol else DITA[nome]
        x0 = i * (DK + DV)
        if pol:
            io = np.flatnonzero((x >= LARGO) & (y >= FORO[0]) & (y <= FORO[1]))
            io = io[(x[io] > LARGO) | (y[io] == FORO[0]) | (y[io] == FORO[1]) | (z[io] == 0) | (z[io] == DM)]
            a, b, r, nr = y[io] - FORO[0], z[io], x[io] - LARGO, R_POLLICE
        else:
            io = np.flatnonzero((y >= RIGHE) & (x >= x0) & (x <= x0 + DK))
            a, b, r, nr = x[io] - x0, z[io], y[io] - RIGHE, R_DITO
        u, v = (a - DK / 2) / (DK / 2), (b - DM / 2) / (DM / 2)
        rho = np.maximum(np.maximum(np.abs(u), np.abs(v)), 1e-9)       # 1 sul bordo, 0 al centro del tappo
        pp = perimetro(np.round(DK / 2 + u / rho * DK / 2, 9), np.round(DM / 2 + v / rho * DM / 2, 9), DK, DM)
        th = 2 * np.pi * pp / (2 * (DK + DM))
        np_ = 7                                   # anelli sulla calotta
        asc = _anelli(p, nr - np_ + 1)
        pol_r = np.r_[np.full(nr - np_ + 1, 90.0), np.linspace(90, 40, np_ + 1)[1:]]      # angolo dall'asse
        S = np.r_[asc, np.full(np_, asc[-1])]
        C, T = _asse_dito(nome, S[r])
        ang = np.radians(np.where(r == nr, pol_r[r] * np.where(rho > 1e-6, rho, 0), pol_r[r]))
        lato = -T[:, 0] if pol else T[:, 0]       # nel pollice il reticolo gira al contrario
        D = (np.cos(th)[:, None] * lato + np.sin(th)[:, None] * T[:, 2]) * np.sin(ang)[:, None] + T[:, 1] * np.cos(ang)[:, None]
        C, D = C @ R.T + o, D @ R.T
        V[io] = C + lancia(lambda P: forma.dito(P, nome), C, D, 0.3)[:, None] * D
        parte[io], giro[io] = i + 1, th
        s[io] = S[r] + (p["r"][3] * np.cos(ang)) * (ang < np.pi / 2 - 1e-6)
        if pol:
            anello = r
        else:
            anello = r
        riga_dito = anello
        if i == 0:
            righe = np.zeros(n, int)
        righe[io] = riga_dito

    palmo = np.flatnonzero(parte == 0)
    # fra due dita: a meta' strada fra i fianchi che si guardano
    idx = {tuple(g): k for k, g in enumerate(G)}
    for k in palmo[y[palmo] == RIGHE]:
        c = (x[k] // (DK + DV)) * (DK + DV) + DK
        V[k] = (V[idx[c, RIGHE, z[k]]] + V[idx[c + DV, RIGHE, z[k]]]) / 2
    # il resto del palmo: dal giro del polso alla fila delle dita
    dentro = palmo[y[palmo] < RIGHE]
    pp = perimetro(x[dentro], z[dentro], LARGO, DM)
    th = 2 * np.pi * pp / GIRO
    giro[dentro] = th
    polso = np.stack([2.25 * np.cos(th), np.zeros(len(th)), 1.95 * np.sin(th)], 1) @ R.T + o
    fronte = V[[idx[a, RIGHE, c] for a, c in zip(x[dentro], z[dentro])]]
    t = (y[dentro] / RIGHE)[:, None]
    V[dentro] = polso + (fronte - polso) * t
    bordo = np.flatnonzero(y == 0)
    ordine = np.argsort(perimetro(x[bordo], z[bordo], LARGO, DM))
    return dict(V=V, F=F, parte=parte, s=s, giro=giro, riga=np.where(parte > 0, righe, y - RIGHE), polso=bordo[ordine], G=G)


TA, TB, TC = 17, 26, 52            # scatola del mezzo busto: facce davanti, di fianco, in altezza fino al collo
FORO_B = (2, 24, 24, 46)           # riquadro (y, z) sul fianco da cui esce il braccio: 22 + 22, meta' del giro
FORO_G = (1, 17, 1, 25)            # riquadro (x, y) sotto, da cui esce la gamba
GIRO_G = 2 * (16 + 24)
ASCELLA = np.array([9.5, 1.2, 63.0])


def _tubo_corpo(sdf, tratti, stazioni, n):
    """Anelli lungo due ossa in fila: sezione sul piano bisettore alla giuntura. tratti: ((osso, lunghezza), (osso, lunghezza))."""
    (a, La), (b, _) = tratti
    A, B = OSSA[a], OSSA[b]
    s = np.asarray(stazioni, float)
    w = gradino(s - La, -2.5, 2.5)[:, None, None]
    C = np.where((s < La)[:, None], A[0] + s[:, None] * A[3][1], B[0] + (s - La)[:, None] * B[3][1])
    T = A[3] + (B[3] - A[3]) * w
    T = T / np.linalg.norm(T, axis=2, keepdims=True)
    th = 2 * np.pi * np.arange(n) / n
    D = np.cos(th)[None, :, None] * T[:, None, 0] + np.sin(th)[None, :, None] * T[:, None, 2]
    O = np.repeat(C, n, 0)
    D = D.reshape(-1, 3)
    return O + lancia(sdf, O, D, 1.0)[:, None] * D


def _stazioni(a, b, n, giunture):
    s = np.linspace(a, b, 600)
    dens = 1 + sum(1.4 * campana(s - g, 2.0) for g in giunture)
    c = np.r_[0, np.cumsum(dens[1:] + dens[:-1])]
    return np.interp(np.linspace(0, c[-1], n), c, s)


def costruisci_pelle(forma):
    """Mezza pelle in un pezzo solo, mano compresa. V, F e attributi; `mano` = quanti vertici in testa sono della mano."""
    m = costruisci_mano(forma)
    m["V"] = avvolgi(forma, m)
    nm = len(m["V"])
    pezzi_V, pezzi_F = [m["V"]], [m["F"]]
    n = nm

    # busto: scatola aperta sulla mezzeria e in alto
    occ = np.ones((TA, TB, TC), bool)
    G, F = scocca(occ)
    Q = G[F]
    y0, y1, z0, z1 = FORO_B
    x0, x1, yy0, yy1 = FORO_G
    c = Q.mean(1)
    via = (Q[..., 0] == 0).all(1) | (Q[..., 2] == TC).all(1)
    via |= (Q[..., 0] == TA).all(1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    via |= (Q[..., 2] == 0).all(1) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > yy0) & (c[:, 1] < yy1)
    G, F, _ = compatta(G, F[~via])
    x, y, z = G.T
    # giro del busto: dalla mezzeria davanti (-90 gradi) alla mezzeria dietro
    p = np.where(y == 0, x, np.where(x == TA, TA + y, 2 * TA + TB - x)) / (2 * TA + TB)
    a = np.pi * (p - .5)
    quota = np.interp(z, [0, 24, 35, 46, TC], [37.5, 63.5, 68.5, 72.5, 79.6])
    alza = np.radians(np.interp(z, [0, 40, 47, 49, TC], [0, 0, 28, 20, 0]))
    O = np.c_[np.zeros(len(G)), np.interp(quota, [37, 70, 79], [1.2, 1.3, .7]), quota]
    D = np.c_[np.cos(a) * np.cos(alza), np.sin(a) * np.cos(alza), np.sin(alza)]
    V = O + lancia(forma.busto, O, D, 1.0)[:, None] * D
    fondo = (z == 0) & (x < TA) & (y > 0) & (y < TB)
    V[fondo] = np.c_[x[fondo] / TA * 8.0, 1.2 + (y[fondo] / TB - .5) * 10, np.full(fondo.sum(), 36.0)]
    pezzi_V.append(V)
    pezzi_F.append(F + n)
    ib = np.flatnonzero((x == TA) & (y >= y0) & (y <= y1) & (z >= z0) & (z <= z1))
    ib = ib[np.argsort(perimetro((y1 - y[ib]), z[ib] - z0, y1 - y0, z1 - z0))] + n       # da davanti verso l'alto
    ig = np.flatnonzero((z == 0) & (x >= x0) & (x <= x1) & (y >= yy0) & (y <= yy1))
    ig = ig[np.argsort(perimetro(x1 - x[ig], yy1 - y[ig], x1 - x0, yy1 - yy0))] + n     # dall'interno coscia verso il davanti
    mezzeria = np.flatnonzero(x == 0) + n
    n += len(V)

    # braccio: dalla spalla al polso, poi cucito alla mano
    sb = _stazioni(5.6, L_BRACCIO + L_AVAMBRACCIO - .35, 58, (L_BRACCIO, L_BRACCIO + L_AVAMBRACCIO))
    Vb = _tubo_corpo(lambda P: smin(forma.braccio(P), forma.avambraccio(P), 1.3), (("braccio", L_BRACCIO), ("avambraccio", 0)), sb, GIRO)
    I = n + np.arange(len(Vb)).reshape(-1, GIRO)
    pezzi_V.append(Vb)
    giri = [ib, *I, m["polso"]]
    pezzi_F += [np.stack([a, b, np.roll(b, -1), np.roll(a, -1)], 1) for a, b in zip(giri[:-1], giri[1:])]
    n += len(Vb)
    # gamba: finisce dentro la scarpa
    fine = L_COSCIA + L_STINCO + 1.0
    sg = _stazioni(4.6, fine, 56, (L_COSCIA,))
    Vg = _tubo_corpo(forma.gamba, (("coscia", L_COSCIA), ("stinco", 0)), sg, GIRO_G).reshape(-1, GIRO_G, 3)
    centro = Vg[-1].mean(0)
    tappo = [centro + (Vg[-1] - centro) * k + OSSA["stinco"][3][1] * h for k, h in ((.93, .5), (.75, .95), (.45, 1.15), (.15, 1.2))]
    Vg = np.concatenate([Vg, tappo]).reshape(-1, 3)
    J = n + np.arange(len(Vg)).reshape(-1, GIRO_G)
    pezzi_V.append(Vg)
    giri = [ig, *J]
    pezzi_F += [np.stack([a, b, np.roll(b, -1), np.roll(a, -1)], 1) for a, b in zip(giri[:-1], giri[1:])]
    n += len(Vg)

    V, F = np.vstack(pezzi_V), np.vstack(pezzi_F)
    parte = np.zeros(n, int)                    # 0 busto, 1 braccio, 2 gamba, 10+ mano
    s, giro = np.zeros(n), np.zeros(n)
    parte[:nm] = 10 + m["parte"]
    s[:nm], giro[:nm] = m["s"], m["giro"]
    parte[I], s[I], giro[I] = 1, sb[:, None], 2 * np.pi * np.arange(GIRO) / GIRO
    parte[J] = 2
    s[J], giro[J] = np.r_[sg, np.full(4, fine)][:, None], 2 * np.pi * np.arange(GIRO_G) / GIRO_G
    # i fori del busto partono gia' attorno alla radice di braccio e gamba
    V[ib], V[ig] = Vb[:GIRO] - 1.3 * OSSA["braccio"][3][1], Vg[:GIRO_G] - 1.3 * OSSA["coscia"][3][1]
    # il busto si adagia; braccia e gambe restano ad anelli tranne vicino alla radice e al polso
    E = spigoli(F)
    liberi = parte == 0
    liberi[nm + np.flatnonzero(z == TC)] = False
    liberi[I[:7]] = liberi[J[:8]] = True
    V = distendi(V, E, np.isin(np.arange(n), np.flatnonzero(fondo) + nm), 200)
    V = distendi(V, E, liberi & ~np.isin(np.arange(n), np.r_[ib, ig]), 60)
    V[mezzeria, 0] = 0
    liberi[I[-5:]] = True
    liberi[m["polso"]] = True
    k = np.flatnonzero(liberi)
    muove = forma.pelle_corpo(np.where(parte[k] >= 10, 1, parte[k]), s[k] + 30 * (parte[k] >= 10))
    V[k] = proietta(muove, V[k], 8)
    for _ in range(30):
        V[mezzeria, 0] = 0                      # il bordo resta sul piano di simmetria
        V = rilassa(muove, V, E, liberi, 10)
    V[mezzeria, 0] = 0
    # sotto l'ascella la forma e' una fessura: la pelle prima si tende fra braccio e fianco, poi torna sulla forma
    ascella = (np.linalg.norm(V - ASCELLA, axis=1) < 3.8) & (parte < 2)
    V = tendi(V, E, ascella)
    spalla = ascella | (np.linalg.norm(V - SPALLA - [-.5, 0, -1.5], axis=1) < 8.0) & (parte < 2)
    for _ in range(3):
        spalla[E[spalla[E].any(1)]] = True
    spalla &= (parte < 2) & (V[:, 2] < 76)
    k = np.flatnonzero(spalla)
    V = modella_spalla(forma.pelle_corpo(parte[k], s[k]), V, E, spalla, mezzeria)
    m2 = dict(ascella=ascella, spalla=spalla, F=F, parte=parte, s=s, giro=giro, mano=nm, mezzeria=mezzeria, anelli_braccio=I, anelli_gamba=J, polso=m["polso"], m=m)
    return V, m2


def distendi(V, E, liberi, giri):
    """Laplaciano semplice, per la bozza."""
    V, n = V.copy(), len(V)
    grado = np.maximum(np.bincount(E.ravel(), minlength=n), 1)[:, None]
    for _ in range(giri):
        S = np.stack([np.bincount(E[:, 0], V[E[:, 1], j], n) + np.bincount(E[:, 1], V[E[:, 0], j], n) for j in range(3)], 1) / grado
        V[liberi] = S[liberi]
    return V


def tendi(V, E, dove):
    """Membrana tesa fra i vertici attorno, raccordata al resto."""
    V, attorno = distendi(V, E, dove, 150), dove.copy()
    for _ in range(7):
        attorno[E[attorno[E].any(1)]] = True
    return distendi(V, E, attorno, 45)


def modella_spalla(f, V, E, spalla, mezzeria):
    """Riporta la spalla sulla forma, poi la ammorbidisce: la testa dell'omero non deve bucare la felpa."""
    k = np.flatnonzero(spalla)
    for _ in range(12):
        V = rilassa(f, V, E, spalla, 5, .5)
        V[mezzeria, 0] = 0
    V[k] = proietta(f, V[k], 4)
    V = distendi(V, E, spalla, 7)
    V[mezzeria, 0] = 0
    return V


def avvolgi(forma, m, giri=80):
    """Porta la bozza sulla SDF e uniforma i quad dove i pezzi si incontrano; le dita tengono i loro anelli."""
    f = lambda i: forma.pelle_mano(m["parte"][i], m["s"][i])
    liberi = (m["parte"] == 0) | (m["riga"] < np.where(m["parte"] == 5, 9, 4))
    liberi[m["polso"]] = False
    E, tutti = spigoli(m["F"]), np.arange(len(m["V"]))
    V = proietta(f(tutti), distendi(m["V"], E, liberi, 25), 6)
    V = rilassa(f(np.flatnonzero(liberi)), V, E, liberi, giri)
    return proietta(f(tutti), V, 2)


# --- pieghe e unghie ------------------------------------------------------------------------------
LINEE_PALMO = (                # x, y nella mano: vita, testa, cuore
    [(2.75, 4.05), (1.75, 3.75), (0.85, 2.95), (0.35, 1.9), (0.25, 0.9)],
    [(2.75, 4.20), (1.4, 4.00), (-0.2, 3.35), (-1.7, 2.6)],
    [(1.55, 5.35), (0.6, 4.85), (-0.9, 4.45), (-2.95, 4.15)])


def pieghe(m, V):
    """Profondita' delle pieghe per vertice, in cm: (dal lato del palmo, dal lato del dorso, letto delle unghie)."""
    dentro, fuori, letto = np.zeros(len(V)), np.zeros(len(V)), np.zeros(len(V))
    sotto = gradino(-np.sin(m["giro"]), -.15, .55)
    sopra = gradino(np.sin(m["giro"]), .15, .75)
    for i, nome in enumerate(NOMI_DITA):
        io = m["parte"] == i + 1
        L, s = np.cumsum((POLLICE if i == 4 else DITA[nome])["lung"]), m["s"]
        for k, prof in ((0, .060), (1, .045)):
            dentro += io * sotto * prof * campana(s - L[k], .11)
            for d in (-.24, 0, .24) if k == 0 else (-.11, .11):
                fuori += io * sopra * (.045 if k == 0 else .028) * campana(s - L[k] - d, .085)
        q = Forma().loc(V, f"{nome}_3")
        rho = _bordo_unghia(nome, q)
        su = io * (q[:, 2] > 0) * (m["s"] > L[1] + .2)
        letto += su * (.045 * campana(rho - 1.0, .16) - .022 * campana(rho - 1.42, .22) * (q[:, 1] < _unghia(nome)[1] + .1))
    q = Forma().mano(V)
    pal = (m["parte"] == 0) * gradino(-q[:, 2], .2, .8)
    for l in LINEE_PALMO:
        c = curva(l, 60)
        t = np.linspace(0, 1, 60)
        d = np.linalg.norm(q[:, None, :2] - c[None], axis=2)
        dentro += pal * .055 * campana(d.min(1), .15) * np.sin(np.pi * np.clip(t[d.argmin(1)], .06, .94)) ** .5
    # fossette al posto delle nocche: e' la mano di un bambino
    for nome, d in DITA.items():
        r = np.hypot(q[:, 0] - d["base"][0], q[:, 1] - d["base"][1] - .15)
        fuori += (m["parte"] == 0) * gradino(q[:, 2], .2, .7) * .045 * campana(r, .42)
    return dentro, fuori, letto


def _unghia(nome):
    """Mezza larghezza, centro e mezza lunghezza dell'unghia lungo l'ultima falange."""
    p = POLLICE if nome == "pollice" else DITA[nome]
    r = p["r"][3]
    return .68 * r, p["lung"][2] - .22 * r, .66 * r


def _bordo_unghia(nome, q):
    a, c, b = _unghia(nome)
    return ((np.abs(q[:, 0]) / a) ** 2.3 + (np.abs(q[:, 1] - c) / b) ** 2.3) ** (1 / 2.3)


def unghie(forma):
    """Lamine separate, appena sopra la pelle e con il bordo infilato nel suo letto. V, F, indice dell'osso."""
    k = 15
    t = np.linspace(-1, 1, k)
    u, v = (x.ravel() for x in np.meshgrid(t, t, indexing="ij"))
    anello = np.maximum(np.abs(u), np.abs(v))
    # quadrato -> superellisse di grado 2,3, con l'ultimo giro ripiegato in giu'
    scala = np.where(anello > 0, anello / np.maximum((np.abs(u) ** 2.3 + np.abs(v) ** 2.3) ** (1 / 2.3), 1e-9), 0)
    bordo = anello > .99
    scala = scala * np.where(bordo, .99, 1)
    idx = np.arange(k * k).reshape(k, k)
    F0 = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    Vt, Ft, osso = [], [], []
    for nome in NOMI_DITA:
        a, c, b = _unghia(nome)
        o, _, _, B = OSSA[f"{nome}_3"]
        q = np.stack([u * scala * a, c + v * scala * b, np.full(k * k, 2.0)], 1)
        P = o + q @ B
        D = np.tile(-B[2], (len(P), 1))
        P = P + lancia(lambda X: -forma.dito(X, nome), P, D, 0.0)[:, None] * D
        # verso la punta la lamina resta piu' dritta del polpastrello e si stacca appena
        h = np.where(bordo, -.06, .012 + .022 * (1 - np.minimum(anello, .9) ** 4)) + .035 * gradino(v, .1, 1.0) * ~bordo
        Vt.append(P + h[:, None] * B[2])
        Ft.append(F0 + len(Ft) * k * k)
        osso += [IO[f"{nome}_3"]] * (k * k)
    return np.vstack(Vt), np.vstack(Ft), np.array(osso)


# --- pesi -----------------------------------------------------------------------------------------
NOMI = list(OSSA)
IO = {n: i for i, n in enumerate(NOMI)}


def pesi_mano(m, V):
    """Pesi analitici dalla posizione lungo le ossa, poi stemperati dove i territori si incontrano."""
    W = np.zeros((len(V), len(NOMI)))
    r = Forma()
    libero = np.ones(len(V))                    # quota ancora della mano
    peso_x = []
    for nome in DITA:
        q = r.loc(V, nome + "_1")
        peso_x.append(campana(q[:, 0], 0.85) + 1e-9)
    peso_x = np.array(peso_x) / np.sum(peso_x, 0)
    for i, nome in enumerate(DITA):
        L, r0 = np.cumsum(DITA[nome]["lung"]), DITA[nome]["r"][0]
        q = r.loc(V, nome + "_1")
        # la piega del palmo sta piu' avanti della nocca
        c = 0.55 - 0.55 * np.clip(q[:, 2] / r0, -1, 1)
        w1 = gradino(q[:, 1] - c, -.9, .9) * np.where(m["parte"] == i + 1, 1, np.where(m["parte"] == 0, peso_x[i], 0))
        s = np.where(m["parte"] == i + 1, m["s"], 0)
        # dal lato interno la pelle si accorcia: raccordo piu' largo, altrimenti gli anelli si scavalcano
        h = 1 + .55 * gradino(-np.sin(m["giro"]), -.3, .6)
        w2, w3 = gradino((s - L[0]) / h, -.55, .55), gradino((s - L[1]) / h, -.48, .48)
        for k, w in enumerate((w1 * (1 - w2), w1 * w2 * (1 - w3), w1 * w2 * w3)):
            W[:, IO[f"{nome}_{k + 1}"]] = w
        libero -= w1
    q = r.loc(V, "pollice_1")
    L = np.cumsum(POLLICE["lung"])
    dal = np.hypot(q[:, 0], q[:, 2])
    w1 = np.where(m["parte"] == 5, gradino(m["s"], .3, 2.2), 0)
    w1 = np.maximum(w1, gradino(q[:, 1], -.4, 1.8) * (1 - gradino(dal, 1.1, 3.0))) * np.where((m["parte"] == 0) | (m["parte"] == 5), 1, 0)
    s = np.where(m["parte"] == 5, m["s"], 0)
    h = 1 + .4 * gradino(-np.sin(m["giro"]), -.3, .6)
    w2, w3 = gradino((s - L[0]) / h, -.65, .65), gradino((s - L[1]) / h, -.55, .55)
    W[:, IO["mano"]] = np.maximum(libero, 0)
    W *= (1 - w1)[:, None]
    for k, w in enumerate((w1 * (1 - w2), w1 * w2 * (1 - w3), w1 * w2 * w3)):
        W[:, IO[f"pollice_{k + 1}"]] = w
    return stempera(W, m["F"], (m["parte"] == 0) | (m["riga"] < 3), 12)


def pesi(V, m):
    """Pesi di tutta la meta' sinistra. Sulla mezzeria contano solo le ossa centrali, cosi' resta nel piano."""
    W, r, parte, s, giro = np.zeros((len(V), len(NOMI))), Forma(), m["parte"], m["s"], m["giro"]
    nm = m["mano"]
    x, _, z = V.T
    su = [gradino(z, 42, 50), gradino(z, 51, 61), gradino(z, 72.5, 77)]
    W[:, IO["bacino"]] = 1 - su[0]
    W[:, IO["colonna"]] = su[0] * (1 - su[1])
    W[:, IO["petto"]] = su[1] * (1 - su[2])
    W[:, IO["collo"]] = su[2]

    def sopra(osso, w):           # il nuovo osso prende la quota w, il resto si riduce in proporzione
        W[:] *= (1 - w)[:, None]
        W[:, IO[osso]] += w
    busto = parte == 0
    sopra("clavicola", np.where(busto, gradino(x, 2.5, 8) * gradino(z, 63, 69) * (1 - su[2]), (parte == 1) | (parte >= 10)))
    q = r.loc(V, "braccio")
    vicino = 1 - gradino(np.hypot(q[:, 0], q[:, 2]), 3.4, 6.0)
    sopra("braccio", np.where(parte >= 10, 1, np.where(parte == 1, 1, busto * vicino) * gradino(q[:, 1], -2.0, 5.0)))
    t = np.where(parte == 1, s, np.where(parte >= 10, 99, 0))
    sopra("avambraccio", gradino((t - L_BRACCIO) / (1 + gradino(np.cos(giro), -.2, .6)), -3.0, 3.0))
    t[:nm] = L_BRACCIO + L_AVAMBRACCIO + r.mano(V[:nm])[:, 1]
    sopra("torsione", np.clip((t - L_BRACCIO - 1.5) / (L_AVAMBRACCIO - 1.5), 0, 1))
    sopra("mano", gradino(t - L_BRACCIO - L_AVAMBRACCIO, -2.6, 1.6))
    q = r.loc(V, "coscia")
    vicino = (1 - gradino(np.hypot(q[:, 0], q[:, 2]), 4.6, 7.5)) * gradino(x, .3, 2.5)
    sopra("coscia", np.where(parte == 2, 1, busto * vicino) * gradino(q[:, 1], -3.0, 5.0))
    t = np.where(parte == 2, s, 0)
    sopra("stinco", gradino((t - L_COSCIA) / (1 + gradino(-np.sin(giro), -.2, .6)), -3.2, 3.2))
    sopra("piede", gradino(t - L_COSCIA - L_STINCO, -3.0, 1.0))
    # dentro la mano la quota della mano si divide con le dita
    Wm = pesi_mano(m["m"], V[:nm])
    W[:nm] = W[:nm] * (1 - (1 - Wm[:, IO["mano"]]))[:, None]
    dita = [IO[f"{d}_{k}"] for d in NOMI_DITA for k in (1, 2, 3)]
    W[:nm, dita] = Wm[:, dita]
    dove = busto.copy()
    dove[m["anelli_braccio"][:8]] = dove[m["anelli_gamba"][:10]] = True
    dove[m["mezzeria"]] = False
    return stempera(W, m["F"], dove, 20)


def stempera(W, F, dove, giri):
    E, n = spigoli(F), len(W)
    grado = np.maximum(np.bincount(E.ravel(), minlength=n), 1)[:, None]
    usati = np.flatnonzero(W.any(0))
    for _ in range(giri):
        for j in usati:
            S = (np.bincount(E[:, 0], W[E[:, 1], j], n) + np.bincount(E[:, 1], W[E[:, 0], j], n)) / grado[:, 0]
            W[dove, j] = (W[dove, j] + S[dove]) / 2
    # quattro ossa per vertice, come si aspettano i motori
    W[W < np.sort(W, 1)[:, -4][:, None]] = 0
    W[W < 0.002] = 0
    return W / W.sum(1, keepdims=True)


# --- pose -----------------------------------------------------------------------------------------
def muovi(posa, radice=None):
    """posa: {osso: (flessione, apertura, torsione)} in gradi attorno agli assi dell'osso, oppure una matrice 3x3 nel
    mondo a riposo. Restituisce {osso: 4x4 riposo -> posa}."""
    D = {}
    for n, (a, _, padre, B) in OSSA.items():
        R = posa.get(n, (0, 0, 0))
        if not (isinstance(R, np.ndarray) and R.ndim == 2):
            R = _rot(B[2], R[1]) @ _rot(-B[0], R[0]) @ _rot(B[1], R[2])
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = R, a - R @ a
        D[n] = (D[padre] if padre else np.eye(4) if radice is None else radice) @ M
    return D


def _quat(R):
    """Quaternione (w, x, y, z) da matrice di rotazione, ramo stabile."""
    k = np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0],
                  [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0],
                  [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], np.trace(R)]]) / 3
    v = np.linalg.eigh(k)[1][:, -1]
    return v[[3, 0, 1, 2]]


def _qp(a, b):
    w = a[..., :1] * b[..., :1] - (a[..., 1:] * b[..., 1:]).sum(-1, keepdims=True)
    return np.concatenate([w, a[..., :1] * b[..., 1:] + b[..., :1] * a[..., 1:] + np.cross(a[..., 1:], b[..., 1:])], -1)


def pelle(W, D):
    """Trasformazione rigida di ogni vertice con quaternioni duali, la stessa di «Preserve Volume» in Blender: (R, t)."""
    q = np.array([_quat(D[n][:3, :3]) for n in NOMI])
    t = np.array([D[n][:3, 3] for n in NOMI])
    d = _qp(np.c_[np.zeros(len(t)), t], q) / 2
    perno = W.argmax(1)                                     # stesso emisfero dell'osso che pesa di piu'
    segno = np.where(q[perno] @ q.T < 0, -1.0, 1.0)
    Q, T = (W * segno) @ q, (W * segno) @ d
    n = np.linalg.norm(Q, axis=1, keepdims=True)
    Q, T = Q / n, T / n
    T = T - Q * (Q * T).sum(1, keepdims=True)
    w, x, y, z = Q.T
    R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
                  2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                  2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
    return R, 2 * _qp(T, Q * [1, -1, -1, -1])[:, 1:]


# --- presa ----------------------------------------------------------------------------------------
CORDA_R = 1.07                 # cm: inviluppo dei trefoli
# corda nella mano: punto sull'asse e direzione (verso il pollice). Attraversa il palmo in diagonale, come in una presa vera
PRESA = dict(punto=(0.0, 4.35, -2.62), obliqua=29.0, sprofonda=0.10)


def _distanza_retta(P, c, u):
    v = P - c
    return np.linalg.norm(v - (v @ u)[..., None] * u, axis=-1)


def presa(m, V):
    """Flessione di ogni falange finche' tocca la corda, a partire dalla nocca. Restituisce posa e corda (mondo a riposo)."""
    R = MANO[:3, :3]
    a = np.radians(PRESA["obliqua"])
    c, u = R @ np.array(PRESA["punto"]) + POLSO, R @ np.array([np.cos(a), np.sin(a), 0])
    posa = {}
    for i, nome in enumerate(DITA):
        L = np.r_[0, np.cumsum(DITA[nome]["lung"])]
        for k in range(3):
            v = V[(m["parte"] == i + 1) & (m["s"] > L[k] + (.9 if k == 0 else .35)) & (m["s"] < L[k + 1] + (1 if k == 2 else -.35))]
            osso = f"{nome}_{k + 1}"

            def d(g):
                D = muovi({**posa, osso: (g, 0, 0)})[osso]
                return _distanza_retta(v @ D[:3, :3].T + D[:3, 3], c, u).min() - CORDA_R + PRESA["sprofonda"]
            # il primo angolo a cui tocca, poi bisezione
            gradi = np.arange(0, (95, 105, 75)[k] + 1, 3.0)
            val = np.array([d(g) for g in gradi])
            j = np.flatnonzero(val <= 0)
            j = j[0] if len(j) else val.argmin()
            if j and val[j] <= 0:
                lo, hi = gradi[j - 1], gradi[j]
                for _ in range(12):
                    g = (lo + hi) / 2
                    lo, hi = (g, hi) if d(g) > 0 else (lo, g)
                gradi[j] = hi
            posa[osso] = (float(gradi[j]), 0, 0)
    posa.update(_pollice_in_presa(m, V, posa, c, u))
    return posa, (c, u)


def _pollice_in_presa(m, V, posa, c, u):
    """Il pollice si chiude dal lato opposto: polpastrello sulla corda, di traverso, senza entrare nelle altre dita.
    Ricerca casuale a passo decrescente su cinque angoli: il seme fisso la rende ripetibile."""
    f, L = Forma(muovi(posa)), np.cumsum(POLLICE["lung"])
    io = np.flatnonzero(m["parte"] == 5)
    s = m["s"][io]
    falange = np.digitize(s, L[:2])
    lo, hi = np.array([-15, -40, -45, 0, 0]), np.array([50, 40, 45, 55, 65])
    ossa = ("pollice_1", "pollice_2", "pollice_3")

    def costo(a):
        p = dict(zip(ossa, ((a[0], a[1], a[2]), (a[3], 0, 0), (a[4], 0, 0))))
        D = muovi(p)
        P = np.empty((len(io), 3))
        for k, o in enumerate(ossa):
            P[falange == k] = V[io[falange == k]] @ D[o][:3, :3].T + D[o][:3, 3]
        d = _distanza_retta(P, c, u) - CORDA_R
        punta, mezzo = d[s > L[1] + .5].min(), d[falange == 1].min()
        dito = np.minimum(np.minimum(f.dito(P, "indice"), f.dito(P, "medio")), 1)
        T = OSSA["pollice_3"][3] @ D["pollice_3"][:3, :3].T
        q = P[s > L[1] + .8].mean(0) - c
        verso_corda = _versore((q @ u) * u - q)
        davanti = -verso_corda @ MANO[:3, 2]                   # il pollice sta dalla parte opposta al palmo
        return (60 * (punta + PRESA["sprofonda"]) ** 2 + 4 * max(mezzo - .1, 0) ** 2 + 60 * min(d.min() + .14, 0) ** 2
                + 40 * min(dito.min() + .06, 0) ** 2 + 1.5 * (1 + T[2] @ verso_corda) + 1.2 * (T[1] @ u) ** 2 + 6 * max(davanti + .55, 0) ** 2
                + 1.5e-4 * (np.array([.6, 1, 1, .3, .3]) * (a - [15, 0, 0, 20, 25]) ** 2).sum()), p
    rng = np.random.default_rng(5)
    x, best = np.array([20.0, 0, 0, 20, 25]), None
    for passo in np.geomspace(22, 0.6, 26):
        for a in np.vstack([x, np.clip(x + rng.normal(0, passo, (40, 5)), lo, hi)]):
            v = costo(a)
            if best is None or v[0] < best[0]:
                best, x = v, a
    return best[1]


# --- correttivi -----------------------------------------------------------------------------------
PIEGHE_CHIUSE = 0.4            # a dita chiuse le pieghe palmari sono gia' fatte dalla flessione: incise a fondo si accavallano


def rovesciate(f, P, F):
    """Facce con la normale opposta al gradiente della forma."""
    g = gradiente(f, P)
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    n = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]])
    return (n * g[F].sum(1)).sum(1) < 0


def _piegate(V, T, soglia=-.5):
    """Vertici degli spigoli in cui la superficie si ripiega su se stessa (coseno fra le normali sotto la soglia: -0.5 = 120 gradi)."""
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    f = np.tile(np.arange(len(T)), 3)
    o = np.lexsort(E.T)
    E, f = E[o], f[o]
    k = np.flatnonzero((E[1:] == E[:-1]).all(1))
    return E[k[(n[f[k]] * n[f[k + 1]]).sum(1) < soglia]]


def correggi(campo, V, W, m, D, liberi, giri=4):
    """Spostamenti a riposo che, mossi dallo scheletro, portano la pelle sulla forma in posa.
    campo(i) = SDF in posa per i vertici i."""
    F, mezzeria, tesa = m["F"], m["mezzeria"], m["ascella"]
    giunture = (m["parte"] == 1) & (abs(m["s"] - L_BRACCIO) < 5.5) | (m["parte"] == 2) & (abs(m["s"] - L_COSCIA) < 7)
    R, t = pelle(W, D)
    P = np.einsum("nij,nj->ni", R, V) + t
    E, liberi = spigoli(F), liberi & ~tesa
    P, i = tendi(P, E, tesa), np.flatnonzero(liberi)
    P[i] = proietta(campo(i), P[i], 6)

    def adagia(P, dove, giri, forza):
        k = np.flatnonzero(dove)
        for _ in range(giri):                       # la mezzeria scorre, ma resta sul piano di simmetria
            P = rilassa(campo(k), P, E, dove, 5, forza)
            P[mezzeria, 0] = 0
        return P
    P = adagia(P, liberi, giri, .35)
    P = adagia(P, liberi & giunture, 40, .5)          # nell'incavo di gomito e ginocchio gli anelli si ammassano: si ridistribuiscono
    # dove la piega e' stretta gli anelli restano scavalcati: si stirano da soli togliendo la forma e rimettendola
    for giro in range(16):
        zona = np.zeros(len(P), bool)
        zona[F[rovesciate(campo(np.arange(len(P))), P, F)]] = True
        if not (zona & liberi).any():
            break
        for _ in range(3 + giro // 3):
            zona[E[zona[E].any(1)]] = True
        zona &= liberi
        P = distendi(P, E, zona, 25)
        P[mezzeria, 0] = 0
        k = np.flatnonzero(zona)
        P[k] = proietta(campo(k), P[k], 6)
        P = adagia(P, zona, 5, .4)
    P[i] = proietta(campo(i), P[i], 4)
    P[mezzeria, 0] = 0
    P = modella_spalla(campo(np.flatnonzero(m["spalla"])), tendi(P, E, tesa), E, m["spalla"], mezzeria)
    # ultime grinze, dove due facce vicine si guardano: poche passate senza forma
    T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    for _ in range(30):
        grinze = np.zeros(len(P), bool)
        grinze[_piegate(P, T, -.1)] = True
        if not grinze.any():
            break
        grinze[E[grinze[E].any(1)]] = True
        P = distendi(P, E, grinze, 3)
        P[mezzeria, 0] = 0
    return P, np.einsum("nji,nj->ni", R, P - t)


# --- pose sull'altalena ---------------------------------------------------------------------------
ALTALENA = dict(corda=(26.0, 0.0), seduta=(np.array([0, 0, 40.5]), np.array([28.0, 10.0, 1.5])), sopra=42.0)
SPROFONDA_SEDUTA = 0.50        # cm: quanto la carne non deformata entra nella seduta, poi si schiaccia
# gradi attorno a x nel mondo (positivo = la cima va in avanti): busto dal basso in alto; coscia, stinco e piede assoluti
# (0 = come in piedi, negativo = in avanti). mani = quota della presa; anca = y del centro dell'anca
POSE = {
    "seduto": dict(bacino=-10, colonna=3, petto=4, collo=0, testa=0, coscia=-86, stinco=-4, piede=12, mani=86.0),
    "spinta": dict(bacino=-24, colonna=-3, petto=0, collo=10, testa=9, coscia=-89, stinco=-60, piede=-40, mani=86.0),
    "raccolte": dict(bacino=4, colonna=7, petto=6, collo=-6, testa=-6, coscia=-82, stinco=22, piede=42, mani=86.0),
}
GIRO_MANO = 48.0               # gradi attorno alla corda: dorso in fuori e un po' indietro, pollice davanti
ANCA_Y = -2.5                  # seduto un po' avanti, altrimenti il polpaccio raccolto urta il bordo


def _rx(g):
    return _rot((1, 0, 0), g)


def _allinea(u, v):
    a = np.cross(u, v)
    k = np.linalg.norm(a)
    return np.eye(3) if k < 1e-9 else _rot(a, np.degrees(np.arctan2(k, u @ v)))


def _braccio(D, corda, quota, giri):
    """Ossa del braccio perche' la mano, gia' chiusa, abbia la corda (c, u) sull'asse vero alla quota data.
    giri = angoli ammessi della mano attorno alla corda (nel film uno solo: le mani non scivolano). Il gomito puo' girare
    attorno alla retta spalla-polso: si prende la posizione che piega meno il polso."""
    c, u = corda
    Mc = D["clavicola"]
    S = Mc[:3, :3] @ SPALLA + Mc[:3, 3]
    R0 = _allinea(u, np.array([0, 0, 1.0]))
    meta = np.array([*ALTALENA["corda"], quota])
    d1, d2 = OSSA["braccio"][3][1], OSSA["avambraccio"][3][1]
    avanti = np.array([0, -1.0, 0])
    frame = lambda d, h: np.stack([_versore(d), _versore(h - (h @ _versore(d)) * _versore(d)), np.cross(_versore(d), _versore(h - (h @ _versore(d)) * _versore(d)))], 1)
    h0 = np.cross(d1, avanti)                                 # asse del gomito a riposo: piegandolo l'avambraccio va avanti
    A1, A2 = frame(d1, h0), frame(d2, h0)
    best = None
    for spin in giri:
        Rm = _rot((0, 0, 1), spin) @ R0
        polso = meta + Rm @ (POLSO - c)
        v = polso - S
        L = np.linalg.norm(v)
        if L > (L_BRACCIO + L_AVAMBRACCIO) * .995:
            continue
        x = (L_BRACCIO ** 2 - L_AVAMBRACCIO ** 2 + L ** 2) / (2 * L)
        alt = np.sqrt(max(L_BRACCIO ** 2 - x ** 2, 0))
        e = v / L
        giu = _versore(e[2] * e - np.array([0, 0, 1.0]))
        lato = np.cross(e, giu)
        for polo in np.arange(-110, 111, 5.0):
            G = S + e * x + alt * (np.cos(np.radians(polo)) * giu + np.sin(np.radians(polo)) * lato)
            e1, e2 = _versore(G - S), _versore(polso - G)
            h = np.cross(e1, e2)
            R1, R2 = frame(e1, h) @ A1.T, frame(e2, h) @ A2.T
            Q = Rm @ R2.T
            w = np.array([Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1]])
            torce = np.degrees(2 * np.arctan2(w @ e2, 1 + np.trace(Q)))
            torce = (torce + 180) % 360 - 180
            piega = np.degrees(np.arccos(np.clip((Rm @ d2) @ e2, -1, 1)))
            costo = piega ** 2 + .35 * torce ** 2 + 40 * max(11.5 - G[0], 0) ** 2 + 60 * max(5.0 - np.hypot(G[0] - 26, G[1]), 0) ** 2
            costo += 25 * max(G[2] - S[2] + 6, 0) ** 2 + 15 * max(-G[1], 0) ** 2      # gomiti sotto le spalle e non davanti al petto
            if best is None or costo < best[0]:
                best = costo, R1, R2, _rot(e2, .85 * torce) @ R2, Rm, dict(polso=piega, torsione=torce, spin=spin, polo=polo, gomito=G.round(1))
    _, R1, R2, Rt, Rm, info = best
    rel = {"braccio": Mc[:3, :3].T @ R1, "avambraccio": R1.T @ R2, "torsione": R2.T @ Rt, "mano": Rt.T @ Rm}
    return rel, info


def posa_altalena(nome, dita, corda, **cambi):
    """Posa completa per l'altalena: {osso: 4x4}, piu' un resoconto. Le mani restano sempre nello stesso punto della corda."""
    p = {**POSE[nome], **cambi}
    posa = {k: _rx(p[k]) for k in ("bacino", "colonna", "petto", "collo", "testa")}
    posa.update(coscia=_rx(p["coscia"] - p["bacino"]), stinco=_rx(p["stinco"] - p["coscia"]), piede=_rx(p["piede"] - p["stinco"]), **dita)
    posa["clavicola"] = _rot((0, 1, 0), -6)
    radice = np.eye(4)
    # quota del bacino: si appoggia la pelle, non un numero scritto a mano
    D = muovi(posa, radice)
    anca = D["coscia"][:3, :3] @ ANCA + D["coscia"][:3, 3]
    radice[1, 3] = ANCA_Y - anca[1]
    f, z0 = Forma(muovi(posa, radice)), anca[2] - 9.0
    g = np.stack(np.meshgrid(np.arange(.2, 10, .3), np.arange(-9.5, 9.6, .3), [z0]), -1).reshape(-1, 3)
    sotto = lambda P: -smin(f.busto(P), f.coscia(P), 2.2)
    h = lancia(sotto, g, np.tile([0, 0, 1.0], (len(g), 1)), 0.0)
    h = h[np.abs(sotto(g + h[:, None] * [0, 0, 1.0])) < .01]
    radice[2, 3] = ALTALENA["sopra"] - SPROFONDA_SEDUTA - z0 - h.min()
    rel, info = _braccio(muovi(posa, radice), corda, p["mani"], [GIRO_MANO])
    posa.update(rel)
    return muovi(posa, radice), info


def campo_pelle(forma, m, inciso):
    """SDF per i vertici i della pelle intera: la mano ha le sue regole, il resto quelle del corpo."""
    nm = m["mano"]

    def campo(i):
        a, b = i[i < nm], i[i >= nm]
        fa = forma.pelle_mano(m["parte"][a] - 10, m["s"][a], inciso[a]) if len(a) else None
        fb = forma.pelle_corpo(m["parte"][b], m["s"][b]) if len(b) else None
        su = i < nm

        def f(P):
            volte = len(P) // len(i)
            k, out = np.tile(su, volte), np.empty(len(P))
            if fa:
                out[k] = fa(P[k])
            if fb:
                out[~k] = fb(P[~k])
            return out
        return f
    return campo


# --- cache ----------------------------------------------------------------------------------------
def _in_cache(nome, fino_a, calcola):
    """Risultato di calcola(), da render/.cache finche' non cambia il codice di questo file fino al segno dato (o geo.py)."""
    qui = os.path.dirname(os.path.abspath(__file__))
    testo = open(os.path.join(qui, "corpo.py"), encoding="utf-8").read().split("# --- " + fino_a)[0]
    firma = hashlib.sha1((testo + open(os.path.join(qui, "geo.py"), encoding="utf-8").read()).encode()).hexdigest()[:12]
    cartella = os.path.join(os.path.dirname(qui), "render", ".cache")
    file = os.path.join(cartella, f"corpo_{nome}_{firma}.pkl")
    if os.path.exists(file):
        with open(file, "rb") as h:
            return pickle.load(h)
    t = time.time()
    dati = calcola()
    os.makedirs(cartella, exist_ok=True)
    for vecchio in os.listdir(cartella):
        if vecchio.startswith(f"corpo_{nome}_"):
            os.remove(os.path.join(cartella, vecchio))
    with open(file, "wb") as h:
        pickle.dump(dati, h)
    print(f"calcolato {nome} in {time.time() - t:.0f}s", flush=True)
    return dati


def _calcola_pelle():
    f = Forma()
    liscia, m = costruisci_pelle(f)
    nm = m["mano"]
    m["pieghe"] = [np.r_[x, np.zeros(len(liscia) - nm)] for x in pieghe(m["m"], liscia[:nm])]
    V = liscia.copy()
    V[:nm] = proietta(f.pelle_mano(m["parte"][:nm] - 10, m["s"][:nm], sum(m["pieghe"])[:nm]), V[:nm], 3)
    return dict(V=V, liscia=liscia, m=m)


def pelle_pronta():
    d = _in_cache("pelle", "pesi", _calcola_pelle)
    return d


def _calcola_pose():
    d = pelle_pronta()
    V, m = d["V"], d["m"]
    W = pesi(d["liscia"], m)
    dita, corda = presa(m["m"], d["liscia"][:m["mano"]])
    out = dict(W=W, dita=dita, corda=corda, D={}, prima={}, P={}, delta={}, info={})
    liberi = np.ones(len(V), bool)
    liberi[V[:, 2] > 78.0] = False                                # il collo entra nella testa, non si tocca
    liberi[m["anelli_gamba"][-5:]] = False                        # il fondo della gamba sta nella scarpa
    dentro, _, letto = m["pieghe"]
    for nome in POSE:
        D, info = posa_altalena(nome, dita, corda)
        R, t = pelle(W, D)
        f = Forma(D, corda=(*ALTALENA["corda"], CORDA_R - .02), seduta=ALTALENA["seduta"])
        P, dopo = correggi(campo_pelle(f, m, PIEGHE_CHIUSE * dentro + letto), V, W, m, D, liberi)
        out["D"][nome], out["info"][nome], out["prima"][nome], out["P"][nome] = D, info, np.einsum("nij,nj->ni", R, V) + t, P
        out["delta"][nome] = dopo - V
    return out


def pose_pronte():
    return _in_cache("pose", "calzature", _calcola_pose)


# --- calzature ------------------------------------------------------------------------------------
# Riferimento della scarpa: origine a terra sotto la caviglia, x verso l'altro piede, y verso la punta, z in alto. Centimetri.
SCARPA = _mat(np.stack([-np.array([-VERSO_PIEDE[1], VERSO_PIEDE[0], 0]), VERSO_PIEDE, [0, 0, 1.0]], 1), [CAVIGLIA[0], CAVIGLIA[1], 0])
# coppie di punti dal tallone alla punta: base (sul filo della suola) e bocca; prima il lato interno, poi l'esterno
_BASE = [(0, -5.45), (2.0, -4.75), (2.75, -2.6), (2.72, 0.0), (2.72, 2.2), (3.05, 4.4), (3.62, 6.9), (3.62, 9.4), (2.75, 11.9), (.55, 13.45),
         (-2.45, 12.65), (-3.78, 9.9), (-4.05, 7.0), (-3.68, 4.2), (-3.15, 2.0), (-2.95, 0.0), (-2.8, -2.6), (-2.0, -4.75)]
_BOCCA = [(0, -5.4, 7.5), (1.9, -4.6, 7.0), (2.95, -2.3, 6.1), (2.95, .2, 6.2), (2.55, 1.9, 7.1), (1.85, 2.9, 7.6), (1.55, 4.6, 6.9), (1.42, 6.2, 6.0), (1.15, 7.5, 5.3), (0, 8.1, 5.0),
          (-1.25, 7.5, 5.3), (-1.55, 6.2, 6.0), (-1.7, 4.6, 6.9), (-2.0, 2.9, 7.6), (-2.7, 1.9, 7.1), (-3.0, .2, 6.2), (-2.95, -2.3, 6.1), (-1.9, -4.6, 7.0)]
OCCHIELLI = (3.6, 5.05, 6.45)          # y dei tre giri di lacci


def _anello(punti, n):
    """Catmull-Rom chiusa a parametro uniforme: due anelli con gli stessi punti chiave restano appaiati."""
    p = np.asarray(punti, float)
    u = np.arange(n) * len(p) / n
    i, t = u.astype(int), (u % 1)[:, None]
    a, b, c, d = (p[(i + k) % len(p)] for k in (-1, 0, 1, 2))
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


def _griglia(n, m, chiusa=True):
    """Facce fra n file di m punti."""
    I = np.arange(n * m).reshape(n, m)
    J = np.roll(I, -1, 1) if chiusa else I[:, 1:]
    I = I if chiusa else I[:, :-1]
    return np.stack([I[:-1], J[:-1], J[1:], I[1:]], -1).reshape(-1, 4)


def _forma_scarpa(P):
    f = ellissoide(P, (-.18, 8.6, 2.0), (3.76, 4.78, 3.15))
    f = smin(f, tubo(P, [(-.1, 8.0, 2.3), (-.1, 4.4, 3.7), (-.1, 1.6, 4.6)], [2.75, 3.0, 3.15]), 1.6)
    f = smin(f, ellissoide(P, (0, -1.9, 3.8), (3.05, 3.62, 5.6)), 1.6)
    return smin(f, tubo(P, [(-.2, 7.6, 1.7), (-.3, 4.4, 1.7), (-.2, 1.5, 1.6), (0, -2.0, 1.4)], [3.80, 3.38, 3.0, 2.92]), 1.2)


def _caviglia_larga(P):
    """Forma della scarpa piu' la caviglia calzata: ci si appoggia la linguetta."""
    return smin(_forma_scarpa(P), tubo(P, [(0, .6, 5.0), (0, .1, 9.0), (0, -.1, 13.0)], [3.0, 2.95, 2.95]), 1.5)


def _normali(V, F):
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    N = np.stack([np.bincount(F.ravel(), np.repeat(n[:, j], 4), len(V)) for j in range(3)], 1)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def _lamina(P, sopra, sotto, chiusa=False, bordo=.05):
    """Foglio (n, m, 3) -> pezzo con spessore e bordi tondi: sopra e sotto sono gli scostamenti lungo la normale."""
    n, m, _ = P.shape
    F = _griglia(n, m, chiusa)
    N = _normali(P.reshape(-1, 3), F).reshape(P.shape)
    top, bot = P + N * sopra, P + N * sotto
    if chiusa:
        orlo = (top[-1] + bot[-1]) / 2 + bordo * _direz(P[-1] - P[-2])
        V = np.concatenate([top, orlo[None], bot[::-1]])
        return V.reshape(-1, 3), _griglia(2 * n + 1, m)
    alto = np.arange(n * m).reshape(n, m)
    giro = np.r_[alto[0, :-1], alto[:-1, -1], alto[-1, :0:-1], alto[:0:-1, 0]]
    c = P.reshape(-1, 3)[giro]
    fuori = np.cross(_direz(np.roll(c, -1, 0) - np.roll(c, 1, 0)), N.reshape(-1, 3)[giro])
    V = np.vstack([top.reshape(-1, 3), bot.reshape(-1, 3)])
    r = len(V) + np.arange(len(giro))
    V = np.vstack([V, (V[giro] + V[giro + n * m]) / 2 + bordo * fuori])
    a, a2, r2 = giro, np.roll(giro, -1), np.roll(r, -1)
    return V, np.vstack([F, F[:, ::-1] + n * m, np.stack([a2, a, r, r2], 1), np.stack([r2, r, a + n * m, a2 + n * m], 1)])


def _direz(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _cordone(P, larghezza, spessore, N, lati=12, tappi=True):
    """Fettuccia tonda lungo P (n, 3), appiattita contro la superficie di normale N. Punte chiuse a cupola."""
    T = _direz(np.gradient(P, axis=0))
    N = _direz(N - (N * T).sum(1, keepdims=True) * T)
    B = np.cross(T, N)
    a = 2 * np.pi * np.arange(lati) / lati
    k = np.ones(len(P))
    if tappi:                      # le ultime file si stringono a cupola
        k[[0, -1]], k[[1, -2]] = .35, .8
    V = P[:, None] + k[:, None, None] * (np.cos(a)[None, :, None] * B[:, None] * larghezza / 2 + np.sin(a)[None, :, None] * N[:, None] * spessore / 2)
    F = _griglia(len(P), lati)[:, ::-1]
    n = len(P) * lati
    return V.reshape(-1, 3), np.vstack([F, cerniera(np.arange(lati)), cerniera(np.arange(n - lati, n))[:, ::-1]]) if tappi else F


def _cuciture(P, N, passo=.42, lungo=.27):
    """Punti di filo lungo la curva P: un'imbastitura di capsule."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    V, F, n = [], [], 0
    for a in np.arange(passo / 2, s[-1] - lungo, passo):
        u = a + lungo * np.array([0, .18, .5, .82, 1])
        q = np.stack([np.interp(u, s, P[:, j]) for j in range(3)], 1)
        m = np.stack([np.interp(u, s, N[:, j]) for j in range(3)], 1)
        v, f = _cordone(q + m * np.array([-.02, .02, .03, .02, -.02])[:, None], .075, .06, m, 6)
        V.append(v), F.append(f + n)
        n += len(v)
    return np.vstack(V), np.vstack(F)


def scarpa():
    """{pezzo: (V, F)} nel riferimento della scarpa sinistra."""
    n, pezzi = 180, {}
    base = _anello(_BASE, n)
    punta = lambda y: .30 * gradino(y, 8.5, 14.5)                    # la suola si alza appena in punta
    N2 = np.c_[_direz(np.roll(base, -1, 0) - np.roll(base, 1, 0))[:, ::-1] * [1, -1], np.zeros(n)]       # normale in fuori
    b3 = np.c_[base, np.zeros(n)]

    def giro(z, fuori):
        q = b3 + N2 * fuori
        q[:, 2] = z + punta(q[:, 1])
        return q
    # suola: fianco dritto, spigoli tondi, chiusa sopra e sotto
    prof = [(.0, -1.2), (.0, -.35), (.02, -.10), (.10, .06), (.25, .14), (.7, .17), (1.4, .17), (1.95, .15), (2.12, .10), (2.2, .0), (2.22, -.2), (2.2, -.9)]
    A = np.array([giro(z, f) for z, f in prof])
    F = _griglia(len(prof), n)
    pezzi["suola"] = A.reshape(-1, 3), np.vstack([F, cerniera(np.arange(n)), cerniera(np.arange((len(prof) - 1) * n, len(prof) * n))[:, ::-1]])
    # filetto in alto tutto attorno; riga bassa solo sulla meta' posteriore, come nel concept
    V, _ = _cordone(giro(2.16, .13), .22, .24, N2, 8, tappi=False)
    pezzi["filetto"] = V, _griglia(n + 1, 8)[:, ::-1] % (n * 8)
    dietro = np.flatnonzero(base[:, 1] < 4.6)
    dietro = np.roll(dietro, -int(np.argmax(np.diff(dietro))) - 1)
    pezzi["riga"] = _cordone(giro(1.05, .165)[dietro], .20, .07, N2[dietro], 8)

    # tomaia: dal filo della suola alla bocca, adagiata sulla forma
    righe = 26
    B = giro(1.95, -.10)
    T = proietta(_forma_scarpa, _anello(_BOCCA, n), 5)
    t = np.linspace(0, 1, righe)[:, None, None]
    U = B + (T - B) * t
    F = _griglia(righe, n)
    lib = np.ones((righe, n), bool)
    lib[[0, -1]] = False
    E = spigoli(F)
    P = distendi(U.reshape(-1, 3), E, lib.ravel(), 30)
    P[lib.ravel()] = proietta(_forma_scarpa, P[lib.ravel()], 6)
    P = rilassa(_forma_scarpa, P, E, lib.ravel(), 80)
    U = P.reshape(righe, n, 3)
    # la prima fila segue la suola: raccordo morbido con la forma
    for k, w in ((1, .5), (2, .2)):
        U[k, :, :2] += ((B[:, :2] - U[k, :, :2]) * w)
    pezzi["tomaia"] = _lamina(U, .0, -.20, True, .06)
    N = _normali(U.reshape(-1, 3), F).reshape(U.shape)

    # quarti: due fogli sopra la tomaia, dal tallone fin davanti ai lacci; il bordo davanti scende dritto alla suola
    def sopra(r, c, h):                 # punto e normale della tomaia a riga e colonna frazionarie
        r, c = np.broadcast_arrays(np.clip(r, 0, righe - 1.001), np.asarray(c) % n)
        i, j = r.astype(int), c.astype(int)
        t, w = (r - i)[..., None], (c - j)[..., None]
        P, M = ((A[i, j] * (1 - t) + A[i + 1, j] * t) * (1 - w) + (A[i, (j + 1) % n] * (1 - t) + A[i + 1, (j + 1) % n] * t) * w for A in (U, N))
        return P + M * h, M
    r = np.arange(righe)
    for lato, s in (("interni", 1), ("esterni", -1)):
        col = np.arange(1, n // 2) if s == 1 else np.arange(n - 1, n // 2, -1)
        y = lambda A, v: np.interp(v, A[col[A[col, 1].argmin():], 1], col[A[col, 1].argmin():])     # colonna in cui la fila A passa per y = v
        c0, c1 = y(U[0], 8.3), y(U[-1], 7.2)
        fronte = c0 + (c1 - c0) * gradino(r, 0, righe + 4)
        x = np.linspace(0, 1, 70)
        R, M = sopra(r[:, None], fronte[:, None] + (col[0] - fronte[:, None]) * x[None], 0)
        pezzi["quarti_" + lato] = _lamina(R[:, ::-s], .09, -.03, False, .04)
        # doppia cucitura: sale dalla suola, gira sotto gli occhielli e arriva alla bocca
        a, b = y(U[0], 7.75), y(U[13], 6.6)
        q = np.array([(2, a), (8, (a + b) / 2), (12, b), (14.5, y(U[14], 5.7)), (16.5, y(U[16], 4.4)), (19.5, y(U[19], 2.9)), (24, y(U[24], 2.0))])
        v, f, k = [], [], 0
        for d in (0, .22):
            g = curva(q * [1, .1], 60) * [1, 10]                      # le colonne sono piu' fitte delle righe
            P, M = sopra(g[:, 0], g[:, 1], .09)
            P = P + d * _direz(np.cross(np.gradient(P, axis=0), M)) * s
            vv, ff = _cuciture(P, M)
            v.append(vv), f.append(ff + k)
            k += len(vv)
        pezzi["cucitura_" + lato] = np.vstack(v), np.vstack(f)
    collo = np.flatnonzero(T[:, 1] < 2.4)
    collo = np.roll(collo, -int(np.argmax(np.diff(collo))) - 1)
    pezzi["cucitura_bocca"] = _cuciture(U[-3, collo] + N[-3, collo] * .09, N[-3, collo])

    # puntale di gomma: calotta con i poli ai due lati, nascosti dal filetto
    f, a = np.radians(np.linspace(2, 178, 49)), np.radians(np.linspace(0, 90, 20))
    D = np.stack([np.cos(f)[None] * np.ones((20, 1)), np.sin(f)[None] * np.sin(a)[:, None], np.sin(f)[None] * np.cos(a)[:, None]], -1)
    O = np.array([-.18, 9.0, 2.0])
    C = O + lancia(_forma_scarpa, O, D.reshape(-1, 3), 1.0)[:, None] * D.reshape(-1, 3)
    pezzi["puntale"] = _lamina(C.reshape(20, 49, 3)[:, ::-1], .15, -.03, False, .05)

    # linguetta: esce dalla gola e segue la caviglia
    l, w = np.linspace(0, 1, 34), np.linspace(-1, 1, 19)
    asse = curva([(-.1, 8.3, 5.5), (-.1, 6.0, 6.6), (-.1, 3.8, 7.8), (-.1, 2.95, 8.7), (-.1, 2.8, 9.6)], 34)
    mezza = 2.15 * np.sqrt(np.clip(1 - np.maximum((l - .72) / .285, 0) ** 2.3, 0, 1)) * (.8 + .2 * gradino(l, 0, .5)) + .05
    L = asse[:, None] + np.stack([w[None] * mezza[:, None], np.zeros((34, 19)), np.zeros((34, 19))], -1)
    Q = proietta(_caviglia_larga, L.reshape(-1, 3), 6).reshape(34, 19, 3)
    Q[..., 1] += .10 * gradino(l, .75, 1.0)[:, None]                 # la cima si scosta dal calzino
    pezzi["linguetta"] = _lamina(Q[:, ::-1], .02, -.26, False, .08)

    # occhielli e lacci
    G, S, ng, ns = [[], []], [[], []], 0, 0
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    for y in OCCHIELLI:
        capi = []
        for s in (1, -1):
            k = np.argmin(np.where(np.sign(T[:, 0]) == s, np.abs(T[:, 1] - y), 99))
            r = 21
            c, m = U[r, k] + N[r, k] * .09, N[r, k]
            e1 = _direz(np.cross(m, [0, 1.0, 0]))
            e2 = np.cross(m, e1)
            q = c + m * .02 + .20 * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2)
            v, _ = _cordone(np.vstack([q, q[:1]]), .13, .11, np.tile(m, (25, 1)), 8, tappi=False)
            v = v[:24 * 8]
            G[0].append(v), G[1].append(_griglia(25, 8)[:, ::-1] % (24 * 8) + ng)
            ng += len(v)
            capi.append((c, m))
        (c1, m1), (c2, m2) = capi
        su = _direz((m1 + m2) / 2)
        sotto = Q[np.linalg.norm(Q[:, 9] - (c1 + c2) / 2, axis=1).argmin(), 9]       # il laccio passa sopra la linguetta, non dentro
        z = max(c1 @ su, c2 @ su, sotto @ su - .25)
        alto = lambda q, h: q + su * (z + h - q @ su)
        mid = (c1 + c2) / 2
        P = curva([c1 - m1 * .25, c1 + m1 * .10, c1 * .86 + c2 * .14 + m1 * .27, alto(c1 * .68 + c2 * .32, .52), alto(mid, .62),
                   alto(c1 * .32 + c2 * .68, .52), c1 * .14 + c2 * .86 + m2 * .27, c2 + m2 * .10, c2 - m2 * .25], 40)
        w = np.linspace(0, 1, 40)[:, None]
        v, f_ = _cordone(P, .62, .30, m1 * (1 - w) + m2 * w + su * np.sin(np.pi * w), 14)
        S[0].append(v), S[1].append(f_ + ns)
        ns += len(v)
    pezzi["occhielli"] = np.vstack(G[0]), np.vstack(G[1])
    pezzi["lacci"] = np.vstack(S[0]), np.vstack(S[1])

    # linguetta sul tallone: sale lungo la cucitura e fa un'asola
    z = np.linspace(2.1, 7.3, 24)
    O = np.c_[np.zeros(24), np.full(24, -1.9), z]
    dorso = O + lancia(_forma_scarpa, O, np.tile([0, -1.0, 0], (24, 1)), 1.0)[:, None] * [0, -1.0, 0]
    dorso[:, 1] -= .06
    f0 = dorso[-1]
    asola = np.array([f0 + (0, y, h) for y, h in ((-.10, .4), (-.10, .8), (.02, 1.10), (.20, 1.12), (.33, .85), (.34, .45), (.32, .0), (.30, -.6))])
    P = curva(np.vstack([dorso[::3], dorso[-1:], asola]), 60)
    x = np.linspace(-.52, .52, 7)
    R = P[:, None] + np.stack([x, 0 * x, 0 * x], -1)[None]
    R[..., 1] += .10 * (np.abs(x) / .52) ** 2 * gradino(-P[:, 2], -7.4, -6.4)[:, None]
    pezzi["tallone"] = _lamina(R, .055, -.055, False, .03)
    return pezzi


def _verso_fuori(V, F):
    """Orienta un pezzo chiuso con le normali in fuori: conta il segno del volume."""
    a, b, c, d = (V[F[:, k]] for k in range(4))
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() + np.einsum("ij,ij->i", a, np.cross(c, d)).sum()
    return F if vol > 0 else F[:, ::-1]


def calzino():
    """Tubo a coste dalla scarpa a meta' stinco, con il risvolto. Coordinate del mondo."""
    f, B = Forma(), OSSA["stinco"][3]
    coste, passi = 60, 6
    n = coste * passi
    th = 2 * np.pi * np.arange(n) / n
    M = SCARPA[:3, :3]

    def corpo(P):                 # gamba fasciata, che in basso diventa piede
        q = (P - SCARPA[:3, 3]) @ M
        return smin(f.gamba(P) - .20, tubo(q, [(0, -2.3, 5.1), (0, 1.0, 4.8), (0, 6.0, 3.0)], [2.55, 2.5, 2.1]), 1.6)

    def anello(z, fuori, costa):
        k = (CAVIGLIA[2] - z) / -B[1][2]
        O = np.tile(CAVIGLIA + B[1] * k, (n, 1))
        D = np.c_[np.cos(th), np.sin(th), np.zeros(n)]
        r = lancia(corpo, O, D, 1.0)
        return O + (r + fuori + costa * np.cos(coste * th))[:, None] * D
    righe = []
    for z in np.r_[np.linspace(4.6, 11.0, 30)]:
        # due pieghe molli dove il calzino si siede sulla scarpa
        molle = .10 * np.sin(1.9 * z + .8 * np.cos(th + .6)) * gradino(-z, -11.0, -9.0)
        righe.append(anello(z, molle, .028))
    # risvolto: scende, gira e risale fuori
    righe += [anello(z, h, c) for z, h, c in ((11.15, .02, .028), (11.22, .06, .03), (11.16, .16, .035), (11.20, .25, .045), (11.4, .30, .055))]
    righe += [anello(z, .30, .060) for z in np.linspace(11.6, 13.5, 12)]
    righe += [anello(z, h, c) for z, h, c in ((13.7, .28, .055), (13.84, .20, .045), (13.88, .10, .03), (13.8, .0, .01), (13.5, -.10, .0), (13.0, -.14, .0))]
    A = np.array(righe)
    return A.reshape(-1, 3), _griglia(len(A), n)


def _calcola_calzature():
    """{pezzo: (V, F, {osso: peso})}, lato sinistro, nel mondo."""
    out = {}
    for nome, (V, F) in scarpa().items():
        piega = gradino(V[:, 1], 6.8, 10.5)
        out[nome] = V @ SCARPA[:3, :3].T + SCARPA[:3, 3], _verso_fuori(V, F), {"piede": 1 - piega, "punta": piega}
    V, F = calzino()
    piede = 1 - gradino(V[:, 2], 6.0, 11.0)
    out["calzino"] = V, F, {"stinco": 1 - piede, "piede": piede}
    return out


def calzature_pronte():
    return _in_cache("calzature", "blender", _calcola_calzature)


# --- blender --------------------------------------------------------------------------------------
GRIGI = {"suola": "#c3bdb5", "puntale": "#c3bdb5", "lacci": "#c3bdb5", "calzino": "#bdb6ae", "tomaia": "#a39c94", "quarti": "#a39c94",
         "linguetta": "#a39c94", "tallone": "#a39c94", "filetto": "#978f87", "riga": "#978f87", "occhielli": "#c9c3bb", "cucitura": "#c3bdb5",
         "corpo": "#b3aca4", "unghie": "#bdb6ae"}


def _due_lati(V, F, mezzeria=()):
    """Specchia la meta' sinistra e fonde la mezzeria. Restituisce V, F e, per ogni vertice destro, il suo gemello sinistro."""
    n = len(V)
    destro = np.full(n, -1)
    gemelli = np.setdiff1d(np.arange(n), mezzeria)
    destro[gemelli] = n + np.arange(len(gemelli))
    destro[np.asarray(mezzeria, int)] = np.asarray(mezzeria, int)
    return np.vstack([V, V[gemelli] * [-1, 1, 1]]), np.vstack([F, destro[F][:, ::-1]]), gemelli


def _gruppi(ob, W, gemelli, n):
    """W: {osso: pesi del lato sinistro}. Crea i gruppi .L e .R (uno solo per le ossa centrali)."""
    for osso, w in W.items():
        if not np.any(w > 0):
            continue
        for lato in ("",) if osso in CENTRALI else (".L", ".R"):
            g = ob.vertex_groups.new(name=osso + lato)
            i = np.flatnonzero(w > 0)
            if lato != ".R":
                for k in i:
                    g.add([int(k)], float(w[k]), "REPLACE")
            if lato != ".L":
                for k in np.flatnonzero(w[gemelli] > 0):
                    g.add([int(n + k)], float(w[gemelli[k]]), "REPLACE")


def _armatura():
    import bpy
    from mathutils import Vector
    ad = bpy.data.armatures.new("Scheletro")
    arm = bpy.data.objects.new("Scheletro", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for nome, (a, b, padre, B) in OSSA.items():
        for lato, sp in (("", 1),) if nome in CENTRALI else ((".L", 1), (".R", -1)):
            m = np.array([sp, 1, 1])
            e = ad.edit_bones.new(nome + lato)
            e.head, e.tail = a * m * .01, b * m * .01
            e.align_roll(Vector(B[2] * m))
            if padre:
                e.parent = ad.edit_bones[padre + ("" if padre in CENTRALI else lato)]
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.show_in_front = True
    return arm


def _facce(F):
    return [f[:3] if f[2] == f[3] else f[[0, 1, 2]] if f[0] == f[3] else f for f in F]


def costruisci(testa=True):
    """Crea corpo, unghie, calzini, scarpe e scheletro nella scena, in metri. Restituisce {nome: oggetto, "dati": ...}.
    Con `testa` monta anche quella di leonardo.py, appesa all'osso."""
    import bpy
    import bl
    d, o = pelle_pronta(), pose_pronte()
    V, m = d["V"], d["m"]
    mat = {}

    def materiale(nome):
        tinta = GRIGI[nome.split("_")[0]]
        if tinta not in mat:
            mat[tinta] = bl.principled("Argilla " + tinta, tinta, Roughness=.62)
        return mat[tinta]
    ob = {"scheletro": _armatura()}

    def pezzo(nome, V, F, W, mezzeria=(), suddividi=1):
        VV, FF, gemelli = _due_lati(V, F, mezzeria)
        x = ob[nome] = bl.mesh(nome, VV * .01, _facce(FF), materiale(nome))
        _gruppi(x, W, gemelli, len(V))
        a = x.modifiers.new("Scheletro", "ARMATURE")
        a.object, a.use_deform_preserve_volume = ob["scheletro"], True
        x.parent = ob["scheletro"]
        if suddividi:
            s = x.modifiers.new("Suddivisione", "SUBSURF")
            s.levels = s.render_levels = suddividi
        return x, gemelli
    corpo, gemelli = pezzo("corpo", V, m["F"], {n: o["W"][:, i] for n, i in IO.items()}, m["mezzeria"])
    # chiavi: «presa» vale per mani e dita in tutte le pose, le altre aggiungono cio' che cambia da posa a posa
    corpo.shape_key_add(name="Base")
    mano = np.zeros(len(V), bool)
    mano[:m["mano"]] = True
    presa_ = o["delta"]["seduto"] * mano[:, None]
    chiavi = {"presa": presa_, **{n: x - presa_ for n, x in o["delta"].items()}}
    for n, x in chiavi.items():
        P = np.vstack([V + x, (V + x)[gemelli] * [-1, 1, 1]]) * .01
        corpo.shape_key_add(name=n).data.foreach_set("co", P.astype(np.float32).ravel())
    Vu, Fu, ossa = unghie(Forma())
    pezzo("unghie", Vu, Fu, {NOMI[i]: (ossa == i).astype(float) for i in np.unique(ossa)})
    for nome, (Vs, Fs, Ws) in calzature_pronte().items():
        pezzo(nome, Vs, Fs, Ws, suddividi=0 if nome == "calzino" else 1)
    ob["dati"] = dict(V=V, m=m, pose=o, gemelli=gemelli)
    if testa:
        import leonardo
        from mathutils import Matrix
        te = leonardo.costruisci()
        leonardo.chiudi_palpebre(te, 0)
        b = ob["scheletro"].data.bones["testa"]
        riposo = b.matrix_local @ Matrix.Translation((0, b.length, 0))
        for x in te.values():
            if isinstance(x, bpy.types.Object) and x.parent is None:
                x.parent, x.parent_type, x.parent_bone = ob["scheletro"], "BONE", "testa"
                x.matrix_parent_inverse = riposo.inverted()
        ob["testa"] = te
    return ob


def applica_posa(ob, nome="riposo", altalena=None):
    """Mette il corpo in una posa di POSE (o "riposo"). Con `altalena` (il dizionario di altalena.costruisci) lo siede li':
    lo scheletro diventa figlio del perno e oscilla con lui."""
    import bpy
    from mathutils import Matrix
    arm, o = ob["scheletro"], ob["dati"]["pose"]
    D = o["D"].get(nome)
    S = np.diag([-1.0, 1, 1, 1])
    for b in arm.pose.bones:
        base, lato = (b.name[:-2], b.name[-2:]) if b.name[-2:] in (".L", ".R") else (b.name, "")
        M = np.eye(4)
        if D:
            padre = OSSA[base][2]
            M = (np.linalg.inv(D[padre]) if padre else np.eye(4)) @ D[base]
            M[:3, 3] *= .01
            if lato == ".R":
                M = S @ M @ S
        L = b.bone.matrix_local
        b.matrix_basis = L.inverted() @ Matrix(M.tolist()) @ L
    for k in ob["corpo"].data.shape_keys.key_blocks[1:]:
        k.value = float(D is not None and k.name in ("presa", nome))
    arm.parent = altalena and altalena["perno"]
    arm.location = (0, 0, -altalena["perno"].location.z if altalena else 0)
    bpy.context.view_layer.update()


# --- verifica -------------------------------------------------------------------------------------
# metri, dalle viste del concept (sagoma.py: 1,611 mm a pixel con il mento a 0,815). Dove c'e' il vestito e' una stima attraverso la stoffa
CONCEPT = {"cima della spalla": .736, "polso": .483, "punta delle dita": .361, "ginocchio": .256, "bordo del calzino": .140,
           "bocca della scarpa, di lato": .063, "lunghezza della scarpa": .191, "larghezza del ginocchio": .068, "larghezza del polpaccio": .063}
ORLO = .296                    # m: quota dell'orlo dei pantaloncini nel concept, serve alla tappa dei vestiti
NOMI_PARTI = {0: "busto", 1: "braccio", 2: "gamba", 10: "palmo", **{11 + i: n for i, n in enumerate(NOMI_DITA)}}


def _valutata(o, liscia=True):
    """Vertici (nel mondo, in cm) e triangoli della mesh com'e' davvero, dopo chiavi, scheletro e, se liscia, suddivisione."""
    import bpy
    for x in o.modifiers:
        if x.type == "SUBSURF":
            x.show_viewport = liscia
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    V, T = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
    me.vertices.foreach_get("co", V)
    me.loop_triangles.foreach_get("vertices", T)
    M = np.array(e.matrix_world)
    e.to_mesh_clear()
    return (V.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]) * 100, T.reshape(-1, 3)


def _incroci(V, T, parte):
    """Coppie di triangoli della stessa mesh che si attraversano, senza contare i vicini: {(parte, parte): coppie}."""
    from mathutils.bvhtree import BVHTree
    b = BVHTree.FromPolygons(V.tolist(), T.tolist())
    c = np.array(b.overlap(b), int).reshape(-1, 2)
    c = c[c[:, 0] < c[:, 1]]
    c = c[~(T[c[:, 0]][:, :, None] == T[c[:, 1]][:, None]).any((1, 2))]
    k, n = np.unique(np.sort(parte[T[c][:, :, 0]], axis=1), axis=0, return_counts=True)
    return {tuple(NOMI_PARTI[x] for x in a): int(m) for a, m in zip(k, n)}


def _volume(P, giri):
    """Volume del tubo fra le file `giri` (anelli di vertici), chiuso ai capi, e area minima delle sue sezioni."""
    A = P[giri]
    C = A.mean(1)
    a, b = A, np.roll(A, -1, 1)
    area = np.linalg.norm(np.cross(a - C[:, None], b - C[:, None]).sum(1), axis=1) / 2
    o = C.mean(0)
    det = lambda x, y, z: np.einsum("...i,...i", x - o, np.cross(y - o, z - o)).sum() / 6
    v = det(a[:-1], b[:-1], b[1:]) + det(a[:-1], b[1:], a[1:])
    v += det(np.broadcast_to(C[-1], a[-1].shape), a[-1], b[-1]) - det(np.broadcast_to(C[0], a[0].shape), a[0], b[0])
    return abs(v), area.min()


def verifica(ob, alt):
    """Misura i criteri sulla geometria valutata da Blender e li stampa. Lascia il corpo a riposo."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d = ob["dati"]
    m, o, gemelli = d["m"], d["pose"], d["gemelli"]
    n = len(d["V"])
    parte = np.r_[m["parte"], m["parte"][gemelli]]
    corpo = ob["corpo"]
    calzature = [x for k, x in ob.items() if k.startswith(tuple(GRIGI)) and k not in ("corpo", "unghie")]
    esito = lambda ok: "ok " if ok else "NO "
    mobili = [_valutata(alt["mobili"][i]) for i in (0, 1, 3)]        # seduta, corde, giunti: la peluria sono peli
    cv = mobili[1][0]
    dritta = cv[(cv[:, 2] > 78) & (cv[:, 2] < 210) & (cv[:, 0] > 0)]
    raggio = np.hypot(dritta[:, 0] - 26, dritta[:, 1]).max()
    print(f"\nVERIFICA  raggio della corda misurato sulla mesh {raggio * 10:.2f} mm")

    applica_posa(ob)
    gomito = np.array([a for a in m["anelli_braccio"]])
    ginocchio = np.array([a for a in m["anelli_gamba"]])
    base, _ = _valutata(corpo, False)
    riposo = base[:n]
    vicini = lambda anelli, c, r: anelli[np.abs(np.linalg.norm(riposo[anelli].mean(1) - c, axis=1)) < r]
    giunti = {"gomito": vicini(gomito, GOMITO, 5.0), "ginocchio": vicini(ginocchio, GINOCCHIO, 6.0), "spalla": gomito[2:10]}
    prima = {k: _volume(riposo, g) for k, g in giunti.items()}
    V, T = _valutata(corpo)
    p_fine = _parti_fini(V, T, base, parte)
    print("riposo     facce rovesciate", int(rovesciate(campo_pelle(Forma(), m, m["pieghe"][0] + m["pieghe"][2])(np.arange(n)), riposo, m["F"]).sum()),
          " spigoli ripiegati", len(_piegate(V, T)), " incroci", _incroci(V, T, p_fine) or "nessuno")

    pezzi = {k: _valutata(x)[0] for k, x in ob.items() if k in [y.name for y in calzature]}
    q = pezzi["tomaia"]
    larga = lambda z: np.ptp(V[(V[:, 0] > 0) & (np.abs(V[:, 2] - z) < .6) & (p_fine == 2)][:, 0]) / 100
    tutta = np.vstack([v[v[:, 0] > 0] for k, v in pezzi.items() if k != "calzino"])
    bocca = SCARPA[:3, :3].T @ (q[q[:, 0] > 0] - SCARPA[:3, 3]).T
    mis = {"cima della spalla": V[np.abs(V[:, 0] - SPALLA[0]) < .5][:, 2].max() / 100, "polso": POLSO[2] / 100, "punta delle dita": V[:, 2][p_fine > 10].min() / 100,
           "ginocchio": GINOCCHIO[2] / 100, "bordo del calzino": pezzi["calzino"][:, 2].max() / 100,
           "bocca della scarpa, di lato": bocca[2][np.abs(bocca[1]) < .6].max() / 100,
           "lunghezza della scarpa": np.ptp(tutta[:, 1]) / 100, "larghezza del ginocchio": larga(25.6), "larghezza del polpaccio": larga(19.0)}
    # la spalla si confronta sulla cima: nel concept l'articolazione e' sotto la felpa e non si vede. La caviglia pure, sotto il calzino
    print(f"{'proporzioni (m)':34s}{'concept':>9s}{'modello':>9s}{'scarto mm':>11s}")
    for k, c in CONCEPT.items():
        print(f"{k:34s}{c:9.3f}{mis[k]:9.3f}{(mis[k] - c) * 1000:+11.1f}")
    print(f"{'articolazione della caviglia':34s}{'':9s}{CAVIGLIA[2] / 100:9.3f}\n{'orlo dei pantaloncini':34s}{ORLO:9.3f}   indumento, non modellato: "
          f"{(ORLO - GINOCCHIO[2] / 100) * 1000:.0f} mm sopra il ginocchio, coscia larga {larga(ORLO * 100) * 1000:.0f} mm")

    h0 = ALTALENA["seduta"][1]
    corde = [BVHTree.FromPolygons(v.tolist(), t.tolist()) for v, t in mobili[:2]]
    for nome in POSE:
        applica_posa(ob, nome, alt)
        base, _ = _valutata(corpo, False)
        V, T = _valutata(corpo)
        print(f"--- {nome}   scarto fra calcolo e Blender max {np.linalg.norm(base[:n] - o['P'][nome], axis=1).max() * 10:.3f} mm")
        for lato, s in (("sx", 1), ("dx", -1)):
            su = np.sign(V[:, 0]) == s
            r = np.hypot(np.abs(V[:, 0]) - 26, V[:, 1]) - raggio
            prima_ = np.hypot(np.abs(o["prima"][nome][:, 0]) - 26, o["prima"][nome][:, 1]) - raggio
            righe, tocca = [], 0
            for k in range(10, 16):
                x = r[su & (p_fine == k)] * 10
                ok = -1.5 <= x.min() <= 2
                tocca += ok and k > 10
                righe.append(f"{NOMI_PARTI[k]} {x.min():+.2f}" + (f" (senza chiave {prima_[m['parte'] == k].min() * 10:+.2f})" if lato == "sx" else "") + f" [{int((x < 1).sum())}]")
                if k == 10:
                    palmo = ok
            tutto = r[su & (V[:, 2] > 78)].min() * 10
            mani = V[su & (p_fine >= 10)][:, 2]
            print(f"{esito(palmo and tocca >= 3 and tutto >= -1.5)}presa {lato}: mm dalla corda [vertici entro 1 mm]: " + ", ".join(righe) + f"; mano fra z {mani.min():.1f} e {mani.max():.1f}")
        # trefoli veri: quanto dista la pelle dalla mesh della corda, guardando verso l'asse da fuori
        i = np.flatnonzero((p_fine >= 10) & (V[:, 0] > 0) & (np.hypot(V[:, 0] - 26, V[:, 1]) < raggio + .3))
        dist = []
        for x in V[i]:
            v = Vector((x[0] - 26, x[1], 0))
            c = corde[1].ray_cast(Vector((26, 0, x[2])) + v.normalized() * 3, -v)[0]
            dist.append(v.length - np.hypot(c[0] - 26, c[1]))
        print(f"   contro i trefoli modellati: punto piu' dentro {min(dist) * 10:+.2f} mm, {(np.array(dist) < .1).sum()} vertici entro 1 mm")
        x = V[(np.abs(V[:, 0]) < h0[0]) & (np.abs(V[:, 1]) < h0[1]) & (V[:, 2] > 39)]
        z = (x[:, 2] - ALTALENA["sopra"]) * 10
        print(f"{esito(-5 <= z.min() <= .5)}seduta: quota minima della pelle {z.min():+.2f} mm sul piano, {int((z < 1).sum())} vertici entro 1 mm, "
              f"appoggio y da {x[z < 1][:, 1].min():.1f} a {x[z < 1][:, 1].max():.1f} cm")
        # arti contro seduta e corde: tutto cio' che non e' mano, e le scarpe
        arti = {"corpo": (V, T[(p_fine[T] < 10).all(1)]), **{y.name: _valutata(y) for y in calzature}}
        urti = {}
        for k, (v, t) in arti.items():
            b = BVHTree.FromPolygons(v.tolist(), t.tolist())
            for cosa, w in (("corde", 1), ("giunti", 2), ("seduta", 0)):
                c = np.array(b.overlap(BVHTree.FromPolygons(mobili[w][0].tolist(), mobili[w][1].tolist()))).reshape(-1, 2)
                if len(c) and cosa == "seduta":          # l'appoggio sul piano e' voluto: conta cio' che entra oltre 5 mm o dai bordi
                    c = c[v[t[c[:, 0]]][:, :, 2].min(1) < ALTALENA["sopra"] - .5]
                if len(c):
                    urti[k, cosa] = len(c)
        print(f"{esito(not urti)}arti contro seduta e corde: {urti or 'nessun incrocio'}")
        f = Forma(o["D"][nome], corda=(*ALTALENA["corda"], CORDA_R - .02), seduta=ALTALENA["seduta"])
        campo = campo_pelle(f, m, PIEGHE_CHIUSE * m["pieghe"][0] + m["pieghe"][2])(np.arange(n))
        rov = rovesciate(campo, base[:n], m["F"])
        # dove la pelle scavalca la fessura dell'ascella la forma e' lontana e il suo gradiente non fa da riferimento: si contano a parte
        scavalca = rov & (campo(base[:n])[m["F"]].max(1) > .2)
        rov &= ~scavalca
        dove = {NOMI_PARTI[k]: int(c) for k, c in zip(*np.unique(m["parte"][m["F"][rov][:, 0]], return_counts=True))}
        inc = _incroci(V, T, p_fine)
        x = _piegate(V, T)
        pie = {NOMI_PARTI[k]: int(c) for k, c in zip(*np.unique(p_fine[x[:, 0]], return_counts=True))}
        print(f"{esito(not rov.any())}facce rovesciate {int(rov.sum())} {dove or ''} (piu' {int(scavalca.sum())} nella pelle che scavalca la fessura dell'ascella)\n{esito(not pie)}spigoli ripiegati oltre 120 gradi: {pie or 'nessuno'}\n{esito(not inc)}incroci della pelle con se stessa: {inc or 'nessuno'}")
        for k, g in giunti.items():
            v, a = _volume(base[:n], g)
            print(f"{esito(v / prima[k][0] > .85)}{k}: volume {100 * v / prima[k][0]:.0f}% del riposo, sezione minima {100 * a / prima[k][1]:.0f}%")
    applica_posa(ob)


def _parti_fini(V, T, base, parte):
    """Parte di ogni vertice della mesh suddivisa: i primi sono quelli di partenza, gli altri la prendono dai vicini."""
    p = np.full(len(V), -1)
    p[:len(base)] = parte
    E = np.unique(np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0)
    while (p < 0).any():
        for a, b in (E.T, E.T[::-1]):
            k = (p[a] < 0) & (p[b] >= 0)
            p[a[k]] = p[b[k]]
    return p


if __name__ == "__main__":
    # .venv/Scripts/python.exe src/corpo.py : prepara la cache senza occupare la GPU
    print("vertici", len(pelle_pronta()["V"]), "pose", list(pose_pronte()["D"]), "pezzi", len(calzature_pronte()))
