"""Variante di prova «cinque anni»: un Leonardo piu' piccolo e piu' suo. Si accende con LEONARDO=cinque; senza, niente di
questo file viene usato e il personaggio e' quello di sempre.

La testa non si rimodella: si calcola come quella di oggi, con qualche valore di PAR diverso, e alla fine, nel passaggio da
centimetri a metri (`leonardo._metri`), lo spazio attorno si deforma con `viso`. Cosi' vertici, palpebre, espressioni, denti,
neo e ricci restano nelle coordinate di oggi e seguono tutti la stessa deformazione.
Attorno a ogni occhio `viso` e' una similitudine esatta: il bulbo resta una sfera e le palpebre ci combaciano come prima.
"""
import numpy as np

from geo import campana, gradino

# --- valori di leonardo.PAR che cambiano -----------------------------------------------------------
PAR = dict(
    iride=31.5, pupilla=0.47,
    # meno tondi di quelli di oggi: palpebra di sotto piu' distesa, quella di sopra sfiora l'iride
    apertura_sx=(50.0, 31.0, 45.5), apertura_dx=(50.0, 29.5, 45.5),
    orecchio=(8.9, 1.9, -2.7), sporge_sx=44.0, sporge_dx=35.0, orecchio_scala=(0.94, 0.92, 0.92),
    ciglio_sx=3.45, ciglio_dx=3.30,
)
OCCHIO = 1.12          # quanto e' piu' grande l'occhio
E = np.array([4.10, -5.45, 0.05])          # centro dell'occhio sinistro in leonardo.PAR
SPOSTA_OCCHIO = np.array([-0.12, 0.28, -0.05])      # cm, oltre a cio' che fa il viso: incassato, o sporgerebbe
INCLINA = 5.0          # gradi: l'angolo esterno scende
TESTA = 1.05           # tutta la testa, attorno alla base del collo
INGRANDISCE = OCCHIO * TESTA      # del bulbo, in tutto
GIU = -0.8             # cm: la testa scende sul collo, che si accorcia

FOLTO = 0.68           # larghezza delle sopracciglia rispetto a oggi: a quest'eta' sono ancora leggere


def sfuma_orbita(t, V):
    """Le palpebre muovono la pelle fino al bordo della loro toppa e li' si fermano di colpo: con il sopracciglio alzato la
    fronte si accavallava in un gradino, che oggi resta nascosto sotto il pelo piu' folto. Qui il moto si spegne piano."""
    V = V.copy()
    for s in (1, -1):
        for riga, w in zip(t.toppe["occhio", s][0][1:5], (0.35, 0.5, 0.7, 0.9)):
            V[riga] = t.V[riga] + w * (V[riga] - t.V[riga])
    return V


def ritira_risvolto(t, K):
    """Con la guancia che spinge su la palpebra di sotto, il fondo del suo risvolto bucava la pelle: due trattini rosa sotto gli occhi."""
    for l, s in (("sx", 1), ("dx", -1)):
        for riga, cm in zip(t.toppe["occhio", s][0][21:], (0.03, 0.13, 0.17)):
            r = t.V[riga] - t.E[s]
            K["palpebra_ride_" + l][riga] -= cm * r / np.linalg.norm(r, axis=1, keepdims=True)


def arco_ciglio(q):
    """Corto, ad arco e staccato dal naso, al posto dell'arco lungo di oggi."""
    return [(2.55, q + 0.12), (3.45, q + 0.42), (4.55, q + 0.44), (5.55, q + 0.16), (6.35, q - 0.28)]


# --- deformazione ------------------------------------------------------------------------------------
def _liscia(tappe, largo=0.9):
    """Curva morbida per le tappe (quota, valore), tabulata."""
    z = np.linspace(-20, 24, 2201)
    v = np.interp(z, *np.transpose(sorted(tappe)))
    k = np.exp(-(np.arange(-150, 151) * 0.02 / largo) ** 2)
    v = np.convolve(np.pad(v, 150, "edge"), k / k.sum(), "valid")
    return lambda q: np.interp(q, z, v)


