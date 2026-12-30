# The Swing | Revisione critica della v1

30 dicembre 2026 · [Film esaminato](../bozze/the-swing-v1.mp4) · 1920 × 804 · 24 fps · 65,33 s

## Dove il film mi convince e dove mi perde

**Credo alla delusione di Leonardo. Credo alla sua gioia. Ho qualche dubbio su come sia passato dall'una all'altra.** Se dovessi raccontare il corto dopo averlo visto, direi che un soffio di vento aiuta un bambino a dondolarsi. Per arrivare a «osserva le proprie gambe, capisce il ritmo e impara a spingersi» devo fare un piccolo lavoro di interpretazione. È proprio la parte per cui vale la pena spendere un altro giro di animazione.

Il momento migliore è fra 16 e 19,5 secondi. Le sopracciglia salgono al centro, il mento è basso, poi qualcosa gli muove i ricci. Gli occhi cercano in alto e infine scendono. Per una volta so che cosa pensa prima ancora di vedere dove guarda. **Terrei intatta questa pausa.** Anche la risalita del sorriso, dalla bocca tonda agli occhi che si stringono, regge bene un primo piano così lungo.

Il parco ha una sua identità. Il verde della maglietta lega Leonardo all'erba, il controluce stacca i ricci e la radura che all'inizio sembrava aspettare qualcuno alla fine contiene un bambino che potrebbe restare lì per ore. Il difetto ricorrente è che la composizione funziona meglio in posa che in movimento. A volte proprio nel punto in cui dovrei leggere un gesto trovo un palo, una seconda faccia in dissolvenza o due scarpe sovrapposte.

Valuto la v1 come corto autonomo senza dialoghi, a schermo intero. I tempi sono in secondi dall'inizio del file. I fotogrammi partono da 1 come in `src/taglio.py`. Nella tavola «00:08 + 16» indica otto secondi e sedici fotogrammi.

[Apri la tavola a piena risoluzione](the-swing-v1-fotogrammi.jpg)

![Dodici fotogrammi della v1, dalla fermata prima della presa al punto alto del volo](the-swing-v1-fotogrammi.jpg)

## Le tre modifiche che farei prima di approvare il corto

### 1. Far vedere la differenza fra essere mossi e decidere di spingersi

**19,42–28,33 s · f467–680 · scene 4b, 4c e 5a**

Il dettaglio delle gambe è la spiegazione visiva di tutto il film. A f467 le scarpe sono già raccolte. A f494 avanzano insieme, con le ginocchia ancora abbastanza piegate. La tavola percorre molto spazio sullo schermo e la caviglia relativamente poco rispetto al ginocchio. L'occhio segue più facilmente l'altalena. In più il taglio alto esclude le spalle, quindi per oltre due secondi manca l'indizio che farebbe capire se Leonardo sta facendo fatica.

La scena dura 58 fotogrammi, contro i 68 di un ciclo. Si vede un passaggio avanti e quasi tutto il ritorno. Il primo gesto volontario, più interessante, è ripreso da più lontano e più di fronte. Lo spettatore deve confrontare due movimenti simili da angoli diversi.

**Prova consigliata in colori piatti, a durata invariata**

1. A f467–524 lasciare le caviglie più molli. Far invertire prima la tavola, poi le scarpe, con un ritardo iniziale da provare di 3 o 4 fotogrammi. Separare appena le punte in proiezione. Deve potersi seguire una scarpa per tutta la corsa. Tenere un riferimento fermo nel fondo per misurare lo spostamento.
2. A f525–564 conservare lo sguardo in basso. Provare una versione in cui gli occhi scelgono un punto davanti a lui e la bocca accenna appena il sorriso. Oggi a f561 sembra già soddisfatto. Mi piacerebbe vedere per un istante il dubbio «e se provassi?».
3. A f590–630 rendere inequivocabile la preparazione. Mani che stringono, busto raccolto, un brevissimo anticipo delle gambe sul busto, poi la distensione. Tenere il bacino ben appoggiato. Provare la camera più di tre quarti, abbastanza laterale da confrontare le tibie con il dettaglio precedente. Il gesto deve precedere il guadagno di altezza.
4. Conservare il secondo giro per la conferma. A f664 farlo ripartire con meno esitazione, lo sguardo già avanti. In `movimento.spinta()` le spinte a 596, 664 e 732 hanno quasi la stessa forza e la stessa scansione. Differenzierei il modo in cui si prepara, lasciando regolare il periodo del pendolo.

