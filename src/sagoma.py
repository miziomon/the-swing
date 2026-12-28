"""Sagoma di prova: un manichino alto 1,10 m (4 teste) seduto sull'altalena, per controllare le inquadrature.

Serve solo alla verifica e non entra nel film. Uso:
    bash src/gpu.sh src/lookdev_parco.py laterale_giorno --sagoma      # una bozza per posa
    python src/sagoma.py                                               # foglio render/parco/sagoma_laterale.jpg e sagoma_finale.jpg
"""
import math
import os

import numpy as np

# gradi del perno: positivo = indietro (+Y), negativo = avanti (-Y, dove guarda il bambino)
POSE = (0, 8, -8, 22, -22)
POSE_ORO = (0, 22, -22, 40, -40)          # il volo arriva piu' in alto
CARTELLA = "render/parco/sagoma"

# posa -> (inclinazione del busto in avanti, ginocchio: angolo della tibia in avanti rispetto alla verticale), in gradi:
# andando avanti si sdraia e distende le gambe, tornando indietro si raccoglie
_CORPO = {0: (0, 8), 8: (4, -6), -8: (-7, 28), 22: (12, -30), -22: (-20, 62), 40: (18, -38), -40: (-28, 72)}


def scheletro(gradi):
    """Articolazioni nel riferimento dell'altalena a riposo: dizionario nome -> (x, y, z). Avanti e' -Y."""
    lean, tibia = (math.radians(a) for a in _CORPO[gradi])
    su = np.array([0, -math.sin(lean), math.cos(lean)])
    bacino = np.array([0, 0.02, 0.42 + 0.075])
    spalle, testa = bacino + su * 0.235, bacino + su * 0.425
    p = dict(bacino=bacino, spalle=spalle, testa=testa)
    for n, s in (("sx", -1), ("dx", 1)):
        anca = bacino + (s * 0.06, -0.02, -0.012)
        gin = anca + (s * 0.01, -0.215, 0.004)
        cav = gin + np.array([0, -math.sin(tibia), -math.cos(tibia)]) * 0.215
        piede = cav + np.array([0, -math.cos(tibia), math.sin(tibia)]) * 0.10
        spa = spalle + (s * 0.115, 0, -0.01)
        mano = np.array([s * 0.26, 0.0, spalle[2] + 0.06])
        gom = (spa + mano) / 2 + (s * 0.03, 0.03, -0.09)
        p.update({f"anca_{n}": anca, f"ginocchio_{n}": gin, f"caviglia_{n}": cav, f"piede_{n}": piede,
                  f"spalla_{n}": spa, f"gomito_{n}": gom, f"mano_{n}": mano})
    return p


def costruisci(perno, gradi):
    """Manichino a capsule figlio del perno: ruota con l'altalena. Colori vicini a quelli di Leonardo."""
    from bl import principled
    from natura import Maglia, tubo
    p = scheletro(gradi)
    M = Maglia()

    def capsula(a, b, ra, rb, mat):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        t = np.linspace(0, math.pi / 2, 8)
        P = np.concatenate([a - d * (ra * np.cos(t))[:, None], b + d * (rb * np.sin(t))[:, None]])
        V, F, *_ = tubo(P, np.maximum(np.r_[ra * np.sin(t), rb * np.cos(t)], 1e-4), 24)
        M.aggiungi(V, F, mat)

    su = (p["testa"] - p["bacino"]) / np.linalg.norm(p["testa"] - p["bacino"])
    capsula(p["bacino"], p["spalle"] - su * 0.045, 0.092, 0.088, 0)
    capsula(p["spalle"], p["testa"], 0.035, 0.035, 1)
    capsula(p["testa"] - su * 0.012, p["testa"] + su * 0.012, 0.125, 0.125, 1)
    capsula(p["testa"] + su * 0.03 + (0, 0.022, 0), p["testa"] + su * 0.05 + (0, 0.02, 0), 0.138, 0.13, 2)       # massa dei ricci
    for n in ("sx", "dx"):
        capsula(p[f"spalla_{n}"], p[f"gomito_{n}"], 0.034, 0.030, 0)
        capsula(p[f"gomito_{n}"], p[f"mano_{n}"], 0.028, 0.024, 1)
        capsula(p[f"mano_{n}"] - (0, 0, 0.02), p[f"mano_{n}"] + (0, 0, 0.02), 0.027, 0.027, 1)
        capsula(p[f"anca_{n}"], p[f"ginocchio_{n}"], 0.055, 0.044, 3)
        capsula(p[f"ginocchio_{n}"], p[f"caviglia_{n}"], 0.040, 0.030, 1)
        capsula(p[f"caviglia_{n}"], p[f"piede_{n}"], 0.036, 0.034, 4)
    mats = [principled(f"Sagoma {i}", c, Roughness=0.8) for i, c in enumerate(("#7f9f86", "#e8b697", "#2a1a14", "#c9ad82", "#4f6f9f"))]
    ob = M.oggetto("Sagoma", mats)
    ob.parent = perno
    ob.location = (0, 0, -perno.location.z)
    return ob


