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
# dove passa del tempo lo stacco e' una dissolvenza: 12 fotogrammi, meta' per parte. Gli altri stacchi cadono sul movimento
DISSOLVENZE, META = {"2c": "2a", "6": "5b"}, 6            # scena che entra: scena che esce

# da quale fotogramma vale, sigla, titolo, azione
TAVOLE = [
    (1, "0A", "Il parco vuoto", "Nessuno. L'altalena è ferma, la camera avanza piano."),
    (SOFFIO_0, "0A", "Arriva il vento", "Un soffio da sinistra piega l'erba e porta foglie e petali."),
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
# cambia l'ampiezza, mai il tempo. Nella 3 non oscilla: trema.
_VUOTA = [(1, 0), (SOFFIO_0 + 4, 0), (63, -13), (97, 12), (131, -12), (165, 10), (199, -8), (233, 6)]
_PASSO = lambda a, gradi: [(a + 34 * i, gradi * (-1) ** i) for i in range(8)]
_SOFFIO = [(385, 0), (SOFFIO_4, 0), (426, -11), (460, 10), (494, -9), (528, 8), (562, -6.5), (596, 5.5)]
_GESTO = [(528, 8), (562, -6.5), (596, 5.5), (630, -9), (664, 12), (698, -17), (732, 20), (766, -25), (800, 28)]
ESTREMI = {
    "0a": _VUOTA, "0b": _VUOTA, "1": _VUOTA, "2a": [(1, 0), (FINE, 0)], "2c": [(1, 0), (FINE, 0)],
    "3": [(289, 0), (301, 2), (314, -2), (327, 3), (340, -2.5), (352, 4), (364, -2), (376, 1), (388, 0)],
    "4": _SOFFIO, "4b": _SOFFIO, "4c": _SOFFIO,
    "5a": _GESTO, "5b": _GESTO,                          # si sta spegnendo; il primo gesto la riprende
    "6": _PASSO(732, 28), "7": _PASSO(800, 40), "8": _PASSO(936, 36),
}


def scena(f):
    return next(k for k, ((a, b), _) in SCENE.items() if a <= f <= b)


def angolo(f, s=None):
    E = ESTREMI[s or scena(f)]
    i = next(i for i in range(len(E) - 1) if f <= E[i + 1][0])
    (a, x), (b, y) = E[i], E[i + 1]
    return x + (y - x) * (1 - math.cos(math.pi * (f - a) / (b - a))) / 2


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