Il vento che imprime un'oscillazione così evidente a un bambino seduto è una licenza poetica. La accetto volentieri finché resta chiaro dove finisce il suo aiuto. In `taglio.py` il primo estremo del soffio è di 11°, quello conquistato a f630 di 13°. Se il gesto continua a confondersi, proverei a ridurre l'impulso iniziale con Leonardo a bordo, mantenendo ben visibili i ricci mossi e il passaggio delle foglie. Rischio da controllare nella prova piccola: perdere il movimento che gli fa abbassare lo sguardo.

### 2. Dare continuità all'arrivo e un peso alla presa

**8,67–10,58 s · f208–254 · scene 1, 2a e 2c**

A f208 Leonardo è ancora fuori dal montante e guarda una tavola in moto. A f209 ha già superato il palo, è a portata della corda e la tavola è ferma. La mano è ancora al petto. La curva di progetto passa da circa −5,7° in movimento a 0° fisso. Il salto nello spazio può essere un'ellissi. Il fatto che la tavola si fermi da sola indebolisce il primo contatto fra il bambino e l'oggetto.

**Prima prova senza render.** Anticipare l'ingresso di 2a a f201, vicino all'inversione di f199, usando `oltre/2a-0201.png` e i successivi. Lo stacco cadrà a velocità minore. Controllare se resta abbastanza tempo per leggere la fermata del bambino. Questa prova può mascherare il salto, lascia comunque due posizioni diverse della seduta.

**Soluzione preferita se il salto resta.** Portare una piccola oscillazione residua dentro 2a. Lasciare che la mano intercetti la corda, il gomito ceda appena e il dondolio si smorzi al contatto. Tenere gli occhi sulla presa prima di salire lungo la corda. Basta che si veda cosa ha fermato la tavola. Si può continuare a saltare la salita sul sedile.

Subito dopo, a f243–254, la dissolvenza sovrappone due teste e due strutture. A f249 l'effetto è particolarmente visibile. Proverei uno stacco netto a f249 dalla mano chiusa alla stessa mano già in presa da seduto. Se la posizione delle mani non raccorda, scegliere il taglio sullo sguardo che scende. Come seconda scelta, provare 6 fotogrammi di dissolvenza. Eviterei di allungarla.

### 3. Liberare la sagoma quando il gesto finalmente riesce

**28,33–33,25 s · f681–798 · scene 5b e 6**

Fra f728 e f736 il montante diagonale arriva sul profilo di Leonardo e attraversa la zona delle ginocchia. Dietro c'è anche il tronco. Avviene proprio all'estremo posteriore, dove il rallentamento lascia tempo per osservare la posa raccolta. Quando riparte, lo scivolo chiaro entra nella zona delle gambe. **È il piano che rifarei per primo dal punto di vista fotografico.**

Provare un piccolo spostamento laterale della camera e compensare l'inquadratura con la rotazione. Confrontare in sovrapposizione f698, 732 e 766. Fra naso e montante deve restare una striscia di sfondo anche al ritorno, con ginocchia e scarpe distinguibili dal legno. Se la geometria lo impedisce, stringere il campo fino a escludere il palo vicino. Spostare lo scivolo soltanto in questa scena rischia di cambiare la geografia del parco.

A f787–798 la seconda dissolvenza mescola profilo, albero e viso frontale. A f793 il primo piano sembra attraversato dai rami. Il movimento è già ritmico, perciò proverei **il taglio netto a f793**. Poi confronterei f797, più vicino all'inversione di f800. Sceglierei quello in cui si trovano subito gli occhi. Evitare di accorciare lo stupore per arrivare prima alla risata.

