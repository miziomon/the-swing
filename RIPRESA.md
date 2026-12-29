# Da dove riprendere (29/12/2026, sera)

## Deciso
- **Maglietta** a maniche corte verde salvia con dinosauro crema: «mi piace di più». La felpa è scartata.
- Corto intitolato **The Swing**, titoli di coda in inglese, nero pieno alla fine: già fatti (`src/titoli.py`).
- Musica: Lyria B, abbassata di 3 dB. Risata: Pixabay. **Vento, cigolio e cicale generati da codice non lo convincono**: vuole suoni registrati.

## Da fare, in ordine
1. Maglietta: fatta, rivista e unita in `main` (REVISIONI, sezione 30).
2. Pose a 1280: in corso dalle 19:41, registro in `render/animatic2/log.txt`. Se si interrompe, rilanciare `bash src/animatic.sh riprendi=1 0a 0b 2c 4 4b 4c 3 1 2a 5a 5a+ 5b 5b+ 6 8 7` (prima togliere `render/.gpu` se è rimasto).
3. Avvisare Maurizio per email quando Blender ha finito (chiesto da lui).
4. Suoni: cigolio-3 e cicale-2 scelti e montati in `src/suoni.py`. Il vento si sceglie fra vento-3 e vento-7: copiarlo in `musica/suoni/` e cambiare `VENTO`, poi il credito in `src/titoli.py`.
5. `.venv/Scripts/python.exe src/animatic_video.py`, controllo, lettura alla cieca, consegna.

## Aperto
- Il repository è privato: il link nei titoli dà errore a chi non ha accesso. Renderlo pubblico lo decide lui, e prima va ripulito (`docs/CONVERSAZIONE.md` contiene i suoi messaggi).
- Condizioni d'uso di Lyria e Pixabay da verificare prima di pubblicare il film.
