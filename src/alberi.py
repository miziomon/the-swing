"""Alberi, cespugli e foglie: scheletro a colonizzazione dello spazio, rami a legge di pipe, rametti istanziati."""
import math

import bpy
import numpy as np

import natura as nt
from natura import TAU, Maglia, curva, fbm, foschia, materiale, rumore, tubo


# --- materiali --------------------------------------------------------------

def lamina(nome, base, luce, secca="#c9ad5a", nebbia=True, trasl=0.42, ruvido=0.42):
    """Foglia o filo: superficie appena cerosa piu' una parte traslucida, piu' gialla, che si accende in controluce."""
    m, N, b, out = materiale(nome)
    s, t = N.attr("seme"), N.attr("tinta", istanza=True)
    col = N.mix(N.mappa(N.m("ADD", N.m("MULTIPLY", s, 0.5), N.m("MULTIPLY", t, 0.5)), 0.2, 0.8), base, luce)
    col = N.mix(N.m("GREATER_THAN", s, 0.985), col, secca)
    costa = N.attr("costa")                               # nervatura centrale piu' chiara
    col = N.mix(N.m("MULTIPLY", costa, 0.3), col, luce)
    N.metti(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = ruvido
    b.inputs["Specular IOR Level"].default_value = 0.35
    tr = N.nodo("ShaderNodeBsdfTranslucent", N.mix(0.45, col, "#c3d94a"))
    mx = N.nodo("ShaderNodeMixShader", trasl, b.outputs[0], tr.outputs[0])
    N.nt.links.new(mx.outputs[0], out.inputs[0])
    if nebbia:
        foschia(N, out)
    return m


def corteccia(nome="Corteccia", chiaro="#8a7059", scuro="#4a382b"):
    m, N, b, out = materiale(nome)
    x, y, z = N.xyz(N.nodo("ShaderNodeTexCoord").outputs["Object"])
    onda = N.rum(N.vet(x, y, z), 2.5, 3.0)
    p = N.vet(N.m("ADD", x, N.m("MULTIPLY", onda, 0.12)), N.m("ADD", y, N.m("MULTIPLY", onda, 0.12)), N.m("MULTIPLY", z, 0.16))
    # solchi: creste di rumore stirate lungo il tronco, su due scale
    cresta = lambda sc: N.m("ABSOLUTE", N.m("SUBTRACT", N.rum(p, sc, 3.0, 0.55, 0.6), 0.5))
    s = N.mappa(N.m("ADD", cresta(17.0), N.m("MULTIPLY", cresta(38.0), 0.5)), 0.01, 0.17)
    fine = N.rum(N.vet(x, y, N.m("MULTIPLY", z, 0.4)), 60.0, 5.0, 0.65)
    h = N.m("ADD", s, N.m("MULTIPLY", fine, 0.5))
    col = N.mix(N.mappa(h, 0.25, 1.35), scuro, chiaro)
    muschio = N.m("MULTIPLY", N.mappa(z, 1.1, 0.0), N.mappa(N.rum(N.vet(x, y, z), 5.0, 4.0), 0.48, 0.68))
    col = N.mix(N.m("MULTIPLY", muschio, 0.55), col, "#6f7a35")
    N.metti(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = 0.88
    b.inputs["Specular IOR Level"].default_value = 0.2
    N.metti(b.inputs["Normal"], N.rilievo(h, 0.9, 0.018))
    foschia(N, out)
    return m


# --- foglie -----------------------------------------------------------------

def foglia(rng, lung=0.085, larg=0.5, k=5):
    """Lamina ovata con apice acuto, piegata sulla nervatura e arcuata. Base in origine, lungo +X, normale +Z."""
    t = np.linspace(0, 1, k)
    w = lung * larg * 0.5 * (np.sin(math.pi * t ** 0.72) ** 0.85) * (1 - 0.15 * t)
    w[0], w[-1] = lung * 0.012, lung * 0.004
    arco, piega = rng.uniform(0.15, 0.75), rng.uniform(0.15, 0.45)
    a = arco * t
    x, z = lung * np.cumsum(np.r_[0, np.cos(a[1:])]) / (k - 1), -lung * np.cumsum(np.r_[0, np.sin(a[1:])]) / (k - 1)
    V = np.empty((k, 3, 3))
    for j, s in enumerate((-1, 0, 1)):
        onda = 0.10 * lung * np.sin(t * 9 + s * 2 + rng.uniform(0, 6)) * abs(s) * t
        V[:, j] = np.c_[x, s * w * math.cos(piega), z + abs(s) * w * math.sin(piega) + onda]
    i = np.arange(k - 1)[:, None]
    j = np.arange(2)[None]
    F = np.stack([i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1], -1).reshape(-1, 4)
    return V.reshape(-1, 3), F, np.tile([0.0, 1.0, 0.0], k)


def _orienta(V, dir_, su):
    """X locale su dir_, Z locale il piu' possibile verso su."""
    d = dir_ / np.linalg.norm(dir_)
    n = su - d * (su @ d)
    n /= np.linalg.norm(n) + 1e-9
    return V[:, :1] * d + V[:, 1:2] * np.cross(n, d) + V[:, 2:] * n


def rametto(rng, mats, nome, lung=0.30, foglie=12, misura=0.088, larg=0.52, k=5):
    """Rametto lungo +Z con foglie alterne: il modello istanziato migliaia di volte nelle chiome."""
    M = Maglia()
    pend = rng.uniform(0.1, 0.35)
    az = rng.uniform(0, TAU)
    t = np.linspace(0, 1, 6)
    P = np.c_[np.cos(az) * pend * lung * t ** 2, np.sin(az) * pend * lung * t ** 2, lung * t]
    V, F, *_ = tubo(P, np.linspace(0.0032, 0.0012, 6), 5)
    M.aggiungi(V, F, 1, seme=0.0)
    for i in range(foglie):
        u = 0.12 + 0.88 * (i + rng.uniform(0, 0.6)) / foglie
        q = np.array([np.interp(u, t, P[:, c]) for c in range(3)])
        a = i * 2.4 + rng.uniform(-0.5, 0.5)
        su = rng.uniform(0.15, 0.9) + (1.2 if i == foglie - 1 else 0)
        d = np.array([math.cos(a), math.sin(a), su])
        V, F, c = foglia(rng, misura * rng.uniform(0.65, 1.15), larg * rng.uniform(0.9, 1.12), k)
        V[:, 0] += misura * 0.18                                   # picciolo
        n = np.array([-d[0] * 0.5, -d[1] * 0.5, 1.0]) + rng.normal(0, 0.35, 3)
        M.aggiungi(_orienta(V, d, n) + q, F, 0, seme=rng.random(), costa=c)
    return M.oggetto(nome, mats, collega=False)


# --- scheletro --------------------------------------------------------------

def scheletro(rng, tronco, lobi, n_attrattori=2600, passo=0.13, influenza=1.6, morte=0.30, inclina=0.05):
    """Colonizzazione dello spazio (Runions 2007). lobi: lista (centro, raggio) che danno la forma alla chioma.

    Ritorna nodi (n, 3), genitori (n,), con ogni figlio dopo il genitore.
    """
    vol = np.array([r ** 2.4 for _, r in lobi])
    chi = rng.choice(len(lobi), n_attrattori, p=vol / vol.sum())
    d = rng.normal(size=(n_attrattori, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    C, R = np.array([c for c, _ in lobi]), np.array([r for _, r in lobi])
    A = C[chi] + d * (R[chi] * rng.random(n_attrattori) ** 0.42)[:, None] * (1, 1, 0.82)
    z = np.arange(0, tronco + 1e-6, passo)
    f = rng.uniform(0, TAU, 2)
    nodi = [np.array([0.10 * math.sin(h * 1.1 + f[0]) * h / tronco, 0.10 * math.sin(h * 0.9 + f[1]) * h / tronco, h]) for h in z]
    pad = list(range(-1, len(nodi) - 1))
    P = np.array(nodi)
    D = np.linalg.norm(A[:, None] - P[None], axis=2)
    vic, dist = D.argmin(1), D.min(1)
    viste = set()
    for giro in range(260):
        att = dist < (influenza if giro > 14 else 6.0)
        if not att.any():
            break
        u, inv = np.unique(vic[att], return_inverse=True)
        v = A[att] - P[vic[att]]
        v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
        g = np.zeros((len(u), 3))
        np.add.at(g, inv, v)
        g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
        g += rng.normal(0, 0.16, g.shape) + (0, 0, inclina)
        g /= np.linalg.norm(g, axis=1, keepdims=True)
        nuovi, da = [], []
        for i, gg in zip(u, g):
            chiave = (int(i), *np.round(gg * 3).astype(int))       # evita che due attrattori opposti blocchino la crescita
            if chiave not in viste:
                viste.add(chiave)
                nuovi.append(P[i] + gg * passo)
                da.append(int(i))
        if not nuovi:
            break
        Q = np.array(nuovi)
        D = np.linalg.norm(A[:, None] - Q[None], axis=2)
        j = D.argmin(1)
        dm = D[np.arange(len(A)), j]
        m = dm < dist
        vic[m], dist[m] = len(P) + j[m], dm[m]
        P = np.vstack([P, Q])
        pad += da
        vivi = dist > morte
        A, vic, dist = A[vivi], vic[vivi], dist[vivi]
        if not len(A):
            break
    return P, np.array(pad)


def _raggi(P, pad, r_tronco, esp=2.35, punta=0.004):
    s = np.zeros(len(P))
    figli = np.bincount(pad[1:], minlength=len(P))
    for i in range(len(P) - 1, 0, -1):
        if not figli[i]:
            s[i] = punta ** esp
        s[pad[i]] += s[i]
    r = s ** (1 / esp)
    # scala i rami grossi al tronco voluto lasciando ferme le punte
    k = math.log(r_tronco / punta) / math.log(r[0] / punta)
    return punta * (r / punta) ** k, figli


def _catene(P, pad, r):
    """Percorsi continui che a ogni biforcazione seguono il figlio piu' grosso."""
    figli = [[] for _ in P]
    for i, p in enumerate(pad):
        if p >= 0:
            figli[p].append(i)
    pila, fuori = [(0, -1)], []
    while pila:
        i, g = pila.pop()
        c = [g] if g >= 0 else []
        while True:
            c.append(i)
            if not figli[i]:
                break
            o = sorted(figli[i], key=lambda j: -r[j])
            pila += [(j, i) for j in o[1:]]
            i = o[0]
        if len(c) > 1:
            fuori.append(c)
    return fuori


def legname(P, pad, r, fine=0.0045, fuso=0.03, seme=0):
    """Due pezzi: rami grossi fusi in un'unica superficie (niente giunti fra tubi) e rami sottili come tubi."""
    grossi, sottili = Maglia(), Maglia()
    for c in _catene(P, pad, r):
        c = np.array(c)
        q, rr = P[c].copy(), r[c].copy()
        if pad[c[1]] == c[0] and c[0] != 0:
            rr[0] = min(rr[0], rr[1] * 1.35)                      # collare all'attaccatura
        q[1:-1] = q[1:-1] * 0.5 + (q[:-2] + q[2:]) * 0.25          # toglie lo zig-zag del passo fisso
        taglia = rr > fine
        if taglia.sum() < 2:
            continue
        q, rr = q[taglia], rr[taglia]
        g = rr > fuso
        if g.sum() >= 2:
            n = max(6, int(g.sum() * 2.5))
            qq = curva(q[g], n)
            R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, g.sum()), rr[g])
            if c[0] == 0:                                         # radici: il tronco si allarga a contrafforti
                qq[:, 2] -= 0.12 * (1 - np.linspace(0, 1, n)) ** 6
            V, F, *_ = tubo(qq, R, 28 if R[0] > 0.08 else 14)
            if c[0] == 0:
                z = np.maximum(V[:, 2], -0.1)
                a = np.arctan2(V[:, 1], V[:, 0])
                k = 1 + np.exp(-(z + 0.05) / 0.24) * (0.75 + 0.42 * np.sin(a * 5 + 1.3 + seme) + 0.2 * np.sin(a * 3 + seme))
                V[:, :2] *= k[:, None]
            grossi.aggiungi(V, F)
        s0 = max(0, int(np.argmin(g)) - 1) if g.any() else 0
        if len(q) - s0 >= 2 and not g.all():
            V, F, *_ = tubo(curva(q[s0:], max(3, len(q) - s0)), np.interp(
                np.linspace(0, 1, max(3, len(q) - s0)), np.linspace(0, 1, len(q) - s0), rr[s0:]), 8 if rr[s0] > 0.012 else 5)
            sottili.aggiungi(V, F)
    return grossi, sottili


def _fondi(M, voxel, seme):
    """Remesh a voxel, distensione e nodosita' larghe: le biforcazioni diventano un corpo unico."""
    ob = M.oggetto("tmp", collega=True)
    md = ob.modifiers.new("r", "REMESH")
    md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", voxel, True
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.5, 5
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    n = len(me.vertices)
    V, No = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", V)
    me.vertices.foreach_get("normal", No)
    V, No = V.reshape(-1, 3), No.reshape(-1, 3)
    x, y, z = V.T
    d = 0.020 * fbm(x * 5, y * 5, z * 1.6, 3, seme=seme) + 0.012 * fbm(x * 22, y * 22, z * 3.0, 2, seme=seme + 5)
    V = V + No * (d * nt.sfuma(0.0, 0.25, 0.02 + np.abs(d) * 4 + 0.1))[:, None]
    F = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", F)
    tot = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", tot)
    assert (tot == 4).all()
    bpy.data.meshes.remove(me)
    return V, F.reshape(-1, 4)


def punti_chioma(rng, P, pad, r, figli, quanti, r_max=0.016):
    """Dove attaccare i rametti: rami sottili, orientati lungo la crescita e verso l'esterno."""
    T = P - P[np.maximum(pad, 0)]
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    ok = np.flatnonzero((r < r_max) & (np.arange(len(P)) > 10))
    peso = np.where(figli[ok] == 0, 2.5, 1.0)
    i = rng.choice(ok, quanti, p=peso / peso.sum())
    c = P[ok].mean(0)
    est = P[i] - c
    est /= np.linalg.norm(est, axis=1, keepdims=True) + 1e-9
    D = T[i] * 0.7 + est * 0.55 + rng.normal(0, 0.45, (quanti, 3)) + (0, 0, 0.05)
    return P[i] - T[i] * rng.uniform(0, 0.13, (quanti, 1)), D


def lobi_chioma(rng, base, alto, raggio, n):
    """Chioma a masse distinte: un nucleo e n lobi a quinconce, cosi' restano i vuoti di cielo."""
    c = np.array([0, 0, (base + alto) / 2])
    h = (alto - base) / 2
    lobi = [(c + (0, 0, h * 0.1), raggio * 0.55)]
    for i in range(n):
        a = i * 2.39996 + rng.uniform(-0.3, 0.3)
        q = -0.75 + 1.65 * (i + 0.5) / n
        s = math.sqrt(max(0.0, 1 - min(1, abs(q)) ** 2.2))
        k = rng.uniform(0.62, 0.86)
        lobi.append((c + np.array([math.cos(a) * raggio * s * k, math.sin(a) * raggio * s * k, q * h * 0.82]), raggio * rng.uniform(0.30, 0.44)))
    return lobi


def albero_principale(nome, pos, rametti, m_cort, seme=11, tronco=1.75, base=2.0, alto=6.6, raggio=2.7, r_tronco=0.21,
                      quanti=5200, attrattori=3000, lobi=15, giro=0.0, misura=1.0):
    """Albero vero e proprio: legname in mesh, chioma a rametti istanziati (ognuno con tinta e vento propri)."""
    rng = np.random.default_rng(seme)
    P, pad = scheletro(rng, tronco, lobi_chioma(rng, base, alto, raggio, lobi), attrattori)
    r, figli = _raggi(P, pad, r_tronco)
    grossi, sottili = legname(P, pad, r, seme=seme)
    V, F = _fondi(grossi, 0.018, seme)
    M = Maglia()
    M.aggiungi(V, F)
    M.V += sottili.V
    M.F += [f + M.n for f in sottili.F]
    M.M += sottili.M
    M.A += sottili.A
    legn = M.oggetto(nome, (m_cort,))
    legn.location, legn.rotation_euler.z = pos, giro
    B, D = punti_chioma(rng, P, pad, r, figli, quanti)
    t = np.clip(0.5 + 0.35 * fbm(*(B * 0.9).T, 2, seme=seme) + rng.normal(0, 0.16, quanti), 0, 1)
    ch = nt.semina(nome + " chioma", rametti, B, nt.verso(D, rng.uniform(0, TAU, quanti)),
                   rng.uniform(0.8, 1.25, quanti) * misura, rng.integers(0, len(rametti.objects), quanti), t, 0.35)
    ch.location, ch.rotation_euler.z = pos, giro
    print(f"  {nome}: {len(P)} nodi, {len(V)} vertici di legno", flush=True)
    return legn, ch


def albero_lontano(nome, mats, seme, alto=8.0, raggio=2.9, base=1.4, foglie=16000, misura=0.17, tronco=1.6, r_tronco=0.19, lobi=13):
    """Albero in una sola mesh, da istanziare: foglie grandi e semplici, chioma piena."""
    rng = np.random.default_rng(seme)
    P, pad = scheletro(rng, tronco, lobi_chioma(rng, base, alto, raggio, lobi), 900, passo=0.24, influenza=2.4, morte=0.55)
    r, figli = _raggi(P, pad, r_tronco, punta=0.007)
    grossi, sottili = legname(P, pad, r, fine=0.012, seme=seme)
    M = Maglia()
    for L in (grossi, sottili):
        for a in zip(L.V, L.A):
            M.V.append(a[0]); M.A.append(dict(seme=0.0))
        M.F += [f + M.n for f in L.F]
        M.M += [m + 1 for m in L.M]
        M.n += L.n
    B, D = punti_chioma(rng, P, pad, r, figli, foglie, 0.03)
    B = B + rng.normal(0, 0.16, B.shape)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    # rombo piegato: 4 vertici e 2 triangoli a foglia
    su = rng.normal(0, 0.5, B.shape) + (0, 0, 1)
    W = np.cross(D, su)
    W /= np.linalg.norm(W, axis=1, keepdims=True)
    L = misura * rng.uniform(0.6, 1.25, (foglie, 1))
    N = np.cross(W, D)
    V = np.stack([B, B + D * L * 0.45 + W * L * 0.33 + N * L * 0.1, B + D * L, B + D * L * 0.45 - W * L * 0.33 + N * L * 0.1], 1).reshape(-1, 3)
    F = np.arange(foglie * 4).reshape(-1, 4)
    masse = 0.5 + 0.5 * fbm(*(B * 0.8).T, 2, seme=seme)
    M.aggiungi(V, F, 0, seme=np.repeat(np.clip(masse * 0.7 + rng.random(foglie) * 0.28, 0, 0.98), 4))
    return M.oggetto(nome, mats, collega=False)


def cespuglio(nome, pos, rametti, rng, raggio=0.7, alto=0.75, quanti=420, misura=0.8):
    """Cupola a gobbe di rametti rivolti verso l'esterno, piu' fitta sul guscio."""
    d = rng.normal(size=(quanti, 3))
    d[:, 2] = np.abs(d[:, 2]) * 1.1 - 0.12
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    k = 0.82 + 0.34 * rumore(*(d * 2.1 + pos[0]).T) * 1.2
    s = rng.random(quanti) ** 0.35
    B = d * (raggio, raggio, alto) * (k * s)[:, None]
    B[:, 2] = np.maximum(B[:, 2], 0.02)
    D = d + rng.normal(0, 0.35, d.shape) + (0, 0, 0.35)
    t = np.clip(0.35 + 0.4 * d[:, 2] * s + rng.normal(0, 0.14, quanti), 0, 1)
    ob = nt.semina(nome, rametti, B, nt.verso(D, rng.uniform(0, TAU, quanti)), rng.uniform(0.7, 1.15, quanti) * misura,
                   rng.integers(0, len(rametti.objects), quanti), t, 0.3)
    ob.location = pos
    return ob
