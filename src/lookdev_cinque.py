"""Oggi e variante «cinque anni» affiancati: stesse luci, stessa camera.

LEONARDO=cinque blender -b --factory-startup -P src/lookdev_cinque.py -- [gruppi] [scala=.5 spp=32]     la variante; senza LEONARDO, quello di oggi
    (senza gpu.sh: il lock della GPU si prende solo per la durata di ogni render)
    gruppi: viso (o fronte, trequarti, profilo), figura, espressioni (o i nomi delle espressioni), controllo = espressioni.controlla, senza render
.venv/Scripts/python.exe src/lookdev_cinque.py       compone bozze/prove/cinque-anni/ dalle viste in render/cinque
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bozze
import lookdev_pelle
import lookdev_vestiti
import storyboard
from lookdev_corpo import ROOT

QUALE = os.environ.get("LEONARDO") or "oggi"
VISTE = "render/cinque"
VISO = {"fronte": 0, "trequarti": -38, "profilo": -90}
FIGURA = {"davanti": 0, "trequarti": -45}
ETICHETTE = {"oggi": "oggi", "cinque": "cinque anni"}


def main(arg):
    import bl
    import espressioni
    opz = dict(a.split("=") for a in arg if "=" in a)
    gruppi = [a for a in arg if "=" not in a] or ["viso", "figura", "espressioni"]
    sc, ob, te, alt, inquadra = lookdev_vestiti.in_studio(int(opz.get("spp", 128)), float(opz.get("scala", 1)))
    sc.render.use_persistent_data = False            # fra un render e l'altro la memoria della GPU serve agli altri lavori
    rendi = lambda n: storyboard.in_esclusiva(lambda: bl.render(sc, f"{QUALE}_{n}", VISTE))
    if "controllo" in gruppi:
        espressioni.controlla(te)
        espressioni.espressione(te, "neutro")
    for n, az in VISO.items():
        if "viso" in gruppi or n in gruppi:
            inquadra("riposo", {}, az, 2, (0, 0, .915), .60, 1000, 1000)
            rendi(f"viso_{n}")
    for n in lookdev_pelle.CLIENTE:
        if "espressioni" in gruppi or n in gruppi:
            espressioni.espressione(te, n)
            inquadra("riposo", {}, 0, 2, (0, 0, .885), .66, 1000, 1000)
            rendi(f"espressione_{n}")
    if "figura" in gruppi:
        espressioni.espressione(te, "neutro")
        for n, az in FIGURA.items():
            inquadra("riposo", {}, az, 3, (0, 0, .60), 1.34, 900, 1240)
            bozze.pavimento(az)
            rendi(f"figura_{n}")


def tavole():
    from PIL import Image, ImageDraw, ImageFont
    ap = lambda n: Image.open(f"{ROOT}/{VISTE}/{n}.png").convert("RGB")
    dove = f"{ROOT}/bozze/prove/cinque-anni"
    os.makedirs(dove, exist_ok=True)
    fondo, testo, riga = "#f3efe9", "#3a2c24", 90

    def scrivi(im, x, y, s):
        ImageDraw.Draw(im).text((x, y), s, testo, ImageFont.truetype("segoeui.ttf", 42), "mm")
    l = 1000
    im = Image.new("RGB", (l * 3, (l + riga) * 2), fondo)
    for r, (q, nome) in enumerate(ETICHETTE.items()):
        for c, v in enumerate(VISO):
            im.paste(ap(f"{q}_viso_{v}").resize((l, l), Image.LANCZOS), (c * l, r * (l + riga)))
        scrivi(im, l * 3 // 2, r * (l + riga) + l + riga // 2, nome)
    im.save(f"{dove}/confronto.jpg", quality=92)

    w, h = 900, 1240
    im = Image.new("RGB", (w * 4, h + riga), fondo)
    for i, (v, q) in enumerate((v, q) for v in FIGURA for q in ETICHETTE):
        im.paste(ap(f"{q}_figura_{v}").resize((w, h), Image.LANCZOS), (i * w, 0))
        scrivi(im, i * w + w // 2, h + riga // 2, ETICHETTE[q])
    im.save(f"{dove}/figura.jpg", quality=92)

    im = Image.new("RGB", (l * 4, (l + riga) * 2), fondo)
    for i, (n, titolo) in enumerate(lookdev_pelle.CLIENTE.items()):
        x, y = (i * l, 0) if i < 4 else ((i - 4) * l + l // 2, l + riga)
        im.paste(ap(f"cinque_espressione_{n}").resize((l, l), Image.LANCZOS), (x, y))
        scrivi(im, x + l // 2, y + l + riga // 2, titolo)
    im.save(f"{dove}/espressioni.jpg", quality=92)


if __name__ == "__main__":
    if "--" in sys.argv:
        main(sys.argv[sys.argv.index("--") + 1:])
    else:
        tavole()
