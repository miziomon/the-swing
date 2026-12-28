# Storyboard approvato (25 s, 600 fotogrammi a 24 fps)

| # | Secondi | Fotogrammi | Inquadratura | Azione | Emozione |
|---|---|---|---|---|---|
| 1 | 0-4 | 1-96 | Campo largo, 35 mm, lento avvicinamento | Parco al sole. L'altalena vuota si muove appena nell'aria. Leonardo entra di lato e si ferma | curiosità |
| 2 | 4-7 | 97-168 | Mezzo primo piano, 50 mm | Guarda l'altalena dal basso in alto, afferra le corde. Stacco: è già seduto, i piedi non toccano terra | attesa |
| 3 | 7-12 | 169-288 | Laterale fissa, 50 mm | Scalcia tre volte fuori tempo. L'altalena trema, si torce, resta lì | sforzo |
| 4 | 12-14,5 | 289-348 | Primo piano, 85 mm | Si ferma, guarda in basso, sospira. Un soffio di vento muove i ricci e dondola appena l'altalena. Lui se ne accorge | delusione, poi idea |
| 5a | 14,5-17 | 349-408 | Dettaglio gambe, 65 mm | Distende le gambe in avanti, le raccoglie indietro: ampiezza 8 gradi | concentrazione |
| 5b | 17-19,5 | 409-468 | Laterale, 50 mm | Stesso gesto, più sciolto: ampiezza 20 gradi, il corpo si inclina all'indietro | scoperta |
| 6 | 19,5-22 | 469-528 | Primo piano solidale con l'altalena, 85 mm | Si accorge che sta andando: occhi, poi sorriso | gioia |
| 7 | 22-25 | 529-600 | Campo largo in controluce, 35 mm | Sale alto (40 gradi) fra luce, petali e polline | libertà |

## Perché regge
- **Fisica**: con corde di 2 m il periodo è di circa 2,8 s (68 fotogrammi). L'altalena non accelera mai per comodità: la crescita passa dagli stacchi, ognuno con un'ampiezza maggiore.
- **Il gesto che si impara si vede**: nella 3 le gambe vanno più veloci del pendolo e fuori fase; nella 5 si distendono mentre l'altalena va in avanti e si raccolgono mentre torna.
- **Rischi ridotti**: corde e non catene, camminata di pochi passi, salita nascosta dallo stacco, mani quasi sempre chiuse sulla corda.

## Deciso
- Il soffio di vento della 4 resta (Maurizio, 28/12/2026).

**Nota sulla 7** (28/12/2026): la camera larga ad altezza bambino non basta, il volo si confonde con montanti e steccato. Da provare una camera bassa e vicina, con Leonardo contro il cielo.

**Nota sulla 5b** (28/12/2026): camera a 10 gradi dal profilo verso il davanti, a 0,45 m di quota, 50 mm (`scena_5b`). Oltre i 18 gradi il montante copre gambe e viso. La corda attraversa il viso per pochi fotogrammi mentre si inclina indietro.

**Nota sulla 7, seconda prova** (28/12/2026): camera quasi frontale in controluce. Prima versione non accolta: all'apice si vedevano suole e mento. Il viso viene prima della sagoma; si prova anche l'apice indietro. Scivolo, panchina e albero ruotati di 25 gradi per liberare il cielo: piccolo falso di continuità accettato.

**Camere scelte** (28/12/2026)
- **5b** (`scena_5b`): altalena a 20 gradi invece di 22, altrimenti la punta della scarpa tocca il montante; ampiezza del gesto 0,6. Intorno alla fase 1,5 la corda copre circa il 43% dell'occhio per pochi fotogrammi.
- **7** (`scena_7`): quasi frontale, quota 0,55 m, 51 mm, a circa 5 m. Fotogramma eroe all'apice avanti; viso e bocca liberi in tutte e cinque le fasi misurate.
- **Bozze (29/12/2026)**, valori in `bozze.SCENE`: nella 5b l'altalena si ferma a 17 gradi, 3 prima dell'apice, per tenere la scarpa fuori dal montante (gesto 0,7 in avanti); nella 3 camera più stretta (72 mm) e gambe che scalciano una per volta.
- **Posa aggiuntiva della 7**, oggi in `lookdev_camere.py`, da portare in `corpo.py` quando i vestiti sono chiusi: testa a -25 gradi all'apice indietro, 0 da seduto, +28 all'apice avanti; cosce 8 gradi più aperte e stinchi 25 gradi più bassi all'apice avanti. Ampiezza del gesto 0,6 indietro e 0,4 avanti. Il fuoco segue il viso (6,5, 5,65 e 4,8 m).
- **Da ricontrollare con la felpa vera**: ingombri e margine dal montante. Il polline davanti a viso e mani va escluso lungo tutto il movimento, non solo nella bozza.
