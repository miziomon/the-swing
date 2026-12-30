"""Terzo taglio dell'animatic (47 s): scene, didascalie e angolo dell'altalena. Lo storyboard v3 resta su tavole.py.

Fotogrammi a 24 al secondo, da 1 a 1120. Le scene da 1 a 7 tengono il nome dello storyboard; 0 e' l'apertura vuota, 8 la chiusura.
"""
import math

import numpy as np

T, FPS, FINE = 68, 24, 1120              # T: fotogrammi di un'oscillazione con corde di 2 m
SOFFIO_0, SOFFIO_4 = 42, 409             # quando arriva il vento: sull'altalena vuota e alle spalle di Leonardo
BUIO = (1060, 1096)                      # dissolvenza al nero; poi un secondo di nero per la coda dei suoni

SCENE = {
    "0a": ((1, 60), "Il parco vuoto"), "0b": ((61, 120), "Il vento la muove"), "1": ((121, 208), "L'arrivo"),
    "2a": ((209, 248), "La presa"), "2c": ((249, 288), "Seduto"), "3": ((289, 384), "I tentativi"), "4": ((385, 466), "Il soffio di vento"),
    "4b": ((467, 524), "Le gambe"), "4c": ((525, 564), "L'idea"),
    "5a": ((565, 680), "Il gesto giusto"), "5b": ((681, 792), "Trova il ritmo"), "6": ((793, 860), "Il sorriso"), "7": ((861, 944), "Il volo"),
    "8": ((945, 1120), "La chiusura"),
}
# Il montaggio (30/12, revisione di Maurizio) non coincide con i limiti delle scene, che restano l'origine dei tempi della
# recitazione: qui il fotogramma in cui una scena entra davvero, se e' un altro.
STACCHI = {"0b": 54, "2a": 201, "3": 285}
DISSOLVENZE, META = {}, 6                                # scena che entra: scena che esce. Fino alla v1 erano {"2c": "2a", "6": "5b"}

# da quale fotogramma vale, sigla, titolo, azione
TAVOLE = [
    (1, "0A", "Il parco vuoto", "Nessuno. L'altalena è ferma, la camera avanza piano."),
    (SOFFIO_0, "0A", "Arriva il vento", "Un soffio da dietro piega l'erba verso di noi e porta foglie e petali; una, dorata, passa fra le corde."),
    (61, "0B", "L'altalena si muove", "Da vicino: il vento spinge la seduta vuota, che comincia a dondolare. Sembra un invito."),
    (121, "1B", "Entra Leonardo", "Cammina nell'erba e guarda solo l'altalena, che dondola ancora."),
    (175, "1C", "Si ferma", "Resta a guardarla prima del montante."),
    (209, "2A", "Guarda in su", "Di lato all'altalena, una mano sulla corda. La segue con gli occhi fino alla trave, poi guarda la seduta."),
    (249, "2C", "Seduto", "È già seduto. Si guarda i piedi, che penzolano a pochi centimetri da terra."),
    (289, "3A", "I tentativi", "Scalcia con una gamba per volta, sempre più forte. L'altalena trema e basta."),
    (358, "3D", "Si arrende", "Le gambe tornano a penzolare, la testa scende."),
    (385, "4A", "Il sospiro", "Guarda in basso."),
    (SOFFIO_4, "4B", "Lo stesso vento", "Torna il soffio dell'inizio, con le stesse foglie, e spinge l'altalena. Alza gli occhi: non è stato lui."),
    (453, "4B", "Lo stesso vento", "L'altalena va da sola. Lui la sente, e si guarda le gambe."),
    (467, "4C", "Le gambe", "Un dondolio intero: avanti le gambe si distendono, indietro si raccolgono. Fa tutto il vento."),
    (525, "4D", "L'idea", "L'ha visto. Ci pensa, e gli scappa un mezzo sorriso."),
    (565, "5A", "Ci prova", "Raccoglie le gambe da solo, aspetta il punto più indietro e le distende appena, come faceva il vento."),
    (634, "5B", "Lei risponde", "L'altalena sale un po' di più. Alza gli occhi, e ci mette tutta la forza."),
    (681, "5C", "Trova il ritmo", "Stesso gesto con tutto il corpo. A ogni dondolio sale di più, e comincia a sorridere."),
    (793, "6A", "Se ne accorge", "Gli occhi si aprono: sta andando davvero. Lo stupore diventa sorriso."),
    (861, "7A", "Il volo", "Sale verso di noi contro il sole, e ride."),
    (945, "8A", "La camera si allontana", "Arretra lungo la strada dell'apertura e sale verso il cielo, poi si ferma. Lui continua a dondolare."),
    (BUIO[0], "8B", "Dissolvenza al nero", "Resta solo il cigolio, ancora per un secondo."),
]

# Punti estremi (fotogramma, gradi; positivo = indietro). Dal soffio della 4 in poi cadono sempre ogni 34 fotogrammi: agli stacchi
# cambia l'ampiezza, mai il tempo. Nella 3 i calci la smuovono appena, col suo tempo lento.
def folata(f, estremo, gradi, tau, dura=7, passi=28):
    """Una spinta di `dura` fotogrammi e poi moto libero che si smorza (tau, in fotogrammi). Il primo estremo cade a `estremo`,
    di `gradi`; gli altri ogni T/2. Con le mezze cosinusoidi la seduta partiva e frenava come premendo un interruttore."""
    w, da, out = 2 * math.pi / T, estremo - T / 4 - dura / 2, 0.0
    for i in range(passi):
        s = (i + .5) / passi
        u = f - da - s * dura
        if u > 0:
            out += math.sin(w * u) * math.exp(-(u - T / 4) / tau) * 2 * math.sin(math.pi * s) ** 2 / passi
    return gradi * out


