# Leonardo e l'altalena: studio e bozze del corto (fase 1)

## Context

Maurizio vuole realizzare un corto animato in Blender generato da codice, sul modello di *Keep Warm* (articolo del 7/12/2026), con una storia sua. Un bimbo in un parco soleggiato, con prati, fiori e alberi, si avvicina a un'altalena. All'inizio non riesce ad andare, poi trova il ritmo delle gambe, l'altalena parte e lui sorride.

**Questo piano arriva solo alle bozze**: studio del personaggio, concept, render di prova del parco e del bimbo. Animazione completa, render finale e musica restano fuori. Il lavoro si ferma due volte per l'approvazione di Maurizio.

**Decisioni prese**
- Protagonista: **Leonardo, 5 anni, capelli scuri e ricci**. L'aspetto si sceglie fra 3 varianti.
- Tutto da codice: nessun modello, texture o animazione scaricati. Sono ammessi strumenti e librerie.
- Prima i concept 2D (Nano Banana), poi il 3D. Le immagini 2D sono riferimenti e non entrano nel film.
- Formato 2,39:1, 1920x804, 24 fps, circa 25 s (il massimo è 30).

**Cosa ho verificato**
- Blender 5.2.2 LTS è installato e vede la RTX 3060 Laptop in OptiX. I **6 GB di VRAM** sono il limite vero per erba, ricci e alberi.
- Il Python di Blender ha numpy ma non OpenCV: per la finitura serve un venv separato.
- **Il repo di Keep Warm non ha licenza**: si studiano le tecniche, ma non si copia codice. *Wingspan*, dello stesso autore, è MIT: riusabile conservando la nota di licenza.
- Un bambino è più difficile del pinguino, dove le piume coprivano quasi tutto. Il rischio principale è l'effetto inquietante su viso e mani, quindi il viso si affronta per primo.

## Cartella

