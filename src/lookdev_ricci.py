"""Ricci di Leonardo: viste, controlli geometrici e fogli.

.venv/Scripts/python.exe src/leonardo.py                    prima, se la testa e' cambiata: la ricalcola senza tenere la GPU
.venv/Scripts/python.exe src/lookdev_ricci.py controlli     geometria e misure contro il concept, senza GPU
bash src/gpu.sh src/lookdev_ricci.py [viste] [w=700 spp=32 suff=_x livello=0.3 espr=curiosita]     bozze
bash src/gpu.sh src/lookdev_ricci.py finale                 tutte le immagini di consegna
.venv/Scripts/python.exe src/lookdev_ricci.py fogli         compone foglio, movimento e confronto
"""
import math
import os
import sys
import time

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
ROOT = os.path.dirname(QUI)
CARTELLA = "render/ricci"
# nome: azimut, elevazione, zoom, punto mirato (cm dal centro fra gli occhi), luce, spinta sugli assi
CENTRO = (0, 0, 3.6)
VISTE = {
    "fronte": (0, 2, 1, CENTRO, "studio", None), "trequarti": (38, 3, 1, CENTRO, "studio", None),
    "trequarti_dx": (-38, 3, 1, CENTRO, "studio", None),
    "profilo": (90, 0, 1, CENTRO, "studio", None), "retro": (180, 4, 1, CENTRO, "studio", None),
    "alto": (-20, 50, 1, CENTRO, "studio", None),
    "controluce": (24, 2, 1, CENTRO, "controluce", None),
    "dettaglio": (-8, 0, 2.7, (-1.8, -9, 7.2), "studio", None),
    "d_riga": (14, 6, 2.4, (5.0, -6, 9.0), "studio", None),
    "d_orecchio": (62, 0, 2.7, (9.5, 0, 1.0), "studio", None), "d_nuca": (150, -6, 2.4, (3, 6, -6), "studio", None),
    # inquadratura da film a 1920 x 804, per misurare tempo e VRAM
    "misura": (28, 2, 1.45, (0, 0, 4.5), "studio", None),
}
# movimento: la stessa corsa da tre quarti e di fronte, a passi di 0,2 (0,6 e' circa il doppio di cio' che da' l'altalena a 40 gradi)
SPINTE = (-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6)
for _i, _s in enumerate(SPINTE):
    VISTE[f"mov_{_i}"] = (60, 3, 1, CENTRO, "studio", (0, _s, 0) if _s else None)
    VISTE[f"movf_{_i}"] = (0, 3, 1, CENTRO, "studio", (0, _s, 0) if _s else None)
GRANDI = ("fronte", "trequarti", "controluce", "dettaglio")
FOGLIO = ("fronte", "trequarti", "profilo", "retro")
MOVIMENTO = tuple(f"{m}_{i}" for m in ("mov", "movf") for i in range(len(SPINTE)))
CONSEGNA = (*FOGLIO, "controluce", "dettaglio", *MOVIMENTO)
DISTANZA, FOCALE = 0.95, 85


def importa_testa(opz):
    """leonardo.py del progetto, oppure una copia in `testa=<cartella>` per lavorare mentre qualcun altro lo modifica."""
    if "testa" in opz:
        sys.path.insert(0, opz["testa"])
    import leonardo
    return leonardo


# --- scena ----------------------------------------------------------------------------------------
def pelle(testa_ob, dati):
    """Pelle provvisoria: un colore, subsurface, cuoio piu' scuro sotto i capelli."""
    import bpy
    import numpy as np
    import ricci
    from bl import rgb
    from geo import gradino
    a = testa_ob.data.attributes.new("cuoio", "FLOAT", "POINT")
    orecchie = np.concatenate([I[2:].ravel() for (n, _), (I, _) in dati.toppe.items() if n == "orecchio"])
    m = gradino(ricci.attaccatura(dati.V), -0.1, 1.3)
    m[orecchie] = 0
    m[dati.V[:, 2] < -9.0] = 0
    a.data.foreach_set("value", m.astype(np.float32))
    mat = testa_ob.data.materials[0]
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    at, mix = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMix")
    at.attribute_name = "cuoio"
    mix.data_type = "RGBA"
    c = [s for s in mix.inputs if s.type == "RGBA"]
    c[0].default_value, c[1].default_value = rgb("#e3ab8c"), rgb("#2a1a14")
    nt.links.new(at.outputs["Fac"], mix.inputs[0])
    nt.links.new(next(s for s in mix.outputs if s.type == "RGBA"), b.inputs["Base Color"])
    # niente subsurface sotto i capelli: la luce rossa filtrerebbe lungo tutta l'attaccatura
    k = nt.nodes.new("ShaderNodeMapRange")
    k.inputs["To Min"].default_value, k.inputs["To Max"].default_value = 0.5, 0.0
    k.inputs["From Max"].default_value = 0.1
    nt.links.new(at.outputs["Fac"], k.inputs["Value"])
    nt.links.new(k.outputs["Result"], b.inputs["Subsurface Weight"])


