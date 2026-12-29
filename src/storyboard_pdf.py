"""PDF dello storyboard da tavole.py e dalle immagini. .venv/Scripts/python.exe src/storyboard_pdf.py [uscita.pdf]"""
import base64
import io
import math
import os
import subprocess
import sys

from PIL import Image

import tavole as tv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USCITA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/bozze/storyboard-v3-leonardo-altalena.pdf")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
INCHIOSTRO, TENUE, CORALLO, SALVIA, CARTA = "#33261f", "#7a6a5f", "#c24a2b", "#5d7f66", "#fbf8f3"
COLORI = {"m": "#ff6a45", "c": "#ffffff", "v": "#cfeaff"}


def file_immagine(t):
    return f"{ROOT}/bozze/{t['bozza']}.png" if "bozza" in t else f"{ROOT}/render/storyboard/{t['n']}.png"


def uri(percorso, w, q=86):
    im = Image.open(percorso).convert("RGB")
    im = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def virgola(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def gradi(f):
    a = tv.angolo(f)
    if abs(a) < .5:
        return "ferma" if tv.scena(f) in "24" else "nel punto più basso"
    return f"{round(abs(a))}° " + ("indietro" if a > 0 else "avanti")


def frecce(t):
    """Frecce sopra l'immagine, in un riquadro 1000 x 419."""
    out = ""
    for tipo, x1, y1, x2, y2, curva in t["frecce"]:
        x1, x2, y1, y2 = x1 * 10, x2 * 10, y1 * 4.19, y2 * 4.19
        dx, dy = x2 - x1, y2 - y1
        l = math.hypot(dx, dy)
        cx, cy = (x1 + x2) / 2 - dy / l * curva * 10, (y1 + y2) / 2 + dx / l * curva * 10
        a = math.atan2(y2 - cy, x2 - cx)
        punta = " ".join(f"{x2 + r * math.cos(a + g):.1f},{y2 + r * math.sin(a + g):.1f}" for r, g in ((13, 0), (15, 2.45), (15, -2.45)))
        d = f"M{x1:.1f},{y1:.1f} Q{cx:.1f},{cy:.1f} {x2:.1f},{y2:.1f}"
        tratto = ' stroke-dasharray="13 9"' if tipo == "c" else ""
        c = COLORI[tipo]
        out += (f'<path d="{d}" fill="none" stroke="#2a1a14" stroke-opacity=".55" stroke-width="9" stroke-linecap="round"/>'
                f'<polygon points="{punta}" fill="{c}" stroke="#2a1a14" stroke-opacity=".55" stroke-width="5" stroke-linejoin="round" paint-order="stroke"/>'
                f'<path d="{d}" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"{tratto}/><polygon points="{punta}" fill="{c}"/>')
    return f'<svg viewBox="0 0 1000 419">{out}</svg>'


def tavola(t):
    s = tv.SCENE[tv.scena(t["f"])]
    righe = [("Leonardo", t["espr"]), ("Altalena", gradi(t["f"]))]
    if "stacco" in t:
        righe.append(("Poi", t["stacco"]))
    if "tecnica" in t:
        righe.append(("Nota", t["tecnica"]))
    conferma = f'<p class="conferma"><b>Da scegliere.</b> {t["conferma"]}</p>' if "conferma" in t else ""
    diverse = [str(d["n"]) for d in tv.DIFFERENZE if t["n"] in d["tavole"]]
    nuova = f'<span class="nuova">vedi differenza {" e ".join(diverse)}</span>' if diverse else ""
    return f'''<div class="tavola"><div class="quadro"><img src="{uri(file_immagine(t), 1500)}">{frecce(t)}</div>
<div class="testo"><div class="testa"><span class="num">{t["n"]}</span><span class="t">{virgola(tv.tempo(t["f"]))} s<br><i>fotogramma {t["f"]}</i></span>{nuova}</div>
<h3>{t["titolo"]}</h3><p>{t["azione"]}</p><dl>{"".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in righe)}</dl>{conferma}</div></div>'''


def pagine_scene():
    out = ""
    for k, s in tv.SCENE.items():
        tt = [t for t in tv.TAVOLE if tv.scena(t["f"]) == k]
        a, b = s["f"]
        per_pagina = 3 if len(tt) == 3 else 2
        for i in range(0, len(tt), per_pagina):
            segue = " <small>(segue)</small>" if i else ""
            out += f'''<section class="per{per_pagina}"><header><h2><b>{k}</b> {s["titolo"]}{segue}</h2>
<div class="dati"><span>{virgola(tv.tempo(a))}-{virgola(b / tv.FPS)} s, fotogrammi {a}-{b} ({virgola((b - a + 1) / tv.FPS)} s)</span><span>{s["camera"]}</span><span>{s["luce"]}</span></div></header>
<p class="senso">{s["senso"]}</p>{"".join(tavola(t) for t in tt[i:i + per_pagina])}</section>'''
    return out


def immagine(nome):
    if "/" in nome:
        return f"{ROOT}/{nome}"
    return f"{ROOT}/render/differenze/{nome}.png" if nome[0] == "P" else file_immagine(next(t for t in tv.TAVOLE if t["n"] == nome))


def differenze():
    """Prima e adesso, due per pagina; poi le correzioni fatte dopo la revisione."""
    voci = []
    for d in tv.DIFFERENZE:
        foto = lambda nomi, k: f'<div class="{k} n{len(nomi)}">' + "".join(f'<img src="{uri(immagine(n), 1200 if len(nomi) == 1 or not i else 600)}">' for i, n in enumerate(nomi)) + "</div>"
        voci.append(f'''<div class="diff"><h3><b>{d["n"]}</b> {d["titolo"]} <i>scena {d["scena"]}</i></h3><div class="coppia"><div>{foto(d["prima"], "prima")}<p><b>Prima.</b> {d["era"]}</p></div>
<div>{foto(d["dopo"], "dopo")}<p><b>Adesso.</b> {d["ora"]}</p></div></div><p class="perche">{d["perche"]}</p></div>''')
    out = ""
    for i in range(0, len(voci), 2):
        sola = ' class="sola"' if len(voci) == i + 1 else ""            # l'ultima, se resta sola, usa tutta la pagina
        out += f'<section{sola}><header><h2>Che cosa cambia</h2><div class="dati">A sinistra lo storyboard approvato il 28 dicembre, rifatto con lo stesso Leonardo. A destra la versione di adesso.</div></header>{"".join(voci[i:i + 2])}</section>'
    celle = "".join(f'''<div><div class="coppia"><img src="{uri(f"{ROOT}/render/storyboard/cieca/{p}.jpg", 700)}"><img src="{uri(immagine(n), 700)}"></div><p><b>{n}</b> {testo}</p></div>''' for n, p, testo in tv.CORRETTE)
    return out + f'<section><header><h2>Corrette dopo la revisione</h2><div class="dati">Errori trovati dal revisore nella versione 2. A sinistra prima, a destra adesso. Dalla lettura di un secondo revisore ne risultano risolte due, 6A e il taglio della 5A: le altre vanno riprese prima di animare.</div></header><div class="corrette">{celle}</div></section>'


def sorrisi():
    """Le prove di sorriso e, per lo sforzo, dove guardarlo: due scelte che si fanno sulle immagini."""
    P = f"{ROOT}/bozze/prove/sorriso"
    cella = lambda f, titolo, testo: f'<div><img src="{uri(f, 1100)}"><p><b>{titolo}</b> {testo}</p></div>'
    volto = lambda f, titolo, testo: f'<div><img src="{ritaglio(f, .39, .04, .62, .42, 1100)}"><p><b>{titolo}</b> {testo}</p></div>'      # nel quadro intero il viso e' troppo piccolo per scegliere
    return f'''<section><header><h2>Il sorriso: bocca chiusa o denti scoperti?</h2><div class="dati">A sinistra come sono adesso, poi le prove con i denti nuovi. Le tre 7C sono ingrandite.</div></header><div class="griglia">
{cella(file_immagine(dict(n="6B")), "6B, bocca chiusa.", "Quella di adesso.")}{cella(f"{P}/6B-scoperta.jpg", "6B, scoperta.", SORRISI[0])}
</div><div class="colonne volti">{volto(file_immagine(next(t for t in tv.TAVOLE if t["n"] == "7C")), "7C, gioia.", "Quella di adesso.")}{volto(f"{P}/7C-felice.jpg", "7C, felice.", SORRISI[1])}{volto(f"{P}/7C-risata.jpg", "7C, risata.", SORRISI[2])}</div></section>'''


SORRISI = ("Il momento in cui capisce.", "Sorriso largo, bocca socchiusa.", "Risata piena.")


def colpo_occhio():
    celle = "".join(f'<div><img src="{uri(file_immagine(t), 460, 82)}"><span><b>{t["n"]}</b> {t["titolo"]}<i>{virgola(tv.tempo(t["f"]))} s</i></span></div>' for t in tv.TAVOLE)
    return f'<section><header><h2>Tutto il corto in 22 tavole</h2></header><div class="provini">{celle}</div></section>'


def grafico():
    """Angolo dell'altalena lungo i 25 secondi, con le scene sopra e le tavole come punti."""
    W, H, sx, su, giu = 1060, 400, 58, 62, 34
    X = lambda f: sx + (f - 1) / (tv.FINE - 1) * (W - sx - 14)
    Y = lambda a: su + (45 + a) / 90 * (H - su - giu)              # in alto = avanti
    g = ""
    for a in (-40, -20, 0, 20, 40):
        g += f'<line x1="{sx}" x2="{W - 14}" y1="{Y(a):.1f}" y2="{Y(a):.1f}" stroke="{"#a89a8e" if a == 0 else "#e4dcd1"}"/>'
        g += f'<text x="{sx - 8}" y="{Y(a) + 4:.1f}" text-anchor="end">{abs(a)}°</text>'
    g += f'<text x="{sx + 6}" y="{Y(-40) + 15:.1f}">avanti</text><text x="{sx + 6}" y="{Y(40) - 6:.1f}">indietro</text>'
    for s in range(0, 26, 5):
        g += f'<text x="{X(s * tv.FPS + 1):.1f}" y="{H - 10}" text-anchor="middle">{s} s</text>'
    for i, (k, s) in enumerate(tv.SCENE.items()):
        a, b = X(s["f"][0]), X(s["f"][1])
        g += f'<rect x="{a + 1:.1f}" y="12" width="{b - a - 2:.1f}" height="36" rx="4" fill="{"#dfe8e0" if i % 2 else "#cfdcd2"}"/>'
        g += f'<text class="sc" x="{(a + b) / 2:.1f}" y="35" text-anchor="middle">{k}</text>'
        if i:
            g += f'<line x1="{a - 1:.1f}" x2="{a - 1:.1f}" y1="52" y2="{H - giu}" stroke="#cbbfb2" stroke-dasharray="3 4"/>'
        P = " ".join(f"{X(f):.1f},{Y(tv.angolo(f)):.1f}" for f in range(s["f"][0], s["f"][1] + 1))
        g += f'<polyline points="{P}" fill="none" stroke="{CORALLO}" stroke-width="2" stroke-linejoin="round"/>'
    for t in tv.TAVOLE:
        a = tv.angolo(t["f"])
        sopra = a < 0 or (a == 0 and t["n"] != "2B")
        g += f'<circle cx="{X(t["f"]):.1f}" cy="{Y(a):.1f}" r="4.5" fill="{CORALLO}" stroke="{CARTA}" stroke-width="2"/>'
        if t["n"] in ("6B", "7B"):                       # sulla parte ripida l'etichetta va di fianco alla linea
            g += f'<text class="pt" x="{X(t["f"]) + 9:.1f}" y="{Y(a) + 13:.1f}">{t["n"]}</text>'
            continue
        g += f'<text class="pt" x="{X(t["f"]):.1f}" y="{Y(a) + (-10 if sopra else 19):.1f}" text-anchor="middle">{t["n"]}</text>'
    x = X(tv.VENTO)
    g += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{Y(-24):.1f}" y2="{Y(-7):.1f}" stroke="{INCHIOSTRO}"/><text x="{x:.1f}" y="{Y(-26):.1f}" text-anchor="middle">soffio di vento</text>'
    return f'''<section><header><h2>Come cresce il dondolio</h2></header><svg class="grafico" viewBox="0 0 {W} {H}">{g}</svg>
<div class="colonne"><div><h3>Un'oscillazione dura 2,8 secondi</h3><p>Con corde di 2 metri sono 68 fotogrammi, e quasi non dipende da quanto Leonardo spinge. Per questo l'altalena non accelera mai: cresce solo l'ampiezza, da 8 a 40 gradi, un passo a ogni stacco. A 40 gradi il giro si allunga di un paio di fotogrammi, e nella scena 7 se ne terrà conto.</p></div>
<div><h3>Il tempo si aggancia al vento</h3><p>Nella 3 i calci arrivano ogni 26 fotogrammi, più del doppio del ritmo dell'altalena, e si annullano. Dal soffio di vento in poi il ritmo non si perde più: il punto più avanti e il punto più indietro si alternano ogni 34 fotogrammi fino all'ultima immagine.</p></div>
<div><h3>Che cosa è approssimato</h3><p>Il tremolio della scena 3 è indicativo. Fra uno stacco e l'altro passa più tempo di quello che si vede: a un bimbo servono molte spinte per arrivare a 40 gradi, noi ne mostriamo quattro.</p></div></div></section>'''


# scena: (posizione, punto mirato, focale) in metri, dall'alto; le stesse delle immagini
CAMERE = [("1", (-3.2, -7.6), (.72, 0), 35), ("2A", (-.95, -2.55), (.03, -.1), 60), ("2B", (-.86, -1.30), (-.2, 0), 100), ("2C", (-1.0, -3.85), (0, -.1), 50),
          ("3", (-5.89, .41), (0, -.12), 72), ("4", (-1.36, -2.75), (0, -.2), 85), ("5a", (-2.75, -.42), (0, -.14), 64), ("5b", (-4.43, -.78), (0, -.2), 50),
          ("6", (-.94, -2.95), (0, -.2), 85), ("7", (-.87, -5.67), (.08, -.4), 51)]
ETICHETTE = {"2A": (-11, -4), "2B": (-15, -3), "2C": (-16, 4), "4": (-12, 12), "5a": (-2, 19), "5b": (-4, 17), "3": (-12, 4), "6": (12, 13), "7": (-12, 6), "1": (-12, 6)}


def pianta():
    S, X0, Y0 = 43, 8.3, 6.6
    P = lambda x, y: ((x + X0) * S, (Y0 - y) * S)
    g = f'<rect x="0" y="0" width="{20 * S}" height="{15 * S}" rx="10" fill="#e6ecd6"/>'
    x, y = P(0, 0)
    g += f'<ellipse cx="{x}" cy="{y}" rx="{1.22 * S}" ry="{2.12 * S}" fill="#ecdcbd"/>'
    for n, p, m, focale in CAMERE:
        a, mezzo, l = math.atan2(m[1] - p[1], m[0] - p[0]), math.atan(18 / focale), math.dist(p, m)
        q = [P(*p)] + [P(p[0] + l * math.cos(a + k * mezzo) / math.cos(mezzo), p[1] + l * math.sin(a + k * mezzo) / math.cos(mezzo)) for k in (-1, 1)]
        g += f'<polygon points="{" ".join(f"{u:.1f},{v:.1f}" for u, v in q)}" fill="{CORALLO}" fill-opacity=".10" stroke="{CORALLO}" stroke-opacity=".45"/>'
    for lx in (-1.165, 1.165):
        for ly in (-1.435, 1.435):
            u, v = P(lx, ly)
            g += f'<rect x="{u - 5}" y="{v - 5}" width="10" height="10" fill="#a9794c"/>'
    (u, v), (w, _) = P(-1.165, 0), P(1.165, 0)
    g += f'<line x1="{u}" y1="{v}" x2="{w}" y2="{v}" stroke="#e8694a" stroke-width="5"/>'
    u, v = P(0, 0)
    g += f'<rect x="{u - 12}" y="{v - 4}" width="24" height="9" rx="2" fill="#7a5530"/>'
    for (cx, cy), r, nome in (((6.1, 4.6), 1.9, "albero"),):
        u, v = P(cx, cy)
        g += f'<circle cx="{u}" cy="{v}" r="{r * S}" fill="#86b04a" fill-opacity=".55"/><circle cx="{u}" cy="{v}" r="8" fill="#6b4a2e"/><text x="{u}" y="{v + 24}" text-anchor="middle">{nome}</text>'
    for (cx, cy), w, h, giro, nome in (((9.7, 5.0), 2.2, .6, 35, "scivolo"), ((10.0, 3.3), 1.6, .45, 64, "panchina")):
        u, v = P(cx, cy)
        g += f'<rect x="{u - w * S / 2}" y="{v - h * S / 2}" width="{w * S}" height="{h * S}" rx="3" fill="#c9a878" transform="rotate({giro} {u} {v})"/><text x="{u + 34}" y="{v + (26 if nome == "panchina" else -30)}" text-anchor="middle">{nome}</text>'
    passi = [P(*q) for q in ((-3.3, -.2), (-2.5, -.38), (-1.86, -.53))]
    g += f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in passi)}" fill="none" stroke="{SALVIA}" stroke-width="4" stroke-dasharray="7 6"/>'
    u, v = passi[-1]
    g += f'<circle cx="{u}" cy="{v}" r="8" fill="{SALVIA}"/><line x1="{passi[0][0]}" y1="{passi[0][1] - 5}" x2="{passi[0][0] - 8}" y2="{passi[0][1] - 56}" stroke="{TENUE}"/><text x="{passi[0][0] - 12}" y="{passi[0][1] - 62}" text-anchor="middle">Leonardo arriva</text>'
    u, v = P(0, -.9)
    g += f'<path d="M{u},{P(0, .9)[1]} L{u},{v}" stroke="{INCHIOSTRO}" stroke-width="2"/><polygon points="{u - 5},{v} {u + 5},{v} {u},{v + 10}" fill="{INCHIOSTRO}"/><text x="{u + 9}" y="{v + 12}">avanti</text>'
    for n, p, m, focale in CAMERE:
        (u, v), (dx, dy) = P(*p), ETICHETTE[n]
        g += f'<circle cx="{u}" cy="{v}" r="5" fill="{CORALLO}" stroke="#fff" stroke-width="1.5"/><text class="cam" x="{u + dx}" y="{v + dy}" text-anchor="{"end" if dx < -8 else "start" if dx > 8 else "middle"}">{n}</text>'
    u, v = P(8.6, -7.6)
    g += f'<line x1="{u}" x2="{u + 2 * S}" y1="{v}" y2="{v}" stroke="{INCHIOSTRO}" stroke-width="2"/><text x="{u + S}" y="{v - 7}" text-anchor="middle">2 metri</text>'
    return f'''<section><header><h2>Dove sta la camera</h2></header><div class="pianta"><svg viewBox="0 0 {20 * S} {15 * S}">{g}</svg>
<div><p>Il parco visto dall'alto, in scala. Ogni triangolo è il campo inquadrato fino a Leonardo.</p>
<h3>Sempre dallo stesso lato</h3><p>Le camere stanno alla destra di Leonardo, così sullo schermo va sempre da sinistra verso destra. Nelle bozze la 6 era dall'altra parte e lo stacco con la 5 invertiva la direzione: l'ho spostata.</p>
<h3>Altezza</h3><p>Fra 45 centimetri e poco più di un metro: il mondo si vede come lo vede lui.</p>
<h3>Movimenti</h3><p>Due soli: l'avanzamento lento della 1 e la camera che accompagna la testa nella 6. Il resto è fermo.</p></div></div></section>'''


