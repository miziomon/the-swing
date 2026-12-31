# The Swing

Un bimbo e un'altalena libera. Poi un soffio di vento e capisce come dondolarsi. Le cose nuove si imparano così, provando, un tentativo alla volta.

*The Swing* è un corto animato senza dialoghi, fatto con Blender 5.2 (Cycles) e generato da codice. Modelli, materiali, luci e movimenti nascono da script Python: nessun modello, texture o animazione scaricati. Storia e regia sono di Maurizio Pelizzone, il codice è di Claude.

[![The Swing](bozze/miniature/the-swing-miniatura-4-vento-corsivo.jpg)](bozze/the-swing-v2.1.mp4)

**[Guarda il film](bozze/the-swing-v2.1.mp4)**: 46 secondi più 19 di titoli, 1920x804, 24 fotogrammi al secondo.

## Come è cresciuto

| Tappa | File |
|---|---|
| Prime prove del parco in 3D | [`bozze/fase1/parco/`](bozze/fase1/parco/) |
| I tre stili a confronto | [`bozze/confronto-stili.jpg`](bozze/confronto-stili.jpg) |
| Storyboard, tempi e tavole | [`docs/STORYBOARD.md`](docs/STORYBOARD.md) |
| Animatic, terzo taglio | [`bozze/animatic-v3-the-swing.mp4`](bozze/animatic-v3-the-swing.mp4) |
| Prova di movimento a colori piatti | [`bozze/prova-movimento-v1.mp4`](bozze/prova-movimento-v1.mp4) |
| Il film, versione 1 | [`bozze/the-swing-v1.mp4`](bozze/the-swing-v1.mp4) |
| La revisione della versione 1 e le 40 correzioni | [`docs/REVISIONE-THE-SWING-V1.md`](docs/REVISIONE-THE-SWING-V1.md), [`docs/CORREZIONI-V2.md`](docs/CORREZIONI-V2.md) |
| Prova della versione 2, a colori piatti | [`bozze/the-swing-v2-prova-2.mp4`](bozze/the-swing-v2-prova-2.mp4) |
| **Il film, versione 2.1** | [`bozze/the-swing-v2.1.mp4`](bozze/the-swing-v2.1.mp4) |

Un'immagine per ogni tappa è in [`docs/diario/`](docs/diario/). A ogni passo un revisore indipendente ha guardato solo le immagini: voti e difetti, anche quelli rimasti aperti, sono in [`docs/REVISIONI.md`](docs/REVISIONI.md).

## Le scelte principali

| Scelta | Chi |
|---|---|
| Un bambino di cinque anni, ricci scuri, che impara ad andare in altalena da solo | Maurizio |
| Tutto da codice. Prima i disegni 2D come riferimento, poi il 3D | Maurizio |
| Formato cinema 2,39:1 | Maurizio |
| Stile originale, dopo due prove: una vicina a *Flow* e una pittorica | Maurizio |
| Maglietta verde salvia con un dinosauro crema al posto della felpa | Maurizio |
| Apertura sul parco vuoto, chiusura che si allontana e sfuma al nero | Maurizio |
| Un soffio di vento gli fa sentire il ritmo; lo stesso vento, con le stesse foglie, apre il corto | Claude |
| L'altalena non accelera mai: la crescita passa dagli stacchi | Claude |
| La luce diventa dorata solo dopo la prima spinta riuscita | Maurizio, nella revisione |
| Titoli di coda in inglese, che scorrono come al cinema | Maurizio |

## Il prompt iniziale

Parole di Maurizio, 28/12/2026, riportate alla lettera. Il seguito è in [`docs/CONVERSAZIONE.md`](docs/CONVERSAZIONE.md), il piano approvato in [`docs/PIANO.md`](docs/PIANO.md).

