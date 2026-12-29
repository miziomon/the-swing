# Prova di stile pittorico

Le stesse cinque inquadrature (1C, 4B, 5D, 6B, 7C) dipinte a gouache e matita. Modelli, pose, camere e luci sono quelli di oggi: cambia solo come diventano immagine. Risultati in `bozze/prove/pittorico/`.

## Come funziona
1. `src/stile_pittorico.py` monta la tavola come lo storyboard, toglie sfocatura e riflessi e fa due render: uno per colore e luce, uno a risoluzione doppia e un solo campione con materiale, distanza, orientamento e **punto a riposo** di ogni superficie.
2. `src/finitura_pittorica.py` ridipinge da zero, dal cielo al viso, uno strato alla volta. Ogni pennellata nasce da un pezzetto di superficie e gli resta attaccata, con forma, tono e ordine sempre uguali.
3. Ogni strato ha la sua mano: velature per il cielo, macchie per chiome e colline, fili per l'erba, campiture a tre toni per la figura. I ricci sono masse di tono con una pennellata di luce, disegnate sulle stesse linee che li generano in 3D.
4. Matita solo su figura, corde e legno, con un tratteggio leggero nelle ombre di mani, gambe e vestiti. Sul viso niente tratteggio: ombre a campitura morbida.

## Tempi (RTX 3060 Laptop)
Secondi a fotogramma a 1920x804, con questo solo lavoro sulla scheda grafica, tranne i primi istanti della 5D:

| | 5D | 6B | 7C |
|---|---|---|---|
| Due render (48 campioni e guida) | 28 | 14 | 11 |
| Finitura, solo processore | 23 | 18 | 22 |

Il look di oggi costa 13-23 s. La scheda lavora quindi per un tempo simile; in più c'è la finitura, che può girare mentre la scheda rende il fotogramma dopo. Memoria della finitura: circa 3 GB a 1600x670.

## Tenuta in movimento
`movimento.mp4`: 12 fotogrammi veri (448-459) a 960x402, andata e ritorno a 24 fps. Differenza media fra fotogrammi vicini, su 255, con il moto della figura compensato:

| | Dipinto | Render di partenza | Filtro uniforme di OpenCV |
|---|---|---|---|
| Fondo fermo | 0,05 | 0,09 | 0,41 |
| Figura | 3,4 | 4,3 | 9,7 |
| Erba, foglie e fiori con vento 0,3 (5 fotogrammi) | 1,1 | 1,2 | non misurato |

Le pennellate restano attaccate e non sfarfallano. Vale per camera ferma, ricci rigidi e un quinto di secondo di vento: camera mobile, ricci che si muovono e riprese lunghe non sono provati.

## Limiti
- Qualche linea a matita compare o sparisce in movimento (orecchio, spalla, dita). Con il vento i fiori cambiano a scatti un po' più forti che nel render.
- Occhi, bocca e denti sono ancora quelli del render, solo ripuliti. Nella 1C il viso è alto 60 pixel e l'espressione si legge meno.
- Nella 7C il controluce sul bordo della figura quasi si perde. Nella 6B la chioma in ombra, in alto, resta una massa quasi piatta.
- Il cielo e la grana della carta sono fermi sullo schermo: se la camera avanza (scena 1) vanno ancorati alla scena.

## Per portarlo su tutto il film
- Ancorare il cielo alla direzione, collegare i ricci alla molla che li muoverà, decidere se disegnare il motion blur o farne a meno, tarare i colori scena per scena e controllare ogni ripresa in movimento.
