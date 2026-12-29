> **Notte del 29/12, lavoro in corso.** Maurizio ha dato il via: animazione vera in tre gruppi (altalena e gambe; camminata e mano; viso), prova a colori piatti e revisore dopo ogni gruppo, poi render finale appena il revisore dice ok a tutto. Gli stacchi dopo il render finale.
> Codice: `src/animatic.py` (`recita`), `src/movimento.py`, `src/cammino.py`. Prove in `render/mv2`. Prova: `bash src/animatic.sh piatto=1 passo=1 w=1280 spp=6 dove=render/mv2 SCENE`. Finale: `bash src/animatic.sh mosso=1 passo=1 w=1920 spp=64 riprendi=1 dove=render/finale SCENE` (con 5a+ e 5b+), 10-20 s a fotogramma, circa 5 ore. Al massimo due Blender insieme; se uno viene ucciso, `rmdir render/.gpu`.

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
