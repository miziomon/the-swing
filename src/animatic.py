"""Pose dell'animatic, sei al secondo (o di piu' con passo minore). Tempi e didascalie in taglio.py, il video lo monta animatic_video.py.

blender -b --factory-startup -P src/animatic.py -- [w=1280 spp=24 passo=4 riprendi=1 solo=42,63 piatto=1 dove=render/animatic3] 0a 0b 1 2a 2c 3 4 4b 4c 5a 5a+ 5b 5b+ 6 7 8
5a e 5b si rendono due volte, con la luce di partenza e, con il +, quella di arrivo: il montaggio passa dall'una all'altra.
Con riprendi=1 salta le pose gia' rese alla larghezza chiesta. solo = fotogrammi scelti al posto della sequenza.
Non e' l'animazione: niente inerzia dei ricci e dei vestiti, niente curve di velocita', cammino approssimato.
I tagli precedenti sono ai tag git animatic-v1 (25 secondi) e animatic-v2.
"""
import math
import os
import sys

os.environ.setdefault("LEONARDO", "cinque")              # le scelte del 29/12: Leonardo piccolo, denti da latte e maglietta
os.environ.setdefault("DENTI", "latte")
os.environ.setdefault("CAPO", "maglietta")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bozze
import movimento
import prove_sorriso
import storyboard as sb
import taglio as tg
from taglio import tratto

DOVE = "render/animatic3"
# scena: voce di bozze.SCENE da cui si monta
BASE = {"0a": "1A", "0b": "soffio", "1": "1B", "2a": "2A", "2c": "2C", "3": "pedala", "4": "4C", "4b": "dettaglio", "4c": "4C", "5a": "gesto", "5b": "ritmo", "6": "6B", "7": "volo", "8": "chiusura"}
FOCALE = {"4": 62, "4c": 62, "6": 70}                              # la testa e' piu' grande e l'85 le tagliava i ricci
VERSO = np.array((.86, -.46, .06))                       # il vento, lo stesso nell'apertura e nella 4: da sinistra e da dietro
# foglie nel vento: quante, centro della zona, mezza larghezza, quota da-a, misura in metri
FOGLIE = {"0a": (60, (-.3, -2.2), 2.6, (.25, 2.2), .095), "1": (16, (-.3, -2.2), 2.6, (.25, 1.8), .095), "0b": (30, (0, 0), 1.1, (.25, 1.5), .052), "4": (44, (0, .75), .65, (.55, 1.60), .050)}
T8 = [(945, .84, 1.12, 1.16), (982, .98, 1.16, 1.3), (1060, 1.92, 2.4, 3.0)]      # chiusura: fotogramma, distanza (come in sb.largo), quota, quota mirata


