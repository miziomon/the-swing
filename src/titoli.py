"""Titoli di coda, in inglese: scorrono dal basso fino a uscire, poi nero pieno. Li usa animatic_video.py.

Prova: .venv/Scripts/python.exe src/titoli.py  (in render/titoli/ la striscia intera e qualche fotogramma)
Ci va solo quello che e' davvero servito a questo film: licenze in docs/RIFERIMENTI.md.
"""
import functools
import os

from PIL import Image, ImageDraw, ImageFont

FPS, W = 24, 1920
PASSO = 5                                                # pixel per fotogramma, interi: il testo non trema
NERO = 24                                                # fotogrammi di nero pieno alla fine
FONDO, CHIARO, TENUE = "#000000", "#f3ece2", "#a3958a"
TITOLO = "The Swing"
VOCI = [
    ("Story and direction", ["Maurizio Pelizzone"]),
    ("Code, models, lighting and sound edit", ["Claude (Anthropic)"]),
    ("Music", ["“Playground Swing”", "generated with Lyria 4 (Google)"]),
    ("Laughter", ["“Boy Giggling, Playful Laugh”", "by virtualzero, from Pixabay"]),
    ("Park sounds", ["Danjocross (wind), kvgarlic (cicadas)", "DanielVega (swing), from Freesound"]),
    ("Concept art", ["Nano Banana (Google)"]),
    ("3D graphics", ["Blender 5.2 and Cycles", "Intel Open Image Denoise"]),
    ("Libraries", ["Python, NumPy, SciPy, Pillow"]),
    ("Editing", ["FFmpeg"]),
    ("Inspired by", ["“Keep Warm” by awesomeguy2323"]),
    ("Source code", ["github.com/miziomon/leonardo_altalena"]),
]
carattere = functools.cache(lambda nome, n: ImageFont.truetype(f"{nome}.ttf", n))


@functools.cache
def striscia():
    """Tutto il testo in una sola immagine alta."""
    im = Image.new("RGB", (W, 3000), FONDO)
    d = ImageDraw.Draw(im)
    d.text((W // 2, 60), TITOLO, CHIARO, carattere("georgiai", 84), "mm")
    y = 190
    for ruolo, righe in VOCI:                            # come al cinema: ruolo a destra del suo lato, nome a sinistra del suo
        d.text((W // 2 - 28, y), ruolo, TENUE, carattere("segoeui", 34), "rs")
        for r in righe:
            d.text((W // 2 + 28, y), r, CHIARO, carattere("segoeui", 38), "ls")
            y += 50
        y += 34
    return im.crop((0, 0, W, y))


def durata(alto):
    """Fotogrammi in tutto, per un quadro alto `alto`."""
    return -(-(alto + striscia().height) // PASSO) + NERO


def quadro(i, alto):
    """Fotogramma i, da 0."""
    out = Image.new("RGB", (W, alto), FONDO)
    out.paste(striscia(), (0, alto - PASSO * i))
    return out


if __name__ == "__main__":
    dove = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", "titoli")
    os.makedirs(dove, exist_ok=True)
    n = durata(1080)
    print(n, "fotogrammi", round(n / FPS, 1), "s; striscia", striscia().size)
    foglio = Image.new("RGB", (1440, 1080))
    for j, i in enumerate((60, 150, 240, 330, n - NERO - 40, n - 1)):
        foglio.paste(quadro(i, 1080).resize((720, 405)).crop((0, 22, 720, 382)), (j % 2 * 720, j // 2 * 360))
    foglio.save(f"{dove}/foglio.png")
