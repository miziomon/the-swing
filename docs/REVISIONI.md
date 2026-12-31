# Revisioni indipendenti

Il revisore vede solo immagini, guida di stile e storyboard.

## 1. Concept 2D (28/12/2026)
| | Leonardo A | Leonardo B | Leonardo C |
|---|---|---|---|
| Totale su 60 | 35 | 38 | **46** |

| | Parco 1 mattino | Parco 2 dorato | Parco 3 quercia |
|---|---|---|---|
| Totale su 20 | **14** | 11 | 10 |

**Verdetto**: C nella scena del parco 1, luce del 2 solo dal «trova il ritmo» in poi. Nessuna tavola pronta così com'è.

### Correzioni per il 3D (se si sceglie C)
- **Ricci**: volume ridotto del 20-25% (altrimenti tocca corde e mani), eliche di 3-4 diametri come in A, ciocche ribelli.
- **Volto**: rossore leggero e irregolare, niente naso da clown, sclera meno bianca, palpebra superiore più bassa, sopracciglia espressive come in B, leggera asimmetria, un tratto distintivo. A e B ricordano *Luca*.
- **Colori**: un solo accento rosso. Maglietta a righe larghe rosse e crema, pantaloncini sabbia, scarpe grandi rosse.
- **Espressioni e mani**: non giudicabili dai concept, da verificare in 3D con tavole dedicate.

### Altalena quotata
Corde 2 m, seduta a 40-45 cm da terra e larga 50-55 cm, trave a circa 2,45 m, almeno 60 cm liberi per lato, anelli metallici sotto la trave. A 40 gradi lo spostamento è di circa 1,3 m per parte. Nelle laterali si nasconde il lato della struttura vicino alla camera.

### Parco giochi
Le prime tre immagini sono prati, non parchi giochi: aggiunti panchina, steccato e scivolo sfocati (`parco-4`). Niente papaveri, che competono con il rosso di Leonardo.

### Cosa è stato fatto
- `parco-4` generato con queste correzioni, non ancora rivisto dal revisore.
- `leonardo-D` (C corretto) **non generato**: il filtro contenuti di Google ha bloccato la richiesta tre volte, compresa quella di diagnosi. Mancano quindi anche le tavole di espressioni, viste e posa seduta che ne dipendevano.

## Scelta di Maurizio (28/12/2026)
- **Leonardo B** (felpa verde salvia, ricci morbidi), non la C preferita dal revisore. Le correzioni valide per ogni variante (volto, ricci) restano; quelle sui colori della C decadono. Per allontanarlo da *Luca*: tratti propri elencati in `STILE.md`.
- **Parco 4, leggermente più moderno**: generato `parco-5-moderno`.
- **Soffio di vento** nell'inquadratura 4: confermato.
- Per B sono state generate anche le viste e le espressioni (`leonardo-B-viste`, `leonardo-B-espressioni`).

## 2. Parco 3D, primo giro (28/12/2026)
| | Composizione | Luce e colore | Materiali | Coerenza | Tecnica |
|---|---|---|---|---|---|
| largo_giorno | 4 | 3 | 4 | 4 | 4 |
| largo_oro | 3 | 4 | 3 | 4 | 3 |
| laterale_giorno | **2** | 3 | 4 | 3 | 3 |
| dettaglio_altalena | 4 | 3 | 4 | 4 | 4 |

**Verdetto**: pronto dopo le correzioni. I modelli non vanno rifatti.

**Da correggere**
- Laterale da reimpostare: i montanti (21° per lato) coincidono con l'oscillazione a 22°, perno e trave sono fuori quadro, la testa a riposo cade sullo steccato. Verifica con una sagoma del bambino in tutte le pose.
- Ombre troppo blu ovunque; le margherite in ombra sembrano azzurre.
- Oro: piazzola simile a un cumulo di terra, nuvole con contorno da ritaglio, alone del sole troppo largo.

**Rimandabili**: alberi dietro la corda destra nel finale (da rivedere con Leonardo a 40°), nuvola di largo_giorno, panchina tagliata, usura e venatura della seduta.

**Non toccare**: disegno dell'altalena, corde, erba, albero principale, composizione di largo_giorno, atmosfera di largo_oro.

### Dopo il primo giro di correzioni
- Risolti (controllo interno, non ancora del revisore): ombre blu, piazzola, cielo dorato, margherite, panchina.
- **Laterale non risolta**: nessuna camera fissa libera testa e busto dai montanti in tutte le pose, e nascondere il cavalletto vicino lascia la trave nel vuoto. Decisione: allargare il cavalletto da 21° a 27-30° per lato e tenerlo tutto visibile, con verifica sulla sagoma a 0°, ±8° e ±22°.

## 3. Testa in argilla, primo giro (28/12/2026)
| Voce | Voto |
|---|---|
| Proporzioni infantili | 3 |
| Silhouette | 3 |
| Fascino | 3 |
| Occhi vivi | 3 |
| Naso e bocca | 3 |
| Orecchie | **2** |
| Palpebre | 3 |
| Coerenza con il concept | 3 |
| Effetto inquietante (5 = nessuno) | 4 |
| Difetti tecnici | 3 |

**Verdetto**: forma da bloccare dopo le correzioni, non da rifare. Di fronte coincide quasi tutta con il concept.

**Obbligatorie prima del blocco** (percentuali sulla larghezza del viso)
1. Viso piatto di profilo: cornea arretrata almeno del 3%, angolo esterno dell'occhio dal 4% al 10-12%.
2. Orecchie strette e adulte: altezza da 34% a 31%, sporgenza da 11/13% a 15/17%, più tonde.
3. Sguardo assonnato: apertura da 16,8% a 17,5%, iride da 16% a 15%.
4. Bocca incisa su un piano: angoli arretrati del 4-5% invece dell'1%.

**Nello stesso giro**: sopracciglia più basse, raccordo del naso, pulizia della mesh, palpebra arcuata a metà corsa.

### Parco, secondo giro: laterale risolta
- Cavalletto a 28° per lato dalla verticale (prima 19,4° con la stessa misura; i «21°» del revisore erano presi dal perno). Tutta la struttura è visibile.
- Sagoma: testa e busto liberi da tutti i montanti a 0°, ±8° e ±22°. Margine minimo 1 cm nella scena 3 a -22°, ampiezza che quella scena non raggiunge.
- Ultimi ritocchi prima della revisione finale: tinta dei montanti in ombra, camera del dettaglio.

**Tempi**: lo stesso fotogramma richiede 13 s con la GPU a 60 W e oltre 20 s a 33 W. Per 600 fotogrammi, senza Leonardo né motion blur: da 2,2 a 6,7 ore.

## 4. Parco, secondo revisore (28/12/2026)
| | Composizione | Luce e colore | Materiali | Coerenza | Tecnica |
|---|---|---|---|---|---|
| largo_giorno | 4 | 4 | 4 | 4 | 4 |
| largo_oro | 4 | 3 | 4 | 3 | 3 |
| laterale_giorno | 4 | 3 | 4 | 3 | 4 |
| laterale_ritmo | 3 | 3 | 4 | 3 | 4 |
| dettaglio_altalena | 4 | 4 | 4 | 4 | 4 |

