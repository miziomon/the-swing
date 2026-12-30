"""Prove di musica con Lyria 4 (OpenRouter, 0,10 $ l'una): .venv/Scripts/python.exe src/musica.py A B

In musica/: il brano com'e' arrivato, con accanto un .json (prompt, costo). animatic_video.py usa `mescola` per metterlo sotto al film.
Senza argomenti unisce solo la prova scelta ai suoni, in render/musica/, senza chiamare Lyria.
"""
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import wave

import numpy as np

import suoni
import taglio as tg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHIAVE = os.path.join(ROOT, "..", "..", "credenzials", "openrouter", ".env")

# i secondi vengono da taglio.py; una misura di tre quarti a 63,5 battute dura quanto un'oscillazione dell'altalena (2,83 s)
COMUNE = """Instrumental only, no vocals, no humming, no choir. Original melody. Total length about 52 seconds, do not make it longer than 60.
Time signature 3/4, a gentle lilting waltz like a playground swing going back and forth. Tempo {bpm}, steady from 0:17 to the end.
Major key, sunny afternoon in a park, childhood wonder, innocent and hopeful, never sad for long, never epic.
Close, dry, natural recording with audible fingers on the strings. Leave space: birds, wind and a child's laugh will be added on top.

[0:00 - 0:05] Almost nothing: one or two soft open harmonics, a lot of air.
[0:05 - 0:12] The main theme appears, small and curious, single notes.
[0:12 - 0:17] It hesitates: broken, hesitant phrases, then it stops on an unresolved chord and falls almost silent at 0:16.
[0:17 - 0:25] The opening theme comes back quietly, now with a slow swaying pulse.
[0:25 - 0:33] The rhythm locks in: a steady picking pattern starts and grows bar by bar.
[0:33 - 0:36] Lift, one held breath.
[0:36 - 0:44] The fullest and happiest moment, the theme played openly.
[0:44 - 0:52] It thins out again to a solo guitar, slows slightly, and ends on a warm final chord left to ring."""
PROVE = {
    "A": "Intimate acoustic folk for a short animated film. One single steel-string acoustic guitar, fingerpicked, nothing else for the whole piece.\n" + COMUNE.format(bpm="63.5 BPM"),
    "B": "Warm indie folk for a short animated film, led by a strummed and fingerpicked steel-string acoustic guitar. From 0:25 add upright bass and a light mandolin, "
         "at 0:36 add soft brushed percussion and a few quiet handclaps. At 0:44 everything but the guitar drops out.\n" + COMUNE.format(bpm="127 BPM (one bar of 3/4 every 1.42 seconds)"),
}

# secondi del brano in cui riattacca dopo la pausa: devono cadere sullo stacco del volo
RIPRESA = {"A": 36.00, "B": 37.20}
CODA_DA = 34.3                                           # sotto i titoli: da qui alla fine naturale del brano B sono 17,5 secondi
SCELTA = "B"                                             # di Maurizio, 29/12/2026


RISATA = f"{ROOT}/musica/risata/virtualzero-boy-giggling-playful-laugh-hd-379353.mp3"
RISATA_DA = 35.5                                         # il primo scoppio parte un attimo prima dello stacco sul volo


def leggi(file, da=0.0):
    """Audio stereo a 48 kHz, lungo quanto il film: quello che manca e' silenzio."""
    grezzo = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{da:.3f}", "-i", file, "-ac", "2", "-ar", str(suoni.SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(grezzo, np.float32).reshape(-1, 2).T[:, :suoni.N].astype(float)
    return np.pad(x, ((0, 0), (0, suoni.N - x.shape[1])))


def risata():
    """Vicina durante il volo, poi si allontana con la camera: piu' piano e piu' chiusa."""
    x = leggi(RISATA)
    x *= np.interp(suoni.t, (0, .1, 5.45, 5.6), (0, 1, 1, 0))      # dopo c'e' solo il respiro della registrazione
    x = np.roll(x, round(RISATA_DA * suoni.SR), axis=1)
    via = (tg.SCENE["8"][0][0] - 1) / tg.FPS
    lontana = np.interp(suoni.t, (via - .1, via + 1.8), (0, 1))
    return x * (1 - lontana) + suoni.basso(x, 2200) * lontana * .4


