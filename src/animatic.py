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
import corpo
import espressioni
import movimento
import prove_sorriso
import storyboard as sb
import taglio as tg
from taglio import tratto

DOVE = "render/animatic3"
# scena: voce di bozze.SCENE da cui si monta
BASE = {"0a": "1A", "0b": "soffio", "1": "1B", "2a": "2A", "2c": "2C", "3": "pedala", "4": "4C", "4b": "dettaglio", "4c": "4C", "5a": "gesto", "5b": "ritmo", "6": "6B", "7": "volo", "8": "chiusura"}
FOCALE = {"4": 62, "4c": 62, "6": 70}                              # la testa e' piu' grande e l'85 le tagliava i ricci
VERSO = np.array((.55, -.83, .06))                       # il vento, lo stesso nell'apertura e nella 4: da dietro, un po' da sinistra, verso di noi
# foglie nel vento: quante, centro della zona, mezza larghezza, quota da-a, misura in metri
FOGLIE = {"0a": (60, (0, -.6), 2.6, (.25, 2.2), .095), "1": (16, (0, -.6), 2.6, (.25, 1.8), .095), "0b": (30, (0, 0), 1.1, (.25, 1.5), .052), "4": (44, (0, .75), .65, (.55, 1.60), .050)}
# la foglia che si riconosce: una strada sola nel mondo (fotogramma, x, y, z), la stessa per 0a e 0b. Passa fra le corde a 43, la
# seduta si muove da 46; accanto alla corda perde il vento, fa un giro e lo riprende
_STRADA = [(24, -1.55, 2.35, .30), (34, -.72, 1.15, 1.05), (43, -.03, 0, 1.38), (49, .22, -.37, 1.20), (55, .38, -.56, .97), (61, .50, -.69, 1.04), (67, .66, -1.01, 1.20), (74, 1.02, -1.64, 1.22), (82, 1.55, -2.5, 1.25)]
# misura, da che parte guarda (gradi: 0 = verso -Y, -90 = verso -X; gira verso la camera della 0b) e strada. Nella 4 passa dietro la sua spalla destra, riappare sopra la sinistra e sfila davanti alla corda, lontana dal viso
STRADA = {"0a": (.16, (-25, -72), _STRADA), "0b": (.16, (-25, -72), _STRADA),
          "4": (.08, (-28, -28), [(391, -.55, 2.6, .55), (399, -.10, 1.42, .74), (405, .06, .56, .75), (409, .13, .16, .79), (413, .21, -.16, .86), (418, .29, -.36, .95), (423, .37, -.52, 1.05), (428, .52, -.80, 1.08), (434, .85, -1.35, 1.12)])}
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
    # viso e piedi insieme, perche' si veda lui che la scopre, e dallo stesso lato dei calci inutili della 3: abbastanza di fianco da
    # confrontare le gambe con il dettaglio della 4b. Il cavalletto vicino
    # coprirebbe il gesto o davanti o dietro: in questa scena la camera non lo vede (vedi `main`), le ombre restano
    parco.CAMERE["gesto"] = dict(parco.CAMERE["gambe"], pos=(-2.86, -2.26, .74), mira=(0, -.14, .68), focale=43, fuoco=3.5, fstop=.9, licenze=dict(parco.CAMERE["gambe"]["licenze"], quinte=-24.0))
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
    parco.CAMERE["dettaglio"] = dict(parco.CAMERE["gambe"], luce=bozze.SCENE["4C"]["luce"], mira=(0, -.15, .42), focale=50)      # largo quanto basta a vedere busto e mano fermi: non fa fatica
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
        self.nasce, self.via = k != "0b", np.zeros(n, bool)
        verde, oro = alberi.lamina("Foglie nel vento", "#7f9a34", "#d8c04c", nebbia=False), alberi.lamina("Foglia d'oro", "#f2a01c", "#ffd257", nebbia=False)
        m, N, b, out = materiale("Petali nel vento")
        b.inputs["Base Color"].default_value = bl.rgb("#f6b9ab")
        M, self.F = Maglia(), []
        for i in range(n):
            V, F, _ = parco._petalo(r, 1.0, .55 if i % 3 else .75, .1, r.uniform(.4, 1.3), 6, .1)
            M.aggiungi(V - V.mean(0), F, int(i % 3 == 0))
            self.F.append((V - V.mean(0)) * misura * r.uniform(.75, 1.25))
        self.oro = None
        if k in STRADA:
            V, F, x = parco._petalo(np.random.default_rng(3), 1.0, .62, .12, .9, 14)
            V[:, 1] *= np.minimum(np.minimum(5 * x + .1, 3.2 * (1 - x) + .04), 1)      # a punta, con il picciolo: un petalo cosi' grande sembrava carta
            M.aggiungi(V - V.mean(0), F, 2)
            self.oro = (V - V.mean(0)) * STRADA[k][0], STRADA[k][1], np.array(STRADA[k][2], float)
        self.ob = M.oggetto("Foglie nel vento", (verde, m, oro))
        lato = np.array((-VERSO[1], VERSO[0], 0))
        self.C = np.c_[np.full(n, cx), np.full(n, cy), r.uniform(z0, z1, n)] + lato * r.uniform(-largo, largo, (n, 1))
        self.ritardo = np.sort(r.uniform(.3 * (k == "0a"), 1.9, n)) if k in ("0a", "4") else r.uniform(*((-.3, 2.2) if k == "0b" else (2.6, 4.4)), n)
        self.passo, self.giri, self.fasi = r.uniform(2.3, 3.6, n), r.uniform(1.0, 2.6, (n, 3)), r.uniform(0, 6.28, (n, 3))

    def dove(self, f):
        """Dove sono le foglie, da quanti secondi e quanto sono gia' grandi: si staccano dall'erba poco prima dell'altalena, senza
        attraversare tutto il prato."""
        t = (f - self.q) / tg.FPS - self.ritardo
        s = self.passo * t - (0 if self.q == tg.SOFFIO_4 else .8)
        P = self.C + VERSO * s[:, None]
        P[:, 2] += .16 * np.sin(2.6 * t + self.fasi[:, 0]) + .05 * np.sin(6 * t + self.fasi[:, 1])
        P[:, 1] += .12 * np.sin(2.1 * t + self.fasi[:, 2])
        su = np.clip((s + 3.4) / 1.4, 0, 1) if self.nasce else np.ones(len(s))
        su = su * su * (3 - 2 * su) * ~self.via
        P[:, 2] = .1 + (P[:, 2] - .1) * su
        return P, t, np.minimum(3 * su, 1)

    def libera_viso(self, camera, viso, fotogrammi, raggio=.24):
        """Toglie chi in qualche momento passerebbe fra la camera e il viso."""
        for f in fotogrammi:
            P, o = self.dove(f)[0], np.array(camera)
            d = np.array(viso(f)) - o
            t = (P - o) @ d / (d @ d)
            self.via |= (t > 0) & (t < 1) & (np.linalg.norm(P - o - t[:, None] * d, axis=1) < raggio * t)
        print(f"  foglie: {self.via.sum()} di {len(self.via)} sarebbero passate davanti al viso", flush=True)

    def metti(self, f):
        from mathutils import Euler
        gira = lambda g: np.array(Euler(g).to_matrix()).T
        P, t, su = self.dove(f)
        V = [v @ gira(g * 2.2 * q + a) * k + p for v, g, q, a, p, k in zip(self.F, self.giri, t, self.fasi, P, su)]
        if self.oro:
            v, (da, a), K = self.oro
            u = f - K[0, 0]                              # sfarfalla ma non si mette mai di taglio: la si deve riconoscere
            g = gira((1.25 + .4 * math.sin(.36 * u + 2), .7 * math.sin(.23 * u), math.radians(da + (a - da) * tratto(f, 46, 58)) + .35 * math.sin(.19 * u + 1)))
            V.append(v @ g * tratto(f, K[0, 0], K[0, 0] + 5) * (1 - tratto(f, K[-1, 0] - 3, K[-1, 0])) + strada(f, K))
        self.ob.data.vertices.foreach_set("co", np.concatenate(V).astype(np.float32).ravel())
        self.ob.data.update()


