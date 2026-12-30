"""Tavole dello storyboard, rese dal 3D del film. I testi e i tempi stanno in tavole.py, il PDF lo fa storyboard_pdf.py.

bash src/tavole.sh [w=960 spp=32 dove=render/storyboard/prova] [1A 2B ...]     senza nomi: tutte; w=1600 spp=96 se non detto
Lancia quattro Blender: le scene si costruiscono in parallelo (CPU), i render passano uno alla volta con il lock di gpu.sh.
Le tavole che coincidono con una bozza (3C, 4A, 7C) usano l'immagine gia' in bozze/.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bozze

LARGO = dict(pos=np.array((-3.0, -7.15, 1.08)), mira=np.array((0.72, 0.0, 1.34)))


def largo(k):
    """Il campo largo della scena 1: k = distanza rispetto alla bozza del parco (la camera avanza piano)."""
    return "giorno", tuple(LARGO["mira"] + (LARGO["pos"] - LARGO["mira"]) * k), tuple(LARGO["mira"]), 35, 1.4, 7.4 * k, {}


def in_piedi(pos=(0, 0), giro=0, passo=0.0, corde=False, testa=(0, 0), seduta=1.0):
    """Posa fuori dall'altalena. pos: metri; giro: gradi (0 = guarda verso -Y); passo -1..1: gamba sinistra avanti o indietro;
    corde: mani gia' chiuse sulle corde; testa: gradi (mento in giu', verso la sua sinistra)."""
    def metti(ob, alt):
        import bpy
        from mathutils import Matrix
        import corpo
        import lookdev_camere
        import parco
        import vestiti
        o, rx, D = ob["dati"]["pose"], corpo._rx, {}
        for lato in (1, -1):
            a = passo * lato
            posa = {"petto": rx(3 * abs(passo))}
            posa.update(coscia=rx(-24 * a), stinco=rx(8 * abs(a) + 22 * max(-a, 0)), piede=rx(6 * a - 10 * max(-a, 0)))
            radice = np.eye(4)
            if corde:
                radice[:3, 3] = pos[0] * 100, pos[1] * 100, 0
                posa.update(o["dita"], clavicola=corpo._rot((0, 1, 0), -8))
                posa.update(corpo._braccio(corpo.muovi(posa, radice), o["corda"], 56)[0])
                radice[:3, 3] = 0
            else:
                posa.update(braccio=rx(20 * a) @ corpo._rot((0, 1, 0), 24), avambraccio=rx(-16))
            D[lato] = corpo.muovi(posa, radice)
        # il piede piu' basso tocca terra
        suola = np.array([[6.4, 4.0, 0, 1], [6.4, -12.0, 0, 1]])
        basso = min((suola @ D[k]["piede"].T)[:, 2].min() for k in D) * .01
        arm = ob["scheletro"]
        _scheletro(ob, D, corpo, Matrix)
        for k in ob["corpo"].data.shape_keys.key_blocks[1:]:
            k.value = float(corde and k.name == "presa")
        arm.parent = None
        arm.location = (*pos, (0 if corde else float(parco.altezza(*pos))) - basso)
        arm.rotation_euler = (0, 0, math.radians(giro))
        bpy.context.view_layer.update()
        lookdev_camere.gira(ob, "testa", "X", testa[0])
        lookdev_camere.gira(ob, "testa", "Z", testa[1])
        vestiti.segui(ob, "riposo")
        if corde:                                        # braccia sulle corde: le pieghe della felpa sono quelle del seduto
            ob["felpa"].data.shape_keys.key_blocks["fase_1"].value = seduta
        bpy.context.view_layer.update()
    return metti


ONDA = {}


def vento_nei_ricci(forza, verso):
    """Le ciocche si piegano tanto piu' quanto sono lontane dalla radice. Solo per la tavola: nel film ci sara' la molla."""
    import bpy
    from natura import fbm
    d = bpy.data.objects["ricci"].data
    P = np.empty(len(d.points) * 3, np.float32)
    d.attributes["position"].data.foreach_get("vector", P)
    P = P.reshape(-1, 3)
    n = np.array([c.points_length for c in d.curves])
    da = np.repeat(np.cumsum(n) - n, n)
    u = (np.arange(len(P)) - da) / np.repeat(n - 1, n)
    R = P[da]
    if len(P) not in ONDA:                               # le radici non si muovono: basta calcolarla una volta
        ONDA[len(P)] = .8 + .9 * fbm(R[:, 0] * 22, R[:, 1] * 22, R[:, 2] * 22, 2, seme=5)
    onda = ONDA[len(P)]
    P += (forza * u ** 1.4 * onda)[:, None] * np.array(verso)
    d.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    d.update_tag()


SEDUTO = dict(modo=dict(asimmetria=.4), fase=1.0, gira=[])
VISO4 = dict(luce="ombra", viso=(-28, -.06, 2.9, -.05), fstop=2.8, licenze=dict(sgombra=True))
VISO6 = {k: bozze.SCENE["scena-6-sorriso"][k] for k in ("luce", "fstop", "licenze")}
VISO6["viso"] = (-19, -.10, 2.9, -.05)             # dallo stesso lato di tutte le altre: a +19, come nella bozza, scavalcava il campo
# non solidale come nella bozza: a 24 gradi indietro la camera, che sta 2,9 m davanti al perno, scenderebbe sotto terra
SFALSATE = [("stinco.L", "X", 34), ("coscia.L", "X", 7), ("stinco.R", "X", 9)]
LATO3 = {k: bozze.SCENE["scena-3-tentativi"][k] for k in ("vista", "stretta")}
# `perno` nelle scene senza `fase` si applica dopo (nessuno siede sull'altalena); `ricci` = vento
TAVOLE = {
    "1A": dict(libera=largo(1.06), perno=(2, 0)),
    "1B": dict(libera=largo(1.0), perno=(-2, 0), fase=1, in_piedi=in_piedi((-2.50, -.38), 80, .9), esp=("curiosita", .7)),
    "1C": dict(libera=largo(.94), perno=(1.5, 0), fase=1, in_piedi=in_piedi((-1.86, -.53), 72, 0, testa=(0, 0)), esp=("curiosita", .85)),
    "2A": dict(libera=("giorno", (-.95, -2.55, .95), (.03, -.10, .985), 60, 2.0, 2.55, dict(sgombra=True)), perno=(0, 0), fase=1,
               in_piedi=in_piedi((0, -.03), 0, 0, True, (-9, -8), .5), esp=("curiosita", .6), sguardo=(-10, 16)),
    "2B": dict(SEDUTO, libera=("giorno", (-.86, -1.30, .80), (-.215, 0, .735), 100, 4.0, 1.44, dict(sgombra=True)), perno=(0, 0), esp=("curiosita", .6)),
    "2C": dict(SEDUTO, gira=[("testa", "X", 7)], libera=("giorno", (-1.0, -3.85, .62), (0, -.1, .66), 50, 1.8, 3.75, dict(sgombra=True)), perno=(0, 0),
               esp=("sorriso", .7), sguardo=(-2, -15)),
    "3A": dict(LATO3, fase=.5, modo=dict(asimmetria=.4), perno=(2, -6), ginocchio=1.87,
               gira=[("stinco.R", "X", -80), ("testa", "Z", -12)], esp=("concentrazione", .6), sguardo=(-8, -8)),
    # pedala: gambe opposte alla 3A. Con tutte e due raccolte sembrava gia' il gesto giusto della 5A
    "3B": dict(LATO3, fase=.25, modo=dict(asimmetria=.6), perno=(-2, 9), gira=[("stinco.L", "X", -88), ("coscia.L", "X", -14), ("testa", "Z", -20)],
               esp=("sforzo", .6, "delusione"), sguardo=(-8, -10)),
    "3D": dict(LATO3, fase=.5, modo=dict(asimmetria=.4), perno=(1, -5), ginocchio=.9, gira=[("stinco.R", "X", -22), ("stinco.L", "X", -18), ("testa", "X", 10), ("testa", "Z", -12)], esp=("delusione", .8)),
    "4B": dict(VISO4, fase=1.0, modo=dict(asimmetria=.4), perno=(-3, 0), gira=[("testa", "X", 0), ("testa", "Z", -6)], esp=("curiosita", .55),
               sguardo=(15, 9), ricci=(.034, (.80, -.50, .22))),
    "4C": dict(VISO4, fase=1.0, modo=dict(asimmetria=.4), perno=(1, 0), gira=[("testa", "X", 9)], esp=("sorriso", .45, "curiosita"), sguardo=(-2, -14)),
    "5A": dict(camera="gambe", fase=0.0, gira=[], esp=("concentrazione",)),
    # un ginocchio resta un po' piu' piegato: di profilo le due gambe pari sembravano una sola
    "5B": dict(camera="gambe", fase=2.0, gira=SFALSATE, esp=("concentrazione",)),
    "5C": dict(camera="indietro", fase=0.0, gira=[], esp=("sorriso", .35, "concentrazione"), sguardo=(-10, 0)),
    "5D": dict(camera="indietro", fase=2.0, gira=SFALSATE, esp=("sorriso", .6, "concentrazione"), sguardo=(-18, 2)),
    "6A": dict(VISO6, fase=.4, modo=dict(asimmetria=.4), perno=(24, 0), gira=[("testa", "X", -15)], esp=("sorriso", .3, "curiosita"), sguardo=(-8, 4),
               ricci=(.014, (.1, -1, .1))),
    "6B": dict(VISO6, fase=1.35, modo=dict(asimmetria=.4), perno=(-8, 0), gira=[], esp=("sorriso",), ricci=(.022, (.15, 1, .15))),
    "7A": dict(camera="scena_7", fase=0.0, gira=[], esp=("gioia",), pannello=.22),
    "7B": dict(camera="scena_7", fase=1.0, gira=[], esp=("gioia",), pannello=.6),
}


def prepara():
    import lookdev_parco
    import parco
    import pelle
    import vestiti
    # fra l'ombra della 4 e il sole basso della 5b: il ritmo, con colori ancora vicini al giorno
    parco.LUCI["primo sole"] = dict(
        parco.LUCI["ritmo"], colore="#ffe2bd", energia=8.0, riempi=("#c2c8c4", .70), nuvole=(parco.LUCI["ritmo"]["nuvole"][0], "#fff2dc", "#c6cbd2", 1.45),
        tappe=((0.0, "#ebe3cd"), (0.07, "#dfe4da"), (0.19, "#afd2e4"), (0.38, "#66a6de"), (1.0, "#3872ba")),
        nebbia=dict(distanza=900.0, fredda="#b4cad2", calda="#e8dfc6", forza=0.95, stringe=3.0))
    pelle.RIEMPI["primo sole"] = pelle.RIEMPI["ritmo"]
    vestiti.SOLE_FELPA["primo sole"] = "#fff0da", 1.0
    b = parco.CAMERE["scena_5b"]
    parco.CAMERE["indietro"] = dict(b, ampiezza=17)
    parco.CAMERE["gambe"] = dict(b, luce="primo sole", pos=(-2.75, -.42, .40), mira=(0, -.14, .355), focale=64, fstop=1.8, fuoco=2.65, ampiezza=8, gesto=(.8, .8))
    for n, t in TAVOLE.items():
        if "libera" in t:
            lookdev_parco.VISTE["tavola_" + n] = t["libera"]
            t["vista"] = "tavola_" + n
        bozze.SCENE[n] = t


def mano_sulla_corda(accanto, dietro, giro, testa, braccio=1.0, dita=1.0, lontana=(0.0, 0.0), piega=0.0, gira_corda=0.0, dondola=0.0, respiro=0.0):
    """In piedi di lato all'altalena, fuori dalla corda destra: la mano sinistra la tiene, l'altro braccio pende. Metri e gradi;
    giro positivo = girato verso l'altalena. Per il gesto: braccio e dita 0 = lungo il fianco e aperte, 1 = verso la corda e chiuse;
    lontana = centimetri che mancano alla corda, lungo le dita e dal lato del palmo; piega = busto verso la corda;
    gira_corda = gradi di cui la seduta e' girata, dondola = gradi dell'altalena (la mano segue la corda e tira la spalla); respiro da -1 a 1."""
    def metti(ob, alt):
        import bpy
        from mathutils import Matrix
        import corpo
        import lookdev_camere
        import vestiti
        corda = corpo.ALTALENA["corda"][0]
        D = in_piedi_alla_corda(ob["dati"]["pose"], accanto, dietro, giro, braccio, dita, lontana, piega, gira_corda, dondola, respiro)
        suola = np.array([[6.4, 4.0, 0, 1], [6.4, -12.0, 0, 1]])
        basso = min((suola @ D[k]["piede"].T)[:, 2].min() for k in D) * .01
        _scheletro(ob, D, corpo, Matrix)
        for k in ob["corpo"].data.shape_keys.key_blocks[1:]:
            k.value = dita * (k.name == "presa")
        arm = ob["scheletro"]
        arm.parent = None
        arm.location = (-corda * .01 - accanto, dietro, -basso)
        arm.rotation_euler = (0, 0, math.radians(giro))
        bpy.context.view_layer.update()
        lookdev_camere.gira(ob, "testa", "X", testa[0])
        lookdev_camere.gira(ob, "testa", "Z", testa[1])
        vestiti.segui(ob, "riposo")
        _sotto_la_manica(ob)
    return metti


def seduto_storto(fase, modo, fianco, gira):
    """Seduto con il peso su un fianco: il bacino si inclina di `fianco` gradi (positivo = verso la sua sinistra) sulla natica che resta
    appoggiata, il busto torna quasi dritto e le braccia si rifanno, cosi' le mani restano sulle corde. gira: come in bozze.SCENE."""
    def metti(ob, alt):
        import bpy
        from mathutils import Matrix
        import corpo
        import lookdev_camere
        import vestiti
        corpo.applica_posa(ob, fase, alt, **modo)
        o, D = ob["dati"]["pose"], {}

        def sposta(da, a, g):
            """Porta il punto `da` in `a` e gira di g gradi li' attorno."""
            M = _attorno(da, corpo._rot((0, 1, 0), g))
            M[:3, 3] += a - da
            return M
        for lato in (1, -1):
            A = corpo.posa_altalena(fase, o["dita"], o["corda"], lato=lato, **modo)[0]
            p = lambda n: (A[n] @ [*corpo.OSSA[n][0], 1])[:3]
            natica = np.array([lato * math.copysign(5, fianco), p("coscia")[1], corpo.ALTALENA["sopra"]])
            bacino = _attorno(natica, corpo._rot((0, 1, 0), lato * fianco))
            nuovo = lambda n: (bacino @ [*p(n), 1])[:3]
            busto, gamba = sposta(p("colonna"), nuovo("colonna"), -.35 * lato * fianco), sposta(p("coscia"), nuovo("coscia"), 0)
            X = {n: (bacino if n == "bacino" else gamba if n in ("coscia", "stinco", "piede", "punta") else busto) @ M for n, M in A.items()}
            rel = corpo._braccio(X, o["corda"], corpo._angolo("giro", corpo.fasi_vere(fase, lato=lato, **modo)[0]))[0]
            da_rifare = set()
            for n, (a, _, padre, _) in corpo.OSSA.items():
                if n in rel:
                    X[n] = X[padre] @ _attorno(a, rel[n])
                    da_rifare.add(n)
                elif padre in da_rifare:                 # le dita seguono la mano
                    X[n] = X[padre] @ np.linalg.inv(A[padre]) @ A[n]
                    da_rifare.add(n)
            D[lato] = X
        _scheletro(ob, D, corpo, Matrix)
        bpy.context.view_layer.update()
        for osso, asse, gradi in gira:
            lookdev_camere.gira(ob, osso, asse, gradi)
        vestiti.segui(ob, fase, **modo)
        bpy.context.view_layer.update()
    return metti