# quanto scende ogni quota: il viso si accorcia fra occhi e mento, la fronte si allunga
_scende = _liscia([(-14, 0), (-10, 0), (-6, -0.62), (-4.3, -0.85), (-2.6, -0.98), (0, -1.08), (3.7, -1.02), (8.7, -0.15), (14, 0.55), (18, 0.6)])
# larghezza: mandibola stretta, guance piene ma alte, fronte ampia
_largo = _liscia([(-13.6, 1.0), (-12, 0.93), (-9.7, 0.85), (-8, 0.925), (-6, 0.985), (-4, 1.005), (0, 1.015), (4, 1.01), (8, 1.03), (14, 1.04)])


def _forma(P):
    x, y, z = P.T
    davanti = gradino(-y, 0.0, 7.0)
    Q = np.stack([x * _largo(z), y, z + _scende(z)], 1)
    Q[:, 1] += davanti * (0.25 * campana(z + 9.0, 2.2) * campana(x, 4.0)          # mento meno in fuori
                          - 0.45 * campana(z - 7.0, 4.0))                          # fronte bombata
    # accorciando il viso la mezzaluna del sorriso si appiattirebbe: agli angoli della bocca si restituisce
    Q[:, 2] += 0.55 * davanti * campana(np.abs(x) - 4.0, 1.7) * campana(z + 4.9, 1.5)
    # naso piu' piccolo: si raccoglie attorno al suo attacco
    n = P - [0, -9.0, -2.7]
    Q -= 0.24 * (1 - gradino(np.linalg.norm(n, axis=1), 1.6, 4.2))[:, None] * n
    return Q


def viso(P):
    """Dalle coordinate di oggi a quelle della variante, in centimetri."""
    forma, P = np.shape(P), np.asarray(P, float).reshape(-1, 3)
    B = _forma(P)
    Q = B.copy()
    a, occhi = np.radians(INCLINA), np.full(len(P), 99.0)
    for s in (1, -1):
        c = E * [s, 1, 1]
        v = P - c
        d = np.linalg.norm(v, axis=1)
        occhi = np.minimum(occhi, d)
        m = np.flatnonzero(d < 9.0)
        gira = np.array([[np.cos(a), 0, s * np.sin(a)], [0, 1, 0], [-s * np.sin(a), 0, np.cos(a)]])
        S = _forma(c[None])[0] + SPOSTA_OCCHIO * [s, 1, 1] + OCCHIO * v[m] @ gira.T
        # ognuno dalla sua parte: sull'altro occhio non deve arrivare niente
        Q[m] += gradino(s * P[m, 0], -2.0, 2.0)[:, None] * (1 - gradino(d[m], 3.1, 6.2 + 2.6 * gradino(-v[m, 2], -1.0, 3.5)))[:, None] * (S - B[m])
    # guance: tonde e alte, appena sotto gli occhi
    c = np.stack([np.abs(P[:, 0]) - 5.8, P[:, 1] + 6.6, P[:, 2] + 5.0], 1)
    k = 0.40 * campana(np.linalg.norm(c, axis=1), 3.0) * gradino(occhi, 3.3, 5.0)
    Q += k[:, None] * np.stack([0.09 * P[:, 0], 0 * k - 0.80, 0 * k], 1)
    # tutta la testa cresce e scende; il moncone del collo resta dov'e', sotto lo scollo
    w = gradino(Q[:, 2], -13.6, -9.6)[:, None]
    perno = np.array([0, 0.45, -10.0])
    Q += w * ((TESTA - 1) * (Q - perno) + [0, 0, GIU])
    return Q.reshape(forma)


