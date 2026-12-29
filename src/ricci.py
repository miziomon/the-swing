"""I ricci di Leonardo: circa 240 ciocche guida da cui derivano tutti i capelli.

Una ciocca e' un asse che corre sopra il cranio seguendo la crescita, piu' un'elica larga attorno all'asse.
I capelli nascono sparsi sul cuoio, raggiungono la ciocca piu' vicina e la seguono paralleli, come un nastro.
Sotto ogni ciocca ce n'e' una copia piu' bassa che la segue e chiude i vuoti: `r.assi` ne contiene 2 * r.n, si muovono le prime r.n.
Tutto il caso e' estratto una volta sola in `Ricci.__init__`; `Ricci.forma(assi)` e' una funzione pura degli assi:
stessi assi, stessi capelli. Per l'animazione basta spostare gli assi.

Unita': centimetri nel riferimento della testa (come leonardo.py), metri solo negli oggetti Blender.

    r = ricci.Ricci(testa_dati)               # testa_dati = leonardo.costruisci()["testa_dati"]
    ob = ricci.costruisci(r)                  # oggetti hair curves, da imparentare alla testa
    ricci.aggiorna(ob, r, ricci.piega(r, rot))      # rot (r.n, 3): una rotazione per ciocca; riscrive solo le posizioni
"""
import hashlib
import os

import numpy as np

from geo import campana, curva, gradino, lancia

NA = 16          # punti di controllo dell'asse di ogni ciocca: e' cio' che muovera' la molla
NG = 64          # campioni della ciocca, da cui i capelli leggono
VERTICE = np.array([-1.0, 8.0, 11.2])      # centro della vertigine
PAR = dict(capelli=34000, punti=30, corti=15000, ribelli=1500, interni=11000, raggio=0.0105, fitte=470)

# profilo dell'attaccatura e orlo inferiore della massa: azimut (0 = fronte, positivo = sua sinistra), quota in cm
ATTACCATURA = ([-180, -150, -128, -112, -101, -94, -87, -80, -72, -60, -45, -25, 0, 22, 45, 60, 72, 80, 87, 94, 101, 112, 128, 150, 180],
               [-7.2, -6.8, -5.0, -2.4, 0.3, 0.9, 0.2, -1.6, 1.6, 4.4, 6.3, 7.8, 8.7, 8.6, 7.0, 4.6, 1.7, -1.5, 0.2, 0.9, 0.3, -2.4, -5.0, -6.8, -7.2])
ORLO = ([-180, -150, -128, -112, -104, -95, -86, -78, -68, -55, -42, -25, -10, 5, 25, 42, 55, 68, 78, 86, 95, 104, 112, 128, 150, 180],
        [-10.3, -10.2, -9.6, -8.0, 0.2, 1.0, 0.0, -1.3, 1.2, 3.9, 4.5, 5.0, 6.5, 9.2, 7.9, 5.6, 4.0, 1.2, -1.3, 0.0, 1.0, 0.2, -8.0, -9.6, -10.2, -10.3])


def _norma(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def azimut(P):
    return np.degrees(np.arctan2(P[..., 0], -(P[..., 1] - 1.0)))


class Campo:
    """Distanza dalla pelle tabulata su griglia: un milione di letture in qualche decimo di secondo."""
    LO, HI, PASSO = np.array([-18.0, -15.0, -15.0]), np.array([18.0, 19.0, 21.0]), 0.2

    def __init__(self, f):
        n = np.round((self.HI - self.LO) / self.PASSO).astype(int) + 1
        g = np.stack(np.meshgrid(*(self.LO[i] + self.PASSO * np.arange(n[i]) for i in range(3)), indexing="ij"), -1).reshape(-1, 3)
        d = np.concatenate([f(q) for q in np.array_split(g, 24)]).reshape(n)
        G = np.stack(np.gradient(d, self.PASSO), -1)
        l = np.maximum(np.linalg.norm(G, axis=-1), 0.3)      # la sdf del volto non e' una distanza esatta
        self.T = np.concatenate([G / l[..., None], (d / l)[..., None]], -1).astype(np.float32)

    def vicini(self, P, c):
        """Scarto veloce: vero dove la distanza puo' essere sotto c."""
        n = self.T.shape[:3]
        i = np.clip(((P - self.LO.astype(np.float32)) / np.float32(self.PASSO) + 0.5).astype(np.int32), 0, np.array(n) - 1)
        return self.T[..., 3].ravel()[(i[:, 0] * n[1] + i[:, 1]) * n[2] + i[:, 2]] < c + self.PASSO

    def __call__(self, P):
        """Punti (..., 3) -> distanza, gradiente."""
        forma = P.shape[:-1]
        q = (P.reshape(-1, 3).astype(np.float32) - self.LO.astype(np.float32)) / np.float32(self.PASSO)
        n = np.array(self.T.shape[:3])
        q = np.clip(q, 0, n - 1.001)
        i = q.astype(np.int32)
        t = q - i
        T, k = self.T.reshape(-1, 4), (i[:, 0] * n[1] + i[:, 1]) * n[2] + i[:, 2]
        r = 0
        for a in (0, 1):
            for b in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1])
                j = k + (a * n[1] + b) * n[2]
                r = r + T[j] * (w * (1 - t[:, 2]))[:, None] + T[j + 1] * (w * t[:, 2])[:, None]
        return r[:, 3].reshape(forma), r[:, :3].reshape(*forma, 3)


def _campi(testa):
    """Cranio senza orecchie (per stendere le ciocche) e pelle completa (per le collisioni), da cache."""
    firma = hashlib.sha1(np.round(testa.V, 4).tobytes() + repr((Campo.LO, Campo.HI, Campo.PASSO)).encode()).hexdigest()[:12]
    file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", ".cache", os.environ.get("LEONARDO", ""), f"ricci_{firma}.npz")
    if os.path.exists(file):
        z = np.load(file)
        campi = []
        for k in ("cranio", "pelle"):
            c = Campo.__new__(Campo)
            c.T = z[k]
            campi.append(c)
        return campi
    campi = [Campo(lambda P: testa.sdf(P, False)), Campo(testa.sdf)]
    os.makedirs(os.path.dirname(file), exist_ok=True)
    for vecchio in os.listdir(os.path.dirname(file)):
        if vecchio.startswith("ricci_"):
            os.remove(os.path.join(os.path.dirname(file), vecchio))      # sono 180 MB l'uno
    np.savez(file, cranio=campi[0].T, pelle=campi[1].T)
    return campi


# --- crescita -------------------------------------------------------------------------------------
def attaccatura(P):
    """Centimetri sopra l'attaccatura: positivo dove crescono i capelli."""
    az = azimut(P)
    onda = 0.22 * np.sin(az * 0.31 + 1.0) + 0.16 * np.sin(az * 0.83 + 4.0)      # un'attaccatura dritta sembra una parrucca
    return P[..., 2] - np.interp(az, *ATTACCATURA) - onda


def riga(y):
    """Ascissa della riga: dalla fronte, sulla sua sinistra, alla vertigine."""
    return np.interp(y, [-8.5, VERTICE[1]], [4.2, VERTICE[0]])