def ritaglio(percorso, x1, y1, x2, y2, w):
    """Riquadro in frazioni dell'immagine, salvato accanto alle altre differenze."""
    im = Image.open(percorso).convert("RGB")
    im = im.crop((round(x1 * im.width), round(y1 * im.height), round(x2 * im.width), round(y2 * im.height)))
    f = f"{ROOT}/render/differenze/ritaglio_{os.path.basename(percorso).split('.')[0]}.png"
    im.save(f)
    return uri(f, w)


def aperte():
    voci = "".join(f"<tr><td>{d['n']}</td><td>Scena {d['scena']}. {d['titolo']}: sì o no?</td></tr>" for d in tv.DIFFERENZE)
    voci += "<tr><td>8</td><td>Scene 6 e 7. Quale sorriso: vedi la pagina dei sorrisi</td></tr>"
    return f'''<section><header><h2>Lo sforzo: dove guardarlo</h2><div class="dati">Decisione rimandata. Nello storyboard sta nelle tavole 3B e 3C, di profilo e piccolo: ecco lo stesso viso da vicino.</div></header><div class="sforzo">
<div><img src="{ritaglio(f"{ROOT}/bozze/scena-3-tentativi.png", .33, .06, .69, .62, 1100)}"><p><b>Tavola 3C, ingrandita.</b></p></div>
<div><img src="{ritaglio(f"{ROOT}/bozze/espressioni.jpg", .53, .0, .735, .32, 700)}"><p><b>Labbra strette</b>, di fronte. È la versione di adesso, qui al massimo; nel film è al 60%.</p></div>
<div><img src="{ritaglio(f"{ROOT}/concept/leonardo-B-espressioni.png", .70, .0, .965, .5, 700)}"><p><b>Denti stretti</b>, il disegno approvato. È un'illustrazione: in 3D non esiste ancora.</p></div></div>
<div class="aperte"><div><h3>Da valutare</h3><table>{voci}</table></div><div><h3>Che cosa sono queste immagini</h3><p>Fotogrammi fermi resi con il modello 3D e lo stile di oggi. Il Leonardo più piccolo e i due stili nuovi sono prove a parte: qui dentro avrebbero confuso il confronto.</p>
<h3 style="margin-top:4mm">Durata</h3><p>25 secondi, 600 fotogrammi, con i tempi approvati. Come si muove si vede nell'animatic.</p></div></div></section>'''


