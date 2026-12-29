"""I «prima» dello storyboard: le inquadrature com'erano nella versione approvata il 28/12, con lo stesso Leonardo di oggi.

blender -b --factory-startup -P src/differenze.py -- [w=960 spp=32 dove=render/differenze/prova] [P2 P3 P5 P6 P7]
Il confronto con le tavole nuove lo impagina storyboard_pdf.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bozze
import parco
import storyboard as sb

S3 = {k: v for k, v in bozze.SCENE["scena-3-tentativi"].items() if k != "stretta"}
PRIMA = {
    # la 2 era un'inquadratura sola a 50 mm, poi lo stacco sul seduto
    "P2": dict(sb.TAVOLE["2A"], libera=("giorno", (-1.0, -3.55, .95), (.03, -.10, .90), 50, 2.0, 3.5, dict(sgombra=True))),
    "P3": S3,
    "P5": dict(sb.TAVOLE["5D"], camera="venti"),
    "P6": dict(sb.TAVOLE["6A"], viso=bozze.SCENE["scena-6-sorriso"]["viso"], solidale=True),
    # campo largo a 35 mm, all'altezza del bambino, con albero e scivolo al loro posto
    "P7": dict(vista="largo_oro", fase=2.0, modo=dict(asimmetria=.4), perno=(-40, 0), gira=[("testa", "X", 14)], esp=("gioia",)),
}

if __name__ == "__main__":
    arg = sys.argv[sys.argv.index("--") + 1:]
    if not any(a.startswith("dove=") for a in arg):
        arg.append("dove=render/differenze")
    nomi = [a for a in arg if "=" not in a] or list(PRIMA)
    sb.TAVOLE = PRIMA
    prepara = sb.prepara

    def con_venti():
        prepara()
        parco.CAMERE["venti"] = dict(parco.CAMERE["scena_5b"], ampiezza=20)
    sb.prepara = con_venti
    sb.main([a for a in arg if "=" in a] + nomi)
