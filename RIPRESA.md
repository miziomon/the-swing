# Ripresa della prova di stile pittorico

Sospesa il 29/12/2026 alle 12:53 per il riavvio del computer. Ramo `prova/pittorico`, cartella `render/wt/pittorico`.

## Finito
- `src/stile_pittorico.py` (scena, due render, passate in `render/pittorico/<nome>.npz`) e `src/finitura_pittorica.py` (ridipinge, solo processore).
- `bozze/prove/pittorico/`: 1C, 4B, 5D, 6B, 7C a 1600x670 e `movimento.mp4` (12 fotogrammi, 448-459, 960x402, andata e ritorno, 132 fotogrammi). Sono definitivi, fatti con il codice attuale e guardati da vicino.
- Tenuta misurata (`ripresa/tenuta.py`), differenza media su 255 dipinto / render / filtro uniforme: fondo 0,05 / 0,09 / 0,41, figura con moto compensato 3,9 / 4,3 / 9,7.

## Provvisorio
- `docs/STILE-PITTORICO.md`: 47 righe, il limite e' 40; numeri e limiti da correggere (vedi sotto).
- Tempi: nessuna misura pulita. I 15-24 s nel documento vengono da quando il cronometro contava anche l'attesa del lock (1C 15,1; 4B 19,4; 5D 26,7; 6B 99,3; 7C 24,3). Dopo la correzione ci sono solo due fotogrammi a 960 px con altri Blender aperti: 77+6 s e 50+7 s. Finitura: 16-22 s a 1600, 8-12 s a 960, picco 2,9 GB.
- Vento: solo 2 fotogrammi su 5 (`mov_vento_00`, `mov_vento_01`), quindi un solo intervallo. Il render e' stato fermato mentre aspettava la scheda.
- Il giro completo in un comando solo (Blender che lancia la finitura e poi il filmato) non e' mai stato provato: finora sempre `solo=1` e finitura a parte.
- I casi `pannello` e senza `fase` in `monta` sono aggiunti ma non provati: nessuna delle cinque tavole li usa.

## Comandi
Da questa cartella, in Git Bash. Le passate `.npz` sono su disco ma non in git: se ci sono, per ridipingere non serve Blender.
```bash
export GPU_LOCK=C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/.gpu
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
# giro completo e tempo pulito, senza toccare i definitivi
"$B" -b --factory-startup -P src/stile_pittorico.py -- dove=render/pittorico/giro 5D
# vento, 5 fotogrammi, poi il confronto
"$B" -b --factory-startup -P src/stile_pittorico.py -- solo=1 w=960 vento=0.3 quanti=5 movimento
.venv/Scripts/python.exe ripresa/vento.py
# ridipingere una tavola; rifare le misure e il filmato dai PNG
.venv/Scripts/python.exe src/finitura_pittorica.py render/pittorico/4B.npz bozze/prove/pittorico/4B.jpg
.venv/Scripts/python.exe ripresa/tenuta.py mov
python ripresa/film.py
```
`ripresa/vento.py` confrontava due ancore: la seconda e' stata tolta dal codice, quindi ora le colonne «ciuffo» e «cella» danno lo stesso numero. Vale «cella».

## Scelte fatte
- Pennellate nate dalle celle 3D del punto a riposo, non dai pixel: per questo restano attaccate alle superfici.
- Due render: colore a 48 campioni e guida a un campione, risoluzione doppia e bordi netti. Niente sfocatura ne' riflessi.
- Ricci disegnati sulla linea di centro delle ciocche; occhi, bocca e denti restano quelli del render, l'iride si ridisegna solo in piccolo.
- Soglie dei toni e misura delle celle decise sul primo fotogramma e valide per tutta la ripresa. Le tavole si ridipingono una per volta: insieme userebbero le soglie della prima.

## Strade scartate
- Ancorare erba e foglie al singolo ciuffo: con il vento 1,23 contro 1,11 delle celle fisse, nessun vantaggio.
- Ricci come tubi con contorno (sembravano salsicce) o con molte righe (corteccia).
- Pennellate di scarpe e calzini insieme: il blu sbavava sul bianco. Ora sono campiture separate.

## Prossimi passi
1. Giro completo sulla 5D: prova del comando e tempo a computer scarico. Se resta falsato dagli altri lavori, scriverlo.
2. Finire il vento, oppure dire nel documento che un solo intervallo non basta.
3. Documento sotto le 40 righe: togliere «Come si rifa'» (e' gia' nel docstring), correggere i tempi, aggiungere che a 1920 la finitura costa circa 1,4 volte. Precisare che la tenuta e' provata con camera ferma, aria ferma e ricci rigidi. Fra i limiti: occhi, bocca e denti ancora da render; controluce della 7C quasi perso; linee a matita che compaiono (orecchio, dita); cielo ancorato allo schermo. Togliere «treccine», superato.
4. Togliere `ripresa/` e questo file, commit per nome, nessun push, rapporto finale.