def crescita(P, N):
    """Direzione di pettinatura, tangente al cranio."""
    v = P - VERTICE
    r = np.linalg.norm(v, axis=-1, keepdims=True)
    v = _norma(v)
    giro = np.cross(N, v)
    f = v + giro * 0.75 * np.exp(-(r / 5.0) ** 2)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    # davanti alla vertigine i capelli si aprono ai due lati della riga
    lato = np.tanh((x - riga(y)) / 0.5)
    w = (gradino(-y, -5.0, 2.0) * gradino(z, 5.0, 9.5))[..., None]
    apre = np.stack([lato, np.full_like(x, -0.45), np.full_like(x, -0.25)], -1)
    f = f * (1 - 0.8 * w) + 1.3 * apre * w
    f = f + np.array([0, 0, -1.0]) * (0.9 * gradino(-z, -11.0, 0.0))[..., None]
    # attorno all'orecchio i capelli si dividono: davanti e dietro
    s = np.sign(x)
    dy, dz = y - 1.9, z + 2.7
    vicino = campana(np.hypot(dy, dz), 4.2) * gradino(np.abs(x), 6.0, 8.5)
    f = f + np.stack([0 * s, 1.6 * np.sign(dy - 0.3) * vicino, 0.6 * np.sign(dz) * vicino], -1)
    f = f - (f * N).sum(-1, keepdims=True) * N
    return _norma(f)


def _radici(testa, n, rng, da, a=99.0):
    """n punti uniformi sulla pelle dove l'attaccatura vale fra `da` e `a`."""
    F = testa.F
    T = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    orecchie = np.concatenate([I[2:].ravel() for (nome, _), (I, _) in testa.toppe.items() if nome == "orecchio"])
    T = T[~np.isin(T, orecchie).any(1)]
    V = testa.V[T]
    m = attaccatura(V.mean(1))
    ok = (m > da - 0.5) & (m < a + 0.5) & (V.mean(1)[:, 2] > -9.5)
    V = V[ok]
    area = np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1)
    i = rng.choice(len(V), n * 3, p=area / area.sum())
    u, v = rng.random((2, n * 3, 1))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    P = V[i, 0] + u * (V[i, 1] - V[i, 0]) + v * (V[i, 2] - V[i, 0])
    m = attaccatura(P)
    P = P[(m > da) & (m < a)]
    return P[:n]


# Radici delle ciocche di campo: azimut ed elevazione dal centro del cranio, distribuite il piu' lontano possibile fra loro.
# Fissate qui e non estratte dalla mesh: altrimenti ogni ritocco alla testa rimescolerebbe tutta la pettinatura.
CENTRO = np.array([0, 1.0, 3.0])
RADICI = np.array([c.split(",") for c in """
    179,-27 -0,36 -125,44 110,32 -71,-5 82,83 173,26 114,-23 54,16 -127,-12 -61,43 -152,-68 140,7 55,51 -161,2 -102,14 179,59 88,4 139,-54
    -20,63 -96,68 -147,-37 144,40 -135,16 146,-22 -33,27 166,-3 99,57 -157,34 79,30 30,31 -75,20 -101,-12 -93,41 112,4 19,54 -178,-50 138,66
    -150,-16 -54,16 -122,-33 -137,61 154,20 131,-10 -179,9 -28,45 125,19 -169,76 -130,-52 -58,61 67,3 98,-12 156,-39 -117,25 65,67 -118,4 169,42
    54,33 -175,-8 -154,18 122,49 124,-40 -87,4 95,20 -53,79 -140,-0 18,70 150,-6 167,-65 -163,-28 92,41 -139,32 -170,23 -161,49 163,-18 -107,54
    -79,52 -90,26 -3,50 155,53 -76,35 167,12 -136,-25 69,19 -47,34 17,41 72,43 -17,35 138,27 131,-24 -67,8 105,70 -153,-55 -175,35 37,46
    111,18 -143,44 77,55 156,5 124,36 -113,-18 79,-6 -109,36 126,2 -62,27 42,61 161,32 -100,2 116,-9 -41,53 140,-35 100,8 161,-53 172,-39
    -161,-10 -114,78 -164,-41 -161,64 -150,5 175,-14 -164,12 81,16 -129,5 106,46 137,56 147,77 -176,46 -139,-12 -44,22 -123,16 -87,16 -103,27 162,-29
    -15,73 149,30 -87,-7 -112,-6 47,25 -126,33 42,37 95,30 -148,-26 -150,-6 143,17 140,-5 118,58 -171,1 160,62 0,61 -112,14 -46,70 -173,-60
    -40,42 -123,-23 68,33 -134,-35 -122,69 -176,-36 8,82 104,-3 -80,61 -145,23 -174,-21 164,22 53,75 -149,54 77,5 -105,45 -19,52 -77,4 -29,36
    123,-17 139,-14 138,-44 -13,44 176,-5 154,-15 118,11 59,25 -125,-43 173,4 -141,88 60,42 -125,53 -145,14 -142,-47 177,17 130,11 156,44 94,-3
""".split()], float)
OCCHIELLI = [5, 6, 8, 16, 28, 29, 76, 79]      # ciocche sul contorno: con l'elica piena vi si vedrebbe lo sfondo attraverso


# Ciocche disegnate a mano sul concept. `via` porta le tappe dell'asse, la prima e' la radice; attorno all'asse c'e' la
# stessa elica delle ciocche di campo: e' lei che inverte la curva ogni 4-5 cm, le tappe dicono solo dove va la ciocca.
def _c(via, largo, spesso, R=0.3, giri=1.0, fase=0.0, punta=0.8, verso=1.0):
    return dict(via=via, largo=largo, spesso=spesso, R=R, giri=giri, fase=fase, punta=punta, verso=verso)


