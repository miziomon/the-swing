"""Vestiti: viste, tavole e misure delle sagome.

.venv/Scripts/python.exe src/vestiti.py                      prima di tutto (e corpo.py, leonardo.py, ricci.py se sono cambiati): niente GPU
bash src/gpu.sh src/lookdev_vestiti.py [gruppi] [scala=.5 spp=32 suff=_x]     bozze (nomi in GRUPPI)
    altre opzioni: calvo (senza ricci), argilla (corpo e testa senza materiali), liscia (senza peluria), vista=trequarti, asimmetria=1 verso=-1
bash src/gpu.sh src/lookdev_vestiti.py finale [gruppi]       consegne a piena risoluzione
bash src/gpu.sh src/lookdev_vestiti.py scena_7 [finale fase=0,2]           inquadratura di parco.CAMERE con il personaggio completo (anche scena_5b)
bash src/gpu.sh src/lookdev_vestiti.py tempi                 secondi a 1920x804 e VRAM, con e senza vestiti
blender -b --factory-startup -P src/lookdev_vestiti.py -- misure      compenetrazioni e continuita': niente render, niente GPU
.venv/Scripts/python.exe src/lookdev_vestiti.py              compone le tavole e misura le sagome contro il concept
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lookdev_corpo
from lookdev_corpo import ALTO, CONCEPT, FIGURA, ROOT

CARTELLA = f"{ROOT}/render/vestiti"
# gruppo: posa, dimensioni in pixel, {vista: (azimut, elevazione, punto mirato in metri, altezza inquadrata in metri)}
GRUPPI = {
    # il tre quarti del concept e' a 45 gradi, non ai 38 di lookdev_corpo: lo dicono sia la pelle sia i vestiti
    "foglio": ("riposo", (800, 1240), {**lookdev_corpo.GRUPPI["foglio"][2], "trequarti": (-45, *lookdev_corpo.GRUPPI["foglio"][2]["trequarti"][1:])}),
    "seduto": ("seduto", (1100, 1300), {"trequarti": (-35, 6, (0, -.03, .72), 1.25), "lato": (-90, 2, (0, -.06, .72), 1.25)}),
    "spinta": ("spinta", (1100, 1300), {"trequarti": (-35, 6, (0, .04, .68), 1.25), "lato": (-90, 2, (0, .02, .68), 1.30)}),
    "raccolte": ("raccolte", (1100, 1300), {"trequarti": (-35, 6, (0, -.06, .72), 1.25), "lato": (-90, 2, (0, -.10, .72), 1.25)}),
    "dettaglio_felpa": ("riposo", (1100, 1000), {"scollo": (-14, 14, (.01, -.03, .735), .20), "manica": (52, 6, (.185, -.02, .585), .20)}),
    "dettaglio_scarpa": ("riposo", (1100, 836), {"trequarti": (-38, 16, (.078, -.035, .07), .20), "fianco": (76, 6, (.078, -.035, .07), .20)}),
    # controlli
    "orli": ("seduto", (900, 900), {"collo_alto": (10, 58, (0, 0, .78), .26), "collo_dietro": (160, 40, (0, .02, .78), .26), "gambe": (-20, -12, (0, -.12, .44), .30), "polso": (-80, 40, (-.17, -.02, .66), .22)}),
    "orli_spinta": ("spinta", (900, 900), {"collo_alto": (0, 40, (0, .20, .72), .30), "gambe": (-12, -25, (0, -.10, .45), .32), "ascella": (-70, -5, (-.12, .12, .64), .26), "retro": (150, 5, (0, .1, .58), .55)}),
    "scollo": ("raccolte", (900, 700), {"davanti": (0, 3, (0, -.13, .765), .17), "sinistra": (55, 14, (0, -.12, .775), .17), "destra": (-55, 14, (0, -.12, .775), .17), "dietro": (180, 12, (0, -.08, .78), .17)}),
    "nuca": ("spinta", (900, 700), {"dietro": (180, 12, (0, .16, .75), .3), "lato": (130, 25, (0, .16, .75), .3)}),
    "fra_le_cosce": (1.25, (900, 900), {"davanti": (0, 4, (0, -.05, .44), .13), "sopra": (0, 40, (0, -.05, .44), .13)}),
    "orli_raccolte": ("raccolte", (900, 900), {"collo_alto": (10, 50, (0, -.12, .78), .28), "gambe": (-20, 5, (0, -.12, .44), .32), "ascella": (-70, 0, (-.12, -.08, .66), .28), "retro": (150, 10, (0, 0, .60), .55)}),
    "controluce": ("riposo", (900, 900), {"spalla": (40, 5, (.13, -.02, .68), .22)}),
    "pant": ("riposo", (900, 900), {"davanti": (-16, 4, (0, -.05, .37), .25), "dietro": (165, 6, (0, .05, .37), .25)}),
}
CONSEGNE = ("foglio", "seduto", "spinta", "raccolte", "dettaglio_felpa", "dettaglio_scarpa", "ciclo")
FASI = [k / 4 for k in range(9)]


def scena(nome, opz, finale):
    """Un'inquadratura del film (parco.CAMERE) con il personaggio completo, nella posa di lookdev_camere."""
    import bpy
    import altalena
    import bl
    import corpo
    import espressioni
    import lookdev_camere
    import lookdev_parco
    import parco
    import pelle
    import ricci
    import vestiti
    c = parco.CAMERE[nome]
    w = int(opz.get("w", 1920 if finale else 960))
    sc = bl.reset()
    bl.imposta_render(sc, int(opz.get("spp", 192 if finale else 48)), w, round(w * 804 / 1920), blur=False)
    parco.costruisci(c["luce"], camera=(c["pos"], c["mira"], c["focale"]), **c["licenze"])
    alt = altalena.costruisci()
    ob = corpo.costruisci()
    te = ob["testa"]
    vestiti.costruisci(ob)
    espressioni.prepara(te)
    chioma = list(ricci.costruisci(ricci.Ricci(te["testa_dati"])).values())
    for x in [*te.values(), *chioma]:
        if isinstance(x, bpy.types.Object) and x.parent is None:
            x.parent = ob["Testa"]
    pelle.testa(te)
    pelle.corpo(ob)
    espressioni.espressione(te, c.get("espressione", "sorriso"))
    if c["luce"] == "oro":
        lookdev_parco.ritocco_oro(sc, alt)
    fuoco = c["fuoco"] if isinstance(c["fuoco"], (tuple, list)) else [c["fuoco"]] * 3
    cam = bl.camera(sc, c["pos"], c["mira"], c["focale"], c["fstop"], fuoco[2])
    cam.data.clip_start, cam.data.clip_end = .05, 5000
    if "zoom" in opz:                                      # controllo da vicino: stessa camera, centrata sul punto x,y dell'inquadratura
        z, x, y = map(float, opz["zoom"].split(","))
        cam.data.shift_x, cam.data.shift_y = (x - .5) * z, (.5 - y) * z * 804 / 1920
        cam.data.lens *= z
        cam.data.dof.use_dof = False
    pezzi = [o for o in ob.values() if isinstance(o, bpy.types.Object) and o.type in ("MESH", "CURVES")]
    for f in map(float, opz.get("fase", "2").split(",")):
        lookdev_camere.metti(ob, alt, f, c)
        vestiti.segui(ob, f, ampiezza=c["gesto"][f > 1], asimmetria=.4)
        cam.data.dof.focus_distance = float(np.interp(f, (0, 1, 2), fuoco))
        pelle.luce_occhi(te, cam)
        pelle.riempi_viso(te, cam, c["luce"], [*chioma, *pezzi])
        bl.render(sc, nome + opz.get("suff", "") + ("" if f == 2 else f"_fase{f:g}"), "render/vestiti" if finale else "render/vestiti/viste")