## Gli altri passaggi, in ordine di visione

| Tempo e scena | Cosa vedo | Cosa proverei |
|---|---|---|
| 0–2,50 · 0a | L'attesa dà valore alla prima foglia. Lo scivolo bianco a destra compete un po' con la seduta vuota. | Tenere l'apertura lenta già scelta. Solo in caso di nuovo render, abbassare il contrasto dello scivolo e lasciare alla tavola il punto più luminoso della zona centrale. |
| 2,50–5 · 0b | Nel cambio d'angolo albero e scivolo passano da destra a sinistra. La seduta quasi di taglio diventa sottile. Al ritorno in campo largo bisogna orientarsi di nuovo. | Confrontare f61 con f64, appena dopo l'estremo a f63. Seguire la stessa foglia o la stessa estremità della tavola attraverso il taglio. A 5 s tornerei comunque al largo per vedere entrare Leonardo. |
| 5–8,67 · 1 | Il profilo chiaro a f158 e f175 rende quasi invisibile l'iride. I piedi spariscono in parte nell'erba e nel bordo basso. L'arrivo si legge soprattutto dallo scorrimento della testa. | Controllare la correzione dello sguardo già preparata. L'iride deve leggersi senza che sembri guardare noi. Se si riapre la camera, lasciare vedere almeno l'appoggio dell'ultimo passo e la frenata del busto. |
| 10,58–12 · 2c | Frontale, braccia simmetriche, scarpe quasi alla stessa altezza. Dopo il battito di ciglia sembra in posa per una fotografia. | Al respiro già previsto aggiungerei, solo se serve, il piccolo assestamento del peso su un fianco e una scarpa che cerca il terreno. Spiega perché non può darsi la prima spinta da terra. |
| 12–16 · 3 | Il passaggio all'ombra è brusco. Il profilo chiarisce i calci a f317 e f340, meno quando le scarpe si coprono. L'ultimo calcio debole è un bel dettaglio. | Provare l'ingresso di 3 a f285 durante lo sguardo in basso. Controllare il cambio di luminosità sulla guancia e sulla maglia. Conservare la pausa prima dell'ultimo calcio. Se si ritocca la posa, far reagire appena una spalla allo sforzo opposto. |
| 16–19,42 · 4 | Il ritorno delle foglie richiama l'inizio. Sul fondo la vegetazione sembra molto più ferma dei ricci. | Dare una risposta lieve e ritardata a una sola massa di foglie, se resta tempo. Evitare particelle davanti alle pupille. Il viso qui fa già quasi tutto il lavoro. |
| 23,50–33 · 5a e 5b | Il prato e la pelle si scaldano rapidamente. Il tramonto può suggerire un pomeriggio di pratica, mentre la continuità dei giri fa pensare a pochi secondi. | Per una scoperta immediata terrei la luce più neutra fino alla prima spinta riuscita e concentrerei il calore nella conquista del ritmo. Per suggerire tempo trascorso, la dissolvenza avrebbe più senso fra due campi simili della pratica. |
| 33–35,83 · 6 | A f808 la bocca è ancora tonda, a f812 appare una sottile linea di denti caldi, a f829 il sorriso è pieno. L'apertura degli occhi occupa molto il quadro. | Mantenere la progressione. Controllare la schiarita dei denti in movimento, evitando una riga luminosa. Per una risata meno posata provare una guancia che si alza appena prima dell'altra. |
| 35,83–39,33 · 7 | Il passaggio dal viso al campo largo dà finalmente la misura dell'altezza. A f902 il palo dietro la testa e il bordo del sedile sotto le gambe confondono il profilo. | Verificare i pantaloncini già corretti e spostare di poco la camera per avere cielo dietro i ricci all'apice. Provare prima f899–905. Non aumenterei ancora l'ampiezza. |
| 39,33–45,67 · 8 | L'allontanamento restituisce il parco e chiude bene il cerchio. Quando Leonardo diventa piccolo resta la cadenza. | Conservare il movimento e il nero. Se si desidera una chiusura più breve, provare a iniziare la dissolvenza visiva 12 fotogrammi prima e verificare quanto resta dell'ultima oscillazione. |

