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
| Vento, cigolio, cicale | nostri, `src/suoni.py` | nessun vincolo |
| Montaggio | FFmpeg | LGPL/GPL |

I titoli (`src/titoli.py`) elencano solo ciò che è servito al film. OpenCV e scikit-image sono stati usati nelle prove, non qui.