def collo(ob, alt):
    """Triangoli di testa e corpo che tagliano la felpa nelle inquadrature del film: li' la testa ruota piu' che nelle pose del corpo."""
    import bpy
    import corpo
    import lookdev_camere
    import parco
    import vestiti
    from mathutils.bvhtree import BVHTree
    albero = lambda o: BVHTree.FromPolygons(*(a.tolist() for a in corpo._valutata(o)))
    for x in ob["testa"].values():
        if isinstance(x, bpy.types.Object) and x.parent is None:
            x.parent = ob["Testa"]
    for nome, c in parco.CAMERE.items():
        if "gesto" in c:
            for f in np.linspace(0, 2, 17).tolist():
                lookdev_camere.metti(ob, alt, f, c)
                vestiti.segui(ob, f, ampiezza=c["gesto"][f > 1], asimmetria=.4)
                felpa = albero(ob["felpa"])
                print("COLLO", nome, f, {n: len(albero(o).overlap(felpa)) for n, o in (("testa", ob["testa"]["testa"]), ("corpo", ob["corpo"]))})


def main(arg):
    import bpy
    from mathutils import Vector
    import altalena
    import corpo
    import vestiti
    from bl import camera, imposta_render, mondo, render, reset

    opz = dict(a.split("=") for a in arg if "=" in a)
    finale, misure = "finale" in arg, "misure" in arg
    for a in arg:
        if a.startswith("scena_"):
            return scena(a, opz, finale)
    scala = float(opz.get("scala", 1 if finale else .5))
    t0 = time.time()
    sc = reset()
    imposta_render(sc, int(opz.get("spp", 160 if finale else 40)), blur=False)
    sc.view_settings.exposure = 0.35
    mondo(sc, "#cfc8c2", 0.45)
    alt = altalena.costruisci()
    ob = corpo.costruisci()
    vestiti.costruisci(ob, peluria=not misure and "liscia" not in arg)
    if misure:
        vestiti.verifica(ob, alt)
        return collo(ob, alt)
    te, chioma = ob["testa"], []
    if "argilla" not in arg:
        import espressioni
        import pelle
        espressioni.prepara(te)
        pelle.testa(te, capelli="calvo" not in arg)
        pelle.corpo(ob)
        espressioni.espressione(te, "neutro")
        if "calvo" not in arg:
            import ricci
            chioma = list(ricci.costruisci(ricci.Ricci(te["testa_dati"])).values())
    for x in [*te.values(), *chioma]:
        if isinstance(x, bpy.types.Object) and x.parent is None:
            x.parent = ob["Testa"]
    print(f"COSTRUZIONE {time.time() - t0:.0f}s", flush=True)
    punta = lookdev_corpo.studio(sc)
    pezzi_alt = [o for v in alt.values() for o in (v if isinstance(v, list) else [v])]

    def inquadra(posa, modo, az, el, mira, alto, w, h):
        vestiti.applica_posa(ob, posa, alt if posa != "riposo" else None, **modo)
        for x in pezzi_alt:
            x.hide_render = posa == "riposo" or x not in alt["mobili"]
        sc.render.resolution_x, sc.render.resolution_y = round(w * scala), round(h * scala)
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam = camera(sc, Vector(mira) + d * alto * 85 / 36 * max(w, h) / h, mira, 85)
        cam.data.clip_start = .01
        punta(mira, a, max(alto * 1.9, .55) if alto > .5 else alto * 2.4)
        if "argilla" not in arg:
            pelle.luce_occhi(te, cam)
        return cam

    if "tempi" in arg:
        def cronometra(nome):
            for _ in range(2):                          # il primo render prepara i kernel, conta il secondo
                t = time.time()
                bpy.ops.render.render()
            print(f"TEMPO {nome}: {time.time() - t:.1f}s", flush=True)
        scala = 1
        sc.cycles.samples = int(opz.get("spp", 64))
        for posa, modo, vista in (("seduto", dict(asimmetria=.6), (-35, 6, (0, -.03, .72), .72)), ("riposo", {}, (-14, 14, (.01, -.03, .735), .16))):
            inquadra(posa, modo, *vista, 1920, 804)
            cronometra(f"{posa} vestito")
            t = time.time()
            vestiti.applica_posa(ob, posa, alt if posa != "riposo" else None, **modo)
            print(f"POSA {time.time() - t:.2f}s", flush=True)
            for k in vestiti.CAPI:
                ob[k].hide_render = True
            if "felpa_peluria" in ob:
                ob["felpa_peluria"].hide_render = True
            cronometra(f"{posa} senza vestiti")
            for k in (*vestiti.CAPI, "felpa_peluria"):
                if k in ob:
                    ob[k].hide_render = False
        return
    chiesti = [a for a in arg if a in GRUPPI or a == "ciclo"] or (CONSEGNE if finale else ["foglio"])
    for g in chiesti:
        if g == "ciclo":
            for f in FASI:
                inquadra(f, dict(asimmetria=.6), -90, 2, (0, .05, .70), 1.42, 620, 740)
                render(sc, f"ciclo_{f:.2f}" + opz.get("suff", ""), "render/vestiti/viste")
            continue
        posa, (w, h), viste = GRUPPI[g]
        for n, v in viste.items():
            if "vista" in opz and n not in opz["vista"].split(","):
                continue
            inquadra(posa, {} if posa == "riposo" else dict(asimmetria=float(opz.get("asimmetria", .6)), verso=float(opz.get("verso", 0))), *v, w, h)
            render(sc, f"{g}_{n}" + opz.get("suff", ""), "render/vestiti/viste")


