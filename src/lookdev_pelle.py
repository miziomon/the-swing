"""Materiali di pelle e occhi: viste, luci del film, misure e tavole.

.venv/Scripts/python.exe src/leonardo.py (e espressioni.py, corpo.py)      prima, se sono cambiati: ricalcolano senza tenere la GPU
bash src/gpu.sh src/lookdev_pelle.py [viste] [w=600 spp=32 suff=_x]        bozze (nomi in VISTE)
    altre opzioni: argilla (materiali di prima), ricci, scala=1.0, esp=sorriso (posa su tutte le viste), da=<cartella> (moduli della
    testa e del corpo presi da una copia, mentre altri li modificano), grezzo (senza denoiser)
bash src/gpu.sh src/lookdev_pelle.py finale                                consegne senza capelli: fronte, tre quarti, macro dell'occhio, mani
bash src/gpu.sh src/lookdev_pelle.py finale ricci                          consegne con i ricci: luci del film, espressioni, confronto
bash src/gpu.sh src/lookdev_pelle.py cliente                               le sette espressioni con pelle e ricci, di fronte e a tre quarti
bash src/gpu.sh src/lookdev_pelle.py tempi [ricci]                         secondi a 1920x804 con e senza questi materiali
.venv/Scripts/python.exe src/lookdev_pelle.py                              compone foglio, mani e confronto
"""
import math
import os
import sys
import time

QUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(QUI)
CARTELLA = f"{ROOT}/render/pelle"
# nome: azimut, elevazione, zoom, punto mirato (cm della testa dal centro fra gli occhi), luce, espressione, chiusura delle palpebre
C0 = (0, 0, 1.2)
VISTE = {
    "fronte": (0, 2, 1, C0, "studio", "neutro", None), "trequarti": (38, 3, 1, C0, "studio", "neutro", None),
    "profilo": (90, 0, 1, C0, "studio", "neutro", None),
    "occhio": (8, 1, 4.4, (4.5, -8, -.3), "studio", "neutro", None), "occhi": (0, 2, 2.0, (0, -8, -.3), "studio", "neutro", None),
    "controluce": (24, 2, 1, C0, "oro", "neutro", None), "ombra": (-22, 2, 1, C0, "ombra", "neutro", None),
    "con_ricci": (0, 2, .86, (0, 0, 3.6), "studio", "neutro", None),
    "e_neutro": (0, 2, 1.12, (0, 0, .6), "studio", "neutro", None), "e_delusione": (0, 2, 1.12, (0, 0, .6), "studio", "delusione", None),
    "e_sorriso": (0, 2, 1.12, (0, 0, .6), "studio", "sorriso", None), "e_gioia": (0, 2, 1.12, (0, 0, .6), "studio", "gioia", None),
    "e_bocca": (14, 0, 3.0, (0, -9, -5.4), "studio", "gioia", None), "e_chiusi": (0, 2, 1.12, (0, 0, .6), "studio", "neutro", 1.0),
    # ritagli per lavorare
    "d_guancia": (22, 0, 2.6, (5.5, -8, -3.4), "studio", "neutro", None), "d_bocca": (14, 0, 3.2, (0, -9, -5), "studio", "neutro", None),
    "d_sorriso": (14, 0, 3.0, (0, -9, -5.4), "studio", "sorriso", None), "d_occhio_34": (38, 3, 4, (4.3, -8, 0), "studio", "neutro", None),
    "d_chiuso": (14, 2, 4, (4.3, -8, -.6), "studio", "neutro", 1.0), "d_meta": (14, 2, 4, (4.3, -8, -.3), "studio", "neutro", .5),
    "d_riflesso": (0, 2, 16, (3.75, -8, .55), "studio", "neutro", None),
    "d_ciglio": (10, 2, 4, (4.4, -8, 3.4), "studio", "neutro", None), "d_orecchio": (50, 0, 3, (11, 2.5, -2.7), "studio", "neutro", None),
    "d_orecchio_oro": (24, 2, 3, (11, 2.5, -2.7), "oro", "neutro", None),
}
MANI = {"dorso": ("riposo", (69, 12), .175), "presa": ("seduto", (62, 8), .165)}
CONSEGNA = ("fronte", "trequarti", "occhio")
CLIENTE = {"neutro": "neutro", "curiosita": "curiosità", "sforzo": "sforzo", "delusione": "delusione", "concentrazione": "concentrazione", "sorriso": "sorriso", "gioia": "gioia"}
for n in CLIENTE:
    VISTE["f_" + n] = (0, 2, 1.0, (0, 0, 2.2), "studio", n, None)
    VISTE["t_" + n] = (34, 2, 1.0, (0, 0, 2.2), "studio", n, None)