def prepara():
    import lookdev_parco
    import parco
    import pelle
    import vestiti
    sb.prepara()
    lookdev_parco.VISTE["soffio"] = ("giorno", (-3.05, -.50, .60), (0, -.06, .80), 40, 1.6, 3.05, dict(sgombra=True))
    bozze.SCENE["soffio"] = dict(vista="soffio")
    # a figura intera, in piedi davanti alla seduta: da vicino sembrava gia' seduto
    lookdev_parco.VISTE["tavola_2A"] = ("giorno", (-1.30, -3.05, .66), (-.24, 0, .60), 36, 2.0, 3.0, dict(sgombra=True))
    # di tre quarti, con viso e piedi insieme: la svolta si capisce solo se si vede lui che la scopre. Il cavalletto vicino
    # coprirebbe il gesto o davanti o dietro: in questa scena la camera non lo vede (vedi `main`), le ombre restano
    parco.CAMERE["gesto"] = dict(parco.CAMERE["gambe"], pos=(-2.15, -2.90, .74), mira=(0, -.14, .68), focale=43, fuoco=3.5, fstop=.9, licenze=dict(parco.CAMERE["gambe"]["licenze"], quinte=-14.0))
    bozze.SCENE["gesto"] = dict(bozze.SCENE["5B"], camera="gesto", gira=[])
    # i calci inutili, quasi dalla stessa parte della 5a: il confronto con il gesto giusto e' immediato
    vecchia = lookdev_parco.VISTE[bozze.SCENE["3B"]["vista"]]
    lookdev_parco.VISTE["pedala"] = (vecchia[0], (-3.05, -1.95, .74), (0, -.14, .68), 43, vecchia[4], 3.5, vecchia[6])
    bozze.SCENE["pedala"] = {c: v for c, v in bozze.SCENE["3B"].items() if c != "stretta"} | dict(vista="pedala")
    parco.CAMERE["ritmo"] = dict(parco.CAMERE["indietro"], pos=(-6.1, -3.2, .40), mira=(0, -.12, .93), focale=52, fuoco=6.8)
    bozze.SCENE["ritmo"] = dict(bozze.SCENE["5D"], camera="ritmo")
    parco.CAMERE["dettaglio"] = dict(parco.CAMERE["gambe"], luce=bozze.SCENE["4C"]["luce"], mira=(0, -.15, .39), focale=58)
    bozze.SCENE["dettaglio"] = dict(bozze.SCENE["5B"], camera="dettaglio", gira=[])
    # dalla luce fredda della 4 al tramonto della 6 senza salti: la 5a arriva a meta' strada, la 5b fa il resto
    bozze.luce_del_sorriso()
    parco.LUCI["ritmo caldo"] = mescola(parco.LUCI["primo sole"], parco.LUCI["sorriso"], .6)
    pelle.RIEMPI["ritmo caldo"] = mescola(pelle.RIEMPI["primo sole"], pelle.RIEMPI["sorriso"], .6)
    vestiti.SOLE_FELPA["ritmo caldo"] = vestiti.SOLE_FELPA["ritmo"]
    # il volo di tre quarti: di fronte, con l'altalena indietro, le cosce puntavano alla camera e sembrava in piedi
    parco.CAMERE["volo"] = dict(parco.CAMERE["scena_7"], pos=(-2.75, -4.95, .55), mira=(-.30, -.35, 1.0), focale=40)
    bozze.SCENE["volo"] = dict(bozze.SCENE["scena-7-volo"], camera="volo")
    pos, mira = chiusura(tg.BUIO[0])
    parco.CAMERE["chiusura"] = dict(parco.CAMERE["scena_7"], pos=pos, mira=mira, focale=35, fstop=2.0, fuoco=8.0, ampiezza=36, testa=(-14, 0, 14), licenze={})
    bozze.SCENE["chiusura"] = dict(bozze.SCENE["scena-7-volo"], camera="chiusura")


LUCE = {"5a": "ombra", "5a+": "ritmo caldo", "5b": "ritmo caldo", "5b+": "sorriso"}


def mescola(a, b, k):
    """Una luce a meta' strada fra due: numeri, colori esadecimali e le stesse cose dentro tuple e dizionari."""
    if a == b:                                           # i semi delle nuvole devono restare interi
        return a
    if isinstance(a, dict):
        return {c: mescola(v, b.get(c, v), k) for c, v in a.items()}
    if isinstance(a, (tuple, list)):
        return tuple(mescola(x, y, k) for x, y in zip(a, b))
    if isinstance(a, str):
        return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))
    return a * (1 - k) + b * k


def chiusura(f):
    """Camera dell'ultima scena: percorre all'indietro la strada dell'apertura e si alza, con partenza e arrivo morbidi."""
    s = lambda x: tratto(x, 928, 1062)                   # prima del nero e' gia' ferma
    q = 945 + (1060 - 945) * (s(f) - s(945)) / (1 - s(945))
    F, K, Z, M = zip(*T8)
    k, z, mz = (float(np.interp(q, F, v)) for v in (K, Z, M))
    p = sb.LARGO["mira"] + (sb.LARGO["pos"] - sb.LARGO["mira"]) * k
    return (float(p[0]), float(p[1]), z), (*map(float, sb.LARGO["mira"][:2]), mz)