> https://maurizio.mavida.com/2026/12/07/blender-ai-keep-warm/ In questo articolo avevamo raccontato come con Blender si possano creare dei corti incredibilmente. Vorrei fare un esperimento e crearne uno anch'io, utilizzando parte dei prompt, ma, se necessario, migliorandolo ulteriormente. In questo caso voglio dare io l'incipit per quanto riguarda la storia, ovvero un parco giochi con prati fiori ed alberi, un'altalena, una giornata di Sole. si avvicina a quest'altalena, inizialmente non riesce ad andare e poi, in un movimento dolce e ripetitivo, inizia a muovere le gambe e l'altalena inizia a muoversi e lui sorride perché ha imparato ad andare sull'altalena. Voglio tutto lo studio dei personaggi. Voglio, come dice il prompt, un risultato da studio di animazione. Questo corto può durare 15, 20, 30 secondi al massimo. Prima di passare alla fase di rendering finale che so essere molto molto lunga voglio prima approvare i concept, vedere una prova del rendering de Marco, del bimbo, insomma incomincio a ragionare per creare qualcosa di veramente meraviglioso. Crea una nuova cartella sotto Experiment. in cui salvare tutti gli script e poi inizia piano piano a lavorare. Fai fare sempre una revisione indipendente sulla qualità dei personaggi e se serve pianifica un lavoro oppure fai fare il lavoro ad agenti diversi. In questo momento non voglio il lavoro finito, voglio prima vedere le bozze del lavoro in modo da verificare se la direzione può andare bene. useremo gli stessi strumenti utilizzati da quel progetto se serve vai a verificare le librerie particellari cercane altre insomma fai tutta la raccolta di materiale necessaria Per il momento non pensare alla musica, su quella magari ci ragioniamo in un altro momento.

## Come si lancia

Servono Blender 5.2, una scheda video con OptiX, FFmpeg e un ambiente `.venv` con Python 3.12 (numpy, scipy, opencv, scikit-image, pillow).

```bash
bash src/animatic.sh film=1 piatto=1 passo=1 w=960 spp=8 riprendi=1 dove=render/prova           # prova a colori piatti di tutto il film
bash src/animatic.sh film=1 mosso=1 passo=1 w=1920 spp=64 riprendi=1 dove=render/finale \
     0a 0b 1 2a 2c 3 4 4b 4c 5a 5a+ 5b 5b+ 6 7 8                                                 # fotogrammi a qualità piena; se si interrompe, riprende
.venv/Scripts/python.exe src/animatic_video.py render/finale film.mp4 film                      # musica, suoni, titoli e montaggio
bash src/gpu.sh src/lookdev_PARTE.py ...                                                        # prove di una parte: testa, corpo, ricci, pelle, vestiti, parco, camere
.venv/Scripts/python.exe src/miniature.py                                                       # miniature per YouTube
```

I tempi delle scene sono in `src/taglio.py`, inquadrature e recitazione in `src/animatic.py`, i movimenti in `src/movimento.py`. Il file della risata non è nel repository, perché la licenza Pixabay non permette di ridistribuirlo da solo: va scaricato dalla pagina indicata in [`docs/RIFERIMENTI.md`](docs/RIFERIMENTI.md) e messo in `musica/risata/`.

## Cartelle

`src/` codice. `docs/` prompt, stile, storyboard, riferimenti, revisioni. `concept/` disegni 2D di riferimento, che nel film non compaiono. `musica/` brani e suoni. `bozze/` ciò che va guardato. `render/` prove e intermedi, fuori dal repository.

## Misure (RTX 3060 Laptop, 6 GB)

| Prova | Risultato |
|---|---|
| Un fotogramma del film, 1920x804, 64 campioni, con il mosso | 9-16 s |
| Il film intero, versione 2 | circa 1.260 fotogrammi, circa 5 ore e mezza |
| Memoria di Blender durante il render | 3,7 GB di RAM all'avvio, 4,7 più avanti |

I fotogrammi sono più di quelli del film perché, mentre la luce passa dal giorno al tramonto, ognuno si rende due volte e poi si mescola.

## Decisioni tecniche

- **Ricci**: ciocche a elica generate in Python e rese come hair curves. Si muovono con una molla scritta in Python: con quella di Blender le eliche si srotolano.
- **Vestiti**: simulazione in cache, circa 5 minuti se cambiano `corpo.py`, `geo.py` o il calcolo in `vestiti.py`.
- **Altalena**: un pendolo con il suo periodo vero, quasi tre secondi fra andata e ritorno.
- **Movimento**: `src/animatic_video.py` monta, e un controllo a parte ha confrontato ogni fotogramma con il successivo per trovare gli scatti.

## La storia nei commit

Il repository è nato il 29/12/2026, a lavoro già cominciato. I commit fino al tag `storyboard-v2` sono una ricostruzione: la data dell'autore è quella vera del lavoro, quella del commit no. Non tutti i commit intermedi si possono rilanciare da soli.

## Crediti

- Musica: «Playground Swing», generata con Lyria 4 (Google).
- Risata: «Boy Giggling, Playful Laugh» di virtualzero, da Pixabay.
- Suoni del parco: Borgory (vento), kvgarlic (cicale), DanielVega (altalena), da Freesound.
- Disegni preparatori: Nano Banana (Google).
- Ispirato a [Keep Warm](https://github.com/awesomeguy2323/keep-warm) di awesomeguy2323: studiato, mai copiato.