VISTE["d_angolo"] = (28, 0, 4.2, (3.4, -9, -4.9), "studio", "gioia", None)
FOGLIO = ("e_neutro", "e_delusione", "e_sorriso", "e_gioia", "e_bocca", "e_chiusi")
DISTANZA = 0.84


def studio(sc, giro, s):
    """La luce di lookdev_testa.py, ingrandita quanto la testa: le aree con s al quadrato di energia illuminano uguale."""
    from bl import luce
    for i, (pos, e, col, m) in enumerate((((-0.55, -0.92, 0.55), 12.5, "#fff1e2", 0.36), ((0.95, -0.7, 0.1), 2.4, "#eef1ff", 0.9),
                                          ((0.55, 0.85, 0.65), 13, "#ffe9d2", 0.4), ((-0.7, 0.9, 0.3), 6, "#ffffff", 0.5))):
        l = luce(sc, "AREA", [x * s for x in pos], (0, 0, 0), e * s * s, col, m * s)
        l.parent, l.data.shape = giro, "DISK"
        yield l


def film(sc, nome):
    """Sole e cielo di parco.py senza costruire il parco: sotto c'e' un prato piatto, che rimbalza la stessa tinta."""
    import numpy as np
    import cielo
    import parco
    from bl import luce, mesh, principled
    L = parco.LUCI[nome]
    sole = np.array(L["sole"]) / np.linalg.norm(L["sole"])
    energia = L["energia"]
    if nome == "ombra":
        energia *= 0.10                    # sotto la chioma arriva solo qualche spiraglio
    cielo.cielo(sc, L["tappe"], L["cielo"], sole, L["alone"], L["vista"], L["riempi"])
    luci = [luce(sc, "SUN", tuple(sole * 30), (0, 0, 0), energia, L["colore"], math.radians(L["angolo"]))]
    sc.view_settings.exposure = L["esposizione"]
    prato = mesh("Prato", [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [(0, 1, 2, 3)], principled("Prato", "#7d8a48", Roughness=1.0))
    if nome == "ombra":                    # la chioma: toglie il cielo dall'alto
        chioma = mesh("Chioma", [(-5, -5, 4), (5, -5, 4), (5, 5, 4), (-5, 5, 4)], [(0, 1, 2, 3)], principled("Chioma", "#4c6b2c", Roughness=1.0))
        return luci + [prato, chioma]
    return luci + [prato]


def misura(sc, ob, cam, file):
    """Stampa tinta media (sRGB) e V, S in percento in punti fissi del volto, letti dall'immagine salvata."""
    import bpy
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    t, te = ob["testa_dati"], ob["testa"]
    viva = te.evaluated_get(bpy.context.evaluated_depsgraph_get())
    im = bpy.data.images.load(file)
    w, h = im.size
    A = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(A)
    A = A.reshape(h, w, 4)[..., :3]
    bpy.data.images.remove(im)

    def pelle_(*p):
        return te.matrix_world @ viva.data.vertices[int(np.linalg.norm(t.V - p, axis=1).argmin())].co
    P = {}
    for l, k in (("sx", 1), ("dx", -1)):
        P["guancia " + l] = [pelle_(k * 5.2, -9.0, -2.9)]
        P["rossore " + l] = [pelle_(k * 6.2, -9.0, -4.0)]
        q, R = ob["occhio_" + l], t.p["raggio"] * 0.01
        a = np.radians(t.p["iride"] * 0.68)
        P["iride bassa " + l] = [q.matrix_world @ Vector((R * np.sin(a) * np.cos(g), -R * np.cos(a), R * np.sin(a) * np.sin(g))) for g in np.radians(np.arange(-150, -29, 10))]
        I = t.toppe["orecchio", k][0]
        for nome, righe in (("orlo ", (14, 15, 16)), ("conca ", (28, 30, 32))):
            P[nome + l] = [te.matrix_world @ viva.data.vertices[i].co for i in I[list(righe)][:, ::12].ravel()]
        h_ = ob["sopracciglio_" + l]
        co = np.array([x.position for x in list(h_.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.points)[::97]])
        P["sopracciglio " + l] = [h_.matrix_world @ Vector(x) for x in co]
    for nome, X in P.items():
        c = []
        for x in X:
            u = world_to_camera_view(sc, cam, x)
            i, j = int(u.x * w), int(u.y * h)
            if 2 < i < w - 3 and 2 < j < h - 3:
                c.append(A[j - 2:j + 3, i - 2:i + 3].reshape(-1, 3).mean(0))
        if c:
            c = np.array(c)
            # dell'orecchio conta il punto piu' acceso, del resto la tinta tipica
            c = c[np.argsort(c.max(1))[int(len(c) * 0.95)]] if nome[:4] in ("orlo", "conc") else np.median(c, 0)
            print(f"  {nome:16} {'%3d %3d %3d' % tuple(c * 255)}   V {100 * c.max():.0f}  S {100 * (1 - c.min() / c.max()):.0f}", flush=True)


def stacca(oggetti):
    import bpy
    for o in oggetti:
        bpy.data.objects.remove(o)


def main(arg):
    opz = dict(a.split("=", 1) for a in arg if "=" in a)
    if "da" in opz:
        sys.path.insert(0, opz["da"])
    sys.path.append(QUI)
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    import bl
    bl.ROOT = ROOT
    from bl import camera, imposta_render, mondo, principled, render, reset
    import geo  # noqa: F401
    import leonardo
    import espressioni
    import pelle

    cliente = "cliente" in arg
    if cliente:
        arg = arg + ["ricci"] + [k + n for k in ("f_", "t_") for n in CLIENTE]
    finale, tempi, argilla = "finale" in arg, "tempi" in arg, "argilla" in arg
    viste = [a for a in arg if a in VISTE] or (list(("controluce", "ombra", "con_ricci") + FOGLIO if "ricci" in arg else CONSEGNA) if finale else [] if tempi or any(m in arg for m in MANI) else ["fronte"])
    w, spp = int(opz.get("w", 1400 if finale else 800 if cliente else 600)), int(opz.get("spp", 160 if finale or cliente else 40))
    s = float(opz.get("scala", pelle.SCALA))
    sc = reset()
    imposta_render(sc, spp, w, w, blur=False)
    if "grezzo" in arg:
        sc.cycles.use_denoising = False

    def fondo_mondo():
        sc.view_settings.exposure = 0.35
        mondo(sc, "#cfc8c2", 0.45)

    giro = bpy.data.objects.new("Giro", None)
    sc.collection.objects.link(giro)
    fondo = bl.mesh("Fondo", np.array([(-6, 2.2, -4), (6, 2.2, -4), (6, 2.2, 4), (-6, 2.2, 4)]) * s, [(0, 1, 2, 3)], principled("Fondo", "#d8cfc8", Roughness=1.0))
    fondo.parent = giro

    mani = [m for m in MANI if m in arg] or (list(MANI) if finale and "ricci" not in arg else [])
    if viste or tempi:
        t0 = time.time()
        ob = leonardo.costruisci()
        espressioni.prepara(ob)
        # ingrandita attorno al centro fra gli occhi: solo per il lookdev, in scena lo fa corpo.monta_testa
        c = Vector((0, 0, leonardo.QUOTA_OCCHI))
        monta = bpy.data.objects.new("Monta", None)
        sc.collection.objects.link(monta)
        monta.matrix_world = Matrix.Translation(c) @ Matrix.Scale(s, 4) @ Matrix.Translation(-c)
        for o in list(ob.values()):
            if isinstance(o, bpy.types.Object) and o.parent is None:
                o.parent = monta
        t1 = time.time()
        if not argilla and not tempi:
            pelle.testa(ob, s, capelli="ricci" in arg)
        print(f"COSTRUZIONE testa {t1 - t0:.1f}s, materiali {time.time() - t1:.1f}s", flush=True)
        ricci_ob = []
        if "ricci" in arg:
            import ricci
            ricci_ob = list(ricci.costruisci(ricci.Ricci(ob["testa_dati"])).values())
            for o in ricci_ob:
                o.parent = monta

    accesa, luci = None, []

    def illumina(nome):
        nonlocal accesa, luci
        if nome != accesa:
            stacca(luci)
            fondo.hide_render = nome != "studio"
            if nome == "studio":
                fondo_mondo()
                luci = list(studio(sc, giro, s))
            else:
                luci = film(sc, nome)
            accesa = nome

    def inquadra(nome):
        az, el, zoom, mira, luce_, esp, chiusi = VISTE[nome]
        m = Vector(mira) * 0.01 * s + c
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam = camera(sc, m + d * DISTANZA * s, m, 85 * zoom)
        cam.data.clip_start = 0.01
        giro.location, giro.rotation_euler = c, (0, 0, a)
        illumina(luce_)
        esp = opz.get("esp", esp)
        espressioni.espressione(ob, esp if esp in espressioni.ESPRESSIONI else "neutro", float(opz.get("k", 1)), **({} if chiusi is None else dict(sx=chiusi, dx=chiusi)))
        if "ciglia_sx" in ob:
            if luce_ != "studio" and "riempi" in opz:
                pelle.riempi_viso(ob, cam, luce_, ricci_ob, float(opz["riempi"]))
            pelle.luce_occhi(ob, cam)
        return cam

    for nome in viste:
        cam = inquadra(nome)
        render(sc, ("" if finale and not nome.startswith("e_") else "v_" if finale or cliente else "bozza_") + nome + opz.get("suff", ""), opz.get("dove", "render/pelle"))
        if cliente and nome[2:] in ("neutro", "sorriso", "gioia") and nome[0] == "t":
            sc.render.resolution_x = sc.render.resolution_y = 1400
            render(sc, nome[2:], "render/pelle")
            sc.render.resolution_x = sc.render.resolution_y = w
        if "misura" in arg:
            misura(sc, ob, cam, sc.render.filepath)

    if tempi:
        # stessa sessione, stessa vista: il primo render di ogni versione prepara i kernel, conta il secondo
        def cronometra(nome):
            for _ in range(2):
                t = time.time()
                bpy.ops.render.render()
                dt = time.time() - t
            print(f"TEMPO {nome}: {dt:.1f}s", flush=True)
        VISTE["t"] = (18, 2, 1.55, (0, 0, .5), "studio", "neutro", None)
        sc.render.resolution_x, sc.render.resolution_y = 1920, 804
        sc.cycles.samples = int(opz.get("spp", 64))
        cam = inquadra("t")
        cronometra("argilla")
        pelle.testa(ob, s, capelli="ricci" in arg)
        inquadra("t")
        cronometra("pelle e occhi")
        for l in ("sx", "dx"):
            for n in ("ciglia_", "menisco_", "peli_ribelli_"):
                ob[n + l].hide_render = True
        cronometra("senza ciglia, menisco e ribelli")
        for m in bpy.data.materials:
            b = m.node_tree and m.node_tree.nodes.get("Principled BSDF")
            if b:
                for k in b.inputs["Subsurface Weight"].links:
                    m.node_tree.links.remove(k)
                b.inputs["Subsurface Weight"].default_value = 0.0
        cronometra("e senza subsurface")

    if mani:
        import altalena
        import corpo
        if viste or tempi:
            for o in monta.children_recursive:
                o.hide_render = True
        alt = altalena.costruisci()
        oc = corpo.costruisci(testa=False)
        if not argilla:
            pelle.corpo(oc)
        illumina("studio")
        for nome in mani:
            posa, (az, el), alto = MANI[nome]
            corpo.applica_posa(oc, posa, alt if posa != "riposo" else None)
            for v in alt.values():
                for o in v if isinstance(v, list) else [v]:
                    o.hide_render = posa == "riposo" or o not in alt["mobili"]
            mira = oc["scheletro"].matrix_world @ oc["scheletro"].pose.bones["medio_1.L"].head
            a, e = math.radians(az), math.radians(el)
            d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            cam = camera(sc, mira + d * alto * 85 / 36, mira, 85)
            cam.data.clip_start = 0.01
            k = alto * 2.4
            giro.location, giro.rotation_euler, giro.scale = mira, (0, 0, a), (k / s,) * 3
            for l, en in zip(luci, (12.5, 2.4, 13, 6)):
                l.data.energy = en * k * k
            render(sc, ("v_mano_" if finale else "bozza_mano_") + nome + opz.get("suff", ""), opz.get("dove", "render/pelle"))


# --- tavole, fuori da Blender --------------------------------------------------------------------------
def tavole():
    from PIL import Image
    ap = lambda n: Image.open(f"{CARTELLA}/{n}.png").convert("RGB")
    l = 800
    im = Image.new("RGB", (l * 3, l * 2))
    for i, n in enumerate(FOGLIO):
        im.paste(ap("v_" + n).resize((l, l), Image.LANCZOS), (i % 3 * l, i // 3 * l))
    im.save(f"{CARTELLA}/foglio.jpg", quality=94)
    from PIL import ImageDraw, ImageFont
    carattere = ImageFont.truetype("segoeui.ttf", 34)
    for k, file in (("f_", "espressioni"), ("t_", "espressioni_trequarti")):
        im = Image.new("RGB", (l * 4, (l + 70) * 2), "#f3efe9")
        for i, (n, titolo) in enumerate(CLIENTE.items()):
            # quattro sopra e tre sotto, centrate
            x, y = (i * l, 0) if i < 4 else ((i - 4) * l + l // 2, l + 70)
            im.paste(ap("v_" + k + n).resize((l, l), Image.LANCZOS), (x, y))
            ImageDraw.Draw(im).text((x + l // 2, y + l + 32), titolo, "#3a2c24", carattere, "mm")
        im.save(f"{CARTELLA}/{file}.jpg", quality=94)
    im = Image.new("RGB", (2000, 1000))
    for i, n in enumerate(MANI):
        im.paste(ap("v_mano_" + n).resize((1000, 1000), Image.LANCZOS), (i * 1000, 0))
    im.save(f"{CARTELLA}/mani.png")
    # concept e render alla stessa scala: distanza fra le iridi e loro quota
    lato = 1000
    c = Image.open(f"{ROOT}/concept/leonardo-B.png").convert("RGB")
    k = c.width / 1500
    im = Image.new("RGB", (lato * 2, lato))

    def riquadro(q, x, y, scala, dove):
        im.paste(q.transform((lato, lato), Image.AFFINE, (1 / scala, 0, x - lato / 2 / scala, 0, 1 / scala, y - 0.52 * lato / scala), Image.BICUBIC), dove)
    largo = 340                                       # pixel fra le due iridi nella tavola
    riquadro(c, 1193.5 * k, 375 * k, largo / (142 * k), (0, 0))
    q = ap("con_ricci")
    px = q.width * 85 * VISTE["con_ricci"][2] / 36 / (DISTANZA * 100)       # pixel per cm della testa, alla distanza del centro
    pv = px * 1.10                                    # gli occhi sono 8 cm piu' vicini
    riquadro(q, q.width / 2, q.height / 2 + 3.6 * px, largo / (2 * 4.05 * pv), (lato, 0))
    im.save(f"{CARTELLA}/confronto.jpg", quality=94)


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    else:
        tavole()
