"""L'arrivo di Leonardo: passi con i piedi piantati a terra e la mano che va alla corda. Lo usa animatic.py.

.venv/Scripts/python.exe src/cammino.py     controlla che il piede in appoggio non scivoli
"""
import math

import numpy as np

from taglio import tratto

FINE, GIRO = (-1.86, -.53), 79.0                         # dove si ferma (metri) e da che parte va: 0 = verso -Y, 90 = verso +X
# appoggi, dall'ultimo al primo: fotogramma della scena e metri prima del punto d'arrivo. Gli ultimi tre sono piu' corti e lenti
APPOGGI = [(72, -.015), (62, .035), (53, -.20), *((45 - 8 * i, -.47 - .30 * i) for i in range(9))][::-1]
CAVIGLIA, PUNTA, TACCO = 8.2, 9.5, 3.5                   # cm: quota della caviglia, e quanto le stanno davanti e dietro la punta e il tacco


def corpo_a(t):
    """Metri dal punto d'arrivo: a ogni appoggio il corpo sta a meta' fra i due piedi, e in mezzo va liscio."""
    T = np.array([q for q, _ in APPOGGI[1:]] + [82.0])
    X = np.array([(a[1] + b[1]) / 2 for a, b in zip(APPOGGI, APPOGGI[1:])] + [.01])
    m = np.gradient(X, T)
    m[-1] = 0
    if t >= T[-1]:
        return float(X[-1])
    i = min(max(int(np.searchsorted(T, t, "right")) - 1, 0), len(T) - 2)
    h = T[i + 1] - T[i]
    u = (t - T[i]) / h
    return float((2 * u ** 3 - 3 * u ** 2 + 1) * X[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (3 * u ** 2 - 2 * u ** 3) * X[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1])


def piede(t, quale):
    """(metri dal punto d'arrivo della caviglia, quota in cm, gradi della suola: + = tacco alzato) del piede 0 o 1."""
    mio = [i for i in range(len(APPOGGI)) if i % 2 == quale]
    i = max((i for i in mio if APPOGGI[i][0] <= t), default=mio[0])
    q, x = APPOGGI[i]
    corto = min(abs(x - APPOGGI[max(i - 2, 0)][1]) / .60, 1)
    if i + 2 >= len(APPOGGI):                            # e' l'ultimo appoggio di questo piede
        g = -12 * corto * (1 - tratto(t, q, q + 3))
    else:
        altro, dopo, x2 = APPOGGI[i + 1][0], *APPOGGI[i + 2]
        lungo = min((x2 - x) / .60, 1) ** .6             # anche nei passi corti il tacco si stacca prima della punta
        via = altro + 1                                  # si stacca un attimo dopo che l'altro ha toccato
        g = -12 * corto * (1 - tratto(t, q, q + 3)) + 34 * lungo * tratto(t, altro - 4, via)
        if t > via:                                      # in aria
            u = (t - via) / (dopo - via)
            s = u * u * (3 - 2 * u)
            g = 34 * lungo * (1 - tratto(u, 0, .55)) - 12 * lungo * tratto(u, .5, 1)
            a, za = _caviglia(x, 34 * lungo)
            b, zb = _caviglia(x2, -12 * lungo)
            return a + (b - a) * s, za + (zb - za) * s + (2.2 + 3.0 * lungo) * math.sin(math.pi * u) ** 1.5, g
    return *_caviglia(x, g), g


def _caviglia(x, g):
    """Caviglia con la suola inclinata di g gradi: si gira attorno alla punta se il tacco e' alto, attorno al tacco se e' alta la punta."""
    r, c = math.radians(g), -PUNTA if g > 0 else TACCO   # il perno, in cm lungo y (avanti e' negativo)
    y, z = -c, CAVIGLIA                                  # la caviglia vista dal perno
    return x - (c + y * math.cos(r) - z * math.sin(r)) / 100, y * math.sin(r) + z * math.cos(r)


def _gamba(corpo, anca, y, z):
    """Gradi di coscia e stinco (nel mondo, attorno a X) perche' la caviglia stia in (y, z)."""
    A, G, C = corpo.ANCA[1:], corpo.GINOCCHIO[1:], corpo.CAVIGLIA[1:]
    l1, l2 = np.linalg.norm(G - A), np.linalg.norm(C - G)
    v = np.array((y, z)) - anca
    d = min(np.linalg.norm(v), (l1 + l2) * .9995)
    ang = lambda w: math.atan2(w[0], -w[1])              # 0 = giu', positivo = indietro (+y)
    k = math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))
    coscia = ang(v) - k                                  # il ginocchio sta davanti
    g = anca + l1 * np.array((math.sin(coscia), -math.cos(coscia)))
    stinco = ang(np.array((y, z)) - g)
    return math.degrees(coscia - ang(G - A)), math.degrees(stinco - ang(C - G))