def fronde(quanto=2.0, ritardo=8):
    """Nella 4 l'albero sfocato a destra risponde alla folata, piano e un attimo dopo i ricci: si piega dal piede e oscilla appena.
    Le foglie da sole, cosi' sfocate, non si vedrebbero muovere. E' una delle istanze di «Quinte»: restituisce chi la piega al fotogramma f."""
    import bpy
    from mathutils import Matrix, Vector
    me = bpy.data.objects["Quinte"].data
    i = min(range(len(me.vertices)), key=lambda i: (me.vertices[i].co.xy - Vector((31.6, 34.5))).length)
    rot = me.attributes["rot"].data[i]
    dritto = Matrix.Rotation(rot.vector.z, 3, "Z")

    def piega(f):
        u = f - tg.SOFFIO_4 - ritardo
        onda = .3 * tratto(u, 0, 14) * math.exp(-u / 30) * math.sin(2 * math.pi * u / 26) if u > 0 else 0
        a = math.radians(quanto) * ((tg.soffio(f - ritardo) - .1) / .9 + onda)
        rot.vector = (Matrix.Rotation(a, 3, Vector((-VERSO[1], VERSO[0], 0))) @ dritto).to_euler()
        me.update()
    return piega


def strada(f, K):
    """Il punto al fotogramma f di una curva liscia che passa per le righe (fotogramma, x, y, z) di K."""
    T, X = K[:, 0], K[:, 1:]
    m, f = np.gradient(X, T, axis=0), min(max(f, T[0]), T[-1])
    i = min(int(np.searchsorted(T, f, "right")) - 1, len(T) - 2)
    h = T[i + 1] - T[i]
    u = (f - T[i]) / h
    return (2 * u ** 3 - 3 * u ** 2 + 1) * X[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (3 * u ** 2 - 2 * u ** 3) * X[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]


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


def sentiero(cam, davanti=1.9):
    """Dove Leonardo cammina e, da li', per `davanti` metri verso la camera l'erba e' calpestata e non ci sono fiori: si devono vedere
    gli appoggi, soprattutto l'ultimo."""
    import bmesh
    import bpy
    g, o = math.radians(cammino.GIRO), np.array(cam.matrix_world.translation)[:2]
    A = np.array([(cammino.FINE[0] - q * math.sin(g), cammino.FINE[1] + q * math.cos(g)) for q in np.arange(-.15, 1.9, .06)])
    V = (o - A) / np.linalg.norm(o - A, axis=1, keepdims=True)

    def scarto(P):
        """Quanto e' folta l'erba in P: 0 sul sentiero, 1 da 35 centimetri in poi."""
        d = np.full(len(P), 9.0)
        for a, v in zip(A, V):
            u = np.clip((P - a) @ v, 0, davanti)
            d = np.minimum(d, np.linalg.norm(P - a - u[:, None] * v, axis=1))
        return np.array([tratto(x, .12, .35) for x in d])
    me = bpy.data.objects["Prato"].data
    P, M = (np.empty(len(me.vertices) * 3, np.float32) for _ in range(2))
    me.vertices.foreach_get("co", P)
    me.attributes["misura"].data.foreach_get("vector", M)
    M = M.reshape(-1, 3) * (.3 + .7 * scarto(P.reshape(-1, 3)[:, :2]))[:, None]
    me.attributes["misura"].data.foreach_set("vector", M.astype(np.float32).ravel())
    me = bpy.data.objects["Fiori"].data
    bm = bmesh.new()
    bm.from_mesh(me)
    s = scarto(np.array([v.co[:2] for v in bm.verts]))
    bmesh.ops.delete(bm, geom=[v for v, x in zip(list(bm.verts), s) if x < .6], context="VERTS")
    bm.to_mesh(me)
    bm.free()


def scarto(a, b):
    """Quanto manca, voce per voce, per vedere l'espressione `a` al posto di `b` (due uscite di espressioni.valori)."""
    return {c: a.get(c, 0) - b.get(c, 0) for c in {**a, **b} if c != "sguardo"}


def idea(f):
    """Il viso della 4c dal momento in cui alza gli occhi (539): un punto davanti a lui, il dubbio «e se provassi?», e alla fine solo un
    accenno di sorriso. Quanto aggiungere all'espressione della scena; la 5a riparte da qui."""
    chiude, dubbio, accenno = tratto(f, 537, 545), tratto(f, 541, 548) * (1 - tratto(f, 555, 563)), tratto(f, 553, 564)
    lati = dict(aggrotta_dx=.60 * dubbio, ciglio_centro_sx=.35 * dubbio, palpebra_ride_dx=.30 * dubbio + .18 * accenno, palpebra_ride_sx=.12 * dubbio + .20 * accenno,
                angolo_alto_sx=.50 * accenno, angolo_alto_dx=.42 * accenno, bocca_sorriso_sx=.42 * accenno, bocca_sorriso_dx=.34 * accenno)
    return dict(lati, apertura=-.36 * chiude, bocca_o=-.62 * chiude, labbra_avanti=-.10 * chiude - .35 * accenno, labbra_strette=.30 * dubbio, bocca_lato=.85 * dubbio, corruga=.45 * dubbio)


def dentro_la_maglietta(ob, watt=.25):
    """Una lucina nel petto, che vede solo la stoffa: dalle maniche larghe l'interno sembrava un buco nero."""
    import bpy
    x = bpy.data.objects.new("Dentro la maglietta", bpy.data.lights.new("Dentro la maglietta", "POINT"))
    bpy.context.scene.collection.objects.link(x)
    x.data.energy, x.data.shadow_soft_size, x.visible_camera = watt, .03, False
    x.parent, x.parent_type, x.parent_bone = ob["scheletro"], "BONE", "petto"
    x.location = (0, -.07, 0)                            # dalla cima dell'osso, a meta' del petto
    x.light_linking.receiver_collection = bpy.data.collections.new("Solo la stoffa")
    for n in ("felpa", "felpa_collo", "felpa_fondo"):
        if n in ob:
            x.light_linking.receiver_collection.objects.link(ob[n])


def recita(k, f, s):
    """Posa, espressione, sguardo, vento nei ricci e ritocchi al viso (quanto aggiungere a ogni voce di espressioni.valori) al fotogramma f."""
    a, t = tg.angolo(f, k), f - tg.SCENE[k][0][0] + 1
    ampiezza = max(abs(g) for _, g in tg.ESTREMI[k])
    fase = 1 - a / ampiezza if ampiezza else 1.0         # 0 tutto indietro, 2 tutto avanti
    p, esp, sguardo, vento, viso = dict(s, fase=fase, perno=(a, 0)), ("sorriso", 1.0, "neutro"), None, 0.0, {}
    if k == "1":                                         # cammina guardando l'altalena; fermo, la segue con la testa mentre dondola
        t -= 8                                           # parte un attimo dopo: allo stacco (201) si sta ancora fermando, e il salto fino alla corda si legge
        segue = tratto(t, 62, 76)
        p["perno"] = (a, tg.storta(f))
        p["in_piedi"] = cammino.arriva(t, (-1 + 2.5 * segue * a / 10, 3 - 4 * tratto(t, 20, 62)))
        esp, sguardo = ("curiosita", .55 + .35 * tratto(t, 50, 78), "neutro"), (-27 + 12 * tratto(t, 36, 64) + 4 * segue * a / 10, 3)      # verso la camera: di profilo pieno l'iride girata dall'altra parte lasciava l'occhio bianco
    elif k == "2a":                                      # la mano aspetta la corda, la prende al volo e la ferma; solo dopo alza gli occhi, poi guarda la seduta
        u = f - tg.PRESA                                 # fotogrammi dal contatto
        su, giu, gesto = tratto(u, 10, 17) * (1 - tratto(u, 21, 28)), tratto(u, 21, 28), cammino.mano(u + 20)
        storta, tocca = tg.storta(f) + gesto.pop("gira_corda"), tg.angolo(tg.PRESA, k)
        dondola = a if u > 0 else tocca + (a - tocca) * tratto(u, -5, 0)      # prima del contatto la mano va dove la corda sara'
        respiro = math.sin(2 * math.pi * (f - 196) / 50)
        p["perno"] = (a, storta)
        p["in_piedi"] = sb.mano_sulla_corda(.304, .036, 2, (8 + 2 * tratto(u, -3, 4) - 16 * su + 3 * giu - .5 * respiro, 17 + .5 * a + 5 * su + 10 * giu), **gesto, gira_corda=storta, dondola=dondola, respiro=respiro)
        esp, sguardo = ("curiosita", .35 + .25 * tratto(u, -6, 2) + .2 * su, "neutro"), (13 + .9 * a - 4 * su, -11 + 23 * su - 2 * giu)      # con gli occhi segue la corda che passa
    elif k == "2c":                                      # si assesta su un fianco, poi un piede cerca il terreno, due volte, e non lo trova
        cerca = tratto(t, 9, 16) * (1 - tratto(t, 27, 35))
        tocca = sum(math.sin(math.pi * min(max((t - q) / 6, 0), 1)) ** 2 for q in (15, 21))
        fianco = -2.5 + 7.5 * tratto(t, 2, 14) - 3 * tratto(t, 26, 36)
        dondola = math.sin(2 * math.pi * t / 30)
        onda = lambda r: math.sin(2 * math.pi * (t - r) / 30)            # i piedi dondolano e il corpo li sente: prima il busto, poi la testa
        p["fase"] = 1 - .08 * onda(3) + .06 * math.sin(2 * math.pi * t / 44)
        p["in_piedi"] = sb.seduto_storto(p["fase"], s["modo"], fianco, [
            ("testa", "X", 7 + 2.2 * onda(7) - 3 * tratto(t, 8, 30) + 3 * cerca), ("testa", "Y", 2.6 * onda(11) - .5 * fianco), ("testa", "Z", 4 * tratto(t, 14, 36)),
            ("stinco.L", "X", 7 * dondola * (1 - cerca) + (6 - 13 * tocca) * cerca), ("stinco.R", "X", -7 * dondola * (1 - .5 * cerca)),
            ("coscia.L", "X", 4 * cerca), ("piede.L", "X", (15 + 18 * tocca) * cerca), ("piede.R", "X", -4 * onda(4))])
        esp, sguardo = ("sorriso", .4 + .4 * tratto(t, 6, 24), "curiosita"), (-2, -15)
    elif k == "3":                                       # una gamba per volta, sempre piu' in fretta; poi si ferma, un ultimo calcio svogliato, si arrende
        dx, sx = movimento.calcio(t, "R"), movimento.calcio(t, "L")
        dopo = [movimento.calcio(t - 3, g) for g in "RL"]                # busto, testa e piedi arrivano dopo
        sforzo, resa = float(np.mean([max(movimento.calcio(t - r, g), 0) for r in range(1, 9) for g in 'RL']) * 2.4), tratto(t, 62, 84)
        p.update(fase=.55 - .32 * sforzo + .25 * resa + .10 * tratto(t, 76, 84) - .26 * tratto(t, 84, 95), perno=(a, movimento.torce(t) - 4 * resa), ginocchio=.9 + max(dx, 0),
                 gira=[("stinco.R", "X", -15 - 69 * dx + 10 * dopo[1]), ("coscia.R", "X", -14 * dx), ("stinco.L", "X", -24 - 68 * sx + 10 * dopo[0]), ("coscia.L", "X", -16 * sx),
                       ("piede.R", "X", 22 * (dopo[0] - dx)), ("piede.L", "X", 22 * (dopo[1] - sx)),
                       ("testa", "X", 5 * sforzo + 11 * resa - 3 * tratto(t, 77, 85) + 6 * tratto(t, 86, 97)), ("testa", "Z", -15 + 5 * (dopo[0] - dopo[1]) + 4 * tratto(t, 66, 80))])
        p["piu"] = {"clavicola.L": 7 * max(dopo[0], 0), "clavicola.R": 7 * max(dopo[1], 0)}          # la spalla opposta sente lo sforzo
        esp = ("concentrazione", tratto(t, 0, 17), "sorriso") if t <= 17 else ("sforzo", .6 * tratto(t, 17, 40), "concentrazione")
        if t > 58:                                       # perde la speranza mentre ancora prova: prima cedono guance e occhi, poi gli angoli della bocca
            esp = ("delusione", .4 + .4 * tratto(t, 62, 82), "concentrazione")
            tesa, resa_viso = espressioni.valori("sforzo", .6, "concentrazione"), espressioni.valori(*esp)
            viso = {c: x * (1 - (tratto(t, 60, 68) if c.startswith(espressioni.DELLA_BOCCA) else tratto(t, 58, 66))) for c, x in scarto(tesa, resa_viso).items()}
        sguardo = (-8, -10 - 7 * resa)
    elif k in ("4", "4c"):
        q = tg.SOFFIO_4
        su, giu = tratto(f, q + 3, q + 16) * (1 - tratto(f, q + 42, q + 56)), tratto(f, q + 42, q + 56) * (1 - .8 * tratto(f, 540, 554))
        sospiro = math.sin(math.pi * min(t / 24, 1))
        p.update(fase=1 - .012 * tg.angolo(f - 4, k), gira=[("testa", "X", 9 - 9 * su + 5 * giu - 3 * sospiro), ("testa", "Z", -7 * su)])
        esp = ("curiosita", .6 * tratto(f, q + 3, q + 16), "delusione") if f < q + 57 else ("sorriso", .2, "curiosita")
        sguardo = (-5 + 20 * su + 3 * giu, -17 + 26 * su)
        vento = .036 * max(tg.soffio(f) - .1, 0)
        if k == "4c":                                    # smette di guardarsi le gambe e sceglie un punto davanti a se'
            avanti = tratto(f, 538, 543)
            sguardo, viso = (-2 + 6 * avanti, -14 + 12 * avanti), idea(f)
            p["gira"] = [("testa", "X", 14 - 7 * tratto(f, 540, 552) + 2 * tratto(f, 553, 564)), ("testa", "Z", -2 * tratto(f, 540, 553)), ("testa", "Y", 5 * tratto(f, 543, 554))]
    elif k == "4b":                                      # le gambe vanno da sole: seguono la seduta in ritardo, una un po' dopo l'altra
        dietro = lambda r: tg.angolo(f - r, k) / 6.2     # molli: la tavola inverte per prima, poi gli stinchi, le punte per ultime
        p.update(fase=1 - .012 * tg.angolo(f - 4, k), gira=[("stinco.L", "X", -5 + 24 * dietro(12)), ("stinco.R", "X", 3 + 21 * dietro(15)), ("piede.L", "X", 6 + 14 * dietro(19)), ("piede.R", "X", 8 + 13 * dietro(22))])
        esp = ("curiosita",)
    elif k in ("5a", "5b"):                              # busto e gambe hanno tempi loro (vedi `spinta`); la gamba destra un filo dopo, i piedi per ultimi
        g = movimento.spinta
        busto = lambda q: min(max(g(q, True), 0), 2)
        p.update(fase=busto(f), gira=movimento.gambe(busto(f), g(f), g(f - 1.5), g(f - 3), g(f - 4.5)))
        t_busto, _, t_gamba = corpo.fasi_vere(busto(f), ampiezza=.8 if k == "5a" else .65, asimmetria=.4, lato=-1)
        p["ginocchio"] = corpo.fase_ginocchio(t_busto, t_gamba + g(f - 1.5) - busto(f))      # la gamba vicina corre avanti al busto: senza, restava gonfia come da piegata
        testa = 12 * (busto(f) - busto(f - 4))           # il busto va indietro e lei resta un attimo dov'era
        p["piu"] = {"anca": -2.5 * tratto(busto(f), .3, 1.5)}              # distendendosi non scivola sulla tavola: il bacino ruota sul posto
        if k == "5a":
            stringe = tratto(f, 578, 586) * (1 - tratto(f, 600, 616))      # riapre appena le dita, le richiude, e ci si raccoglie attorno
            molla = lambda q: .5 * tratto(f, q - 6, q) * (1 - tratto(f, q + 1, q + 5))
            p["piu"] |= {"colonna": 5 * stringe, "petto": 5 * stringe, "clavicola.L": 5 * stringe, "clavicola.R": 5 * stringe, "dita.R": molla(577), "dita.L": molla(581)}
            su = tratto(f, 634, 648)                     # si guarda le gambe; appena lei risponde alza gli occhi
            avanti = tratto(f, 644, 658) * (1 - tratto(f, 666, 680))      # la seconda volta si raccoglie guardando gia' dove vuole arrivare
            p["gira"] += [("testa", "X", 10 - 12 * su - 9 * avanti + testa), ("testa", "Z", -16 + 5 * su)]
            esp = ("scoperta", .6 * tratto(f, 624, 648), "concentrazione")
            giu = tratto(f, 568, 574)                    # entra con lo sguardo della 4c, davanti; col battito di ciglia scende alle gambe
            sguardo = (4 - 10 * giu, -2 - 14 * giu + 20 * su)
            sforzo = tratto(f, 580, 594) * (1 - tratto(f, 616, 632)) + .45 * tratto(f, 656, 666) * (1 - tratto(f, 676, 690))      # fronte e palpebre strette finche' spinge
            viso = {c: v * sforzo for c, v in dict(corruga=.4, aggrotta_sx=.12, aggrotta_dx=.18, palpebra_ride_sx=.35, palpebra_ride_dx=.42, sx=.10, dx=.12, angolo_alto_sx=.35, angolo_alto_dx=.25).items()}
            prima = 1 - tratto(f, 566, 582)              # il viso con cui finisce la 4c
            for c, v in scarto(espressioni.valori("sorriso", .2, "curiosita"), espressioni.valori(*esp)).items() if prima else ():
                viso[c] = viso.get(c, 0) + v * prima
            for c, v in idea(564).items() if prima else ():
                viso[c] = viso.get(c, 0) + v * prima
        else:
            tira = 5 * tratto(f, 726, 738) * (1 - tratto(f, 746, 760))      # la terza spinta la fa anche con le spalle
            p["piu"] |= {"clavicola.L": tira, "clavicola.R": tira}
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
    from mathutils import Matrix, Vector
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
        if k == "6":                                     # un dito piu' su: indietro, le punte delle scarpe entravano dal bordo basso
            cam.data.shift_y += .022
        if ob:
            dentro_la_maglietta(ob)
        if k in ("3", "5a"):                             # raccolto, col busto in avanti, il pantaloncino usciva dall'orlo
            sb.orlo_sui_pantaloncini(ob)
        if k in "78":
            sb.maglietta_su(ob)
            sb.orlo_sui_pantaloncini(ob)
            fiore = bpy.data.materials["Petalo giallo"].node_tree.nodes["Principled BSDF"].inputs      # un riflesso fermo sembrava una lampadina nel prato
            fiore["Coat Weight"].default_value, fiore["Roughness"].default_value, fiore["Specular IOR Level"].default_value = 0, .7, 0
        if k == "5b":                                    # un fiore a un palmo dall'obiettivo faceva una macchia arancione nel cielo
            sgombra_obiettivo([ritmo(f)[0] for f in range(a, b + 1, 12)])
        if k == "1":
            sentiero(cam)
        next(n for n in natura._gruppo_semina().nodes if n.bl_idname == "FunctionNodeAxisAngleToRotation").inputs[0].default_value = (-VERSO[1], VERSO[0], 0)      # erba e chiome si piegano dove vanno le foglie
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
            if k == "4":
                perno, h, g0 = alt["perno"].matrix_world.translation.copy(), occhi(), alt["perno"].rotation_euler.x
                foglie.libera_viso(cam.location, lambda f: perno + Matrix.Rotation(math.radians(tg.angolo(f, k)) - g0, 3, "X") @ (h - perno), range(a, b + 1))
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
                movimento.PIU = p.get("piu", {})
                bozze.posa(ob, alt, p, c, p["fase"])
            # l'angolo lo decide sempre il taglio, non la posa
            alt["perno"].rotation_euler = [math.radians(g) for g in (tg.angolo(f, k), 0, p["perno"][1] if ob else tg.storta(f))]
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

        albero = fronde() if k == "4" else None
        for f in F:
            sc.frame_set(f)                              # erba e chiome leggono il tempo da qui
            natura.vento(tg.soffio(f))
            if foglie:
                foglie.metti(f)
            if albero:
                albero(f)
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
                    sb.vento_nei_ricci(vento, (*VERSO[:2] * .945, .22))      # la stessa corrente delle foglie
                bpy.context.view_layer.update()
                lookdev_vestiti.riflesso(te, cam)
                pelle.riempi_viso(te, cam, luce)
                os.makedirs(os.path.join(bozze.ROOT, base), exist_ok=True)
                movimento.traccia(os.path.join(bozze.ROOT, base, f"traccia-{k}.jsonl"), k, f, cam, te)
            sb.in_esclusiva(lambda: bl.render(sc, nome_di(f), posto(f)))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
