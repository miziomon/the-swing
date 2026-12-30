"""Pose dell'animatic, sei al secondo (o di piu' con passo minore). Tempi e didascalie in taglio.py, il video lo monta animatic_video.py.

blender -b --factory-startup -P src/animatic.py -- [w=1280 spp=24 passo=4 riprendi=1 solo=42,63 piatto=1 mosso=1 margine=1 dove=render/animatic3] 0a 0b 1 2a 2c 3 4 4b 4c 5a 5a+ 5b 5b+ 6 7 8
5a e 5b si rendono due volte, con l'ombra di prima e, con il +, con il sole basso della 6: il montaggio passa dall'una all'altra.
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
import cammino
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
T8 = ((.84, 1.92, 1.7), (1.12, 2.4, 2.4), (1.16, 3.0, 2.1))      # chiusura: distanza (come in sb.largo), quota, quota mirata; da, a, quanto parte piano


def prepara():
    import lookdev_parco
    import parco
    import pelle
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
    # l'ombra dei tentativi, un po' meno fonda: dal sole della 2c ci si entrava di colpo
    O = parco.LUCI["ombra"]
    parco.LUCI["mezza ombra"] = dict(mescola(O, parco.LUCI["giorno"], .3), sole=O["sole"], boschetto=O["boschetto"][:3])
    pelle.RIEMPI["mezza ombra"] = "#fbeedd", 1.9
    lookdev_parco.VISTE["pedala"] = ("mezza ombra", (-3.05, -1.95, .74), (0, -.14, .68), 43, vecchia[4], 3.5, vecchia[6])
    bozze.SCENE["pedala"] = {c: v for c, v in bozze.SCENE["3B"].items() if c != "stretta"} | dict(vista="pedala")
    # albero, scivolo e panchina girano a destra, oltre il cavalletto lontano, dov'e' gia' l'albero della 5a: dietro di lui solo prato e siepe
    pos, mira = ritmo(732)
    parco.CAMERE["ritmo"] = dict(parco.CAMERE["indietro"], pos=pos, mira=mira, focale=56, fuoco=6.3, licenze=dict(parco.CAMERE["indietro"]["licenze"], quinte=-30.0))
    bozze.SCENE["ritmo"] = dict(bozze.SCENE["5D"], camera="ritmo")
    parco.CAMERE["dettaglio"] = dict(parco.CAMERE["gambe"], luce=bozze.SCENE["4C"]["luce"], mira=(0, -.15, .39), focale=58)
    bozze.SCENE["dettaglio"] = dict(bozze.SCENE["5B"], camera="dettaglio", gira=[])
    # il volo di tre quarti: di fronte, con l'altalena indietro, le cosce puntavano alla camera e sembrava in piedi; piu' di lato, in
    # alto davanti (899-905) il montante lontano gli finiva dietro la testa invece del cielo
    parco.CAMERE["volo"] = dict(parco.CAMERE["scena_7"], pos=(-1.85, -5.31, .50), mira=(-.30, -.35, 1.0), focale=40)
    bozze.SCENE["volo"] = dict(bozze.SCENE["scena-7-volo"], camera="volo")
    pos, mira = chiusura(tg.BUIO[0])
    parco.CAMERE["chiusura"] = dict(parco.CAMERE["scena_7"], pos=pos, mira=mira, focale=35, fstop=2.0, fuoco=8.0, ampiezza=36, testa=(-14, 0, 14), licenze={})
    bozze.SCENE["chiusura"] = dict(bozze.SCENE["scena-7-volo"], camera="chiusura")


LUCE_DENTI = .13
LUCE = {"5a": "ombra", "5a+": "sorriso", "5b": "ombra", "5b+": "sorriso"}      # quanto dell'una e quanto dell'altra: `caldo` in taglio.py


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


def ritmo(f):
    """Camera della 5b: scivola piano di lato, da 30 a 36 gradi davanti al profilo. Ferma, il montante lontano toccava o i ricci
    quando e' tutto avanti (698, 766) o il naso quando e' tutto indietro (732); cosi' resta una striscia di sfondo tutte e tre le volte."""
    k = (f - tg.SCENE["5b"][0][0]) / 111
    g, d = math.radians(30 + 6 * k), 6.5 - .3 * k
    return (-d * math.cos(g), -.12 - d * math.sin(g), .5), (0, -.12, .85)