**Verdetto**: `largo_giorno` e `dettaglio_altalena` pronti; le altre tre dopo le correzioni. Nulla da rifare.

**Da correggere**
- Oro: sole simile a un faretto, controluce debole, particelle che sembrano neve.
- Laterali: manca l'arco di luce della guida di stile (fresca nei tentativi, più calda quando trova il ritmo).
- Scena 5b: a -22° gamba e scarpa si confondono con i montanti. Camera da spostare e stringere.

**Rimandate al render finale**: nuvola a sinistra e tinta dei montanti in largo_giorno, varietà del prato, grana della piazzola, usura di seduta e corda, simmetria degli alberi in laterale_ritmo.

## 5. Parco, terzo revisore (28/12/2026)
| | Composizione | Luce e colore | Materiali | Coerenza | Tecnica |
|---|---|---|---|---|---|
| laterale_giorno (3) | 4 | **3** | 4 | 4 | 4 |
| laterale_ritmo (5b) | 4 | 4 | 4 | 4 | 4 |
| largo_oro (7) | 4 | 4 | 4 | 4 | 4 |

**Verdetto**: pronto dopo una sola correzione, l'ombra dell'albero nella scena 3, ancora troppo assolata.

**Camera della 5b**: scelto il profilo e confermato dal revisore. Il viso è sempre libero; a -22° la gamba incrocia il montante lontano. L'alternativa a 38° copriva la testa per circa metà del tempo.

**Prima dell'animazione**: prova con la sagoma a ±40° in largo_oro.

**Rimandate al render finale**: stringere la 5b di circa il 10%, dominante ocra uniforme e foschia simile a un lago in largo_oro, scivolo e steccato color salmone nella 5b, fiori più ricchi in primo piano.

### Parco chiuso come ambiente (28/12/2026)
- Scena 3: ombra della chioma estesa a tutta la zona dell'altalena. Controllo interno positivo, non rivista di nuovo da un revisore.
- Le cinque immagini approvate sono in `bozze/parco/`.

**Aperto, da risolvere con Leonardo in scena: camera della scena 7.** La sagoma in largo_oro non passa: a -22° le gambe e a -40° anche il busto si confondono con il montante destro. La camera proposta dal modellatore (`render/parco/sagoma_finale_proposta.jpg`) libera la figura, ma la lascia piccola e contro lo steccato. Da provare: camera bassa (circa 0,35 m) e più vicina, così a 40° il bambino si staglia sul cielo sopra lo steccato, con i fiori sfocati in primo piano.

## 6. Testa in argilla, giro 2 (28/12/2026)
Le otto correzioni del giro 1 sono state applicate; in revisione da un agente nuovo.
- In obiettivo: arretramento degli occhi, orecchie, iride, apertura, angoli della bocca, pulizia della mesh.
- Fuori di poco: radice del naso (7,0% invece di 5%), pelle oltre l'occhio lontano (2,1% nel punto più stretto invece di 3%).
- Cambiata senza richiesta: distanza fra le iridi, da 48,7% a 46,9%. La decisione spetta alla revisione.
- Corpo, mani e scarpe partono in parallelo in `src/corpo.py`: con la testa condividono solo il collo.

**Voti del secondo revisore**
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Silhouette | 4 | Bocca | 3 |
| Fascino | 3 | Orecchie | 4 |
| Proporzioni ed età | 3 | Profilo | 3 |
| Occhi | 4 | Coerenza con il concept | 3 |
| Palpebre | 3 | Effetto inquietante (5 = nessuno) | 4 |
| Naso | **2** | Difetti di superficie | 3 |

**Verdetto**: bloccare dopo correzioni. Impianto giusto, naso da rimodellare. Il naso è peggiorato rispetto alla v1: la richiesta di ammorbidire il raccordo nel giro 1 lo ha reso adulto.

**Giro 3, obiettivi** (percentuali sulla larghezza del viso)
1. Naso a bottone: larghezza da 17% a 21-22%, narici più piccole e distanti, sporgenza da 9,4% a 11-12%.
2. Spazio naso-bocca da 14,5% a 11,5-12%.
3. Guance più piene a tre quarti, senza muovere il contorno frontale.
4. Occhio di profilo da 5,6% a circa 8%.
5. Occhi spalancati a 22,5-23% (oggi 19,7%).
6. Via il solco sotto l'occhio.

**Deciso**: distanza fra le iridi confermata al 47% (concept 45-45,6%).

## 7. Testa in argilla, giro 3 (28/12/2026)
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Silhouette | 4 | Bocca | 4 |
| Fascino | 3 | Orecchie | 4 |
| Proporzioni ed età | 4 | Profilo | 4 |
| Occhi | 4 | Coerenza con il concept | 4 |
| Palpebre | 3 | Effetto inquietante (5 = nessuno) | 4 |
| Naso | 3 | Difetti di superficie | 4 |

**Verdetto**: bloccare dopo una sola correzione obbligatoria, le narici, quasi sparite. Dopo averle corrette, per il revisore non serve un altro giro sulle proporzioni.

**Prima impressione del revisore**: 5-6 anni di fronte, 6-8 a tre quarti; «compiaciuto, un po' furbetto». Dipende dalla posa a riposo, non dalla forma: palpebre basse, sopracciglia che scendono verso il naso, sorriso deciso. Si corregge con la nuova posa neutra.

**Chiesto al modellatore**: narici, mento appena più arretrato, palpebre chiuse meno bombate, posa neutra, poi le sei espressioni.
**Non accolto**: ruotare l'orecchio di 10°, perché ridurrebbe la sporgenza frontale già approvata.

## 8. Corpo in argilla, controllo interno (28/12/2026)
Non ancora rivisto da un agente indipendente: prima vanno corretti i difetti già evidenti.
- **Bene**: la presa sulla corda (palmo e cinque dita a contatto), le tre pose sull'altalena, le quote del corpo entro 4 mm dal concept.
- **Testa troppo piccola**, per una proporzione sbagliata nel brief: 4 teste invece di circa 3,2. Scala 1,3 applicata in montaggio.
- **La mano copre la bocca** di profilo, cioè nell'inquadratura 5b: presa abbassata all'altezza della spalla, e con lei la legatura della corda.
- Da rifinire: pieghe ad anello sulle dita, gomito che si gonfia, suola alta, lacci sospesi, risvolto del calzino.
- Da verificare: passaggi intermedi fra le pose.

## 9. Ricci, primo giro (28/12/2026)
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Silhouette | 3 | Lati, orecchie, nuca, retro | 3 |
| Morbidezza e volume | 3 | Materiale e colore | 4 |
| Leggibilità dei riccioli | 3 | Controluce | 4 |
| Varietà | 3 | Tenuta in movimento | 3 |
| Attaccatura e radici | **2** | Coerenza con il concept | 3 |
| Frangia e ricciolo | 3 | Difetti tecnici | 3 |

