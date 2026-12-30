# Da dove riprendere (30/12/2026, mattina)

**Il film c'è**: `bozze/the-swing-v1.mp4`, 65 secondi, 1920x804. Fotogrammi in `render/finale` (più `calda/` per il passaggio di luce fra 5a e 5b e `oltre/` con 8 fotogrammi di scorta a ogni stacco da ritoccare). Nessun processo in corso.

Rimontarlo costa un minuto e mezzo: `.venv/Scripts/python.exe src/animatic_video.py render/finale bozze/the-swing-v1.mp4 film`.
Rifare solo alcuni fotogrammi: cancellarli da `render/finale` e lanciare `bash render/finale.sh`, che rende solo quelli mancanti (circa 13 secondi l'uno). Al massimo due Blender insieme.

## Versione 2: correzioni pronte nel codice, da rendere (interrotto il 30/12 alle 8:20, computer da spegnere)
Il revisore ha promosso la v1 (quasi tutte le scene 4 o 5) chiedendo tre ritocchi; i dettagli sono in REVISIONI, sezione 34. Già nel codice e provati sui ritagli:
- **Occhio nella camminata** (scena 1): sguardo verso la camera, prima l'occhio sembrava bianco.
- **Denti** (scena 6, 806-818): un filo di luce propria mentre il labbro si alza, prima sembravano gialli.
- **Pantaloncini** (scene 7 e 8): `sb.maglietta_su`, prima la maglietta li copriva. Tolto anche il riflesso bianco fermo su un fiore giallo. Provata solo la 7: la 8 va guardata.
- **Respiro da seduto** (scena 2c): nel codice ma **non ancora provato**, guardare qualche fotogramma prima di rendere tutto.

Per rendere la v2 (circa 370 fotogrammi, 80 minuti): spostare via da `render/finale` 146-208, 249-288, 806-818, 861-1096 e `oltre/1-*`, `oltre/2c-*`; poi `bash render/finale.sh`; poi montare in `bozze/the-swing-v2.mp4` e far rivedere. Ritagli di prova: `render/diag.py`.
Facoltativo, segnalato dal revisore: nella folata (scena 4) gli alberi di sfondo sono immobili.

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