`experiments\leonardo-altalena\`

```
README.md      come si lancia, stato, decisioni
docs\          PROMPT.md, STILE.md, STORYBOARD.md, RIFERIMENTI.md, REVISIONI.md
src\           moduli Python per Blender (bl, geo, leonardo, parco, altalena, lookdev)
concept\       immagini 2D con il .json di prompt e costo
render\        prove tecniche e intermedi
bozze\         solo ciò che Maurizio deve guardare
```

## Fase 0: base tecnica

1. Creare cartella, venv `uv` (numpy, scipy, opencv, pillow) e `src\bl.py` nuovo, con OptiX, Cycles, denoise OIDN, AgX e motion blur.
2. Test minimo: una sfera con subsurface, un ciuffo di ricci e un quadrato di prato a 1920x804. Registrare tempo per fotogramma e picco di VRAM.
3. Prova isolata del solver XPBD di Blender 5.2 (sperimentale) per ciocche e tessuto. Se non è stabile si usa la molla calcolata in Python.

→ verifica: fotogramma corretto in OptiX, misure scritte nel README.

## Fase 1: documenti e concept 2D

1. **`PROMPT.md`**: il prompt originale adattato alla storia e migliorato con:
   - un solo elenco di criteri verificabili al posto di «qualità Pixar»;
   - regole specifiche per pelle, ricci, mani e contatto con corde e seduta;
   - budget di VRAM e di tempo, punti di approvazione, revisione indipendente.
2. **`STORYBOARD.md`**, con la prima proposta:

| Secondi | Inquadratura | Cosa succede |
|---|---|---|
| 0-4 | Campo largo | Parco al sole, altalena vuota appena mossa dall'aria, Leonardo arriva |
| 4-7 | Mezzo primo piano | Guarda l'altalena e afferra le corde; stacco, è già seduto |
| 7-12 | Laterale | Scalcia fuori tempo, l'altalena trema e non parte |
| 12-14,5 | Primo piano | Si ferma, delusione, respiro; un soffio di vento lo dondola appena |
| 14,5-19,5 | Laterale e dettaglio gambe | Distende e raccoglie le gambe a tempo, l'ampiezza cresce |
| 19,5-22 | Primo piano | Capisce di esserci riuscito e sorride |
| 22-25 | Campo largo controluce | Vola alto fra luce e petali |

   - Con corde di circa 2 m un'oscillazione dura quasi 3 secondi. La crescita si racconta quindi con gli stacchi, ognuno con ampiezza maggiore, senza accelerare la fisica.
   - Scelte che riducono i rischi: corde e non catene, camminata breve, salita sull'altalena nascosta dallo stacco.
3. **`STILE.md`**: forme, palette, luce, scala dei colori per scena (dall'incertezza al calore), regole sui materiali.
4. **`RIFERIMENTI.md`**: tecniche, strumenti e fonti con licenza (pompata dell'altalena, pelle, ricci, erba, alberi, particelle). Petali, polline ed erba al vento si fanno con i Geometry Nodes nativi. I generatori di alberi Sapling e MTree hanno segnalazioni di problemi su Blender 5.x: si parte da un generatore nostro.
5. **Concept** con `nano_banana.py` (`generate(prompt, refs, out, aspect_ratio, image_size)`):
   - 3 varianti di Leonardo, diverse per proporzioni, taglio dei ricci e vestiti;
   - 2 atmosfere del parco con l'altalena;
   - circa 10-15 immagini, 1-1,5 $ in tutto.
6. Revisione indipendente, poi scarto o rifacimento di ciò che non regge.

→ **STOP 1**: Maurizio sceglie la variante di Leonardo e l'atmosfera, e approva lo storyboard.

## Fase 2: bozze in Blender

I due filoni hanno moduli separati e vanno ad agenti diversi. **I render sulla GPU si lanciano uno alla volta**, perché 6 GB non ne reggono due.

**A. Leonardo**, con una revisione a ogni passo:
1. Fogli di riferimento 2D della variante scelta: fronte, tre quarti, profilo, retro.
2. **Testa in argilla grigia**, senza materiali: proporzioni, guance, naso, bocca, orecchie. Non si va avanti finché non è gradevole da ogni lato.
3. Occhi (iride incassata, cornea separata, palpebre vere) e sopracciglia.
4. Corpo, mani e scarpe da gabbie a quad con Subdivision. La tecnica di Keep Warm (sfera avvolta sulla forma) va bene per la testa ma non per le dita.
5. Vestiti come gusci separati, con la pelle coperta eliminata per evitare compenetrazioni.
6. Ricci a ciocche elicoidali con hair curves; pelle con subsurface, rossore e piccole imperfezioni.
7. Scheletro minimo ed espressioni: neutro, curiosità, sforzo, delusione, concentrazione, sorriso.

**B. Parco e altalena**
1. Altalena in legno e corda, con usura.
2. Prato a istanze con dettaglio solo vicino alla camera, 3-4 tipi di fiori, 2-3 alberi, fondale semplificato.
3. Sole, cielo, foschia leggera, luce filtrata dalle foglie.

**Bozze da consegnare in `bozze\`**
- Leonardo a 360° (4 viste) e foglio delle 6 espressioni.
- Primo piano illuminato, a piena risoluzione.
- Parco con l'altalena vuota, a piena risoluzione.
- Leonardo seduto sull'altalena nel parco: la prova che i due filoni stanno insieme.
- Tempo per fotogramma misurato e stima del render finale.

→ **STOP 2**: Maurizio decide se la direzione va bene.

## Revisione indipendente

- Un agente nuovo a ogni passaggio, che riceve solo immagini, `STILE.md` e griglia di voto. Non vede codice né motivazioni.
- Griglia da 1 a 5: silhouette, fascino, occhi vivi, pelle non plastica, mani, ricci, coerenza con il concept, effetto inquietante, difetti tecnici.
- Si avanza con tutte le voci almeno a 4. Dopo 3 giri senza progressi si cambia tecnica o si porta il problema a Maurizio.
- I giudizi vanno in `REVISIONI.md` e accompagnano le bozze, anche quando sono negativi.

## Dopo l'approvazione (solo traccia)

Altalena come pendolo fisico con gambe agganciate alla fase, anteprima animata a bassa risoluzione, controllo geometrico di mani, seduta e piedi su ogni fotogramma, render riprendibile, finitura. La musica si discute a parte.

## Verifica

- Ogni script gira da zero con `blender.exe -b --factory-startup -P src\<script>.py` e rigenera la stessa immagine.
- Tutte le bozze riaperte e guardate a piena risoluzione: niente rumore, cuciture o compenetrazioni.
- Controllo geometrico sulla posa seduta: mani sulle corde e corpo sulla seduta, senza penetrazioni visibili.
- Picco di VRAM sotto 6 GB nella scena completa, senza ripiego sulla CPU.
- `RIFERIMENTI.md` riporta la licenza di ogni strumento usato; nessun file copiato da Keep Warm.