**Verdetto**: approvati dopo correzioni. Profilo e retro sono davvero ricci; di fronte si legge un'onda pettinata a bande.
**Bloccanti**: calotta frontale da rifare, fronte destra e attaccatura, lati più pieni sopra le orecchie.
**Nello stesso giro**: nuca, ricciolo e punte, ciocche chiare sul retro, fori che lampeggerebbero in movimento.
**Da fare prima dell'animazione**: un'oscillazione completa animata; tre pose ferme non dicono se le ciocche sfarfallano o si attraversano.

## 10. Testa, giro 4: forma bloccata (28/12/2026)
- Narici, mento, palpebre chiuse e posa neutra corretti. Controllo interno positivo: il neutro ora è curioso e un po' timido, non più compiaciuto.
- **La forma della testa è bloccata.** Restano fermi anche numero e ordine dei vertici.

**Espressioni, primo giro.** Lettura cieca fatta fare dal modellatore a un agente senza etichette; non è ancora la revisione indipendente.
| Espressione | Lettura | Esito |
|---|---|---|
| Neutro | sereno, un po' timido | ok |
| Curiosità | sicura | ok |
| Delusione | sicura | ok |
| Concentrazione | «perplesso, pensieroso» | da addolcire |
| Sforzo | «arrabbiato», poi «risoluto» | da rifare |
| Sorriso | «un ghigno un po' adulto» | **da rifare** |

**Deciso**: il sorriso si divide in due, «sorriso» a bocca chiusa (scena 6, quando capisce) e «gioia» a bocca aperta (scena 7, il volo).

## 11. Corpo, mani e pose: prima revisione indipendente (28/12/2026)
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Proporzioni generali | 3,5 | Scarpe | 4 |
| Silhouette | 3 | Posa seduta | 3 |
| Mano a riposo | 3 | Posa di spinta | 2,5 |
| Presa sulla corda | 2,5 | Posa a gambe raccolte | 2,5 |
| Polsi e avambracci | 2,5 | Coerenza con il concept | 3 |
| Ginocchia e stinchi | 3 | Difetti tecnici | 3 |
| Calzini | 3 | | |

**Verdetto**: approvato dopo correzioni. «Stesso bambino, ma dimagrito»; pose giuste nella direzione, timide nell'ampiezza.
**Prima dei vestiti**: spalle più alte e tonde, avambracci, mani e gambe più pieni, base del collo.
**Non accolto**: alzare le mani dell'8%, perché di profilo tornerebbero a coprire la bocca (vedi punto 8).
**Rimandato all'animazione**: corda che flette sotto la mano; testa in ritardo sul busto; 5a a metà ampiezza, 5b e 7 piene, 3 fuori tempo.

**Aperto**: di profilo la corda passa davanti a guancia e orecchio quando è seduto dritto. Da risolvere con camera o momento nella scena 5b.

## 12. Ricci, secondo giro: approvati con ritocchi (28/12/2026)
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Silhouette | 4 | Lati, orecchie, nuca, retro | 3 |
| Morbidezza e volume | 4 | Materiale e colore | 4 |
| Leggibilità dei riccioli | 3 | Controluce | 4 |
| Varietà | 4 | Tenuta in movimento | 4 |
| Attaccatura e radici | 4 | Coerenza con il concept | 4 |
| Frangia e ricciolo | 3 | Difetti tecnici | 3 |

**Verdetto**: approvati con ritocchi, senza bisogno di un'altra revisione. Restano quattro voci a 3, tutte coperte dai ritocchi.
**Ritocchi** (controllo interno sulle soglie): più massa sotto le orecchie (da 7-10% ad almeno 18%), ansa sopra la tempia, ricciolo sulla fronte più pieno, ricciolo sfilacciato dietro.
**Rimandati**: capelli volanti troppo regolari in cima, punte color rame, ritardo e rimbalzo in animazione.

## 13. Pelle e occhi: approvati con ritocchi (28/12/2026)
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Pelle | 4 | Sguardo vivo | 3,5 |
| Colore e rossore | 4 | Tenuta nelle espressioni | 4 |
| Dettagli | 3,5 | Resa in ombra | 3 |
| Labbra e narici | 4 | Resa in controluce | 2,5 |
| Iride e pupilla | 4 | Mani | 4 |
| Sclera e bordo umido | 4 | Coerenza con il concept | 4 |
| Ciglia | 3 | Effetto inquietante (5 = nessuno) | 4,5 |
| Sopracciglia | 3,5 | | |

**A colpo d'occhio**: «sì, è vivo. Un bambino tenero e un po' pensieroso».
**Prima delle bozze**: iride che si spegne fuori dallo studio, luce di riempimento sul viso in ombra e in controluce, orecchio troppo acceso.
**Nello stesso giro**: sopracciglia più chiare, ciglia, lentiggini, nocche; nella posa neutra meno bianco sotto l'iride.
**Controllo interno**: il sorriso a bocca chiusa funziona. Nella gioia i denti sembrano blocchetti, da rifare.

### Ricci chiusi (28/12/2026)
Controllo interno sui quattro ritocchi, valori misurati dal modellatore.
| Ritocco | Soglia | Risultato |
|---|---|---|
| Massa sotto i lobi | almeno 18% | 19-21% |
| Ansa sopra la tempia | spezzata, o al 25% | spezzata in due (28% e 34%, stima a occhio) |
| Ricciolo sulla fronte, parte bassa | 10-11% | circa 10-13% |
| Fronte scoperta al centro | non oltre 20% | circa 19% |
| Foro dietro, di profilo | non oltre 2% | circa 1,5% |

**Difetti accettati per le bozze**: ciuffi sotto i lobi ancora un po' separati, soprattutto a destra; il lato destro del concept resta più pieno.
**Prossimo passo sui ricci**: dinamica e prova di un'oscillazione completa, dopo lo stop 2.

## 14. Espressioni, giro 2 (28/12/2026)
Lettura cieca fatta fare dal modellatore a un agente senza etichette. **Manca ancora la revisione indipendente**: si fa sul foglio con pelle e ricci.
| Espressione | Lettura | Intensità (1-10) |
|---|---|---|
| Gioia | gioia, entusiasmo | 8 |
| Sorriso | contento, «il più naturale» | 6 |
| Curiosità | meraviglia | 6 |
| Delusione | tristezza | 6 |
| Sforzo | broncio, oppure trattiene il fiato | 5 |
| Concentrazione | furbetto, sta pensando | 4 |
| Neutro | sereno | 3 |

**Età letta**: 6-8 anni sulla testa calva; da rileggere con i ricci.
**Accettato**: apertura dell'occhio nel neutro al 18,2% invece di 18,5%. Per salire servirebbe un'iride più grande, cioè riaprire la forma bloccata.
**Aperti**: sforzo ambiguo senza il corpo, denti della gioia ancora un po' da dentiera, angoli della bocca a punta.

