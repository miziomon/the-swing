# Leonardo e l'altalena

Corto animato muto generato da codice con Blender 5.2 (Cycles). Leonardo ha cinque anni, trova un'altalena libera in un parco pieno di sole e all'inizio non riesce ad andare. Poi un soffio di vento gli fa capire il ritmo. Modelli, materiali, luci e pose nascono da script Python: nessun modello, texture o animazione scaricati.

![Il volo](bozze/scena-7-volo.png)

**Stato (29/12/2026)**: pronte le prove di stile, il Leonardo di cinque anni, il sorriso, lo storyboard con le differenze a confronto e l'animatic. Si aspettano le scelte di Maurizio. Animazione e render finale non sono cominciati.

| Da guardare | File |
|---|---|
| I tre stili a confronto | [`bozze/confronto-stili.jpg`](bozze/confronto-stili.jpg) |
| Leonardo di oggi e a cinque anni | [`bozze/confronto-leonardo.jpg`](bozze/confronto-leonardo.jpg) |
| Storyboard, versione 3 | [`bozze/storyboard-v3-leonardo-altalena.pdf`](bozze/storyboard-v3-leonardo-altalena.pdf) |
| Animatic, senza audio | [`bozze/animatic-leonardo-altalena.mp4`](bozze/animatic-leonardo-altalena.mp4) |
| Tutte le prove | [`bozze/prove/`](bozze/prove/) |
| 25 secondi o di più? | [`docs/DURATA.md`](docs/DURATA.md) |

## Il prompt iniziale
Parole di Maurizio, 28/12/2026, riportate alla lettera. Tutta la conversazione è in [`docs/CONVERSAZIONE.md`](docs/CONVERSAZIONE.md), il piano approvato in [`docs/PIANO.md`](docs/PIANO.md).

> https://maurizio.mavida.com/2026/12/07/blender-ai-keep-warm/ In questo articolo avevamo raccontato come con Blender si possano creare dei corti incredibilmente. Vorrei fare un esperimento e crearne uno anch'io, utilizzando parte dei prompt, ma, se necessario, migliorandolo ulteriormente. In questo caso voglio dare io l'incipit per quanto riguarda la storia, ovvero un parco giochi con prati fiori ed alberi, un'altalena, una giornata di Sole. si avvicina a quest'altalena, inizialmente non riesce ad andare e poi, in un movimento dolce e ripetitivo, inizia a muovere le gambe e l'altalena inizia a muoversi e lui sorride perché ha imparato ad andare sull'altalena. Voglio tutto lo studio dei personaggi. Voglio, come dice il prompt, un risultato da studio di animazione. Questo corto può durare 15, 20, 30 secondi al massimo. Prima di passare alla fase di rendering finale che so essere molto molto lunga voglio prima approvare i concept, vedere una prova del rendering de Marco, del bimbo, insomma incomincio a ragionare per creare qualcosa di veramente meraviglioso. Crea una nuova cartella sotto Experiment. in cui salvare tutti gli script e poi inizia piano piano a lavorare. Fai fare sempre una revisione indipendente sulla qualità dei personaggi e se serve pianifica un lavoro oppure fai fare il lavoro ad agenti diversi. In questo momento non voglio il lavoro finito, voglio prima vedere le bozze del lavoro in modo da verificare se la direzione può andare bene. useremo gli stessi strumenti utilizzati da quel progetto se serve vai a verificare le librerie particellari cercane altre insomma fai tutta la raccolta di materiale necessaria Per il momento non pensare alla musica, su quella magari ci ragioniamo in un altro momento.