def in_movimento(camera_di, fotogrammi):
    """Il prato si sfoltisce lontano dalla camera: se si muove molto, vale la piu' vicina delle sue posizioni."""
    import parco
    originale = parco._vista

    def vista(camera):
        F = [originale((*camera_di(f), camera[2])) for f in fotogrammi]
        return lambda x, y: tuple(np.min(v, 0) for v in zip(*(g(x, y) for g in F)))
    parco._vista = vista
    return lambda: setattr(parco, "_vista", originale)


def cammino(t):
    """Ascissa, ordinata e gamba avanti: entra da sinistra, rallenta e si ferma prima del montante."""
    x = float(np.interp(t, (1, 10, 35, 52, 64), (-3.75, -3.45, -2.50, -2.02, -1.86)))
    fermo = tratto(t, 52, 66)
    return x, float(np.interp(x, (-3.75, -2.50, -1.86), (-.18, -.38, -.53))), math.cos(math.pi * (x + 2.50) / .30) * .9 * (1 - fermo)


class Foglie:
    """Foglie e petali che attraversano il quadro con il soffio: una mesh sola, i vertici si ricalcolano a ogni posa."""

    def __init__(self, k):
        import bpy
        import alberi
        import parco
        from natura import Maglia, materiale
        import bl
        n, (cx, cy), largo, (z0, z1), misura = FOGLIE[k]
        r = np.random.default_rng(5)
        self.q = tg.SOFFIO_4 if k == "4" else tg.SOFFIO_0
        verde = alberi.lamina("Foglie nel vento", "#7f9a34", "#d8c04c", nebbia=False)
        m, N, b, out = materiale("Petali nel vento")
        b.inputs["Base Color"].default_value = bl.rgb("#f6b9ab")
        M, self.F = Maglia(), []
        for i in range(n):
            V, F, _ = parco._petalo(r, 1.0, .55 if i % 3 else .75, .1, r.uniform(.4, 1.3), 6, .1)
            M.aggiungi(V - V.mean(0), F, int(i % 3 == 0))
            self.F.append((V - V.mean(0)) * misura * r.uniform(.75, 1.25))
        self.ob = M.oggetto("Foglie nel vento", (verde, m))
        lato = np.array((-VERSO[1], VERSO[0], 0))
        self.C = np.c_[np.full(n, cx), np.full(n, cy), r.uniform(z0, z1, n)] + lato * r.uniform(-largo, largo, (n, 1))
        self.ritardo = np.sort(r.uniform(.0, 1.9, n)) if k in ("0a", "4") else r.uniform(*((.2, 2.6) if k == "0b" else (2.6, 4.4)), n)
        self.passo, self.giri, self.fasi = r.uniform(2.3, 3.6, n), r.uniform(1.0, 2.6, (n, 3)), r.uniform(0, 6.28, (n, 3))

    def metti(self, f):
        from mathutils import Euler
        t = (f - self.q) / tg.FPS - self.ritardo
        P = self.C + VERSO * (self.passo * t - (0 if self.q == tg.SOFFIO_4 else .8))[:, None]
        P[:, 2] += .16 * np.sin(2.6 * t + self.fasi[:, 0]) + .05 * np.sin(6 * t + self.fasi[:, 1])
        P[:, 1] += .12 * np.sin(2.1 * t + self.fasi[:, 2])
        V = [v @ np.array(Euler(g * 2.2 * s + a).to_matrix()).T + p for v, g, s, a, p in zip(self.F, self.giri, t, self.fasi, P)]
        self.ob.data.vertices.foreach_set("co", np.concatenate(V).astype(np.float32).ravel())
        self.ob.data.update()


