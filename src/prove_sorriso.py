"""Prove del sorriso: denti da latte ed espressioni di gioia, in studio e nelle scene 6B e 7C.

B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; export DENTI=latte GPU_LOCK=<cartella principale>/render/.gpu
"$B" -b --factory-startup -P src/prove_sorriso.py -- scena 7C felice risata [w=1600 spp=96 zoom=z,x,y dove=... suff=_x]
"$B" ... -- studio [viste=fronte,tre,bocca] gioia felice concentrazione-scoperta-0.5 [w=1000 spp=128 calvo=1]
.venv/Scripts/python.exe src/prove_sorriso.py denti espressioni transizione scene      compone i fogli in bozze/prove/sorriso/

Un'espressione si scrive `nome` oppure `da-nome-k` per un passaggio. I render usano il lock della GPU solo mentre girano.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lookdev_corpo import ROOT

PROVE = "render/sorriso"
CONSEGNE = f"{ROOT}/bozze/prove/sorriso"
SCENE = {"6B": "6B", "7C": "scena-7-volo"}
# azimut, elevazione, punto mirato (metri), altezza inquadrata
VISTE = {"fronte": (0, 2, (0, 0, .925), .54), "tre": (34, 2, (0, 0, .925), .54), "bocca": (12, 0, (0, -.09, .838), .155), "bocca0": (0, 0, (0, -.09, .838), .155),
         "occhi": (0, 2, (0, -.06, .915), .19)}


def leggi(e):
    """«felice» -> ("felice",); «concentrazione-scoperta-0.5» -> ("scoperta", 0.5, "concentrazione")."""
    p = e.split("-")
    return (p[1], float(p[2]), p[0]) if len(p) == 3 else (e,)


def testa_di(e, scena=None):
    """Di quanto la testa accompagna l'espressione: (osso, asse, gradi)."""
    import espressioni
    nome, k, da = (*leggi(e), *(1.0, "neutro")[len(leggi(e)) - 1:])
    T = getattr(espressioni, "TESTA", {})
    A, B = T.get(da, (0, 0)), T.get(nome, (0, 0))
    # nella 7 la camera guarda dal basso: con il mento piu' alto il viso si perderebbe
    q = .35 if scena == "7C" else 1.0
    x, y = (q * (a * (1 - k) + b * k) for a, b in zip(A, B))
    return [("collo", "X", x / 2), ("testa", "X", x / 2), ("testa", "Y", y)]          # tutto sulla testa, si vedrebbe l'attacco del collo


def scena(nome, esp, opz):
    import bpy
    import bl
    import bozze
    import espressioni
    import lookdev_vestiti
    import pelle
    import storyboard
    dove, suff = opz.pop("dove", PROVE), opz.pop("suff", "")
    storyboard.prepara()
    s = bozze.SCENE[SCENE[nome]]
    sc, cam, ob, te, alt, s, c = bozze.monta(SCENE[nome], {"w": 1600, "spp": 96, **opz})
    if "ricci" in s:
        storyboard.vento_nei_ricci(*s["ricci"])
    luce = c["luce"] if c else s["luce"]
    for e in esp:
        # «oggi» = la scena com'e' nel film, senza toccare niente: serve per il confronto
        if e != "oggi":
            bozze.posa(ob, alt, dict(s, gira=[*s["gira"], *testa_di(e, nome)]), c, s["fase"])
            espressioni.espressione(te, *leggi(e))
            bpy.context.view_layer.update()
            lookdev_vestiti.riflesso(te, cam)
            pelle.riempi_viso(te, cam, luce)
        bpy.context.view_layer.update()
        storyboard.in_esclusiva(lambda: bl.render(sc, f"{nome}-{e}{suff}", dove))


def studio(esp, opz):
    import lookdev_vestiti
    calvo = "calvo" in opz
    sc, ob, te, alt, inquadra = lookdev_vestiti.in_studio(int(opz.get("spp", 128)), 1.0, peluria=not calvo, capelli=not calvo)
    gira_studio(sc, ob, te, inquadra, esp, opz)


