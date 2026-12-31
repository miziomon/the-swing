"""Miniature per YouTube (1280x720) dai fotogrammi del film: .venv/Scripts/python.exe src/miniature.py

In bozze/miniature/ le prove e un confronto con le misure vere in cui YouTube le mostra. In basso a destra niente testo: ci va la durata.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOVE = f"{ROOT}/bozze/miniature"
W, H, LARGO = 1280, 720, 1429                            # LARGO: quanto fotogramma (alto 804) entra in un 16:9
SOTTO = "il mio primo corto animato"
CREMA, CORALLO = (255, 247, 234), (255, 180, 120)
car = lambda nome, n: ImageFont.truetype(f"{nome}.ttf", n)


def fondo(f, x, velo, colore, forza):
    """Fotogramma f tagliato da x, scurito verso il testo: velo = "sx" o "giu"."""
    im = Image.open(f"{ROOT}/render/finale-v2/{f:04d}.png").convert("RGB").crop((x, 0, x + LARGO, 804)).resize((W, H), Image.LANCZOS)
    t = np.linspace(0, 1, W)[None, :].repeat(H, 0) / .55 if velo == "sx" else (1 - np.linspace(0, 1, H)[:, None].repeat(W, 1)) / .62
    al = np.clip(1 - t, 0, 1) ** 1.1 * forza
    return Image.composite(Image.new("RGB", (W, H), colore), im, Image.fromarray((al * 255).astype("uint8")))


def scrivi(im, righe, ombra):
    """righe: (x, y della linea di base, testo, carattere, colore). Prima un'ombra morbida, poi il testo."""
    al = Image.new("L", im.size, 0)
    for x, y, t, c, _ in righe:
        ImageDraw.Draw(al).text((x, y), t, 255, c, "ls")
    al = al.filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(255, int(v * 1.3)))
    im = Image.composite(Image.new("RGB", im.size, ombra), im, al)
    for x, y, t, c, col in righe:
        ImageDraw.Draw(im).text((x, y), t, col, c, "ls")
    return im


nero, grasso, normale, corsivo = (lambda n: car("seguibl", n)), (lambda n: car("segoeuib", n)), (lambda n: car("seguisb", n)), (lambda n: car("georgiaz", n))
PROVE = {
    "1-sorriso": scrivi(fondo(853, 0, "sx", (58, 28, 6), .62),
                        [(56, 312, "The", nero(156), CREMA), (56, 450, "Swing", nero(156), CORALLO), (62, 524, SOTTO, normale(36), CREMA)], (50, 22, 4)),
    "2-volo": scrivi(fondo(902, 215, "giu", (44, 20, 4), .80),
                     [(56, 600, "The Swing", corsivo(168), CREMA), (66, 664, SOTTO, normale(42), CREMA)], (40, 18, 4)),
    "3-vento": scrivi(fondo(440, 0, "sx", (8, 44, 46), .66),
                      [(56, 300, "The", grasso(170), CREMA), (56, 450, "Swing", grasso(170), CREMA), (62, 524, SOTTO, normale(36), CREMA)], (6, 36, 38)),
    # scelta da Maurizio il 31/12/2026: la 3 con il carattere della 2 e senza sottotitolo
    "4-vento-corsivo": scrivi(fondo(440, 0, "sx", (8, 44, 46), .66), [(52, 345, "The", corsivo(166), CREMA), (52, 505, "Swing", corsivo(166), CREMA)], (6, 36, 38)),
}

if __name__ == "__main__":
    os.makedirs(DOVE, exist_ok=True)
    foglio = Image.new("RGB", (30 + 650 * len(PROVE), 700), "#f4f4f4")
    for i, (nome, im) in enumerate(PROVE.items()):
        im.save(f"{DOVE}/the-swing-miniatura-{nome}.jpg", quality=93, optimize=True)
        for largo, y in ((620, 30), (360, 420), (168, 420)):              # pagina, elenco, telefono
            m = im.resize((largo, largo * 9 // 16), Image.LANCZOS)
            d, k = ImageDraw.Draw(m), largo / 360
            d.rounded_rectangle((largo - 40 * k, m.height - 24 * k, largo - 6 * k, m.height - 6 * k), 4 * k, "black")
            d.text((largo - 23 * k, m.height - 15 * k), "1:05", "white", car("segoeuib", round(12 * k)), "mm")
            foglio.paste(m, (30 + i * 650 + (390 if largo == 168 else 0), y))
    foglio.save(f"{DOVE}/confronto.png")
