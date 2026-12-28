"""Fase 0: pelle, ricci e prato insieme, per misurare tempo e VRAM. blender -b --factory-startup -P src/prova_tecnica.py"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

from bl import *

rng = np.random.default_rng(5)
sc = reset()
imposta_render(sc, 64)
mondo(sc, "#9cc7e6", 0.6)
luce(sc, "SUN", (-4, -3, 5), (0, 0, 0), 4.0, "#fff1d0", math.radians(1.5))

pelle = principled("Pelle", "#e8b697", Roughness=0.5, Subsurface_Weight=1.0, Subsurface_Scale=0.02)
pelle.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.14, location=(0, 0, 0.55))
bpy.context.object.data.materials.append(pelle)
bpy.ops.object.shade_smooth()

# ricci: 900 ciocche a elica da 14 capelli
C, S, K = 900, 14, 28
d = rng.normal(size=(C, 3)); d[:, 2] = np.abs(d[:, 2]) * 1.2 + 0.1; d /= np.linalg.norm(d, axis=1, keepdims=True)
rad = np.array([0, 0, 0.55]) + d * 0.14
t = np.linspace(0, 1, K)
u = np.cross(d, [0.3, 0.1, 1.0]); u /= np.linalg.norm(u, axis=1, keepdims=True)
v = np.cross(d, u)
fase = rng.random(C) * 6.28
ang = fase[:, None] + t * 2 * math.pi * 2.6
r = 0.011 * np.minimum(t * 4, 1)
asse = rad[:, None] + d[:, None] * (t * 0.075)[None, :, None] - np.array([0, 0, 1]) * (t ** 2 * 0.02)[None, :, None]
g = asse + (np.cos(ang) * r)[..., None] * u[:, None] + (np.sin(ang) * r)[..., None] * v[:, None]
P = (g[:, None] + rng.normal(size=(C, S, 1, 3)) * 0.0022 * (0.4 + t[None, None, :, None])).reshape(-1, K, 3)
hm = bpy.data.materials.new("Ricci"); hm.use_nodes = True
nt = hm.node_tree; nt.nodes.clear()
hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.parametrization = "MELANIN"
hb.inputs["Melanin"].default_value = 0.85; hb.inputs["Roughness"].default_value = 0.35
nt.links.new(hb.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
capelli("Ricci", P, np.linspace(0.00035, 0.00015, K)[None], hm)

# prato: 220 mila fili veri come curve, nel peggiore dei casi (senza istanze)
N, k = 220000, 5
base = np.c_[rng.uniform(-3, 3, N), rng.uniform(-1.6, 6, N), np.zeros(N)]
h = rng.uniform(0.06, 0.16, N)[:, None]
az = rng.random(N) * 6.28
lean = np.c_[np.cos(az), np.sin(az), np.zeros(N)] * rng.uniform(0.1, 0.6, N)[:, None]
s = np.linspace(0, 1, k)
G = base[:, None] + (h * s)[..., None] * np.array([0, 0, 1]) + lean[:, None] * (h * s ** 2)[..., None]
capelli("Prato", G, np.linspace(0.0022, 0.0004, k)[None], principled("Erba", "#6f9c3f", Roughness=0.5))
mesh("Terra", [(-9, -4, 0), (9, -4, 0), (9, 20, 0), (-9, 20, 0)], [(0, 1, 2, 3)], principled("Terra", "#4d5a2a", Roughness=1.0))

camera(sc, (0.25, -1.5, 0.62), (0, 0, 0.52), 60, 4.0)
render(sc, "prova_tecnica")