def _attorno(p, R):
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, p - R @ p
    return M


APRE = 75.0                                              # gradi


def in_piedi_alla_corda(o, accanto, dietro, giro, braccio=1.0, dita=1.0, lontana=(0.0, 0.0), piega=0.0, gira_corda=0.0, dondola=0.0, respiro=0.0):
    """Le matrici di mano_sulla_corda. o: le pose pronte di corpo.py (dita e corda)."""
    import altalena
    import cammino
    import corpo
    rx, D, corda, I = corpo._rx, {}, corpo.ALTALENA["corda"][0], np.eye(3)
    for lato in (1, -1):
        posa = {**{n: cammino.verso(I, R, dita if lato > 0 else .35) for n, R in o["dita"].items()}, "coscia": rx(-3 * lato), "stinco": rx(3), "colonna": corpo._rot((0, 1, 0), .5 * piega * lato),
                "petto": corpo._rot((0, 1, 0), .5 * piega * lato) @ corpo._rot((0, 0, 1), 2.2 * dondola * lato) @ rx(2 + 1.1 * respiro), "clavicola": corpo._rot((0, 1, 0), -1.2 * respiro)}
        if lato > 0:                                     # _braccio conosce solo la corda di sinistra: il corpo le sta accanto come se fosse quella
            radice = np.eye(4)
            radice[:3, :3] = corpo._rot((0, 0, 1), giro)
            radice[:3, 3] = corda - accanto * 100, dietro * 100, 0
            tiene = lambda R, apre=0.0: corpo._braccio(corpo.muovi(posa, R), o["corda"], 81 - giro - apre)[0]
            presa = tiene(radice)
            if any(lontana) or gira_corda or dondola:              # la mano si sposta: e' come tenere la corda da un corpo spostato al contrario
                M = corpo.muovi({**posa, **presa}, radice)
                a, b = (M["mano"] @ [*corpo.OSSA["mano"][i], 1] for i in (0, 1))
                lungo = (b - a)[:3] / np.linalg.norm(b - a)
                palmo = np.cross(lungo, (0, 0, 1.0))
                palmo *= np.sign(palmo[:2] @ (np.array((corda, 0)) - a[:2])) / np.linalg.norm(palmo)
                fuori = np.eye(4)
                fuori[:3, 3] = lungo * lontana[0] + palmo * lontana[1] + (0, corda * math.sin(math.radians(gira_corda)), 0)
                su, giu = np.eye(4), np.eye(4)           # l'altalena inclinata, vista dalla corda: e' il corpo che gira al contrario attorno al perno
                su[2, 3], giu[2, 3], R = altalena.PERNO_Z * 100, -altalena.PERNO_Z * 100, np.eye(4)
                R[:3, :3] = rx(-dondola)
                fuori = fuori @ su @ R @ giu
                # _braccio tiene il gomito fuori dal fianco contando dal centro dell'altalena: spostato il corpo, si sposta anche quel limite
                limite, corpo.GOMITO_X = corpo.GOMITO_X, corpo.GOMITO_X + .72 * fuori[0, 3]
                presa = tiene(fuori @ radice, APRE * min(lontana[0] / 16, 1))       # lontana, la mano punta in avanti: di lato il gomito finirebbe nella pancia
                corpo.GOMITO_X = limite
            fianco = dict(braccio=rx(-4) @ corpo._rot((0, 1, 0), 22), avambraccio=rx(-14))
            posa.update({n: cammino.verso(fianco.get(n, I), R, braccio) for n, R in presa.items()})
        else:
            posa.update(braccio=rx(-4) @ corpo._rot((0, 1, 0), 22), avambraccio=rx(-14))
        D[lato] = corpo.muovi(posa, np.eye(4))
    return D


