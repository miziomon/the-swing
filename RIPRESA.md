# Ripresa della prova «Flow» (pausa del 29/12/2026, ore 12:53)

File di lavoro: a prova finita vanno tolti dal ramo sia questo sia la cartella `ripresa/`.

## Il compito
Cinque inquadrature (1C, 4B, 5D, 6B, 7C) a 1600x670 in `bozze/prove/flow/<nome>.jpg`, qualità 92, con un look vicino a «Flow»: stesse camere, pose ed espressioni di oggi. In più `movimento.mp4` (12 fotogrammi della 5D) e `docs/STILE-FLOW.md` (massimo 40 righe: che cosa è cambiato e perché, tempi confrontati con i 13-23 s di oggi, limiti, che cosa serve per tutto il film).
Vincoli: si lavora solo in questo worktree, ramo `prova/flow`; unico sorgente nuovo `src/stile_flow.py`, gli altri non si toccano; `.venv` è una junction, non toccarla; tutto da codice, niente materiale scaricato; un render alla volta in tutto il computer (lock `render/.gpu`); al massimo due Blender propri aperti; niente push. Documenti in italiano, caporali, niente trattini lunghi, niente emoji.

## Finito
- `src/stile_flow.py`: il look completo, con `movimento`, `consegna` e `filmato`.
- `bozze/prove/flow/movimento.mp4`: 960x402, 24 fps, 88 fotogrammi (andata e ritorno ripetuti), fatto con il codice attuale.
- Tenuta misurata (`ripresa/misura.py mov`): fuori dalla figura deviazione media 0,000 livelli, massima 0,16. Dentro la figura, tolto il moto con l'optical flow, residuo medio 3,0 livelli; cresce da 1,6 a 4,25 con la velocità (moto da 0,7 a 9,3 px). Guardati i ritagli della testa su tutti i 12 fotogrammi e della figura intera su 4: le macchie restano attaccate alle superfici, si spostano solo i bordi fra luce e ombra.
- Tempi della 5D a 1920x804 (`ripresa/tempi.txt`, GPU non libera del tutto: altri lavori aperti): 7,0-9,7 s di render con 32 campioni, 8,1-9,3 s con 64, più 1,5-2,2 s per la posa. Il primo fotogramma dopo l'avvio può costare molto di più per compilare gli shader (172,8 s nel giro del movimento, a macchina carica).

## Provvisorio
- I cinque JPG in `bozze/prove/flow/` sono dei render delle 11:49-12:03, **precedenti alle ultime correzioni** del codice. Le correzioni: setole quasi tolte dal viso (sembravano barba), bordo acceso dei ricci solo attorno alla chioma, cima delle nuvole smussata (era tagliata dritta), riempimento un po' più chiaro nella luce «oro». La nuova versione è stata vista solo nel ritaglio di 7C (`render/flow/7C_z.png`: ricci e viso a posto) e, per le nuvole, nei fotogrammi del movimento.
- `docs/STILE-FLOW.md` ha solo l'introduzione.
- Manca il confronto della tenuta con il look di oggi (`ripresa/oggi.py`): fermato prima del primo fotogramma.

## Per ripartire
Da Git Bash. Gli script in `ripresa/` hanno già i percorsi giusti; `b.sh` esporta `GPU_LOCK`.
```bash
cd C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/wt/flow
bash ripresa/b.sh src/stile_flow.py 1C 4B 5D 6B 7C          # definitivi, PNG in render/flow
.venv/Scripts/python.exe src/stile_flow.py consegna         # PNG -> bozze/prove/flow/*.jpg
bash ripresa/b.sh ripresa/oggi.py                           # 12 fotogrammi con il look di oggi
.venv/Scripts/python.exe ripresa/misura.py mov oggi         # confronto della tenuta
bash ripresa/b.sh src/stile_flow.py movimento               # solo se cambia il look
.venv/Scripts/python.exe src/stile_flow.py filmato
bash ripresa/b.sh ripresa/prova.py 7C zoom=4,.5,.22 suff=_z # prova veloce, zoom=ingrandimento,x,y
```
`prova.py` riapre le scene già montate `render/flow/banco_*.blend` (fuori da git) e applica solo `trasforma`; con `rifai=1` le rimonta, serve se cambiano ciocche o montaggio.
Alla pausa la cartella `render/.gpu` esisteva ancora (creata alle 12:51:38) e non si sa di chi fosse. Se c'è ancora dopo il riavvio, i render aspettano senza partire.

## Scelte fatte
- EEVEE con Shader to RGB: sole rosso, riempimento verde, cielo blu danno tre misure separate, ridotte a pochi toni e colorate da tavolozze. Uscita in emissione, vista Standard.
- Pennellate in coordinate a riposo dell'oggetto, foschia nello shader, nessun effetto sullo schermo.
- Capelli a nastri pieni, sopracciglia dipinte sulla pelle, occhi piatti con un puntino, niente peluria né ciglia, foglie ed erba a tono unico.
- I ricci sono rigidi con la testa: nel movimento non c'è molla.

## Strade scartate
- Kuwahara o altri filtri nel compositing: scivolerebbero sulle superfici.
- `visible_shadow=False` sull'erba: in EEVEE non agisce sulle istanze, si usa il light linking (`blocker_collection`).
- Bordo acceso sulla pelle: disegna il naso come una linea. Sui ricci, con la sola normale di ciocca accende ogni ciocca, con la sola normale di massa fa una macchia arancio: ora servono entrambe.
- Sopracciglia a peli: seghettate.
- blender.org e cineuropa rispondono 403, cgworld va in timeout.

## Prossimi passi
1. Definitivi, guardati a piena risoluzione (viso, mani, orecchie, cima delle nuvole in 5D), poi `consegna`.
2. `oggi.py` e `misura.py mov oggi`.
3. Completare `docs/STILE-FLOW.md`.
4. Pulizia: `render/flow/banco_*` (circa 2 GB), `RIPRESA.md`, `ripresa/`.
5. Commit finale sul ramo, senza push, e rapporto con percorsi, differenze, tempi, difetti rimasti.