## 15. Corpo, giro 3: forma chiusa (28/12/2026)
Controllo interno sulle immagini, con i valori misurati dal modellatore. Le correzioni erano quelle chieste dal revisore del giro 2.
| Voce | Risultato |
|---|---|
| Polso, palmo, ginocchio, stinco | fra 0,94 e 1,07 del concept |
| Avambraccio di profilo | 0,94 del concept (6,9% contro 7,5% chiesto) |
| Spalle | più alte del 2,8% (chiesto 2-2,5%) |
| Presa | palmo a contatto, dita entro 0,9 mm dalla corda |
| Spinta | busto a 45 gradi, ginocchia a 13-18 gradi |
| Raccolte | stinchi a 46 gradi, busto avanti di 19 gradi |
| Verifica geometrica | 26 casi su 28; nei 2 restanti una faccia rovesciata di circa 1 cm accanto al collo |

**Accettato**: piega netta all'ascella e faccia rovesciata, se felpa e scollo le coprono (da verificare sui vestiti); ginocchio che si gonfia fino al 21% quando è piegato.
**Aperto**: da seduto, di profilo, la corda copre il bordo dell'orecchio e parte della guancia. Si risolve con la camera.

## 16. Pelle e occhi: ritocchi e prova nel parco (28/12/2026)
Valori misurati dal modellatore; immagini riguardate a piena risoluzione da chi coordina.
| Voce | Obiettivo | Risultato |
|---|---|---|
| Iride nel parco in ombra, senza riempimento | V almeno 25 | V24-26 |
| Iride nel parco, con riempimento | viva | V32-46 |
| Guancia in ombra | V62-65 | V63-65 |
| Guancia in oro | circa 180,110,75 con S fino a 65 | 191,107,73 con S62-63 |
| Orecchio in oro | V fino a 75 | **non raggiunto**: conca V73-79, orlo V80-87 |

**Causa dell'iride spenta**: la cornea bloccava la luce del cielo.
**Deciso**: l'iride resta com'è. In studio è più chiara e aranciata di quella approvata, ma nelle luci del film è giusta.
**Aperti**: orecchio ancora un po' acceso, lentiggini che da lontano sembrano puntini, segno sottile oltre gli angoli della bocca nella gioia (geometria).
**Tempi nel parco**: circa 11 s a fotogramma con la GPU a 60 W, 40 s quando scende a 32 W; VRAM 1,95 GB, senza corpo, vestiti e mosso.

## 17. Espressioni con pelle e ricci: approvate con ritocchi (28/12/2026)
Revisore nuovo, solo immagini; lettura cieca prima di vedere etichette e concept.
| Espressione | Lettura cieca | Leggibilità | Naturalezza | Concept |
|---|---|---|---|---|
| Neutro | speranza, sorriso timido | 4 | 4 | 4 |
| Curiosità | meraviglia, stupore | 5 | 4 | 5 |
| Sforzo | scetticismo di fronte, determinazione a tre quarti | 3 | 3 | 2 |
| Delusione | tristezza | 5 | 4 | 4 |
| Concentrazione | furbetto, **non riconosciuta** | 2 | 4 | 2 |
| Sorriso | contentezza affettuosa | 5 | 5 | 4 |
| Gioia | allegria, gioia entusiasta | 4 | 3 | 3 |

**Complessivi**: fascino 4, sguardo 4, bocca e denti 3, continuità 5, età 4 (letta 5, la gioia sale a 6-7 per i denti), resa nel parco 4 (viste solo delusione e sorriso), effetto inquietante 4.
**Prima delle bozze**: sopracciglia dello sforzo, sopracciglia e bocca della concentrazione, denti e angoli della bocca della gioia.
**Differenza dal concept da dire a Maurizio**: nello sforzo il concept digrigna i denti, il modello stringe le labbra e gonfia le guance. Il revisore le terrebbe.
**Prima di animare**: escursione delle code delle sopracciglia, chiusura degli occhi, passaggio da delusione a idea nella scena 4, bordi biancastri su alcuni ricci in studio.

## 18. Espressioni, giro 3: lettura cieca non superata (29/12/2026)
| Espressione | Prima lettura | Seconda lettura | Decisione |
|---|---|---|---|
| Sforzo | arrabbiato 80% | trattiene il fiato 15% | metà inclinazione delle sopracciglia (broncio 65%, sforzo 25%) |
| Concentrazione | perplesso o diffidente 60% | imbronciato o concentrato 30% | resta: è vicina al concept |
| Gioia | allegria 70% | sorriso da foto 25% | denti rifatti con un'altra tecnica |
| Delusione | triste 80% | stanco 15% | resta |

**Errore di indicazione**: separare e arrotondare i denti ha peggiorato l'effetto dentiera (età letta 8 anni). Nel concept i denti sono una fascia chiara quasi continua, con il labbro inferiore che li sfiora.
**Riserva**: se la gioia non convince neanche così, sorriso a bocca appena socchiusa.

## 19. Espressioni, giro 4: chiuse per le bozze (29/12/2026)
| Espressione | Prima lettura cieca | Seconda lettura |
|---|---|---|
| Sforzo | trattiene il fiato o si sforza 55% | arrabbiato, offeso 45% |
| Concentrazione | imbronciato 55% | perplesso 45% |
| Gioia | felice 85% | furbo o in posa 15% |

**Gioia**: misure dell'apertura vicine al concept (larghezza 49% contro 49,5%, apertura 6,5% contro 6,2%, stima a occhio). Il lettore dice ancora «dentiera» e 6-7 anni: **criterio non raggiunto da vicino**. Accettata da chi coordina perché nella scena 7 il viso è piccolo e il sorriso è naturale.
**Regola**: nei primi piani (scena 6) sorriso a bocca chiusa o appena socchiusa (`espressione(ob, "gioia", 0.5, da="sorriso")`, da rivedere); gioia piena solo nella 7.
**Nota**: i bozzi sulle guance segnalati dal lettore sono stati corretti dopo la lettura, non riletti.

## 20. Vestiti: consegna (29/12/2026)
Valori misurati dal modellatore; revisione indipendente in corso.
| Voce | Risultato |
|---|---|
| Silhouette della felpa | larghezza fra +1,2% e +4,2% del concept; singole righe oltre il 5% |
| Silhouette dei pantaloncini | entro 1,2%, di profilo +5,3% |
| Compenetrazioni con la felpa | nessuna visibile; corde a 55 mm |
| Pelle fuori dai pantaloncini | fino a 6,4 mm all'interno coscia, nascosti nelle inquadrature controllate |
| Tempo in più a fotogramma | 0,2-0,5 s |
| Scene 7 e 5b nel parco | 16 e 19 s a fotogramma, picco 2,07 GB |

**Aperti**: due pieghe sottili ai lati del collo in primo piano, pieghe della manica meno marcate del concept.
**Per il corpo**: da seduto le cosce toccano già l'asse, 2-3 mm in più darebbero spazio alla stoffa; piccoli segni scuri sotto la suola.

