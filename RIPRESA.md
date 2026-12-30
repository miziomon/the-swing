# Da dove riprendere (30/12/2026, mattina)

**Il film c'è**: `bozze/the-swing-v1.mp4`, 65 secondi, 1920x804. Fotogrammi in `render/finale` (più `calda/` per il passaggio di luce fra 5a e 5b e `oltre/` con 8 fotogrammi di scorta a ogni stacco da ritoccare). Nessun processo in corso.

Rimontarlo costa un minuto e mezzo: `.venv/Scripts/python.exe src/animatic_video.py render/finale bozze/the-swing-v1.mp4 film`.
Rifare solo alcuni fotogrammi: cancellarli da `render/finale` e lanciare `bash render/finale.sh`, che rende solo quelli mancanti (circa 13 secondi l'uno). Al massimo due Blender insieme.

## Il prossimo passo
Gli stacchi con Maurizio: 2,5, 8,7 e 12,0 secondi, dissolvenza a 33. Con i fotogrammi di scorta si spostano di un terzo di secondo senza rendere niente.

## Deciso
- Maglietta verde salvia con dinosauro crema. Titolo **The Swing**, titoli in inglese, nero alla fine.
- Musica Lyria B, risata Pixabay, vento-6 con folate, cigolio-3, cicale-2.
- L'apertura lenta resta.

## Aperto
- Il repository è privato: il link nei titoli dà errore a chi non ha accesso. Renderlo pubblico lo decide lui, e prima va ripulito (`docs/CONVERSAZIONE.md` contiene i suoi messaggi).
- Condizioni d'uso di Lyria e Pixabay da verificare prima di pubblicare il film.
- Un Blender interrotto a forza lascia `render/.gpu` e blocca gli altri: se nessun Blender è in corso, toglierlo.