def viso_inverso(Q):
    """Da `viso` alle coordinate di oggi, per iterazioni."""
    Q = np.asarray(Q, float)
    P = Q.copy()
    for _ in range(60):
        P += 0.8 * (Q - viso(P))
    return P


# --- ricci: le tabelle di ricci.py, con un'altra pettinatura -------------------------------------------
# Una nuvola tonda di boccoli piccoli, piu' alta che lunga: niente riga ne' ciuffo sulla fronte, che resta scoperta ad arco;
# orecchie e nuca libere. Coordinate di oggi, prima di `viso`.
ATTACCATURA = ([-180, -150, -128, -112, -101, -94, -87, -80, -72, -60, -45, -25, 0, 25, 45, 60, 72, 80, 87, 94, 101, 112, 128, 150, 180],
               [-6.0, -5.7, -4.2, -1.8, 0.6, 1.2, 0.6, -0.6, 2.4, 5.4, 7.6, 9.2, 9.8, 9.3, 7.8, 5.6, 2.5, -0.5, 0.6, 1.2, 0.6, -1.8, -4.2, -5.7, -6.0])
ORLO = ([-180, -150, -128, -112, -104, -95, -86, -78, -68, -55, -42, -25, 0, 25, 42, 55, 68, 78, 86, 95, 104, 112, 128, 150, 180],
        [-7.4, -7.2, -6.2, -4.2, 0.6, 1.4, 0.4, -0.2, 2.2, 5.0, 6.6, 7.8, 8.4, 7.9, 6.8, 5.2, 2.3, -0.1, 0.4, 1.4, 0.6, -4.2, -6.2, -7.2, -7.4])
TAGLIE = dict(R=0.80, largo=0.88, spesso=0.95, alto=1.12, lungo=0.80, giri=1.05)      # ciocche di campo rispetto a oggi


def riga(y):
    """Dove i capelli si dividono: quasi al centro, coperta dai boccoli."""
    return np.interp(y, [-8.5, 8.0], [-0.8, -1.0])


def _boccolo(x, z, r, h, verso=1, giro=1.1, scende=0.9, lato=0.0, largo=0.8):
    """Un ricciolo che nasce sopra (x, z) e gli gira attorno scendendo, come un cavatappi visto di sbieco. h = altezza sul cranio."""
    u = np.linspace(0, 1, 9)
    a, q = np.radians(90 + verso * 360 * giro * u), r * (1 - 0.40 * u)
    via = [(x * 0.8 - verso * 0.3, z + 1.9 * r, 0.0)]
    via += [(x + k * np.cos(b) + lato * r * t, z + k * np.sin(b) + (0.45 - t) * scende * r, h * min(0.72 + 0.8 * t, 1.0) + 0.35 * t)
            for t, b, k in zip(u, a, q)]
    return dict(via=via, largo=largo, spesso=0.5, R=0.2, giri=1.0, fase=0.7 * x, punta=0.8, verso=float(verso))


def _molla(via, largo=0.8, R=0.75, giri=1.4, fase=0.0, verso=1.0):
    """Una ciocca a elica che cade: rompe la fila dei boccoli."""
    return dict(via=via, largo=largo, spesso=0.45, R=R, giri=giri, fase=fase, punta=0.7, verso=verso)


