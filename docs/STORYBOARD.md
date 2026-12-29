# Storyboard (25 s, 600 fotogrammi a 24 fps)

**Versione 3, 29/12/2026**: le stesse 22 tavole in `bozze/storyboard-v3-leonardo-altalena.pdf`, con le sette differenze affiancate allo storyboard approvato il 28 dicembre, le sei correzioni, le prove di sorriso e una pagina che mostra dove si vede lo sforzo. Le differenze aspettano il sì o il no di Maurizio. Il movimento si vede in `bozze/animatic-leonardo-altalena.mp4`.

**Versione 2, 29/12/2026: 22 tavole**, in `bozze/storyboard-leonardo-altalena.pdf`. Tempi, camere, angoli e testi di ogni tavola stanno in `src/tavole.py` (fonte unica); immagini da `src/storyboard.py`, PDF da `src/storyboard_pdf.py`.
I tempi delle scene sono quelli approvati il 28/12. In attesa del sì di Maurizio: le voci «da confermare» del PDF.

| # | Secondi | Fotogrammi | Tavole | Camera |
|---|---|---|---|---|
| 1 | 0-4 | 1-96 | 1A 1B 1C | 35 mm, avanzamento di circa 1 m |
| 2 | 4-7 | 97-168 | 2A 2B 2C | 60, 100 e 50 mm, tre stacchi |
| 3 | 7-12 | 169-288 | 3A 3B 3C 3D | 72 mm laterale |
| 4 | 12-14,5 | 289-348 | 4A 4B 4C | 85 mm sul viso |
| 5a | 14,5-17 | 349-408 | 5A 5B | 64 mm laterale, gambe |
| 5b | 17-19,5 | 409-468 | 5C 5D | 50 mm laterale |
| 6 | 19,5-22 | 469-528 | 6A 6B | 85 mm, segue la testa senza ruotare |
| 7 | 22-25 | 529-600 | 7A 7B 7C | 51 mm quasi frontale |

## Novità della versione 2
- **Fase continua**: dal soffio di vento (fotogramma 311) l'oscillazione non perde il tempo. Tutto avanti a 323, 391, 459, 527 e 595, tutto indietro a 357, 425, 493 e 561. Agli stacchi cambia solo l'ampiezza: 3, 8, 17, 28, 40 gradi. Il vento quindi arriva da dietro e spinge avanti.
- **Scena 6**: la camera solidale con l'altalena non regge. Sta 2,9 m davanti al perno e a 24 gradi indietro finisce sotto terra: segue la testa senza ruotare.
- **Scena 6, lato**: spostata a -19 gradi (nella bozza era a +19): dall'altro lato lo stacco 5D-6A invertiva la direzione sullo schermo.
- **Dopo la revisione alla cieca** (sezione 24 di `REVISIONI.md`): nella 3B pedala invece di raccogliere le gambe; gambe sfalsate di profilo in 5B e 5D; 5a inquadrata sotto il collo, con una luce intermedia («primo sole», in `storyboard.prepara`).
- **Per l'animazione**: le bozze di 5b e 6 in `bozze/` mostrano la posa e il lato di prima, valgono le tavole.
- **A 40 gradi** il periodo si allunga del 3% (70 fotogrammi invece di 68): spostare di 1-2 fotogrammi gli apici della 7.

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
