"""Geometria da codice, solo numpy: SDF, proiezione su superfici, sfera a quad, toppe ad anelli.

Le SDF prendono punti (n, 3) e restituiscono (n,): negativo dentro, positivo fuori.
La mesh non viene estratta dalla SDF ma avvolta sopra di essa: i vertici restano gli stessi a ogni
costruzione, condizione necessaria per shape key e scheletro.
"""
import numpy as np


# --- primitive e unioni ---------------------------------------------------------------------------
def sfera(P, c, r):
    return np.linalg.norm(P - np.asarray(c, float), axis=1) - r


def ellissoide(P, c, r):
    """Approssimazione al primo ordine della distanza, esatta sulla superficie."""
    r = np.asarray(r, float)
    q = (P - np.asarray(c, float)) / r
    k0 = np.linalg.norm(q, axis=1)
    return k0 * (k0 - 1) / np.maximum(np.linalg.norm(q / r, axis=1), 1e-9)


def tubo(P, A, r):
    """Distanza da una spezzata A (m, 3) con raggio variabile r (m,)."""
    A, r = np.asarray(A, float), np.asarray(r, float)
    ab = A[1:] - A[:-1]
    ap = P[:, None] - A[None, :-1]
    t = np.clip((ap * ab).sum(2) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1)
    d = np.linalg.norm(ap - t[..., None] * ab, axis=2) - (r[:-1] + t * (r[1:] - r[:-1]))
    return d.min(1)


def smin(a, b, k):
    """Unione morbida cubica: C2, quindi niente spigoli nei riflessi. Oltre k non ha effetto."""
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h ** 3 * k / 6


def smax(a, b, k):
    return -smin(-a, -b, k)


def campana(x, s):
    return np.exp(-(x / s) ** 2)


def gradino(x, a, b):
    """0 prima di a, 1 dopo b, con derivate prima e seconda nulle agli estremi."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t ** 3 * (t * (6 * t - 15) + 10)


def curva(punti, n, chiusa=False):
    """Catmull-Rom per i punti dati, ricampionata a passo d'arco costante."""
    p = np.asarray(punti, float)
    q = np.vstack([p[-1], p, p[:2]]) if chiusa else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, 24, endpoint=False)[:, None]
    out = []
    for i in range(len(q) - 3):
        a, b, c, d = q[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                          + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [q[-2][None]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n, endpoint=not chiusa)
    return np.stack([np.interp(u, s, out[:, j]) for j in range(p.shape[1])], 1)


def bicubica(T, q):
    """Legge la tabella quadrata T alle coordinate q (n, 2) in celle, con derivata continua (Catmull-Rom)."""
    n = len(T)
    q = np.clip(q, 1, n - 2.001)
    i = q.astype(int)
    t = (q - i)[..., None]
    p = 0.5 * np.concatenate([-t + 2 * t ** 2 - t ** 3, 2 - 5 * t ** 2 + 3 * t ** 3, t + 4 * t ** 2 - 3 * t ** 3, t ** 3 - t ** 2], -1)
    k = np.arange(-1, 3)
    return np.einsum("ni,nj,nij->n", p[:, 0], p[:, 1], T[i[:, 0, None, None] + k[:, None], i[:, 1, None, None] + k])


# --- proiezioni -----------------------------------------------------------------------------------
def gradiente(f, P, h=1e-3, valore=False):
    """Quattro valutazioni ai vertici di un tetraedro: danno gradiente e, in media, anche il valore."""
    K = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)
    v = f((P[None] + h * K[:, None]).reshape(-1, 3)).reshape(4, len(P))
    g = np.einsum("in,ij->nj", v, K) / (4 * h)
    return (g, v.mean(0)) if valore else g


def proietta(f, P, passi=4):
    """Porta i punti sulla superficie f=0 lungo il gradiente."""
    P = P.copy()
    for _ in range(passi):
        g, d = gradiente(f, P, valore=True)
        P -= (np.clip(d, -0.6, 0.6) / np.maximum((g * g).sum(1), 0.05))[:, None] * g
    return P


def lancia(f, O, D, t0, passi=60):
    """Primo attraversamento di f=0 lungo il raggio O + t D partendo dall'interno."""
    O = np.broadcast_to(O, D.shape)
    t = np.full(len(D), t0, float)
    vivi = np.arange(len(D))
    for _ in range(passi):
        d = f(O[vivi] + t[vivi, None] * D[vivi])
        t[vivi] += np.clip(-d * 0.9, -0.3, 0.6)
        vivi = vivi[np.abs(d) > 2e-5]
        if not len(vivi):
            break
    return t


