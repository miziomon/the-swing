# Prova di stile pittorico

Le stesse cinque inquadrature (1C, 4B, 5D, 6B, 7C) dipinte a gouache e matita. Modelli, pose, camere e luci sono quelli di oggi: cambia solo come diventano immagine. Risultati in `bozze/prove/pittorico/`.

## Come funziona
1. `src/stile_pittorico.py` monta la tavola come lo storyboard, toglie sfocatura e riflessi e fa due render: uno piccolo per colore e luce, uno a risoluzione doppia e un solo campione con materiale, distanza, orientamento e **punto a riposo** di ogni superficie.
2. `src/finitura_pittorica.py` ridipinge da zero, dal cielo al viso, uno strato alla volta. Non è un filtro: ogni pennellata nasce da un pezzetto di superficie e gli resta attaccata, con forma, tono e ordine sempre uguali.
3. Ogni strato ha la sua mano: velature per il cielo, macchie per chiome e colline, fili per l'erba, pennello lungo il pezzo per legno e tronco, campiture con ombra, mezzo tono e luce per la figura.
4. I ricci sono disegnati ciocca per ciocca sulla linea di centro che li genera in 3D. Occhi, bocca e sopracciglia non ricevono pennellate. Matita colorata solo su figura, corde e legno, più un tratteggio nelle ombre.

## Tempi (RTX 3060 Laptop)
| Passo, 1600x670 | Secondi a fotogramma |
|---|---|
| Render del colore, 48 campioni, più guida | 15-24, con altri lavori in corso e forse un po' di attesa della scheda |
| Finitura su processore, senza scheda grafica | 16-30, circa 3 GB di memoria |

Il look di oggi costa 13-23 s a 1920x804 con 128 campioni, misurati a computer libero: il confronto è quindi approssimativo. Finora il pittorico costa all'incirca il doppio, ma la finitura può girare su più fotogrammi insieme mentre la scheda rende i successivi.

## Tenuta in movimento
12 fotogrammi veri (448-459), 960x402, andata e ritorno a 24 fps: `movimento.mp4`. Differenza media fra fotogrammi vicini, su 255, con il moto della figura compensato:

| | Dipinto | Render di partenza | Filtro uniforme di OpenCV |
|---|---|---|---|
| Fondo fermo | 0,05 | 0,09 | 0,41 |
| Figura | 3,8 | 4,3 | 9,7 |

Non sfarfalla: le pennellate restano attaccate. Si nota ancora qualche linea a matita che compare o sparisce (orecchio, dita) e la grana della carta ferma sullo schermo. Con il vento (0,3, due soli fotogrammi) erba e chiome cambiano in media come nel render (1,1 contro 1,3), ma con qualche salto più forte: va provato su una ripresa lunga.

## Limiti
- I ricci di profilo e in piccolo sembrano un po' treccine; quelli ribelli spariscono nella massa.
- Nell'ultima scena il controluce sul bordo della figura quasi si perde e il viso è più in ombra.
- Nel primo piano della 6B le narici risultano più marcate che nel 3D.
- Nella 1C il viso è alto 60 pixel: occhio e bocca sono un segno, l'espressione si legge meno.
- Il motion blur non c'è: in uno stile disegnato va scelto se farne a meno o disegnarlo.

## Per portarlo su tutto il film
- Ancorare il cielo alla direzione e non allo schermo, per le inquadrature in cui la camera avanza (scena 1); decidere la misura delle celle per ripresa, non per fotogramma.
- Collegare i ricci disegnati alla molla che muoverà le ciocche: usano già gli stessi assi.
- Tarare i colori scena per scena: controluce dell'ultima scena e legno al sole sono da rifinire a occhio.
- Passata di controllo su ogni ripresa, perché piccoli difetti di maschera si vedono solo in movimento.

## Come si rifà
```bash
export GPU_LOCK=C:/.../render/.gpu        # il lock della cartella principale
blender -b --factory-startup -P src/stile_pittorico.py -- 1C 4B 5D 6B 7C
blender -b --factory-startup -P src/stile_pittorico.py -- w=960 movimento
```
