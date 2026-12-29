"""Storyboard di «Leonardo e l'altalena»: tempi, camere e testi di ogni tavola. Da qui storyboard_pdf.py fa il PDF.

Fotogrammi a 24 al secondo, da 1 a 600. `angolo` calcola quello dell'altalena (positivo = indietro).
"""
import math

import numpy as np

T = 68                                   # fotogrammi di un'oscillazione con corde di 2 m (2,84 s)
FPS, FINE = 24, 600

# numero, fotogrammi, titolo, camera, luce, che cosa deve capire chi guarda
SCENE = {
    "1": dict(f=(1, 96), titolo="L'arrivo", camera="35 mm, altezza bambino (1,1 m), avanzamento lento di circa un metro", luce="Giorno: sole laterale, colori pieni",
              senso="C'è un'altalena libera, e un bimbo che la vuole."),
    "2": dict(f=(97, 168), titolo="La presa", camera="Tre stacchi brevi: 60 mm, 100 mm, 50 mm, camera ferma", luce="Giorno",
              senso="È grande per lui. Ci sale lo stesso, e i piedi non toccano terra."),
    "3": dict(f=(169, 288), titolo="I tentativi", camera="72 mm di lato, ferma per tutta la scena", luce="Ombra dell'albero: la scena si raffredda",
              senso="Più si agita, meno succede."),
    "4": dict(f=(289, 348), titolo="Il soffio di vento", camera="85 mm sul viso, ferma", luce="Ombra: la più neutra del corto",
              senso="L'altalena si muove da sola, piano. Allora il segreto è seguirla."),
    "5a": dict(f=(349, 408), titolo="Il gesto giusto", camera="64 mm, laterale bassa sulle gambe", luce="Primo sole: a metà fra il giorno e il caldo della 5b",
               senso="Gambe raccolte mentre va indietro, distese mentre va avanti."),
    "5b": dict(f=(409, 468), titolo="Trova il ritmo", camera="50 mm, laterale a 45 cm da terra", luce="Ritmo",
               senso="Stesso gesto, più largo: adesso partecipa tutto il corpo."),
    "6": dict(f=(469, 528), titolo="Il sorriso", camera="85 mm sul viso, la camera accompagna la testa", luce="A metà fra ritmo e oro",
              senso="Se ne accorge lui, un attimo dopo di noi."),
    "7": dict(f=(529, 600), titolo="Il volo", camera="51 mm quasi frontale, a 55 cm da terra", luce="Oro: controluce, polline e petali",
              senso="Vola."),
}

