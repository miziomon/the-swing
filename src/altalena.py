"""L'altalena: cavalletti ad A in larice lamellare, trave corallo, corde a tre trefoli, seduta.

Contratto con chi modella Leonardo (metri, Z in alto):
- il gruppo oscillante e' figlio dell'empty "Perno" in (0, 0, PERNO_Z): basta ruotarne la X;
- la corda e' dritta e cilindrica fra CORDA_DRITTA[0] e CORDA_DRITTA[1], raggio esterno CORDA_RAGGIO, asse x = +-CORDA_X, y = 0;
- la faccia superiore della seduta e' piatta a z = SEDUTA_Z.
"""
import math

import bpy
import numpy as np

import natura as nt
from natura import Maglia, allinea, asse_legno, cilindro, curva, legno, materiale, ruota, scatola, terne, tubo

PERNO_Z = 2.42
SEDUTA_Z = 0.42
SEDUTA = (0.56, 0.20, 0.03)
CORDA_X = 0.26
CORDA_RAGGIO = 0.0105
CORDA_DRITTA = (0.69, 2.10)   # quote fra cui la corda e' un cilindro dritto: le mani stanno qui, all'altezza della spalla
MONTANTE_X = 1.165            # asse dei cavalletti; faccia interna a 1.12
CIMA_Z = 2.70                 # quota in cui si incontrano gli assi dei due montanti
APERTURA = 28.0               # gradi di ogni montante dalla verticale: il minimo che nelle laterali libera testa e busto (vedi sagoma.py)
PIEDE_Y = CIMA_Z * math.tan(math.radians(APERTURA))
TRAVE_Z, TRAVE_R = 2.525, 0.0445

_FORO_Y = 0.068
_AZ, _AX = np.array([0, 0, 1.0]), np.array([1.0, 0, 0])


# --- materiali --------------------------------------------------------------

def _corallo():
    m, N, b, _ = materiale("Corallo")
    c = N.nodo("ShaderNodeTexCoord").outputs["Object"]
    sporco = N.rum(c, 9.0, 5.0, 0.6)
    N.metti(b.inputs["Base Color"], N.mix(N.mappa(sporco, 0.45, 0.8, 0.0, 0.25), "#fb6e48", "#de5634"))
    N.metti(b.inputs["Roughness"], N.mappa(sporco, 0.3, 0.7, 0.30, 0.46))
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.18
    N.metti(b.inputs["Normal"], N.rilievo(N.rum(c, 260.0, 2.0), 0.05, 0.0004))  # buccia d'arancia della vernice a polvere
    return m


def _acciaio():
    m, N, b, _ = materiale("Acciaio")
    c = N.nodo("ShaderNodeTexCoord").outputs["Object"]
    r = N.rum(c, 60.0, 4.0, 0.7)
    N.metti(b.inputs["Base Color"], N.mix(r, "#c9ccd0", "#8f9398"))
    N.metti(b.inputs["Roughness"], N.mappa(r, 0.3, 0.7, 0.24, 0.45))
    b.inputs["Metallic"].default_value = 1.0
    return m


def _zinco():
    m, N, b, _ = materiale("Zinco")
    r = N.rum(N.nodo("ShaderNodeTexCoord").outputs["Object"], 45.0, 3.0, 0.6)
    N.metti(b.inputs["Base Color"], N.mix(r, "#74736f", "#55544f"))
    b.inputs["Metallic"].default_value = 0.25
    b.inputs["Roughness"].default_value = 0.7
    return m


def _canapa():
    """Trefolo: fili ritorti in senso opposto alla corda, valli scure, zona delle mani piu' scura e liscia."""
    m, N, b, _ = materiale("Corda")
    s, v, caso = N.xyz(N.attr("corda", uscita="Vector"))
    z = N.attr("quota")
    grana = N.rum(N.vet(N.m("MULTIPLY", s, 260.0), N.m("MULTIPLY", v, 9.0), caso), 1.0, 3.0, 0.65)
    fili = N.m("SINE", N.m("MULTIPLY", N.m("SUBTRACT", N.m("MULTIPLY", v, 7.0), N.m("MULTIPLY", s, 95.0)), nt.TAU))
    h = N.m("ADD", N.m("MULTIPLY", fili, 0.5), N.m("MULTIPLY", grana, 0.9))
    lungo = N.rum(N.vet(N.m("MULTIPLY", s, 7.0), 0.0, caso), 1.0, 3.0)
    col = N.mix(N.mappa(h, -0.25, 0.95), "#a8743a", "#e6c288")
    col = N.mix(N.mappa(lungo, 0.35, 0.75, 0.0, 0.35), col, "#b98d55")
    mani = N.m("MULTIPLY", N.mappa(z, 0.60, 0.70), N.mappa(z, 0.95, 0.81))
    col = N.mix(N.m("MULTIPLY", mani, 0.62), col, "#75502b")
    N.metti(b.inputs["Base Color"], col)
    N.metti(b.inputs["Roughness"], N.m("SUBTRACT", 0.88, N.m("MULTIPLY", mani, 0.22)))
    b.inputs["Specular IOR Level"].default_value = 0.25
    b.inputs["Sheen Weight"].default_value = 0.25
    N.metti(b.inputs["Normal"], N.rilievo(h, 0.7, 0.0009))
    return m