def _sotto_la_manica(ob, fino=7.0):
    """La stoffa e' calcolata da seduto e a braccia giu': col braccio alzato stando in piedi la pelle la buca di qualche millimetro
    davanti all'ascella. Qui si toglie quella del braccio sinistro fino a `fino` cm dalla spalla, poco prima dell'orlo."""
    import corpo
    import vestiti
    m = corpo.pelle_pronta()["m"]
    ob["corpo"].vertex_groups["_scoperta"].remove(np.flatnonzero((m["parte"] == 1) & (m["s"] < fino)).tolist())
    x = ob["felpa"]
    if "Orlo al braccio" in x.modifiers:
        return
    # l'orlo, cucito per un braccio che pende, restava teso come un'aletta: lo si accosta al braccio
    f = vestiti.pronti()["felpa"]
    s = (f["V"] - corpo.SPALLA) @ corpo.OSSA["braccio"][3][1]
    g = x.vertex_groups.new(name="_orlo")
    for i in np.flatnonzero((f["parte"] == 1) & (s > 4.5)):
        g.add([int(i)], float(min((s[i] - 4.5) / 3, 1)) * .75, "REPLACE")
    w = x.modifiers.new("Orlo al braccio", "SHRINKWRAP")
    w.target, w.vertex_group, w.wrap_method, w.wrap_mode, w.offset = ob["corpo"], g.name, "NEAREST_SURFACEPOINT", "OUTSIDE_SURFACE", .006
    x.modifiers.move(x.modifiers.find(w.name), x.modifiers.find("Scheletro") + 1)


