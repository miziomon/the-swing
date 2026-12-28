# Prompt di lavoro

Rielaborazione del prompt originale attribuito a Keep Warm (testo integrale nell'articolo del 7/12/2026).

## Obiettivo
Corto animato muto di circa 25 secondi (massimo 30), 1920x804, 24 fps, Blender Cycles guidato da Python. Ogni modello, texture, rig, luce e animazione nasce dal codice di questa cartella. Ammessi strumenti e librerie, non asset pronti. Le immagini 2D di `concept/` sono riferimenti e non entrano nel film.

## Storia
Vedi `STORYBOARD.md`. Leonardo, 5 anni, impara ad andare in altalena da solo.

## Criteri verificabili
**Modelli**: silhouette pulita da 8 angoli; nessuna sfaccettatura, cucitura o pizzicatura visibile a 1920 px.
**Pelle**: subsurface attivo; almeno tre zone di rossore diverse; nessun riflesso largo e uniforme.
**Occhi**: riflesso presente in ogni primo piano; palpebre che toccano il bulbo senza fessure.
**Ricci**: riccioli distinguibili a mezzo busto; nessun capello che attraversa viso o orecchie.
**Mani**: cinque dita leggibili; presa sulla corda con distanza fra 0 e 3 mm.
**Contatti**: bacino e cosce sulla seduta, senza penetrazioni oltre 3 mm.
**Movimento** (fase successiva): gambe agganciate alla fase del pendolo, nessun piede che scivola, nessuno scatto oltre la soglia dell'audit.
**Immagine**: niente rumore, fireflies, sfarfallio o banding; motion blur a 180 gradi.

## Limiti
- VRAM: picco sotto 5,5 GB sui 6 GB disponibili, un solo render alla volta.
- Tempo del render finale: da fissare dopo le misure della fase 2.

## Metodo
1. Prima il viso, in argilla e senza materiali: se non piace così, non lo salvano i materiali.
2. A ogni passo una revisione indipendente che vede solo immagini, guida di stile e griglia.
3. Si avanza con tutte le voci almeno a 4 su 5. Dopo 3 giri senza progressi si cambia tecnica.
4. Due punti di approvazione: concept, poi bozze 3D. Nessun render lungo prima del secondo.
5. Ciò che l'occhio non vede si misura: contatti, penetrazioni, VRAM, tempo per fotogramma.