## 21. Figura vestita: approvata con ritocchi (29/12/2026)
Revisore nuovo, solo immagini. A colpo d'occhio: «un bambino riccioluto di 5-6 anni con le orecchie grandi, dolce e un po' malinconico»; va in altalena, «si capisce subito».
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Silhouette | 4 | Gesto sull'altalena | 3,5 |
| Proporzioni ed età | 4,5 | Peso e contatto | 3,5 |
| Felpa | 3 | Integrazione nella luce | 4 |
| Pantaloncini | 3,5 | Coerenza con il concept | 4 |
| Scarpe e calzini | 3,5 | Fascino | 4 |
| Vestiti nelle pose | 3 | Effetto inquietante (5 = nessuno) | 3,5 |
| Mani e presa | 4,5 | Difetti tecnici (5 = nessuno) | 3,5 |

**In correzione prima delle bozze**: busto della felpa troppo liscio e rigido, riflessi su occhio e bocca nei profili in studio, gesto e colore della felpa nella 5b, scollo, cavallo dei pantaloncini.
**Prima dell'animazione** (riguardano `corpo.py`): punta bianca delle scarpe da ridurre del 25-30% con la riga blu tutto intorno, piega scura dietro il ginocchio a gambe raccolte.
**Facoltativi**: ginocchia più arrossate, fessura fra gli incisivi visibile, spigolo nella cucitura della spalla.

## 22. Bozze: si possono mostrare con ritocchi (29/12/2026)
Revisore nuovo, immagini con nomi neutri e in ordine casuale. Nessun difetto bloccante. Più forte la scena 6, più debole la 3.
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Silhouette | 4 | Coerenza fra le immagini | 3 |
| Fascino | 4 | Coerenza con il concept | 4 |
| Occhi vivi | 4 | Parco e luce | 4 |
| Pelle non plastica | 3 | Composizione | 3 |
| Mani e presa | 4 | Effetto inquietante (5 = nessuno) | 4 |
| Ricci | 4 | Difetti tecnici (5 = nessuno) | 3 |
| Vestiti | 3 | | |

**Lettura alla cieca**: delusione 85%, gioia 85%, curiosità 85%, sorriso 90%, sforzo 50% (rabbia 40%), concentrazione 50% (broncio 35%). La scena 3 non si capiva come tentativo.

**Corretto dopo il voto (rivotato nella sezione 23)**
- Scena 3: inquadratura più stretta, busto in avanti e gambe che scalciano; espressione mista sforzo e delusione.
- Pelle e felpa troppo scure in 3 e 4, ombre arancio in 5b e 6: luce di riempimento più forte.
- Vuoti neri nello scollo, sotto la felpa e nei pantaloncini: ora c'è l'interno della stoffa. Pelle fuori dalla felpa 0,0 mm con la testa girata fino a 14 gradi.
- Scena 7: manica non più gialla, niente polline davanti a viso e mani.
- Lingua visibile nella «curiosità», seduta senza chiazza bianca, ombra a terra nelle quattro viste.

**Restano, da chiudere prima dell'animazione**: denti della gioia come fascia unica, collo nascosto nella 7 (con il mento più alto si perde il viso), dita sovrapposte nella 5b, foro fra pollice e dita e suole gialle nella 7, punta scura della palpebra nella delusione, più quelli della sezione 21.

## 23. Bozze definitive: si possono mostrare con ritocchi (29/12/2026)
Altro revisore nuovo, stessa griglia, senza sapere cosa era cambiato.
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Silhouette | 4 | Coerenza fra le immagini | 3 |
| Fascino | 4 | Coerenza con il concept | 4 |
| Occhi vivi | 4 | Parco e luce | 4 |
| Pelle non plastica | 4 | Composizione | 3 |
| Mani e presa | 4 | Effetto inquietante (5 = nessuno) | 4 |
| Ricci | 3 | Difetti tecnici (5 = nessuno) | 3 |
| Vestiti | 4 | | |

La soglia del piano (tutto almeno a 4) **non è raggiunta** su ricci, coerenza, composizione e difetti tecnici. La scena 3 ora si legge («prova a darsi la spinta e non ci riesce»). Età letta 6-7 anni, non 5. Concentrazione ambigua: 45% determinazione, 35% diffidenza. Sforzo da fermo: 55% broncio, 35% sforzo.

**Bloccante, corretto dopo il voto (controllo interno)**: ginocchio gonfio nella scena 3, mancava il correttivo della gamba distesa.
**Attenuato, non risolto**: strisce bianche bruciate sul montante sinistro della 7.
**Da chiudere prima dell'animazione**: ricci dello stesso castano in tutte le luci, ciocche tubolari e a punta sotto la mascella; incisivi separati; sopracciglia della concentrazione; arancio sul mento nella 7 e nella 6; spigolo sulle spalle; pollici ripiegati accanto alla corda; occhio di profilo nella 3; età (mascella, occhi, collo).