# Viste di fronte: (x, z, altezza sul cranio). Due lobi che si aprono ai lati della riga.
FRONTE = [
    # il ricciolo sulla fronte: scavalca, scende a S e sfiora il sopracciglio destro passando dal lato del naso
    _c([(3.3, 10.6, 0), (1.0, 12.0, 1.8), (-2.2, 11.2, 2.1), (-3.6, 9.3, 1.8), (-2.9, 7.6, 1.5), (-1.3, 6.5, 1.3), (-0.45, 5.55, 1.2), (-0.65, 4.8, 1.2), (-1.3, 4.42, 1.2), (-1.95, 4.75, 1.3), (-2.15, 5.4, 1.4)], 0.9, 0.5, 0.12),
    # la seconda meta' del ricciolo, dal lato del centro: lo fa piu' pieno in basso senza allungarlo
    _c([(3.0, 10.0, 0), (1.2, 11.0, 1.5), (-1.4, 10.4, 1.8), (-2.7, 8.9, 1.6), (-2.1, 7.4, 1.4), (-0.3, 6.5, 1.2), (0.45, 5.7, 1.1), (0.25, 4.95, 1.1), (-0.4, 4.6, 1.1), (-1.05, 4.75, 1.2)], 1.0, 0.5, 0.1),
    # l'anello piu' piccolo accanto alla riga
    _c([(3.4, 9.3, 0), (2.2, 9.3, 1.0), (1.1, 8.8, 1.2), (0.7, 8.0, 1.1), (0.0, 7.5, 1.0), (-0.8, 7.7, 1.1), (-0.9, 8.5, 1.2)], 0.65, 0.4, 0.1),
    # lobo destro: un ricciolo grande sopra la tempia, gli altri a elica, con versi alternati e radici sparse: niente bande parallele
    _c([(-1.8, 12.4, 0), (-3.8, 12.4, 1.8), (-5.6, 11.1, 2.2), (-6.0, 9.4, 2.1), (-4.9, 8.5, 2.0), (-3.9, 9.4, 2.0)], 0.85, 0.5, 0.2),
    _c([(-5.4, 10.8, 0), (-7.6, 10.7, 1.9), (-9.6, 9.5, 2.4), (-10.1, 7.7, 2.3), (-9.0, 6.2, 2.0), (-7.5, 6.4, 1.9), (-7.3, 7.7, 2.0)], 0.9, 0.5, 0.2),
    _c([(3.4, 11.4, 0), (0.6, 12.8, 1.8), (-2.8, 12.0, 2.3), (-5.2, 9.8, 2.1), (-5.6, 7.4, 1.7)], 0.9, 0.5, 1.15, 1.5, 2.2),
    _c([(1.6, 9.8, 0), (-1.0, 10.4, 1.2), (-3.6, 9.4, 1.5), (-5.0, 7.8, 1.4), (-4.7, 6.5, 1.3)], 0.85, 0.45, 0.95, 1.3, 0.5),
    _c([(-3.6, 8.8, 0), (-5.6, 9.0, 1.2), (-7.6, 7.6, 1.4), (-8.5, 6.0, 1.3)], 0.85, 0.45, 0.9, 1.1, 4.0, verso=-1.0),
    _c([(3.0, 12.7, 0), (1.2, 14.3, 1.9), (-1.0, 14.4, 2.3), (-2.6, 13.2, 2.4), (-2.6, 11.7, 2.3), (-1.3, 11.2, 2.2), (-0.5, 12.2, 2.3)], 0.9, 0.5, 0.2),
    _c([(-1.8, 13.4, 0), (-3.6, 14.4, 2.0), (-5.6, 13.5, 2.5), (-6.4, 11.8, 2.6), (-5.6, 10.3, 2.5), (-4.1, 10.5, 2.5), (-3.8, 11.8, 2.6)], 0.9, 0.5, 0.2),
    _c([(0.4, 11.4, 0), (-2.0, 11.0, 1.7), (-4.2, 11.4, 2.0), (-6.6, 9.6, 2.0)], 0.85, 0.45, 1.1, 1.2, 4.6, verso=-1.0),
    _c([(2.4, 13.5, 0), (-2.4, 15.4, 2.2), (-6.8, 14.2, 2.6), (-9.6, 11.8, 2.6), (-10.8, 9.2, 2.5)], 0.95, 0.5, 1.2, 1.6, 3.1),
    _c([(-2.4, 13.8, 0), (-4.9, 15.2, 1.9), (-7.9, 14.6, 2.4), (-10.0, 12.8, 2.7), (-10.1, 11.0, 2.7), (-8.6, 10.3, 2.6), (-7.4, 11.3, 2.6), (-8.0, 12.5, 2.8)], 0.9, 0.5, 0.2),
    # il ciuffo che si alza in cima
    _c([(1.6, 13.9, 0), (0.4, 15.7, 2.1), (-2.2, 16.95, 2.6), (-4.4, 16.3, 2.5), (-5.2, 14.8, 2.3), (-4.3, 14.2, 2.2)], 0.9, 0.5, 0.35, 1.0, 0.3),
    # lobo sinistro: cupola dalla riga, un ricciolo grande alla tempia, i piu' bassi coprono l'attaccatura
    _c([(4.4, 11.6, 0), (5.6, 13.3, 2.0), (7.4, 13.3, 2.5), (8.6, 12.0, 2.5), (8.0, 10.6, 2.3), (6.6, 10.6, 2.2), (6.4, 11.8, 2.3)], 0.9, 0.5, 0.2),
    _c([(7.4, 10.8, 0), (9.0, 11.3, 1.9), (10.5, 10.2, 2.5), (10.5, 8.6, 2.4), (9.2, 7.6, 2.2), (7.8, 8.1, 2.1), (8.0, 9.4, 2.2)], 0.9, 0.5, 0.2),
    _c([(4.4, 10.3, 0), (5.7, 11.3, 1.3), (7.0, 10.2, 1.6), (6.7, 8.5, 1.5), (6.6, 7.0, 1.4), (5.7, 6.2, 1.3), (4.7, 6.8, 1.3), (4.9, 7.8, 1.4)], 0.85, 0.45, 0.12),
    _c([(6.6, 8.8, 0), (8.2, 8.7, 1.4), (9.0, 7.2, 1.6), (8.6, 5.7, 1.5), (7.4, 5.4, 1.4), (6.9, 6.4, 1.4)], 0.85, 0.45, 0.15),
    _c([(4.8, 10.6, 0), (6.4, 11.4, 1.5), (7.8, 10.0, 1.7), (7.6, 8.0, 1.6)], 0.85, 0.45, 0.7, 1.0, 3.6),
    _c([(4.2, 12.8, 0), (6.8, 14.9, 2.2), (9.6, 14.0, 2.7), (11.4, 11.6, 2.8), (12.0, 9.4, 2.7), (11.0, 8.0, 2.5), (9.9, 8.6, 2.4)], 0.95, 0.5, 0.35, 1.0, 1.0),
    _c([(3.4, 13.6, 0), (5.6, 15.2, 1.7), (8.6, 14.6, 2.1), (10.6, 12.4, 2.2), (11.2, 10.0, 2.2)], 0.95, 0.5, 1.0, 1.3, 0.2, verso=-1.0),
]
# Attorno al cranio: (azimut, quota, altezza). Virgole che escono dal contorno e ricci della nuca sotto la calotta.
DISEGNATE = [
    _c([(68, 8.6, 0), (75, 8.6, 2.3), (80, 7.4, 3.1), (85, 6.7, 3.6), (89, 7.2, 4.1), (90, 8.0, 4.3)], 0.85, 0.42, 0.15),
    _c([(-56, 11.6, 0), (-68, 11.8, 2.5), (-77, 10.9, 3.2), (-83, 10.4, 3.7), (-86, 10.9, 4.1), (-85, 11.7, 4.2)], 0.85, 0.42, 0.15),
    # chiuso sulla massa e con una compagna sotto: di profilo sta sul contorno, rado lascerebbe vedere lo sfondo
    _c([(148, 9.2, 0), (157, 9.6, 2.4), (164, 8.6, 3.0), (170, 7.8, 3.2), (174, 7.7, 3.3), (177, 8.4, 3.3)], 0.95, 0.6, 0.15),
    _c([(152, 7.6, 0), (160, 8.2, 1.8), (168, 7.8, 2.3), (175, 6.6, 2.5), (178, 5.4, 2.4)], 1.1, 0.7, 0.4),
    _c([(-168, 3.6, 0), (-160, 3.2, 2.7), (-153, 2.0, 3.4), (-147, 1.4, 3.9), (-144, 1.8, 4.3), (-144, 2.6, 4.4)], 0.85, 0.42, 0.15),
    _c([(-150, 0.6, 0), (-146, -1.4, 1.8), (-140, -3.4, 2.2), (-145, -5.2, 2.1)], 1.0, 0.5, 1.15, 1.2, 0.4),
    _c([(-132, 0.6, 0), (-127, -1.4, 1.7), (-130, -3.4, 2.1), (-125, -5.2, 2.0)], 1.0, 0.5, 1.1, 1.2, 2.4, verso=-1.0),
    _c([(-119, -1.0, 0), (-115, -2.6, 1.5), (-120, -4.4, 1.9), (-116, -6.0, 1.8)], 0.95, 0.5, 0.95, 1.1, 4.2),
    _c([(178, 0.4, 0), (-176, -1.4, 1.8), (178, -3.2, 2.2), (-177, -5.0, 2.2)], 1.0, 0.5, 1.15, 1.2, 1.4),
    _c([(-163, -1.2, 0), (-166, -3.0, 1.8), (-159, -4.8, 2.1), (-163, -6.4, 2.0)], 1.0, 0.5, 1.1, 1.2, 5.4, verso=-1.0),
]
# In centimetri (x, y, z), dove i capelli lasciano il cranio. Sopra le orecchie: riccioli pieni appoggiati sul padiglione.
LATI = [
    _c([(9.0, -1.2, 5.0), (10.2, -2.8, 4.6), (10.3, -3.7, 3.0), (10.3, -3.0, 1.5), (10.5, -1.6, 1.3), (10.8, -1.0, 2.4), (10.9, -1.8, 3.2)], 0.8, 0.45, 0.12),
    _c([(9.2, 0.2, 2.8), (10.2, -0.3, 1.7), (10.4, -0.7, 0.2), (10.1, -0.9, -1.2)], 0.6, 0.4, 0.2, punta=0.5),
    _c([(9.2, 1.4, 5.4), (11.2, 0.6, 5.0), (12.1, 0.0, 3.4), (12.0, 0.7, 1.7), (11.7, 2.1, 1.1), (11.7, 3.1, 1.9), (12.0, 2.5, 3.0)], 0.85, 0.5, 0.15),
    _c([(9.0, 4.2, 4.4), (11.0, 4.0, 4.0), (11.9, 3.9, 2.5), (11.5, 4.7, 1.1), (11.0, 5.9, 0.6), (11.0, 6.6, 1.7), (11.4, 5.9, 2.6)], 0.85, 0.5, 0.15),
    _c([(8.6, 5.6, 1.2), (10.2, 6.4, 0.3), (10.6, 6.5, -1.5), (10.0, 6.5, -3.2)], 0.95, 0.5, 0.9, 1.1, 5.2, verso=-1.0),
    # la virgola in fuori, solo a sinistra nel concept: a destra resta un ricciolo
    _c([(9.3, 1.4, 5.6), (11.6, 1.0, 5.0), (12.6, 0.8, 3.4), (12.7, 0.8, 2.2), (13.6, 0.8, 2.0), (14.2, 0.8, 2.8)], 0.85, 0.42, 0.15),
]
# Nuca, dalla sua sinistra alla sua destra, punte in fuori. Fra due vicine se ne aggiunge una intermedia che aderisce al collo.
NUCA = [
    ([(8.4, 4.0, -1.3), (9.9, 5.2, -3.4), (10.1, 5.3, -5.4), (9.2, 4.9, -7.2), (8.3, 4.8, -8.5), (8.2, 4.6, -9.5)], 1.5),
    ([(7.0, 6.2, -3.2), (8.8, 7.2, -4.8), (8.4, 6.5, -7.1), (7.3, 5.5, -9.0), (7.0, 4.9, -10.2), (7.3, 4.7, -10.9)], 1.6),
    ([(4.4, 7.4, -4.4), (5.8, 8.6, -5.8), (5.5, 7.3, -7.6), (5.0, 5.8, -9.2), (4.9, 4.9, -10.2), (5.4, 4.6, -10.8)], 1.3),
    ([(0.8, 7.9, -4.6), (1.5, 9.3, -6.0), (0.9, 8.1, -7.7), (0.1, 6.4, -8.6), (0.4, 5.5, -9.2), (1.1, 5.5, -9.5)], 1.2),
    ([(-1.6, 7.9, -4.8), (-1.2, 9.1, -6.2), (-1.9, 7.9, -7.9), (-1.4, 6.2, -8.8), (-0.6, 5.4, -9.0)], 1.2),
    ([(-4.0, 7.5, -4.4), (-5.3, 8.7, -5.9), (-5.2, 7.3, -7.7), (-4.7, 5.9, -9.1), (-4.6, 5.0, -10.0), (-5.1, 4.7, -10.5)], 1.3),
    ([(-6.8, 6.4, -3.3), (-8.6, 7.4, -5.0), (-8.2, 6.5, -7.1), (-7.0, 5.4, -8.9), (-6.9, 4.8, -10.1), (-7.3, 4.6, -10.9)], 1.6),
    ([(-8.4, 4.0, -1.1), (-9.8, 5.3, -3.1), (-10.0, 5.3, -5.4), (-9.1, 4.8, -7.0), (-8.3, 4.6, -8.5), (-8.5, 4.4, -9.6)], 1.5),
]
TAGLIE = {}              # ingrandimento delle ciocche di campo, voce per voce di `g`
if os.environ.get("LEONARDO"):      # la variante ha un'altra pettinatura
    from cinque_anni import ATTACCATURA, DISEGNATE, FRONTE, LATI, NUCA, ORLO, TAGLIE, riga


