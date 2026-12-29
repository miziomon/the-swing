# Ripresa dopo il riavvio del 29/12/2026

Lavoro messo in pausa verso le 13 per riavviare il computer. File provvisorio: va tolto quando tutto è ripartito.

## Dove siamo

| Parte | Stato | Dove |
|---|---|---|
| Repo | online e privato, commit locali da pushare | `miziomon/leonardo_altalena` |
| Immagini «prima» dello storyboard | fatte tutte e cinque | `render/differenze/` |
| Storyboard v3 | codice pronto, mancano le immagini del sorriso | `src/tavole.py`, `src/storyboard_pdf.py` |
| Animatic | 82 pose su 127 | `render/animatic/`, `src/animatic.py` |
| Durata | parere scritto | `docs/DURATA.md` |
| Prove di stile, 5 anni, sorriso | in corso, ognuna sul suo ramo | `render/wt/{flow,pittorico,cinque-anni,sorriso}`, con un `RIPRESA.md` in ciascuna |

## Come si riparte

1. Se `render/.gpu` esiste e non c'è nessun `blender.exe`, è un lock rimasto dal riavvio: toglierlo con `rmdir`.
2. Animatic, le pose già fatte vengono saltate:
   `blender -b --factory-startup -P src/animatic.py -- riprendi=1 4 5b 6 7`
   poi guardare i fogli della 5a e della 6 (`render/animatic/foglio.py A B uscita.jpg`) e montare con `.venv/Scripts/python.exe src/animatic_video.py`, mai eseguito finora.
3. Riprendere i quattro agenti dal loro `RIPRESA.md` (id: flow a1608554b92a8df6c, pittorico ac59e2e5f446b7110, cinque anni af1498d3d9ef10de6, sorriso a41adea79694c25d2). Se non rispondono più, agenti nuovi con quel file come consegna. Meglio due filoni per volta: con sei render in coda la scheda grafica era al limite della memoria.
4. Controllare le consegne a piena risoluzione, unire i rami in `main`, verificare che senza `LEONARDO` e `DENTI` il risultato resti quello di oggi.
5. Generare `bozze/storyboard-v3-leonardo-altalena.pdf` e guardarne tutte le pagine.
6. Revisione alla cieca con un revisore nuovo (somiglia a un personaggio esistente? quanti anni ha? rivoto delle sei correzioni), esiti in `docs/REVISIONI.md`.
7. README, `docs/STORYBOARD.md`, memoria, commit, push, messaggio finale. Nessuna email, nessuna animazione vera, nessun render finale.
