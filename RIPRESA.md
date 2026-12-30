# Da dove riprendere (30/12/2026, mezzogiorno)

**Il film v1 c'è**: `bozze/the-swing-v1.mp4`, 65 secondi. I suoi fotogrammi sono in `render/finale-v1` (completi, con `calda/` e `oltre/`): non toccarli, servono per i confronti.

## Versione 2, in lavorazione sul ramo `feature/revisione-the-swing-v1`
Maurizio ha scritto la revisione della v1 (`docs/REVISIONE-THE-SWING-V1.md`) e vuole **tutte** le indicazioni realizzate prima di un solo render. L'elenco numerato con lo stato è `docs/CORREZIONI-V2.md`.

1. Animazione, in tre copie di lavoro con un ramo ciascuna: `render/wt/v2a` (vento, altalena, presa), `v2b` (viso, gambe, prima spinta), `v2c` (inquadrature, luce, sorriso). Regole comuni in `render/wt/BRIEF.md`. Se il computer si è spento, guardare l'ultimo commit di ogni ramo e riprendere da lì.
2. Unire i tre rami e fare la prova a colori piatti di tutto il film, con una revisione indipendente fatta da chi **non conosce la storia** (le due domande del documento).
**Il render finale NON va lanciato da soli** (Maurizio, 30/12 pomeriggio): vuole prima guardare la prova, `bozze/the-swing-v2-prova-1.mp4`, e lo farà partire quando è a casa. Comando: `bash render/finale-v2.sh`.
3. Un solo render, in una cartella nuova `render/finale-v2` (`film=1` rende solo ciò che si vede con gli stacchi di `tg.STACCHI`): circa 1.400 fotogrammi, 6 ore con un Blender.
4. Montare `bozze/the-swing-v2.mp4` (più la copia con la risata a -2 dB, `RISATA_DB=-2`), controllarla con `render/scarti.py`, farla rivedere.

Montaggio, suono e titoli: stacchi già in `tg.STACCHI`, confronti con `render/stacchi.py`, suono già cambiato e mai ascoltato.

## Deciso
- Le prove video non si sovrascrivono mai: ogni versione ha il suo numero (`the-swing-v2-prova-1.mp4`, `-2`...), per vedere anche l'evoluzione (30/12).
- Maglietta verde salvia con dinosauro crema. Titolo **The Swing**, titoli in inglese, nero alla fine.
- Musica Lyria B, risata Pixabay, vento-6 con folate, cigolio-3, cicale-2.
- L'apertura lenta resta. I titoli di coda restano quelli della v1, lunghi e a scorrimento (30/12).

## Aperto
- Il repository è privato: il link nei titoli dà errore a chi non ha accesso. Renderlo pubblico lo decide lui, e prima va ripulito (`docs/CONVERSAZIONE.md` contiene i suoi messaggi).
- Condizioni d'uso di Lyria e Pixabay da verificare prima di pubblicare il film.
- Un Blender interrotto a forza lascia `render/.gpu` e blocca gli altri: se nessun Blender è in corso, toglierlo.