def scena(sc, giro, tipo):
    import bpy
    from bl import luce
    for l in [o for o in giro.children if o.type == "LIGHT"]:
        bpy.data.objects.remove(l)
    schema = {
        # le stesse direzioni di lookdev_testa, con il controluce piu' forte: i capelli scuri vivono di quello
        "studio": [((-0.55, -0.92, 0.55), 12.5, "#fff1e2", 0.36), ((0.95, -0.7, 0.1), 3.2, "#eef1ff", 0.9),
                   ((-0.95, 0.65, 0.35), 17, "#ffc98f", 0.35), ((0.75, 0.85, 0.65), 11, "#ffe9d2", 0.4)],
        "controluce": [((-0.5, 1.0, 0.45), 40, "#ffc27a", 0.22), ((0.7, 1.0, 0.7), 16, "#ffd9a0", 0.3),
                       ((-0.55, -0.92, 0.4), 3.2, "#dfeaff", 0.9)],
    }[tipo]
    for pos, e, col, m in schema:
        l = luce(sc, "AREA", pos, (0, 0, 0), e, col, m)
        l.parent = giro
        l.data.shape = "DISK"
        l.visible_glossy = tipo == "controluce" or pos == schema[0][0]


def punti_camera(vista):
    import numpy as np
    az, el, zoom, mira = vista[:4]
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]), np.array(mira, float), zoom


def main(arg):
    import bpy
    import numpy as np
    from bl import camera, imposta_render, mondo, principled, render, reset
    import geo  # noqa: F401  (prima di leonardo, cosi' ricci e testa condividono lo stesso modulo)
    opz = dict(a.split("=", 1) for a in arg if "=" in a)
    leonardo = importa_testa(opz)
    import ricci

    finale = "finale" in arg
    viste = [a for a in arg if a in VISTE] or [v for v in VISTE if v in FOGLIO or finale and v in CONSEGNA]
    w = int(opz.get("w", 1000 if finale else 640))
    spp = int(opz.get("spp", 192 if finale else 32))
    sc = reset()
    imposta_render(sc, spp, w, w, blur=False)
    if "grezzo" in arg:           # senza denoiser, che altrimenti fissa lui il picco di VRAM
        sc.cycles.use_denoising = False
    if "rimbalzi" in opz:
        sc.cycles.max_bounces = sc.cycles.glossy_bounces = sc.cycles.transmission_bounces = int(opz["rimbalzi"])
    sc.view_settings.exposure = 0.35
    mondo(sc, "#cfc8c2", 0.45)

    mat = leonardo.materiali_argilla()
    mat["pelle"] = principled("PelleProvvisoria", "#e3ab8c", Roughness=0.5, Subsurface_Weight=0.5, Subsurface_Scale=0.002)
    mat["pelle"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.3)
    ob = leonardo.costruisci(mat)
    leonardo.posa(ob)
    if "espr" in opz:             # per vedere se la frangia copre le sopracciglia che si alzano
        import espressioni
        espressioni.prepara(ob)
        espressioni.espressione(ob, opz["espr"])
    pelle(ob["testa"], ob["testa_dati"])
    if "calvo" not in arg:
        t = time.time()
        r = ricci.Ricci(ob["testa_dati"], float(opz.get("livello", 1)))
        t1 = time.time()
        capelli = ricci.costruisci(r)
        print(f"RICCI preparazione {t1 - t:.1f}s, oggetti {time.time() - t1:.1f}s; ciocche {len(r.assi)}, capelli {len(r.X)} + {len(r.corti)} corti, "
              f"punti {r.i0.size + r.corti[..., 0].size}", flush=True)

    giro = bpy.data.objects.new("Giro", None)
    sc.collection.objects.link(giro)
    giro.location = (0, 0, leonardo.QUOTA_OCCHI + 0.012)
    me = bpy.data.meshes.new("Fondo")
    me.from_pydata([(-6, 2.2, -4), (6, 2.2, -4), (6, 2.2, 4), (-6, 2.2, 4)], [], [(0, 1, 2, 3)])
    fondo = bpy.data.objects.new("Fondo", me)
    sc.collection.objects.link(fondo)
    fondo.parent = giro
    fm = principled("Fondo", "#d8cfc8", Roughness=1.0)
    me.materials.append(fm)

    accesa, mossa = None, None
    for nome in viste:
        v = VISTE[nome]
        d, mira, zoom = punti_camera(v)
        m = mira * 0.01 + [0, 0, leonardo.QUOTA_OCCHI]
        cam = camera(sc, m + d * DISTANZA, m, FOCALE * zoom)
        cam.data.clip_start = 0.01
        giro.rotation_euler = (0, 0, math.radians(v[0]))
        if v[4] != accesa:
            scena(sc, giro, v[4])
            accesa = v[4]
            fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
                (0.62, 0.55, 0.50, 1) if accesa == "studio" else (0.10, 0.11, 0.10, 1))
        if v[5] != mossa and "calvo" not in arg:
            t = time.time()
            ricci.aggiorna(capelli, r, r.assi if v[5] is None else ricci.inclina(r, v[5]))
            print(f"AGGIORNA {time.time() - t:.2f}s", flush=True)
            mossa = v[5]
        l = 1400 if finale and "w" not in opz and nome in GRANDI else w
        sc.render.resolution_x, sc.render.resolution_y = (1920, 804) if nome == "misura" else (l, l)
        cam.data.sensor_fit = "VERTICAL"
        cam.data.sensor_height = 36
        render(sc, ("" if finale else "bozza_") + nome + opz.get("suff", ""), CARTELLA)