def distanze(gradi, pos, mira):
    """Spazio libero sullo schermo, in metri sul piano dell'altalena, fra testa e busto e tutti e quattro i montanti.

    Ritorna (testa, busto): negativo = si sovrappongono.
    """
    import altalena
    pos, mira = np.asarray(pos, float), np.asarray(mira, float)
    d = (mira - pos) / np.linalg.norm(mira - pos)
    r = np.cross(d, (0, 0, 1.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    D = np.linalg.norm(pos[:2])
    proietta = lambda q: (np.array([(q - pos) @ r, (q - pos) @ u]) * D / ((q - pos) @ d), D / ((q - pos) @ d))
    p, a = scheletro(gradi), math.radians(gradi)

    def mondo(q):
        z = q[2] - altalena.PERNO_Z
        return np.array([q[0], q[1] * math.cos(a) - z * math.sin(a), altalena.PERNO_Z + q[1] * math.sin(a) + z * math.cos(a)])

    def libero(q, raggio):
        c, k = proietta(mondo(q))
        m = 9.0
        # facce interna ed esterna di ogni montante: larghi 9 cm in x e 11,2 di taglio
        for x in (l * altalena.MONTANTE_X + e for l in (-1, 1) for e in (-0.045, 0.045)):
            for s in (-1, 1):
                A, ka = proietta(np.array([x, 0, altalena.CIMA_Z]))
                B, _ = proietta(np.array([x, s * altalena.PIEDE_Y, 0.0]))
                t = np.clip((c - A) @ (B - A) / ((B - A) @ (B - A)), 0, 1)
                m = min(m, np.linalg.norm(c - A - t * (B - A)) - raggio * k - 0.056 * ka)
        return m
    busto = [p["bacino"] + (p["spalle"] - p["bacino"]) * t for t in (0, 0.33, 0.66, 0.85)]
    return libero(p["testa"] + (0, 0.01, 0.02), 0.145), min(libero(q, 0.092) for q in busto)


def _foglio(nome_file, viste, pose):
    from PIL import Image, ImageDraw, ImageFont
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), CARTELLA)
    if not all(os.path.exists(os.path.join(base, f"{v}_+0.png")) for v, _ in viste):
        return
    w, h, riga = 800, 335, 34
    foglio = Image.new("RGB", (w * len(viste), (h + riga) * len(pose)), "#1c1f1e")
    d = ImageDraw.Draw(foglio)
    f = ImageFont.load_default(20)
    for c, (v, nome) in enumerate(viste):
        for i, g in enumerate(pose):
            im = Image.open(os.path.join(base, f"{v}_{g:+d}.png")).convert("RGB").resize((w, h))
            foglio.paste(im, (c * w, i * (h + riga) + riga))
            d.text((c * w + 12, i * (h + riga) + 5), f"{v} ({nome}), {g:+d} gradi", "#f0ece0", f)
    foglio.save(os.path.join(os.path.dirname(base), nome_file), quality=90)


if __name__ == "__main__":
    _foglio("sagoma_laterale.jpg", (("laterale_giorno", "scena 3"), ("laterale_ritmo", "scena 5b")), POSE)
    _foglio("sagoma_finale.jpg", (("largo_oro", "scena 7"),), POSE_ORO)