# (x, z, raggio, altezza, verso, giri, quanto scende, quanto va di lato): misure tutte diverse, in fila sembrerebbero chiocciole
FRONTE = [_boccolo(*b) for b in (
    (-7.4, 6.8, 0.85, 1.5, 1, 0.9, 1.3), (-5.2, 8.7, 1.25, 1.7, -1, 1.15, 0.8, -0.4), (-1.6, 10.2, 1.05, 1.6, 1, 0.85, 1.4, 0.3), (0.7, 10.3, 0.85, 1.5, -1, 0.95, 1.2),
    (3.2, 9.7, 1.3, 1.8, -1, 1.2, 0.8, 0.4), (7.3, 6.7, 0.9, 1.5, -1, 0.9, 1.4),
    (-8.3, 9.7, 1.45, 2.5, -1, 1.0, 0.9), (-4.4, 11.9, 1.3, 2.3, 1, 0.8, 1.2, -0.5), (0.9, 12.3, 1.55, 2.5, -1, 1.15, 0.7, 0.2),
    (5.9, 11.0, 1.35, 2.4, 1, 0.85, 1.1, 0.5), (8.7, 8.9, 1.2, 2.3, -1, 1.0, 1.2),
    (-6.9, 13.2, 1.45, 3.0, 1, 0.9, 0.9), (-2.4, 15.0, 1.6, 3.1, -1, 1.0, 0.8), (2.6, 15.1, 1.35, 3.1, 1, 0.8, 1.1), (6.6, 13.3, 1.55, 3.1, -1, 0.95, 0.8))]
FRONTE += [
    # sulla fronte: tre punte leggere, nessuna abbastanza lunga da fare un ciuffo
    _molla([(-3.4, 11.6, 0), (-3.7, 11.0, 1.4), (-3.5, 9.8, 1.6), (-3.1, 8.6, 1.4), (-3.0, 7.7, 1.2)], 0.7, 0.55, 1.3, 0.5),
    _molla([(0.8, 11.8, 0), (1.0, 11.3, 1.5), (1.1, 10.2, 1.7), (0.8, 9.1, 1.4), (0.5, 8.4, 1.2)], 0.7, 0.55, 1.2, 2.6, -1.0),
    _molla([(4.8, 11.0, 0), (5.4, 10.4, 1.5), (5.6, 9.1, 1.6), (5.5, 7.8, 1.4), (5.8, 6.8, 1.2)], 0.75, 0.6, 1.3, 4.0),
    _molla([(-5.6, 12.6, 0), (-6.6, 12.0, 2.0), (-6.9, 10.6, 2.2), (-6.5, 9.2, 2.0), (-6.4, 8.0, 1.6)], 0.85, 0.8, 1.4, 1.2, -1.0),
    _molla([(-0.6, 14.0, 0), (-1.0, 13.9, 1.9), (-1.6, 12.8, 2.4), (-1.4, 11.6, 2.2), (-0.8, 10.8, 1.9)], 0.85, 0.8, 1.3, 3.3),
    _molla([(3.4, 13.4, 0), (4.0, 13.2, 1.9), (4.0, 12.0, 2.3), (3.4, 10.9, 2.1), (3.5, 9.9, 1.8)], 0.85, 0.75, 1.3, 5.1, -1.0),
    _molla([(7.0, 11.4, 0), (8.2, 11.2, 2.0), (8.9, 9.9, 2.3), (8.5, 8.4, 2.1), (8.6, 7.2, 1.8)], 0.85, 0.8, 1.4, 0.4)]


def _giro(az, z, r, h, verso=1, giro=1.1, scende=0.9, lato=0.0):
    """Lo stesso boccolo attorno al cranio: (azimut, quota, altezza)."""
    b = _boccolo(0.0, z, r, h, verso, giro, scende, lato)
    b["via"], b["fase"] = [(az + p[0] * 5.6, p[1], p[2]) for p in b["via"]], 0.13 * az
    return b


