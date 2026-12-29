"""Bozze e consegne del parco. bash src/gpu.sh src/lookdev_parco.py VISTA [opzioni]

VISTA: largo_giorno, largo_oro, laterale_giorno, laterale_ritmo, dettaglio_altalena
Opzioni: --scala 50 (percentuale), --spp 32, --solo-altalena, --argilla, --nome file, --oscilla gradi,
         --vento forza, --fotogramma n, --camera=x,y,z,mx,my,mz,focale,
         --sagoma (manichino in cinque pose, vedi sagoma.py)
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

import altalena
import bl
import natura
import sagoma

# vista: (luce, posizione, mira, focale, diaframma, distanza di fuoco, licenze del parco)
# Laterale della scena 3: 4 gradi fuori asse alle spalle del bambino, le due corde non si sovrappongono e testa e busto restano dentro
# i montanti fino a 22 gradi (dal lato opposto servirebbe un cavalletto piu' aperto). Diaframma irreale: sfoca lo steccato.
# Scena 5b: da 38 gradi, dal lato del viso, a -22 tutto il corpo sta nel vuoto fra i montanti, ma a meta' corsa quello vicino copre
# il viso; di profilo il viso e' sempre libero, ma a -22 la gamba incrocia il montante lontano. Nessuna posizione laterale evita entrambi.
LATERALE = dict(sgombra=True, nebbia=800.0, quinte=-4.0)
VISTE = {
    "largo_giorno": ("giorno", (-3.0, -7.15, 1.08), (0.72, 0.0, 1.34), 35, 1.4, 7.4, {}),
    "largo_oro": ("oro", (-3.0, -7.15, 1.08), (0.72, 0.0, 1.34), 35, 1.4, 7.4, {}),
    "laterale_giorno": ("ombra", (-5.886, 0.41, 0.95), (0.0, 0.0, 0.62), 50, 0.8, 5.9, LATERALE),
    "laterale_ritmo": ("ritmo", (-9.36, 0.82, 0.70), (0.0, 0.0, 1.14), 50, 0.8, 9.4, dict(LATERALE, quinte=-5.0)),
    "dettaglio_altalena": ("giorno", (-0.59, -1.81, 1.14), (0.0, 0.0, 0.645), 42, 2.8, 1.83, {}),
}


def argomenti():
    p = argparse.ArgumentParser()
    p.add_argument("vista", choices=VISTE)
    p.add_argument("--scala", type=int, default=50)
    p.add_argument("--spp", type=int, default=32)
    p.add_argument("--solo-altalena", action="store_true")
    p.add_argument("--argilla", action="store_true")
    p.add_argument("--nome")
    p.add_argument("--oscilla", type=float, default=0.0)
    p.add_argument("--vento", type=float, default=0.0)
    p.add_argument("--fotogramma", type=int, default=1)
    p.add_argument("--sagoma", action="store_true")
    p.add_argument("--camera", help="x,y,z,mx,my,mz,focale per provare un punto di vista")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def ritocco(sc, oggetti, verso, forza, colore, gradi, ombre=False):
    """Luce da una direzione che tocca solo gli oggetti dati."""
    ob = bl.luce(sc, "SUN", verso, (0, 0, 0), forza, colore, math.radians(gradi))
    ob.data.use_shadow = ombre
    ob.light_linking.receiver_collection = solo = bpy.data.collections.new("Ritocco")
    for o in oggetti:
        solo.objects.link(o)


def stacca(ob, materiale):
    """Separa in un oggetto suo le facce con quel materiale, per illuminarle a parte."""
    prima = set(bpy.data.objects)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    ob.active_material_index = ob.data.materials.find(materiale)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.material_slot_select()
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    return (set(bpy.data.objects) - prima).pop()


def ritocco_oro(sc, alt):
    """Filo di luce radente sul fianco dell'altalena, e corallo che nel controluce virerebbe al rosso."""
    # il corallo lo prende senza la componente X, che sbianca le facce di piastra e staffe
    corallo = [alt["trave"], stacca(alt["dx"], "Corallo")]
    ritocco(sc, [alt["sx"], alt["dx"], *alt["mobili"]], (-0.22, 0.93, 0.30), 11.0, "#ffcc7c", 2, True)
    ritocco(sc, corallo, (0.0, 0.93, 0.30), 11.0, "#ffcc7c", 2, True)
    ritocco(sc, corallo, (-3.0, -7.15, 2.0), 1.05, "#ffeae0", 40)


def main():
    a = argomenti()
    luce, pos, mira, focale, fstop, fuoco, licenze = VISTE[a.vista]
    if a.camera:
        v = [float(x) for x in a.camera.split(",")]
        pos, mira, focale = v[:3], v[3:6], v[6]
        fuoco = math.dist(pos, mira)
    sc = bl.reset()
    bl.imposta_render(sc, a.spp, blur=False)
    sc.render.resolution_percentage = a.scala
    sc.frame_set(a.fotogramma)
    if a.solo_altalena:
        bl.mondo(sc, "#dcebf2", 0.7)
        bl.luce(sc, "SUN", (4, -2.5, 5), (0, 0, 0), 4.0, "#fff1d0", math.radians(1.5))
        bl.mesh("Piano", [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [(0, 1, 2, 3)], bl.principled("Piano", "#9a9484"))
    else:
        import parco
        parco.costruisci(luce, camera=(pos, mira, focale), **licenze)
    alt = altalena.costruisci()
    altalena.verifica(alt)
    alt["perno"].rotation_euler.x = math.radians(a.oscilla)
    natura.vento(a.vento)
    if a.vista == "laterale_giorno":
        # in ombra il cavalletto vicino prende il rimbalzo verde del prato e sembrerebbe un altro legno
        ritocco(sc, [alt["sx"]], (-10, 0.7, 1.7), 0.17, "#ff8a4a", 60)
    if luce == "oro":
        ritocco_oro(sc, alt)
    if a.argilla:
        bpy.context.view_layer.material_override = bl.principled("Argilla", "#b8b2a8", Roughness=0.8)
    bl.camera(sc, pos, mira, focale, fstop, fuoco).data.clip_end = 5000     # colline e nuvole stanno oltre i 100 m
    if a.sagoma:
        for g in sagoma.POSE_ORO if a.vista == "largo_oro" else sagoma.POSE:
            ob = sagoma.costruisci(alt["perno"], g)
            alt["perno"].rotation_euler.x = math.radians(g)
            t, b = sagoma.distanze(g, pos, mira)
            print(f"SAGOMA {a.vista} {g:+d}: liberi dai montanti testa {t:+.2f} m, busto {b:+.2f} m", flush=True)
            bl.render(sc, f"{a.vista}_{g:+d}", sagoma.CARTELLA)
            bpy.data.objects.remove(ob)
        return
    bl.render(sc, a.nome or a.vista, "render/parco")


if __name__ == "__main__":
    main()
