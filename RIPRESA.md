# Da dove riprendere (30/12/2026, mezzogiorno)

**Il film v1 c'è**: `bozze/the-swing-v1.mp4`, 65 secondi. I suoi fotogrammi sono in `render/finale-v1` (completi, con `calda/` e `oltre/`): non toccarli, servono per i confronti.

## Versione 2, in lavorazione sul ramo `feature/revisione-the-swing-v1`
Maurizio ha scritto la revisione della v1 (`docs/REVISIONE-THE-SWING-V1.md`) e vuole **tutte** le indicazioni realizzate prima di un solo render. L'elenco numerato con lo stato è `docs/CORREZIONI-V2.md`.

Animazione, luce, inquadrature e suono sono **fatti e uniti**, con la revisione di chi non conosceva la storia: l'ha capita da solo, compreso il perché delle gambe. Verdetto: via libera.

**Render finale fatto** (31/12/2026, 01:12): `bozze/the-swing-v2.mp4` e `bozze/the-swing-v2-risata-piano.mp4` (risata a -2 dB), 65 secondi. Nessun salto dentro le scene, stacchi controllati. In corso le scorte agli stacchi (stesso comando qui sotto: riprende). Revisione indipendente: pronto (REVISIONI, 36). Da proporre: mano lontana chiusa a 577-600. Poi l'ultima parola di Maurizio su stacchi e risata.

Comando, dalla cartella del progetto in Git Bash: `bash render/finale-v2.sh`. Un Blender, circa 6 ore, si può interrompere e rilanciare. Rende in `render/finale-v2` solo ciò che si vede, monta `bozze/the-swing-v2.mp4` e la copia con la risata a -2 dB, poi rende le scorte agli stacchi. Montaggio già collaudato.

Dopo: `render/muto.py render/finale-v2 ...` per i salti, guardare i fotogrammi, revisione indipendente del film, documenti e commit.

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
