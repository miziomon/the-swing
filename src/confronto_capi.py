"""Prova di confronto fra i capi: stesse pose, luci e camere per la maglietta e per la felpa con le spalle corrette (capi.py).

CAPO=maglietta GPU_LOCK=... bash src/gpu.sh src/confronto_capi.py [w=1280 spp=48 suff=_x zoom=z,x,y] [viste]     render/capi/<capo>/<vista>.png
.venv/Scripts/python.exe src/confronto_capi.py                                                       compone bozze/confronto-capi.jpg
"""
import os
import sys

os.environ.setdefault("LEONARDO", "cinque")
os.environ.setdefault("DENTI", "latte")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOVE = "render/capi"
COLONNE = [("maglietta", "Maglietta"), ("felpa2", "Felpa, spalle corrette")]
RIGHE = [("busto", "Da vicino, seduto"), ("gesto", "Tre quarti, gambe distese (scena 5a)"), ("raccolte", "Tre quarti, gambe raccolte (scena 5a)"), ("profilo", "Di profilo"),
         ("in-piedi", "In piedi"), ("fronte", "Seduto di fronte"), ("volo", "Controluce (scena 7)"), ("largo", "Campo largo")]


def viste():
    import animatic
    import bozze
    import lookdev_parco
    import storyboard as sb
    animatic.prepara()
    lookdev_parco.VISTE["piedi"] = ("giorno", (-1.75, -5.10, .66), (-.55, -1.95, .57), 42, 2.0, 3.3, dict(sgombra=True))
    lookdev_parco.VISTE["largo"] = sb.largo(.94)
    gesto = dict(bozze.SCENE["gesto"], gira=[("testa", "Z", -16)])
    seduto = dict(sb.SEDUTO, perno=(0, 0))
    return {
        "busto": dict(sb.VISO4, viso=(-24, -.12, 2.35, -.315), fase=1.0, modo=dict(asimmetria=.4), perno=(0, 0), gira=[], esp=("sorriso", .7), sguardo=(-6, 2)),
        "gesto": dict(gesto, fase=2.0, esp=("scoperta", .6, "concentrazione"), sguardo=(-6, 4)),
        "raccolte": dict(gesto, fase=.1, esp=("concentrazione",), sguardo=(-6, -12)),
        "profilo": dict(sb.LATO3, fase=1.0, modo=dict(asimmetria=.4), perno=(1, 0), gira=[("testa", "Z", -12)], esp=("sorriso", .7), sguardo=(-6, 0)),
        "in-piedi": dict(vista="piedi", fase=1, in_piedi=sb.in_piedi((-.62, -1.95), 14, .25, corde=False), esp=("sorriso", .8)),
        "fronte": dict(sb.TAVOLE["2C"], perno=(0, 0), gira=[], sguardo=(-4, 2)),
        "volo": dict(bozze.SCENE["scena-7-volo"], esp=("risata", .9, "felice")),
        "largo": dict(seduto, vista="largo", esp=("sorriso", .8)),
        "scena-4": dict(bozze.SCENE["4B"]),
    }


def main(arg):
    import animatic
    import bl
    import bozze
    opz = {"w": 1280, "spp": 48, **dict(a.split("=", 1) for a in arg if "=" in a)}
    V = viste()
    for n in [a for a in arg if "=" not in a and a != "--"] or [r[0] for r in RIGHE]:
        bozze.SCENE[n] = V[n]
        sc, cam, ob, te, alt, s, c = bozze.monta(n, opz)
        cam.data.lens = animatic.FOCALE["4"] if n == "scena-4" else cam.data.lens
        if n in ("gesto", "raccolte"):                   # come nella 5a: il montante vicino non si vede, la sua ombra si'
            alt["sx"].visible_camera = False
        bl.render(sc, n + opz.get("suff", ""), f"{DOVE}/{os.environ.get('CAPO') or 'oggi'}")


def foglio():
    from PIL import Image, ImageDraw, ImageFont
    L, H, M, T, R = 1280, 536, 16, 84, 44
    righe = [r for r in RIGHE if all(os.path.exists(f"{ROOT}/{DOVE}/{c}/{r[0]}.png") for c, _ in COLONNE)]
    im = Image.new("RGB", (len(COLONNE) * (L + M) + M, T + len(righe) * (H + R + M)), "#fbf8f2")
    d, grande, piccolo = ImageDraw.Draw(im), ImageFont.truetype("segoeuib.ttf", 44), ImageFont.truetype("segoeui.ttf", 27)
    for i, (capo, titolo) in enumerate(COLONNE):
        x = M + i * (L + M)
        d.text((x + L / 2, T / 2), titolo, "#3a2f28", grande, "mm")
        for j, (n, testo) in enumerate(righe):
            y = T + j * (H + R + M)
            im.paste(Image.open(f"{ROOT}/{DOVE}/{capo}/{n}.png").convert("RGB").resize((L, H), Image.LANCZOS), (x, y))
            d.text((x + 4, y + H + R / 2), testo, "#5a4b40", piccolo, "lm")
    im.save(f"{ROOT}/bozze/confronto-capi.jpg", quality=92)
    print("confronto-capi.jpg", im.size)


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    else:
        foglio()