# --- fuori da Blender: controlli e fogli ------------------------------------------------------------
PX = 20          # pixel per centimetro delle sagome


def sagoma_concept(vista):
    """Maschera dei capelli del concept a PX pixel per cm: x dalla mezzeria (o verso la nuca), quota dagli occhi."""
    import cv2
    import numpy as np
    from PIL import Image
    x0, x1 = dict(fronte=(270, 740), profilo=(1470, 1920))[vista]
    a = np.asarray(Image.open(f"{ROOT}/concept/leonardo-B-viste.png").convert("RGB"), float)[60:535, x0:x1]
    m = ((a @ [.3, .59, .11] < 118) & (a[..., 0] >= a[..., 1])).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
    return (lab == 1 + st[1:, 4].argmax()), x0, 60


def raster(P, asse, spessore=1):
    """Capelli proiettati in vista di fronte (asse x) o di profilo (asse y), 40 x 40 cm."""
    import cv2
    import numpy as np
    im = np.zeros((40 * PX, 40 * PX), np.uint8)
    q = np.stack([P[..., asse] + 20, 22 - P[..., 2]], -1) * PX
    cv2.polylines(im, list(np.round(q).astype(np.int32)), False, 255, spessore)
    return im > 0


def misura_sagoma(m, viso):
    """Larghezza e quote della massa in larghezze di viso; i capelli singoli non contano."""
    import cv2
    import numpy as np
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    c, r = np.flatnonzero(m.any(0)), np.flatnonzero(m.any(1))
    return m, (c[0], c[-1] + 1), (r[0], r[-1] + 1)