# --- tavole e sagome, fuori da Blender -------------------------------------------------------------
def maschere_concept():
    """Dal foglio delle viste: 1 = felpa, 2 = pantaloncini, 3 = pelle, con i bordi presi da dove la figura si stacca dal fondo.
    Restituisce anche i pixel per unita' di CONCEPT e i centimetri per pixel."""
    import cv2
    from PIL import Image
    from scipy import ndimage
    A = np.asarray(Image.open(f"{ROOT}/concept/leonardo-B-viste.png").convert("RGB"))
    k = A.shape[1] / CONCEPT["largo"]
    cm = 81.5 / ((CONCEPT["terra"] - CONCEPT["mento"]) * k)
    L = cv2.cvtColor(A, cv2.COLOR_RGB2LAB).astype(int)
    l, a, b = L[..., 0], L[..., 1] - 128, L[..., 2] - 128
    y = (np.arange(A.shape[0]) / k)[:, None]

    def pulisci(m, apri=5, chiudi=9):
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((apri, apri)))
        return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((chiudi, chiudi))) > 0
    # fondo: polinomio sui pixel lisci e chiari lontani dalle figure
    yy, xx = np.mgrid[:A.shape[0], :A.shape[1]]
    u, v = xx / A.shape[1], yy / A.shape[0]
    X = np.stack([u ** i * v ** j for i in range(5) for j in range(6)], -1)
    G = cv2.GaussianBlur(A, (0, 0), 1.2).astype(float)
    piatto = np.abs(cv2.Laplacian(cv2.GaussianBlur(A, (0, 0), 3).astype(float), cv2.CV_64F)).sum(2) < .4
    felpa, sabbia = (a < 1) & (b > 1), (b > 17) & (a < 15) & (l > 70) & ~((a < 1) & (b > 1))
    piatto &= (l > 120) & (a < 8) & (b < 17)
    piatto &= ~(cv2.dilate(((a > 9) | (l < 110) | felpa & (b > 6)).astype(np.uint8), np.ones((9, 9))).astype(bool) & (y > 60) & (y < 787))
    s = np.flatnonzero(piatto.ravel())[::97]
    c = np.linalg.lstsq(X.reshape(-1, 30)[s], G.reshape(-1, 3)[s], rcond=None)[0]
    figura = pulisci(np.abs(G - X @ c).max(2) > 16, 3, 5)
    pelle = (a >= 11) & (b > 17) & (l > 60) & ~sabbia
    felpa &= (y > 285) & (y < 518)
    sabbia &= (y > 507) & (y < 612)
    cl = np.where(pulisci(felpa & figura), 1, np.where(pulisci(sabbia & figura), 2, np.where(pulisci(pelle & figura), 3, 0)))
    i = ndimage.distance_transform_edt(cl == 0, return_distances=False, return_indices=True)
    cl = np.where(figura, cl[i[0], i[1]], 0)
    cl[(cl == 1) & ((y < 285) | (y > 518)) | (cl == 2) & ((y < 507) | (y > 614))] = 0
    return cl, k, cm