class Ricci:
    def __init__(self, testa, livello=1.0, seme=7, **par):
        """livello: frazione dei capelli tenuta (0.3 per i campi larghi), con raggio compensato."""
        self.p = {**PAR, **par}
        self.cranio, self.pelle = _campi(testa)
        self._guide(testa, np.random.default_rng(seme))
        self._capelli(testa, np.random.default_rng(seme + 1), livello)
        self._corti(testa, np.random.default_rng(seme + 2), livello)

    # --- ciocche ----------------------------------------------------------------------------------
    def _guide(self, testa, rng):
        n = len(RADICI)
        az, el = np.radians(RADICI).T
        D = np.stack([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)], 1)
        rng.bit_generator.advance(54000)      # punto della sequenza da cui nasce la pettinatura scelta a occhio
        X = CENTRO + lancia(lambda P: self.cranio(P)[0], CENTRO, D, 1.0)[:, None] * D
        sopra = np.arange(n) < 0.42 * n               # strato esterno: ciocche piu' grandi, rade e distribuite
        rnd = lambda a, b: rng.uniform(a, b, n)
        _, N = self.cranio(X)
        z, az = X[:, 2], azimut(X)
        davanti = (az > -60) & (az < 95) & (z > 6.5) & (X[:, 1] < 0.5)
        sopra &= ~davanti                             # li' le grandi sono disegnate, queste restano sotto
        nuca = gradino(-z, -2.0, 6.0) * gradino(np.abs(az), 95, 130)
        fianco = gradino(-z, -9.0, -3.0) * (1 - nuca)

        g = self.g = {}
        g["R"] = np.where(sopra, rnd(1.0, 1.6), rnd(0.7, 1.15)) * (1 - 0.25 * nuca) * (1 - 0.15 * fianco)
        g["largo"] = np.where(sopra, rnd(1.0, 1.45), rnd(0.75, 1.05)) * (1 - 0.2 * nuca)
        g["spesso"] = g["largo"] * rnd(0.42, 0.62)
        g["alto"] = np.where(sopra, rnd(2.0, 2.9), rnd(0.9, 1.9)) * (1 - 0.15 * nuca)
        g["alto"] *= np.where(davanti, 0.65, 1)
        g["R"] *= np.where(davanti, 0.8, 1)
        g["alto"] *= 1 - 0.2 * gradino(z, 12.5, 13.6)
        g["alto"] += 0.7 * gradino(np.abs(az), 110, 150) * gradino(z, 3.0, 7.0)      # la massa e' piu' piena dietro in alto
        g["alto"] = np.minimum(g["alto"], 4.2 - 0.7 * g["R"] - 0.5 * g["spesso"])
        g["lungo"] = np.where(sopra, rnd(8.0, 11.0), rnd(5.5, 8.5)) * (1 - 0.3 * nuca) * (1 - 0.15 * fianco)
        g["giri"] = g["lungo"] / (2 * np.pi * g["R"]) * rnd(0.95, 1.4)
        g["fase"] = rnd(0, 2 * np.pi)
        g["verso"] = rng.choice([-1.0, 1.0], n)
        g["piatto"] = rnd(0.45, 0.8)                 # l'elica e' schiacciata contro la massa
        g["punta"] = rnd(0.6, 0.95)                   # quanto si stringe il ricciolo in punta
        flick = np.where(rng.random(n) < 0.3 + 0.5 * nuca, rnd(0.6, 1.5), rnd(-0.6, 0.3))
        cima = gradino(z, 10.0, 12.5)                 # in alto niente anelli che si staccano: farebbero due orecchie da gatto
        flick = np.minimum(flick, 0.9 - 1.3 * cima) + nuca * rnd(1.0, 2.6)      # la nuca pende, non segue il collo
        g["R"] *= 1 - 0.45 * cima
        g["R"][OCCHIELLI] *= 0.55
        g["R"][[6, 16, 79]] *= 0.5                    # queste sono proprio sul bordo
        g["piatto"] = np.minimum(g["piatto"], 0.8 / g["R"])      # o l'elica esce dalla massa come un manico
        for k, v in TAGLIE.items():
            g[k] = g[k] * v
        devia = np.radians(rng.normal(0, 22, n))
        curva_ = np.radians(rng.normal(0, 7, n))      # gradi per centimetro

        # tracciamento: passi lungo la pettinatura alla quota h(s) sopra il cranio
        passi = 80
        A = np.empty((passi + 1, n, 3))
        A[0] = X
        ds = g["lungo"] / passi
        fermo = np.full(n, passi)
        az0 = rng.normal(0, 0.5, n)
        for i in range(passi):
            P = A[i]
            _, N = self.cranio(P)
            D = crescita(P, N)
            a = devia + curva_ * i * ds
            D = D * np.cos(a)[:, None] + np.cross(N, D) * np.sin(a)[:, None]
            t = (i + 1) / passi
            h = g["alto"] * (1 - np.exp(-t * g["lungo"] / 1.5)) + flick * gradino(t, 0.6 - 0.35 * nuca, 1.0)
            Q = P + D * ds[:, None]
            for _ in range(2):
                d, N = self.cranio(Q)
                Q = Q + N * (h - d)[:, None]
            A[i + 1] = Q
            sotto = Q[:, 2] - 0.75 * g["R"] - 0.5 * g["largo"] < np.interp(azimut(Q), *ORLO) + az0
            fermo = np.where((fermo == passi) & sotto, i + 1, fermo)
        corto = np.maximum(fermo * ds, 3.2)            # la ciocca si accorcia, non viene tagliata
        q = corto / g["lungo"]
        g["giri"] = np.maximum(g["giri"] * q ** 0.7, 0.85)
        g["R"] *= np.clip(q, 0.55, 1) ** 0.5
        g["largo"] *= np.clip(q, 0.6, 1) ** 0.4
        assi = np.array([curva(A[:max(int(round(k * passi)), 3) + 1, j], NA) for j, k in enumerate(q)])

        # le disegnate: ogni tabella ha le sue coordinate, da qui in poi sono assi come gli altri
        def leviga(c, volte=8):      # le tappe scritte a mano danno gomiti, e nei gomiti il nastro si piega come carta; la punta resta
            c = curva(c, 48)
            w = 0.5 * (1 - gradino(np.linspace(0, 1, 48), 0.55, 0.75))[1:-1, None]
            for _ in range(volte):
                c[1:-1] += w * ((c[:-2] + c[2:]) / 2 - c[1:-1])
            return curva(c, NA)

        def alla_pelle(c):
            for _ in range(4):
                d, N = self.cranio(c[:1])
                c[:1] -= N * d[:, None]
            return c

        extra = []
        Y = np.linspace(-15, 6, 211)
        for f in FRONTE:             # il punto piu' avanti a quell'altezza; dove il cranio finisce, la quota minore possibile
            x, z_, h = curva(np.array(f["via"], float), 48).T
            d, _ = self.cranio(np.stack(np.broadcast_arrays(x[:, None], Y, z_[:, None]), -1))
            sotto = d <= h[:, None]
            extra.append(leviga(np.stack([x, Y[np.where(sotto.any(1), sotto.argmax(1), d.argmin(1))], z_], 1)))
        for f in DISEGNATE:
            az, z_, h = np.array(f["via"], float).T
            D = np.stack([np.sin(np.radians(az)), -np.cos(np.radians(az)), 0 * az], 1)
            O = np.stack([0 * az, 1 + 0 * az, z_], 1)
            c = O + lancia(lambda P: self.cranio(P)[0], O, D, 1.0)[:, None] * D
            for _ in range(6):
                d, N = self.cranio(c)
                c += N * (h - d)[:, None]
            extra.append(leviga(c))
        disegni = FRONTE + DISEGNATE
        for s, tabella in ((1, LATI), (-1, LATI[:5])):      # i due lati non sono allo specchio: tappe spostate a caso, elica diversa
            for f in tabella:
                v = np.array(f["via"], float) * [s, 1, 1]
                v[1:, 0] -= 0.5 * (s < 0)
                v[1:] += rng.uniform(-0.3, 0.3, 3) * (s < 0)
                extra.append(leviga(alla_pelle(v)))
                disegni.append({**f, "fase": f["fase"] + 2.0 * (s < 0), "verso": s * f["verso"]})
        nuca_ = [curva(v, NA) for v, _ in NUCA]
        u = np.linspace(0, 1, NA)[:, None]
        dentro = []
        for a, b in zip(nuca_[:-1], nuca_[1:]):
            m = 0.5 * (a + b)
            m[:, 0] += 2 * (np.interp(u[:, 0], [0, 0.6], [a[0, 0] + b[0, 0], a[9, 0] + b[9, 0]]) / 2 - m[:, 0]) * gradino(u[:, 0], 0.6, 0.8)
            dentro.append(m + u * [0, rng.uniform(-1.9, -1.2), rng.uniform(-0.3, 0.6)])
        for c, l in zip(nuca_ + dentro, [l for _, l in NUCA] + [1.25] * len(dentro)):
            extra.append(alla_pelle(c))
            disegni.append(_c(None, l, 0.45 * l, rng.uniform(0.25, 0.6), rng.uniform(0.8, 1.4), rng.uniform(0, 6.28)))
        k = len(extra)
        self.firma = np.r_[np.zeros(n, bool), np.ones(k, bool)]
        for nome in ("R", "giri", "fase", "largo", "spesso", "punta", "verso"):
            g[nome] = np.r_[g[nome], [f[nome] for f in disegni]]
        g["piatto"] = np.r_[g["piatto"], np.full(k, 0.7)]
        g = self.g = {nome: g[nome] for nome in ("R", "giri", "fase", "largo", "spesso", "punta", "verso", "piatto")}
        self.sopra = np.r_[sopra, np.ones(k, bool)]
        self.assi = np.concatenate([assi, extra]) if k else assi
        self._riposo()
        # nessuna ciocca non disegnata esce dalla massa come un manico: si abbassa l'asse di quanto serve
        d, N = self.cranio(self.assi)
        H = self._ciocche(self.assi)[0]
        troppo = self.cranio(H)[0].max(1) + 0.5 * g["spesso"] - 3.9
        k = np.where(self.firma, 0, np.clip(troppo / d.max(1), 0, 0.7))
        self.assi = self.assi - N * (d * k[:, None])[..., None]
        self._riposo()
        # le ciocche che toccano un orecchio ci si appoggiano: libere, in movimento lo attraverserebbero
        H = self._ciocche(self.assi)[0].reshape(-1, 3)
        vicino = np.minimum(testa._sdf_orecchio(H, 1), testa._sdf_orecchio(H, -1)).reshape(-1, NG).min(1)
        self.mobile = gradino(vicino, 0.4, 3.5)
        # strato interno: sotto ogni ciocca un'altra piu' bassa, senza elica, che ne segue meta' del moto e chiude i fori
        self.n = n = len(self.assi)
        self.tozze = np.r_[len(RADICI) + 1, np.arange(n - len(NUCA) - len(dentro), n)]      # punte piene: sotto i lobi, sottili, sembrerebbero orecchini
        d, N = self.cranio(self.assi)
        sotto = self.assi - N * (0.42 * d)[..., None]
        self.assi = np.concatenate([self.assi, sotto])
        self.madre = np.tile(np.arange(n), 2)
        self.mobile[len(RADICI):len(RADICI) + 2] *= 0.35          # il ricciolo sulla fronte: libero, all'indietro coprirebbe la testa del sopracciglio
        self.mobile[n - len(dentro):] *= 0.5      # le intermedie della nuca aderiscono al collo
        self.mobile = np.r_[self.mobile, 0.5 * self.mobile]
        self.sopra, self.firma = np.tile(self.sopra, 2), np.r_[self.firma, np.zeros(n, bool)]
        for nome, v in (("R", 0.25), ("largo", 1.3), ("piatto", 0.8), ("punta", 1.0)):
            g[nome] = np.r_[g[nome], np.full(n, v)]
        for nome in ("giri", "fase", "verso"):
            g[nome] = np.tile(g[nome], 2)
        g["spesso"] = np.r_[g["spesso"], np.clip(0.6 * d.max(1), 0.3, 2.0)]
        self._riposo()

    def _fitto(self, assi):
        """Assi (G, NA, 3) -> (G, NG, 3), Catmull-Rom."""
        q = np.concatenate([2 * assi[:, :1] - assi[:, 1:2], assi, 2 * assi[:, -1:] - assi[:, -2:-1]], 1)
        x = np.linspace(0, NA - 1, NG)
        i = np.minimum(x.astype(int), NA - 2)
        t = (x - i)[None, :, None]
        a, b, c, d = (q[:, i + j] for j in range(4))
        return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)

    def _riposo(self):
        C = self._fitto(self.assi)
        T = _norma(np.gradient(C, axis=1))
        _, N = self.cranio(C)
        N = _norma(N - (N * T).sum(-1, keepdims=True) * T)
        self.rT, self.rN = T, N

    def _ciocche(self, assi):
        """Per ogni ciocca: centro dell'elica, direzione radiale e direzione della larghezza, (G, NG, 3)."""
        g = self.g
        C = self._fitto(assi)
        T = _norma(np.gradient(C, axis=1))
        # il riferimento a riposo segue l'asse con la rotazione minima: niente torsioni improvvise in movimento
        N, a, b = self.rN, self.rT, T
        c = (a * b).sum(-1, keepdims=True)
        w = np.cross(a, b)
        N = N * c + np.cross(w, N) + w * ((w * N).sum(-1, keepdims=True) / (1 + np.maximum(c, -0.9)))
        N = _norma(N - (N * T).sum(-1, keepdims=True) * T)
        U = np.cross(T, N)
        t = np.linspace(0, 1, NG)[None]
        R = g["R"][:, None] * gradino(t, -0.05, 0.42) * (1 - (1 - g["punta"][:, None]) * gradino(t, 0.6, 1.05))
        th = g["fase"][:, None] + g["verso"][:, None] * 2 * np.pi * g["giri"][:, None] * (0.6 * t + 0.4 * t ** 2.5)
        cos, sin = np.cos(th)[..., None], np.sin(th)[..., None]
        E = cos * U + sin * N
        H = C + R[..., None] * (cos * U + g["piatto"][:, None, None] * sin * N)
        t_ = _norma(np.gradient(H, axis=1))
        E = _norma(E - (E * t_).sum(-1, keepdims=True) * t_)
        L = np.cross(t_, E)
        # curvatura nelle due direzioni della sezione: all'interno di una curva stretta il nastro si stringe, o si accartoccia
        K = np.gradient(t_, axis=1) / np.maximum(np.linalg.norm(np.gradient(H, axis=1), axis=-1, keepdims=True), 1e-6)
        return H, E, L, np.stack([(K * E).sum(-1), (K * L).sum(-1)], -1)

    # --- capelli ----------------------------------------------------------------------------------
    def _capelli(self, testa, rng, livello):
        p, g = self.p, self.g
        n = p["capelli"]
        X = _radici(testa, n, rng, 0.0)
        n = len(X)
        G = self.n
        # ogni capello va alla ciocca con la radice piu' vicina; le ciocche grandi ne raccolgono di piu'
        peso = np.where(self.sopra, 1.25, 1.0)
        d = np.stack([np.linalg.norm(X - r, axis=1) / w for r, w in zip(self.assi[:G, 0], peso)], 1)
        di = np.where(self.firma[:G], np.inf, d).argmin(1)
        # disegnate e strato interno hanno capelli propri, presi attorno alla radice: rubandoli alle vicine, quelle si sfilaccerebbero
        def attorno(ciocche, quanti):
            i = np.argsort(d[:, ciocche], axis=0)[:350]
            j = np.repeat(np.arange(len(ciocche)), quanti)
            return X[i[rng.integers(0, 350, len(j)), j]]
        J = np.flatnonzero(self.firma[:G])
        quanti = (p["fitte"] * g["largo"][J] * np.where(np.isin(J, self.tozze), 1.8, 1)).astype(int)
        vuoto = g["spesso"][G:] * (g["spesso"][G:] > 0.45)       # sotto le ciocche piu' alte ne servono di piu'
        dietro = (p["interni"] * vuoto / vuoto.sum()).astype(int)
        presi = np.r_[np.zeros(n, bool), np.ones(quanti.sum(), bool), np.zeros(dietro.sum(), bool)]
        di = np.r_[di, np.repeat(J, quanti), np.repeat(np.arange(G, 2 * G), dietro)]
        X = np.vstack([X, attorno(J, quanti), attorno(np.arange(G), dietro)])
        ordine = rng.permutation(len(X))         # il livello di dettaglio tiene un prefisso
        X, presi, di = X[ordine], presi[ordine], di[ordine]
        n, G, dentro = len(X), 2 * G, di >= G
        self.di = di
        # posizione nella sezione: legata a quella della radice, cosi' i capelli non si incrociano
        T, N = self.rT[di, 0], self.rN[di, 0]
        rel = (X - self.assi[di, 0]) / 1.4
        lato = np.clip((rel * np.cross(T, N)).sum(-1), -1, 1)
        ang, rag = rng.uniform(0, 2 * np.pi, n), np.sqrt(rng.random(n))
        b = np.clip(0.35 * lato + rag * np.cos(ang), -1.15, 1.15)
        a = rag * np.sin(ang) + 0.35 * (1 - b ** 2)       # dorso leggermente bombato
        # poche trecce interne: rompono la superficie del nastro senza farne una corda
        treccia = rng.integers(0, 6, n)
        cb, ca = rng.uniform(-0.8, 0.8, (G, 6)), rng.uniform(-0.5, 0.5, (G, 6))
        stringe = rng.uniform(0.15, 0.5, n)
        rib = (rng.random(n) < p["ribelli"] / n) & ~dentro
        k = p["punti"]
        fine = 1 - np.where(presi, 0.19, 0.20) * rng.random(n) ** np.where(presi, 1.4, 1.0)      # in punta ne arrivano pochi
        fine[np.isin(di, self.tozze)] **= 0.5
        fine[dentro] = rng.uniform(0.5, 0.85, dentro.sum())      # si fermano prima della punta: sul viso sarebbero crespo
        fine[rib] = rng.uniform(0.7, 1.12, rib.sum())
        u = np.linspace(0, 1, k) ** 0.95
        t = np.minimum(fine[:, None] * u, 1.0)
        # ampiezza della sezione lungo la ciocca: si apre alla radice, si chiude a punta
        apre = 0.65 + 0.35 * gradino(t, 0.0, 0.35)
        chiude = 1 - np.where(presi, 0.74, 0.92)[:, None] * gradino(t, np.where(presi, 0.6, 0.68)[:, None], 1.06)
        chiude = np.where(np.isin(di, self.tozze)[:, None], 1 - 0.6 * gradino(t, 0.7, 1.06), chiude)
        chiude = np.where(dentro[:, None], 1 - 0.5 * gradino(t, 0.5, 0.85), chiude)
        sub = stringe[:, None] * gradino(t, 0.2, 0.8)
        B = (b[:, None] * (1 - sub) + cb[di, treccia][:, None] * sub) * apre * chiude * g["largo"][di, None]
        A = (a[:, None] * (1 - sub) + ca[di, treccia][:, None] * sub) * apre * chiude * g["spesso"][di, None]
        # imprecisione lenta di ogni capello, molto piu' ampia nei ribelli
        f1, f2 = rng.uniform(0.6, 1.6, (2, n, 1))
        p1, p2 = rng.uniform(0, 6.28, (2, n, 1))
        amp = np.where(rib, rng.uniform(0.25, 0.8, n), rng.gamma(2.0, 0.018, n))[:, None] * gradino(t, 0.1, 0.8)
        B += amp * np.sin(6.28 * f1 * t + p1)
        A += amp * np.sin(6.28 * f2 * t + p2) + np.where(rib, 0.25, 0)[:, None] * t
        self.A, self.B = A.astype(np.float32), B.astype(np.float32)
        x = t * (NG - 1)
        self.i0 = np.minimum(x.astype(np.int32), NG - 2)
        self.fr = (x - self.i0)[..., None].astype(np.float32)
        _, Nx = self.pelle(X)
        self.X = (X - 0.06 * Nx).astype(np.float32)
        self.raccordo = gradino(t, 0.0, 0.30)[..., None].astype(np.float32)
        self.raggio = p["raggio"] * rng.uniform(0.75, 1.15, n)[:, None] * np.where(rib, 0.6, 1)[:, None] * (1 - 0.75 * gradino(u, 0.55, 1.0))
        tono = np.minimum(rng.beta(2.6, 14, G), 0.21) * np.where(self.firma, 0.6, 1)      # in punta sulla pelle chiara il rame diventa arancione
        self.tinta = np.clip(tono[di] + rng.normal(0, 0.07, n) + 0.15 * rib - 0.3 * dentro, 0, 1).astype(np.float32)
        # spinti fuori dalla pelle, i capelli che incontrano il padiglione ci finirebbero disegnati sopra
        self._tieni(self._lontani_dalle_orecchie(testa, self.forma()))
        if livello < 1:         # le radici sono gia' in ordine casuale: basta un prefisso
            self._tieni(slice(int(len(self.X) * livello)))
            self.raggio = self.raggio / np.sqrt(livello)

    def _tieni(self, m):
        for nome in ("A", "B", "i0", "fr", "X", "raccordo", "raggio", "tinta", "di"):
            setattr(self, nome, getattr(self, nome)[m])

    def _lontani_dalle_orecchie(self, testa, P):
        Q = P.reshape(-1, 3).astype(float)
        i = np.flatnonzero((np.abs(Q[:, 0]) > 6.5) & (Q[:, 2] < 2) & (Q[:, 1] > -2) & (Q[:, 1] < 8))
        d = np.full(len(Q), 9.0)
        d[i] = np.minimum(testa._sdf_orecchio(Q[i], 1), testa._sdf_orecchio(Q[i], -1))
        i = i[d[i] < 1.4]                    # il raccordo con la testa gonfia l'orecchio di circa 4 mm: decide la pelle
        tocca = np.zeros(len(Q), bool)
        # sulla cima dell'orecchio i ricci si appoggiano; piu' sotto, dietro il padiglione, finirebbero dentro la conca
        tocca[i] = (Q[i, 2] < -0.5) & ((self.pelle(Q[i])[0] < 0.25) | (d[i] < 0.6))
        return ~tocca.reshape(P.shape[:2])[:, 1:].any(1)

    def _fuori(self, P, c=0.55, minimo=0.03):
        """Spinge fuori dalla pelle senza schiacciare tutto su un'unica buccia: sotto c la distanza si comprime."""
        m = np.flatnonzero(self.pelle.vicini(P, c))
        d, N = self.pelle(P[m])
        e = np.where(d < c, np.maximum(c * np.exp((d - c) / c), minimo), d)
        P[m] += N * (e - d)[:, None]
        return P

    def forma(self, assi=None):
        """Posizioni di tutti i capelli (n, k, 3) in cm, dati gli assi delle ciocche (a riposo se mancano)."""
        assi = self.assi if assi is None else assi
        C = self._fitto(assi)
        H, E, L, K = self._ciocche(assi)
        T = np.concatenate([H, E, L, K, C - C[:, :1]], -1).astype(np.float32).reshape(-1, 14)      # una sola lettura per tutto
        j = (self.di[:, None] * NG + self.i0).ravel()
        f = self.fr.reshape(-1, 1)
        q = T.take(j, 0)
        q += (T.take(j + 1, 0) - q) * f
        A, B = self.A.reshape(-1, 1), self.B.reshape(-1, 1)
        piega = np.maximum(A * q[:, 9:10] + B * q[:, 10:11], 0)
        stringe = 1 / np.sqrt(1 + (piega / 0.8) ** 2)
        P = q[:, :3] + (q[:, 3:6] * A + q[:, 6:9] * B) * stringe
        # dalla radice alla ciocca: il capello parte dal suo posto sul cuoio e sale parallelo all'asse
        base = np.repeat(self.X, self.i0.shape[1], 0) + q[:, 11:]
        P = base + (P - base) * self.raccordo.reshape(-1, 1)
        P = self._fuori(self._fuori(P)).reshape(*self.i0.shape, 3)
        P[:, 0] = self.X
        return P

    # --- strato corto: fermo, copre il cuoio e sfuma l'attaccatura ----------------------------------
    def _corti(self, testa, rng, livello):
        n = int(self.p["corti"] * livello)
        X = np.vstack([_radici(testa, int(n * 0.6), rng, 0.2), _radici(testa, n - int(n * 0.6), rng, -0.45, 1.3)])
        m = attaccatura(X)
        tieni = m > rng.uniform(-0.45, 1.0, len(m))      # si dirada, non finisce su una linea
        X, m = X[tieni], m[tieni]
        n, k = len(X), 7
        orlo = 1 - gradino(m, -0.3, 1.4)                # sul bordo piu' corti, sottili e radi
        L = rng.uniform(0.9, 2.2, n) * (1 - 0.6 * orlo)
        alza = rng.uniform(0.10, 0.45, n) * (1 - 0.6 * orlo)
        a = np.radians(rng.normal(0, 13, n))
        gira = np.radians(rng.normal(0, 8, n))
        P = np.empty((k, n, 3))
        _, N = self.pelle(X)
        P[0] = X - 0.05 * N
        Q = X
        for i in range(1, k):
            _, N = self.pelle(Q)
            D = crescita(Q, N)
            a = a + gira
            D = D * np.cos(a)[:, None] + np.cross(N, D) * np.sin(a)[:, None]
            Q = Q + D * (L / (k - 1))[:, None]
            d, N = self.pelle(Q)
            Q = Q + N * (alza * np.sin(1.7 * i / (k - 1)) - d)[:, None]
            P[i] = Q
        P = P.transpose(1, 0, 2)
        # dietro l'orecchio la luce che lo attraversa li farebbe rossi
        m = self._lontani_dalle_orecchie(testa, P) & (np.minimum(testa._sdf_orecchio(X, 1), testa._sdf_orecchio(X, -1)) > 1.2)
        self.corti = P[m]
        self.corti_raggio = (0.0115 - 0.0065 * orlo[m])[:, None] * np.linspace(1, 0.3, k) / np.sqrt(livello)
        self.corti_tinta = 0.4 * rng.beta(1.4, 9, m.sum()).astype(np.float32)