def _altezza(corpo, t):
    """Quota dell'anca, in cm: quanto la lasciano le gambe. Scende a ogni appoggio, risale quando una gamba le passa sotto."""
    x, (_, y0, z0) = corpo_a(t), corpo.ANCA
    L = np.linalg.norm(corpo.GINOCCHIO[1:] - corpo.ANCA[1:]) + np.linalg.norm(corpo.CAVIGLIA[1:] - corpo.GINOCCHIO[1:])
    H = [z0 - .2] + [z + math.sqrt(max((L * .99) ** 2 - ((x - a) * 100 + corpo.CAVIGLIA[1] - y0) ** 2, 0)) for a, z, _ in (piede(t, 0), piede(t, 1))]
    return -.5 * math.log(sum(math.exp(-2 * h) for h in H) / 3)


def pose(t, dita={}):
    """Matrici delle due meta' del corpo e metri dal punto d'arrivo. dita: la presa di corpo.py, qui appena accennata."""
    import corpo
    rx, rz = corpo._rx, lambda g: corpo._rot((0, 0, 1), g)
    x = corpo_a(t)
    P = [((x - a) * 100, z, g) for a, z, g in (piede(t, 1), piede(t, 0))]                     # sinistro e destro, visti dal corpo
    y0, z0 = corpo.ANCA[1], corpo.ANCA[2]
    alto = sum(w * _altezza(corpo, t + d) for d, w in ((-1.5, .2), (-.5, .3), (.5, .3), (1.5, .2))) - .65 * (1 - tratto(t, 58, 78)) - .9 * tratto(t, 70, 75) * (1 - tratto(t, 76, 86))     # l'ultimo passo si assesta
    va = 1 - tratto(t, 50, 72)                           # quanto sta ancora camminando
    u = t - 60
    slancio = 12 * math.exp(-u / 9) * math.sin(2 * math.pi * u / 24) if u > 0 else 0.0         # fermi i piedi, il busto va ancora un po' avanti
    respiro = math.sin(2 * math.pi * (t - 70) / 52) * tratto(t, 66, 78)
    curioso = 5 * tratto(t, 74, 88)
    apre = (P[1][0] - P[0][0]) / 30 * va                 # positivo: gamba sinistra avanti
    D = {}
    for lato, (y, z, g) in zip((1, -1), P):
        c, s = _gamba(corpo, np.array((y0, alto)), y + corpo.CAVIGLIA[1], z)
        a = apre * lato
        posa = dict(coscia=rx(c), stinco=rx(s - c), piede=rx(g - s), colonna=rz(3 * apre * lato) @ rx(2.5 * va + slancio * .5 + curioso * .4),
                    petto=rz(4 * apre * lato) @ rx(1.5 * va + slancio * .5 + curioso * .4 + 1.0 * respiro), collo=rz(-7 * apre * lato) @ rx(-.6 * slancio - .4 * curioso),
                    clavicola=corpo._rot((0, 1, 0), -1.2 * respiro))
        posa.update({n: verso(np.eye(3), R, .3) for n, R in dita.items()}, braccio=rx(4 + 27 * a - .8 * slancio) @ corpo._rot((0, 1, 0), 21), avambraccio=rx(-15 - 13 * max(-a, 0) - .8 * slancio))
        radice = np.eye(4)
        radice[2, 3] = alto - z0
        D[lato] = corpo.muovi(posa, radice)
    return D, x