def maschere_modello(cm, az, el, mezzo=26.0, su=(26.0, 82.0)):
    """La stessa etichettatura per il modello a riposo, con la prospettiva del foglio. Riquadro: x fra -mezzo e mezzo, quota fra `su`."""
    import cv2
    import corpo
    import vestiti
    d, p = vestiti.pronti(), corpo.pelle_pronta()
    V, F, _ = corpo._due_lati(p["V"], p["m"]["F"], p["m"]["mezzeria"])
    a, e = np.radians(az), np.radians(el)
    n = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    r = np.array([np.cos(a), np.sin(a), 0])
    s = np.cross(n, r)
    centro, D = np.array(FIGURA) * 100, ALTO * 100 * 85 / 36
    w, h = round(2 * mezzo / cm), round((su[1] - su[0]) / cm)
    T, Z, C = [], [], []
    for (P, G), c in (((V, F), 3), ((d["pantaloncini"]["V"], d["pantaloncini"]["F"]), 2), ((d["felpa"]["V"], d["felpa"]["F"]), 1)):
        q = P - centro
        z = q @ n
        f = D / (D - z)
        x, y = q @ r * f, q @ s * f + centro[2]
        pix = np.stack([(x + mezzo) / cm, (su[1] - y) / cm], -1)
        T.append(pix[G]), Z.append(z[G].mean(1)), C.append(np.full(len(G), c))
    T, Z, C = np.concatenate(T), np.concatenate(Z), np.concatenate(C)
    im = np.zeros((h, w), np.uint8)
    for i in np.argsort(Z):
        cv2.fillConvexPoly(im, np.round(T[i] * 16).astype(np.int32), int(C[i]), cv2.LINE_8, 4)
    return im


