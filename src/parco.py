"""Il parco attorno all'altalena: terreno, prato, fiori, alberi, arredi, cielo e luce.

costruisci(luce="giorno"|"oro", camera=(pos, mira, focale)): la camera serve solo a decidere quanta erba tenere e dove.
Il vento si comanda con natura.vento(forza); il tempo lo prende dal fotogramma.
"""
import math

import bpy
import numpy as np

import alberi
import altalena
import bl
import cielo
import natura as nt
from natura import TAU, Maglia, asse_legno, curva, fbm, foschia, materiale, rumore, ruota, scatola, sfuma, tubo

OVALE = (1.22, 2.12)                        # semiassi della superficie anticaduta (lungo Y l'altalena arriva a 1,3 m)
RECINTO = (0.8, 1.0, 12.5, 9.6)             # centro x, y e semiassi dello steccato
ALBERO = (6.1, 4.6)
OMBRA = (6.3, -5.9)                         # albero fuori campo che screzia di luce il primo piano a destra
SCIVOLO, PANCHINA = (9.7, 5.0), (10.0, 3.3)   # verso di discesa dello scivolo e giro della panchina: 215 e -64 gradi
_quinte = 0.0                               # gradi di cui albero, scivolo e panchina ruotano attorno all'altalena in un'inquadratura

_CUMULI = ((1, 5, 7.5, 21, 0.97), (2, 53, 4.5, 15, 0.9), (3, 26, 2.2, 13, 0.6), (4, 14, 2.6, 10, 0.6),
           (5, 80, 7, 20, 0.92), (6, 104, 6, 16, 0.85), (3, 67, 2.5, 12, 0.6))

# L'arco di luce della guida di stile: giorno (arrivo), ombra (tentativi), ritmo (trova il ritmo), oro (volo).
# nuvole: disposizione, colore al sole, colore in ombra, forza. chioma: dove sta l'albero fuori campo che fa ombra.
# boschetto: alberi fuori campo in piu' (x, y, giro, scala), solo per la loro ombra.
LUCI = {
    "giorno": dict(
        nuvole=(_CUMULI, "#fffdf8", "#cfdcea", 1.7),
        sole=(0.72, -0.28, 0.62), energia=6.2, colore="#ffe9c4", angolo=1.2, cielo=1.25, esposizione=0.36, riempi=("#c3cac9", 0.60),
        vista=1.0, tappe=((0.0, "#e3eff5"), (0.06, "#a6d6f8"), (0.22, "#4a9fe8"), (1.0, "#2468c0")), alone=(),
        nebbia=dict(distanza=1100.0, fredda="#a8cdea", calda="#dbe8ea", forza=1.05, stringe=3.0)),
    "ombra": dict(
        nuvole=(_CUMULI, "#f6f8fa", "#c3d0dc", 1.5), chioma=(3.2, -4.6), satura=0.88,
        boschetto=((3.0, -9.2, 200, 1.35), (7.2, -7.6, 130, 1.2), (9.5, -9.4, 250, 1.35), (9.0, -6.8, 200, 1.7)),
        sole=(0.475, -0.68, 0.56), energia=8.0, colore="#eff0ea", angolo=1.2, cielo=1.4, esposizione=0.28, riempi=("#adc3d4", 0.74),
        vista=0.9, tappe=((0.0, "#dce8ee"), (0.06, "#a9cde6"), (0.22, "#5e9fd6"), (1.0, "#2f68b0")), alone=(),
        nebbia=dict(distanza=1100.0, fredda="#a8c8de", calda="#cfdde2", forza=1.0, stringe=3.0)),
    "ritmo": dict(
        nuvole=(_CUMULI, "#ffe6c0", "#c9bfc0", 1.45),
        sole=(-0.23, 0.92, 0.33), energia=9.0, colore="#ffc27c", angolo=1.4, cielo=0.9, esposizione=0.42, riempi=("#d0c4b2", 0.66),
        vista=1.1, tappe=((0.0, "#ffd08c"), (0.07, "#ffdba6"), (0.19, "#b4d4e2"), (0.38, "#69a8de"), (1.0, "#3a74bc")), alone=(),
        nebbia=dict(distanza=600.0, fredda="#c6c8bc", calda="#ffd9a0", forza=0.95, stringe=3.0)),
    "oro": dict(
        cespuglio=0.62,
        sole=(0.18, 0.98, 0.185), energia=13.0, colore="#ffb35e", angolo=1.6, cielo=0.34, vista=2.1, esposizione=0.55, riempi=("#d8c0a6", 0.72),
        tappe=((0.0, "#ffa92a"), (0.07, "#ffb840"), (0.15, "#ffc666"), (0.27, "#e2c59a"), (0.45, "#9fb6c6"), (1.0, "#4a86c6")),
        alone=(("#ffb050", 12.0, 0.35), ("#ffd08a", 90.0, 0.55), ("#ffd08a", 900.0, 1.3), ("#ffe6b8", 9000.0, 9.0)),
        nebbia=dict(distanza=300.0, fredda="#c39d80", calda="#ffb557", forza=0.8, stringe=5.0)),
}


# Camere scelte con Leonardo in posa: le voci della posa (ampiezza, gesto, testa, gambe) sono spiegate in lookdev_camere.metti.
# scena_5b: 10 gradi dal profilo verso il viso. Di piu' e il montante vicino copre gambe e poi viso; di meno e la corda copre la guancia.
# Con 22 gradi di altalena la punta della scarpa tocca il montante vicino, con 20 resta staccata.
# scena_7: quasi di fronte e in controluce, sole dietro i ricci all'apice. Lontana e con focale lunga: da vicino e dal basso si vedono suole,
# seduta e mento. fuoco: alle fasi 0, 1 e 2, segue il viso. quinte=-25 porta l'albero fuori dal cielo dietro di lui.
CAMERE = {
    "scena_5b": dict(luce="ritmo", pos=(-4.43, -0.78, 0.45), mira=(0.0, -0.2, 0.8), focale=50, fstop=1.0, fuoco=4.4, ampiezza=20, gesto=(0.6, 0.7),
                    licenze=dict(sgombra=True, nebbia=800.0, quinte=-5.0)),
    "scena_7": dict(luce="oro", pos=(-0.87, -5.67, 0.55), mira=(0.08, -0.4, 0.90), focale=51, fstop=1.4, fuoco=(6.5, 5.65, 4.8), ampiezza=40, gesto=(0.6, 0.4),
                    testa=(-25, 0, 28), gambe=(8, 25), espressione="gioia", licenze=dict(quinte=-25.0)),
}


# --- terreno ----------------------------------------------------------------

def _ovale(x, y):
    """Meno di 1 dentro la superficie anticaduta; il bordo e' appena irregolare."""
    return np.hypot(x / OVALE[0], y / OVALE[1]) * (1 + 0.035 * rumore(x * 2.3, y * 2.3, seme=4))


def _recinto(x, y):
    cx, cy, a, b = RECINTO
    return (np.abs((x - cx) / a) ** 3 + np.abs((y - cy) / b) ** 3) ** (1 / 3)


_COLLI = None