DISEGNATE = [_giro(*b) for b in (
    (72, 8.6, 1.35, 2.9, 1, 0.9, 1.2), (-76, 9.4, 1.2, 2.9, -1, 1.1, 0.8, -0.4), (102, 6.0, 1.45, 3.0, -1, 0.85, 1.1), (-100, 6.8, 1.25, 3.0, 1, 1.0, 1.2),
    (126, 8.9, 1.5, 3.1, 1, 1.1, 0.8, 0.4), (-134, 8.2, 1.3, 3.1, -1, 0.85, 1.2), (160, 10.2, 1.35, 3.1, -1, 0.9, 1.0), (-162, 9.4, 1.5, 3.1, 1, 1.1, 0.8),
    (148, 4.0, 1.5, 3.0, 1, 0.9, 1.1, -0.4), (178, 5.8, 1.3, 3.1, -1, 1.1, 0.9), (-146, 4.2, 1.45, 3.0, 1, 0.85, 1.1), (122, 1.6, 1.2, 2.6, -1, 0.9, 1.3),
    (-124, 1.8, 1.3, 2.6, 1, 1.0, 1.1), (166, 0.6, 1.25, 2.7, 1, 0.85, 1.3), (-168, 0.0, 1.4, 2.7, -1, 1.0, 1.0), (140, -2.6, 1.1, 2.1, -1, 0.9, 1.2),
    (-138, -2.4, 1.15, 2.1, 1, 0.85, 1.2), (178, -3.6, 1.1, 2.1, 1, 0.9, 1.2))]
# sopra le orecchie, corti: i primi cinque valgono anche a destra
LATI = [dict(via=v, largo=l, spesso=0.45, R=0.12, giri=1.0, fase=f, punta=0.7, verso=w) for v, l, f, w in (
    ([(8.8, -2.6, 5.6), (10.0, -3.6, 5.0), (10.2, -4.2, 3.6), (10.0, -3.3, 2.5), (10.2, -2.3, 3.0), (10.6, -2.8, 4.0)], 0.75, 0.0, 1.0),
    ([(9.2, -0.6, 4.2), (10.2, -1.2, 3.2), (10.4, -1.8, 1.8), (10.2, -1.2, 0.8), (10.4, -0.4, 1.4)], 0.65, 0.8, -1.0),
    ([(9.0, 1.4, 6.0), (10.9, 0.9, 5.6), (11.7, 0.5, 4.2), (11.4, 1.2, 2.8), (11.3, 2.3, 2.6), (11.6, 2.6, 3.7)], 0.8, 0.0, 1.0),
    ([(9.0, 4.2, 5.0), (10.9, 4.1, 4.4), (11.5, 4.2, 3.0), (11.1, 5.0, 1.8), (10.9, 6.0, 1.8), (11.2, 6.2, 2.9)], 0.8, 0.0, -1.0),
    ([(8.8, 5.6, 1.8), (10.2, 6.6, 1.0), (10.3, 7.2, -0.4), (9.8, 6.8, -1.6), (9.9, 7.6, -2.0)], 0.8, 2.0, -1.0))]
# nuca corta: le punte girano in fuori a meta' collo
NUCA = [([(8.4, 4.6, -0.6), (9.6, 5.8, -2.0), (9.6, 6.0, -3.8), (9.9, 6.6, -4.9)], 1.2), ([(6.9, 6.6, -2.4), (8.0, 7.8, -3.8), (7.6, 7.5, -5.6), (7.9, 8.0, -6.6)], 1.3),
        ([(4.4, 7.7, -3.4), (5.3, 9.0, -4.8), (4.9, 8.4, -6.4), (5.2, 8.6, -7.4)], 1.2), ([(0.8, 8.2, -3.6), (1.4, 9.7, -5.0), (0.9, 9.0, -6.6), (1.4, 9.2, -7.5)], 1.2),
        ([(-1.8, 8.2, -3.7), (-1.6, 9.6, -5.2), (-2.2, 8.8, -6.8), (-1.6, 9.0, -7.7)], 1.2), ([(-4.4, 7.7, -3.4), (-5.4, 9.0, -4.9), (-5.2, 8.3, -6.5), (-5.6, 8.5, -7.4)], 1.2),
        ([(-6.8, 6.7, -2.4), (-8.0, 7.9, -3.9), (-7.7, 7.4, -5.6), (-7.7, 7.9, -6.7)], 1.3), ([(-8.4, 4.6, -0.5), (-9.6, 5.9, -2.0), (-9.6, 6.0, -3.8), (-10.0, 6.5, -4.8)], 1.2)]
