# Leonardo a cinque anni, variante di prova

Si accende con `LEONARDO=cinque` davanti a qualsiasi comando; senza, resta il Leonardo di oggi. Valori in `src/cinque_anni.py`, cache a parte in `render/.cache/cinque/`. La testa di oggi viene deformata in modo liscio dopo il calcolo: corpo, vestiti e pose non cambiano e non si risimula niente. Immagini in `bozze/prove/cinque-anni/`, rifatte con `src/lookdev_cinque.py`.

| | oggi | cinque anni |
|---|---|---|
| testa con i ricci, dal mento | 34,9 cm | 37,3 cm |
| altezza della figura in teste | 3,33 | 3,15 |
| quota degli occhi, dal mento alla cima del cranio | 42% | 37% |
| dagli occhi all'attaccatura dei ricci | 11,2 cm | 14,8 cm |
| larghezza del viso; mandibola rispetto al viso | 24,6 cm; 84% | 26,2 cm; 79% |
| larghezza di un occhio e dell'iride, rispetto al viso | 21,3% e 14,6% | 24,0% e 17,2% |
| orecchio sinistro: altezza e sporgenza, rispetto al viso | 31% e 17% | 24% e 9% |
| collo visibile, dal mento allo scollo | 4,2 cm | 3,1 cm |

- **Viso**: più corto e tondo, mento piccolo e meno in fuori, guance alte, fronte più bombata, naso più piccolo del 24%.
- **Occhi**: più grandi, più bassi e un po' meno tondi. Sopracciglia corte, ad arco e più sottili di un terzo.
- **Ricci**: via il ciuffo in mezzo alla fronte e le ciocche lunghe sul collo. Nuvola tonda di boccoli, fronte aperta ad arco, nuca corta. **Restano** neo sotto l'occhio sinistro, orecchio sinistro appena più sporgente, fessura fra gli incisivi, vestiti e corpo: a figura intera l'età scende meno che nel primo piano.

## Verifiche
Sulle 32 pose di `espressioni.controlla` le palpebre non entrano mai nell'occhio, i denti non escono mai e hanno davanti almeno 1,4 mm di labbro (oggi 0,8). Senza la variabile la 6B è uguale a quella del codice di partenza `7f1dccf`: differenza media 0,02 su 255, massima 1. Rispetto a `render/storyboard/6B.png` entrambe differiscono allo stesso modo (media 0,30, massima 32, venature del palo e steccato): lo scarto non viene dalla variante. Probabile causa: il legno non è ripetibile, due render della 7C con lo stesso codice dell'altalena differiscono sui pali (massima 40, altrove 8).

## Difetti rimasti
- Ricci: da vicino si leggono ancora ciocche tubolari; in cima due ciuffetti isolati, evidenti in controluce nella 7C.
- Con il sorriso di «gioia» visto dal basso (7C) la bocca è un po' più piatta di oggi e il mento arriva quasi allo scollo.
- «Curiosità»: un'ombra morbida fra naso e sopracciglio alzato. Lì la pelle si accavallava ed è stata spianata; nella mesh di oggi la stessa piega c'è, coperta dal sopracciglio più folto.
- «Sforzo»: una riga orizzontale sulle guance gonfie, all'altezza della bocca, che oggi non c'è.

## Se viene scelta
Rendere `cinque` il valore predefinito, rifare storyboard e animatic, riguardare le inquadrature strette (occhi circa 2 cm più bassi) e il battito di ciglia in movimento. Il sorriso nuovo su questo viso è provato in due tavole (`6B-scoperta.jpg`, `7C-risata.jpg`, con `LEONARDO=cinque DENTI=latte`) e regge senza ritocchi.