# --- topologia ------------------------------------------------------------------------------------
def sfera_quad(m):
    """Cubo m x m per faccia gonfiato a sfera, vertici fusi sugli spigoli."""
    a = np.tan(np.linspace(-1, 1, m + 1) * np.pi / 4)
    u, v = np.meshgrid(a, a, indexing="ij")
    V, F, base = [], [], 0
    idx = np.arange((m + 1) ** 2).reshape(m + 1, m + 1)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    for asse in range(3):
        for s in (1, -1):
            p = np.empty((m + 1, m + 1, 3))
            p[..., asse], p[..., (asse + 1) % 3], p[..., (asse + 2) % 3] = s, u, v
            V.append(p.reshape(-1, 3))
            F.append((q if s > 0 else q[:, ::-1]) + base)
            base += (m + 1) ** 2
    V, F = np.vstack(V), np.vstack(F)
    _, primo, inv = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True)
    V = V[primo]
    return V / np.linalg.norm(V, axis=1, keepdims=True), inv.ravel()[F]


def buca(F, dentro):
    """Toglie le facce che toccano i vertici marcati. Restituisce facce e contorno ordinato del foro."""
    dentro = dentro.copy()
    while True:
        via = dentro[F].any(1)
        # spigoli orientati: quelli delle facce rimaste il cui opposto appartiene a una faccia tolta
        giri = lambda f: np.stack([f, np.roll(f, -1, 1)], -1).reshape(-1, 2)
        tolti, resta = giri(F[via]), giri(F[~via])
        n = len(dentro)
        e = resta[np.isin(resta[:, 0] * n + resta[:, 1], tolti[:, 1] * n + tolti[:, 0])]
        doppi = np.flatnonzero(np.bincount(e[:, 0], minlength=n) > 1)
        if not len(doppi):
            break
        dentro[doppi] = True          # due fori che si toccano in un vertice: lo si ingloba
    succ = dict(e.tolist())
    giro = [int(e[0, 0])]
    while succ[giro[-1]] != giro[0]:
        giro.append(succ[giro[-1]])
    if len(giro) != len(succ):
        raise ValueError(f"foro in piu' pezzi: {len(giro)} vertici su {len(succ)}")
    return F[~via], np.array(giro)


def fascia(a, b):
    """Quad fra il contorno a (verso della mesh esistente) e il nuovo anello b."""
    return np.stack([np.roll(a, -1), a, b, np.roll(b, -1)], 1)


def cerniera(g):
    """Chiude un anello pari cucendo un lato con l'altro: niente polo con decine di spigoli."""
    n = len(g)
    f = [[g[1], g[0], g[-1], g[-1]]]
    f += [[g[i + 1], g[i], g[n - i], g[n - i - 1]] for i in range(1, n // 2 - 1)]
    f += [[g[n // 2], g[n // 2 - 1], g[n // 2 + 1], g[n // 2 + 1]]]
    return np.array(f)


def compatta(V, F):
    usati = np.unique(F)
    mappa = np.full(len(V), -1)
    mappa[usati] = np.arange(len(usati))
    return V[usati], mappa[F], mappa


def spigoli(F):
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]])
    e = np.unique(np.sort(e[e[:, 0] != e[:, 1]], 1), axis=0)
    return e


def rilassa(f, V, E, liberi, giri=40, passo=0.5):
    """Laplaciano tangenziale alternato alla proiezione: uniforma i quad senza sgonfiare la forma."""
    V = V.copy()
    i = np.flatnonzero(liberi)
    n = len(V)
    grado = np.maximum(np.bincount(E.ravel(), minlength=n), 1)[:, None]
    for _ in range(giri):
        S = np.stack([np.bincount(E[:, 0], V[E[:, 1], j], n) + np.bincount(E[:, 1], V[E[:, 0], j], n)
                      for j in range(3)], 1) / grado
        g, d = gradiente(f, V[i], valore=True)
        g2 = np.maximum((g * g).sum(1, keepdims=True), 0.05)
        L = S[i] - V[i]
        L -= (L * g).sum(1, keepdims=True) / g2 * g
        V[i] += passo * L - np.clip(d, -0.6, 0.6)[:, None] / g2 * g
    V[i] = proietta(f, V[i], 2)
    return V
