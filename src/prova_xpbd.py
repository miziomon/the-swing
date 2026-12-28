"""Fase 0: Hair Dynamics (XPBD, sperimentale) su 300 ciocche guida, testa in oscillazione. Misura tempo, stabilità e rientro."""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

from bl import *

sc = reset()
p = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles/assets/nodes/geometry_nodes_dynamics_assets.blend")
with bpy.data.libraries.load(p) as (a, b):
    b.node_groups = ["Hair Dynamics"]
ng = bpy.data.node_groups["Hair Dynamics"]
for i in ng.interface.items_tree:
    if i.item_type == "SOCKET" and i.in_out == "INPUT":
        print("IN", i.identifier, "|", i.name, "|", i.socket_type.replace("NodeSocket", ""), "|", getattr(i, "default_value", ""))

# il valore predefinito "Animation" non simula: va scelto prima di creare il modificatore
next(i for i in ng.interface.items_tree if i.identifier == "Socket_44").default_value = "Physics (Experimental)"

rng = np.random.default_rng(5)
C, K = 300, 24
d = rng.normal(size=(C, 3)); d[:, 2] = np.abs(d[:, 2]) + 0.1; d /= np.linalg.norm(d, axis=1, keepdims=True)
t = np.linspace(0, 1, K)
u = np.cross(d, [0.3, 0.1, 1.0]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(d, u)
a = rng.random(C)[:, None] * 6.28 + t * 2 * math.pi * 2.6
r = 0.011 * np.minimum(t * 4, 1)
P = d[:, None] * (0.14 + t * 0.075)[None, :, None] + (np.cos(a) * r)[..., None] * u[:, None] + (np.sin(a) * r)[..., None] * v[:, None]
def dai(nome, val):
    next(i for i in ng.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT" and i.name == nome).default_value = val


for bend, radice, smorz in ((0.5, 0.2, 3), (0.05, 0.05, 6), (0.005, 0.005, 6), (0.0, 0.0, 10)):
    dai("Bendiness", bend); dai("Root Bendiness", radice); dai("Linear", smorz); dai("Angular", smorz)
    print("--- bendiness", bend, "smorzamento", smorz)
    ob = capelli("Ricci", P, 0.0003)
    m = ob.modifiers.new("Dyn", "NODES"); m.node_group = ng
    # oscillazione come sull'altalena: 25 gradi, corda 2 m, periodo 68 fotogrammi
    N = 100
    for f in range(1, N + 1):
        th = math.radians(25) * math.sin(2 * math.pi * (f - 1) / 68) * min(1, (f - 1) / 34)
        ob.location = (0, 2 * math.sin(th), 2 - 2 * math.cos(th)); ob.rotation_euler = (th, 0, 0)
        ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
    sc.frame_end = N
    t0 = time.time(); mx = []
    for f in range(1, N + 1):
        sc.frame_set(f)
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        q = np.empty(len(e.points) * 3, np.float32); e.attributes["position"].data.foreach_get("vector", q)
        D = np.linalg.norm(q.reshape(P.shape) - P, axis=-1); mx.append((np.nanmax(D[:, 0]), np.nanmax(D), np.isnan(q).sum(), D[:, -1].mean()))
    mx = np.array(mx)
    print(f"XPBD {(time.time() - t0) / N * 1000:.0f} ms/fotogramma, NaN {int(mx[:, 2].sum())}")
    print("radice max mm", (mx[:, 0].max() * 1000).round(2), "| punta media mm per fotogramma", (mx[::10, 3] * 1000).round(1).tolist(), "| max mm", (mx[:, 1].max() * 1000).round(1))
    bpy.data.objects.remove(ob)
