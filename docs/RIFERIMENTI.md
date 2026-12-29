# Riferimenti

## Progetti studiati
| Fonte | Licenza | Uso |
|---|---|---|
| [Keep Warm](https://github.com/awesomeguy2323/keep-warm) | nessuna | solo idee: viso senza cuciture, iride incassata dietro la cornea, foschia calcolata nei materiali, audit geometrico. Nessun codice copiato |
| [Wingspan](https://github.com/awesomeguy2323/wingspan) | MIT | struttura della guida di stile; codice riusabile citando la licenza (per ora non usato) |

## Strumenti
| Strumento | Licenza | Uso |
|---|---|---|
| Blender 5.2.2 LTS, Cycles, Geometry Nodes | GPL | modelli, render, particelle (petali, polline, vento) |
| NumPy, SciPy, scikit-image | BSD | geometria e superfici |
| OpenCV | Apache 2.0 | controlli e finitura |
| Pillow | MIT-CMU | anteprime |
| Intel Open Image Denoise | Apache 2.0 | rumore |

Nano Banana (via OpenRouter) produce solo i concept, che non entrano nel film.

## Valutati e scartati
| Cosa | Perché |
|---|---|
| Hair Dynamics / XPBD di Blender 5.2 | sperimentale; nelle prove i ricci perdono la forma |
| [Sapling](https://extensions.blender.org/add-ons/sapling-tree-gen/), [Modular Tree](https://extensions.blender.org/add-ons/modular-tree/) | recensioni con problemi su Blender 5.x (non provati qui). Generatore di alberi nostro |
| [MPFB / MakeHuman](https://extensions.blender.org/add-ons/mpfb/) | base umana realistica, e contraria alla regola «tutto da codice» |

## Come si impara a spingersi
- Hirata et al., *Initial phase and frequency modulations of pumping a playground swing*, Phys. Rev. E 107, 044203 (2023), [PubMed](https://www.pubmed.gov/37198838/): a piccola ampiezza rende di più inclinarsi all'indietro vicino al punto più basso mentre si va in avanti; quando l'ampiezza cresce il momento migliore anticipa verso l'estremo posteriore.
- [Physics World](https://physicsworld.com/?p=106997): gambe distese in discesa, raccolte verso la cima.
- Periodo del pendolo: `T = 2π√(L/g)`, cioè 2,84 s con L = 2 m (circa 68 fotogrammi).

Le fonti scientifiche sono state lette in sintesi dai risultati di ricerca, non nel testo integrale: da riaprire prima dell'animazione.

## Audio e titoli di coda
| Cosa | Fonte | Condizioni |
|---|---|---|
| Musica «Playground Swing» | generata con Google Lyria 4 su OpenRouter | uso commerciale da verificare; filigrana SynthID |
| Risata «Boy Giggling, Playful Laugh» | [virtualzero, Pixabay](https://pixabay.com/it/sound-effects/le-persone-boy-giggling-playful-laugh-hd-379353/) | licenza Pixabay, da rileggere prima di pubblicare; il file da solo non si ridistribuisce |
| Cigolio e cicale | Freesound: cigolio-3 e cicale-2 della tabella sotto, scelti da Maurizio | CC0 |
| Vento | Freesound: vento-3, **provvisorio**, deve ancora scegliere | CC0 |
| Montaggio | FFmpeg | LGPL/GPL |

### Suoni registrati in prova
Anteprime MP3 da Freesound in `musica/suoni-da-ascoltare/` (fuori dal repository); quelle usate nel film sono in `musica/suoni/`. I venti da 3 a 7 sono i primi 60 secondi, portati allo stesso volume. Licenza **CC0** letta sulla pagina di ognuno: nessun obbligo di citazione, ma gli autori vanno nei titoli.
| File | Suono e autore | Durata |
|---|---|---|
| cigolio-1 | [Swing, karlis.stigis](https://freesound.org/s/168640) | 1:21 |
| cigolio-2 | [Swing.WAV, Sandermotions](https://freesound.org/s/278861) | 0:24 |
| cigolio-3 | [clean_swing_squeaking, DanielVega](https://freesound.org/s/610413) | 0:22 |
| vento-1 | [LateSummer quiet woods, kvgarlic](https://freesound.org/s/650337) | 9:32 |
| vento-2 | [Autumn woods soundscape, kvgarlic](https://freesound.org/s/832629) | 5:25 |
| vento-3 | [Wind in Cottonwood Trees Utah, Danjocross](https://freesound.org/s/579250) | 2:35 |
| vento-4 | [Riverdale south wind, SoundsLikeYukon](https://freesound.org/s/723569) | 1:54 |
| vento-5 | [Wind Through Leaves, craigsmith](https://freesound.org/s/817192) | 1:06 |
| vento-6 | [Soft Wind in the Trees, Borgory](https://freesound.org/s/751473) | 2:27 |
| vento-7 | [SummerWindThroughOakLeaves, kvgarlic](https://freesound.org/s/435206) | 3:57 |
| cicale-1 | [Cicada in the countryside, felix.blume](https://freesound.org/s/384237) | 8:20 |
| cicale-2 | [DeepSummerInsectsJune, kvgarlic](https://freesound.org/s/161980) | 2:51 |
| cicale-3 | [Biokovo, blaukreuz](https://freesound.org/s/195731) | 0:56 |

I titoli (`src/titoli.py`) elencano solo ciò che è servito al film. OpenCV e scikit-image sono stati usati nelle prove, non qui.