def fatta(nome, w, dove):
    """La posa c'e' gia' ed e' della larghezza giusta (le prove rade usano gli stessi nomi, piu' piccole)."""
    p = os.path.join(bozze.ROOT, dove, f"{nome}.png")
    if not os.path.exists(p):
        return False
    with open(p, "rb") as h:
        testa = h.read(24)
        h.seek(-12, 2)                                   # un render interrotto non ha il blocco finale
        return int.from_bytes(testa[16:20], "big") == w and h.read(12)[4:8] == b"IEND"


def gesto(f):
    """Fase delle gambe nella 5a (0 raccolte, 2 distese), sempre insieme all'altalena: il primo gia' deciso, con un attimo di attesa nel punto piu' indietro."""
    return float(1.1 - 1.1 * tratto(f, 568, 592) + 1.95 * tratto(f, 598, 622) - 1.95 * tratto(f, 632, 662) + 2 * tratto(f, 666, 696))


# bocche pari ai due lati: tonda per lo stupore della 6, appena socchiusa per l'idea della 4c
STUPORE = {"6": dict(apertura=.68, bocca_o=1.25, labbra_avanti=.45, angolo_alto_sx=0, angolo_alto_dx=0), "4c": dict(apertura=.24, bocca_o=.7, labbra_avanti=.3, angolo_alto_sx=0, angolo_alto_dx=0)}


def stupore(te, forma, k, esp):
    """Bocca prima del sorriso: pari ai due lati, senza denti di sotto e con l'interno meno nero. k = quanto."""
    import bl
    import espressioni
    for n in ("denti_sotto", "gengiva_sotto"):
        te[n].hide_render = k > 0
    d = te["testa"].data.color_attributes["tinta"].data
    I = te["testa_dati"].toppe["bocca", 0][0][18:].ravel()
    if "bocca_ferma" not in te:
        c = np.empty(len(d) * 4, np.float32)
        d.foreach_get("color", c)
        te["bocca_ferma"] = c.reshape(-1, 4)
    c = te["bocca_ferma"].copy()
    c[I, :3] += (np.array(bl.rgb("#c0675a")[:3]) - c[I, :3]) * k
    d.foreach_set("color", c.ravel())
    te["testa"].data.update()
    v = espressioni.valori(*esp)
    return {c: v.get(c, 0) * (1 - k) + x * k for c, x in forma.items()}


def sgombra_obiettivo(cam, raggio=1.6):
    """Toglie i fiori troppo vicini alla camera."""
    import bmesh
    import bpy
    me = bpy.data.objects["Fiori"].data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co - cam.matrix_world.translation).length < raggio], context="VERTS")
    print(f"  fiori: ne restano {len(bm.verts)} di {len(me.vertices)}", flush=True)
    bm.to_mesh(me)
    bm.free()