def altezza(x, y):
    """Quota del terreno: piano sotto l'altalena, ondulato nel prato, dossi oltre lo steccato, colline lontane."""
    global _COLLI
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.hypot(x, y)
    z = (0.11 * fbm(x * 0.16, y * 0.16, 0, 3, seme=1) + 0.035 * fbm(x * 0.7, y * 0.7, 0, 2, seme=2)) * sfuma(1.9, 4.5, d)
    fuori = sfuma(1.0, 2.6, _recinto(x, y))
    for cx, cy, h, s in ((34, 36, 3.0, 19), (-34, 46, 2.6, 20), (40, -8, 0.7, 17), (4, 75, -5.5, 34), (-40, -20, 3, 22), (48, 10, 0.5, 18)):
        z = z + fuori * h * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s))
    z = z + fuori * 0.7 * fbm(x * 0.035, y * 0.035, 0, 3, seme=3)
    if _COLLI is None:
        r = np.random.default_rng(21)
        az = np.arange(26) / 26 * TAU + r.uniform(-0.1, 0.1, 26)
        R = r.uniform(330, 720, 26)
        _COLLI = [(math.sin(a) * q, math.cos(a) * q, q * r.uniform(0.020, 0.048), q * r.uniform(0.13, 0.24)) for a, q in zip(az, R)]
    lont = sfuma(90, 260, d)
    for cx, cy, h, s in _COLLI:
        z = z + lont * h * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s))
    return z


def _terreno():
    """Griglia polare: maglie fitte vicino all'altalena, larghe all'orizzonte."""
    nr, na = 250, 400
    R = np.r_[0.02, np.geomspace(0.25, 1500, nr - 1)]
    a = np.arange(na) / na * TAU
    x, y = np.outer(R, np.cos(a)), np.outer(R, np.sin(a))
    z = altezza(x, y) - 0.03 * sfuma(1.05, 0.97, _ovale(x, y))
    i, j = np.arange(nr - 1)[:, None], np.arange(na)[None]
    F = np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na], -1).reshape(-1, 4)
    m, N, b, out = materiale("Terreno")
    p = N.nodo("ShaderNodeNewGeometry").outputs["Position"]
    d = N.nodo("ShaderNodeCameraData").outputs["View Distance"]
    # vicino si vede solo fra i ciuffi: terra e feltro scuri; lontano deve valere quanto il prato visto di taglio
    vicino = N.mix(N.mappa(N.rum(p, 9.0, 5.0, 0.7), 0.4, 0.65), "#3c4420", "#5a5a2e")
    macchie = N.rum(p, 0.055, 4.0, 0.55)
    prato = N.mix(N.mappa(macchie, 0.35, 0.68), "#7d9c35", "#b2b954")
    prato = N.mix(N.mappa(N.rum(p, 1.7, 5.0, 0.7), 0.35, 0.7, 0.0, 0.5), prato, "#557f31")
    campi = N.nodo("ShaderNodeTexVoronoi")
    N.metti(campi.inputs["Vector"], p)
    campi.inputs["Scale"].default_value = 0.011
    boschi = N.mappa(N.rum(p, 0.013, 5.0, 0.6), 0.52, 0.56)
    lontano = N.mix(N.m("MULTIPLY", boschi, 0.75), N.mix(0.35, prato, N.mix(0.6, campi.outputs["Color"], "#9fae5c")), "#4d6d3c")
    prato = N.mix(N.mappa(d, 90.0, 220.0), prato, lontano)
    N.metti(b.inputs["Base Color"], N.mix(N.mappa(d, 9.0, 30.0), vicino, prato))
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.1
    foschia(N, out)
    Maglia().aggiungi(np.stack([x, y, z], -1), F).oggetto("Terreno", (m,))


def _anticaduta(rng):
    """Superficie color sabbia: granuli nello shader, sassolini veri sparsi e bordo che si perde sotto l'erba."""
    nr, na = 60, 200
    R, a = np.linspace(0.002, 1.10, nr), np.arange(na) / na * TAU
    x, y = np.outer(R, np.cos(a)) * OVALE[0], np.outer(R, np.sin(a)) * OVALE[1]
    z = altezza(x, y) + 0.004 + 0.002 * fbm(x * 2.5, y * 2.5, 0, 3, seme=8) - 0.05 * sfuma(1.03, 1.10, np.broadcast_to(R[:, None], x.shape))
    # conca leggera dove i piedi strisciano
    z -= 0.012 * np.exp(-((x / 0.42) ** 2 + (y / 0.75) ** 2))
    i, j = np.arange(nr - 1)[:, None], np.arange(na)[None]
    F = np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + (j + 1) % na, i * na + (j + 1) % na], -1).reshape(-1, 4)
    m, N, b, out = materiale("Anticaduta")
    p = N.nodo("ShaderNodeNewGeometry").outputs["Position"]
    v = N.nodo("ShaderNodeTexVoronoi")
    N.metti(v.inputs["Vector"], p)
    v.inputs["Scale"].default_value = 190.0
    cx, _, _ = N.xyz(v.outputs["Color"])
    largo = N.rum(p, 2.2, 5.0, 0.6)
    col = N.mix(N.mappa(largo, 0.3, 0.7), "#e3bf85", "#cb9f63")
    col = N.mix(N.mappa(cx, 0.55, 1.0, 0.0, 0.35), col, "#ad8856")
    col = N.mix(N.mappa(cx, 0.25, 0.0, 0.0, 0.5), col, "#f1dfba")
    x_, y_, _ = N.xyz(p)
    calpesto = N.mappa(N.v("LENGTH", N.vet(N.m("DIVIDE", x_, 0.55), N.m("DIVIDE", y_, 0.95), 0.0)), 1.1, 0.2)
    col = N.mix(N.m("MULTIPLY", calpesto, 0.28), col, "#a5814f")
    N.metti(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.15
    h = N.m("SUBTRACT", N.m("MULTIPLY", N.rum(p, 40.0, 4.0, 0.7), 1.4), v.outputs["Distance"])
    N.metti(b.inputs["Normal"], N.rilievo(h, 0.3, 0.0015))
    Maglia().aggiungi(np.stack([x, y, z], -1), F).oggetto("Anticaduta", (m,))

    # sassolini
    sassi = []
    ms, N, b, _ = materiale("Sassolini")
    N.metti(b.inputs["Base Color"], N.rampa(N.attr("tinta", istanza=True), (0.0, "#c49f6c"), (0.5, "#dcc092"), (1.0, "#ecdab6")))
    b.inputs["Roughness"].default_value = 0.8
    for _ in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
        o = bpy.context.object
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) * rng.uniform(0.6, 1.1, 3) * (1 + 0.25 * rumore(*(co.reshape(-1, 3) * 1.6 + rng.uniform(0, 9)).T))[:, None]
        o.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
        o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
        o.data.materials.append(ms)
        bpy.context.scene.collection.objects.unlink(o)
        sassi.append(o)
    n = 5200
    q, a = np.sqrt(rng.random(n)) * 1.03, rng.uniform(0, TAU, n)
    x, y = q * np.cos(a) * OVALE[0], q * np.sin(a) * OVALE[1]
    z = altezza(x, y) + 0.004 - 0.012 * np.exp(-((x / 0.42) ** 2 + (y / 0.75) ** 2))
    nt.semina("Sassi", nt.raccolta("Sassolini", sassi), np.c_[x, y, z], rng.uniform(0, TAU, (n, 3)),
              rng.gamma(2.5, 0.0004, n) + 0.0006, rng.integers(0, 4, n), rng.random(n), 0.0)