# Frecce: (tipo, x1, y1, x2, y2, curva) in percentuale dell'immagine; tipo m = movimento, c = camera, v = vento.
TAVOLE = [
    dict(n="1A", f=1, titolo="Il parco vuoto", espr="nessuno in scena", frecce=[("c", 50, 95, 46, 76, 0)],
         azione="Pomeriggio di sole. L'altalena dondola appena, come se qualcuno fosse sceso da poco. La camera comincia ad avanzare."),
    dict(n="1B", f=35, titolo="Entra Leonardo", espr="curiosità leggera", frecce=[("m", 11.5, 74, 21, 73, 1)],
         azione="Entra da sinistra, camminando nell'erba con passi corti. Guarda solo l'altalena."),
    dict(n="1C", f=75, titolo="Si ferma", espr="curiosità", stacco="Stacco sullo sguardo",
         azione="Si ferma prima del montante, a meno di due metri dalla seduta, e resta a guardarla per quasi un secondo.", frecce=[("c", 50, 95, 46, 76, 0)]),
    dict(n="2A", f=97, titolo="Guarda in su", espr="curiosità, bocca appena aperta", nuova=True, frecce=[],
         azione="È già fra le corde, in piedi, di spalle alla seduta. Segue la corda con gli occhi fino alla trave: da lì sotto è altissima."),
    dict(n="2B", f=125, titolo="La mano sulla corda", espr="solo la mano", nuova=True, stacco="Stacco che nasconde la salita", frecce=[],
         azione="Dettaglio: le dita si chiudono sulla corda, una dopo l'altra. La corda si tende.",
         conferma="Il revisore la toglierebbe. Io la tengo, purché si veda la presa che si stringe: se non funziona nell'anteprima, i suoi 0,75 secondi vanno alla 2C."),
    dict(n="2C", f=143, titolo="Seduto", espr="mezzo sorriso, attesa", nuova=True, frecce=[],
         azione="È già seduto. Si guarda i piedi: penzolano a pochi centimetri da terra. Gli piace."),
    dict(n="3A", f=184, titolo="Primo calcio", espr="concentrazione", frecce=[("m", 53, 95, 62, 77, 3)],
         azione="Scalcia in avanti con una gamba sola. L'altalena trema e basta."),
    dict(n="3B", f=197, titolo="Pedala", espr="sforzo e delusione insieme", frecce=[("m", 42, 14, 53, 14, 2.5), ("m", 56, 90, 63.5, 68, 3)],
         azione="Cambia gamba, come se pedalasse. Le corde si torcono e la seduta gira di lato."),
    dict(n="3C", f=236, titolo="Terzo calcio, il più forte", espr="sforzo al 60%, labbra strette", bozza="scena-3-tentativi", frecce=[("m", 53, 95, 60.5, 77, 3), ("m", 47.5, 98, 39.5, 90, 2)],
         azione="Busto in avanti, una gamba per volta, con tutta la forza che ha. L'altalena si storce ma resta lì.",
         conferma="Camera più stretta dello storyboard approvato (72 mm invece di 50) e sforzo a labbra strette invece dei denti stretti del disegno."),
    dict(n="3D", f=268, titolo="Si arrende", espr="delusione", stacco="Stacco sul viso", frecce=[("m", 58, 18, 58.5, 38, -2)],
         azione="Le gambe tornano a penzolare, la testa scende. L'altalena si ferma prima di lui."),
    dict(n="4A", f=300, titolo="Il sospiro", espr="delusione", bozza="scena-4-delusione", frecce=[("m", 65, 30, 65.5, 54, -2)],
         azione="Guarda in basso. Le spalle salgono e scendono in un sospiro."),
    dict(n="4B", f=323, titolo="Arriva il vento", espr="curiosità", frecce=[("v", 3, 34, 22, 25, -2), ("v", 5, 56, 23, 49, -2)],
         azione="Un soffio da dietro gli sposta i ricci e spinge l'altalena avanti di 3 gradi. Alza gli occhi: non è stato lui.",
         tecnica="I ricci mossi sono provvisori: nel film li muoverà la simulazione."),
    dict(n="4C", f=344, titolo="L'idea", espr="dalla curiosità al sorriso", stacco="Stacco su ciò che guarda: le gambe. Qui passa del tempo, e lo dice la luce", frecce=[("m", 62, 62, 66, 84, -2)],
         azione="L'altalena torna indietro da sola. Lui la sente, e abbassa gli occhi sulle sue gambe."),
    dict(n="5A", f=357, titolo="Gambe raccolte", espr="il viso è fuori campo", frecce=[("m", 38, 72, 66, 70, 4)],
         azione="Punto più indietro, 8 gradi. Le gambe sono piegate sotto la seduta."),
    dict(n="5B", f=391, titolo="Gambe distese", espr="il viso è fuori campo", stacco="Stacco nel mezzo del ritorno", frecce=[("m", 60, 72, 32, 74, -4)],
         azione="Punto più avanti. Le gambe si sono distese durante la corsa, piano, in un secondo e mezzo: il contrario dei calci della scena 3."),
    dict(n="5C", f=425, titolo="Indietro, raccolto", espr="concentrazione, comincia il sorriso", frecce=[("m", 37, 82, 64, 80, 4)],
         azione="Adesso si vede tutto il corpo. Punto più indietro, 17 gradi: busto in avanti e gambe raccolte."),
    dict(n="5D", f=459, titolo="Avanti, disteso", espr="dalla concentrazione al sorriso", stacco="Stacco nel mezzo del ritorno", frecce=[("m", 64, 86, 77, 78, 3)],
         azione="Si sdraia all'indietro, tira le corde e allunga le gambe. L'altalena risponde.",
         conferma="Ampiezza di 17 gradi invece di 20: a 20, nell'inquadratura, la scarpa si sovrappone al montante e la sagoma si legge peggio."),
    dict(n="6A", f=487, titolo="Se ne accorge", espr="sorpresa, occhi prima della bocca", frecce=[("c", 80, 90, 92, 78, 0)],
         azione="Sta salendo all'indietro. Gli occhi si aprono: sta andando davvero.",
         conferma="La camera segue la testa senza ruotare con l'altalena (fissata alle corde, a 24 gradi, finirebbe sotto terra) e passa dal lato delle altre."),
    dict(n="6B", f=513, titolo="Sorride", espr="sorriso a bocca chiusa", stacco="Stacco nel punto più avanti", frecce=[("c", 80, 78, 92, 90, 0)],
         azione="Passa in basso, alla velocità massima. Il sorriso arriva agli occhi e resta lì.",
         conferma="Nei primi piani il sorriso resta a bocca chiusa. I denti si vedono solo nella 7."),
    dict(n="7A", f=561, titolo="In fondo", espr="gioia", frecce=[("m", 45.5, 74, 48, 95, -2)],
         azione="La scena si apre con lui in alto, vicino alla camera, che scivola via. Qui è nel punto più lontano, 40 gradi, gambe raccolte."),
    dict(n="7B", f=578, titolo="Torna verso di noi", espr="gioia", frecce=[("m", 56, 90, 60, 58, 2)],
         azione="Passa in basso di corsa: le gambe cominciano ad aprirsi, polline e petali gli si muovono attorno."),
    dict(n="7C", f=595, titolo="In alto, contro il sole", espr="gioia piena, a bocca aperta", bozza="scena-7-volo", stacco="Fine sul punto più alto", frecce=[],
         azione="Punto più alto, il sole dietro i ricci. Per un attimo resta sospeso, e il corto finisce lì.",
         conferma="Camera quasi frontale; albero, scivolo e panchina ruotati di 25 gradi per liberare il cielo dietro di lui."),
]