**Nota sui raccordi finali.** La direzione rimane coerente, l'ampiezza cambia di colpo. Fra f860 e f861 la curva passa da circa 20,7° a 31,9°, fra f944 e f945 da 29,6° a 24,3°. Sono valori dello script, non misure in prospettiva. Accetterei il primo salto per l'effetto di slancio. Se nel secondo si percepisce una frenata, raccordare il primo arco della chiusura alla scena 7 prima di ridurre l'ampiezza.

## Seconda visione | Le due folate e la recitazione del viso

Ho confrontato i fotogrammi dell'MP4 con le curve della v1 nel commit `f97d093`. I valori alternativi qui sotto sono prove da confrontare con l'originale. **Darei precedenza allo scatto del viso e alla partenza dell'altalena.** Per il sorriso terrei la v1 come riferimento e approverei una modifica solo se migliora la recitazione a velocità normale.

### 1. La seduta parte come se qualcuno avesse premuto un interruttore

**1,71–3,54 s · f42–86 · priorità alta**

Condivido l'impressione di rigidità, soprattutto all'avvio. Fra f46 e f63 la tavola passa da ferma al primo estremo di −13°. Il taglio a f61 ci porta vicinissimi alla seduta quando ha già quasi finito la corsa. Nel largo è difficile misurare lo spostamento in profondità, nel dettaglio la vediamo quasi ferma e subito dopo tornare indietro. Ci perdiamo la parte che dovrebbe far sentire la spinta.

In `taglio.angolo()` la partenza è una mezza cosinusoide fra due pose ferme in 17 fotogrammi. Anche il ritorno segue una mezza cosinusoide, ma percorre 25° in 34 fotogrammi. La velocità è continua all'inversione, mentre l'accelerazione subito prima dell'estremo è circa doppia rispetto a quella subito dopo. La partenza ha quindi una frenata molto decisa. Inoltre `_VUOTA` passa da +12° a −12° senza perdere ampiezza in quel mezzo giro.

**Due confronti separati**

* **Solo taglio.** In aggiunta alla prova a f64, anticipare il dettaglio a f54 usando le pose di scorta di 0b. È la variante che preferisco sulla carta. Restano nove fotogrammi prima dell'estremo e finalmente si vede la tavola salire, rallentare e tornare. Verificare che il cambio d'angolo non faccia perdere la foglia che introduce la spinta.
* **Solo movimento.** Tenere il montaggio originale. In una prova della seduta vuota far crescere gradualmente la spinta in 5–7 fotogrammi e lasciare che si esaurisca prima dell'estremo. Provare un primo arco di 9–10° e una perdita lieve e progressiva di ampiezza nelle corse successive. Conservare il periodo di circa 68 fotogrammi. Il moto deve rimanere regolare dopo la folata. Controllare anche f120–121 e la posizione alla presa, perché la curva continua nella scena 1.

Esiste già una piccola rotazione attorno a Z in `animatic.py`. Se serve, legarne il massimo al passaggio della folata su un lato della tavola e lasciarla smorzare. Eviterei di aggiungere rumore casuale alle corde o farle diventare elastiche. Verifica pratica: coprire per un momento le foglie. La tavola deve ancora suggerire una spinta breve seguita da moto libero.

### 2. Le foglie vanno a destra, la seduta viene verso di noi

**1,5–3,5 s · scene 0a e 0b · priorità alta insieme alla partenza**

Il dubbio è fondato. Nel largo prevale una corrente che attraversa il quadro da sinistra a destra. Nel profilo si scopre che la seduta oscilla su un altro piano. Il codice dà alle foglie una direzione `VERSO = (0.86, −0.46, 0.06)`. La componente laterale è quasi il doppio di quella in profondità. Il perno ruota attorno a X, quindi il primo movimento verso −Y è compatibile con una parte della folata. Il problema è far vedere quella componente. Al ritorno le foglie possono tranquillamente proseguire nello stesso verso, perché la seduta torna per gravità.