def recita(k, f, s):
    """Posa, espressione, sguardo e vento nei ricci al fotogramma f."""
    a, t = tg.angolo(f, k), f - tg.SCENE[k][0][0] + 1
    ampiezza = max(abs(g) for _, g in tg.ESTREMI[k])
    fase = 1 - a / ampiezza if ampiezza else 1.0         # 0 tutto indietro, 2 tutto avanti
    p, esp, sguardo, vento = dict(s, fase=fase, perno=(a, 0)), ("sorriso", 1.0, "neutro"), None, 0.0
    if k == "1":
        x, y, gamba = cammino(t)
        p["in_piedi"] = sb.in_piedi((x, y), 80 - 8 * tratto(t, 35, 64), gamba)
        esp = ("curiosita", .7 + .15 * tratto(t, 35, 75), "neutro")
    elif k == "2a":
        su, giu = tratto(t, 1, 12) * (1 - tratto(t, 21, 31)), tratto(t, 21, 31)
        p["in_piedi"] = sb.mano_sulla_corda(.31, .04, 0, (2 - 13 * su + 7 * giu, 18 + 6 * su + 14 * giu))
        esp, sguardo = ("curiosita", .4 + .3 * su, "neutro"), (8 + 4 * giu, -2 + 16 * su - 12 * giu)
    elif k == "2c":
        dondola = math.sin(2 * math.pi * t / 30)
        p.update(fase=1.0, gira=[("testa", "X", 7), ("stinco.L", "X", 7 * dondola), ("stinco.R", "X", -7 * dondola)])
        esp, sguardo = ("sorriso", .4 + .4 * tratto(t, 6, 24), "curiosita"), (-2, -15)
    elif k == "3":                                       # cinque calci, una gamba per volta ogni 13 fotogrammi, poi si arrende
        calcio = math.cos(2 * math.pi * (t - 16) / 26) * tratto(t, 3, 12) * (1 - tratto(t, 62, 72))
        dx, sx, resa = max(calcio, 0), max(-calcio, 0), tratto(t, 68, 86)
        p.update(fase=.5 - .3 * max(dx, sx), perno=(a, 1.5 * (dx + sx) - 13 * calcio - 5 * resa), ginocchio=.9 + dx,
                 gira=[("stinco.R", "X", -20 - 66 * dx + 16 * sx), ("coscia.R", "X", -14 * dx), ("stinco.L", "X", -18 - 74 * sx + 16 * dx), ("coscia.L", "X", -16 * sx),
                       ("testa", "X", 10 * resa), ("testa", "Z", -15 + 9 * calcio)])
        esp = ("delusione", .4 + .4 * resa, "concentrazione") if t > 68 else ("sforzo", .6 * tratto(t, 20, 62), "concentrazione") if t > 18 else ("concentrazione", tratto(t, 1, 16), "sorriso")
        sguardo = (-8, -10 - 6 * resa)
    elif k in ("4", "4c"):
        q = tg.SOFFIO_4
        su, giu = tratto(f, q + 3, q + 16) * (1 - tratto(f, q + 42, q + 56)), tratto(f, q + 42, q + 56) * (1 - .8 * tratto(f, 540, 554))
        sospiro = math.sin(math.pi * min(t / 24, 1))
        p.update(fase=1.0, gira=[("testa", "X", 9 - 9 * su + 5 * giu - 3 * sospiro), ("testa", "Z", -7 * su)])
        esp = ("curiosita", .6 * tratto(f, q + 3, q + 16), "delusione") if f < q + 57 else ("sorriso", .2 + .5 * tratto(f, 536, 556), "curiosita")
        sguardo = (-5 + 20 * su + 3 * giu, -17 + 26 * su)
        vento = .036 * max(tg.soffio(f) - .1, 0)
    elif k == "4b":                                      # le gambe vanno da sole, un attimo dopo la seduta
        p.update(fase=.95 - .65 * tg.angolo(f - 5, k) / 9.5, gira=[])
        esp = ("curiosita",)
    elif k == "5a":
        g = gesto(f)
        p.update(fase=g, gira=[])
        su = tratto(f, 632, 646)                         # si guarda le gambe; appena lei risponde alza gli occhi
        p["gira"] = [("testa", "X", 10 - 12 * su), ("testa", "Z", -16)]
        esp = ("concentrazione", tratto(f, 572, 590), "sorriso") if f < 630 else ("scoperta", .6 * tratto(f, 630, 648), "concentrazione")
        sguardo = (-6, -16 + 20 * su)
    elif k == "5b":
        avanti = fase / 2
        p["gira"] = [(o, x, g * avanti) for o, x, g in sb.SFALSATE]
        esp, sguardo = ("sorriso", .45 + .45 * tratto(t, 10, 60), "concentrazione"), (-10 - 8 * avanti, 2)
    elif k == "6":
        e = .15 + .85 * tratto(t, 2, 34)
        mostra = prove_sorriso.testa_di(f"curiosita-scoperta-{e:.3f}")
        p.update(fase=1 - a / 45, gira=[("testa", "X", -.9 * max(a, 0) + .9 * max(-8 - a, 0)), *mostra])
        esp, sguardo = ("scoperta", e, "curiosita"), (-8, 4)
        if t > 46:                                       # il sorriso si apre; la risata scoppia allo stacco
            esp = ("felice", .75 * tratto(t, 46, 64), "scoperta")
        vento = .018 * abs(math.sin(2 * math.pi * (f - 800) / tg.T))
    elif k in "78":
        alto = tratto(1 - a / ampiezza, .4, 1.8)
        esp = ("risata", .85 + .15 * alto, "felice")      # piena quando e' in alto; a meta' con "felice" diventava un ghigno
        su = 22 * tratto(-(fase - 1), 0, 1)               # indietro alza le ginocchia: si deve vedere che e' seduto
        p["gira"] = [*s["gira"], ("coscia.L", "X", -su), ("coscia.R", "X", -su), *prove_sorriso.testa_di("risata", "7C"), ("testa", "X", -13 * (1 - alto))]      # in basso il mento si alza
        vento = .012 * abs(math.sin(2 * math.pi * (f - 800) / tg.T))
    p["fase"] = min(max(p["fase"], 0), 2)
    return p, esp, sguardo, vento