def gira_studio(sc, ob, te, inquadra, esp, opz):
    import bpy
    import bl
    import espressioni
    import lookdev_camere
    import lookdev_vestiti
    import storyboard
    w = int(opz.get("w", 1000))
    if "controlla" in opz:
        espressioni.controlla(te, (0.5, 1.0))
    for e in esp:
        for v in opz.get("viste", "fronte,tre").split(","):
            espressioni.espressione(te, *leggi(e))
            cam = inquadra("riposo", {}, *VISTE[v], w, w)
            for g in testa_di(e):
                lookdev_camere.gira(ob, *g)
            lookdev_vestiti.riflesso(te, cam)
            bpy.context.view_layer.update()
            storyboard.in_esclusiva(lambda: bl.render(sc, f"{v}_{e}{opz.get('suff', '')}", opz.get("dove", PROVE)))


# --- fogli, fuori da Blender: qui c'e' PIL ------------------------------------------------------------
def foglio(nome, righe, colonne, lato, sopra=()):
    """righe = [[file, ...], ...]; `colonne` = etichette sotto l'ultima riga, `sopra` = una per riga, scritta nell'angolo."""
    from PIL import Image, ImageDraw, ImageFont
    carattere = ImageFont.truetype("segoeui.ttf", 40)
    im = Image.new("RGB", (lato * len(colonne), lato * len(righe) + 80), "#f3efe9")
    d = ImageDraw.Draw(im)
    for r, riga in enumerate(righe):
        for c, n in enumerate(riga):
            im.paste(Image.open(f"{ROOT}/{PROVE}/{n}.png").convert("RGB").resize((lato, lato), Image.LANCZOS), (c * lato, r * lato))
        if sopra:
            d.text((24, r * lato + 14), sopra[r], "#3a2c24", carattere)
    for c, testo in enumerate(colonne):
        d.text((c * lato + lato // 2, lato * len(righe) + 38), testo, "#3a2c24", carattere, "mm")
    im.save(f"{CONSEGNE}/{nome}.jpg", quality=92)


PASSI = ("neutro-concentrazione-1", "concentrazione-scoperta-0.35", "concentrazione-scoperta-0.7", "scoperta", "scoperta-risata-0.5", "risata")
FOGLI = {
    "denti": ([["bocca0_gioia_prima", "bocca0_gioia"], ["bocca_gioia_prima", "bocca_gioia"]], ("prima", "denti da latte"), 900),
    "espressioni": ([["fronte_gioia_prima", *(f"fronte_{e}" for e in ("gioia", "scoperta", "felice", "risata"))],
                     ["tre_gioia_prima", *(f"tre_{e}" for e in ("gioia", "scoperta", "felice", "risata"))]],
                    ("gioia di oggi", "gioia, denti nuovi", "scoperta", "felice", "risata"), 800),
    "transizione": ([[f"fronte_{p}" for p in PASSI]], ("concentrazione", "35%", "70%", "scoperta", "a metà", "risata"), 640),
}


def scene():
    from PIL import Image
    for n in ("6B-scoperta", "6B-felice", "7C-felice", "7C-risata"):
        Image.open(f"{ROOT}/{PROVE}/{n}.png").convert("RGB").save(f"{CONSEGNE}/{n}.jpg", quality=92)


if __name__ == "__main__":
    if "--" not in sys.argv:
        os.makedirs(CONSEGNE, exist_ok=True)
        for n in sys.argv[1:]:
            scene() if n == "scene" else foglio(n, *FOGLI[n])
        sys.exit()
    arg = sys.argv[sys.argv.index("--") + 1:]
    opz = dict(a.split("=", 1) for a in arg if "=" in a)
    nomi = [a for a in arg if "=" not in a]
    if nomi[0] == "scena":
        scena(nomi[1], nomi[2:], opz)
    else:
        studio(nomi[1:], opz)