# --- erba -------------------------------------------------------------------

def _fili(rng, n, raggio, alti, largo, apre=0.5, secchi=0.04, k=6):
    """Ciuffo di n fili piegati a V: tre vertici di larghezza, curvatura crescente verso la punta."""
    a = rng.uniform(0, TAU, n)
    q = raggio * np.sqrt(rng.random(n))
    base = np.c_[np.cos(a) * q, np.sin(a) * q, np.full(n, -0.012)]
    h = np.clip(rng.lognormal(math.log(alti), 0.30, n), alti * 0.35, alti * 2.0)
    az = a + rng.normal(0, 1.1, n)
    th0, curv = rng.uniform(0.0, 0.32, n) * apre * 2, rng.gamma(2.0, 0.42, n) * apre * 1.6
    t = np.linspace(0, 1, k)
    th = th0[:, None] + curv[:, None] * t ** 1.4
    ds = h[:, None] / (k - 1)
    rr = np.cumsum(np.c_[np.zeros(n), np.sin(th[:, 1:]) * ds], 1)
    zz = np.cumsum(np.c_[np.zeros(n), np.cos(th[:, 1:]) * ds], 1)
    dirx = np.c_[np.cos(az), np.sin(az), np.zeros(n)]
    lato = np.c_[-np.sin(az + rng.normal(0, 0.5, n)), np.cos(az), np.zeros(n)]
    asse = base[:, None] + dirx[:, None] * rr[..., None] + np.array([0, 0, 1.0]) * zz[..., None]
    w = largo * rng.uniform(0.6, 1.3, n)[:, None] * (1 - t ** 2.6)[None] * (0.72 + 0.28 * np.minimum(t * 4, 1))[None]
    norm = dirx[:, None] * -np.cos(th)[..., None] + np.array([0, 0, 1.0]) * np.sin(th)[..., None]
    V = np.stack([asse - lato[:, None] * w[..., None] / 2 + norm * w[..., None] * 0.22, asse,
                  asse + lato[:, None] * w[..., None] / 2 + norm * w[..., None] * 0.22], 2)
    f, i, j = np.arange(n)[:, None, None], np.arange(k - 1)[None, :, None], np.arange(2)[None, None]
    o = f * k * 3 + i * 3 + j
    F = np.stack([o, o + 1, o + 4, o + 3], -1).reshape(-1, 4)
    ripeti = lambda v: np.repeat(v, k * 3)
    return V.reshape(-1, 3), F, dict(quota=np.tile(np.repeat(t, 3), n), seme=ripeti(rng.random(n)), secco=ripeti((rng.random(n) < secchi) * 1.0))


def _materiale_erba(nome="Erba", nebbia=False, satura=1.0):
    m, N, b, out = materiale(nome)
    h, s, sec = N.attr("quota"), N.attr("seme"), N.attr("secco")
    t = N.attr("tinta", istanza=True)
    col = N.rampa(h, (0.0, "#55651f"), (0.35, "#83a62f"), (0.8, "#b0c245"), (1.0, "#d2d168"))
    col = N.mix(N.mappa(t, 0.45, 1.0, 0.0, 0.65), col, "#c4c95c")           # chiazze calde
    col = N.mix(N.mappa(t, 0.45, 0.0, 0.0, 0.5), col, "#5a8a30")           # chiazze fitte e fresche
    col = N.mix(N.m("MULTIPLY", s, 0.45), col, N.mix(s, "#5d8c2c", "#b7bf52"))
    col = N.mix(N.m("MULTIPLY", sec, 0.85), col, "#d3bb7c")
    spegni = lambda c: N.nodo("ShaderNodeHueSaturation", 0.5, satura, 1.0, 1.0, c).outputs[0] if satura < 1 else c
    col = spegni(col)
    # normali inclinate verso l'alto: la luce legge la massa del prato, non l'orientamento di ogni filo
    g = N.nodo("ShaderNodeNewGeometry").outputs["Normal"]
    nn = N.v("NORMALIZE", N.v("ADD", N.v("SCALE", g, scala=0.55), (0.0, 0.0, 0.6)))
    # riflesso a quota fissa, senza Fresnel: con le normali raddrizzate, controsole il trifoglio diventava uno specchio
    df = N.nodo("ShaderNodeBsdfDiffuse", col)
    N.metti(df.inputs["Normal"], nn)
    lu = N.nodo("ShaderNodeBsdfAnisotropic", "#f4f6dc", 0.42)
    b = N.nodo("ShaderNodeMixShader", 0.07, df.outputs[0], lu.outputs[0])
    tr = N.nodo("ShaderNodeBsdfTranslucent", spegni(N.mix(0.5, col, "#cfe04e")))
    mx = N.nodo("ShaderNodeMixShader", 0.42, b.outputs[0], tr.outputs[0])
    N.nt.links.new(mx.outputs[0], out.inputs[0])
    if nebbia:
        foschia(N, out)
    return m


def _trifoglio(rng, n):
    """Erbe a foglia larga che rompono la trama dei fili."""
    M = Maglia()
    for _ in range(n):
        a, q = rng.uniform(0, TAU), 0.06 * math.sqrt(rng.random())
        p, h = np.array([math.cos(a) * q, math.sin(a) * q, 0]), rng.uniform(0.025, 0.07)
        cima = p + (math.cos(a) * h * 0.4, math.sin(a) * h * 0.4, h)
        V, F, *_ = tubo(np.array([p, (p + cima) / 2 + (0, 0, h * 0.1), cima]), 0.0007, 4)
        M.aggiungi(V, F, 0, quota=0.3, seme=0.4, secco=0.0)
        g, s = rng.uniform(0, TAU), rng.random()
        for i in range(3):
            V, F, c = alberi.foglia(rng, rng.uniform(0.014, 0.021), 0.95, 4)
            d = np.array([math.cos(g + i * TAU / 3), math.sin(g + i * TAU / 3), 0.25])
            M.aggiungi(alberi._orienta(V, d, np.array([0, 0, 1.0])) + cima, F, 0, quota=0.35 + 0.2 * c, seme=s * 0.6, secco=0.0)
    return M


def _r2(n):
    """Sequenza R2: copertura uniforme senza i buchi e i grumi del caso puro."""
    g = 1.32471795724474602596
    i = np.arange(1, n + 1)
    return (0.5 + i / g) % 1, (0.5 + i / g ** 2) % 1


def _vista(camera):
    """Distanza dalla camera e scostamento angolare dal suo asse, sul piano."""
    pos, mira, focale = camera
    d = np.array(mira[:2]) - np.array(pos[:2])
    d /= np.linalg.norm(d)
    mezzo = math.atan(18 / focale)

    def f(x, y):
        vx, vy = x - pos[0], y - pos[1]
        r = np.hypot(vx, vy)
        return r, np.arccos(np.clip((vx * d[0] + vy * d[1]) / np.maximum(r, 1e-6), -1, 1)) - mezzo
    return f


def _posto(p):
    """Posizione di una quinta vicina, ruotata attorno all'altalena se l'inquadratura lo chiede."""
    a = math.radians(_quinte)
    return p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)


