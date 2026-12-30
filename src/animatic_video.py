"""Monta l'animatic: .venv/Scripts/python.exe src/animatic_video.py [cartella delle pose [uscita.mp4 [da a]]]

Pose di render/animatic3/. In coda i titoli di titoli.py. Audio: la musica scelta in musica.py e i suoni di suoni.py. Sotto l'immagine: scena, azione, tempo. Se manca una posa si ferma.
Con la parola film in fondo monta il film vero: solo l'immagine, 1920x804, e i titoli.
Con da e a (fotogrammi) monta solo quel tratto, senza titoli: e' la prova di movimento, con le pose di movimento.py.
"""
import functools
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

import musica
import taglio as tg
import titoli

ROOT = musica.ROOT
FILM = sys.argv[-1] == "film"
if FILM:
    sys.argv.pop()
POSE = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/render/animatic3"
DA, FINO = (int(x) for x in sys.argv[3:5]) if len(sys.argv) > 4 else (1, tg.FINE)
PROVA = len(sys.argv) > 4
W, H, A = 1920, 804 if FILM else 1080, 804
FONDO, CHIARO, TENUE, CORALLO, SPENTO = "#1d1815", "#f3ece2", "#a3958a", "#e8694a", "#4a3f38"
CALDO = {"5a": (0, .8), "5b": (.55, 1)}                    # quanta luce d'arrivo a inizio e fine scena: allo stacco i due cieli combaciano
carattere = functools.cache(lambda n, grassetto=False: ImageFont.truetype("segoeuib.ttf" if grassetto else "segoeui.ttf", n))


@functools.lru_cache(4)
def posa(f, s=None):
    """File dell'ultima posa resa nella stessa scena. Con `s` si puo' chiedere una scena poco prima o poco dopo i suoi limiti."""
    s = s or tg.montata(f)
    a, b = tg.SCENE[s][0]
    nome = lambda k: f"{k:04d}" if a <= k <= b else f"oltre/{s}-{k:04d}"
    k = next((k for k in range(f, a - 9, -1) if os.path.exists(f"{POSE}/{nome(k)}.png")), None)
    if k is None or f - k > 3 and f <= tg.BUIO[1]:
        raise SystemExit(f"manca la posa del fotogramma {f} della scena {s}")
    return s, k, nome(k)


@functools.lru_cache(4)
def immagine(posa):
    s, k, nome = posa
    im = Image.open(f"{POSE}/{nome}.png").convert("RGB")
    if s in ("5a", "5b") and "/" not in nome and not PROVA:              # la luce si scalda senza stacchi: stessa posa resa con due luci
        (a, b), _ = tg.SCENE[s]
        x, y = CALDO[s]
        im = Image.blend(im, Image.open(f"{POSE}/calda/{k:04d}.png").convert("RGB"), x + (y - x) * (k - a) / (b - a))
    return im.resize((W, A), Image.LANCZOS)


def inquadratura(f):
    """L'immagine del fotogramma f, con le dissolvenze di taglio.py."""
    for entra, esce in tg.DISSOLVENZE.items():
        a = tg.STACCHI.get(entra, tg.SCENE[entra][0][0])
        if -tg.META <= f - a < tg.META:
            return Image.blend(immagine(posa(f, esce)), immagine(posa(f, entra)), (f - a + tg.META + .5) / (2 * tg.META))
    return immagine(posa(f))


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
    _, sigla, titolo, azione = [t for t in tg.TAVOLE if t[0] <= f][-1]
    im = Image.new("RGB", (W, H), FONDO)
    luce = 1 - tg.tratto(f, *tg.BUIO)
    if FILM:
        return inquadratura(f).point(lambda v: v * luce) if luce < 1 else inquadratura(f)
    im.paste(inquadratura(f).point(lambda v: v * luce) if luce < 1 else inquadratura(f), (0, 0))
    d = ImageDraw.Draw(im)
    for (a, b), _ in tg.SCENE.values():                  # barra del tempo, una tacca per scena
        x1, x2 = (a - 1) / tg.FINE * W, b / tg.FINE * W
        d.rectangle((x1 + 2, A + 10, x2 - 2, A + 17), SPENTO)
        if f >= a:
            d.rectangle((x1 + 2, A + 10, max(x1 + 2, min(x2 - 2, f / tg.FINE * W)), A + 17), CORALLO)
    d.text((60, A + 46), sigla, CORALLO, carattere(64, True))
    d.text((230, A + 48), titolo, CHIARO, carattere(38, True))
    for i, r in enumerate(a_capo(d, azione, carattere(29), 1230)):
        d.text((230, A + 104 + 40 * i), r, CHIARO, carattere(29))
    d.text((W - 60, A + 46), f"{(f - 1) / tg.FPS:.1f}".replace(".", ",") + " s", CHIARO, carattere(54, True), "ra")
    d.text((W - 60, A + 118), f"fotogramma {f} di {tg.FINE}", TENUE, carattere(25), "ra")
    d.text((W - 60, H - 88), "prova di movimento, 24 pose al secondo" if PROVA else "animatic, non è l'animazione", TENUE, carattere(22), "ra")
    d.text((W - 60, H - 54), "colori piatti, senza trame" if PROVA else "audio di prova", TENUE, carattere(22), "ra")
    return im


if __name__ == "__main__":
    uscita = sys.argv[2] if len(sys.argv) > 2 else f"{ROOT}/bozze/animatic-v3-the-swing.mp4"
    traccia = musica.mescola(f"{ROOT}/render/musica/film.wav", coda=0 if PROVA else titoli.durata(H) / tg.FPS)
    for f in range(DA, FINO + 1):
        inquadratura(f) if any(abs(f - tg.SCENE[k][0][0]) <= tg.META for k in tg.DISSOLVENZE) else posa(f)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(tg.FPS), "-i", "-", *(["-ss", str((DA - 1) / tg.FPS), "-t", str((FINO - DA + 1) / tg.FPS)] if PROVA else []), "-i", traccia,
                          # nel film un filo di grana: nei cieli sfumati la compressione farebbe le bande. Colori dichiarati bt709: senza, i lettori li indovinano e virano i verdi
                          *(["-vf", "scale=out_color_matrix=bt709:out_range=tv,noise=alls=2:allf=t", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-crf", "18", "-preset", "slow"] if FILM else ["-crf", "19", "-preset", "medium"]), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", uscita], stdin=subprocess.PIPE)
    for f in range(DA, FINO + 1):
        p.stdin.write(quadro(f).tobytes())
    for i in range(0 if PROVA else titoli.durata(H)):
        p.stdin.write(titoli.quadro(i, H).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg non riuscito")
    print(uscita, round(os.path.getsize(uscita) / 1e6, 1), "MB")