# --- movimento ------------------------------------------------------------------------------------
def piega(r, rot):
    """Assi piegati di `rot` (r.n ciocche, 3): vettore di rotazione in radianti in punta, nel riferimento della testa.

    La rotazione cresce dalla radice (0) alla punta e si applica ai segmenti: lunghezze e riccioli si conservano,
    mentre spostare i punti li stirerebbe. Alla molla bastano quindi tre numeri per ciocca."""
    A = r.assi
    S = np.diff(A, axis=1)
    l = np.cumsum(np.linalg.norm(S, axis=2), 1)
    v = (np.asarray(rot, float)[r.madre] * r.mobile[:, None])[:, None] * (l / l[:, -1:])[..., None] ** 0.8
    a = np.linalg.norm(v, axis=2, keepdims=True)
    k = v / np.maximum(a, 1e-9)
    S = S * np.cos(a) + np.cross(k, S) * np.sin(a) + k * (k * S).sum(-1, keepdims=True) * (1 - np.cos(a))      # Rodrigues
    Q = np.concatenate([A[:, :1], A[:, :1] + np.cumsum(S, 1)], 1)
    d0, _ = r.cranio(A)
    d, N = r.cranio(Q)
    # sotto ci sono altre ciocche e i ricci si tengono fra loro: non si schiaccia sul cranio e si solleva di pochi millimetri
    su = np.maximum(d - d0, 0)
    return Q + N * (np.maximum(0.75 * d0 - d, 0) + 0.5 * (1 - np.exp(-su / 0.5)) - su)[..., None]