def arriva(t, testa):
    """La posa in piedi per bozze.posa, come storyboard.in_piedi. testa: gradi (mento in giu', verso la sua sinistra)."""
    def metti(ob, alt):
        import bpy
        from mathutils import Matrix
        import corpo
        import lookdev_camere
        import parco
        import storyboard
        import vestiti
        D, x = pose(t, ob["dati"]["pose"]["dita"])
        storyboard._scheletro(ob, D, corpo, Matrix)
        for k in ob["corpo"].data.shape_keys.key_blocks[1:]:
            k.value = 0.0
        g = math.radians(GIRO)
        px, py = FINE[0] + x * math.sin(g), FINE[1] - x * math.cos(g)
        arm = ob["scheletro"]
        arm.parent, arm.rotation_euler, arm.location = None, (0, 0, g), (px, py, float(parco.altezza(px, py)))
        bpy.context.view_layer.update()
        lookdev_camere.gira(ob, "testa", "X", testa[0])
        lookdev_camere.gira(ob, "testa", "Z", testa[1])
        vestiti.segui(ob, "riposo")
        bpy.context.view_layer.update()
    return metti


def verso(A, B, k):
    """Rotazione a k (0-1) della strada fra A e B."""
    import corpo
    if not isinstance(B, np.ndarray):                    # le dita: tre angoli
        return tuple(g * k for g in B)
    R = A.T @ B
    g = math.degrees(math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    if g < 1e-3 or k <= 0:
        return A
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return A @ corpo._rot(v, g * k)


def mano(t):
    """Gli argomenti del gesto per storyboard.mano_sulla_corda: si avvicina, a un palmo si ferma e si ritrae appena, poi va col
    palmo gia' dietro la corda, a 20 tocca (e' tg.PRESA), poi stringe; ferma una corda sola, quindi la tavola gira un poco."""
    s, u = tratto, t - 20
    return dict(braccio=.80 + .20 * s(t, -4, 8), dita=.14 + .10 * s(t, 7, 12) - .10 * s(t, 12, 16) + .86 * s(t, 18, 24),
                lontana=(27 - 11 * s(t, -3, 7) + .8 * s(t, 7, 10) - 16.8 * s(t, 10, 20.5), 3.2 * (1 - s(t, 17, 21))),
                piega=1.5 * s(t, 0, 9) - 1.5 * s(t, 9, 13) + 5 * s(t, 13, 21) - 2.5 * s(t, 26, 36),
                gira_corda=4.5 * s(u, 0, 5) * math.exp(-u / 11) * math.sin(2 * math.pi * u / 24) if u > 0 else 0.0)


if __name__ == "__main__":
    import corpo                                         # noqa: F401  (serve ANCA, GINOCCHIO, CAVIGLIA)
    peggio = 0
    for t in np.arange(1, 90, 1.0):
        D, x = pose(t)
        riga = f"{t:3.0f} corpo {x:+.3f} bacino {D[1]['bacino'][2, 3]:+5.1f}"
        for lato, q in ((1, 1), (-1, 0)):
            c = (D[lato]["piede"] @ [*corpo.CAVIGLIA, 1])[1:3]
            a, z, g = piede(t, q)
            e = abs((x - a) * 100 + corpo.CAVIGLIA[1] - c[0]) + abs(z - c[1])
            peggio = max(peggio, e)
            riga += f" | {'SD'[q == 0]} {x * 100 - c[0]:+7.1f} {c[1]:5.1f} {g:+5.1f}"
        print(riga)
    print("scarto massimo fra piede voluto e ottenuto, cm:", round(peggio, 2))
