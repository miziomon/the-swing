"""Monta l'animatic: .venv/Scripts/python.exe src/animatic_video.py [uscita.mp4]

Pose di render/animatic/ dove ci sono, altrimenti la tavola in corso. Senza audio. Sotto l'immagine: scena, azione, tempo.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

import tavole as tv
from storyboard_pdf import ROOT, file_immagine

W, H, A = 1920, 1080, 804
FONDO, CHIARO, TENUE, CORALLO = "#1d1815", "#f3ece2", "#a3958a", "#e8694a"
carattere = lambda n, grassetto=False: ImageFont.truetype("segoeuib.ttf" if grassetto else "segoeui.ttf", n)


def immagine(f):
    """Percorso da mostrare al fotogramma f."""
    a = tv.SCENE[tv.scena(f)]["f"][0]
    pose = [k for k in range(f, a - 1, -1) if os.path.exists(f"{ROOT}/render/animatic/{k:03d}.png")]
    if pose:
        return f"{ROOT}/render/animatic/{pose[0]:03d}.png"
    return file_immagine(tavola(f))


def tavola(f):
    """L'ultima tavola cominciata; prima della prima di una scena vale gia' quella."""
    s = [t for t in tv.TAVOLE if tv.scena(t["f"]) == tv.scena(f)]
    return next((t for t in reversed(s) if t["f"] <= f), s[0])


def didascalia(f):
    """Dove la posa si muove il testo e' quello della tavola piu' vicina, cosi' non resta indietro; nella scena 2 segue gli stacchi."""
    if tv.scena(f) == "2":
        return tavola(f)
    return min((t for t in tv.TAVOLE if tv.scena(t["f"]) == tv.scena(f)), key=lambda t: abs(t["f"] - f))


def a_capo(d, testo, font, largo):
    righe, riga = [], ""
    for p in testo.split():
        if riga and d.textlength(f"{riga} {p}", font) > largo:
            righe.append(riga)
            riga = p
        else:
            riga = f"{riga} {p}".strip()
    return righe + [riga]


def quadro(f):
    s, t = tv.SCENE[tv.scena(f)], didascalia(f)
    im = Image.new("RGB", (W, H), FONDO)
    im.paste(Image.open(immagine(f)).convert("RGB").resize((W, A), Image.LANCZOS), (0, 0))
    d = ImageDraw.Draw(im)
    for q in tv.SCENE.values():                          # barra del tempo, una tacca per scena
        x1, x2 = ((q["f"][0] - 1) / tv.FINE * W, q["f"][1] / tv.FINE * W)
        d.rectangle((x1 + 2, A + 10, x2 - 2, A + 17), "#4a3f38")
        d.rectangle((x1 + 2, A + 10, max(x1 + 2, min(x2 - 2, f / tv.FINE * W)), A + 17), CORALLO if f >= q["f"][0] else "#4a3f38")
    d.text((60, A + 46), t["n"], CORALLO, carattere(64, True))
    d.text((230, A + 48), t["titolo"], CHIARO, carattere(38, True))
    for i, r in enumerate(a_capo(d, t["azione"], carattere(29), 1230)):
        d.text((230, A + 104 + 40 * i), r, CHIARO, carattere(29))
    d.text((W - 60, A + 46), f"{(f - 1) / tv.FPS:.1f}".replace(".", ",") + " s", CHIARO, carattere(54, True), "ra")
    d.text((W - 60, A + 118), f"fotogramma {f} di {tv.FINE}", TENUE, carattere(25), "ra")
    d.text((W - 60, A + 154), f"scena {tv.scena(f)}: {s['titolo'].lower()}", TENUE, carattere(25), "ra")
    d.text((W - 60, H - 48), "animatic, non è l'animazione", TENUE, carattere(22), "ra")
    return im


if __name__ == "__main__":
    uscita = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/bozze/animatic-leonardo-altalena.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(tv.FPS), "-i", "-", "-an",
                          "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", uscita], stdin=subprocess.PIPE)
    for f in range(1, tv.FINE + 1):
        p.stdin.write(quadro(f).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg non riuscito")
    print(uscita, round(os.path.getsize(uscita) / 1e6, 1), "MB")