def orlo_sui_pantaloncini(ob):
    """La stoffa e' calcolata a gambe pari: nei calci, con una coscia piu' alta dell'altra, il pantaloncino bucava l'orlo della
    maglietta. Qui l'orlo gli resta appoggiato sopra. Il bersaglio e' una copia senza spessore: quello interno trarrebbe in inganno."""
    import bpy
    import vestiti
    x, f, sotto = ob["felpa"], vestiti.pronti()["felpa"], ob["pantaloncini"].copy()
    bpy.context.collection.objects.link(sotto)
    sotto.hide_render = True
    for m in [m for m in sotto.modifiers if m.type != "ARMATURE"]:
        sotto.modifiers.remove(m)
    z = f["V"][:, 2] - f["V"][f["parte"] == 0, 2].min()
    g = x.vertex_groups.new(name="_orlo_sotto")
    for i in np.flatnonzero((f["parte"] == 0) & (z < 11)):
        g.add([int(i)], float(np.clip((11 - z[i]) / 4, 0, 1)), "REPLACE")
    nomi = ("Orlo sui pantaloncini", "Orlo morbido", "Orlo di nuovo sopra")      # la lisciatura lo riabbassa di un filo
    for n in nomi[::2]:
        w = x.modifiers.new(n, "SHRINKWRAP")
        w.target, w.vertex_group, w.wrap_method, w.wrap_mode, w.offset = sotto, g.name, "NEAREST_SURFACEPOINT", "OUTSIDE", .0045
    m = x.modifiers.new(nomi[1], "SMOOTH")
    m.vertex_group, m.factor, m.iterations = g.name, .5, 6
    dopo = max(x.modifiers.find(n) for n in ("Scheletro", "Fianchi", "Grembo"))
    for i, n in enumerate(nomi, 1):
        x.modifiers.move(x.modifiers.find(n), dopo + i)