**Preferisco una corrente obliqua a un turbine completo.** Un vortice centrato sull'altalena attirerebbe lo sguardo su di sé e suggerirebbe un intervento magico. Per dare un po' di turbolenza basta che una foglia faccia un arco irregolare accanto alla corda e poi si ricongiunga al flusso.

1. Provare una direzione più profonda, per esempio `(0.55, −0.83, 0.06)`, lasciando invariata la velocità complessiva. In `Foglie.metti()` controllare anche la distribuzione iniziale, che dipende da `VERSO`. Il centro della fascia di foglie di 0a è già sul davanti a Y = −2,2 m. Cambiare solo il vettore rischia di spostare la corrente fuori dal punto di contatto.
2. Scegliere una foglia abbastanza riconoscibile. Farla arrivare da dietro la tavola, passare nello spazio fra le corde e poi davanti al bordo, ingrandendosi in prospettiva. Far iniziare il movimento della tavola 2–3 fotogrammi dopo il passaggio della prima parte della folata. Lasciare libere le altre foglie.
3. Raccordare posizione e direzione di quella foglia nel dettaglio. Le due inquadrature hanno popolazioni diverse di particelle. Seguire una sola traiettoria comune è più controllabile che tentare di far coincidere tutto il gruppo. Verificare il verso nello spazio della scena anche quando cambia la camera.

### 3. Lo scatto della bocca c'è, poco dopo il secondo indicato

**12–15 s · scena 3 · correzione prioritaria**

Ho controllato la transizione dal sorriso alla concentrazione a f289–302 e i fotogrammi attorno a 13,00 s, cioè f313. Il sorriso si ritira in poco più di mezzo secondo, piuttosto rapidamente, ma lì non vedo un salto netto. **Fra f346 e f347, a 14,42 s, cambiano insieme la larghezza della bocca, la tensione delle guance e l'apertura degli occhi.** Nella seconda fila della tavola si vede bene confrontando i due fotogrammi centrali. È il candidato più convincente per lo scatto segnalato.

[Apri i dettagli delle espressioni](the-swing-v1-espressioni.jpg)

![Prima fila a 13 secondi, seconda fila sul cambio a f347, ultime due file sulla nascita del sorriso](the-swing-v1-espressioni.jpg)

In `animatic.recita()`, a f346 il tempo locale è 58. L'espressione contiene il 60% di sforzo e il 40% di concentrazione. A f347 entra l'override `if t > 58` e si passa direttamente al 40% di delusione e 60% di concentrazione. Il controllo `labbra_strette` scende da 0,70 a 0,24 in un solo fotogramma. Il ramo precedente per `t > 68` viene sempre sovrascritto. Modificarlo da solo non avrebbe effetto.

**Correzione proposta.** Conservare a f346 i valori effettivi della posa mista. Interpolare i singoli controlli da quella posa verso la curva di delusione già prevista, con ingresso e uscita morbidi fra f346 e f355. Iniziare a rilasciare le guance e far seguire gli angoli della bocca con 2 fotogrammi di ritardo, se la prima prova sembra ancora troppo simultanea. Lasciare intatto l'ultimo calcio debole. Evitare una dissolvenza delle immagini, che sdoppierebbe il viso.

Verificare f340–365 in ciclo, prima a 24 fps e poi avanzando di un fotogramma. Il bambino deve perdere la speranza mentre sta ancora provando. Se resta la sensazione di fretta all'inizio, provare separatamente ad allungare di 3 fotogrammi la perdita del sorriso a f289–302, raccordando anche l'inizio dello sforzo.

### 4. La seconda folata deve ricordare la prima

**17–18,75 s · f409–451 · scena 4 · priorità media**