## 24. Storyboard in 22 tavole: lettura alla cieca (29/12/2026)
Revisore nuovo, solo le immagini in ordine, senza testi. La storia è stata ricostruita bene, vento e idea compresi («piega e stende le gambe insieme al busto e l'altalena parte»).
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Chiarezza della storia | 4 | Continuità | 3 |
| Chiarezza della svolta | 3 | Arco emotivo | 4 |
| Composizione | 4 | Difetti evidenti (5 = nessuno) | 3 |

**Da fermare secondo il revisore, corretti dopo il voto (controllo interno, non rivotati)**
- 3B: gambe raccolte come nel gesto giusto. Ora pedala, una gamba per volta.
- 5B e 5D: di profilo si vedeva una gamba sola. Ora sono sfalsate.
- 5A e 5B: il quadro tagliava il viso alla bocca. Ora taglia sotto il collo.
- Stacco 4C-5A: luce da fredda a calda di colpo. Luce intermedia nella 5a ed ellissi dichiarata.
- Stacco 5D-6A: direzione invertita. Camera della 6 spostata dal lato delle altre.
- 7A: felpa color petrolio. Ridotto il pannello freddo, che in quella posa era troppo vicino.

**Ritoccati anche**: 2C (guarda i piedi, prima lo sguardo non aveva bersaglio), 1B e 1C (più curiosità).
**Restano**: «il vento si vede, ma non che cosa gli insegni» (da verificare nell'anteprima); 2B giudicata superflua (decide Maurizio); albero, scivolo e panchina fuori campo nella 7; schiena dritta nella 3D; sorriso un po' rigido nella 7. Ritmo e sincronia si giudicano solo in movimento.

## 25. Animatic: lettura alla cieca (29/12/2026)
Revisore nuovo, solo fotogrammi ogni mezzo secondo, senza didascalie. La storia è stata ricostruita bene. «Si capisce che riesce, non perché.»
| Voce | Voto | Voce | Voto |
|---|---|---|---|
| Chiarezza della storia | 4 | Arco emotivo | 4 |
| Chiarezza della svolta | 3 | Ritmo e durate | 3 |
| Composizione | 4 | Difetti evidenti (5 = nessuno) | 3 |
| Continuità | 3 | | |

Media 3,4. Il revisore non ha visto il prima e il dopo: questo è il mio confronto fra la sua lettura e le sei correzioni della sezione 24.
- **Tengono**: direzioni degli stacchi («senza scavalcamenti») e taglio del corpo nella 5a.
- **Non bastano**: la 3B che pedala somiglia ancora al gesto giusto; nella 5A le gambe sovrapposte sembrano ancora una; il salto di luce 4-5a si nota ancora; la felpa della 7 vira ancora al petrolio.

**Da correggere prima di animare, secondo il revisore**
- 13,5-14 s: il vento si vede solo dai ricci. Servono foglie o petali da sinistra e uno spostamento netto dell'altalena.
- 14-14,5 s: manca l'inizio del gesto, e lui non si guarda le gambe abbastanza a lungo.
- 7,5-8 e 16-16,5 s: gesto sbagliato e gesto giusto troppo simili. Piedi uniti nel giusto, alternanza esagerata nello sbagliato.
- 14,5-15,5 s: ruotare un po' la camera, così si leggono due gambe.
- Luce: tre salti (6,5-7, 14-14,5 e 19-19,5 s, il peggiore).

**Minori**: 2B sacrificabile (lo dicono ormai due revisori), ricci tagliati in alto nella 4 e nella 6, occhi chiari nella 1, strisce d'ombra sulla felpa nella 6.
**Nota**: «piedi uniti» e «gambe sfalsate» si contraddicono con la correzione precedente. Si risolve con la camera, non sfalsando i piedi.

## 26. Stili, età e sorrisi alla cieca (29/12/2026)
Revisore nuovo, nomi neutri, solo immagini. A = pittorico, B = oggi, C = vicino a Flow. Voti dati prima del giro di ritocchi al pittorico.
| | Pittorico | Oggi | Vicino a Flow |
|---|---|---|---|
| Fascino | 4 | 3 | 3 |
| Unità fra personaggio e ambiente | 3 | 5 | 4 |
| Viso | 3 | 4 | 3 |
| Capelli | 2 | 4 | 2 |
| Leggibilità da lontano | 4 | 4 | 3 |
| Originalità | 4 | 1 | 3 |
| Assenza di difetti | 2 | 4 | 3 |

Sceglie il pittorico, «l'unico con una voce poetica», a patto di rifare ricci e tratteggio sul viso nei primi piani. Ripiego sicuro: lo stile di oggi.

| | Oggi | Cinque anni |
|---|---|---|
| Età dimostrata | 6-7 | 3-4 |
| Somiglianza con un personaggio esistente | 4, «Luca» | 2, tipo generico |
| Fascino, occhi | 4, 4 | 4, 4 |
| Capelli, naturalezza | 4, 4 | 3, 3 |

Sceglie i cinque anni: «più vulnerabile, meno derivativo». Chiede iridi un po' più piccole e un'attaccatura dei ricci più morbida. Iridi e fronte più misurate lo riporterebbero anche verso i cinque anni.

**Sorrisi**, sincerità da 1 a 5: nella 6 `scoperta` 4 (la scelta), bocca chiusa 4, `felice` 3 con un ghigno. Nella 7 `risata` 5 (la scelta), `felice` 3, `gioia` di oggi 2.

**Da correggere dopo la scelta**
- Puntino bianco nella palpebra chiusa della `risata` (verificato: riflesso dell'occhio nella fessura).
- Occhio di profilo quasi bianco nella 1C, in tutti gli stili.
- Denti di `scoperta` ancora un po' da adulto: meno e più tondi.
- Ombra verticale della corda sulla felpa nella 6, sembra una macchia.
- Pittorico: ricci troppo incisi, tratteggio sul viso, orecchio destro che si fonde con la guancia. Ritoccati dopo il voto e rivotati nella sezione 27.
- Vicino a Flow: sopracciglia tagliate di netto, capelli a scaglie, neo che sembra sporco.

## 27. Immagini definitive: secondo voto alla cieca (29/12/2026)
Altro revisore nuovo. Pittorico dopo i ritocchi, e Leonardo di cinque anni con il sorriso nuovo.
| | Pittorico | Cinque anni |
|---|---|---|
| Fascino | 3,5 | 4 |
| Capelli | 2 | 4 |
| Viso, occhi | 3 | 4 |
| Unità con l'ambiente; naturalezza | 3 | 3,5 |
| Leggibilità da lontano | 4 | |
| Originalità | 2,5 | |
| Assenza di difetti | 2 | |

- **Pittorico**: «ha l'atmosfera, ma il personaggio va ridisegnato nei primi piani, a partire da capelli e orecchie». Graffi sul viso e linea sulla maglia non sono più segnalati; i capelli restano a 2.
- **Cinque anni**: 5 anni nelle scene (4 e mezzo-6), 5-6 a figura intera. Il revisore precedente diceva 3-4. Somiglianza con Luca 3 su 5, «aria di famiglia, non copia» (2 per il precedente; il Leonardo di oggi ha 4).
- **Sorrisi su questo viso**: `scoperta` sincerità 3, `risata` 4,5.
- **Da fermare**: denti di `scoperta` troppi e squadrati (lo dicono due revisori); occhio di profilo e scarpe fra i fiori nella 1C pittorica; ricci e orecchio sinistro nei primi piani pittorici.

## 28. Secondo animatic: lettura alla cieca (29/12/2026)
Revisore nuovo, tre pose al secondo, senza didascalie. Ha visto la versione da 43 secondi; quella consegnata è già corretta.
| Voce | Primo animatic | Secondo |
|---|---|---|
| Chiarezza della storia | 4 | 4 |
| Chiarezza della svolta | 3 | 3 |
| Composizione | 4 | 4 |
| Continuità | 3 | 3 |
| Arco emotivo | 4 | 4 |
| Ritmo e durate | 3 | 3 |
| Assenza di errori | 3 | 3 |
| Apertura | | 4 |
| Chiusura | | 3 |

- **Funziona**: il vento dell'inizio che torna a metà storia è «chiaro, il migliore» dei richiami. La storia è stata ricostruita per intero.
- **Non bastava**: «si vede che riesce, non perché».

**Corretto dopo il voto**
- 5a: camera di tre quarti con viso e piedi insieme (il cavalletto vicino non si vede, le ombre sì). La prima spinta fuori tempo frena, lui se ne accorge, la seconda è a tempo.
- 4: spinta del vento da 6 a 11 gradi.
- 2a: a figura intera, in piedi davanti alla seduta. Prima sembrava già seduto.
- 3: 4 secondi invece di 5. 5b: due dondolii invece di uno, da 12 a 17 gradi.
- Luce: la 4 si scalda verso la fine e la 5b è già a due terzi della strada verso il tramonto.
- 8: la camera si ferma prima della dissolvenza.
- 7: la risata cresce e scoppia nel punto più alto.

## 29. Secondo animatic corretto: seconda lettura alla cieca (29/12/2026)
Revisore nuovo, tre pose al secondo, senza didascalie né audio.
| Voce | 28 | 29 |
|---|---|---|
| Chiarezza della storia | 4 | 4 |
| Chiarezza della svolta | 3 | 2,5 |
| Composizione | 4 | 4 |
| Continuità | 3 | 3 |
| Arco emotivo | 4 | 4 |
| Ritmo e durate | 3 | 3 |
| Apertura | 4 | 4 |
| Chiusura | 3 | 4 |
| Assenza di errori | 3 | 3,5 |

La chiusura è migliorata, **la svolta no**. Prima di animare:
1. 19,3-22,7: guarda in basso e non si vede che cosa. Dettaglio di un secondo su gambe e sedile spinti dal vento, poi di nuovo il volto.
2. 12-15 e 23-26: i due tentativi si somigliano. Il primo più scomposto, il secondo con pose estreme più nette, meglio dalla stessa inquadratura di profilo.
3. 27,0: salto di luce dall'azzurro all'oro, ancora presente. Va scaldata anche la 5a.
4. 27,3-32,7: due dondolii troppo simili. Accorciare, o far crescere di più l'ampiezza e anticipare un primo sorriso.

Minori: altalena di colpo ferma a 5,0; passaggi saltati a 8,7 e 10,3; di fronte sembra in piedi (36,7 e 41). L'anello scuro vicino al gomito nella scena 3 è l'interno della manica, controllato: non è un difetto. Visto da noi: scivolo tagliato a destra nella 2a.

## 30. Maglietta nelle scene del film (29/12/2026)
Revisore nuovo, 16 fotogrammi di prova e un dettaglio, senza spiegazioni. Voti dati **prima** delle correzioni.
| Voce | Voto |
|---|---|
| Maglietta | 3,5 |
| Pieghe | 3 |
| Braccia | 4 |
| Posa in piedi | 3 |
| Espressioni | 3 (primi piani 4,5, volo in basso 1,5) |
| Assenza di errori | 3 |

Conferma mani sulle corde, gomiti, orli, colletto e dinosauro. Nessuna pelle che buca la stoffa.

**Corretto dopo il voto, controllato da noi e non rivotato**
- 7 e 8, quando passa in basso: il viso sembrava un ghigno. Testa più alta e risata quasi piena.
- 2a: la manica del braccio alzato pendeva come un'aletta. Ora l'orlo segue il braccio.
- 3, 5a, 5b: la piega sotto l'ascella era una riga chiara che pareva uno strappo. Ora è morbida.

**Resta**
- 2a: gambe dritte e peso centrato, un po' rigido. Da sciogliere quando si anima.
- Interno delle maniche molto scuro; lucciole sulla maglietta che sembrano bottoni; petto quasi senza pieghe.

Trovati da noi prima del voto: braccio alzato che bucava la manica nella 2a, macchia azzurra sulla pancia nel volo (la luce fredda era tarata sulla felpa).

## 31. Animatic con maglietta e suoni registrati: terza lettura alla cieca (29/12/2026)
Revisore nuovo, tre pose al secondo, senza didascalie né audio.
| Voce | 29 | 31 |
|---|---|---|
| Chiarezza della storia | 4 | 4 |
| Chiarezza della svolta | 2,5 | 3 |
| Composizione | 4 | 4 |
| Continuità | 3 | 3 |
| Arco emotivo | 4 | 4 |
| Ritmo e durate | 3 | 3 |
| Apertura | 4 | 3 |
| Chiusura | 4 | 4 |
| Assenza di errori | 3,5 | 3 |

Racconta da solo la storia giusta. Che il vento gli insegni il gesto però lo deduce, non lo vede. Proposte, **non applicate**, decide Maurizio:
1. 19,3-21,3: dettaglio delle gambe da 1,1 a 2,5-3 s, con un'andata e un ritorno, poi un piccolo gesto voluto.
2. 21,7: resta un salto di luce fra la 4c e la 5a. Partire con la luce di prima e scaldare durante la riuscita.
3. 27,3: stacco fra 5a e 5b troppo simile, 11 s di dondolio. Allargare o riprendere dal basso e togliere 1,5 s.
4. 0-8,7: partenza lenta, togliere circa 1,5 s.
5. 25,7-26,3: la corda gli passa sul viso nella prima spinta riuscita.
6. 33: bocca dello stupore piccola e storta.

## 32. Terzo animatic: quarta lettura alla cieca (29/12/2026)
Revisore nuovo, tre pose al secondo più ogni stacco e le due dissolvenze da vicino, senza spiegazioni né audio.
| Voce | 31 | 32 |
|---|---|---|
| Chiarezza della storia | 4 | 4 |
| Chiarezza della svolta | 3 | 3,5 |
| Composizione | 4 | 4 |
| Continuità | 3 | 3,5 |
| Arco emotivo | 4 | 4,5 |
| Ritmo e durate | 3 | 4 |
| Apertura | 3 | 4 |
| Chiusura | 4 | 4,5 |
| Assenza di errori | 3 | 3 |

**Fatto in questo taglio**: gambe da 1,1 a 2,4 s con un dondolio intero (19,4-21,8); la 5a parte con la luce della 4c e si scalda; camera della 5a verso il davanti, la corda sfiora solo ricci e orecchio; 5b larga; bocca dello stupore tonda e pari; dissolvenze di mezzo secondo a 10,3 e 33. In più, non chiesto: bocca pari anche nella 4c. Via anche il tentativo sbagliato della 5a, che allungava il dondolio.

**Stacchi**: morbidi 16,0 19,4 21,8 23,5 39,3; giusti 5,0 10,3 28,3 35,8; un po' bruschi 2,5 8,7 12,0 e la dissolvenza a 33.

**Corretto dopo il voto, non rivotato**: a 28,3 il cielo tornava più freddo. Solo montaggio (`CALDO` in `animatic_video.py`).

**Resta, decide Maurizio**
1. 35,8-40: di fronte, nel volo, sembra in piedi: le cosce spariscono e la tavoletta pare dietro. Per il revisore è il difetto più serio.
2. 19,4-28: la prima spinta voluta è timida, e nel dettaglio delle gambe non si vedono foglie: che siano le gambe a spingere si deduce.
3. 12,0: dal sole all'ombra di colpo, e il sorriso sparisce.
4. 34,3-35: a testa indietro l'orecchio lontano sembra un rigonfiamento della mandibola.
5. 28,3-33: Leonardo si sovrappone a palo, tronco e scivolo; un fiore sfocato in basso a destra.

## 33. Prova di movimento a colori piatti: revisione del solo movimento (29/12/2026)
`bozze/prova-movimento-v1.mp4`, tutto il film, 24 fotogrammi veri al secondo. Revisore nuovo, nove strisce da otto (o dodici) immagini al secondo: non ha visto il video scorrere, quindi non giudica la fluidità.
| Tratto | Voto | Difetto principale |
|---|---|---|
| Camminata, 5,9 | 2,5 | Arresto senza peso, poi fermo come una statua (7,6-8,5); le scarpe escono dal quadro |
| Mano sulla corda, 8,7 | 2 | La mano è già sulla corda: manca il gesto |
| Calci, 12,0 | 2,5 | Ritmo a metronomo, l'altalena trema invece di dondolare |
| Folata, 16,8 | 4 | Busto un po' rigido |
| Gambe mosse dal vento, 19,4 | 3 | Le gambe si muovono troppo: sembra che spinga già |
| Prima spinta, 24,5 | 3,5 | Manca lo sforzo di braccia e viso |
| Dondolio largo, 28,3 | 3,5 | Gambe meno distese che nella prima spinta |
| Stupore e sorriso, 32,9 | 3 | Viso congelato fra 34,2 e 35,2 |
| Volo, 35,9 | 3,5 | Risata identica per tre secondi |

**Prima della prova, scelti da Maurizio**: volo di tre quarti con le ginocchia alzate; prima spinta piena (confronto in `bozze/prove/confronto-spinta-e-volo.jpg`). Le due correzioni non sono ancora nell'animatic, che resta il terzo taglio.

**Misure nostre**: nessun salto fuori dagli stacchi. Corretto uno scatto della testa a 34,0 s. Resta un lieve cambio di velocità quando il gesto passa dalla posa centrale (25,4 s): le pose sono interpolate a tratti dritti.

**Priorità per l'animazione vera**: 1) altalena e gambe, 2) peso e vita del corpo, 3) volto.

## 34. Animazione vera, revisione per gruppi (notte fra il 29 e il 30/12/2026)
Revisore nuovo a ogni giro, strisce ogni 2-4 fotogrammi più i fotogrammi singoli e le misure degli scatti. Verdetto secco: pronta per il finale o da rifare.

**Gruppo 1, altalena e gambe: tutto pronto.** Calci 4 (era 2,5), folata 4 (4), gambe mosse dal vento 4,5 (3), prima spinta 4,5 (3,5), dondolio largo 4 (3,5). Aggiunti dopo: un sospiro quando si arrende e il calcio della gamba vicina un po' più alto.

**Gruppo 2, camminata e mano, primo giro.** Camminata 4 (2,5): pronta. Mano sulla corda 2,5 (2): da rifare, la mano partiva già sovrapposta alla corda e l'esitazione non si leggeva. Rifatta: parte a 21 cm, si ferma a 15 con un piccolo ritiro, va col palmo dietro la corda, tocca, stringe, la corda cede; gli occhi si alzano solo dopo la presa.

**Gruppo 3, viso e volo, primo giro.** Stupore e sorriso 4: pronta (facoltativo il respiro, aggiunto con le sopracciglia; ammorbidito il mento, che a 849 scendeva troppo in fretta). Volo 4: pronta (facoltative accolte: la bocca segue gli scoppi di risata, in alto le ginocchia si distendono di più). Chiusura 3: da rifare solo la camera, che a 981-984 andava di colpo tre volte più veloce; ora è una curva sola.

**Revisione conclusiva (revisore nuovo, 30/12 all'1:03).** Fermata 4, mano 4, volo 4,5, chiusura 4: tutte pronte. Accolte le facoltative più utili: lo sguardo in alto dura di più, i piedi stanno fermi mentre afferra la corda, in chiusura gli occhi non si riaprono a ogni giro. Questi ritocchi li ho controllati io sui fotogrammi, il revisore non li ha rivisti.

**Collaudo del finale.** Un fotogramma a qualità piena per scena: memoria video 4,8 GB su 6. Trovato e corretto un difetto che i colori piatti nascondevano: nei calci il pantaloncino bucava l'orlo della maglietta.

**Tempi del finale.** Con il vento su erba e alberi in tutte le scene un fotogramma costava 20,4 secondi. Tolto il mosso solo a erba, fiori e foglie, che si spostano di un'inezia, scende a 14,2; differenza media fra le due immagini 0,13 livelli su 255.

**Durante il finale.** Due difetti visti solo a qualità piena e corretti prima di montare. Nei battiti di ciglia spariva la riga delle ciglia: la palpebra ora si ferma all'80%. Nel volo e nella chiusura petali e polline restavano appesi fermi in aria: ora scorrono, ondeggiano e nessuno passa davanti al viso. Le prove a colori piatti non mostravano né petali né polline, quindi nessun revisore poteva accorgersene.

**Controllo dei fotogrammi.** 1.404 immagini, nessuna rotta o mancante, nessun salto fra fotogrammi vicini dentro una scena.

**Il film, prima versione: revisione indipendente.** Voti: parco vuoto 5, altalena 5, arrivo 3, corda 4, seduto 3, calci 5, sconforto e folata 5, gambe 4, capisce 5, spinge 4, di profilo 4, stupore e sorriso 4, volo 4, allontanamento 4, titoli 5. La storia si capisce senza parole. Verdetto: da correggere prima, per tre difetti verificati: occhio bianco di profilo nella camminata (152-180), denti gialli appena scoperti (807-812), pantaloncini coperti dalla maglietta nel volo e nella chiusura. Consigliati: respiro mentre è seduto (255-287), alberi di sfondo che si muovano nella folata. Nessuno scatto, sfarfallio o compenetrazione evidente. Le correzioni sono nel codice, da rendere.

## 35. Prova della versione 2 (30/12/2026, pomeriggio)

Prova muta a colori piatti, senza didascalie, mostrata a un revisore che non sapeva niente della storia. L'ha raccontata giusta. «Che cosa ha visto quando ha guardato in basso?»: le sue gambe, che si piegano indietro e si allungano avanti. «Come riesce ad andare più in alto?»: col busto e le gambe a tempo, chiaro anche per contrasto con i calci di prima. Che le gambe siano il segreto lo ha dedotto dalla scena dopo.

Voti: 4, 5, 4, 3, 4, 4, 5, 3, 5, 4, 4, 4, 4, 5. Da correggere prima del render, tutto fatto e ricontrollato: interno nero della manica nella 4b (ora bruno, si legge come ombra), punte delle scarpe nella 6, salto fra 200 e 201 (Leonardo arriva 8 fotogrammi dopo; migliorato, non eliminato). Sistemati anche due battiti di ciglia. Secondo verdetto: via libera.

Lasciato com'è: la corda vicina che passa su orecchio e tempia nella 5a e nella 5b, scivolo e panchina visibili nei tentativi e non nella prima spinta, lo stacco da in piedi a seduto.

## 36. The Swing, versione 2 finita (31/12/2026, notte)

Film a qualità piena mostrato a un revisore nuovo, senza storia né documenti. L'ha raccontata giusta. Voti: movimento 4, recitazione 4,5, luce e colore 4,5, immagine 4,5, stacchi 4, insieme 4,5. L'audio non è stato giudicato. Verdetto: **pronto**, nessun difetto vale da solo un nuovo render.

Difetti visibili a velocità normale, tutti lievi (secondi del film):
- 24,0-24,3: la mano lontana riapre le dita per riprendere la corda, ma le richiude nascosta dietro il busto. Verificato: sembra che molli la presa.
- 8,3-8,8: all'inizio della presa il braccio che si alza è coperto dal busto.
- 8,3 e 10,3: dall'arrivo alla corda e da in piedi a seduto, stacchi bruschi.
- 11,8: da sole pieno a mezza ombra.
- 5,0: le margherite in primo piano dell'apertura sono più rade nell'arrivo.

Meglio della v1: passi visibili, slancio leggibile, sfondo pulito nel volo, scivolo non più bruciato, più aria nel sorriso. Peggio: la mano lontana e le margherite.