def inclina(r, spinta):
    """Prova statica, non dinamica: ogni ciocca cede verso `spinta` (radianti in punta per una ciocca di 9 cm)."""
    A = r.assi[:r.n]
    _, N = r.cranio(A[:, 0])
    L = np.linalg.norm(np.diff(A, axis=1), axis=2).sum(1)
    leva = _norma(A[:, NA // 2:].mean(1) - A[:, 0] + N)
    return piega(r, np.cross(leva, np.asarray(spinta, float)) * np.minimum(L / 9.0, 1.2)[:, None])


# --- Blender --------------------------------------------------------------------------------------
def materiale():
    import bl
    import bpy
    m = bpy.data.materials.new("Ricci")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    h, o, a, x, i, u, mr = (nt.nodes.new(k) for k in (
        "ShaderNodeBsdfHairPrincipled", "ShaderNodeOutputMaterial", "ShaderNodeAttribute", "ShaderNodeMix",
        "ShaderNodeHairInfo", "ShaderNodeMath", "ShaderNodeMath"))
    h.parametrization = "COLOR"
    a.attribute_name = "tinta"
    x.data_type = "RGBA"
    rgba = [s for s in x.inputs if s.type == "RGBA"]
    rgba[0].default_value, rgba[1].default_value = bl.rgb("#2a1a14"), bl.rgb("#6b3f26")
    # le punte prendono piu' sole
    mr.operation, u.operation = "MULTIPLY", "ADD"
    mr.inputs[1].default_value = 0.07
    nt.links.new(i.outputs["Intercept"], mr.inputs[0])
    nt.links.new(a.outputs["Fac"], u.inputs[0])
    nt.links.new(mr.outputs[0], u.inputs[1])
    nt.links.new(u.outputs[0], x.inputs[0])
    nt.links.new(next(s for s in x.outputs if s.type == "RGBA"), h.inputs["Color"])
    h.inputs["Roughness"].default_value = 0.30
    h.inputs["Radial Roughness"].default_value = 0.45
    h.inputs["Random Roughness"].default_value = 0.25
    nt.links.new(h.outputs[0], o.inputs[0])
    return m


def _oggetto(nome, P, raggio, tinta, mat):
    import bl
    import leonardo
    ob = bl.capelli(nome, leonardo._metri(P), raggio * 0.01, mat)
    ob.data.attributes.new("tinta", "FLOAT", "CURVE").data.foreach_set("value", tinta)
    return ob


def costruisci(r, mat=None):
    """Oggetti nella scena: `mossi` si aggiorna con gli assi, `corti` resta fermo sulla testa."""
    # i corti sono sottili e radi: con il materiale dei capelli la luce della pelle li attraversa e l'attaccatura diventa arancione
    import bl
    fondo, mat = mat or bl.principled("RicciCorti", "#24160f", Roughness=0.6), mat or materiale()
    return dict(mossi=_oggetto("ricci", r.forma(), r.raggio, r.tinta, mat),
                corti=_oggetto("ricci_corti", r.corti, r.corti_raggio, r.corti_tinta, fondo))


def aggiorna(ob, r, assi):
    import leonardo
    d = ob["mossi"].data
    d.attributes["position"].data.foreach_set("vector", leonardo._metri(r.forma(assi)).astype(np.float32).ravel())
    d.update_tag()
