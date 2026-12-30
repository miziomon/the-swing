> **Notte fra 29 e 30/12: render finale in corso** (`bash render/finale.sh`, partito verso l'1:25, fine prevista 7:30). Tutte le scene hanno l'ok di un revisore (REVISIONI, sezione 34). Se si interrompe: nessun Blender in corso, `rmdir render/.gpu`, poi di nuovo `bash render/finale.sh`, che riparte da dove era arrivato. Registri in `render/fin1.txt`, `fin2.txt`, `fin3.txt`.
> Dopo: `.venv/Scripts/python.exe src/animatic_video.py render/finale bozze/the-swing-v1.mp4 film`, controllare durata, audio, dissolvenze e titoli. Gli stacchi (2,5, 8,7 e 12,0 secondi, dissolvenza a 33) si vedono con Maurizio dopo il film.
> Da rifare alla fine, con il battito corretto (`CHIUSO` in movimento.py): cancellare da `render/finale` 335-340, 397-402, 421-426, 571-576, 649-654, 727-732 e rilanciare `finale.sh`.
> Al massimo due Blender insieme.

# Da dove riprendere (29/12/2026, sera)

Terzo animatic consegnato: `bozze/animatic-v3-the-swing.mp4` (47 s più 21 di titoli). Il secondo resta in `bozze/animatic-v2-leonardo-altalena.mp4`, con le pose in `render/animatic2` e il tag git `animatic-v2`. Poi la prova di movimento, tutto il film a colori piatti: `bozze/prova-movimento-v1.mp4`. Nessun processo in corso.

## Deciso
- Maglietta verde salvia con dinosauro crema. Titolo **The Swing**, titoli in inglese, nero alla fine.
- Musica Lyria B, risata Pixabay, vento-6 con folate, cigolio-3, cicale-2.
- L'apertura lenta resta.

## In attesa di Maurizio
- Il suo parere sulla prova di movimento (REVISIONI, sezione 33) e il via alle correzioni dell'animazione.
- Gli stacchi li vuole vedere dopo (sezione 32, punto 3). Volo e prima spinta nuovi sono nel codice e nella prova, non ancora nell'animatic.

## Aperto
- Il repository è privato: il link nei titoli dà errore a chi non ha accesso. Renderlo pubblico lo decide lui, e prima va ripulito (`docs/CONVERSAZIONE.md` contiene i suoi messaggi).
- Condizioni d'uso di Lyria e Pixabay da verificare prima di pubblicare il film.
- Un Blender interrotto a forza lascia `render/.gpu` e blocca gli altri: se nessun Blender è in corso, toglierlo.