## Le scelte fatte
| Quando | Scelta | Chi |
|---|---|---|
| 28/12 | Si chiama Leonardo, cinque anni, capelli scuri e ricci | Maurizio |
| 28/12 | Tutto da codice. Prima illustrazioni 2D come riferimento, poi il 3D | Maurizio |
| 28/12 | Formato cinema 2,39:1, 1920x804, 24 fotogrammi al secondo | Maurizio |
| 28/12 | Leonardo versione B: felpa verde salvia, ricci morbidi (il revisore preferiva la C) | Maurizio |
| 28/12 | Parco 4, con un'altalena un po' più moderna | Maurizio |
| 28/12 | Il soffio di vento resta: è lui a dare il ritmo | Maurizio |
| 28/12 | Dinamica dei ricci con una molla in Python: con quella di Blender le eliche si srotolano | Claude, dopo le prove |
| 29/12 | L'altalena non accelera mai: la crescita passa dagli stacchi, da 3 a 40 gradi | Claude |
| 29/12 | La direzione va bene, serve uno storyboard più preciso | Maurizio |
| 29/12 | Prove di stile (alla *Flow* e pittorico) e un Leonardo più vicino ai cinque anni, senza toccare quello di oggi | Maurizio |
| 29/12 | Sforzo a labbra strette: decisione rimandata | Maurizio |
| 29/12 | Il sorriso a denti scoperti e bocca semiaperta piace: altre prove, verso la risata | Maurizio |
| 29/12 | Le prove cambiano una cosa per volta: gli stili sul Leonardo di oggi, i cinque anni nello stile di oggi | Claude |
| 29/12 | Durata: consigliati 31-33 secondi. Il primo parere, 45-50, è cambiato dopo la lettura alla cieca dell'animatic | Claude |
| Aperte | Stile, quale Leonardo, quale sorriso, le sette differenze dello storyboard, la durata | Maurizio |

Ogni passo ha avuto un revisore indipendente che vedeva solo le immagini. Voti e difetti, anche quelli rimasti aperti, sono in [`docs/REVISIONI.md`](docs/REVISIONI.md).

## L'ultima richiesta
Parole di Maurizio, 29/12/2026.