# scena 3: l'altalena non oscilla, trema. Valori indicativi, passano per le tavole
_TREMA = np.array([(169, 0), (184, 2), (197, -2), (210, 3), (223, -2.5), (236, 4), (251, -2), (268, 1), (288, 0)], float)
AMPIEZZA = {"1": 2, "4": 3, "5a": 8, "5b": 17, "6": 28, "7": 40}
VENTO = 311                              # fotogramma in cui arriva il soffio


def scena(f):
    return next(k for k, s in SCENE.items() if s["f"][0] <= f <= s["f"][1])


def angolo(f):
    """Gradi dell'altalena al fotogramma f. Dal soffio di vento in poi l'oscillazione non perde piu' il tempo: 323 e' tutto avanti,
    357 tutto indietro e cosi' via ogni 34 fotogrammi fino al 595. Agli stacchi cambia solo l'ampiezza."""
    s = scena(f)
    if s == "2":
        return 0.0
    if s == "3":
        i = np.searchsorted(_TREMA[:, 0], f, side="right") - 1
        i = min(max(i, 0), len(_TREMA) - 2)
        (a, x), (b, y) = _TREMA[i], _TREMA[i + 1]
        return float(x + (y - x) * (1 - math.cos(math.pi * (f - a) / (b - a))) / 2)
    if s == "1":
        return AMPIEZZA[s] * math.cos(2 * math.pi * (f - 1) / T)
    onda = math.cos(2 * math.pi * (f - 357) / T)
    if s == "4":
        k = min(max((f - VENTO) / (323 - VENTO), 0), 1)
        return AMPIEZZA[s] * onda * k * k * (3 - 2 * k)
    return AMPIEZZA[s] * onda


def tempo(f):
    return (f - 1) / FPS


if __name__ == "__main__":
    fine = 0
    for k, s in SCENE.items():
        assert s["f"][0] == fine + 1, k
        fine = s["f"][1]
    assert fine == FINE
    for t in TAVOLE:
        assert t["n"][0] == scena(t["f"])[0], t["n"]
        print(t["n"], scena(t["f"]), f"f {t['f']:3d}  {tempo(t['f']):5.2f} s  {angolo(t['f']):+6.1f} gradi")
