"""Suoni del parco, da registrazioni CC0 di Freesound scelte da Maurizio (musica/suoni/): vento, cigolio e cicale. .venv/Scripts/python.exe src/suoni.py [uscita.wav]

Il cigolio segue l'angolo dell'altalena di taglio.py e il vento la stessa curva che piega l'erba. Risata e musica le porta Maurizio.
"""
import glob
import os
import subprocess
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

import taglio as tg

VENTO, CIGOLIO, CICALE = "vento-6", "cigolio-3", "cicale-2"
PRESA = 227                                              # fotogramma in cui la mano si chiude (cammino.mano)
VENTO_DA = 20.0                                          # secondo da cui parte la registrazione del vento
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
N = tg.FINE * SR // tg.FPS
t = np.arange(N) / SR
rng = np.random.default_rng(12)
fotogrammi = np.arange(1, tg.FINE + 1)
curva = lambda v: np.interp(t * tg.FPS + 1, fotogrammi, v)
basso = lambda x, a, n=2: sosfilt(butter(n, a, fs=SR, output="sos"), x)


def leggi(nome, da=0.0):
    """Una registrazione di musica/suoni/ dal secondo `da`: due canali a 48 kHz."""
    file = glob.glob(f"{ROOT}/musica/suoni/{nome}_*.mp3")
    assert len(file) == 1, f"{nome}: {file}"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(da), "-i", file[0], "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).T.astype(float)


def vento():
    """Quasi niente fra una folata e l'altra. Le due grandi sono quelle che si vedono (taglio.soffio); in mezzo qualche respiro piu'
    piccolo: secondo del colmo, forza, secondi per salire e per scendere."""
    s = curva([tg.soffio(f) for f in fotogrammi])
    for quando, forza, su, giu in ((9.2, .34, 1.4, 2.2), (13.4, .22, 1.0, 1.6), (25.6, .30, 1.5, 2.4), (31.4, .26, 1.2, 2.0), (37.0, .48, 1.6, 2.6), (42.6, .30, 1.4, 2.4)):
        s = np.maximum(s, forza * np.exp(-((t - quando) / np.where(t < quando, su, giu)) ** 2))
    x = sosfilt(butter(4, 120, "highpass", fs=SR, output="sos"), leggi(VENTO, VENTO_DA)[:, :N])
    assert x.shape[1] == N
    # la registrazione ha gia' le sue folate, non dove servono a noi: si spianano a meta'
    forza = np.sqrt(basso((x ** 2).mean(0), .5).clip(1e-9))
    x = x / np.maximum(forza, .3 * forza.mean()) ** .6
    return basso(x, 1800) * (.10 + .5 * s) + x * (.03 + .97 * s ** 1.3)      # salendo il fruscio si fa piu' chiaro


def cicale():
    """Fra 96 e 127 s la registrazione e' regolare: quel tratto si ripete, con una dissolvenza di 2 s. Sotto i 250 Hz c'e' solo rombo.
    Con il soffio tacciono, e verso sera calano."""
    s = curva([tg.soffio(f) for f in fotogrammi])
    giro, unione = leggi(CICALE, 96)[:, :31 * SR], 2 * SR
    sale = np.sqrt(np.linspace(0, 1, unione))
    x = np.zeros((2, 2 * giro.shape[1] - unione))
    x[:, :giro.shape[1]] = giro
    x[:, giro.shape[1] - unione:giro.shape[1]] *= sale[::-1]
    giro[:, :unione] *= sale
    x[:, -giro.shape[1]:] += giro
    x = x[:, :N]
    x = sosfilt(butter(4, 250, "highpass", fs=SR, output="sos"), x)
    return x * np.clip(1.1 - .7 * s, 0, 1) * np.interp(t, (0, 22, 39, 46), (1, 1, .55, .4))


def cigolio():
    """La registrazione ha due voci, una per l'andata e una per il ritorno: si tagliano e si posano una per una fra un punto estremo e
    l'altro dell'altalena. Ampiezza maggiore = piu' forte; ogni volta l'intonazione cambia appena, altrimenti si sente la ripetizione."""
    A = np.array([tg.angolo(f, tg.montata(f)) for f in fotogrammi])
    x = sosfilt(butter(2, 160, "highpass", fs=SR, output="sos"), leggi(CIGOLIO)).mean(0)
    voci = [x[round(a * SR):round(b * SR)] for a, b in ((.18, 1.12), (1.40, 2.36))]
    vicino = dict(zip(tg.SCENE, (.5, 1, .45, .8, .8, .9, .8, 1, .8, 1, .65, .7, .65, .55)))
    out, meta = np.zeros((2, N)), tg.T // 2
    V = np.sign(np.diff(A))
    estremi = [f for f in range(3, tg.FINE - 8) if V[f - 1] and V[f - 2] and V[f - 1] != V[f - 2]]      # dove l'altalena si gira
    estremi = [f for i, f in enumerate(estremi) if not i or f - estremi[i - 1] > meta // 2]
    for f in estremi:
        ampia = np.abs(A[f - 1:f + meta]).max()
        corsa = A[min(f + meta, tg.FINE) - 1] - A[f - 1]
        if ampia < .8:
            continue
        v = voci[0 if corsa > 0 else 1]
        passo = rng.uniform(.96, 1.05)
        v = np.interp(np.arange(0, len(v) - 1, passo), np.arange(len(v)), v)
        v *= np.interp(np.arange(len(v)) / SR, (0, .03, len(v) / SR - .05, len(v) / SR), (0, 1, 1, 0))
        k = round((f / tg.FPS + .14) * SR)
        v = v[:N - k] * vicino[tg.montata(min(f + 8, tg.FINE))] * min(ampia / 22, 1) ** .7 * rng.uniform(.85, 1.1)
        lato = .5 + (.08 if corsa > 0 else -.08)
        out[0, k:k + len(v)] += v * 2 * (1 - lato)
        out[1, k:k + len(v)] += v * 2 * lato
    tetto = 6 * out.std()                                 # gli schiocchi della registrazione sono secchi: si arrotondano
    return tetto * np.tanh(out / tetto)


def presa():
    """Le dita che si chiudono sulla corda: un quarto di secondo del fruscio vero, stretto sui medi e a piccoli strappi."""
    n, out = round(.26 * SR), np.zeros((2, N))
    x = sosfilt(butter(2, (350, 3200), "bandpass", fs=SR, output="sos"), leggi(VENTO, 31.0)[:, :n])
    u = np.arange(n) / SR
    strappi = .35 + .65 * np.abs(np.sin(2 * np.pi * (26 * u - 30 * u ** 2)))
    k = round((PRESA - 1) / tg.FPS * SR)
    out[:, k:k + n] = x / np.abs(x).max() * strappi * np.interp(u, (0, .03, .09, .26), (0, 1, .7, 0))
    return out


def misura(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main(uscita):
    porta = lambda x, db: x * 10 ** ((db - misura(x)) / 20)
    pezzi = dict(vento=porta(vento(), -39), cicale=porta(cicale(), -46), cigolio=porta(cigolio(), -39), presa=presa() * .05)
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