def maglietta_su(ob, cm=4.0):
    """Con le ginocchia alte e il busto avanti l'orlo arrivava in fondo ai pantaloncini: di fronte sembrava un body. Qui, dopo lo
    scheletro, il davanti torna indietro di `cm` lungo il grembo. Va chiamata prima di orlo_sui_pantaloncini, che lo riappoggia."""
    import vestiti
    x, f = ob["felpa"], vestiti.pronti()["felpa"]
    y, z = f["V"][:, 1], f["V"][:, 2] - f["V"][f["parte"] == 0, 2].min()
    peso = (f["parte"] == 0) * np.clip(1 - (z - 1) / 10, 0, 1) * np.clip(-y / 6, 0, 1)
    g = x.vertex_groups.new(name="_grembo")
    for i in np.flatnonzero(peso):
        g.add([int(i)], float(peso[i]), "REPLACE")
    m = x.modifiers.new("Grembo", "DISPLACE")
    m.direction, m.space, m.strength, m.mid_level, m.vertex_group = "Y", "LOCAL", cm * .01, 0, g.name
    x.modifiers.move(x.modifiers.find(m.name), max(x.modifiers.find(n) for n in ("Scheletro", "Fianchi")) + 1)


def _scheletro(ob, D, corpo, Matrix):
    """Matrici delle due meta' del corpo sulle ossa di Blender."""
    S = np.diag([-1.0, 1, 1, 1])
    for b in ob["scheletro"].pose.bones:
        base, lato = (b.name[:-2], b.name[-2:]) if b.name[-2:] in (".L", ".R") else (b.name, "")
        X, padre = D[-1 if lato == ".R" else 1], corpo.OSSA[base][2]
        M = (np.linalg.inv(X[padre]) if padre else np.eye(4)) @ X[base]
        M[:3, 3] *= .01
        if lato == ".R":
            M = S @ M @ S
        L = b.bone.matrix_local
        b.matrix_basis = L.inverted() @ Matrix(M.tolist()) @ L


