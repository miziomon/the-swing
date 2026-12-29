# Suoni e musica

Musica, risata e suoni li ha scelti Maurizio. Vento, cigolio e cicale sono registrazioni CC0 di Freesound (`musica/suoni/`, autori in `RIFERIMENTI.md`), montate da `src/suoni.py`: il vento è quasi muto e sale con le folate, il cigolio ha una voce per l'andata e una per il ritorno, posate sul moto dell'altalena, le cicale tacciono con il vento e calano verso sera. Livelli regolati con le misure: il giudizio a orecchio è di Maurizio. La traccia da sola è in `bozze/suoni-provvisori.wav`.

## I momenti che contano
Tempi del terzo animatic, 46,7 secondi: rispetto al secondo cambia solo «Trova il ritmo». Vengono da `src/taglio.py`.

| Secondi | Che cosa succede | Per la musica o la risata |
|---|---|---|
| 0,0 | Parco vuoto, tutto fermo | Silenzio, o quasi |
| 1,7 | Primo soffio, l'altalena si muove | La musica può entrare qui |
| 5,0 | Entra Leonardo | |
| 12,0 | I tentativi | Si trattiene |
| 16,0 | Il sospiro | Il punto più vuoto |
| 17,0 | Torna lo stesso vento | Torna il tema dell'inizio |
| 24,9-26,2 | Prima spinta giusta | Parte il ritmo |
| 28,3 | Trova il ritmo | Cresce |
| 33,0 | Se ne accorge | Si apre |
| 35,8 | Il volo | **Risata**, piena; punto più alto a 37,5 |
| 39,3 | La camera si allontana | La risata continua, più lontana |
| 44,1-45,6 | Dissolvenza al nero | |
| 45,6-46,7 | Nero | Ultimo cigolio |

## Che cosa cercare
- **Musica**: un'oscillazione dura 2,83 secondi. Un valzer a **63-64 battute al minuto** (o 127) fa cadere una misura (o due) su ogni dondolio. Dal soffio di 17,0 in poi l'altalena non perde mai il tempo: i punti estremi cadono a 17,7 secondi e poi ogni 1,42. Serve un brano di almeno 50 secondi, che si possa tagliare all'inizio.
- **Risata**: un bambino di circa cinque anni, da solo, senza musica né altre voci. Servono 6-8 secondi, o due o tre risate brevi da montare. Meglio se parte da un'inspirazione stupita: copre il passaggio dalla scena 6 alla 7.
- **Licenze**: vanno conservati pagina, autore e licenza di ogni file. Per la voce di un bambino vero serve il consenso scritto dei genitori.
- **Lyria 4** (Google, su OpenRouter, 0,10 $ a generazione): brani da circa 45 secondi a 5 minuti. La durata si chiede nel testo e non è esatta: si genera più lungo e si taglia. Accetta indicazioni a tempo («0:17 torna il tema») e rifà un solo tratto. Il tre quarti e gli effetti sonori non sono documentati. Mette una filigrana inudibile (SynthID). Condizioni d'uso commerciale da verificare.

## Musica scelta (29/12/2026)
Due prove con Lyria 4, 52 secondi l'una, 0,20 $ in tutto (`src/musica.py`, brani e richieste in `musica/`). **Maurizio ha scelto la B**: chitarra acustica folk, poi contrabbasso, mandolino e percussioni leggere.
- Il suo riferimento è «My October» di The Folks. Nessuno di noi agenti l'ha ascoltato e non è stato caricato su Lyria: la richiesta descrive solo genere e strumenti.
- La ripresa dopo la pausa cade sull'inizio del volo, a 35,8. Sul sospiro la musica si abbassa. Le battute a tempo con l'altalena non sono verificate.

## Risata
Scelta da Maurizio: [Boy giggling, playful laugh](https://pixabay.com/it/sound-effects/le-persone-boy-giggling-playful-laugh-hd-379353/) su Pixabay. Il sito blocca lo scaricamento automatico: l'ha scaricata lui in `musica/risata/`. Il file originale non va nel repository.
- Parte a 35,7, un attimo prima dello stacco sul volo. Tre scoppi, poi un risolino a 40,6. Dalla chiusura in poi si allontana con la camera.
- Mentre ride la musica si abbassa.

## Livelli (29/12/2026)
Maurizio: vento e cicale troppo forti rispetto alla musica. Ora stanno circa 20 dB sotto, e solo le due folate emergono. I livelli dei suoni sono fissi in `src/suoni.py`; prima il volume finale veniva rialzato in automatico.

Poi ha chiesto la musica ancora un po' più bassa: tolti altri 3 dB. Sotto i titoli di coda il brano B riprende da 34,3 e arriva al suo finale naturale.
