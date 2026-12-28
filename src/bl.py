"""Base comune per gli script Blender: dispositivo, render, oggetti da numpy, materiali."""
import os
import time

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1920, 804, 24


def reset():
    """Scena vuota con OptiX attivo. Se OptiX manca si ferma: il ripiego su CPU falserebbe le misure."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    if not any(d.use for d in p.devices):
        raise RuntimeError("Nessun dispositivo OptiX")
    return bpy.context.scene


def imposta_render(sc, spp=64, w=W, h=H, blur=True):
    r, c = sc.render, sc.cycles
    r.engine = "CYCLES"
    c.device = "GPU"
    c.samples = spp
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_use_gpu = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 8, 3, 3
    c.transmission_bounces, c.transparent_max_bounces = 6, 16
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6.0
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps = FPS
    r.use_motion_blur = blur
    r.motion_blur_shutter = 0.5
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"


def render(sc, nome, cartella="render"):
    """Renderizza un fotogramma in <cartella>/<nome>.png e stampa il tempo."""
    sc.render.filepath = os.path.join(ROOT, cartella, nome + ".png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDER {nome} {time.time() - t:.1f}s", flush=True)


def mesh(nome, V, F, mat=None, liscia=True):
    me = bpy.data.meshes.new(nome)
    me.from_pydata(np.asarray(V, float).tolist(), [], [list(map(int, f)) for f in F])
    me.validate()
    if liscia:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        me.materials.append(mat)
    return ob


def capelli(nome, P, raggio, mat=None):
    """P (n, k, 3) -> curve capelli; raggio (n, k) o scalare."""
    n, k, _ = P.shape
    hc = bpy.data.hair_curves.new(nome)
    hc.add_curves([k] * n)
    hc.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
    r = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    r.data.foreach_set("value", np.broadcast_to(np.asarray(raggio, np.float32), (n, k)).astype(np.float32).ravel())
    ob = bpy.data.objects.new(nome, hc)
    bpy.context.scene.collection.objects.link(ob)
    if mat:
        hc.materials.append(mat)
    return ob


def rgb(h):
    """Esadecimale sRGB -> RGBA lineare."""
    v = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v) + (1.0,)


def principled(nome, colore, **ingressi):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgb(colore)
    for k, v in ingressi.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m


def camera(sc, pos, mira, focale=50, fstop=None, fuoco=None):
    from mathutils import Vector
    cd = bpy.data.cameras.new("Cam")
    ob = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(ob)
    ob.location = pos
    d = Vector(mira) - Vector(pos)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cd.lens = focale
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = fuoco or d.length
    sc.camera = ob
    return ob


def luce(sc, tipo, pos, mira, energia, colore="#ffffff", misura=1.0):
    from mathutils import Vector
    ld = bpy.data.lights.new("Luce", tipo)
    ld.energy = energia
    ld.color = rgb(colore)[:3]
    if tipo == "AREA":
        ld.size = misura
    elif tipo == "SUN":
        ld.angle = misura
    ob = bpy.data.objects.new("Luce", ld)
    sc.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return ob


def mondo(sc, colore, forza=1.0):
    w = bpy.data.worlds.new("Mondo")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = rgb(colore)
    bg.inputs[1].default_value = forza