def _usura_seduta(N):
    x, y, _ = N.xyz(N.attr("posto", uscita="Vector"))
    d = N.v("LENGTH", N.vet(N.m("DIVIDE", x, 0.19), N.m("DIVIDE", y, 0.105), 0.0))
    return N.mappa(N.m("ADD", d, N.m("MULTIPLY", N.rum(N.vet(x, y, 0.0), 22.0, 3.0), 0.5)), 1.45, 0.7)


# --- pezzi ------------------------------------------------------------------

def _piastra(sagoma, spessore, smusso=0.0012):
    """Lamiera: sagoma chiusa (n, 2) nel piano YZ, spessore lungo X, centrata in x = 0."""
    import bmesh
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((-spessore / 2, y, z)) for y, z in sagoma])
    e = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(spessore, 0, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sp = [x for x in bm.edges if x.calc_face_angle(0) > 1.2]
    bmesh.ops.bevel(bm, geom=sp, offset=smusso, segments=2, profile=0.5, affect="EDGES")
    return nt._da_bmesh(bm)


def _raccorda(punti, r, n=7):
    """Poligono con gli angoli arrotondati di raggio r (scalare o uno per angolo)."""
    p = np.asarray(punti, float)
    r = np.broadcast_to(r, len(p))
    fuori = []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        mezzo = math.acos(np.clip(u @ w, -1, 1)) / 2
        t = r[i] / math.tan(mezzo)
        centro = b + (u + w) / np.linalg.norm(u + w) * r[i] / math.sin(mezzo)
        p0, p1 = b + u * t - centro, b + w * t - centro
        a0, a1 = math.atan2(p0[1], p0[0]), math.atan2(p1[1], p1[0])
        a1 = a0 + (a1 - a0 + math.pi) % nt.TAU - math.pi
        fuori += [centro + r[i] * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(a0, a1, n)]
    return np.array(fuori)


def _asta_x(x, y, z, r, lung, lati=28, smusso=0.001):
    V, F = cilindro(r, lung, lati, smusso)
    return ruota(V, "Y", 90) + (x, y, z), F


def _bullone(M, x, y, z, verso_x, r=0.011, mat=0):
    """Rondella e testa bombata esagonale, sporgenti lungo verso_x (+-1) dal piano x."""
    M.aggiungi(*_asta_x(x + verso_x * 0.0012, y, z, r * 1.75, 0.0024), mat)
    V, F = cilindro(r * 1.12, 0.008, 6, 0.0012)
    M.aggiungi(ruota(ruota(V, "Z", 17 + 900 * y), "Y", 90) + (x + verso_x * 0.0062, y, z), F, mat)
    th = np.linspace(0, math.pi / 2, 7)
    P = np.c_[x + verso_x * (0.010 + 0.0048 * np.sin(th)), np.full(7, y), np.full(7, z)]
    V, F, *_ = tubo(P, np.maximum(r * 0.9 * np.cos(th), 1e-4), 20)
    M.aggiungi(V, F, mat)


def _trefoli(M, P, raggio=CORDA_RAGGIO, passo=0.062, lati=12, seme=0):
    """Corda a tre trefoli geometrici avvolti sul percorso P. Ritorna i trefoli per la peluria."""
    _, N, B = terne(P)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    rt = raggio / 2.1547          # tre cerchi tangenti inscritti in un cerchio di raggio dato
    fuori = []
    for k in range(3):
        a = nt.TAU * (s / passo + k / 3)
        Q = P + (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B) * (raggio - rt * 1.04)
        V, F, u, v = tubo(Q, rt * 1.04, lati)   # un filo di compenetrazione: i trefoli veri si schiacciano
        M.aggiungi(V, F, 0, corda=np.c_[u, v, np.full(len(u), seme * 3.1 + k)], quota=V[:, 2])
        fuori.append(V.reshape(len(P), lati, 3))
    return fuori


def _legatura(M, x, z0, z1, giri, r=0.0032, seme=0):
    """Spago cerato avvolto attorno a due corde affiancate lungo y."""
    t = np.linspace(0, 1, giri * 40)
    a = t * giri * nt.TAU
    c, s = np.cos(a), np.sin(a)
    # sezione a stadio: due semicerchi attorno alle corde e tratti dritti in mezzo
    q = CORDA_RAGGIO + r * 0.8
    P = np.c_[x + q * np.sign(s) * np.abs(s) ** 0.8, (q + CORDA_RAGGIO * 0.92) * np.sign(c) * np.abs(c) ** 0.8, z0 + (z1 - z0) * t]
    V, F, u, v = tubo(P, r, 8)
    M.aggiungi(V, F, 0, corda=np.c_[u, v, np.full(len(u), 50.0 + seme)], quota=np.zeros(len(u)))


def _cavalletto(lato, m_legno, m_corallo, m_acciaio, m_zinco):
    """Un cavalletto ad A completo in un solo oggetto, cosi' si puo' nascondere alla camera da solo."""
    M = Maglia()
    x = lato * MONTANTE_X
    alto = np.array([x, 0.0, CIMA_Z])
    for sy in (-1, 1):
        basso = np.array([x, sy * PIEDE_Y * 1.05, CIMA_Z * (1 - 1.05)])
        L = np.linalg.norm(alto - basso) + 0.12
        d = (alto - basso) / np.linalg.norm(alto - basso)
        da, a = basso, basso + d * L
        # terna locale di allinea(): serve per portare in locale i piani di taglio del vertice
        R = np.array([allinea([e], da, a)[0] for e in np.eye(3)]) - (da + a) / 2
        inl = lambda p, n: ((R @ (np.array(p) - (da + a) / 2)).tolist(), (R @ np.array(n, float)).tolist())
        V, F = scatola((0.09, 0.112, L), 0.007, 3, [inl((x, 0.0008 * sy, 0), (0, -sy, 0)), inl((x, 0, 2.665), (0, 0, 1))])
        M.aggiungi(allinea(V, da, a), F, 0, fibra=asse_legno(M, V, F))
        # scarpa zincata che stacca il legno da terra
        V, F = scatola((0.1, 0.122, 0.26), 0.002, 1)
        c = basso + d * 0.16
        M.aggiungi(allinea(V, c - d * 0.13, c + d * 0.13), F, 3)
    # piastra di testa a trapezio, trave saldata al centro; bordi e bulloni seguono l'asse dei montanti
    segue = lambda z, scarto: (CIMA_Z - z) * PIEDE_Y / CIMA_Z + scarto
    xi = x - lato * 0.045
    sag = _raccorda([(-segue(2.622, 0.043), 2.622), (-segue(2.40, 0.032), 2.40), (segue(2.40, 0.032), 2.40), (segue(2.622, 0.043), 2.622)], (0.016, 0.02, 0.02, 0.016))
    V, F = _piastra(sag, 0.008, 0.0016)
    M.aggiungi(V + (xi - lato * 0.004, 0, 0), F, 1)
    for z, scarto in ((2.600, 0.017), (2.490, 0.009), (2.425, 0.015)):
        for y in (-segue(z, scarto), segue(z, scarto)):
            _bullone(M, xi - lato * 0.008, y, z, -lato, 0.0085, 2)
            _bullone(M, x + lato * 0.045, y, z, lato, 0.0085, 2)
    # cordone di saldatura attorno alla trave
    a = np.linspace(0, nt.TAU, 72, endpoint=False)
    P = np.c_[np.full(72, xi - lato * 0.009), TRAVE_R * np.cos(a), TRAVE_Z + TRAVE_R * np.sin(a)]
    V, F, *_ = tubo(P, 0.0045 + 0.0006 * np.sin(a * 36), 8, chiuso=True)
    M.aggiungi(V, F, 1)
    ob = M.oggetto(f"Cavalletto_{'dx' if lato > 0 else 'sx'}", (m_legno, m_corallo, m_acciaio, m_zinco))
    ob.modifiers.new("Normali", "WEIGHTED_NORMAL").weight = 90
    return ob


def _trave(m_corallo, m_acciaio):
    M = Maglia()
    M.aggiungi(*_asta_x(0, 0, TRAVE_Z, TRAVE_R, 2 * (MONTANTE_X - 0.045), 96, 0.0), 0)
    for sx in (-1, 1):
        x = sx * CORDA_X
        M.aggiungi(*_asta_x(x, 0, TRAVE_Z, TRAVE_R + 0.0045, 0.078, 96, 0.0016), 0)      # fascia
        g = 0.026
        sag = _raccorda([(-0.043, TRAVE_Z - 0.02), (-0.024, PERNO_Z - 0.024), (0.024, PERNO_Z - 0.024), (0.043, TRAVE_Z - 0.02)],
                        (0.004, 0.021, 0.021, 0.004))
        for k in (-1, 1):                                                                 # orecchie
            V, F = _piastra(sag, 0.007)
            M.aggiungi(V + (x + k * g, 0, 0), F, 0)
            _bullone(M, x + k * (g + 0.0035), 0, PERNO_Z, k, 0.0095, 1)
            for a in (52, 128):                                                           # grani di bloccaggio della fascia
                y, z = (TRAVE_R + 0.005) * math.cos(math.radians(a)), (TRAVE_R + 0.005) * math.sin(math.radians(a))
                V, F = cilindro(0.0055, 0.005, 20)
                M.aggiungi(ruota(V, "X", a - 90) + (x + k * 0.022, y, TRAVE_Z + z), F, 1)
        M.aggiungi(*_asta_x(x, 0, PERNO_Z, 0.0075, 0.06), 1)                              # perno
    ob = M.oggetto("Trave", (m_corallo, m_acciaio))
    ob.modifiers.new("Normali", "WEIGHTED_NORMAL").weight = 90
    return ob


def _percorso_corda(x):
    """Dalla coda superiore, attorno alla redancia, giu' fino alla seduta, sotto e di nuovo su."""
    q, f = CORDA_RAGGIO, _FORO_Y
    z0, r = 2.328, 0.0275
    arco = [(r * math.cos(a), z0 + r * math.sin(a)) for a in np.linspace(math.radians(195), math.radians(-15), 11)]
    s = SEDUTA_Z - SEDUTA[2]
    yz = [(-q, 2.150), (-q, 2.18), (-q * 1.02, 2.212), (-0.0165, 2.256)] + arco + [(0.0165, 2.256), (q * 1.02, 2.212), (q, 2.18), (q * 0.9, 2.155)]
    yz += [(0.003, 2.125), (0, 2.10), (0, 2.0)] + [(0, z) for z in np.arange(1.9, 0.75, -0.1)] + [(0, 0.71), (0, 0.665)]
    yz += [(-0.004, 0.638), (-q, 0.61), (-q, 0.565), (-0.0165, 0.54), (-0.036, 0.495), (-0.055, 0.450), (-f, SEDUTA_Z), (-f, s + 0.004)]
    yz += [(-f + 0.007, s - q * 0.9), (-f + 0.026, s - q * 1.05), (0, s - q * 1.05), (f - 0.026, s - q * 1.05), (f - 0.007, s - q * 0.9)]
    yz += [(f, s + 0.004), (f, SEDUTA_Z), (0.055, 0.450), (0.036, 0.495), (0.0165, 0.54), (q, 0.565), (q, 0.61), (q * 1.05, 0.632)]
    yz = np.array(yz)
    return curva(np.c_[np.full(len(yz), x), yz], 1050)


def _corde(mat, m_acciaio, rng):
    M, peli = Maglia(), []
    for i, x in enumerate((-CORDA_X, CORDA_X)):
        P = _percorso_corda(x)
        for S in _trefoli(M, P, seme=i):
            peli.append(S)
        _legatura(M, x, 0.562, 0.612, 8, seme=i)
        _legatura(M, x, 2.158, 2.215, 9, seme=i + 5)
    corde = M.oggetto("Corde", (mat,))

    # peluria: fibre corte quasi tangenti ai trefoli, il dettaglio che toglie l'aria di plastica
    n = 7000
    B, D = [], []
    for S in peli:
        c = S.mean(1)
        T = np.gradient(c, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        i, j = rng.integers(4, len(S) - 4, n), rng.integers(0, S.shape[1], n)
        out = S[i, j] - c[i]
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        B.append(S[i, j])
        D.append(out * rng.uniform(0.25, 1.0, (n, 1)) + T[i] * rng.choice([-1, 1], (n, 1)) + rng.normal(0, 0.35, (n, 3)))
    B, D = np.concatenate(B), np.concatenate(D)
    D *= (rng.gamma(2.2, 0.0011, len(D)) / np.linalg.norm(D, axis=1))[:, None]
    t = np.linspace(0, 1, 4)[None, :, None]
    ric = rng.normal(0, 0.0007, (len(B), 1, 3)) * t ** 2
    from bl import capelli, principled
    fibra = principled("Peluria", "#dcc095", Roughness=0.7)
    pel = capelli("Peluria", B[:, None] + D[:, None] * t + ric, np.array([[7e-5, 6e-5, 5e-5, 2e-5]]), fibra)

    # redance, piastrine e giunti che si muovono con la corda
    A = Maglia()
    for x in (-CORDA_X, CORDA_X):
        z0, r = 2.328, 0.0275 - CORDA_RAGGIO - 0.0012
        gocce = [(r * math.cos(a), z0 + r * math.sin(a)) for a in np.linspace(math.radians(200), math.radians(-20), 13)]
        gocce = [(-0.0035, 2.248), (-0.0095, 2.285)] + gocce + [(0.0095, 2.285), (0.0035, 2.248)]
        P = curva(np.c_[np.full(len(gocce), x), np.array(gocce)], 90)
        # canale a C: n negativo = verso l'esterno, dove appoggia la corda
        sez = np.array([(-0.0085, -0.0135), (-0.0085, -0.0118), (-0.003, -0.0100), (-0.0006, -0.005), (-0.0002, 0), (-0.0006, 0.005),
                        (-0.003, 0.0100), (-0.0085, 0.0118), (-0.0085, 0.0135), (0.0, 0.0118), (0.0014, 0.006), (0.0016, 0), (0.0014, -0.006), (0.0, -0.0118)])
        V, F, *_ = tubo(P, 1.0, sezione=sez)
        A.aggiungi(V, F, 0)
        sag = _raccorda([(-0.0145, PERNO_Z + 0.0145), (-0.0125, 2.323), (0.0125, 2.323), (0.0145, PERNO_Z + 0.0145)], (0.0144, 0.0124, 0.0124, 0.0144))
        for k in (-1, 1):
            V, F = _piastra(sag, 0.004, 0.0008)
            A.aggiungi(V + (x + k * 0.0165, 0, 0), F, 0)
            _bullone(A, x + k * 0.0185, 0, 2.3365, k, 0.0058, 0)
        A.aggiungi(*_asta_x(x, 0, 2.3365, 0.0062, 0.036), 0)
        A.aggiungi(*_asta_x(x, 0, PERNO_Z, 0.0165, 0.028, 40), 0)      # mozzo del cuscinetto
        for k in (-1, 1):
            A.aggiungi(*_asta_x(x + k * 0.0205, 0, PERNO_Z, 0.0125, 0.003), 0)
        for y in (-_FORO_Y, _FORO_Y):                                   # occhielli nei fori della seduta
            a = np.linspace(0, nt.TAU, 40, endpoint=False)
            P = np.c_[x + 0.0125 * np.cos(a), y + 0.0125 * np.sin(a), np.full(40, SEDUTA_Z + 0.0004)]
            V, F, *_ = tubo(P, 0.0018, 10, chiuso=True)
            A.aggiungi(V, F, 0)
    giunti = A.oggetto("Giunti", (m_acciaio,), angolo=40)
    return corde, pel, giunti


def _seduta(mat):
    """Tavola piatta: contorno a rettangolo raccordato, bordo a mezzo toro."""
    lx, ly, sp = SEDUTA
    R, b = 0.045, 0.0125
    prof = np.linspace(-math.pi / 2, math.pi / 2, 13)
    anelli = []
    for a in prof:
        dentro = b * (1 - math.cos(a))
        z = (sp / 2 - b) * np.sign(a) + b * math.sin(a)
        c = _raccorda([(-lx / 2 + dentro, -ly / 2 + dentro), (lx / 2 - dentro, -ly / 2 + dentro),
                       (lx / 2 - dentro, ly / 2 - dentro), (-lx / 2 + dentro, ly / 2 - dentro)], R - dentro, 12)
        # punti anche sui lati dritti: con le sole curve d'angolo l'ombreggiatura faceva una piega
        t = np.linspace(0, 1, 16, endpoint=False)[:, None]
        c = np.concatenate([p + (q - p) * t if i % 12 == 11 else p[None] for i, (p, q) in enumerate(zip(c, np.roll(c, -1, axis=0)))])
        anelli.append(np.c_[c, np.full(len(c), z)])
    # le facce piane hanno un anello interno, cosi' l'ombreggiatura del bordo non si allarga sul piatto
    interno = lambda c: c * (1 - 0.006 / (lx / 2), 1 - 0.006 / (ly / 2), 1)
    anelli = [interno(anelli[0]), *anelli, interno(anelli[-1])]
    k, n = len(anelli[0]), len(anelli)
    V = np.concatenate(anelli)
    i, j = np.arange(n - 1)[:, None], np.arange(k)[None]
    F = [np.stack([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j], -1).reshape(-1, 4),
         np.arange(k)[::-1][None], ((n - 1) * k + np.arange(k))[None]]
    M = Maglia()
    fibra = V[:, [2, 1, 0]] + (0.0, 0.0005, 5.3)                      # il bordo non cade sulla giunta; quattro doghe incollate, giunto centrale in y = 0
    M.aggiungi(V + (0, 0, SEDUTA_Z - sp / 2), F, 0, fibra=fibra, posto=V)
    return M.oggetto("Seduta", (mat,))


def costruisci(seme=3):
    """Costruisce l'altalena in posizione di riposo. Ritorna un dizionario con perno, cavalletti e pezzi."""
    rng = np.random.default_rng(seme)
    m_legno = legno("Larice lamellare", "#e2b577", "#b57a43", lamella=0.0375)
    m_sedile = legno("Larice seduta", "#dcaa6c", "#9c6233", lamella=0.05, ruvido=0.66, usura=_usura_seduta)
    # vista di striscio, la zona lucidata rifletteva il cielo e sembrava una chiazza bianca
    m_sedile.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.05
    m_cor, m_acc, m_zin, m_corda = _corallo(), _acciaio(), _zinco(), _canapa()
    pezzi = dict(sx=_cavalletto(-1, m_legno, m_cor, m_acc, m_zin), dx=_cavalletto(1, m_legno, m_cor, m_acc, m_zin), trave=_trave(m_cor, m_acc))
    perno = bpy.data.objects.new("Perno", None)
    perno.empty_display_size = 0.2
    perno.location = (0, 0, PERNO_Z)
    bpy.context.scene.collection.objects.link(perno)
    corde, peluria, giunti = _corde(m_corda, m_acc, rng)
    mobili = [_seduta(m_sedile), corde, peluria, giunti]
    for o in mobili:
        o.parent = perno
        o.location = (0, 0, -PERNO_Z)     # la geometria e' scritta in coordinate mondo a riposo
    return dict(perno=perno, mobili=mobili, **pezzi)


def verifica(alt):
    """Controlla sul modello costruito le misure promesse a chi modella Leonardo."""
    vl = bpy.context.view_layer

    def punti(o):
        vl.update()
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", co)
        return co.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]

    sed, corda = alt["mobili"][0], alt["mobili"][1]
    s, c = punti(sed), punti(corda)
    assert abs(s[:, 2].max() - SEDUTA_Z) < 5e-4, s[:, 2].max()
    assert np.allclose(np.ptp(s, axis=0), SEDUTA, atol=1e-3), np.ptp(s, axis=0)
    d = c[(c[:, 2] > CORDA_DRITTA[0]) & (c[:, 2] < CORDA_DRITTA[1]) & (c[:, 0] > 0)]
    raggio = np.hypot(d[:, 0] - CORDA_X, d[:, 1]).max()
    assert abs(raggio - CORDA_RAGGIO) < 5e-4, raggio
    libero = min(np.abs(punti(alt[k])[:, 0]).min() for k in ("sx", "dx")) - SEDUTA[0] / 2
    assert libero > 0.6, libero
    alt["perno"].rotation_euler.x = math.radians(40)
    m = punti(sed)
    alt["perno"].rotation_euler.x = 0
    centro = np.array([0, *(m[:, 1:].max(0) + m[:, 1:].min(0)) / 2])
    print(f"VERIFICA seduta ok, raggio corda {raggio * 1000:.2f} mm, liberi per lato {libero:.2f} m, a +40 gradi seduta in y={centro[1]:.2f} z={centro[2]:.2f}")
    vl.update()
