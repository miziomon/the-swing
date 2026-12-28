"""Testa in argilla: luce da studio e viste.

.venv/Scripts/python.exe src/leonardo.py                  prima di tutto: calcola la testa senza tenere la GPU
bash src/gpu.sh src/lookdev_testa.py                       bozze di tutte le viste
bash src/gpu.sh src/lookdev_testa.py fronte profilo w=700  solo alcune (nomi in VISTE e DETTAGLI)
    altre opzioni: spp=32, suff=_x (aggiunto al nome del file), radente (una sola luce di lato, per cercare difetti)
bash src/gpu.sh src/lookdev_testa.py finale                fronte e tre quarti a 1400 px
bash src/gpu.sh src/lookdev_testa.py maschere              le stesse viste a tinte piatte, una per parte del viso: servono a misurare
bash src/gpu.sh src/lookdev_testa.py espressioni           le sette espressioni di fronte e a tre quarti in render/espressioni (o solo quelle
    nominate; k=0.5 per l'intensita', da=sorriso per partire da un'altra espressione, finale per sorriso e gioia a piena risoluzione,
    striscia per i sei passi da neutro a sorriso a gioia, controllo per le sole compenetrazioni)
.venv/Scripts/python.exe src/lookdev_testa.py misure       misura le maschere, in percentuale della larghezza del viso
.venv/Scripts/python.exe src/lookdev_testa.py              compone render/testa/foglio.jpg e confronto.jpg, render/espressioni/foglio_*.jpg e striscia_*.jpg
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# nome: azimut (gradi, positivo = verso la sua sinistra), elevazione, chiusura palpebre
VISTE = {
    "fronte": (0, 2, 0), "trequarti": (38, 3, 0), "profilo": (90, 0, 0), "retro": (180, 4, 0),
    "basso": (38, -24, 0), "alto": (-30, 35, 0), "trequarti_dx": (-40, 2, 0),
    "semichiusi": (0, 2, 0.5), "chiusi": (0, 2, 1), "spalancati": (0, 2, -1),
}
# dettagli: gli stessi tre valori, poi ingrandimento e punto mirato in centimetri dal centro fra gli occhi
DETTAGLI = {
    "d_occhio": (0, 2, 0, 4, (4.3, -8, 0)), "d_occhio_lato": (50, 0, 0, 4, (4.3, -8, 0)),
    "d_occhio_profilo": (90, 0, 0, 5, (6.5, -7.2, -0.3)),
    "d_occhio_spalancato": (0, 2, -1, 4, (4.3, -8, 0)),
    "d_occhio_meta": (0, 2, 0.5, 4, (4.3, -8, 0)), "d_occhio_chiuso": (38, 2, 1, 4, (4.3, -8, 0)),
    "d_bocca": (20, 0, 0, 3.2, (0, -9, -5)), "d_bocca_sotto": (0, -30, 0, 3.2, (0, -9, -4.5)),
    "d_narici": (0, -28, 0, 4, (0, -10, -3)), "d_naso": (0, 2, 0, 3.6, (0, -10, -3.5)),
    "d_profilo": (90, 0, 0, 3, (0, -8, -4)), "d_orecchio": (45, 0, 0, 3.2, (11, 2.5, -2.7)), "d_orecchio_retro": (150, 10, 0, 3.2, (11, 2.5, -2.7)),
    "d_orecchio_retro_dx": (-150, 10, 0, 3.2, (-11, 2.5, -2.7)),
}
FOGLIO = (("fronte", "trequarti", "profilo", "retro"), ("basso", "spalancati", "semichiusi", "chiusi"))


def foglio_espressioni(l=640):
    """Le sette espressioni e la striscia neutro, sorriso, gioia: un foglio ciascuna di fronte e a tre quarti."""
    from PIL import Image
    cartella = f"{ROOT}/render/espressioni"
    nomi = ("neutro", "curiosita", "sforzo", "delusione", "concentrazione", "sorriso", "gioia")
    for v in ("fronte", "trequarti"):
        for uscita, colonne, file in ((f"foglio_{v}", 4, [f"bozza_{n}_{v}" for n in nomi]),
                                      (f"striscia_{v}", 6, [f"striscia_{v}_{i}" for i in range(6)])):
            file = [f"{cartella}/{f}.png" for f in file]
            if not all(map(os.path.exists, file)):
                continue
            im = Image.new("RGB", (l * colonne, l * math.ceil(len(file) / colonne)), Image.open(file[0]).convert("RGB").getpixel((2, 2)))
            for i, f in enumerate(file):
                im.paste(Image.open(f).convert("RGB").resize((l, l), Image.LANCZOS), (i % colonne * l, i // colonne * l))
            im.save(f"{cartella}/{uscita}.jpg", quality=93)


def foglio():
    from PIL import Image
    l = 500
    im = Image.new("RGB", (l * 4, l * 2))
    for r, riga in enumerate(FOGLIO):
        for c, n in enumerate(riga):
            im.paste(Image.open(f"{ROOT}/render/testa/bozza_{n}.png").convert("RGB").resize((l, l), Image.LANCZOS), (c * l, r * l))
    im.save(f"{ROOT}/render/testa/foglio.jpg", quality=93)


# concept/leonardo-B-viste.png: larghezza del viso alla quota delle iridi e mento, in pixel; poi per ogni vista il punto
# da far coincidere: mezzeria, iride dell'occhio vicino, radice del naso
CONCEPT = dict(largo=285, mento=513, fronte=501.5, trequarti=1170, profilo=1861)


def confronto():
    """Concept sopra, testa sotto, alla stessa scala: stessa larghezza del viso di fronte, mento alla stessa quota."""
    import numpy as np
    from PIL import Image, ImageOps
    l, viso = 720, 390            # lato del riquadro e larghezza del viso, in pixel
    f, t, p = (leggi(f"{ROOT}/render/testa/maschera_{n}.png") for n in ("fronte", "trequarti", "profilo"))
    w = f["pelle"].shape[1]
    largo = misure(f"{ROOT}/render/testa")["larghezza viso (px)"]
    vicino = np.argwhere(t["iride"])
    vicino = vicino[vicino[:, 1] > w * 0.42][:, 1].mean()
    radice = np.flatnonzero(p["sagoma"][int(np.argwhere(p["occhio"])[:, 0].mean())])[0]
    mento = np.flatnonzero((f["pelle"])[:, w // 2])[-1]
    concept = Image.open(f"{ROOT}/concept/leonardo-B-viste.png").convert("RGB")
    bordo = 200                   # il riquadro puo' uscire dal render: si prolunga il fondo
    im = Image.new("RGB", (l * 3, l * 2))

    def riquadro(q, x, y, scala, dove, x0):
        """Ritaglio con il punto (x, y) della sorgente a x0 e all'82% dell'altezza."""
        a, b = x - x0 / scala, y - 0.82 * l / scala
        im.paste(q.crop((round(a), round(b), round(a + l / scala), round(b + l / scala))).resize((l, l), Image.LANCZOS), dove)
    for c, (n, x, x0) in enumerate((("fronte", w / 2, l / 2), ("trequarti", vicino, l * 0.47), ("profilo", radice, l * 0.20))):
        q, xc = concept, CONCEPT[n]
        if c:                     # nel concept guarda dall'altra parte
            q, xc = ImageOps.mirror(concept), concept.width - xc
        riquadro(q, xc, CONCEPT["mento"], viso / CONCEPT["largo"], (c * l, 0), x0)
        q = Image.open(f"{ROOT}/render/testa/bozza_{n}.png").convert("RGB").resize((w, w), Image.LANCZOS)
        q = Image.fromarray(np.pad(np.asarray(q), ((bordo, bordo), (bordo, bordo), (0, 0)), "edge"))
        riquadro(q, x + bordo, mento + bordo, viso / largo, (c * l, l), x0)
    im.save(f"{ROOT}/render/testa/confronto.jpg", quality=93)


# --- misure ---------------------------------------------------------------------------------------
TINTE = {"pelle": (1, 1, 1), "collo": (0, 0, 1), "orecchio": (1, 0, 0), "bocca": (0, 1, 0), "sclera": (0, 1, 1),
         "iride": (1, 1, 0), "ciglio": (1, 0, 1)}
MASCHERE = ("fronte", "trequarti", "profilo", "semichiusi", "chiusi", "spalancati")


def tinte_piatte(sc, ob):
    """Sostituisce i materiali con emissioni piatte, una per parte: i contorni si leggono dall'immagine senza ambiguita'."""
    import bpy
    import numpy as np
    mat = {}
    for n, c in TINTE.items():
        mat[n] = m = bpy.data.materials.new("M_" + n)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
        e.inputs[0].default_value = (*c, 1)
        nt.links.new(e.outputs[0], o.inputs[0])
    t = ob["testa_dati"]
    parti = np.zeros(len(t.V), int)
    parti[(t.V[:, 1] > -5) & (t.V[:, 2] < -7.5)] = 1
    for (nome, _), (I, _) in t.toppe.items():
        if nome == "orecchio":
            parti[I[3:]] = 2
        elif nome == "bocca":
            parti[I[14:]] = 3          # la riga fra le labbra, larga un paio di pixel
    te = ob["testa"].data
    te.materials.clear()
    for n in ("pelle", "collo", "orecchio", "bocca"):
        te.materials.append(mat[n])
    te.polygons.foreach_set("material_index", parti[t.F].max(1).astype(np.int32))
    for l in ("sx", "dx"):
        me = ob["occhio_" + l].data
        me.materials.clear()
        me.materials.append(mat["sclera"])
        me.materials.append(mat["iride"])
        i = np.arange(len(me.polygons))
        me.polygons.foreach_set("material_index", (i < 61 * 192).astype(np.int32))      # compreso il bordo scuro
        ob["cornea_" + l].data.materials[0].node_tree.nodes["Glass BSDF"].inputs["Roughness"].default_value = 0
        ob["sopracciglio_" + l].data.materials.clear()
        ob["sopracciglio_" + l].data.materials.append(mat["ciglio"])
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    sc.cycles.use_denoising = False
    sc.cycles.filter_width = 0.01
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Raw", "None", 0


def leggi(file):
    """Maschera -> {parte: immagine booleana}; `sagoma` e' tutto cio' che non e' fondo."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(file).convert("RGB"), float) / 255
    nomi = ["fondo", *TINTE]
    d = np.stack([((a - c) ** 2).sum(-1) for c in ((0, 0, 0), *TINTE.values())])
    k = d.argmin(0)
    m = {n: k == i for i, n in enumerate(nomi)}
    m["sagoma"] = k > 0
    b = m["bocca"].astype(int)          # via i pixel isolati, dove l'interno traspare fra due facce
    m["bocca"] &= sum(np.roll(b, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)) > 2
    m["occhio"] = m["sclera"] | m["iride"]
    return m


