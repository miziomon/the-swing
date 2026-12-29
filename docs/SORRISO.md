# Il sorriso di Leonardo: denti da latte e tre prove

Si accende con `DENTI=latte`. Senza la variabile denti ed espressioni restano quelli di prima. Immagini in `bozze/prove/sorriso/`.

**Che cosa è cambiato**
- Denti: non più una fascia bianca, ma dentini tondi e un po' irregolari, color avorio, con la fessura al centro. Dietro ci sono il buio caldo della bocca e la lingua.
- `scoperta`: occhi grandi, sopracciglia alte, bocca socchiusa. È lo stupore che diventa sorriso.
- `felice`: il sorriso a denti scoperti che piaceva, più aperto e con le guance alte.
- `risata`: bocca aperta, occhi a mezzaluna, testa un po' indietro.

**Consiglio**
- Scena 6: `scoperta`. Gli occhi aperti raccontano che si è appena accorto di farcela, e il passaggio da concentrato è pulito (`transizione.jpg`).
- Scena 7: `risata`. Il viso è piccolo e visto dal basso: la bocca aperta e gli occhi chiusi si leggono subito come gioia. `felice` è l'alternativa più vicina al sorriso di oggi.

**Difetti rimasti**
- `risata`: con la testa indietro, in studio, si vede una linea sottile sul collo sopra lo scollo. Nella 7C non si vede.
- `risata`: molto da vicino, un segno rosa sottile sotto un occhio e una macchia tenue sopra l'altro.
- `felice`: la palpebra di sotto è un po' piatta e a tre quarti lo sguardo resta un filo furbetto.
- `gioia` con i denti nuovi: si intravedono i denti di sotto, a tre quarti come un punto chiaro.
- `scoperta`: le sopracciglia sono un filo malinconiche.

**Verifica senza `DENTI`, sulla 7C**: codice nuovo e codice di `7f1dccf` danno la stessa immagine (differenza media 0,02 su 255, massima 2).
Attenzione: la scena, anche con il codice di prima, esce a caso in due versioni diverse (media 1,02, massima 223, soprattutto sui bordi dei pali). Causa trovata dopo questa prova e corretta in `bozze.monta`: le venature del legno cambiavano dalla seconda scena costruita nello stesso avvio.
Prove: `src/prove_sorriso.py -- scena 7C risata` dentro Blender; `sorriso.py` prepara la cache, `prove_sorriso.py scene denti espressioni transizione` compone i fogli.
