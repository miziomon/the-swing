"""Suoni provvisori dell'animatic, tutti da codice: vento, cigolio e due cicale. .venv/Scripts/python.exe src/suoni.py [uscita.wav]

Il cigolio segue l'angolo dell'altalena di taglio.py e il vento la stessa curva che piega l'erba. Risata e musica le porta Maurizio.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

import taglio as tg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
N = tg.FINE * SR // tg.FPS
t = np.arange(N) / SR
rng = np.random.default_rng(12)
fotogrammi = np.arange(1, tg.FINE + 1)
curva = lambda v: np.interp(t * tg.FPS + 1, fotogrammi, v)
banda = lambda x, a, b, n=2: sosfilt(butter(n, (a, b), "bandpass", fs=SR, output="sos"), x)
basso = lambda x, a, n=2: sosfilt(butter(n, a, fs=SR, output="sos"), x)


def lento(hz):
    """Variazione casuale lenta, media 0 e scarto 1."""
    x = basso(rng.normal(size=N + SR), hz)[SR:]
    return (x - x.mean()) / x.std()


def vento():
    """Rumore in tre bande: il fondo c'e' sempre, il fruscio delle foglie arriva con il soffio."""
    s = curva([tg.soffio(f) for f in fotogrammi])
    out = []
    for lato in range(2):
        fondo = banda(rng.normal(size=N), 90, 420) * (.5 + .5 * s) * (1 + .25 * lento(.4))
        soffio = banda(rng.normal(size=N), 300, 1100) * s ** 1.3 * (1 + .35 * lento(1.2))
        foglie = banda(rng.normal(size=N), 2200, 6500) * (.05 + s ** 1.6) * np.clip(1 + .6 * lento(5), 0, None)
        out.append(.9 * fondo + .9 * soffio + .22 * foglie)
    return np.array(out)


def cicale():
    """Due cicale lontane, una per lato: raffiche di schiocchi intorno ai 4-5 kHz. Con il soffio tacciono, e verso sera calano."""
    s = curva([tg.soffio(f) for f in fotogrammi])
    out = np.zeros((2, N))
    for lato, (nota, ritmo, strofa, inizio) in enumerate(((4300, 86, 5.2, .3), (5100, 97, 6.7, 2.6))):
        f = np.maximum(np.sin(2 * np.pi * ritmo * t + .5 * lento(3)), 0) ** 5
        voce = banda(rng.normal(size=N), nota - 500, nota + 500) + .06 * np.sin(2 * np.pi * nota * t)
        giro = ((t - inizio) % strofa) / strofa
        canto = np.clip(giro / .12, 0, 1) * np.clip((.78 - giro) / .16, 0, 1) * (t > inizio)
        v = voce * f * canto * np.clip(1.15 - 1.3 * s, 0, 1) * np.interp(t, (0, 22, 39, 46), (1, 1, .45, .3))
        out[lato] += .8 * v
        out[1 - lato] += .3 * v
    return out


def cigolio():
    """Attrito nelle bussole: suona quando l'altalena corre, due note diverse all'andata e al ritorno, muto ai punti estremi."""
    A = np.array([tg.angolo(f) for f in fotogrammi])
    stacchi = [a for (a, _), _ in tg.SCENE.values()]
    V = np.gradient(A)
    for a in stacchi[1:]:                                # allo stacco l'ampiezza salta: la velocita' no
        V[a - 2:a] = V[a - 3], V[min(a, len(V) - 1)]
    v = curva(V)
    forza = np.clip(np.abs(v) / 1.6, 0, 1) ** .7 * (np.abs(v) > .10)
    vicino = curva([dict(zip(tg.SCENE, (.5, 1, .45, .8, .8, .9, .8, 1, .8, 1, .8, .7, .65, .55)))[tg.scena(f)] for f in fotogrammi])
    nota = np.where(v > 0, 610, 760) * (1 + .10 * np.clip(np.abs(v) / 3, 0, 1)) * (1 + .02 * lento(4))
    nota = basso(nota - nota[0], 25) + nota[0]
    fase = 2 * np.pi * np.cumsum(nota) / SR
    # attacca e molla: tanti piccoli scatti invece di una nota continua
    scatti = .35 + .65 * np.maximum(np.sin(2 * np.pi * np.cumsum(23 + 16 * np.clip(np.abs(v), 0, 3)) / SR + lento(6)), 0) ** 2
    voce = sum(k * np.sin(m * fase + p) for m, k, p in ((1, 1, 0), (2.01, .55, 1), (3.02, .32, 2), (4.6, .16, .5))) + .25 * banda(rng.normal(size=N), 900, 3200) * 3
    s = voce * scatti * basso(forza, 12) * vicino * (1 + .3 * lento(1.5))
    corda = banda(rng.normal(size=N), 180, 700) * basso(forza, 12) * vicino
    return np.array([s, s]) * .5 + np.array([corda, corda]) * .8


def misura(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main(uscita):
    porta = lambda x, db: x * 10 ** ((db - misura(x)) / 20)
    pezzi = dict(vento=porta(vento(), -37), cicale=porta(cicale(), -49), cigolio=porta(cigolio(), -34))
    # la coda: il parco si spegne con l'immagine, sul nero resta l'altalena
    for k in ("vento", "cicale"):
        pezzi[k] *= np.interp(t, (0, .4, tg.BUIO[0] / 24, tg.BUIO[1] / 24 + .3), (0, 1, 1, 0))
    pezzi["cigolio"] *= np.interp(t, (tg.BUIO[0] / 24, tg.FINE / 24), (1, 0))
    mix = sum(pezzi.values())
    assert np.abs(mix).max() < .7                        # livelli fissi, scelti rispetto alla musica: niente rialzo automatico
    with wave.open(uscita, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix.T * 32767).astype("<i2").tobytes())
    print(uscita, f"{N / SR:.2f} s, picco {20 * np.log10(np.abs(mix).max()):.1f} dB, media {misura(mix):.1f} dB")
    return pezzi, mix


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/bozze/suoni-provvisori.wav")