def misure(cartella):
    """Percentuali della larghezza del viso alle guance; altezze contate dal mento."""
    import numpy as np
    f, t, p = (leggi(f"{cartella}/maschera_{n}.png") for n in ("fronte", "trequarti", "profilo"))
    h, w = f["sagoma"].shape
    col, rig = np.arange(w), np.arange(h)

    def est(m, asse):       # estremi (primo, ultimo + 1) lungo x (asse 0) o y (asse 1)
        i = np.flatnonzero(m.any(asse))
        return i[0], i[-1] + 1
    viso = f["pelle"] | f["bocca"] | f["occhio"]
    mento = est(viso[:, int(0.485 * w):int(0.515 * w)], 1)[1]
    guancia = est(viso[sum(est(f["iride"], 1)) // 2][None], 0)       # contorno del viso alla quota delle iridi
    largo = guancia[1] - guancia[0]
    r = {"larghezza viso (px)": largo}
    pc = lambda x: float(round(100 * x / largo, 1))
    centri = {}
    for n, meta in (("sx", col >= w // 2), ("dx", col < w // 2)):        # la sua sinistra sta a destra nell'immagine
        o, i, c, e = (f[k] & meta for k in ("occhio", "iride", "ciglio", "orecchio"))
        (x0, x1), (y0, y1) = est(o, 0), est(o, 1)
        r[f"apertura {n}"] = pc(x1 - x0), pc(y1 - y0)
        (a0, a1), (b0, b1) = est(i, 0), est(i, 1)
        centri[n] = (a0 + a1) / 2, (x0 + x1) / 2
        r[f"iride {n}: larghezza, quota centro"] = pc(a1 - a0), pc(mento - (b1 - (a1 - a0) / 2))
        r[f"iride {n}: cima coperta"] = pc((a1 - a0) - (b1 - b0))
        r[f"sopracciglio {n}: dalla palpebra (sopra l'iride)"] = pc(
            np.median([y0 - np.flatnonzero(c[:, x])[-1] for x in range(a0, a1) if c[:, x].any()]))
        (y0, y1), (x0, x1) = est(e, 1), est(f["sagoma"] & meta & (rig < mento)[:, None], 0)
        r[f"orecchio {n}: cima, lobo, altezza"] = pc(mento - y0), pc(mento - y1), pc(y1 - y0)
        r[f"orecchio {n}: sporgenza"] = pc(x1 - guancia[1] if n == "sx" else guancia[0] - x0)
    r["distanza fra le iridi, fra le aperture"] = tuple(pc(a - b) for a, b in zip(centri["sx"], centri["dx"]))
    (x0, x1), (y0, y1) = est(f["bocca"], 0), est(f["bocca"], 1)
    r["bocca: larghezza, quota del centro"] = pc(x1 - x0), pc(mento - np.flatnonzero(f["bocca"][:, w // 2]).mean())
    # profilo: il viso guarda a sinistra; riferimento il contorno alla quota dell'occhio
    y0, y1 = est(p["occhio"], 1)
    q = (y0 + y1) // 2
    naso = np.flatnonzero(p["sagoma"][q])[0]
    x0, x1 = est(p["occhio"][q - w // 200:q + w // 200], 0)
    r["profilo: cornea, angolo esterno dietro la radice del naso"] = pc(x0 - naso), pc(est(p["occhio"], 0)[1] - naso)
    b = np.argwhere(p["bocca"])
    r["profilo: angolo della bocca dietro il centro"] = pc(b[:, 1].max() - b[:, 1].min())
    # tre quarti: l'occhio lontano sta a sinistra
    o = t["occhio"] & (col < w // 2 - 0.10 * largo)
    y0, y1 = est(o, 1)
    pelle = [np.flatnonzero(o[y])[0] - np.flatnonzero(t["sagoma"][y])[0] for y in range(y0, y1) if o[y].any()]
    r["tre quarti: pelle oltre l'occhio lontano (minimo, a meta' occhio)"] = pc(min(pelle)), pc(pelle[len(pelle) // 2])
    for n in ("semichiusi", "chiusi", "spalancati"):
        if not os.path.exists(f"{cartella}/maschera_{n}.png"):
            continue
        o = leggi(f"{cartella}/maschera_{n}.png")["occhio"] & (col >= w // 2)
        r[f"{n} sx: altezza apertura"] = pc(np.ptp(est(o, 1))) if o.any() else 0
    return r


def main(arg):
    import bpy
    from bl import camera, imposta_render, luce, mondo, render, reset
    from mathutils import Vector
    import leonardo

    finale, maschere = "finale" in arg, "maschere" in arg
    opz = dict(a.split("=") for a in arg if "=" in a)
    tutte = {**VISTE, **DETTAGLI}
    viste = [a for a in arg if a in tutte] or (
        ["fronte", "trequarti"] if finale else [v for v in MASCHERE if v in VISTE] if maschere else list(VISTE))
    w = int(opz.get("w", 1400 if finale or maschere else 800))
    sc = reset()
    imposta_render(sc, int(opz.get("spp", 128 if finale else 4 if maschere else 32)), w, w, blur=False)
    sc.view_settings.exposure = 0.35
    mondo(sc, "#cfc8c2", 0.45)

    t = time.time()
    ob = leonardo.costruisci()
    n = len(ob["testa"].data.polygons)
    print(f"COSTRUZIONE {time.time() - t:.1f}s, testa {n} facce (x4 in render), rovesciate {len(ob['testa_dati'].rovesce)}", flush=True)

    c = Vector((0, 0, leonardo.QUOTA_OCCHI + 0.012))
    # le luci girano con la camera: ogni vista ha lo stesso studio
    giro = bpy.data.objects.new("Giro", None)
    sc.collection.objects.link(giro)
    giro.location = c
    radente = "radente" in arg
    schema = [((-0.9, -0.25, 0.35), 11, "#ffffff", 0.12)] if radente else [
        ((-0.55, -0.92, 0.55), 12.5, "#fff1e2", 0.36), ((0.95, -0.7, 0.1), 2.4, "#eef1ff", 0.9),
        ((0.55, 0.85, 0.65), 13, "#ffe9d2", 0.4), ((-0.7, 0.9, 0.3), 6, "#ffffff", 0.5)]
    for pos, e, col, m in schema:
        l = luce(sc, "AREA", pos, (0, 0, 0), e, col, m)
        l.parent = giro
        l.data.shape = "DISK"
        l.visible_glossy = pos == schema[0][0]      # un solo riflesso negli occhi
    me = bpy.data.meshes.new("Fondo")
    me.from_pydata([(-6, 2.2, -4), (6, 2.2, -4), (6, 2.2, 4), (-6, 2.2, 4)], [], [(0, 1, 2, 3)])
    fondo = bpy.data.objects.new("Fondo", me)
    sc.collection.objects.link(fondo)
    fondo.parent = giro
    from bl import principled
    me.materials.append(principled("Fondo", "#d8cfc8", Roughness=1.0))

    if maschere:
        fondo.hide_render = True
        tinte_piatte(sc, ob)

    def inquadra(nome):
        az, el, _, zoom, punto = (*tutte[nome], 1, None)[:5]
        mira = Vector(punto) / 100 + Vector((0, 0, leonardo.QUOTA_OCCHI)) if punto else c
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        camera(sc, mira + d * 0.84, mira, 85 * zoom)
        giro.rotation_euler = (0, 0, a)

    if "espressioni" in arg:
        import espressioni
        espressioni.prepara(ob)
        if "controllo" in arg:
            return espressioni.controlla(ob)
        if "striscia" in arg:
            passi = (("neutro", 1, "neutro"), ("sorriso", 0.45, "neutro"), ("sorriso", 1, "neutro"),
                     ("gioia", 0.4, "sorriso"), ("gioia", 0.7, "sorriso"), ("gioia", 1, "sorriso"))
            for vista in [a for a in arg if a in tutte] or ["fronte", "trequarti"]:
                inquadra(vista)
                for i, (nome, k, da) in enumerate(passi):
                    espressioni.espressione(ob, nome, k, da)
                    render(sc, f"striscia_{vista}_{i}", "render/espressioni")
            return
        nomi = [a for a in arg if a in espressioni.ESPRESSIONI] or (["sorriso", "gioia"] if finale else list(espressioni.ESPRESSIONI))
        for vista in [a for a in arg if a in tutte] or ["fronte", "trequarti"]:
            inquadra(vista)
            for nome in nomi:
                espressioni.espressione(ob, nome, float(opz.get("k", 1)), opz.get("da", "neutro"))
                render(sc, (f"{nome}_{vista}" if finale else f"bozza_{nome}_{vista}") + opz.get("suff", ""), "render/espressioni")
        return
    for nome in viste:
        inquadra(nome)
        leonardo.chiudi_palpebre(ob, tutte[nome][2])
        render(sc, ("" if finale else "maschera_" if maschere else "bozza_") + nome + opz.get("suff", ""), "render/testa")


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    elif "misure" in sys.argv:
        for voce, valore in misure(f"{ROOT}/render/testa").items():
            print(f"{voce:62s}", valore)
    else:
        foglio()
        confronto()
        foglio_espressioni()