def chiusura(f):
    """Camera dell'ultima scena: percorre all'indietro la strada dell'apertura e si alza, con partenza e arrivo morbidi."""
    s = lambda x: tratto(x, 928, 1062)                   # prima del nero e' gia' ferma
    u = max((s(f) - s(945)) / (1 - s(945)), 0)           # una curva sola: con una tappa in mezzo la camera strappava
    k, z, mz = (a + (b - a) * u ** e for a, b, e in T8)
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


class Aria:
    """Polline e petali del controluce scorrono piano con l'aria: seminati fermi, restavano appesi nel cielo."""
    #        metri al secondo   ondeggia  giri
    MOTO = {"Polline": ((.11, .03, .015), .035, 0), "Petali": ((.42, .10, -.09), .10, 2.4)}

    def __init__(self, k, camera_di, occhi, perno, gradi):
        """Toglie chi, in qualche momento della scena, passerebbe fra la camera e il viso, che gira attorno al perno con l'altalena."""
        import bmesh
        import bpy
        from mathutils import Matrix, Vector
        (a, _), b = tg.SCENE[k][0], min(tg.SCENE[k][0][1], tg.BUIO[1])
        self.meta, self.voci, r = (a + b) / 2, [], np.random.default_rng(11)
        viso = [(np.array(camera_di(f)), np.array(perno + Matrix.Rotation(math.radians(tg.angolo(f, k) - gradi), 3, "X") @ (Vector(occhi) - perno))) for f in range(a, b + 1)]
        for nome, moto in self.MOTO.items():
            me = bpy.data.objects[nome].data
            n = len(me.vertices)
            P, G = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
            me.vertices.foreach_get("co", P)
            me.attributes["rot"].data.foreach_get("vector", G)
            voce = [me, moto, P.reshape(-1, 3), G.reshape(-1, 3), r.uniform(.7, 1.3, (n, 1)), r.uniform(0, 6.28, (n, 3)), r.uniform(-1, 1, (n, 3))]
            davanti = np.zeros(n, bool)
            for f, (o, h) in zip(range(a, b + 1), viso):
                q, d = self.dove(voce, f)[0] - o, h - o
                t = q @ d / (d @ d)
                davanti |= (t > 0) & (t < 1.08) & (np.linalg.norm(q - t[:, None] * d, axis=1) < .36 * t)
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(davanti)], context="VERTS")
            bm.to_mesh(me)
            bm.free()
            print(f"  {nome}: {davanti.sum()} di {n} sarebbero passati davanti al viso", flush=True)
            self.voci.append(voce[:2] + [x[~davanti] for x in voce[2:]])

    def dove(self, voce, f):
        _, (v, onda, giri), P, G, passo, fasi, giro = voce
        t = (f - self.meta) / tg.FPS                     # a meta' scena ognuno e' dove e' stato seminato
        return P + np.array(v) * passo * t + onda * np.sin(np.array((1.1, .9, 1.6)) * passo * t + fasi), G + giri * giro * t

    def metti(self, f):
        for voce in self.voci:
            P, G = self.dove(voce, f)
            voce[0].vertices.foreach_set("co", P.astype(np.float32).ravel())
            voce[0].attributes["rot"].data.foreach_set("vector", G.astype(np.float32).ravel())
            voce[0].update()


def fatta(nome, w, dove):
    """La posa c'e' gia' ed e' della larghezza giusta (le prove rade usano gli stessi nomi, piu' piccole)."""
    p = os.path.join(bozze.ROOT, dove, f"{nome}.png")
    if not os.path.exists(p):
        return False
    with open(p, "rb") as h:
        testa = h.read(24)
        h.seek(-12, 2)                                   # un render interrotto non ha il blocco finale
        return int.from_bytes(testa[16:20], "big") == w and h.read(12)[4:8] == b"IEND"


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