def main(arg):
    import bpy
    import bl
    import espressioni
    import leonardo
    import lookdev_parco
    import lookdev_vestiti
    import natura
    import parco
    import pelle
    from mathutils import Vector
    assert leonardo.VARIANTE == "cinque" and espressioni.LATTE
    opz = {"w": 1280, "spp": 24, "dove": DOVE, **dict(a.split("=", 1) for a in arg if "=" in a)}
    passo, dove, solo = int(opz.get("passo", 4)), opz.pop("dove"), opz.pop("solo", "")
    prepara()
    assert "capi" in sys.modules                         # veste la maglietta, non la felpa di prima
    base = dove
    for nome in [a for a in arg if "=" not in a]:
        k, dove = nome.rstrip("+"), base + "/calda" * nome.endswith("+")
        if nome in LUCE:
            parco.CAMERE[bozze.SCENE[BASE[k]]["camera"]]["luce"] = LUCE[nome]
        a, b = tg.SCENE[k][0]
        # per le dissolvenze servono due pose in piu', prima o dopo la scena: vanno in oltre/<scena>-<fotogramma>
        prima, dopo = 8 * (k in tg.DISSOLVENZE), 8 * (k in tg.DISSOLVENZE.values() and nome + "+" not in LUCE)
        nome_di = lambda f: f"{f:04d}" if a <= f <= b else f"oltre/{k}-{f:04d}"
        F = [int(x) for x in solo.split(",")] if solo else [*range(a - prima, min(b, tg.BUIO[1]) + 1 + dopo, passo)]
        F = [f for f in F if a - prima <= f <= b + dopo and not (opz.get("riprendi") and fatta(nome_di(f), int(opz["w"]), base if f > b or f < a else dove))]
        if not F:
            continue
        libera = in_movimento(chiusura, (945, 982, 1020, 1060)) if k == "8" else lambda: None
        s = bozze.SCENE[BASE[k]]
        sc, cam, ob, te, alt, _, c = bozze.monta(BASE[k], opz)
        libera()
        cam.data.lens = FOCALE.get(k, cam.data.lens)
        if k in ("3", "4b", "5a", "5b", "7"):
            alt["sx"].visible_camera = False
        if k == "5b":                                    # un fiore a un palmo dall'obiettivo faceva una macchia arancione nel cielo
            sgombra_obiettivo(cam)
        sole = bpy.data.objects["Sole"].data
        freddo, caldo = np.array(sole.color), np.array(bl.rgb("#ffdcae")[:3])
        foglie = Foglie(k) if k in FOGLIE else None
        piatto = "piatto" in opz
        if piatto:
            movimento.piatto(sc, te)
        occhi = lambda: te["testa"].matrix_world @ Vector((0, 0, leonardo.QUOTA_OCCHI))

        def guarda(pos, mira):
            cam.location = pos
            cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        fredda = []
        if ob:
            luce = c["luce"] if c else lookdev_parco.VISTE[s["vista"]][0] if "vista" in s else s["luce"]
            ricci = bpy.data.objects["ricci"].data
            P = np.empty(len(ricci.points) * 3, np.float32)
            ricci.attributes["position"].data.foreach_get("vector", P)
            scarto = cam.location - occhi()
            if k in "78" and not piatto:                 # come `pannello` nelle tavole
                fredda = [(bpy.data.objects["Sotto la felpa"].data, "energy"), (ob["felpa"].data.materials[0].node_tree.nodes["Contro il giallo"].outputs[0], "default_value")]
                fredda = [(d, n, getattr(d, n)) for d, n in fredda]
        for f in F:
            sc.frame_set(f)                              # erba e chiome leggono il tempo da qui
            if k in ("0a", "0b", "1", "4", "4b", "4c"):
                natura.vento(tg.soffio(f))
            if foglie:
                foglie.metti(f)
            if nome in ("4", "4b", "4c", "5a") and not piatto:          # con il vento le nuvole si aprono; il resto lo fa la 5a
                sole.color = freddo + (caldo - freddo) * tratto(f, 440, 600)
            if k in ("0a", "1"):
                _, pos, mira, *_ = sb.largo(float(np.interp(f, (1, 60, 121, 208), (1.16, 1.08, 1.06, .93))))
                guarda(pos, mira)
            elif k == "0b":
                q = (f - a) / (b - a)
                guarda((-3.05 + .20 * q, -.50, .60), (0, -.06, .80))
            elif k == "8":
                guarda(*chiusura(f))
            if ob:
                p, esp, sguardo, vento = recita(k, f, s)
                bozze.posa(ob, alt, p, c, p["fase"])
            # l'angolo lo decide sempre il taglio, non la posa
            alt["perno"].rotation_euler = [math.radians(g) for g in (tg.angolo(f, k), 0, p["perno"][1] if ob else 1.5 * math.sin(f / 9) * tg.soffio(f))]
            bpy.context.view_layer.update()
            if ob:
                if k == "6":                             # la camera segue la testa senza ruotare
                    cam.location = occhi() + scarto
                if k in ("4", "4c", "6", "7", "8"):
                    cam.data.dof.focus_distance = (Vector(cam.location) - occhi()).length - .12
                for d, n, v in fredda:
                    setattr(d, n, v * float(np.interp(p["fase"], (0, 1, 2), (.22, .6, 1))))
                ricci.attributes["position"].data.foreach_set("vector", P)
                ricci.update_tag()
                if piatto:                               # l'aria del dondolio la fa la molla; resta solo la folata
                    sb.vento_nei_ricci(movimento.ricci(k, f), (0, 1, .1))
                    vento *= k in ("4", "4c")
                if vento:
                    sb.vento_nei_ricci(vento, (.80, -.50, .22) if k == "4c" or k == "4" else (.1, math.copysign(1, -math.sin(2 * math.pi * (f - 800) / tg.T)), .1))
                altro = {"sguardo": sguardo} if sguardo else {}
                if k in STUPORE:
                    altro |= stupore(te, STUPORE[k], 1 - tratto(f - a + 1, 10, 34), esp)
                if piatto:
                    altro |= movimento.palpebre(f, espressioni.valori(*esp))
                espressioni.espressione(te, *esp, **altro)
                bpy.context.view_layer.update()
                lookdev_vestiti.riflesso(te, cam)
                pelle.riempi_viso(te, cam, luce)
                if piatto:
                    os.makedirs(os.path.join(bozze.ROOT, base), exist_ok=True)
                    movimento.traccia(os.path.join(bozze.ROOT, base, f"traccia-{k}.jsonl"), k, f, cam, te)
            sb.in_esclusiva(lambda: bl.render(sc, nome_di(f), dove if a <= f <= b else base))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