def _arredi(x, y):
    """Vale 0 sotto scivolo e panchina, 1 altrove: li' l'erba e' calpestata e i fiori non crescono."""
    k = 1.0
    for (cx, cy), g, lung, a, b in ((_posto(SCIVOLO), 215 + _quinte, 1.0, 1.9, 0.5), (_posto(PANCHINA), -64 + _quinte, 0.0, 1.0, 0.55)):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        u, v = (x - cx) * c + (y - cy) * s - lung, -(x - cx) * s + (y - cy) * c
        k = k * sfuma(0.8, 1.25, ((u / a) ** 4 + (v / b) ** 4) ** 0.25)
    return k


def _corridoio(camera, x, y):
    """1 nella fascia fra la camera e l'altalena e appena oltre, dove nelle laterali si devono leggere piedi e piazzola."""
    pos, mira, _ = camera
    d = np.array(mira[:2]) - np.array(pos[:2])
    D = np.linalg.norm(d)
    d /= D
    u, v = (x - pos[0]) * d[0] + (y - pos[1]) * d[1], np.abs((x - pos[0]) * d[1] - (y - pos[1]) * d[0])
    return sfuma(1.15, 0.9, v / (2.3 * np.maximum(u, 0.1) / D)) * sfuma(D + 3.4, D + 2.2, u)


PALI = [(sx * altalena.MONTANTE_X, sy * altalena.PIEDE_Y) for sx in (-1, 1) for sy in (-1, 1)]


def _prato(rng, camera, sgombra=False, satura=1.0):
    """Tre fasce: ciuffi veri vicino, ciuffi piu' larghi nel recinto, zolle oltre lo steccato.

    I candidati sono fissi nel mondo e la camera decide quali tenere: fra un'inquadratura e l'altra il prato non cambia posto.
    """
    vista = _vista(camera)
    m, mf = _materiale_erba(satura=satura), _materiale_erba("Erba lontana", True)
    modelli = []
    for i in range(9):                                                      # 0-8 prato
        q = _fili(rng, 26, 0.045, 0.062 + 0.004 * i, 0.0036)
        modelli.append(Maglia().aggiungi(q[0], q[1], **q[2]).oggetto("p", (m,), collega=False))
    for i in range(5):                                                      # 9-13 alti
        q = _fili(rng, 20, 0.035, 0.100 + 0.014 * i, 0.0046, 0.62, 0.10)
        modelli.append(Maglia().aggiungi(q[0], q[1], **q[2]).oggetto("p", (m,), collega=False))
    for i in range(3):                                                      # 14-16 trifoglio
        modelli.append(_trifoglio(rng, 9).oggetto("p", (m,), collega=False))
    coll = nt.raccolta("Ciuffi", modelli)

    cx, cy, ax, ay = RECINTO
    n = 560000
    u, v = _r2(n)
    x, y = cx + (u * 2 - 1) * (ax + 2), cy + (v * 2 - 1) * (ay + 2)
    x, y = x + rng.normal(0, 0.012, n), y + rng.normal(0, 0.012, n)
    r, ang = vista(x, y)
    tieni = rng.random(n)
    dens = np.clip((3.6 / np.maximum(r, 0.1)) ** 1.15, 0.05, 1)
    dens *= np.where(ang < 0.10 + 0.5 / np.maximum(r, 0.3), 1, 0.12 * (r < 7))    # fuori campo quanto basta per ombre e rimbalzi
    ov = _ovale(x, y)
    # il bordo dell'ovale e' invaso a chiazze, dentro qualche ciuffo isolato
    invade = 1.0 - 0.09 * sfuma(-0.2, 0.5, rumore(x * 3.1, y * 3.1, seme=31))
    dens *= np.where(ov > invade, 1, np.where(ov > 0.9, 0.05, 0.0))
    dens *= r > 0.25
    tx, ty = _posto(ALBERO)
    dens *= 1 - 0.93 * np.exp(-(((x - tx) ** 2 + (y - ty) ** 2) / 0.42 ** 2) ** 2)
    ok = tieni < dens
    x, y, r, ov, dens = x[ok], y[ok], r[ok], ov[ok], dens[ok]
    n = len(x)
    chiazza = fbm(x * 0.55, y * 0.55, 0, 3, seme=41)
    pali = np.min([np.hypot(x - a, y - b) for a, b in PALI], 0)
    rec = np.abs(_recinto(x, y) - 1) * ay
    incolto = np.clip(sfuma(0.05, 0.5, chiazza) + sfuma(0.45, 0.12, pali) + 0.8 * sfuma(0.6, 0.1, rec) + 0.5 * sfuma(1.35, 1.0, ov) * (chiazza > -0.1), 0, 1)
    incolto *= _arredi(x, y)
    alto = rng.random(n) < 0.04 + 0.34 * incolto
    trif = (rng.random(n) < 0.30 * sfuma(0.05, 0.4, rumore(x * 1.1, y * 1.1, seme=43))) & ~alto
    specie = np.where(alto, rng.integers(9, 14, n), np.where(trif, rng.integers(14, 17, n), rng.integers(0, 9, n)))
    allarga = np.clip(np.sqrt(0.85 / np.clip(dens, 0.05, 1)), 1, 2.6)
    s = rng.uniform(0.75, 1.25, n) * (0.85 + 0.4 * incolto + 0.25 * chiazza)
    s *= np.where(ov < 1.08, 0.85, 1) * (0.55 + 0.45 * _arredi(x, y))
    if sgombra:
        s *= 1 - 0.5 * _corridoio(camera, x, y)
    # sul davanti l'erba resta sotto la linea dello sguardo
    s *= 0.72 + 0.28 * sfuma(0.6, 2.4, r)
    tinta = np.clip(0.5 + 0.55 * fbm(x * 0.8, y * 0.8, 0, 3, seme=47) + rng.normal(0, 0.10, n), 0, 1)
    nt.semina("Prato", coll, np.c_[x, y, altezza(x, y)], np.c_[rng.normal(0, 0.10, (n, 2)), rng.uniform(0, TAU, n)],
              np.c_[s * allarga, s * allarga, s * (1 + 0.12 * (allarga - 1))], specie, tinta, 1.0)

    # oltre lo steccato
    zolle = []
    for i in range(5):
        q = _fili(rng, 110, 0.30, 0.17 + 0.02 * i, 0.012, 0.6, 0.06, 4)
        zolle.append(Maglia().aggiungi(q[0], q[1], **q[2]).oggetto("z", (mf,), collega=False))
    n = 260000
    u, v = _r2(n)
    q, a = 8 + 82 * u ** 0.75, v * TAU
    x, y = cx + q * np.cos(a), cy + q * np.sin(a)
    r, ang = vista(x, y)
    ok = (_recinto(x, y) > 1.04) & (ang < 0.06) & (rng.random(n) < np.clip((26 / r) ** 0.8, 0.2, 1))
    x, y, r = x[ok], y[ok], r[ok]
    n = len(x)
    s = rng.uniform(0.7, 1.3, n) * (1 + 0.35 * fbm(x * 0.2, y * 0.2, 0, 2, seme=51))
    tinta = np.clip(0.5 + 1.5 * fbm(x * 0.075, y * 0.075, 0, 4, seme=52) + rng.normal(0, 0.10, n), 0, 1)
    nt.semina("Prato esterno", nt.raccolta("Zolle", zolle), np.c_[x, y, altezza(x, y)], np.c_[np.zeros((n, 2)), rng.uniform(0, TAU, n)],
              s * np.clip(r / 26, 1, 2.0), rng.integers(0, 5, n), tinta, 0.8)


