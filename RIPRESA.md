# Ripresa del lavoro sul sorriso (fermato il 29/12/2026 alle 12:52)

Compito: denti da latte (`DENTI=latte`) e tre gioie nuove (`scoperta`, `felice`, `risata`) su questo worktree, ramo `prova/sorriso`. Lavorare solo qui, `.venv` è una junction da non toccare, nessun push. Questo file e gli aiuti in `render/` si tolgono dal commit finale.

## Fatto (codice, da considerare definitivo salvo sorprese nei render)
- `src/sorriso.py` (nuovo): denti, gengive, lingua e chiavi `bocca_scoperta`, `bocca_felice`, `bocca_risata`, `palpebra_luna` (sx e dx). Cache propria `render/.cache/sorriso_*.pkl`, che non cancella le altre.
- `src/espressioni.py`: interruttore `LATTE`, aggancio in `prepara()`, tre voci in `ESPRESSIONI` e `TEMPI`, `TESTA` (inclinazione della testa). Le 11 funzioni la cui sorgente fa da firma alla cache non sono state toccate.
- `src/pelle.py`: `_denti_latte()`, gengiva più calda, interno della bocca «gola» senza riflessi, solo con `DENTI=latte`.
- `src/prove_sorriso.py` (nuovo): render in studio e in scena, e fogli finali. Le istruzioni sono in testa al file.

## Render in `render/sorriso/` (ignorati da git, restano su disco)
- **Definitivi**: `7C-felice`, `fronte_felice`, `fronte_neutro-concentrazione-1`, `fronte_concentrazione-scoperta-0.35`, `fronte_concentrazione-scoperta-0.7`. `7C-felice` non è ancora stato guardato da vicino.
- **Base per la verifica**: `7C-oggi_base` (codice di partenza, 1600x670, 96 campioni).
- **Provvisori, da rifare**: `7C-risata`, `6B-scoperta`, `6B-felice` (48 campioni, forme precedenti); `fronte_` e `tre_` di `risata` e `scoperta` (inquadratura e forme precedenti); `fronte_scoperta-risata-0.5` (denti di sotto non ancora abbassati); `fronte_gioia`, `bocca*_gioia` e tutti i `*_prima` (piccoli o senza capelli). `occhi_*` e `bocca_*` sono solo prove.

## Come ripartire
Prima controllare il lock `C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/.gpu`: alle 12:52 era con ogni probabilità di un mio Blender fermato durante un render, quindi orfano. Non l'ho tolto: lo decide chi coordina, quando nessun Blender è in esecuzione.
```bash
cd /c/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/wt/sorriso
nohup bash render/riprendi.sh studio > render/finali_s.log 2>&1 &
nohup bash render/riprendi.sh scene > render/finali_c.log 2>&1 &
# quando le due code scrivono FINE:
.venv/Scripts/python.exe src/prove_sorriso.py denti espressioni transizione scene     # jpg in bozze/prove/sorriso/
```
`render/prova.sh` esporta da solo `GPU_LOCK`. Con la GPU contesa ogni render ha impiegato da 1 a 4 minuti: circa 18 immagini mancanti.

## Prossimi passi
1. Lanciare le due code, guardare ogni immagine da vicino (occhi e bocca).
2. Differenza misurata fra `7C-oggi_base.png` e `7C-oggi_dopo.png` (massimo e media): deve essere zero. Se non lo è, rifare la base dal commit `7f1dccf` per conoscere il rumore del denoiser.
3. Comporre i fogli, scrivere `docs/SORRISO.md` (massimo 25 righe), togliere `RIPRESA.md` e gli aiuti di `render/`, commit con i soli file per nome.

## Scelte e strade scartate
- Denti: due strisce continue con valli morbide e una fessura di 0,09 cm. Fessura di 0,15 sembrava un dente mancante; valli profonde e scure sembravano una dentiera. Avorio `#f7e6ca`: più giallo sembrava sporco nella luce della 7.
- Palpebre: chiudere con `chiusura` positiva insieme a `palpebra_ride` o `palpebra_luna` fa una striscia di pelle doppia sotto l'occhio. Si abbassa la palpebra di sopra con `palpebra_dentro` e `palpebra_fuori` negativi; la guancia cede vicino all'occhio (`cede`).
- `felice` nella prima versione, dal basso, sembrava una smorfia: angoli più alti, bocca più aperta, testa delle sopracciglia più bassa.
- Testa indietro divisa fra osso `collo` e osso `testa`: tutta sulla testa si vede l'attacco del collo sopra lo scollo.
- Denti di sotto abbassati e arretrati: uscivano dal mento o spuntavano a scheggia nella risata.
- Provato (solo numeri) sulla testa del worktree `cinque-anni`: bocche e denti hanno misure sensate.

## Verificato finora
`espressioni.controlla` (forme quasi definitive): denti mai fuori dalle labbra, palpebre mai dentro l'occhio. Passaggio da concentrazione a scoperta pulito al 35% e al 70%.
**Non verificato**: identità senza `DENTI`, forme finali di `risata` e `scoperta`, passaggio da scoperta a risata.

## Giudizio provvisorio
Per la 6 `scoperta`, per la 7 `risata`: è quella che dal basso e da lontano si legge subito come gioia.