> vorrei capire meglio alcune cose: i ricci e i denti adesso sono a posto? le cose da sistemare le hai sistemate tutte? la direzione mi piace abbastanza anche se Leonardo mi sembra molto simile al protagonista di Luca (film animazione walt disney). vorrei fare alcune prove per del punto di vista artistico provando due stili leggermente diversi. il primo con un stile più vicino a flow (film di anaimazione fatto con blender ci cui sul blog c'è articoo in bozza) ed un altro con uno stile più pittorico, come se fosse "disegnato". per queste due prove fare solo 4/5 rendering per vedere la resa. per quando riguarda leonardo si mi piacerebbe portarlo verso i 5 anni. anche in quel caso fai una prova senza eliminare quello fatto sino ad oggi in modo da poter decidere quale usare. per quando rigaurda lo "sforzzo a labbra strette" non riesco a capire in qualhe sezione dello storyboard poterlo vedere quindi questa decisione la rimanderei. per quanto riguada i cambi procedi e rifai lo story board facendomi vedere le differenze in modo che possa valutarle. per quando riguarda il sorreiso a denti scoperti e poca semi aperta mi piace molto, su quello magari fai una paio di prove in più in modo che sia un sorriso/risata che trasmetta gioia e scoperta. oltre a questo vorrei che preparassi un animatic (senza audio). nel mentre crea anche un repo sotto miziomoni e chiamalo "leonardo_altalena". in cui se riesci ricostrutire la storia del progetto con divcerse commit riportando nel readme il promot inziale, le scelte fatte ed anche questo stesso promot per avere lo storico della nostra conversazione. un ultima cosa: se la durata di questa animazione fosse più lunga portala a 50/60 secondi cosa ne pensi? pensi che si possa sviluppare meglio l'aniamazione o ritienti che 25 secondi siano sufficenti?

## La storia nei commit
Il repo è nato il 29/12/2026, quando il lavoro era già cominciato. **I commit fino al tag `storyboard-v2` sono una ricostruzione**: la data dell'autore è quella vera del lavoro, quella del commit no.
- Il codice di testa, corpo, ricci, pelle, espressioni, vestiti e prime bozze viene da copie salvate a ogni revisione.
- Dove la copia mancava (base tecnica, concept, natura del parco) c'è il file nella sua ultima versione. Lo stesso vale per i documenti, tranne il primo storyboard; `REVISIONI.md` cresce una sezione alla volta.
- Quindi non tutti i commit intermedi si possono rilanciare da soli.
- `docs/diario/` ha un'immagine per ogni tappa.

## Come si lancia
```bash
bash src/gpu.sh src/bozze.py -- NOME       # una bozza da zero (nomi in testa a bozze.py); con w=960 spp=32 suff=_x è una prova in render/bozze/
bash src/gpu.sh src/bozze.py -- tempi NOME # secondi a 64 e 128 campioni
bash src/tavole.sh [w=960 spp=32 dove=render/storyboard/prova] [1A 2B ...]   # tavole dello storyboard; testi e tempi in src/tavole.py
.venv/Scripts/python.exe src/storyboard_pdf.py   # PDF dello storyboard
blender -b --factory-startup -P src/animatic.py -- 1 3 4 5a 5b 6 7   # pose dell'animatic; riprendi=1 salta quelle fatte
.venv/Scripts/python.exe src/animatic_video.py   # monta l'animatic
.venv/Scripts/python.exe src/confronto.py        # fogli di confronto degli stili e dei due Leonardo
bash src/gpu.sh src/lookdev_PARTE.py ...   # prove di una parte: testa, corpo, ricci, pelle, vestiti, parco, camere
python src/concept.py [nome ...]          # concept 2D mancanti, circa 0,10 $ l'uno
```
Le prove si accendono con due variabili davanti a qualsiasi comando di Blender: `LEONARDO=cinque` per la variante più piccola, `DENTI=latte` per i denti nuovi e le espressioni `scoperta`, `felice`, `risata`. Senza, tutto resta com'era. I due stili hanno uno script ciascuno: `src/stile_flow.py` e `src/stile_pittorico.py` con `src/finitura_pittorica.py`. Dettagli e limiti in `docs/STILE-FLOW.md`, `docs/STILE-PITTORICO.md`, `docs/CINQUE-ANNI.md`, `docs/SORRISO.md`.

**Da risolvere prima dei render lunghi**: la scena 7 esce a caso in due versioni un po' diverse da un avvio all'altro di Blender, soprattutto sui bordi illuminati dei pali. Con fotogrammi resi in più avvii darebbe uno sfarfallio. Su sei avvii la scena costruita ha modelli, luci e fibra del legno identici; cambia solo l'ordine degli angoli delle facce nei giunti fra corda e seduta. Che sia questo a cambiare i pali non è dimostrato: la causa resta aperta. Intanto conviene rendere ogni scena in un solo avvio.

`.venv` (Python 3.12: numpy, scipy, opencv, scikit-image, pillow) serve per la finitura: il Python di Blender ha solo numpy.

## Cartelle
`docs/` prompt, stile, storyboard, riferimenti, revisioni. `src/` codice. `concept/` immagini 2D di riferimento. `render/` prove e intermedi. `bozze/` ciò che va guardato.

## Misure (RTX 3060 Laptop, 6 GB)
| Prova | Risultato |
|---|---|
| 12.600 capelli ricci, 220.000 fili d'erba, pelle con subsurface, 1920x804, 64 campioni | 11,6 s compreso il caricamento, picco 2,3 GB di sistema |
| Scene del film, 1920x804, 128 campioni, senza motion blur | 13-23 s con Leonardo, 12 s il parco vuoto; picco 2,1 GB |
| Motion blur sulla scena 7 | meno di 1 s in più, picco 2,35 GB |
| Hair Dynamics XPBD, 300 ciocche guida, 100 fotogrammi | 28 ms a fotogramma, nessun errore numerico |

**Stima del render finale**: circa 3 ore di GPU per 600 fotogrammi a 128 campioni (2,7-3,3 h: fotogrammi dello storyboard per i secondi misurati nelle bozze). Stimate per somiglianza le scene 1, 2 e 5a. Non misurati: posa, vestiti e ricci da aggiornare a ogni fotogramma, passate di prova, un eventuale calo di potenza della GPU (una volta è scesa a 32 W, con tempi quasi quadrupli).

## Decisioni tecniche
- **Ricci**: ciocche a elica generate in Python e rese come hair curves. Funziona.
- **Dinamica dei ricci**: molla in Python. Hair Dynamics è stabile, ma nelle 4 rigidezze provate le eliche si srotolano (punte spostate di 20-30 cm su ciocche alte 7,5 cm).
- **Vestiti**: simulazione in cache, circa 5 minuti se cambiano `corpo.py`, `geo.py` o il calcolo in `vestiti.py` (serve `.venv`).
- **Un render alla volta**: `src/gpu.sh` mette in coda gli script.
- Il codice di Keep Warm non ha licenza: studiato, mai copiato.