Qui concordo in parte. A f412 Leonardo è ancora chino, a f419 i ricci si sollevano e gli occhi cercano qualcosa, a f426 la testa è già alta. Il viso dà un'indicazione di provenienza che mancava nell'apertura. Le foglie continuano però a scorrere soprattutto di lato. Il primo piano nasconde la seduta e rende meno evidente la componente in profondità.

Riprendere la stessa diagonale scelta per l'apertura. Far entrare una foglia piccola dietro la spalla, lasciarla riapparire più grande davanti alla corda sul lato esterno e poi uscire dal quadro. Tenere libera la zona fra occhi e bocca. Provare prima questo solo cambiamento. Se serve, anticipare il movimento di un ciuffo rispetto al sollevamento del mento di 2–3 fotogrammi.

I ricci ricevono una direzione separata `(0.80, −0.50, 0.22)` in `sb.vento_nei_ricci()`. Se cambia il vento delle foglie, allineare la componente orizzontale dei ricci conservando il loro sollevamento. Verificare le due folate una dopo l'altra, senza musica. Devono sembrare due passaggi della stessa corrente anche senza vedere la tavola.

### 5. Il sorriso può guadagnare spontaneità

**33–35,83 s · f793–860 · scena 6 · rifinitura**

La bocca a «O» di f806, i primi dentini a f816 e gli occhi stretti di f856 sono tre pose che terrei. Il tratto meno convincente è f826–841. La testa cambia inclinazione, mentre il sorriso conserva per circa sei decimi di secondo quasi la stessa apertura e la stessa fila di denti. Per un istante sembra che Leonardo stia mantenendo il sorriso per una foto. A f851–856 gli occhi partecipano molto di più e il volto torna vivo.

L'asimmetria esiste già. Le guance hanno pesi diversi, ma nella scena 6 crescono con la stessa curva `nasce`. Il sorriso ha due fasi e un respiro intermedio. Lavorerei sui tempi di questi elementi prima di toccare la geometria dei denti o aumentare la larghezza della bocca.

* **Prima prova, f812–830.** Far partire una guancia 2 fotogrammi prima dell'altra e lasciare che la palpebra inferiore dello stesso lato la segua. Recuperare la simmetria entro f830. Il cambiamento deve percepirsi come un sorriso che gli scappa. Se sembra un occhiolino o un ghigno, dimezzare lo scarto.
* **Seconda prova, f829–846.** Usare il respiro già presente per far riavvicinare per un attimo le labbra e ridurre leggermente la fascia scura sotto i denti. Lasciare alti gli angoli della bocca. Riaprire al ritorno, preparando il primo scoppio di risata a f853. Verificare che i denti non spariscano e ricompaiano di colpo.
* **Controllo, f847–861.** Guardare il passaggio al campo largo. Se la bocca sembra ancora chiusa quando arriva la risata, anticipare di 2–3 fotogrammi il rilascio della mandibola prima del taglio. Decidere con l'audio originale. Conservare gli occhi a mezzaluna e il piccolo sollevamento delle guance.

Confronterei ciascuna prova separatamente con la v1, a dimensione normale. Sceglierei la variante in cui si riconosce prima il sollievo di esserci riuscito e subito dopo il piacere di andare in alto. Se si nota il movimento del singolo angolo del labbro, la correzione è eccessiva.

## Suono e coda

Ho misurato la traccia AAC stereo dell'MP4 e letto `src/musica.py` e `src/suoni.py`. **Non ho ascoltato direttamente il mix.** Posso valutare i livelli e la collocazione prevista degli eventi. Timbro, naturalezza della risata e sincronismo percepito restano da verificare all'ascolto.

