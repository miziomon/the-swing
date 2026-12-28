"""Cielo a gradiente e cumuli: ogni nuvola e' una densita' 3D attraversata in numpy, poi stampata su un cartone lontano."""
import math
import os

import bpy
import numpy as np

from bl import ROOT, rgb
from natura import Nodi, fbm, sfuma

CACHE = os.path.join(ROOT, "render", "cache")


def nuvola(seme, sole, w=512, h=256, p=96):
    """Cumulo illuminato: (h, w, 3) = luce diretta, luce dal cielo, opacita'. sole: direzione nel riferimento del cartone."""
    rng = np.random.default_rng(seme)
    X = np.linspace(-1, 1, w, dtype=np.float32)[:, None, None]
    Y = np.linspace(0, 1, h, dtype=np.float32)[None, :, None]
    Z = np.linspace(-0.4, 0.4, p, dtype=np.float32)[None, None, :]
    forma = np.full((w, h, p), -1.0, np.float32)
    n = 26
    for i in range(n):                                    # palle piu' grosse e alte verso il centro, base allineata
        x = np.clip(rng.normal(0, 0.33), -0.72, 0.72)
        r = rng.uniform(0.10, 0.27) * (1 - 0.65 * abs(x))
        y = 0.16 + rng.uniform(0, 0.42) * (1 - abs(x) * 1.3) ** 2 * (i > 8)
        q = 1 - np.sqrt((X - x) ** 2 + ((Y - y) * 1.15) ** 2 + (Z - rng.normal(0, 0.09)) ** 2) / r
        np.maximum(forma, q, out=forma)
    det = fbm(X * 5.5, Y * 5.5, Z * 5.5 + seme * 3, 5, 0.56, seme)
    base = sfuma(0.07, 0.17, Y + 0.03 * fbm(X * 4, 0, Z * 4, 2, seme=seme)).astype(np.float32)
    dens = np.clip((np.clip(forma, -1, 0.55) + det * 0.62 - 0.02) * 3.2, 0, 1) * base
    ds = 2.0 / w
    # ombra propria: somma della densita' verso il sole a passi crescenti
    s = np.asarray(sole, float) / np.linalg.norm(sole)
    tau, prima = np.zeros_like(dens), 0.0
    for dist in 0.008 * 1.45 ** np.arange(9):
        k = np.round(s * dist / ds).astype(int)
        k = (k[0], k[1], int(round(s[2] * dist / (0.8 / p))))
        sp = np.zeros_like(dens)
        a = [slice(max(0, i), min(m, m + i)) for i, m in zip(k, dens.shape)]
        b = [slice(max(0, -i), min(m, m - i)) for i, m in zip(k, dens.shape)]
        if all(x.stop > x.start for x in a):
            sp[tuple(b)] = dens[tuple(a)]
        tau += sp * (dist - prima)
        prima = dist
    # due esponenziali: la seconda imita la diffusione multipla che schiarisce l'interno
    luce = 0.72 * np.exp(-tau * 26) + 0.28 * np.exp(-tau * 5)
    cielo = 0.45 + 0.55 * sfuma(0.05, 0.75, Y)
    a = 1 - np.exp(-dens * ds * 34 * (0.8 / p) / ds)
    T = np.cumprod(1 - a, axis=2)
    T = np.concatenate([np.ones_like(T[..., :1]), T[..., :-1]], 2)
    peso = a * T
    alfa = peso.sum(2)
    im = np.stack([(luce * peso).sum(2), (cielo * peso).sum(2)], -1) / np.maximum(alfa, 1e-4)[..., None]
    bordo = sfuma(1.0, 0.86, np.abs(X[..., 0])) * sfuma(1.0, 0.9, Y[..., 0])
    return np.concatenate([im, (alfa * bordo)[..., None]], -1).transpose(1, 0, 2).astype(np.float32)


def _immagine(seme, sole):
    os.makedirs(CACHE, exist_ok=True)
    # il sole fa parte della chiave: la stessa nuvola a un altro azimut ha ombre diverse
    f = os.path.join(CACHE, f"nuvola_{seme}_" + "_".join(f"{c:+.2f}" for c in sole) + ".npy")
    if not os.path.exists(f):
        np.save(f, nuvola(seme, sole))
    a = np.load(f)
    h, w, _ = a.shape
    im = bpy.data.images.new(f"Nuvola {seme}", w, h, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], -1).ravel())
    im.pack()
    return im