def sgombra_obiettivo(posti, raggio=2.4):
    """Toglie i fiori troppo vicini alla camera, in uno qualunque dei posti dove passa."""
    import bmesh
    import bpy
    from mathutils import Vector
    me = bpy.data.objects["Fiori"].data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if any((v.co - Vector(p)).length < raggio for p in posti)], context="VERTS")
    print(f"  fiori: ne restano {len(bm.verts)} di {len(me.vertices)}", flush=True)
    bm.to_mesh(me)
    bm.free()


def recita(k, f, s):
    """Posa, espressione, sguardo, vento nei ricci e ritocchi al viso (quanto aggiungere a ogni voce di espressioni.valori) al fotogramma f."""
    a, t = tg.angolo(f, k), f - tg.SCENE[k][0][0] + 1
    ampiezza = max(abs(g) for _, g in tg.ESTREMI[k])
    fase = 1 - a / ampiezza if ampiezza else 1.0         # 0 tutto indietro, 2 tutto avanti
    p, esp, sguardo, vento, viso = dict(s, fase=fase, perno=(a, 0)), ("sorriso", 1.0, "neutro"), None, 0.0, {}
    if k == "1":                                         # cammina guardando l'altalena; fermo, la segue con la testa mentre dondola
        segue = tratto(t, 62, 76)
        p["in_piedi"] = cammino.arriva(t, (-1 + 2.5 * segue * a / 10, 3 - 4 * tratto(t, 20, 62)))
        esp, sguardo = ("curiosita", .55 + .35 * tratto(t, 50, 78), "neutro"), (-27 + 12 * tratto(t, 36, 64) + 4 * segue * a / 10, 3)      # verso la camera: di profilo pieno l'iride girata dall'altra parte lasciava l'occhio bianco
    elif k == "2a":                                      # la mano si avvicina, esita, stringe; solo dopo alza gli occhi, poi guarda la seduta
        su, giu, gesto = tratto(t, 19, 26) * (1 - tratto(t, 31, 38)), tratto(t, 31, 38), cammino.mano(t + 4 * tratto(t, 2, 14))
        p["perno"] = (a, gesto["gira_corda"])
        p["in_piedi"] = sb.mano_sulla_corda(.304, .036, 2, (8 + 2 * tratto(t, 9, 17) - 16 * su + 3 * giu, 17 + 5 * su + 10 * giu), **gesto)
        esp, sguardo = ("curiosita", .35 + .25 * tratto(t, 6, 14) + .2 * su, "neutro"), (13 - 4 * su, -11 + 23 * su - 2 * giu)
    elif k == "2c":
        dondola = math.sin(2 * math.pi * t / 30)
        onda = lambda r: math.sin(2 * math.pi * (t - r) / 30)            # i piedi dondolano e il corpo li sente: prima il busto, poi la testa
        p.update(fase=1 - .08 * onda(3) + .06 * math.sin(2 * math.pi * t / 44), gira=[("testa", "X", 7 + 2.2 * onda(7) - 3 * tratto(t, 8, 30)), ("testa", "Y", 2.6 * onda(11)), ("testa", "Z", 4 * tratto(t, 14, 36)), ("stinco.L", "X", 7 * dondola), ("stinco.R", "X", -7 * dondola)])
        esp, sguardo = ("sorriso", .4 + .4 * tratto(t, 6, 24), "curiosita"), (-2, -15)
    elif k == "3":                                       # una gamba per volta, sempre piu' in fretta; poi si ferma, un ultimo calcio svogliato, si arrende
        dx, sx = movimento.calcio(t, "R"), movimento.calcio(t, "L")
        dopo = [movimento.calcio(t - 3, g) for g in "RL"]                # busto, testa e piedi arrivano dopo
        sforzo, resa = float(np.mean([max(movimento.calcio(t - r, g), 0) for r in range(1, 9) for g in 'RL']) * 2.4), tratto(t, 62, 84)
        p.update(fase=.55 - .32 * sforzo + .25 * resa + .10 * tratto(t, 76, 84) - .26 * tratto(t, 84, 95), perno=(a, movimento.torce(t) - 4 * resa), ginocchio=.9 + max(dx, 0),
                 gira=[("stinco.R", "X", -20 - 66 * dx + 10 * dopo[1]), ("coscia.R", "X", -14 * dx), ("stinco.L", "X", -18 - 74 * sx + 10 * dopo[0]), ("coscia.L", "X", -16 * sx),
                       ("piede.R", "X", 22 * (dopo[0] - dx)), ("piede.L", "X", 22 * (dopo[1] - sx)),
                       ("testa", "X", 5 * sforzo + 11 * resa - 3 * tratto(t, 77, 85) + 6 * tratto(t, 86, 97)), ("testa", "Z", -15 + 5 * (dopo[0] - dopo[1]) + 4 * tratto(t, 66, 80))])
        esp = ("delusione", .8 * tratto(t, 60, 80), "sforzo") if t > 68 else ("sforzo", .6 * tratto(t, 14, 40), "concentrazione") if t > 14 else ("concentrazione", tratto(t, 1, 14), "sorriso")
        if t > 58:
            esp = ("delusione", .4 + .4 * tratto(t, 62, 82), "concentrazione")
        sguardo = (-8, -10 - 7 * resa)
    elif k in ("4", "4c"):
        q = tg.SOFFIO_4
        su, giu = tratto(f, q + 3, q + 16) * (1 - tratto(f, q + 42, q + 56)), tratto(f, q + 42, q + 56) * (1 - .8 * tratto(f, 540, 554))
        sospiro = math.sin(math.pi * min(t / 24, 1))
        p.update(fase=1 - .012 * tg.angolo(f - 4, k), gira=[("testa", "X", 9 - 9 * su + 5 * giu - 3 * sospiro), ("testa", "Z", -7 * su)])
        esp = ("curiosita", .6 * tratto(f, q + 3, q + 16), "delusione") if f < q + 57 else ("sorriso", .2 + .5 * tratto(f, 536, 556), "curiosita")
        sguardo = (-5 + 20 * su + 3 * giu, -17 + 26 * su)
        vento = .036 * max(tg.soffio(f) - .1, 0)
    elif k == "4b":                                      # le gambe vanno da sole: seguono la seduta in ritardo, una un po' dopo l'altra
        dietro = lambda r: tg.angolo(f - r, k) / 9.5
        p.update(fase=1 - .012 * tg.angolo(f - 4, k), gira=[("stinco.L", "X", 21 * dietro(5)), ("stinco.R", "X", 16 * dietro(8)), ("piede.L", "X", 9 * dietro(9)), ("piede.R", "X", 7 * dietro(12))])
        esp = ("curiosita",)
    elif k in ("5a", "5b"):                              # prima il busto che tira le corde, poi le ginocchia, i piedi per ultimi
        g = movimento.spinta
        p.update(fase=g(f), gira=movimento.gambe(g(f), g(f - 2), g(f - 3.5), g(f - 5), g(f - 6.5)))
        testa = 12 * (g(f) - g(f - 4))                   # il busto va indietro e lei resta un attimo dov'era
        if k == "5a":
            su = tratto(f, 634, 648)                     # si guarda le gambe; appena lei risponde alza gli occhi
            p["gira"] += [("testa", "X", 10 - 12 * su + testa), ("testa", "Z", -16)]
            esp = ("concentrazione", tratto(f, 572, 590), "sorriso") if f < 630 else ("scoperta", .6 * tratto(f, 632, 650), "concentrazione")
            sguardo = (-6, -16 + 20 * su)
            sforzo = tratto(f, 580, 594) * (1 - tratto(f, 628, 640)) + .45 * tratto(f, 656, 666) * (1 - tratto(f, 676, 690))      # fronte e palpebre strette finche' spinge
            viso = {c: v * sforzo for c, v in dict(corruga=.5, aggrotta_sx=.24, aggrotta_dx=.3, palpebra_ride_sx=.35, palpebra_ride_dx=.42, sx=.10, dx=.12).items()}
        else:
            p["gira"] += [("testa", "X", testa), *((o, x, .3 * v * g(f - 3) / 2) for o, x, v in sb.SFALSATE)]
            esp, sguardo = ("sorriso", .45 + .45 * tratto(t, 10, 60), "concentrazione"), (-10 - 4 * g(f), 2)
    elif k == "6":                                       # stupore, un primo mezzo sorriso, un respiro, e il sorriso si apre; la risata scoppia allo stacco
        e = .15 + .85 * tratto(t, 1, 20)
        mostra = prove_sorriso.testa_di(f"curiosita-scoperta-{e:.3f}")
        nasce, apre, respiro = tratto(t, 23, 38), tratto(t, 44, 62), tratto(t, 36, 46) * (1 - tratto(t, 47, 60))
        # una guancia, con la sua palpebra, parte due fotogrammi prima; nel respiro le labbra si riavvicinano; la bocca si apre con la risata (853)
        scappa, chiude, scoppia = tratto(t, 20, 27) * (1 - tratto(t, 28, 38)), .55 * tratto(t, 35, 44) * (1 - tratto(t, 45, 57)), tratto(t, 58, 64)
        p.update(fase=1 - a / 45, gira=[("testa", "Z", 9 * tratto(-a, -20, 30)), ("testa", "X", -.75 * (a + 4) + 15 * tratto(-a, -20, 30) - 3.5 * respiro + 2 * apre), ("testa", "Y", 2.5 * nasce), *mostra])
        # indietro col busto, sotto la guancia spuntava l'orecchio lontano: mento un poco piu' giu' e viso piu' girato
        esp, sguardo = ("scoperta", e, "curiosita"), (-8 + 5 * nasce, 4 + 4 * respiro - 2 * apre)
        if t > 23:
            esp = ("felice", .40 * nasce + .36 * apre, "scoperta")
        viso = {"palpebra_ride_sx": .16 * nasce + .30 * scappa, "palpebra_ride_dx": .16 * nasce, "guancia_gonfia_sx": .25 * nasce + .60 * scappa, "guancia_gonfia_dx": .2 * nasce,
                "bocca_scoperta_sx": .12 * scappa - .34 * chiude, "bocca_scoperta_dx": -.34 * chiude, "bocca_sorriso_sx": .38 * chiude, "bocca_sorriso_dx": .36 * chiude, "apertura": -.22 * chiude + .30 * scoppia, "sx": -.10 * respiro, "dx": -.10 * respiro,
                "ciglio_centro_sx": .3 * respiro, "ciglio_centro_dx": .3 * respiro}      # nel respiro le sopracciglia si alzano appena
    elif k in "78":
        alto, ah, vede = tratto(1 - a / ampiezza, .4, 1.8), movimento.ride(f), movimento.guarda_su(f)
        esp = ("risata", .85 + .15 * alto, "felice")      # piena quando e' in alto; a meta' con "felice" diventava un ghigno
        fasi = [min(max(1 - tg.angolo(max(f - r, tg.ESTREMI[k][0][0]), k) / ampiezza, 0), 2) for r in (0, 2, 3, 5, 6)]
        p["fase"] = fasi[0] - .05 * ah                    # le spalle sussultano
        su = 22 * tratto(-(fase - 1), 0, 1)               # indietro alza le ginocchia: si deve vedere che e' seduto
        p["gira"] = [*s["gira"], ("coscia.L", "X", -su), ("coscia.R", "X", -su), *movimento.gambe(*fasi), *prove_sorriso.testa_di("risata", "7C"),
                     *((o, "X", -9 * tratto(fasi[1], 1.3, 2)) for o in ("stinco.L", "stinco.R")),      # in alto davanti le gambe si distendono del tutto
                     ("testa", "X", -13 * (1 - alto) + 7 * (fasi[0] - fasi[3]) + 2.2 * ah - 3 * vede), ("testa", "Y", 3 * math.sin(2 * math.pi * (f - 868) / 136)),      # in basso il mento si alza
                     ("testa", "Z", 11 * (k == "7") * tratto(fasi[1], 1.1, 2))]      # in alto davanti spuntava l'orecchio lontano da sotto la mascella
        viso = {"apertura": .26 * ah - .08 - .24 * vede, "palpebra_luna_sx": -.62 * vede, "palpebra_luna_dx": -.58 * vede, "palpebra_dentro_sx": .6 * vede, "palpebra_dentro_dx": .65 * vede,
                "palpebra_fuori_sx": .4 * vede, "palpebra_fuori_dx": .5 * vede, "sx": -.12 * vede, "dx": -.10 * vede}
        sguardo = (0, 6 * vede)
    p["fase"] = min(max(p["fase"], 0), 2)
    return p, esp, sguardo, vento, viso


