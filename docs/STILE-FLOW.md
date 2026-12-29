# Prova di stile «vicino a Flow»

Stesse scene, camere, pose ed espressioni del film: cambia solo come sono dipinte. Tutto sta in `src/stile_flow.py`, gli altri file non sono toccati. In `bozze/prove/flow/` ci sono 1C, 4B, 5D, 6B, 7C (1600x670) e `movimento.mp4`.

## Che cosa è cambiato e perché
- **Luce a gradini.** Ogni superficie ha due o tre toni con il bordo rotto da pennellate, scelti da una tavolozza per ogni luce del film. È la cosa che si nota di più, e toglie il lucido.
- **Pennellate ancorate all'oggetto.** Macchie e setole sono calcolate sulle coordinate a riposo, non sullo schermo. Niente filtri sull'immagine finita: scivolerebbero sulle superfici.
- **Capelli per masse.** Nastri pieni al posto dei singoli capelli; il bordo acceso in controluce gira attorno alla chioma, non a ogni ricciolo.
- **Viso.** Via lentiggini, peluria e ciglia. Occhi piatti con un solo punto di luce, sopracciglia dipinte. Il neo resta, perché è un tratto di Leonardo. Bocca e forme del viso sono quelle di oggi.
- **Natura.** Foglie e fili d'erba a tono unico, prato più rado, alberi lontani a tocchi larghi, nuvole a macchie.
- **Aria.** Foschia che cresce con la distanza, colori meno saturi, contrasto più basso.
- **Motore.** EEVEE al posto di Cycles.

## Tempi per fotogramma
Tavola 5D a 1920x804, stessa scheda, condivisa con altri lavori e in momenti diversi: le misure sono indicative. Alla posa vanno altri 2 s circa in entrambi i casi.

| Look | Primo fotogramma | Seguenti |
|---|---|---|
| Flow, 32 campioni | 11,7 s | 4,1-4,9 s |
| Flow, 64 campioni | non misurato | 6,0-7,3 s |
| Oggi, 96 campioni | 13,8 s | 14,2-23,2 s |
| Oggi, 128 campioni | non misurato | 14,8 e 20,2 s, più uno isolato a 52 s (13-23 s nel README) |

Il primo fotogramma può durare molto di più se la scheda è occupata e gli shader sono da compilare: in un giro ci sono voluti quasi 3 minuti.

## Tenuta in movimento
Misurata su 12 fotogrammi consecutivi della 5D a 960 px, a camera ferma, nei due look.
- Fuori dalla figura l'immagine è immobile: variazione massima 0,16 livelli su 255 (oggi 1,83, per la grana di Cycles).
- Nella zona della figura, tolto il moto, il residuo medio è 3,0 livelli contro i 5,0 di oggi. Una parte del vantaggio viene dal minore dettaglio dei capelli.
- A occhio le macchie restano attaccate a testa, felpa e gambe. Si spostano solo i bordi fra luce e ombra, com'è giusto quando il corpo ruota.

## Limiti
- Nel filmato di prova i ricci sono rigidi con la testa, e foglie ed erba sono ferme. Non sono provati vento, camera in movimento e sfocatura di movimento.
- Da vicino i ricci sembrano un po' scaglie, e in 4B si vede un puntino di pelle fra i ricci sulla fronte.
- In 1C l'occhio è quasi tutto bianco: dipende dalla posa ed è così anche oggi.

## Per portarlo su tutto il film
- Muovere le ciocche con la stessa molla dei ricci di oggi, e provare vento e camera in movimento.
- Controllare le altre tavole una per una, ritoccando le tavolozze delle luci.