def sagome(salva=None):
    """Larghezze riga per riga di felpa e pantaloncini, modello contro concept, nelle quattro viste; stampa scarto e sovrapposizione."""
    from PIL import Image
    cl, k, cm = maschere_concept()
    fasce = {1: (45.0, 78.5), 2: (30.5, 42.5)}
    fogli = []
    viste = [(n, v[0], v[1]) for n, v in GRUPPI["foglio"][2].items()]
    for vista, az, el in viste:
        M = maschere_modello(cm, az, el)
        h, w = M.shape
        x0, y0 = round(CONCEPT[vista] * k) - w // 2, round(CONCEPT["terra"] * k - 82.0 / cm)
        A = np.pad(cl, ((0, 0), (0, 400)))[y0:y0 + h, x0:x0 + w].copy()
        # nel foglio le mani dei vicini entrano nel riquadro: si tiene solo la figura al centro
        from scipy import ndimage
        g, _ = ndimage.label(A > 0)
        A[g != np.bincount(g[:, w // 2 - 20:w // 2 + 20].ravel())[1:].argmax() + 1] = 0
        riga = lambda z: round((82.0 - z) / cm)
        for c, (z0, z1) in fasce.items():
            mod, con = [], []
            # di profilo la mano copre i pantaloncini: li' conta il contorno di mano e stoffa insieme
            conta = (2, 3) if (vista, c) == ("profilo", 2) else (c,)
            EA, EM = np.isin(A, conta), np.isin(M, conta)
            for r in range(riga(z1), riga(z0)):
                a, b = np.flatnonzero(EA[r]), np.flatnonzero(EM[r])
                if len(a) and len(b):
                    con.append((a[0], a[-1])), mod.append((b[0], b[-1]))
            con, mod = np.array(con, float) * cm, np.array(mod, float) * cm
            lc, lm = np.ptp(con, axis=1), np.ptp(mod, axis=1)
            sc = (lm - lc) / lc.max()
            a, b = EA[riga(z1):riga(z0)], EM[riga(z1):riga(z0)]
            print(f"SAGOMA {vista:10s}{az:4d} {'felpa' if c == 1 else 'pantaloncini':13s} larghezza {100 * (lm.mean() / lc.mean() - 1):+5.1f}%  scarto medio {100 * np.abs(sc).mean():4.1f}%  "
                  f"95% delle righe entro {100 * np.quantile(np.abs(sc), .95):4.1f}%  sovrapposizione {100 * (a & b).sum() / (a | b).sum():.0f}%  bordo sx {np.mean(mod[:, 0] - con[:, 0]):+.1f} dx {np.mean(mod[:, 1] - con[:, 1]):+.1f} cm")
        col = np.zeros((h, w, 3), np.uint8)
        for c in (1, 2):
            col[..., 0] = np.maximum(col[..., 0], (A == c) * 220)
            col[..., 1] = np.maximum(col[..., 1], (M == c) * 200)
            col[..., 2] = np.maximum(col[..., 2], ((A == c) | (M == c)) * (60 * c))
        fogli.append(col)
    if salva:
        Image.fromarray(np.concatenate(fogli, 1)).save(salva)


def tavole():
    from PIL import Image
    ap = lambda n: Image.open(f"{CARTELLA}/viste/{n}.png").convert("RGB")
    ce = lambda n: os.path.exists(f"{CARTELLA}/viste/{n}.png")
    lookdev_corpo.CARTELLA = CARTELLA
    if ce("foglio_retro"):
        lookdev_corpo.incolla([f"foglio_{v}" for v in GRUPPI["foglio"][2]], "foglio.jpg", 4)
        lookdev_corpo.confronto()
    for g in ("seduto", "spinta", "raccolte", "dettaglio_felpa", "dettaglio_scarpa"):
        nomi = [f"{g}_{v}" for v in GRUPPI[g][2]]
        if all(map(ce, nomi)):
            lookdev_corpo.incolla(nomi, g + ".png", 2)
    if ce("ciclo_2.00"):
        from PIL import ImageDraw, ImageFont
        ims = [ap(f"ciclo_{f:.2f}") for f in FASI]
        w, h = ims[0].size
        im = Image.new("RGB", (w * 5, h * 2), "#9d948b")
        for i, (f, x) in enumerate(zip(FASI, ims)):
            im.paste(x, (i % 5 * w, i // 5 * h))
            ImageDraw.Draw(im).text((i % 5 * w + 14, i // 5 * h + 8), f"fase {f:g}", "#3a2c24", ImageFont.truetype("segoeui.ttf", 26))
        im.save(f"{CARTELLA}/ciclo.jpg", quality=93)


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    else:
        tavole()
        sagome()