# --- fiori ------------------------------------------------------------------

def _petalo(rng, lung, largo, su, coppa, k=5, tacca=0.0):
    """Petalo lungo +X: su = angolo di attacco, coppa = curvatura verso l'alto (negativa = ricade)."""
    t = np.linspace(0, 1, k)
    a = su + coppa * t
    x = lung * np.cumsum(np.r_[0, np.cos(a[1:])]) / (k - 1)
    z = lung * np.cumsum(np.r_[0, np.sin(a[1:])]) / (k - 1)
    w = largo / 2 * np.sin(np.pi * (0.12 + 0.76 * t)) ** 0.6
    V = np.empty((k, 3, 3))
    for j, s in enumerate((-1, 0, 1)):
        V[:, j] = np.c_[x - tacca * lung * (s == 0) * (t == 1), s * w, z + abs(s) * w * 0.35]
    i, j = np.arange(k - 1)[:, None], np.arange(2)[None]
    return V.reshape(-1, 3), np.stack([i * 3 + j, (i + 1) * 3 + j, (i + 1) * 3 + j + 1, i * 3 + j + 1], -1).reshape(-1, 4), np.repeat(t, 3)


def _stelo(M, h, piega, az, r=0.0011):
    t = np.linspace(0, 1, 7)
    P = np.c_[np.cos(az) * piega * h * t ** 2, np.sin(az) * piega * h * t ** 2, h * t]
    V, F, *_ = tubo(P, np.linspace(r * 1.3, r, 7), 6)
    M.aggiungi(V, F, 0, seme=0.4, costa=0.0)
    return P[-1], np.array([np.cos(az) * piega * 1.4, np.sin(az) * piega * 1.4, 1.0])


def _testa(M, cima, asse, pezzi, giro):
    """Monta i pezzi (V, F, mat, attr) sulla cima dello stelo, orientati lungo asse."""
    e = nt.verso(asse[None], np.array([giro]))[0]
    from mathutils import Euler
    R = np.array(Euler(e).to_matrix())
    for V, F, mat, at in pezzi:
        M.aggiungi(V @ R.T + cima, F, mat, **at)


def _disco(r, h, n=16, anelli=5):
    a = np.arange(n) / n * TAU
    V = [np.c_[np.cos(a) * r * math.cos(q), np.sin(a) * r * math.cos(q), np.full(n, h * math.sin(q))] for q in np.linspace(0, 1.45, anelli)]
    i, j = np.arange(anelli - 1)[:, None], np.arange(n)[None]
    F = np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], -1).reshape(-1, 4)
    return np.concatenate(V), [F, ((anelli - 1) * n + np.arange(n))[None]]


def _fiori(rng, camera, sgombra=False):
    def mat_petalo(nome, base, punta, trasl, ruvido=0.7, coat=0.0):
        m, N, b, out = materiale(nome)
        col = N.mix(N.attr("costa"), base, punta)
        col = N.mix(N.m("MULTIPLY", N.attr("tinta", istanza=True), 0.18), col, base)
        N.metti(b.inputs["Base Color"], col)
        b.inputs["Roughness"].default_value = ruvido
        b.inputs["Coat Weight"].default_value = coat
        if not coat:                                    # senza speculare: controsole radente le corolle opache diventavano specchi
            b = N.nodo("ShaderNodeBsdfDiffuse", col)
        tr = N.nodo("ShaderNodeBsdfTranslucent", col)
        N.nt.links.new(N.nodo("ShaderNodeMixShader", trasl, b.outputs[0], tr.outputs[0]).outputs[0], out.inputs[0])
        foschia(N, out)
        return m

    verde = alberi.lamina("Steli", "#5d8a35", "#8aab48", nebbia=False)
    bianco = mat_petalo("Petalo bianco", "#f1e6cb", "#fffaea", 0.38)
    giallo = mat_petalo("Petalo giallo", "#ffcf12", "#ffe63c", 0.3, 0.30, 0.3)
    lilla = mat_petalo("Petalo lilla", "#cfc3e6", "#eee8f8", 0.4)
    m, N, b, _ = materiale("Bottone")
    c = N.nodo("ShaderNodeTexVoronoi")
    N.metti(c.inputs["Vector"], N.nodo("ShaderNodeTexCoord").outputs["Object"])
    c.inputs["Scale"].default_value = 900
    N.metti(b.inputs["Base Color"], N.mix(c.outputs["Distance"], "#f7c325", "#c97f0e"))
    b.inputs["Roughness"].default_value = 0.8
    mats = (verde, bianco, giallo, lilla, m)

    modelli = []
    for i in range(5):                                                       # 0-4 margherite
        M = Maglia()
        cima, asse = _stelo(M, rng.uniform(0.13, 0.20), rng.uniform(0.05, 0.35), rng.uniform(0, TAU))
        n, pezzi = rng.integers(15, 21), []
        su = rng.uniform(-0.05, 0.45)
        for k in range(n):
            V, F, t = _petalo(rng, rng.uniform(0.0155, 0.0185), 0.0062, su + rng.normal(0, 0.08), rng.uniform(-0.5, -0.1), 5, 0.04)
            V[:, 0] += 0.0055
            pezzi.append((ruota(V, "Z", 360 / n * k + rng.normal(0, 3)) + (0, 0, 0.0004 * (k % 2)), F, 1, dict(costa=t, seme=0.5)))
        V, F = _disco(0.0072, 0.0042)
        pezzi.append((V, F, 4, dict(costa=0.0, seme=0.0)))
        V, F = _disco(0.0066, -0.004)
        pezzi.append((V, F, 0, dict(costa=0.0, seme=0.3)))
        _testa(M, cima, asse, pezzi, rng.uniform(0, TAU))
        modelli.append(M.oggetto("f", mats, collega=False))
    for i in range(4):                                                       # 5-8 ranuncoli
        M = Maglia()
        cima, asse = _stelo(M, rng.uniform(0.14, 0.24), rng.uniform(0.05, 0.4), rng.uniform(0, TAU), 0.0009)
        pezzi, su = [], rng.uniform(0.35, 0.8)
        for k in range(5):
            V, F, t = _petalo(rng, 0.0135, 0.0135, su, 0.75, 5)
            V[:, 0] += 0.0012
            pezzi.append((ruota(V, "Z", 72 * k + rng.normal(0, 4)), F, 2, dict(costa=t, seme=0.5)))
        V, F = _disco(0.0036, 0.0034, 10, 4)
        pezzi.append((V, F, 4, dict(costa=0.0, seme=0.0)))
        _testa(M, cima, asse, pezzi, rng.uniform(0, TAU))
        modelli.append(M.oggetto("f", mats, collega=False))
    for i in range(3):                                                       # 9-11 cardamine: grappolo lilla chiaro
        M = Maglia()
        cima, asse = _stelo(M, rng.uniform(0.12, 0.19), rng.uniform(0.05, 0.25), rng.uniform(0, TAU), 0.0009)
        for f in range(rng.integers(6, 10)):
            a = f * 2.4
            d = np.array([math.cos(a), math.sin(a), 0.9 - 0.10 * f])
            pt = cima - (0, 0, 0.0042 * f) + d / np.linalg.norm(d) * (0.008 + 0.0018 * f)
            pezzi = []
            for k in range(4):
                V, F, t = _petalo(rng, 0.0068, 0.0062, 0.25, -0.2, 4)
                pezzi.append((ruota(V, "Z", 90 * k), F, 3, dict(costa=t, seme=0.5)))
            V, F = _disco(0.0011, 0.0012, 6, 3)
            pezzi.append((V, F, 4, dict(costa=0.0, seme=0.0)))
            _testa(M, pt, d + (0, 0, 0.5), pezzi, rng.uniform(0, TAU))
            V, F, *_ = tubo(np.array([cima - (0, 0, 0.0042 * f + 0.004), pt]), 0.0004, 4)
            M.aggiungi(V, F, 0, seme=0.4, costa=0.0)
        modelli.append(M.oggetto("f", mats, collega=False))
    coll = nt.raccolta("Fiori", modelli)

    cx, cy, ax, ay = RECINTO
    X, S, T = [], [], []
    # (specie, candidati, soglia della chiazza, scala del rumore, seme, misura)
    for (a, b), n, soglia, sc, seme, mis in (((0, 5), 21000, 0.16, 0.42, 61, 1.6), ((5, 9), 24000, 0.10, 0.50, 62, 1.7), ((9, 12), 10000, 0.20, 0.6, 63, 1.45)):
        x, y = cx + rng.uniform(-1, 1, n) * ax * 1.05, cy + rng.uniform(-1, 1, n) * ay * 1.05
        k = sfuma(soglia - 0.12, soglia + 0.35, fbm(x * sc, y * sc, 0, 3, seme=seme))
        k = k * 0.55 + 0.02
        k *= sfuma(1.02, 1.25, _ovale(x, y)) * _arredi(x, y)
        # corridoio libero davanti all'altalena, dove il bambino arriva e l'inquadratura respira
        k *= 1 - 0.8 * np.exp(-((x - 0.6 - 0.12 * y) / 0.9) ** 2) * (y < -1)
        ok = rng.random(n) < k
        X.append(np.c_[x[ok], y[ok]])
        S.append(rng.integers(a, b, ok.sum()))
        T.append(np.full(ok.sum(), mis))
    # aiuole spontanee ai due lati del primo piano, piu' fitte e con corolle piu' grandi
    for fx, fy, raggio, n, scelta in ((-2.4, -2.3, 0.85, 150, (0, 1, 2, 3, 4, 0, 1, 5, 6, 9)), (2.3, -2.7, 0.7, 90, (5, 6, 7, 8, 5, 0, 2, 10)),
                                      (3.6, -1.7, 0.8, 90, (0, 1, 3, 4, 5, 11))):
        p = rng.normal(0, 0.55, (n, 2)) * raggio + (fx, fy)
        p = p[_ovale(*p.T) > 1.12]
        X.append(p)
        S.append(rng.choice(scelta, len(p)))
        T.append(np.full(len(p), 2.0))
    # oltre lo steccato bastano macchie di colore piu' grandi
    n = 26000
    q, a = rng.uniform(9, 70, n), rng.uniform(0, TAU, n)
    x, y = cx + q * np.cos(a), cy + q * np.sin(a)
    ok = (_recinto(x, y) > 1.03) & (rng.random(n) < sfuma(0.0, 0.5, fbm(x * 0.12, y * 0.12, 0, 3, seme=65)))
    X.append(np.c_[x[ok], y[ok]])
    S.append(rng.choice([0, 1, 2, 5, 6], ok.sum()))
    T.append(np.full(ok.sum(), 2.1))
    X, S, T = np.concatenate(X), np.concatenate(S), np.concatenate(T)
    # margherite diradate a macchie fuori dalle aiuole; generatore a parte per non spostare gli altri fiori
    r2 = np.random.default_rng(9)
    rada = 0.42 + 0.35 * sfuma(-0.1, 0.4, rumore(X[:, 0] * 0.9, X[:, 1] * 0.9, seme=66))
    tieni = (r2.random(len(X)) < np.where((S < 5) & (T < 1.9), rada, 1.0))
    if sgombra:
        tieni &= r2.random(len(X)) > _corridoio(camera, *X.T)
    X, S, T = X[tieni], S[tieni], T[tieni]
    n = len(X)
    # le corolle guardano un po' verso il sole di mezzogiorno
    rot = np.c_[rng.normal(0.16, 0.27, n), rng.normal(0.12, 0.27, n), rng.uniform(0, TAU, n)]
    nt.semina("Fiori", coll, np.c_[X, altezza(*X.T)], rot, T * rng.uniform(0.45, 1.25, n), S, rng.random(n), 1.2)