def mescola(uscita, nome=SCELTA, coda=0):
    """Brano tagliato alla durata del film piu' risata, vento, cigolio e cicale. Coda: secondi di titoli, col vero finale del brano."""
    volo = (tg.SCENE["7"][0][0] - 1) / tg.FPS
    m = leggi(f"{ROOT}/musica/lyria-{nome}.mp3", RIPRESA[nome] - volo)
    s = lambda f: (f - 1) / tg.FPS
    # entra piano, si fa da parte per il sospiro e per tutto il soffio (risale quando lui si guarda le gambe), se ne va con l'immagine: sul nero resta l'altalena
    m *= np.interp(suoni.t, (0, 1.5, 15.2, 16.0, 18.8, 20.0, s(tg.BUIO[0]), s(tg.BUIO[1]) + .4), (0, 1, 1, .5, .5, 1, 1, 0))
    m *= np.interp(suoni.t, (RISATA_DA, RISATA_DA + .5, 40.2, 41.5), (1, .6, .6, 1))      # sotto la risata
    mix = m * 10 ** (-7 / 20) + risata() * 1.6 * 10 ** (float(os.environ.get("RISATA_DB", 0)) / 20) + suoni.main(f"{ROOT}/bozze/suoni-provvisori.wav")[1]
    if coda:
        fine = leggi(f"{ROOT}/musica/lyria-{nome}.mp3", CODA_DA)[:, :round(coda * suoni.SR)] * 10 ** (-7 / 20)
        fine *= np.interp(np.arange(fine.shape[1]) / suoni.SR, (0, .08, coda - .5, coda), (0, 1, 1, 0))
        mix = np.concatenate([mix, fine], 1)
    mix *= min(1, .89 / np.abs(mix).max())
    with wave.open(uscita, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(suoni.SR)
        w.writeframes((mix.T * 32767).astype("<i2").tobytes())
    return uscita


def genera(nome):
    chiave = next(r.split("=", 1)[1].strip().strip("'\"") for r in open(CHIAVE, encoding="utf-8") if r.startswith("OPENROUTER_API_KEY="))
    corpo = dict(model="google/lyria-4", messages=[dict(role="user", content=PROVE[nome])], modalities=["text", "audio"], stream=True, usage=dict(include=True))
    q = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(corpo).encode(), {"Authorization": f"Bearer {chiave}", "Content-Type": "application/json"})
    os.makedirs(f"{ROOT}/render/musica", exist_ok=True)
    grezza = f"{ROOT}/render/musica/{nome}.sse"          # la risposta e' pagata: si salva prima di interpretarla
    try:
        with urllib.request.urlopen(q, timeout=600) as r, open(grezza, "wb") as h:
            for riga in r:
                h.write(riga)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{nome}: HTTP {e.code} {e.read()[:600]}")
    dati, testo, uso, altro = "", "", None, set()
    for riga in open(grezza, encoding="utf-8"):
        if not riga.startswith("data: ") or "[DONE]" in riga:
            continue
        d = json.loads(riga[6:])
        uso = d.get("usage") or uso
        if "error" in d:
            print(nome, "errore", d["error"])
        for c in d.get("choices", []):
            m = c.get("delta") or c.get("message") or {}
            altro |= set(m)
            testo += m.get("content") or ""
            dati += (m.get("audio") or {}).get("data") or ""
    print(nome, "campi", altro, "byte", len(dati) * 3 // 4, "costo", uso and uso.get("cost"))
    if not dati:
        raise SystemExit(f"{nome}: nessun audio nella risposta, vedi {grezza}\n{testo[:500]}")
    suono = base64.b64decode(dati)
    est = "mp3" if suono[:3] == b"ID3" or suono[0] == 0xFF else "wav" if suono[:4] == b"RIFF" else "pcm"
    os.makedirs(f"{ROOT}/musica", exist_ok=True)
    with open(f"{ROOT}/musica/lyria-{nome}.{est}", "wb") as h:
        h.write(suono)
    with open(f"{ROOT}/musica/lyria-{nome}.json", "w", encoding="utf-8") as h:
        json.dump(dict(modello="google/lyria-4", data="2026-12-29", prompt=PROVE[nome], testo=testo, costo=uso and uso.get("cost")), h, ensure_ascii=False, indent=1)
    print(f"musica/lyria-{nome}.{est}")


if __name__ == "__main__":
    for n in sys.argv[1:]:
        genera(n)
    import titoli
    print(mescola(f"{ROOT}/render/musica/film.wav", coda=titoli.durata(1080) / tg.FPS))