PRESA = 219                                              # la mano di Leonardo tocca la corda (2a)


def fermata(f, tau=12, giro=62):
    """Dal contatto della mano in poi: il braccio e' una molla che cede e si smorza. Riparte dalla posizione e dalla velocita' che
    l'altalena aveva, quindi sul contatto non c'e' ne' salto ne' spigolo."""
    a, v, u, w = angolo(PRESA, "1"), (angolo(PRESA + .5, "1") - angolo(PRESA - .5, "1")), f - PRESA, 2 * math.pi / giro
    return math.exp(-u / tau) * (a * math.cos(w * u) + (v + a / tau) / w * math.sin(w * u))


def storta(f, gradi=4.0, tau=42, giro=39):
    """Gradi di cui la seduta vuota gira su se stessa: la folata prende prima un lato della tavola, poi le corde la riportano. Il giro e'
    quello di una tavola appesa per i due capi, T diviso radice di tre."""
    u = f - 43
    return gradi * tratto(u, 0, 7) * math.exp(-u / tau) * math.sin(2 * math.pi * u / giro) if u > 0 else 0.0


_onde = lambda estremo, gradi, tau, n: [(estremo + 34 * i, folata(estremo + 34 * i, estremo, gradi, tau)) for i in range(n)]
FOLATE = {"vuota": (63, -9.5, 250), "bimbo": (426, -9, 215), "seduto": (267, -.9, 14)}     # primo estremo, gradi, smorzamento: con Leonardo sopra l'aiuto e' poco
_VUOTA = [(1, 0), (42, 0), *_onde(*FOLATE["vuota"], 6)]
_FERMATA = [*_VUOTA, (FINE, 0)]
_SEDUTO = [(1, 0), (246, 0), *_onde(*FOLATE["seduto"], 2), (FINE, 0)]            # sedendosi l'ha smossa appena
_PASSO = lambda a, gradi: [(a + 34 * i, gradi * (-1) ** i) for i in range(8)]
_SOFFIO = [(385, 0), (405, 0), *_onde(*FOLATE["bimbo"], 6)]
_GESTO = [*_SOFFIO[-3:], (630, -10.5), (664, 12.5), (698, -20), (732, 23), (766, -26), (800, 28)]
ESTREMI = {
    "0a": _VUOTA, "0b": _VUOTA, "1": _VUOTA, "2a": _FERMATA, "2c": _SEDUTO,
    "3": [(289, 0), (305, 1.3), (334, -2.4), (363, 2.2), (392, -1)],
    "4": _SOFFIO, "4b": _SOFFIO, "4c": _SOFFIO,
    "5a": _GESTO, "5b": _GESTO,                          # si sta spegnendo; il primo gesto la riprende
    "6": _PASSO(732, 28), "7": _PASSO(800, 40), "8": [(936 + 34 * i, (40 - 1.5 * i) * (-1) ** i) for i in range(8)],      # il primo arco e' ancora quello della 7, poi cala piano
}


def scena(f):
    return next(k for k, ((a, b), _) in SCENE.items() if a <= f <= b)


def angolo(f, s=None):
    s = s or scena(f)
    E = ESTREMI[s]
    if E is _FERMATA and f > PRESA:
        return fermata(f)
    for quale, sue in (("vuota", (_VUOTA, _FERMATA)), ("bimbo", (_SOFFIO,)), ("seduto", (_SEDUTO,))):
        if any(E is x for x in sue):
            return folata(f, *FOLATE[quale])
    i = next(i for i in range(len(E) - 1) if f <= E[i + 1][0])
    (a, x), (b, y) = E[i], E[i + 1]
    return x + (y - x) * (1 - math.cos(math.pi * (f - a) / (b - a))) / 2


def montata(f):
    """La scena che si vede al fotogramma f, con gli stacchi del montaggio."""
    return [k for k, ((a, _), _) in SCENE.items() if STACCHI.get(k, a) <= f][-1]


def visibili(k):
    """Primo e ultimo fotogramma della scena che restano nel film."""
    N = list(SCENE)
    dopo = N[N.index(k) + 1:][:1]
    return STACCHI.get(k, SCENE[k][0][0]), STACCHI.get(dopo[0], SCENE[dopo[0]][0][0]) - 1 if dopo else min(SCENE[k][0][1], BUIO[1])


def caldo(f):
    """Quanto della luce del tramonto, da 0 a 1: neutra finche' la prima spinta non riesce, poi si scalda con il ritmo fino alla 6."""
    return tratto(f, 630, 793)


def tratto(f, a, b):
    k = min(max((f - a) / (b - a), 0), 1)
    return k * k * (3 - 2 * k)


def soffio(f):
    """Forza del vento da 0 a 1: sale in fretta e si spegne piano. Una bava d'aria c'e' sempre."""
    return .10 + .90 * max(tratto(f, q - 6, q + 10) * (1 - tratto(f, q + 26, q + 78)) for q in (SOFFIO_0, SOFFIO_4))


if __name__ == "__main__":
    fine = 0
    for k, ((a, b), titolo) in SCENE.items():
        assert a == fine + 1, k
        if fine >= SOFFIO_4:             # allo stacco l'altalena non cambia verso
            p = scena(fine)
            assert (angolo(a) - angolo(a - 1, k)) * (angolo(a, p) - angolo(fine)) > 0 and angolo(a) * angolo(fine) > 0, (p, k)
        print(f"{k:3s} {titolo:20s} {(a - 1) / FPS:5.1f}-{b / FPS:4.1f} s   {b - a + 1:3d} f   da {angolo(a):+6.1f} a {angolo(b):+6.1f} gradi")
        fine = b
    assert fine == FINE