# --- arredi -----------------------------------------------------------------

def _bianco():
    m, N, b, out = materiale("Acciaio bianco")
    b.inputs["Base Color"].default_value = bl.rgb("#7f8a8c")      # bianco pieno, al sole rubava lo sguardo alla seduta vuota
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.3
    foschia(N, out)
    return m


def _steccato(rng, m):
    cx, cy, ax, ay = RECINTO
    a = np.linspace(0, TAU, 4000, endpoint=False)
    q = 1 / (np.abs(np.cos(a)) ** 3 + np.abs(np.sin(a)) ** 3) ** (1 / 3)
    x, y = cx + ax * q * np.cos(a), cy + ay * q * np.sin(a)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    M = Maglia()
    passo = 0.215
    n = int(s[-1] / passo)
    u = np.arange(n) * passo + rng.normal(0, 0.008, n)
    px, py = np.interp(u, s, x), np.interp(u, s, y)
    pz = altezza(px, py)
    for i in range(n):
        palo = i % 11 == 0
        r = 0.045 if palo else 0.030 * rng.uniform(0.92, 1.08)
        h = (0.86 if palo else 0.74) + rng.normal(0, 0.016)
        z = np.array([-0.1, h - r * 0.8, h - r * 0.35, h - r * 0.1, h])
        P = np.c_[px[i] + z * rng.normal(0, 0.022), py[i] + z * rng.normal(0, 0.022), pz[i] + z]
        V, F, *_ = tubo(P, r * np.array([1, 1, 0.82, 0.5, 0.12]), 14)
        M.aggiungi(V, F, 0, fibra=asse_legno(M, V - P[0], F))
    # due correnti tondi sul lato esterno
    k = 560
    uu = np.linspace(0, s[-1], k)
    rx, ry = np.interp(uu, s, x), np.interp(uu, s, y)
    d = np.c_[rx - cx, ry - cy]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    for hh in (0.26, 0.55):
        P = np.c_[rx + d[:, 0] * 0.055, ry + d[:, 1] * 0.055, altezza(rx, ry) + hh]
        V, F, su, v = tubo(P, 0.027, 12)
        M.aggiungi(V, F, 0, fibra=np.c_[0.027 * np.cos(v * TAU), 0.027 * np.sin(v * TAU), su])
    return M.oggetto("Steccato", (m,))


def _posa(ob, xy, gradi):
    ob.location = (*xy, float(altezza(*xy)))
    ob.rotation_euler.z = math.radians(gradi)
    ob.modifiers.new("Normali", "WEIGHTED_NORMAL").weight = 90


def _asse(M, dim, pos, gradi=0, asse="Y", lungo=0, smusso=0.006, mat=0):
    V, F = scatola(dim, smusso)
    M.aggiungi(ruota(V, asse, gradi) + pos, F, mat, fibra=asse_legno(M, V, F, lungo=lungo))