def fori(r, t, P, mappa=None):
    """Sfondo visibile attraverso i capelli, cm2 per vista: buchi chiusi della sagoma piu' larghi di un paio di millimetri."""
    import cv2
    import numpy as np
    k, out = 40, {}          # un pixel e' spesso quanto un capello
    for az in (0, 38, -38, 60, -60, 90, 130, 180):
        a = np.radians(az)
        ex, ez = np.array([np.cos(a), np.sin(a), 0]), np.array([0, 0, 1.0])
        px = lambda Q: np.round(np.stack([Q @ ex + 20, 22 - Q @ ez], -1) * k).astype(np.int32)
        im = np.zeros((40 * k, 40 * k), np.uint8)
        cv2.polylines(im, list(px(P)), False, 255, 1)
        cv2.polylines(im, list(px(r.corti)), False, 255, 1)
        im = np.where(cv2.blur(im, (9, 9)) > 140, 255, 0).astype(np.uint8)      # i capelli singoli non chiudono un buco
        for f in px(t.V)[t.F]:
            cv2.fillConvexPoly(im, f, 255)
        for e in t.E.values():
            cv2.circle(im, tuple(int(v) for v in px(np.array(e))), int(t.p["raggio"] * k), 255, -1)
        if mappa:
            cv2.imwrite(f"{mappa}_{az}.png", 255 - im)
        n, lab, st, _ = cv2.connectedComponentsWithStats((im == 0).astype(np.uint8), connectivity=4)
        bordo = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        out[az] = sum(st[i, 4] for i in range(1, n) if i not in bordo and st[i, 4] > 60) / k ** 2
    return out


def controlla_fori(opz, r, t):
    import ricci
    for s in SPINTE:
        f = fori(r, t, r.forma(ricci.inclina(r, (0, s, 0)) if s else None), None if s else opz.get("mappa"))
        print(f"fori, spinta {s:+.1f}: totale {sum(f.values()):.2f} cm2 ", " ".join(f"{a}:{v:.2f}" for a, v in f.items() if v), flush=True)


