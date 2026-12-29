"""Titoli di coda: scorrono dal basso, l'ultima riga si ferma al centro e sfuma. Li usa animatic_video.py.

Prova: .venv/Scripts/python.exe src/titoli.py  (in render/titoli/ la striscia intera e qualche fotogramma)
Ci va solo quello che e' davvero servito a questo film: licenze in docs/RIFERIMENTI.md.
"""
import functools
import os

from PIL import Image, ImageDraw, ImageFont

FPS, W = 24, 1920
PASSO = 5                                                # pixel per fotogramma, interi: il testo non trema
FERMA, SFUMA = 30, 22                                    # l'ultima riga: fotogrammi da ferma, poi quelli della dissolvenza
FONDO, CHIARO, TENUE, CORALLO = "#0c0a09", "#f3ece2", "#a3958a", "#e8694a"
TITOLO, FINALE = "Leonardo e l’altalena", "Grazie per aver guardato"
VOCI = [
    ("Idea e regia", ["Maurizio Pelizzone"]),
    ("Codice, modelli, luci e suoni", ["Claude (Anthropic)"]),
    ("Musica", ["«Playground Swing»", "generata con Lyria 4 (Google)"]),
    ("Risata", ["«Boy Giggling, Playful Laugh»", "di virtualzero, da Pixabay"]),
    ("Studi preparatori", ["Nano Banana (Google)"]),
    ("Grafica 3D", ["Blender 5.2 e Cycles", "Intel Open Image Denoise"]),
    ("Librerie", ["Python, NumPy, SciPy, Pillow"]),
    ("Montaggio", ["FFmpeg"]),
    ("Ispirato a", ["«Keep Warm» di awesomeguy2323"]),
]
carattere = functools.cache(lambda nome, n: ImageFont.truetype(f"{nome}.ttf", n))


@functools.cache
def striscia():
    """Tutto il testo in una sola immagine alta; restituisce anche il centro dell'ultima riga."""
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
    y += 260
    d.text((W // 2, y), FINALE, CORALLO, carattere("georgiai", 58), "mm")
    return im.crop((0, 0, W, y + 60)), y


def durata(alto):
    """Fotogrammi in tutto, per un quadro alto `alto`."""
    return (alto // 2 + striscia()[1]) // PASSO + FERMA + SFUMA


def quadro(i, alto):
    """Fotogramma i, da 0."""
    im, ultima = striscia()
    out = Image.new("RGB", (W, alto), FONDO)
    out.paste(im, (0, max(alto - PASSO * i, alto // 2 - ultima)))
    luce = min(1, (durata(alto) - 1 - i) / SFUMA)
    return out.point(lambda v: int(v * luce)) if luce < 1 else out


if __name__ == "__main__":
    dove = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "render", "titoli")
    os.makedirs(dove, exist_ok=True)
    n = durata(1080)
    print(n, "fotogrammi", round(n / FPS, 1), "s; striscia", striscia()[0].size)
    foglio = Image.new("RGB", (1440, 1080))
    for j, i in enumerate((60, 150, 240, 330, n - SFUMA - 1, n - 8)):
        foglio.paste(quadro(i, 1080).resize((720, 405)).crop((0, 22, 720, 382)), (j % 2 * 720, j // 2 * 360))
    foglio.save(f"{dove}/foglio.png")