def _scivolo(m_legno, m_bianco):
    """Scivolo contemporaneo: fianchi in larice curvati, canale e corrimano in acciaio bianco. Scende verso +X."""
    M = Maglia()
    H = 1.25
    P = curva([(-0.10, 0, H), (0.12, 0, H - 0.03), (0.45, 0, H - 0.26), (1.15, 0, 0.66), (1.75, 0, 0.32), (2.10, 0, 0.215), (2.45, 0, 0.20)], 40)
    larg = 0.24
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.c_[-T[:, 2], np.zeros(40), T[:, 0]]
    y = np.linspace(-larg, larg, 9)
    fondo = 0.05 * (np.abs(y) / larg) ** 4
    V = P[:, None] + np.array([0, 1.0, 0]) * y[None, :, None] + N[:, None] * fondo[None, :, None]
    i, j = np.arange(39)[:, None], np.arange(8)[None]
    M.aggiungi(V, np.stack([i * 9 + j, (i + 1) * 9 + j, (i + 1) * 9 + j + 1, i * 9 + j + 1], -1).reshape(-1, 4), 1, fibra=np.zeros((360, 3)))
    for sy in (-1, 1):
        Q = P + N * 0.05 + (0, sy * (larg + 0.018), 0)
        su, sotto = Q + N * 0.13, Q - N * 0.11
        g = np.stack([sotto + (0, -0.018, 0), sotto + (0, 0.018, 0), su + (0, 0.018, 0), su + N * 0.012, su + (0, -0.018, 0)], 1)
        i, j = np.arange(39)[:, None], np.arange(5)[None]
        F = [np.stack([i * 5 + j, i * 5 + (j + 1) % 5, (i + 1) * 5 + (j + 1) % 5, (i + 1) * 5 + j], -1).reshape(-1, 4), np.arange(5)[::-1][None], (39 * 5 + np.arange(5))[None]]
        s = np.repeat(np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))], 5)
        M.aggiungi(g, F, 0, fibra=np.c_[np.tile([0, 0.036, 0.036, 0.018, 0], 40), np.tile([0, 0, 0.24, 0.25, 0.24], 40), s])
        _asse(M, (0.085, 0.085, H + 0.05), (-0.52, sy * 0.30, (H + 0.05) / 2 - 0.05), lungo=2)
        _asse(M, (0.085, 0.085, H + 0.05), (-0.06, sy * 0.30, (H + 0.05) / 2 - 0.05), lungo=2)
        C = curva([(-0.52, sy * 0.30, H - 0.1), (-0.52, sy * 0.30, H + 0.35), (-0.40, sy * 0.30, H + 0.58), (-0.16, sy * 0.30, H + 0.62), (0.06, sy * 0.30, H + 0.42), (0.28, sy * 0.275, H + 0.02)], 40)
        V, F, *_ = tubo(C, 0.02, 14)
        M.aggiungi(V, F, 1, fibra=np.zeros((len(V), 3)))
        V, F, *_ = tubo(np.array([(-1.02, sy * 0.24, -0.05), (-0.55, sy * 0.24, H)]), 0.019, 14)
        M.aggiungi(V, F, 1, fibra=np.zeros((len(V), 3)))
    for k in range(4):
        _asse(M, (0.11, 0.60, 0.032), (-0.47 + 0.12 * k, 0, H), lungo=1)
    for k in range(1, 5):
        t = k / 5
        _asse(M, (0.12, 0.46, 0.03), (-1.02 + 0.47 * t, 0, -0.05 + (H + 0.05) * t), lungo=1)
    return M.oggetto("Scivolo", (m_legno, m_bianco))


def _panca(m_legno, m_bianco):
    M = Maglia()
    for k in range(4):
        _asse(M, (1.65, 0.092, 0.035), (0, -0.18 + 0.105 * k, 0.44 - 0.006 * k), lungo=0)
    for k in range(3):
        _asse(M, (1.65, 0.030, 0.095), (0, 0.235 + 0.028 * k, 0.56 + 0.11 * k), -12, "X", lungo=0)
    for sx in (-0.62, 0.62):
        for pts in ([(sx, -0.20, -0.05), (sx, -0.20, 0.40), (sx, 0.18, 0.385), (sx, 0.24, 0.50), (sx, 0.335, 0.86)], [(sx, 0.18, 0.385), (sx, 0.26, -0.05)]):
            p = np.array(pts, float)
            for a, b in zip(p[:-1], p[1:]):
                V, F = scatola((0.05, 0.028, np.linalg.norm(b - a) + 0.02), 0.004)
                M.aggiungi(nt.allinea(V, a, b), F, 1, fibra=np.zeros((len(V), 3)))
    return M.oggetto("Panchina", (m_legno, m_bianco))


# --- alberi -----------------------------------------------------------------

def _vegetazione(rng, ombra, boschetto, cespuglio):
    cort = alberi.corteccia()
    foglie = alberi.lamina("Foglie", "#4f8230", "#93b944")
    rami = nt.raccolta("Rametti", [alberi.rametto(rng, (foglie, cort), "r") for _ in range(7)])
    z = lambda x, y: float(altezza(x, y))
    alberi.albero_principale("Albero", (*_posto(ALBERO), z(*_posto(ALBERO))), rami, cort)
    parti = alberi.albero_principale("Albero ombra", (*ombra, z(*ombra)), rami, cort, seme=23, raggio=2.2, alto=5.6, quanti=1500, attrattori=1300, lobi=9)

    for x, y, giro, scala in boschetto:                 # copie ingrandite dello stesso albero: stessa geometria, nessuna memoria in piu'
        for o in parti:
            c = o.copy()
            bpy.context.scene.collection.objects.link(c)
            c.location, c.rotation_euler.z, c.scale = (x, y, z(x, y)), math.radians(giro), (scala,) * 3

    scure = alberi.lamina("Foglie cespuglio", "#43732e", "#7fa53e", ruvido=cespuglio)
    cesp = nt.raccolta("Rametti cespuglio", [alberi.rametto(rng, (scure, cort), "c", 0.20, 11, 0.055, 0.5, 4) for _ in range(5)])
    for i, (x, y, r, h) in enumerate(((-2.55, 4.6, 0.8, 0.85), (-3.9, 5.6, 0.75, 0.7), (9.7, 8.3, 0.8, 0.8), (3.0, 9.3, 0.7, 0.65), (-10.6, 6.8, 0.9, 0.9), (-10.9, -7.4, 0.7, 0.7))):
        alberi.cespuglio(f"Cespuglio {i}", (x, y, z(x, y)), cesp, rng, r, h, int(620 * r))

    lont = alberi.lamina("Foglie lontane", "#5a8a38", "#a3c052", trasl=0.35, ruvido=0.6)
    modelli = nt.raccolta("Alberi lontani", [alberi.albero_lontano("a", (lont, cort), 100 + i, 6.0 + i * 0.8, 2.7 + 0.25 * i, 0.7, tronco=1.1, lobi=11 + 2 * i) for i in range(4)])
    # tre alberi di mezzo messi a mano, una quinta attorno al prato, boschetti sulle colline
    P = [(-13.5, 23.0), (-19.0, 24.0), (-16.0, 28.0), (31.0, 24.0), (22.0, 7.8)]
    S = [0.9, 1.0, 0.8, 0.8, 0.8]
    for _ in range(5000):
        a, q = rng.uniform(0, TAU), rng.uniform(46, 120)
        x, y = q * math.sin(a), q * math.cos(a)
        g = rumore(x * 0.045, y * 0.045, seme=71)
        # verso +Y resta aperta la valle da cui si vedono le colline
        valle = abs(math.degrees(math.atan2(x + 2.7, y + 6.6)) - 12) < 13
        if g > (0.75 if valle else 0.12) and len(P) < 190 and all((x - u) ** 2 + (y - v) ** 2 > 11 for u, v in P):
            P.append((x, y))
            S.append(rng.uniform(0.55, 1.0))
    for _ in range(30000):
        a, q = rng.uniform(0, TAU), rng.uniform(130, 420)
        x, y = q * math.sin(a), q * math.cos(a)
        if rumore(x * 0.013, y * 0.013, seme=72) > 0.30 and len(P) < 1700:
            P.append((x, y))
            S.append(rng.uniform(0.8, 1.4))
    P[:5] = [_posto(p) for p in P[:5]]                 # solo quelli messi a mano, e solo ora: i boschetti non si rimescolano
    P, S = np.array(P), np.array(S)
    n = len(P)
    nt.semina("Quinte", modelli, np.c_[P, altezza(*P.T) - 0.3], np.c_[np.zeros((n, 2)), rng.uniform(0, TAU, n)],
              np.c_[S * rng.uniform(0.9, 1.15, n), S, S], rng.integers(0, 4, n), rng.random(n), 0.05)


