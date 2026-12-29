# Ripresa del lavoro: Leonardo a cinque anni

Pausa del 29/12/2026 alle 12:55 per riavvio. Ramo `prova/cinque-anni`, partito da 7f1dccf. Da togliere prima del commit finale. `render/` non e' nel repo ma resta sul disco.

## Il compito
Variante di Leonardo piu' piccola (5 anni, oggi ne dimostra 6-7) e meno simile al protagonista di *Luca*, accanto a quella di oggi, che resta intatta e predefinita. Si accende con `LEONARDO=cinque`. Consegne in `bozze/prove/cinque-anni/`, jpg qualita' 92:
1. `confronto.jpg` (oggi e variante: fronte, tre quarti, profilo), 2. `figura.jpg` (figura intera), 3. `espressioni.jpg` (sette espressioni),
4. tavole 1C, 4B, 5D, 6B e 7C (`scena-7-volo`) a 1600x670 con la variante, 5. `docs/CINQUE-ANNI.md`, massimo 30 righe.
In piu': misurare che senza la variabile la 6B sia uguale a `render/storyboard/6B.png`. Commit solo dei file del lavoro, per nome, nessun push. Rapporto finale breve: percorsi, cosa cambia, difetti, eta' apparente e somiglianza con *Luca* dette con onesta'.
Vincoli: lavorare solo in questo worktree, `.venv` e' una junction da non toccare, `GPU_LOCK` sempre esportato, un render alla volta, al massimo due Blender e due tavole insieme, immagini da guardare da vicino prima di dirle risolte.

## Finito
- Codice: `src/cinque_anni.py` (valori, deformazione, sopracciglia, ricci), agganci in `leonardo.py`, `espressioni.py`, `pelle.py`, `ricci.py`, e `src/lookdev_cinque.py`. Cache della variante in `render/.cache/cinque/`.
- In `render/cinque/`, buoni: `oggi_viso_fronte`, `oggi_viso_trequarti`, `cinque_figura_*`, `cinque_espressione_*` tranne curiosita. Viso, ricci ed espressioni guardati: la forma convince.
- `espressioni.controlla` sulla variante, 32 passaggi: palpebre mai nell'occhio (minimo 0,030 mm), denti mai fuori, almeno 1,47 mm di labbro davanti.

## Provvisorio
- `cinque_viso_fronte/trequarti/profilo.png`: hanno la bocca di «gioia», perche' `controlla` lasciava l'ultima espressione. Corretto nel codice, da rifare.
- `cinque_espressione_curiosita.png`: ha un gradino di pelle sopra il sopracciglio. Corretto con `sfuma_orbita` (piega da 177 a 20 gradi, misurata sulla mesh, non ancora vista in un render). Da rifare e guardare.
- `render/storyboard/prova/` (4B e 6B): prove piccole, precedenti a `sfuma_orbita`.
- `docs/CINQUE-ANNI.md`: numeri pronti; Verifiche, Difetti e Se viene scelta sono segnaposto.
- 6B senza variabile (`render/storyboard/base/6B.png`): differenza media 0,30 su 255, massima 32, tutta su palo e steccato; Leonardo e' identico. Causa NON accertata: le mie modifiche non toccano il parco. La prova e' la 6B con il codice di 7f1dccf: se differisce allo stesso modo, la differenza c'era gia' prima.

## Per ripartire
    bash render/ripresa/riparti.sh > render/ripresa/riparti.log 2>&1       # in background: tutti i render che mancano
    .venv/Scripts/python.exe src/lookdev_cinque.py                          # compone le tre tavole
Con la GPU contesa ogni render ha richiesto da 1 a 5 minuti, piu' l'attesa del lock. Se `render/.gpu` esiste e non gira nessun Blender, e' un residuo: chiedere al coordinatore prima di toglierlo.
Script di misura in `render/ripresa/`: `prop.py` (proporzioni), `piega.py` (pieghe), `jac.py` (deformazione), `vista.py` (anteprima senza GPU), `strip.py`. Alcuni hanno percorsi della vecchia scratchpad da correggere.

## Scelte e strade scartate
- La testa si calcola come oggi e poi si deforma (`viso`), attorno agli occhi con una similitudine esatta: palpebre, espressioni e neo seguono da soli. Scartata la sottoclasse di `Testa`: avrebbe richiesto di rifare bocca ed espressioni.
- Non modificare `class Testa`, `geo.py`, `corpo.py` ne' aggiungere chiavi a `PAR`: cambierebbero le cache di oggi. Cambiare `viso` o i ricci non richiede ricalcoli; cambiare `cinque_anni.PAR` si' (circa 10 minuti).
- Ricci: scartata la fila di boccoli tutti uguali, sembravano chiocciole; ora misure diverse e qualche molla.
- Mai lanciare `tavole.sh` senza `dove=`: sovrascriverebbe `render/storyboard/6B.png`, il riferimento. Mai `bozze.py` senza `suff=`: scriverebbe in `bozze/`.
- Il gradino sopra il sopracciglio esiste anche nel Leonardo di oggi, nascosto dal pelo piu' folto: da segnalare nel rapporto.

## Prossimi passi
1. `riparti.sh`, poi guardare viso neutro, curiosita, tavole (collo e scollo, corde, inquadratura con gli occhi 2 cm piu' bassi) e 7C in `render/bozze/`.
2. Confrontare la 6B del codice di partenza (`render/ripresa/codice_commit/render/storyboard/base/6B.png`) con le altre due.
3. Comporre le tavole, copiare 1C, 4B, 5D, 6B, 7C in jpg, finire il documento, togliere questo file, commit, rapporto.