* FFmpeg misura −20,3 LUFS integrati, 9,5 LU di escursione e −2,0 dBTP di picco vero. Non alzerei il volume generale sulla base di questi dati.
* Fra 16 e 17 s il livello medio RMS scende a circa −31 dBFS, contro −25 dBFS fra 12 e 15 s. A 19,4–23,5 s risale a circa −22 dBFS. Verificare su un altoparlante piccolo se si riconosce la stessa folata dell'inizio. Se si perde, ritardare la risalita musicale fino allo sguardo verso le gambe.
* Nel mix descritto dagli script mancano suoni specifici per mano e seduta. Proverei un solo sfregamento breve della corda quando le dita si chiudono. Se chiarisce il contatto, basta quello. Eviterei di sottolineare ogni calcio.
* La risata è posizionata a 35,50 s, otto fotogrammi prima del campo largo. È un buon punto di partenza per legare i due piani. Fra 36 e 40 s il mix è circa 5 dB RMS sopra i tre secondi precedenti. Verificare se il primo scoppio appartiene ancora al viso e se la distanza si sente quando la camera arretra. Confrontare anche una copia con la sola risata ridotta di 2 dB.

**La coda occupa quasi il 29% del file.** Il racconto arriva al nero a 45,67 s, il blocco dei titoli parte a 46,67 s e il film finisce a 65,33 s. Il nome *The Swing* entra dal basso con le altre righe, quindi ha poco tempo per funzionare come titolo autonomo. I ruoli grigi e le righe lunghe si perdono a dimensioni ridotte.

Proverei una copia con due cartelli fissi su nero, circa 5 e 6 secondi. Nel primo darei spazio al titolo e agli autori, nel secondo alle fonti e agli strumenti, mantenendo tutte le attribuzioni necessarie. Aumentare il contrasto dei ruoli. Verificare che si arrivi a leggere l'ultima riga senza mettere in pausa e riallineare la chiusa musicale. Se si conserva lo scorrimento, il file presenta già circa 1,35 s di silenzio finale sotto −60 dBFS e l'ultimo testo visibile è intorno a 63,7 s. Si può accorciare il nero finale lasciando mezzo secondo di respiro.

Secondo [RIPRESA.md](../RIPRESA.md) il repository indicato nei titoli è privato. Per la copia destinata al pubblico toglierei il collegamento finché non sarà accessibile. Lo stesso documento segnala verifiche ancora aperte sulle condizioni d'uso di musica e risata.

## Come decidere cosa rendere di nuovo

1. **Montaggio con i fotogrammi disponibili.** Fare confronti separati a f61/64, f201/209, f249, f285/289 e f793/797. Per le dissolvenze confrontare anche l'originale. Usare un progetto di montaggio o copie delle sequenze. In `animatic_video.py` i nomi delle pose dipendono dai confini delle scene, quindi cambiare solo `SCENE` può far cercare i file nella cartella sbagliata. In `render/finale/oltre` ho verificato le scorte di 0a, 0b, 2a, 3, 5b e 6. Gli otto fotogrammi disponibili non coprono entrambe le direzioni a ogni stacco.
2. **Prova muta da 16 a 33 s.** Confrontare la v1 con una prova delle gambe e della prima spinta in colori piatti. Poi mostrare il corto intero senza spiegare la trama a qualcuno che non conosce il progetto. Chiedere «Che cosa ha visto quando ha guardato in basso?» e «Come riesce ad andare più alto?». Se la risposta resta «lo spinge il vento», il passaggio decisivo richiede ancora lavoro.
3. **Composizione e finiture.** Approvare prima le sagome in 5b e 7. Integrare nello stesso giro le correzioni già preparate per occhio, respiro, denti, pantaloncini e riflesso sul fiore. Sono indicate nel codice e nelle note di ripresa, non le considero verificate in una v2 montata. Controllare anche la scena 8. Evitare di renderizzare due volte gli stessi intervalli.
4. **Controllo finale a velocità normale.** Una visione muta per seguire sguardo e gesto, una con audio per presa, folata e risata, una a finestra piccola per sagome e crediti. Solo dopo tornare sui singoli fotogrammi sospetti.

Se ci fosse tempo per una sola revisione di animazione, sceglierei **f467–630**. Un bambino che scopre di saper fare qualcosa è più interessante di un bambino a cui capita una cosa bella. La v1 ha già le espressioni giuste per raccontare quella differenza.