# --- aria del finale --------------------------------------------------------

def _polline(rng, camera, sole):
    """Polline dorato dove l'aria e' in controluce, e pochi petali a fuoco vicino all'altalena."""
    pos, mira, focale = (np.array(c, float) if i < 2 else c for i, c in enumerate(camera))
    d = mira - pos
    d /= np.linalg.norm(d)
    dx = np.cross(d, (0, 0, 1.0))
    dx /= np.linalg.norm(dx)
    dz = np.cross(dx, d)

    def nel_campo(n, a, b):
        q = rng.uniform(a ** 2, b ** 2, n) ** 0.5
        k = 18 / focale * q
        return pos + d * q[:, None] + dx * (rng.uniform(-1, 1, n) * k)[:, None] + dz * (rng.uniform(-0.42, 0.42, n) * k)[:, None]

    m, N, b, out = materiale("Polline")
    # luce propria e basta: il sole radente li sbiancherebbe
    N.nt.links.new(N.nodo("ShaderNodeEmission", "#ff9314", 3.4).outputs[0], out.inputs[0])
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.0032)
    g = bpy.context.object
    g.data.materials.append(m)
    bpy.context.scene.collection.objects.unlink(g)
    # da 4 m in poi: piu' vicino, sfocato, un granello diventa un fiocco
    P = nel_campo(2600, 4.0, 13.0)
    v = (P - pos) / np.linalg.norm(P - pos, axis=1, keepdims=True)
    P = P[(P[:, 2] > altezza(*P[:, :2].T) + 0.15) & (rng.random(len(P)) < 0.05 + 0.95 * np.maximum(v @ sole, 0) ** 45)]
    n = len(P)
    nt.semina("Polline", nt.raccolta("Granelli", [g]), P, np.zeros((n, 3)), rng.gamma(3, 0.27, n), np.zeros(n), rng.random(n), 0.0)

    m, N, b, out = materiale("Petali al vento")
    b.inputs["Base Color"].default_value = bl.rgb("#f6b3a4")
    tr = N.nodo("ShaderNodeBsdfTranslucent", "#ffb9a0")
    corpo = N.nodo("ShaderNodeMixShader", 0.55, b.outputs[0], tr.outputs[0]).outputs[0]
    # un minimo di luce propria: contro il cielo acceso un petalo in ombra sarebbe un puntino nero
    em = N.nodo("ShaderNodeEmission", "#f79a80", 0.35)
    N.nt.links.new(N.nodo("ShaderNodeAddShader", corpo, em.outputs[0]).outputs[0], out.inputs[0])
    pet = []
    for _ in range(4):
        V, F, t = _petalo(rng, 0.040, 0.028, 0.1, rng.uniform(0.4, 1.3), 6, 0.1)
        pet.append(Maglia().aggiungi(V - V.mean(0), F).oggetto("p", (m,), collega=False))
    P = nel_campo(16, 4.5, 8.0)
    P = P[P[:, 2] > altezza(*P[:, :2].T) + 0.3]
    q = (P - pos) @ d
    u, w = ((P - pos) @ dx) / q * focale / 18, ((P - pos) @ dz) / q * focale / 18      # posizione nel quadro, da -1 a 1 in larghezza
    P[(np.abs(u - 0.238) < 0.02) & (w < -0.1)] += dx * 0.5      # davanti al montante destro sembrerebbero macchie sul legno
    n = len(P)
    nt.semina("Petali", nt.raccolta("Petali", pet), P, rng.uniform(0, TAU, (n, 3)), rng.uniform(0.7, 1.2, n), rng.integers(0, 4, n), rng.random(n), 0.0)


# --- tutto insieme ----------------------------------------------------------

def costruisci(luce="giorno", camera=((-3.0, -7.15, 1.08), (0.72, 0.0, 1.34), 35), seme=1, quinte=0.0, sgombra=False, nebbia=None):
    """Costruisce il parco senza altalena. Un generatore per ogni parte: ritoccarne una non rimescola le altre.

    Licenze per inquadratura: quinte = gradi di cui ruotare albero, scivolo e panchina attorno all'altalena;
    sgombra = niente fiori ed erba corta fra camera e altalena; nebbia = distanza della foschia al posto di quella della luce.
    """
    global _quinte
    _quinte = quinte
    sc = bpy.context.scene
    L = LUCI[luce]
    sole = np.array(L["sole"]) / np.linalg.norm(L["sole"])
    nt.FOSCHIA.update(L["nebbia"], verso_sole=tuple(sole))
    if nebbia:
        nt.FOSCHIA["distanza"] = nebbia
    caso = lambda k: np.random.default_rng((seme, k))

    cielo.cielo(sc, L["tappe"], L["cielo"], sole, L["alone"], L["vista"], L["riempi"])
    if "nuvole" in L:
        cielo.nuvole(*L["nuvole"], sole)
    ob = bl.luce(sc, "SUN", tuple(sole * 30), (0, 0, 0), L["energia"], L["colore"], math.radians(L["angolo"]))
    ob.name = "Sole"
    sc.view_settings.exposure = L["esposizione"]

    _terreno()
    _anticaduta(caso(1))
    _prato(caso(2), camera, sgombra, L.get("satura", 1.0))
    _fiori(caso(3), camera, sgombra)
    m_legno = nt.legno("Larice arredi", "#d9a968", "#a86f3c", nebbia=True)
    m_bianco = _bianco()
    _steccato(caso(4), m_legno)
    _posa(_scivolo(m_legno, m_bianco), _posto(SCIVOLO), 215 + _quinte)
    _posa(_panca(m_legno, m_bianco), _posto(PANCHINA), -64 + _quinte)
    _vegetazione(caso(5), L.get("chioma", OMBRA), L.get("boschetto", ()), L.get("cespuglio", 0.34))
    if luce == "oro":
        _polline(caso(6), camera, sole)