def nuvole(disposte, colore_sole, colore_ombra, forza, sole):
    """disposte: (seme, azimut in gradi da +Y verso +X, quota in gradi della base, larghezza in gradi, opacita')."""
    from bl import mesh
    R = 1400.0
    for i, (seme, az, el, largo, opaca) in enumerate(disposte):
        a, e = math.radians(az), math.radians(el)
        c = R * np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
        dx = np.array([math.cos(a), -math.sin(a), 0.0])
        fuori = np.array([math.sin(a), math.cos(a), 0.0])
        s_loc = (sole @ dx, sole[2], sole @ fuori)              # il sole visto dal cartone
        L = R * math.tan(math.radians(largo) / 2)
        su = np.array([0, 0, 1.0]) * L
        V = [c - dx * L, c + dx * L, c + dx * L + su, c - dx * L + su]
        m = bpy.data.materials.new(f"Nuvola {i}")
        m.use_nodes = True
        m.cycles.emission_sampling = "NONE"
        m.node_tree.nodes.clear()
        N = Nodi(m.node_tree)
        t = N.nodo("ShaderNodeTexImage", N.nodo("ShaderNodeTexCoord").outputs["UV"],
                   image=_immagine(seme, s_loc), interpolation="Cubic", extension="CLIP")
        r, g, b = N.nodo("ShaderNodeSeparateColor", t.outputs[0]).outputs
        luce = N.mappa(r, 0.03, 0.72)
        col = N.mix(luce, colore_ombra, colore_sole)
        # bordi sfrangiati: il rumore mangia l'opacita' dove la nuvola e' sottile, il nucleo resta pieno
        uv = N.v("MULTIPLY", N.nodo("ShaderNodeTexCoord").outputs["UV"], (2.0, 1.0, 1.0))
        frange = N.m("ADD", N.m("MULTIPLY", N.rum(uv, 9.0, 8.0, 0.62), 0.75), N.m("MULTIPLY", N.rum(uv, 34.0, 4.0, 0.6), 0.25))
        b = N.mappa(N.m("ADD", b, N.m("MULTIPLY", N.m("SUBTRACT", frange, 0.5), 1.5)), 0.22, 1.12)
        em = N.nodo("ShaderNodeEmission", col, N.m("MULTIPLY", N.mappa(g, 0.4, 1.0, 0.86, 1.05), forza))
        mx = N.nodo("ShaderNodeMixShader", N.m("MULTIPLY", b, opaca), N.nodo("ShaderNodeBsdfTransparent").outputs[0], em.outputs[0])
        N.nodo("ShaderNodeOutputMaterial", mx.outputs[0])
        ob = mesh(f"Nuvola {i}", V, [(0, 1, 2, 3)], m, False)
        uv = ob.data.uv_layers.new(name="UV")
        uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        for k in ("diffuse", "glossy", "transmission", "shadow", "volume_scatter"):
            setattr(ob, "visible_" + k, False)                   # solo per la camera: la luce la fa il mondo


def cielo(sc, tappe, forza, sole=None, alone=None, vista=1.0, riempi=None):
    """Gradiente sull'altezza (seno dell'elevazione). alone: elenco di (colore, esponente, forza) attorno al sole.

    vista: quanto il cielo appare piu' luminoso alla camera rispetto alla luce che getta sulla scena.
    riempi: (colore, k) con cui si smorza il cielo quando illumina: ombre meno azzurre senza sbiancare il cielo visibile.
    """
    w = bpy.data.worlds.new("Cielo")
    sc.world = w
    w.use_nodes = True
    N = Nodi(w.node_tree)
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    d = N.nodo("ShaderNodeTexCoord").outputs["Generated"]
    col = N.rampa(N.m("MAXIMUM", N.xyz(d)[2], 0.0), *tappe)
    for colore, esp, k in alone or ():
        a = N.m("POWER", N.m("MAXIMUM", N.v("DOT_PRODUCT", d, tuple(np.asarray(sole) / np.linalg.norm(sole))), 0.0), esp)
        col = N.v("ADD", col, N.v("SCALE", rgb(colore)[:3], scala=N.m("MULTIPLY", a, k)))      # somma: vicino al sole supera 1
    cam = N.nodo("ShaderNodeLightPath").outputs["Is Camera Ray"]
    if riempi:
        col = N.mix(cam, N.mix(riempi[1], col, riempi[0]), col)
    N.metti(bg.inputs[0], col)
    N.metti(bg.inputs[1], N.mappa(cam, 0.0, 1.0, forza, forza * vista, liscio=False))