def main():
    n = len(tv.TAVOLE)
    css = f'''@page {{ size: 297mm 210mm; margin: 0 }} * {{ box-sizing: border-box; margin: 0; padding: 0 }}
body {{ font: 10.5pt/1.42 "Segoe UI", sans-serif; color: {INCHIOSTRO}; -webkit-print-color-adjust: exact }}
section {{ width: 297mm; height: 210mm; padding: 11mm 13mm 9mm; background: {CARTA}; position: relative; overflow: hidden; page-break-after: always }}
section::after {{ content: "Leonardo e l'altalena, storyboard, versione 3, 29 dicembre 2026"; position: absolute; left: 13mm; bottom: 5mm; font-size: 7.5pt; color: {TENUE} }}
section:not(.copertina) {{ counter-increment: p }} section:not(.copertina)::before {{ content: counter(p); position: absolute; right: 13mm; bottom: 5mm; font-size: 7.5pt; color: {TENUE} }} body {{ counter-reset: p 1 }}
h2 {{ font-size: 19pt; font-weight: 600; line-height: 1.15 }} h2 b {{ color: {CORALLO}; margin-right: 1.5mm }} h2 small {{ font-size: 11pt; font-weight: 400; color: {TENUE} }}
h3 {{ font-size: 12pt; font-weight: 600; margin-bottom: 1mm }}
header {{ display: flex; align-items: baseline; gap: 9mm; margin-bottom: 1.5mm }} .dati {{ display: flex; flex-wrap: wrap; gap: 0 5mm; font-size: 8.8pt; color: {TENUE}; flex: 1 }}
.senso {{ font-size: 11.5pt; font-style: italic; color: {SALVIA}; margin-bottom: 3mm }}
.tavola {{ display: flex; gap: 6mm; margin-bottom: 4.5mm; height: 78mm }} .quadro {{ position: relative; width: 186mm; height: 77.9mm; flex: none }}
.quadro img, .quadro svg {{ position: absolute; inset: 0; width: 100%; height: 100%; border-radius: 1.5mm }}
.per3 .tavola {{ height: 55mm; margin-bottom: 3mm }} .per3 .quadro {{ width: 131.3mm; height: 55mm }}
.testo {{ flex: 1; font-size: 9.6pt }} .testa {{ display: flex; align-items: center; gap: 3mm; margin-bottom: 1.5mm }} .num {{ font-size: 21pt; font-weight: 700; color: {CORALLO}; line-height: 1 }}
.t {{ font-size: 9pt; font-weight: 600; line-height: 1.25 }} .t i {{ font-weight: 400; font-style: normal; color: {TENUE} }} .nuova {{ margin-left: auto; font-size: 8pt; background: {SALVIA}; color: #fff; border-radius: 3mm; padding: .3mm 2.5mm }}
dl {{ display: grid; grid-template-columns: 15mm 1fr; gap: .4mm 2mm; margin-top: 1.5mm; font-size: 8.8pt }} dt {{ color: {TENUE} }}
.conferma {{ margin-top: 1.8mm; font-size: 8.6pt; line-height: 1.35; background: #fbe6de; border-radius: 1mm; padding: 1.2mm 2mm }}
.provini {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 3.2mm 3.5mm; margin-top: 4mm }} .provini img {{ width: 100%; display: block; border-radius: 1mm }} .provini span {{ font-size: 8pt; display: block; margin-top: .6mm; white-space: nowrap }} .provini b {{ color: {CORALLO} }} .provini i {{ font-style: normal; color: {TENUE}; float: right }}
.grafico {{ width: 100%; margin: 2mm 0 5mm }} svg text {{ font: 12px "Segoe UI"; fill: {TENUE} }} svg .sc {{ font-size: 15px; font-weight: 600; fill: {INCHIOSTRO} }} svg .pt {{ font-weight: 600; fill: {INCHIOSTRO} }} svg .cam {{ font-size: 15px; font-weight: 700; fill: {INCHIOSTRO}; paint-order: stroke; stroke: #fff; stroke-width: 3px }}
.colonne {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8mm }} .volti {{ gap: 5mm; margin-top: 4mm }} .volti img {{ width: 100%; display: block; border-radius: 1.2mm }}
.pianta {{ display: flex; gap: 8mm; margin-top: 3mm }} .pianta svg {{ width: 203mm; flex: none }} .pianta h3 {{ margin-top: 4mm }}
.aperte {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 12mm; margin-top: 5mm }} table {{ border-collapse: collapse; margin-bottom: 6mm }} td {{ vertical-align: top; padding: 1.8mm 3mm 1.8mm 0; border-top: .3mm solid #e4dcd1 }} td:first-child {{ font-weight: 700; color: {CORALLO}; width: 16mm }}
.diff {{ margin-bottom: 3mm; height: 89mm }} .diff h3 b {{ color: {CORALLO}; font-size: 15pt; margin-right: 1mm }} .diff h3 i {{ font-weight: 400; font-style: normal; color: {TENUE}; font-size: 9pt; margin-left: 2mm }}
.coppia {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm }} .coppia img, .griglia img {{ width: 100%; display: block; border-radius: 1.2mm }} .diff p {{ font-size: 9.2pt; margin-top: 1mm }} .diff .perche {{ color: {SALVIA}; font-style: italic }}
.diff img {{ height: 55.5mm; object-fit: cover }} .n3 {{ display: grid; grid-template-columns: 2fr 1fr; grid-template-rows: 1fr 1fr; gap: 1.5mm; height: 55.5mm }} .n3 img {{ height: 100%; min-height: 0 }} .n3 img:first-child {{ grid-row: 1 / 3 }}
.sola .coppia {{ grid-template-columns: 1fr; gap: 3mm }} .sola .coppia > div {{ display: flex; gap: 6mm }} .sola .coppia .prima, .sola .coppia .dopo {{ width: 186mm; flex: none }} .sola .diff img {{ height: 77.9mm }} .sola .diff p {{ font-size: 10.5pt }}
.corrette {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm 8mm; margin-top: 5mm }} .corrette .coppia {{ gap: 1.5mm }} .corrette p, .griglia p {{ font-size: 9.2pt; margin-top: 1.2mm }} .corrette b {{ color: {CORALLO} }} .griglia {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm 6mm; margin-top: 3mm }}
.sforzo {{ display: grid; grid-template-columns: 1.6fr 1fr 1fr; gap: 5mm; margin: 2mm 0 6mm }} .sforzo img {{ width: 100%; height: 56mm; object-fit: cover; border-radius: 1.2mm; display: block }} .sforzo p {{ font-size: 9.2pt; margin-top: 1mm }}
.copertina {{ padding: 0 }} .copertina img {{ width: 297mm; display: block }} .copertina div {{ padding: 11mm 15mm }} h1 {{ font-size: 34pt; font-weight: 600; line-height: 1.1 }} .copertina p {{ font-size: 12.5pt; margin-top: 3mm; color: {TENUE}; max-width: 230mm }}
.legenda {{ display: flex; gap: 8mm; font-size: 9.5pt; margin-top: 5mm; color: {TENUE} }} .legenda i {{ display: inline-block; width: 9mm; height: 1.3mm; border-radius: 1mm; vertical-align: middle; margin-right: 2mm }}'''
    copertina = f'''<section class="copertina"><img src="{uri(f"{ROOT}/bozze/scena-7-volo.png", 1920, 90)}"><div><h1>Leonardo e l'altalena</h1>
<p>Storyboard, versione 3, con le differenze a confronto: {n} tavole, 7 scene, 25 secondi. Formato 2,39:1, 24 fotogrammi al secondo.</p>
<div class="legenda" style="padding:0"><span><i style="background:{COLORI["m"]}"></i>movimento di Leonardo o dell'altalena</span><span><i style="background:repeating-linear-gradient(90deg,{INCHIOSTRO} 0 2mm,transparent 2mm 3.3mm)"></i>movimento di camera (bianco tratteggiato)</span><span><i style="background:#8fbfe0"></i>vento (azzurro)</span></div></div></section>'''
    html = f'<!DOCTYPE html><html lang="it"><meta charset="utf-8"><title>Leonardo e l\'altalena, storyboard</title><style>{css}</style><body>{copertina}{colpo_occhio()}{differenze()}{sorrisi()}{grafico()}{pianta()}{pagine_scene()}{aperte()}</body></html>'
    p = f"{ROOT}/render/storyboard/storyboard.html"
    open(p, "w", encoding="utf-8").write(html)
    if os.path.exists(USCITA):
        os.remove(USCITA)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={USCITA}", "file:///" + p.replace("\\", "/")], check=True, capture_output=True)
    print(USCITA, round(os.path.getsize(USCITA) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