def in_esclusiva(rendi):
    """Lo stesso lock di gpu.sh, preso solo per la durata del render."""
    import time
    lock = os.environ.get("GPU_LOCK") or os.path.join(bozze.ROOT, "render", ".gpu")
    while True:
        try:
            os.mkdir(lock)
            break
        except OSError:
            time.sleep(.3)
    try:
        rendi()
    finally:
        os.rmdir(lock)


def main(arg):
    import bl
    import bpy
    opz = dict(a.split("=", 1) for a in arg if "=" in a)
    dove = opz.pop("dove", "render/storyboard")
    opz = {"w": 1600, "spp": 96, **opz}
    prepara()
    for n in [a for a in arg if "=" not in a and a != "--"] or TAVOLE:
        t = TAVOLE[n]
        sc, cam, ob, te, alt, s, c = bozze.monta(n, opz)
        if "libera" in t and "in_piedi" in t or "fase" not in t:
            alt["perno"].rotation_euler = [math.radians(g) for g in (t["perno"][0], 0, t["perno"][1])]
        if "ricci" in t:
            vento_nei_ricci(*t["ricci"])
        if "pannello" in t:                              # la luce fredda sotto la felpa e' tarata sulla 7C: qui il busto le sta piu' vicino
            bpy.data.objects["Sotto la felpa"].data.energy *= t["pannello"]
            ob["felpa"].data.materials[0].node_tree.nodes["Contro il giallo"].outputs[0].default_value *= t["pannello"]
        bpy.context.view_layer.update()
        in_esclusiva(lambda: bl.render(sc, n, dove))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