def fissa(f, cam, alt, ob, prima):
    """Chiavi della posa com'e' adesso al fotogramma f: camera, altalena, ossa e ogni chiave di forma. Servono solo al mosso."""
    import bpy
    for o in (cam, alt["perno"], *([ob["scheletro"]] if ob else ())):
        for x in ("location", "rotation_euler"):
            o.keyframe_insert(x, frame=f)
    for b in ob["scheletro"].pose.bones if ob else ():
        L, R, _ = b.matrix_basis.decompose()
        b.rotation_mode = "QUATERNION"
        if b.name in prima and prima[b.name].dot(R) < 0:                 # lo stesso giro scritto con l'altro segno farebbe ruotare l'osso al contrario
            R.negate()
        b.location, b.rotation_quaternion = L, R
        prima[b.name] = R.copy()
        b.keyframe_insert("location", frame=f)
        b.keyframe_insert("rotation_quaternion", frame=f)
    for K in bpy.data.shape_keys:
        guidate = {d.data_path for d in K.animation_data.drivers} if K.animation_data else ()
        for x in K.key_blocks[1:]:
            if x.path_from_id("value") not in guidate:
                x.keyframe_insert("value", frame=f)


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
    movimento.morbido()
    assert "capi" in sys.modules                         # veste la maglietta, non la felpa di prima
    base = dove
    for nome in [a for a in arg if "=" not in a]:
        k, dove = nome.rstrip("+"), base + "/calda" * nome.endswith("+")
        if nome in LUCE:
            parco.CAMERE[bozze.SCENE[BASE[k]]["camera"]]["luce"] = LUCE[nome]
        a, b = tg.SCENE[k][0]
        # per le dissolvenze servono due pose in piu', prima o dopo la scena: vanno in oltre/<scena>-<fotogramma>
        prima, dopo = 8 * (k in tg.DISSOLVENZE), 8 * (k in tg.DISSOLVENZE.values() and ("piatto" in opz or nome + "+" not in LUCE))
        if "margine" in opz:                             # qualche fotogramma in piu' ai tre stacchi netti da ritoccare: cosi' non si rifa' la scena
            prima, dopo = 8 * (k in ("0b", "2a", "3")), 8 * (k in ("0a", "1", "2c"))
        nome_di = lambda f: f"{f:04d}" if a <= f <= b else f"oltre/{k}-{f:04d}"
        posto = lambda f: dove if a <= f <= b or "film" in opz else base
        F = [int(x) for x in solo.split(",")] if solo else [*range(a - prima, min(b, tg.BUIO[1]) + 1 + dopo, passo)]
        if "film" in opz:                                 # solo quello che si vede; con margine=8 anche otto fotogrammi per lato, per ritoccare gli stacchi
            m = int(opz.get("margine", 0))
            da, al = tg.visibili(k)
            da, al = max(da - m * (k != "0a"), 1), al + m * (k != "8")
            if nome.endswith("+"):                       # prima la luce calda non c'entra ancora
                da = max(da, next(f for f in range(da, al) if tg.caldo(f)))
            F, prima, dopo = [f for f in F if solo and da <= f <= al] if solo else [*range(da, al + 1, passo)], max(a - da, 0), max(al - b, 0)
        F = [f for f in F if a - prima <= f <= b + dopo and not (opz.get("riprendi") and fatta(nome_di(f), int(opz["w"]), posto(f)))]
        if not F:
            continue
        libera = in_movimento(chiusura, (945, 982, 1020, 1060)) if k == "8" else in_movimento(ritmo, (681, 736, 792)) if k == "5b" else lambda: None
        s = bozze.SCENE[BASE[k]]
        sc, cam, ob, te, alt, _, c = bozze.monta(BASE[k], opz)
        libera()
        cam.data.lens = FOCALE.get(k, cam.data.lens)
        if k in ("3", "4b", "5a", "5b", "7"):
            alt["sx"].visible_camera = False
        if k == "3":
            sb.orlo_sui_pantaloncini(ob)
        if k in "78":
            sb.maglietta_su(ob)
            sb.orlo_sui_pantaloncini(ob)
            fiore = bpy.data.materials["Petalo giallo"].node_tree.nodes["Principled BSDF"].inputs      # un riflesso fermo sembrava una lampadina nel prato
            fiore["Coat Weight"].default_value, fiore["Roughness"].default_value, fiore["Specular IOR Level"].default_value = 0, .7, 0
        if k == "5b":                                    # un fiore a un palmo dall'obiettivo faceva una macchia arancione nel cielo
            sgombra_obiettivo([ritmo(f)[0] for f in range(a, b + 1, 12)])
        foglie = Foglie(k) if k in FOGLIE else None
        piatto, mosso = "piatto" in opz, "mosso" in opz
        sc.render.use_motion_blur = mosso
        if mosso and "verde" not in opz:                 # erba, fiori e foglie si spostano di un'inezia: il mosso li' non si vede e raddoppia i conti
            for o in bpy.data.objects:
                if any(m.type == "NODES" and m.node_group == natura._gruppo_semina() for m in o.modifiers):
                    o.cycles.use_motion_blur = False
        if piatto:
            movimento.piatto(sc, te)
        occhi = lambda: te["testa"].matrix_world @ Vector((0, 0, leonardo.QUOTA_OCCHI))

        def guarda(pos, mira):
            cam.location = pos
            cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        fredda = []
        aria = Aria(k, (lambda f: chiusura(f)[0]) if k == "8" else lambda f: cam.location, occhi(), alt["perno"].matrix_world.translation.copy(), math.degrees(alt["perno"].rotation_euler.x)) if k in "78" and not piatto else None
        if ob:
            luce = c["luce"] if c else lookdev_parco.VISTE[s["vista"]][0] if "vista" in s else s["luce"]
            ricci = bpy.data.objects["ricci"].data
            P = np.empty(len(ricci.points) * 3, np.float32)
            ricci.attributes["position"].data.foreach_get("vector", P)
            scarto = cam.location - occhi()
            if k in "78" and not piatto:                 # come `pannello` nelle tavole
                fredda = [(bpy.data.objects["Sotto la felpa"].data, "energy"), (ob["felpa"].data.materials[0].node_tree.nodes["Contro il giallo"].outputs[0], "default_value")]
                fredda = [(d, n, getattr(d, n)) for d, n in fredda]
        prima_di, fissate = {}, set()

        def posa(f):
            """Camera, altalena, corpo, vestiti ed espressione al fotogramma f."""
            if k in ("0a", "1"):
                _, pos, mira, *_ = sb.largo(float(np.interp(f, (1, 60, 121, 208), (1.16, 1.08, 1.06, .93))))
                guarda(pos, (*mira[:2], mira[2] - .09 * (k == "1")))      # nella 1 piu' bassa: si devono vedere le scarpe
            elif k == "0b":
                q = (f - a) / (b - a)
                guarda((-3.05 + .20 * q, -.50, .60), (0, -.06, .80))
            elif k in ("5b", "8"):
                guarda(*(ritmo if k == "5b" else chiusura)(f))
            p = sguardo = None
            if ob:
                p, esp, sguardo, vento, viso = recita(k, f, s)
                bozze.posa(ob, alt, p, c, p["fase"])
            # l'angolo lo decide sempre il taglio, non la posa
            alt["perno"].rotation_euler = [math.radians(g) for g in (tg.angolo(f, k), 0, p["perno"][1] if ob else 1.5 * math.sin(f / 9) * tg.soffio(f))]
            bpy.context.view_layer.update()
            if not ob:
                return None
            if k == "6":                                 # la camera segue la testa senza ruotare
                cam.location = occhi() + scarto
            altro = {"sguardo": sguardo} if sguardo else {}
            if k in STUPORE:
                altro |= stupore(te, STUPORE[k], 1 - tratto(f - a + 1, 10, 34), esp)
            v = espressioni.valori(*esp)
            altro |= {c: altro.get(c, v.get(c, 0)) + d for c, d in viso.items()}
            altro |= movimento.palpebre(f, v)
            espressioni.espressione(te, *esp, **altro)
            return p, vento

        for f in F:
            sc.frame_set(f)                              # erba e chiome leggono il tempo da qui
            natura.vento(tg.soffio(f))
            if foglie:
                foglie.metti(f)
            if aria:
                aria.metti(f)
            if mosso:                                    # le chiavi del fotogramma prima e di quello dopo; f per ultimo, cosi' la posa resta sua
                for q in (f - 1, f + 1):
                    if q not in fissate and tg.ESTREMI[k][0][0] <= q <= tg.ESTREMI[k][-1][0]:
                        posa(q)
                        fissa(q, cam, alt, ob, prima_di)
                        fissate.add(q)
            fatto = posa(f)
            if mosso and f not in fissate:
                fissa(f, cam, alt, ob, prima_di)
                fissate.add(f)
            if k == "6" and not piatto:                  # appena scoperti i denti stanno nell'ombra del labbro e sembrano gialli: un filo di luce loro, che poi si spegne
                dente = bpy.data.materials["Smalto da latte"].node_tree.nodes["Principled BSDF"].inputs
                dente["Emission Color"].default_value, dente["Emission Strength"].default_value = bl.rgb("#fff1dc"), LUCE_DENTI * (1 - tratto(f, 810, 818))
            bpy.context.view_layer.update()
            if ob:
                p, vento = fatto
                if k in ("4", "4c", "5b", "6", "7", "8"):
                    cam.data.dof.focus_distance = (Vector(cam.location) - occhi()).length - .12
                for d, n, v in fredda:
                    setattr(d, n, v * float(np.interp(p["fase"], (0, 1, 2), (.22, .6, 1))))
                ricci.attributes["position"].data.foreach_set("vector", P)
                ricci.update_tag()
                sb.vento_nei_ricci(movimento.ricci(k, f), (0, 1, .1))    # l'aria del dondolio la fa la molla; resta solo la folata
                if vento and k in ("4", "4c"):
                    sb.vento_nei_ricci(vento, (.80, -.50, .22))
                bpy.context.view_layer.update()
                lookdev_vestiti.riflesso(te, cam)
                pelle.riempi_viso(te, cam, luce)
                os.makedirs(os.path.join(bozze.ROOT, base), exist_ok=True)
                movimento.traccia(os.path.join(bozze.ROOT, base, f"traccia-{k}.jsonl"), k, f, cam, te)
            sb.in_esclusiva(lambda: bl.render(sc, nome_di(f), posto(f)))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
