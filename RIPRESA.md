# Da dove riprendere (29/12/2026, 18:00)

Pausa chiesta da Maurizio: ha chiuso il portatile. Nessun processo in corso.

## Deciso
- **Maglietta** a maniche corte verde salvia con dinosauro crema: «mi piace di più». La felpa è scartata.
- Corto intitolato **The Swing**, titoli di coda in inglese, nero pieno alla fine: già fatti (`src/titoli.py`).
- Musica: Lyria B, abbassata di 3 dB. Risata: Pixabay. **Vento, cigolio e cicale generati da codice non lo convincono**: vuole suoni registrati.

## Da fare, in ordine
1. **Maglietta**, ramo `prova/maglietta` in `render/wt/maglietta` (lavoro interrotto e salvato, NON ancora rivisto: rileggere il diff di `src/vestiti.py`, `src/capi.py`, `src/confronto_capi.py` prima di usarlo). Si accende con la variabile `CAPO`. Restano: una o due pieghe dall'ascella verso il petto, la piega del gomito troppo netta, il controllo di volo, campo largo e gambe raccolte. Anteprime in `render/wt/maglietta/render/capi/maglietta/*_g.png`.
2. Revisione indipendente della maglietta, poi unione in `main`, che ha già le correzioni alla posa e alle scene (commit 608fa52).
3. **Suoni registrati**: vento leggero, cigolio di altalena (o simile), cicale e natura in un parco d'estate. Preferire CC0 o licenza chiara; proporre pochi candidati con link, durata e licenza e farglieli ascoltare. Pixabay blocca lo scaricamento automatico: lì scarica lui.
4. Pose a 1280, un Blender alla volta, circa un'ora. Le pose in `render/animatic2/` sono della versione vecchia: vanno rifatte tutte.
   `bash src/animatic.sh 2a 4 4b 4c 5a 5a+ 5b 5b+ 6 8 7 3 1 2c 0a 0b`
5. `.venv/Scripts/python.exe src/animatic_video.py`, controllo, lettura alla cieca, consegna.

## Aperto
- Il repository è privato: il link nei titoli dà errore a chi non ha accesso. Renderlo pubblico lo decide lui, e prima va ripulito (`docs/CONVERSAZIONE.md` contiene i suoi messaggi).
- Condizioni d'uso di Lyria e Pixabay da verificare prima di pubblicare il film.