def orli(P):
    """Quote lette di fronte, in percentuale del viso (18,8 cm): orlo sulla fronte e sporgenza ai lati alla quota degli occhi."""
    import cv2
    import numpy as np
    im = raster(P[(P[..., 1] < 2).any(1)], 0, 1).astype(np.uint8)
    im = cv2.morphologyEx(cv2.morphologyEx(im, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    basso = lambda x: 22 - (np.flatnonzero(im[:int(21 * PX), int((20 + x) * PX)]).max(initial=0) + 1) / PX
    tutto = cv2.morphologyEx(raster(P, 0, 1).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    lati = []
    for z in (-0.5, 0, 0.5, 1.5):
        q = np.flatnonzero(tutto[int((22 - z) * PX)]) / PX - 20
        lati.append(f"z {z}: {100 * (-q.min() - 9.4) / 18.8:.0f}/{100 * (q.max() - 9.4) / 18.8:.0f}")
    print("orlo sopra gli occhi, % del viso (x in cm):", " ".join(f"{x}:{100 * basso(x) / 18.8:.0f}" for x in (-8, -6, -4, -2, -1, 0, 1, 2, 3, 4, 5, 5.6, 6, 7, 8)))
    print("sporgenza ai lati, % del viso, sua destra/sinistra:", "; ".join(lati))


def controlli(opz):
    import types
    import cv2
    import numpy as np
    from PIL import Image
    sys.modules["bl"] = types.ModuleType("bl")
    leonardo = importa_testa(opz)
    import ricci
    from geo import curva, gradiente, lancia
    t, _ = leonardo.testa_pronta()
    r = ricci.Ricci(t, float(opz.get("livello", 1)))
    viso = 2 * float(lancia(t.sdf, np.array([0, -3.0, 0]), np.array([[1.0, 0, 0]]), 1.0)[0])
    scala = 285 / viso        # pixel del concept per centimetro
    P0 = None
    for nome, spinta in (("riposo", None), ("avanti", (0, SPINTE[0], 0)), ("indietro", (0, SPINTE[-1], 0))):
        t0 = time.time()
        P = r.forma(None if spinta is None else ricci.inclina(r, spinta))
        dt = time.time() - t0
        P0 = P if P0 is None else P0
        A = np.vstack([P[:, 2:].reshape(-1, 3), r.corti[:, 1:].reshape(-1, 3)]).astype(float)
        m = np.flatnonzero(r.pelle(A)[0] < 0.4)          # solo i vicini vanno misurati con la sdf vera
        d = np.concatenate([np.divide(b, np.maximum(np.linalg.norm(g, axis=1), 0.3)) for g, b in (
            gradiente(t.sdf, q, valore=True) for q in np.array_split(A[m], 20))])
        print(f"[{nome}] punti dentro pelle/orecchie oltre 1 mm: {100 * (d < -0.1).sum() / len(A):.3f}%  (oltre 0: {100 * (d < 0).sum() / len(A):.3f}%), "
              f"ricalcolo {dt:.2f}s, spostamento punte medio {np.linalg.norm(P[:, -1] - P0[:, -1], axis=1).mean():.1f} cm, max {np.linalg.norm(P[:, -1] - P0[:, -1], axis=1).max():.1f}")
        tutti = np.vstack([P.reshape(-1, 3), r.corti.reshape(-1, 3)])
        for s, l in ((1, "sx"), (-1, "dx")):
            for c in (0.0, -1.0):
                th = np.linspace(0, 2 * np.pi, 120, endpoint=False)
                rima = t.E[s] + t.p["raggio"] * t._dir(t._rima(s, th, c), s)
                im = np.zeros((800, 800), np.uint8)
                cv2.fillPoly(im, [np.round((rima[:, [0, 2]] * [1, -1] + 10) * 40).astype(np.int32)], 255)
                q = np.round((tutti[:, [0, 2]] * [1, -1] + 10) * 40).astype(int)
                ok = ((q >= 0) & (q < 800)).all(1) & (tutti[:, 1] < -3)
                print(f"    occhio {l} {'spalancato' if c else 'a riposo'}: {int((im[q[ok, 1], q[ok, 0]] > 0).sum())} punti davanti", end="")
            quota = t.p["ciglio_sx" if s > 0 else "ciglio_dx"]
            arco = curva(leonardo.arco_ciglio(quota), 60) * [s, 1]
            im = np.zeros((40 * PX, 40 * PX), np.uint8)
            cv2.polylines(im, [np.round((arco * [1, -1] + [20, 22]) * PX).astype(np.int32)], False, 255, int(0.6 * PX))
            davanti = P[(P[..., 1] < -3).any(1) & (P[..., 2] < 6).any(1)]
            print(f"    sopracciglio coperto {100 * (raster(davanti, 0) & (im > 0)).sum() / (im > 0).sum():.0f}%")
    P = P0
    orli(P)
    controlla_fori(opz, r, t)
    print(f"sommita' (99,9 per cento dei punti) z {leonardo.QUOTA_OCCHI + np.percentile(P[..., 2], 99.9) / 100:.3f} m, punto piu' alto {leonardo.QUOTA_OCCHI + P[..., 2].max() / 100:.3f} m; viso {viso:.1f} cm")
    fogli = []
    for vista, asse in (("fronte", 0), ("profilo", 1)):
        c, x0, y0 = sagoma_concept(vista)
        # concept -> stessa griglia di `raster`: di fronte la mezzeria del viso, di profilo la nuca del collo non serve: si allinea il centro massa
        k = PX / scala
        c = cv2.resize(c.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) > 0
        m, (a0, a1), (b0, b1) = misura_sagoma(raster(P, asse, 2), viso)
        cc, (c0, c1), (d0, d1) = misura_sagoma(c, viso)
        mento = 22 * PX + 10 * PX
        print(f"{vista}: larghezza/viso modello {(a1 - a0) / PX / viso:.3f} concept {(c1 - c0) / PX / viso:.3f}; "
              f"cima sul mento modello {(mento - b0) / PX / viso:.3f} concept {((513 - y0) * k - d0) / PX / viso:.3f}; fondo {(mento - b1) / PX / viso:.3f} concept {((513 - y0) * k - d1) / PX / viso:.3f}")
        if asse:                 # nel concept il profilo guarda dall'altra parte
            cc = cc[:, ::-1]
            c0, c1 = c.shape[1] - c1, c.shape[1] - c0
        F = np.zeros((800, 800, 3), np.uint8)
        F[..., 0] = m * 255
        oy = int(round(mento - (513 - y0) * k))
        ox = int(round(20 * PX - (501.5 - x0) * k)) if asse == 0 else int(round((a0 + a1) / 2 - (c0 + c1) / 2))
        h = min(cc.shape[0], 800 - oy)
        F[oy:oy + h, ox:ox + cc.shape[1], 1] = cc[:h] * 255
        q = np.round(np.stack([t.V[:, asse] + 20, 22 - t.V[:, 2]], 1)[t.F] * PX).astype(np.int32)
        testa = np.zeros((800, 800), np.uint8)
        for f in q:
            cv2.fillConvexPoly(testa, f, 255)
        F[..., 2] = testa
        F[..., :2][testa > 0] = 255        # conta la sagoma: davanti al viso i ciuffi li giudica l'occhio
        fogli.append(F)
        inter = (F[..., 0] > 0) & (F[..., 1] > 0)
        print(f"    sovrapposizione delle sagome (IoU) {inter.sum() / ((F[..., 0] > 0) | (F[..., 1] > 0)).sum():.2f}")
        for z in (-8, -5, 0, 4, 8, 12, 15):
            y = int((22 - z) * PX)
            q = [np.flatnonzero(F[y, :, i]) for i in (0, 1)]
            print(f"    z {z:3d} cm: modello", *(f"{(v[0] / PX - 20):6.1f} {(v[-1] / PX - 20):6.1f}" if len(v) else "   -   " for v in q[:1]),
                  " concept", *(f"{(v[0] / PX - 20):6.1f} {(v[-1] / PX - 20):6.1f}" if len(v) else "   -   " for v in q[1:]))
    Image.fromarray(np.hstack(fogli)).save(opz.get("sagoma", f"{ROOT}/{CARTELLA}/sagoma.png"))


def affianca(nomi, colonne, lato, out):
    from PIL import Image
    im = Image.new("RGB", (lato * colonne, lato * -(-len(nomi) // colonne)))
    for i, n in enumerate(nomi):
        q = Image.open(f"{ROOT}/{CARTELLA}/{n}.png").convert("RGB").resize((lato, lato), Image.LANCZOS)
        im.paste(q, (i % colonne * lato, i // colonne * lato))
    im.save(f"{ROOT}/{CARTELLA}/{out}.jpg", quality=93)


def confronto(opz, suff=""):
    """Concept sopra, modello sotto: stessa larghezza del viso, mento alla stessa quota."""
    import numpy as np
    from PIL import Image, ImageOps
    l, px = 720, 720 / 34.0                    # lato del riquadro, pixel per cm
    im = Image.new("RGB", (l * 3, l * 2))
    concept = Image.open(f"{ROOT}/concept/leonardo-B-viste.png").convert("RGB")

    def riquadro(q, x, y, scala, dove, x0):
        """Punto (x, y) della sorgente in x0 e a quota del mento; fuori dall'immagine si prolunga il fondo."""
        a = np.pad(np.asarray(q), ((400, 400), (400, 400), (0, 0)), "edge")
        i, j = x + 400 - x0 / scala, y + 400 - 0.86 * l / scala
        q = Image.fromarray(a).crop((round(i), round(j), round(i + l / scala), round(j + l / scala)))
        im.paste(q.resize((l, l), Image.LANCZOS), dove)
    # ascisse (cm, asse orizzontale della vista) dei punti da far coincidere: mezzeria, iride vicina, radice del naso
    a = math.radians(38)
    iride = 4.05 * math.cos(a) - 8.1 * math.sin(a)
    for c, (n, xc, xm, x0) in enumerate((("fronte", 501.5, 0, 0.5), ("trequarti", 1170, iride, 0.42), ("profilo", 1861, -9.36, 0.22))):
        q = concept
        if c:
            q, xc = ImageOps.mirror(concept), concept.width - xc
        riquadro(q, xc, 513, px / (285 / 18.8), (c * l, 0), x0 * l)
        q = Image.open(opz.get(n, f"{ROOT}/{CARTELLA}/{suff}{n}.png")).convert("RGB")
        k = q.height * FOCALE / 36 / (100 * DISTANZA)      # pixel per cm al centro della scena
        riquadro(q, q.width / 2 + xm * k, q.height / 2 + (10 + CENTRO[2]) * k, px / k, (c * l, l), x0 * l)
    im.save(opz.get("confronto", f"{ROOT}/{CARTELLA}/confronto.jpg"), quality=93)


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    elif "controlli" in sys.argv:
        controlli(dict(a.split("=", 1) for a in sys.argv if "=" in a))
    elif "fogli" in sys.argv:
        affianca(FOGLIO, 2, 1000, "foglio")
        affianca(MOVIMENTO, len(SPINTE), 500, "movimento")
        confronto({})
    elif "confronto" in sys.argv:
        confronto(dict(a.split("=", 1) for a in sys.argv if "=" in a))
