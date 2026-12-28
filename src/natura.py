"""Mattoni procedurali del parco: rumore numpy, geometria di base, nodi, legno, foschia, semina con vento."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from bl import rgb

TAU = 2 * math.pi


# --- rumore -----------------------------------------------------------------

def _hash(ix, iy, iz, seme):
    with np.errstate(over="ignore"):              # il giro oltre i 64 bit fa parte del miscuglio
        return _mescola(ix, iy, iz, seme)


def _mescola(ix, iy, iz, seme):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263
         + iz.astype(np.int64) * 1440662683 + seme * 974634777) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 15)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF).astype(np.float32) / 0xFFFFFF


def rumore(x, y, z=0.0, seme=0):
    """Rumore a valori 3D in [-1, 1], con interpolazione quintica."""
    x, y, z = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32), np.asarray(z, np.float32))
    ix, iy, iz = np.floor(x), np.floor(y), np.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux, uy, uz = (f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy, fz))
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + (ux if a else 1 - ux) * (uy if b else 1 - uy) * (uz if c else 1 - uz) \
                    * _hash(ix + a, iy + b, iz + c, seme)
    return r * 2 - 1


def fbm(x, y, z=0.0, ottave=4, guadagno=0.5, seme=0):
    r, amp, tot, f = 0, 1.0, 0.0, 1.0
    for o in range(ottave):
        r = r + amp * rumore(np.asarray(x) * f, np.asarray(y) * f, np.asarray(z) * f, seme + o * 17)
        tot += amp
        amp *= guadagno
        f *= 2.03
    return r / tot


def sfuma(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- mesh da numpy ----------------------------------------------------------

class Maglia:
    """Accumula pezzi (vertici, facce, attributi per vertice) e li trasforma in un solo oggetto."""

    def __init__(self):
        self.V, self.F, self.A, self.M, self.n = [], [], [], [], 0

    def aggiungi(self, V, facce, mat=0, **attr):
        """facce: array (m, k) o lista di array con k diversi."""
        V = np.asarray(V, np.float32).reshape(-1, 3)
        for f in (facce if isinstance(facce, list) else [facce]):
            f = np.asarray(f, np.int64)
            if len(f):
                self.F.append(f + self.n)
                self.M.append(np.full(len(f), mat, np.int32))
        self.V.append(V)
        self.A.append(attr)
        self.n += len(V)
        return self

    def oggetto(self, nome, materiali=(), liscia=True, collega=True, angolo=None):
        V = np.concatenate(self.V)
        me = bpy.data.meshes.new(nome)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.ravel())
        me.loops.add(sum(f.size for f in self.F))
        me.loops.foreach_set("vertex_index", np.concatenate([f.ravel() for f in self.F]).astype(np.int32))
        tot = np.concatenate([np.full(len(f), f.shape[1]) for f in self.F])
        me.polygons.add(len(tot))
        me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(tot)[:-1]].astype(np.int32))
        me.polygons.foreach_set("material_index", np.concatenate(self.M))
        me.polygons.foreach_set("use_smooth", np.full(len(tot), liscia))
        for k in sorted({k for a in self.A for k in a}):
            pezzi, dim = [], 1
            for a, v in zip(self.A, self.V):
                d = np.asarray(a.get(k, 0.0), np.float32)
                dim = max(dim, d.shape[-1] if d.ndim == 2 else 1)
                pezzi.append((d, len(v)))
            dati = [np.broadcast_to(d if d.ndim == 2 or dim == 1 else d.reshape(-1, 1), (n, 3) if dim == 3 else (n,))
                    for d, n in pezzi]
            at = me.attributes.new(k, "FLOAT_VECTOR" if dim == 3 else "FLOAT", "POINT")
            at.data.foreach_set("vector" if dim == 3 else "value", np.concatenate(dati).astype(np.float32).ravel())
        me.update(calc_edges=True)
        for m in materiali:
            me.materials.append(m)
        if angolo:
            me.set_sharp_from_angle(angle=math.radians(angolo))
        ob = bpy.data.objects.new(nome, me)
        if collega:
            bpy.context.scene.collection.objects.link(ob)
        return ob


def terne(P):
    """Tangenti e due normali a trasporto parallelo lungo la polilinea P (n, 3)."""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    a = np.array([0, 1.0, 0]) if abs(T[0][1]) < 0.8 else np.array([1.0, 0, 0])
    N = np.empty_like(P)
    n = a - T[0] * (a @ T[0])
    for i, t in enumerate(T):
        n = n - t * (n @ t)
        n /= math.sqrt(n @ n) + 1e-12
        N[i] = n
    return T, N, np.cross(T, N)


def tubo(P, r, lati=10, chiuso=False, tappi=True, sezione=None):
    """Tubo lungo P. r scalare o (n,). sezione (lati, 2) facoltativa. Ritorna V, facce, u (metri lungo l'asse), v (0-1 attorno)."""
    P = np.asarray(P, float)
    n = len(P)
    _, N, B = terne(P)
    if chiuso:  # riporta la torsione accumulata sull'intero anello, altrimenti la giunta si vede
        t0 = P[1] - P[-1]
        t0 /= np.linalg.norm(t0)
        N[0] -= t0 * (N[0] @ t0)
        N[0] /= np.linalg.norm(N[0])
        d = math.atan2(N[0] @ B[-1], N[0] @ N[-1])
        a = d * np.arange(n) / n
        N, B = N * np.cos(a)[:, None] + B * np.sin(a)[:, None], B * np.cos(a)[:, None] - N * np.sin(a)[:, None]
    if sezione is None:
        th = np.arange(lati) / lati * TAU
        sezione = np.c_[np.cos(th), np.sin(th)]
    lati = len(sezione)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    V = P[:, None] + r[:, None, None] * (sezione[None, :, :1] * N[:, None] + sezione[None, :, 1:] * B[:, None])
    i = np.arange(n if chiuso else n - 1)[:, None]
    j = np.arange(lati)[None]
    i2, j2 = (i + 1) % n, (j + 1) % lati
    F = [np.stack([i * lati + j, i * lati + j2, i2 * lati + j2, i2 * lati + j], -1).reshape(-1, 4)]
    if tappi and not chiuso:
        F.append(np.arange(lati)[::-1][None])
        F.append(((n - 1) * lati + np.arange(lati))[None])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return V.reshape(-1, 3), F, np.repeat(s, lati), np.tile(np.arange(lati) / lati, n)


def scatola(dim, smusso=0.004, segmenti=2, tagli=()):
    """Parallelepipedo centrato con spigoli arrotondati. tagli: piani (punto, normale) che tolgono il lato positivo."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*dim, 1.0)))
    for co, no in tagli:
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=co, plane_no=no, clear_outer=True)
        bmesh.ops.edgeloop_fill(bm, edges=[e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    if smusso:
        spigoli = [e for e in bm.edges if e.calc_face_angle(0) > 0.2]
        bmesh.ops.bevel(bm, geom=spigoli, offset=smusso, segments=segmenti, profile=0.5, affect="EDGES")
    return _da_bmesh(bm)


def cilindro(r, h, lati=32, smusso=0.0015):
    """Cilindro centrato, asse Z, con i bordi smussati."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=lati, radius1=r, radius2=r, depth=h)
    if smusso:
        sp = [e for e in bm.edges if e.calc_face_angle(0) > 1.2]
        bmesh.ops.bevel(bm, geom=sp, offset=smusso, segments=2, profile=0.5, affect="EDGES")
    return _da_bmesh(bm)


def _da_bmesh(bm):
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts])
    per_lati = {}
    for f in bm.faces:
        per_lati.setdefault(len(f.verts), []).append([v.index for v in f.verts])
    bm.free()
    return V, [np.array(f) for f in per_lati.values()]


def ruota(V, asse, gradi):
    return np.asarray(V) @ np.array(Matrix.Rotation(math.radians(gradi), 3, asse)).T


def allinea(V, da, a):
    """Porta l'asse Z locale (centrato) sul segmento da-a. Ritorna i vertici in coordinate mondo."""
    da, a = Vector(da), Vector(a)
    q = (a - da).to_track_quat("Z", "Y").to_matrix()
    return np.asarray(V) @ np.array(q).T + np.array((da + a) / 2)


def curva(punti, n=40, chiusa=False):
    """Catmull-Rom campionata uniformemente per i punti dati."""
    p = np.asarray(punti, float)
    q = np.vstack([p[-1:], p, p[:2]]) if chiusa else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    m = len(q) - 3
    t = np.linspace(0, m, n * 8, endpoint=not chiusa)
    i = np.minimum(t.astype(int), m - 1)
    f = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    C = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n, endpoint=not chiusa)
    return np.stack([np.interp(u, s, C[:, k]) for k in range(3)], 1)


# --- nodi -------------------------------------------------------------------

class Nodi:
    """Scorciatoie per scrivere alberi di nodi come espressioni."""

    def __init__(self, nt):
        self.nt = nt

    def metti(self, presa, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, presa)
        elif isinstance(v, str) and v.startswith("#"):
            presa.default_value = rgb(v)
        elif v is not None:
            presa.default_value = v

    def nodo(self, tipo, *ingressi, **prop):
        """ingressi: valori in ordine di presa; prop: proprieta' del nodo."""
        n = self.nt.nodes.new(tipo)
        for k, v in prop.items():
            setattr(n, k, v)
        for s, v in zip(n.inputs, ingressi):
            self.metti(s, v)
        return n

    def m(self, op, a, b=None, c=None):
        return self.nodo("ShaderNodeMath", a, b, c, operation=op).outputs[0]

    def v(self, op, a, b=None, scala=None):
        n = self.nodo("ShaderNodeVectorMath", a, b, operation=op)
        if scala is not None:
            self.metti(n.inputs["Scale"], scala)
        return n.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"]

    def xyz(self, v):
        return self.nodo("ShaderNodeSeparateXYZ", v).outputs

    def vet(self, x, y, z):
        return self.nodo("ShaderNodeCombineXYZ", x, y, z).outputs[0]

    def rum(self, v, scala=1.0, dettaglio=2.0, rug=0.5, dist=0.0):
        n = self.nodo("ShaderNodeTexNoise", v)
        for k, x in dict(Scale=scala, Detail=dettaglio, Roughness=rug, Distortion=dist).items():
            self.metti(n.inputs[k], x)
        return n.outputs[0]

    def mix(self, f, a, b, modo="MIX"):
        n = self.nodo("ShaderNodeMix", data_type="RGBA", blend_type=modo)
        for i, x in ((0, f), (6, a), (7, b)):
            self.metti(n.inputs[i], x)
        return n.outputs[2]

    def mappa(self, x, a, b, c=0.0, d=1.0, liscio=True):
        return self.nodo("ShaderNodeMapRange", x, a, b, c, d,
                         interpolation_type="SMOOTHSTEP" if liscio else "LINEAR").outputs[0]

    def rampa(self, f, *tappe):
        n = self.nodo("ShaderNodeValToRGB", f)
        e = n.color_ramp.elements
        while len(e) < len(tappe):
            e.new(0.5)
        for x, (p, c) in zip(e, tappe):
            x.position, x.color = p, rgb(c)
        return n.outputs[0]

    def attr(self, nome, istanza=False, uscita="Factor"):
        return self.nodo("ShaderNodeAttribute", attribute_name=nome,
                         attribute_type="INSTANCER" if istanza else "GEOMETRY").outputs[uscita]

    def rilievo(self, h, forza=0.3, distanza=0.002, normale=None):
        n = self.nodo("ShaderNodeBump")
        for k, x in dict(Strength=forza, Distance=distanza, Height=h, Normal=normale).items():
            self.metti(n.inputs[k], x)
        return n.outputs[0]


def materiale(nome):
    """Materiale vuoto: ritorna (materiale, Nodi, principled, uscita)."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"  # la foschia emette: senza questo ogni filo d'erba diventa una luce
    nt = m.node_tree
    return m, Nodi(nt), nt.nodes["Principled BSDF"], nt.nodes["Material Output"]


# --- foschia economica ------------------------------------------------------

FOSCHIA = dict(distanza=260.0, fredda="#c3dcec", calda="#fff0d8", verso_sole=(0.7, 0.2, 0.7), stringe=3.0, forza=1.0)


def foschia(N, uscita, inizio=6.0):
    """Mescola lo shader con un'emissione che cresce con la distanza dalla camera: nessun volume, nessun rumore."""
    g = bpy.data.node_groups.get("Foschia")
    if not g:
        g = bpy.data.node_groups.new("Foschia", "ShaderNodeTree")
        g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
        g.interface.new_socket("Inizio", in_out="INPUT", socket_type="NodeSocketFloat")
        g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
        n = Nodi(g)
        gi, go = n.nodo("NodeGroupInput"), n.nodo("NodeGroupOutput")
        d = n.m("MAXIMUM", n.m("SUBTRACT", n.nodo("ShaderNodeCameraData").outputs["View Distance"], gi.outputs[1]), 0.0)
        f = n.m("SUBTRACT", 1.0, n.m("EXPONENT", n.m("DIVIDE", d, -FOSCHIA["distanza"])))
        lp = n.nodo("ShaderNodeLightPath").outputs["Is Camera Ray"]
        # piu' calda e luminosa guardando verso il sole
        vista = n.v("SCALE", n.nodo("ShaderNodeNewGeometry").outputs["Incoming"], scala=-1.0)
        sole = Vector(FOSCHIA["verso_sole"]).normalized()
        k = n.m("POWER", n.m("MAXIMUM", n.v("DOT_PRODUCT", vista, tuple(sole)), 0.0), FOSCHIA["stringe"])
        em = n.nodo("ShaderNodeEmission", n.mix(k, FOSCHIA["fredda"], FOSCHIA["calda"]), FOSCHIA["forza"])
        mx = n.nodo("ShaderNodeMixShader", n.m("MULTIPLY", f, lp), gi.outputs[0], em.outputs[0])
        g.links.new(mx.outputs[0], go.inputs[0])
    x = N.nodo("ShaderNodeGroup", node_tree=g)
    N.nt.links.new(uscita.inputs[0].links[0].from_socket, x.inputs[0])
    x.inputs[1].default_value = inizio
    N.nt.links.new(x.outputs[0], uscita.inputs[0])


# --- legno ------------------------------------------------------------------

def legno(nome, chiaro="#d8a566", scuro="#a9693a", lamella=0.0, ruvido=0.5, usura=None, nebbia=False):
    """Larice: anelli di crescita visti in sezione lungo la fibra.

    Legge l'attributo di vertice "fibra" (x, y nella sezione, z lungo la fibra, gia' sfalsato per ogni asse),
    quindi la venatura resta ferma sul pezzo quando l'altalena oscilla. lamella: spessore in metri lungo y.
    usura: funzione (Nodi) -> maschera 0-1 delle zone lucidate dall'uso.
    """
    m, N, b, out = materiale(nome)
    c = N.attr("fibra", uscita="Vector")
    x, y, z = N.xyz(c)
    tono = N.rum(N.vet(N.m("MULTIPLY", x, 3.0), N.m("MULTIPLY", y, 3.0), N.m("MULTIPLY", z, 0.5)), 2.0, 2.0)
    colla = 0.0
    if lamella:
        q = N.m("DIVIDE", y, lamella)
        i = N.m("FLOOR", q)
        caso = N.nodo("ShaderNodeTexWhiteNoise", N.vet(i, N.m("FLOOR", N.m("MULTIPLY", x, 0.2)), 3.7)).outputs
        cx, cy, cz = N.xyz(caso[1])
        x = N.m("ADD", x, N.m("MULTIPLY", N.m("SUBTRACT", cx, 0.5), 0.35))
        y = N.m("ADD", y, N.m("MULTIPLY", cy, 0.14))
        z = N.m("ADD", z, N.m("MULTIPLY", cz, 9.0))
        colla = N.m("LESS_THAN", N.m("ABSOLUTE", N.m("SUBTRACT", N.m("FRACT", q), 0.5)), 0.4925)
        colla = N.m("SUBTRACT", 1.0, colla)
        tono = N.m("ADD", N.m("MULTIPLY", tono, 0.6), N.m("MULTIPLY", caso[0], 0.45))
    # midollo fuori dal pezzo e fibra appena inclinata: da qui vengono le fiamme allungate
    onda = N.rum(N.vet(N.m("MULTIPLY", x, 5.0), N.m("MULTIPLY", y, 5.0), N.m("MULTIPLY", z, 0.9)), 1.0, 2.0)
    px = N.m("ADD", N.m("ADD", x, 0.085), N.m("MULTIPLY", z, 0.018))
    r = N.v("LENGTH", N.vet(px, N.m("ADD", y, 0.03), 0.0))
    nodi = N.rum(N.vet(N.m("MULTIPLY", x, 16.0), N.m("MULTIPLY", y, 16.0), N.m("MULTIPLY", z, 1.7)), 1.0, 2.0)
    r = N.m("ADD", r, N.m("ADD", N.m("MULTIPLY", onda, 0.030), N.m("MULTIPLY", nodi, 0.022)))
    anello = N.m("FRACT", N.m("MULTIPLY", r, 170.0))
    tardivo = N.m("MULTIPLY", N.mappa(anello, 0.25, 0.86), N.mappa(anello, 1.0, 0.9))
    # annate diverse: alcuni anelli marcati, altri appena accennati
    tardivo = N.m("MULTIPLY", tardivo, N.mappa(N.rum(N.vet(N.m("MULTIPLY", r, 60.0), 0.0, N.m("MULTIPLY", z, 0.6)), 1.0, 2.0), 0.3, 0.68, 0.25, 1.15))
    fibre = N.rum(N.vet(N.m("MULTIPLY", x, 420.0), N.m("MULTIPLY", y, 420.0), N.m("MULTIPLY", z, 9.0)), 1.0, 3.0, 0.6)
    col = N.mix(N.m("MULTIPLY", tardivo, 0.62), chiaro, scuro)
    col = N.mix(N.mappa(tono, 0.25, 0.85, 0.0, 0.42), col, scuro)
    col = N.mix(N.mappa(fibre, 0.52, 0.8, 0.0, 0.35), col, scuro)
    if lamella:
        col = N.mix(N.m("MULTIPLY", colla, 0.45), col, "#6b4022")
    rug = N.m("ADD", ruvido, N.m("MULTIPLY", N.m("SUBTRACT", fibre, 0.5), 0.35))
    if usura:
        u = usura(N)
        col = N.mix(N.m("MULTIPLY", u, 0.5), col, "#efcf9f")       # lucidata e schiarita dallo sfregamento
        rug = N.m("SUBTRACT", rug, N.m("MULTIPLY", u, 0.22))
    N.metti(b.inputs["Base Color"], col)
    N.metti(b.inputs["Roughness"], rug)
    b.inputs["Specular IOR Level"].default_value = 0.35
    h = N.m("ADD", N.m("MULTIPLY", tardivo, 0.5), fibre)
    N.metti(b.inputs["Normal"], N.rilievo(h, 0.35, 0.0006))
    if nebbia:
        foschia(N, out)
    return m


_caso_fibra = np.random.default_rng(77)


def asse_legno(M, V, F, mat=0, lungo=2):
    """Aggiunge a M un pezzo di legno in coordinate locali. lungo: asse della fibra. Ritorna l'attributo fibra."""
    V = np.asarray(V, float)
    altri = [i for i in range(3) if i != lungo]
    return np.c_[V[:, altri], V[:, lungo]] + np.r_[_caso_fibra.uniform(-0.05, 0.05, 2), _caso_fibra.uniform(-20, 20)]


# --- semina di istanze con vento ---------------------------------------------

def _gruppo_semina():
    g = bpy.data.node_groups.get("Semina")
    if g:
        return g
    g = bpy.data.node_groups.new("Semina", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Specie", in_out="INPUT", socket_type="NodeSocketCollection")
    g.interface.new_socket("Cedevolezza", in_out="INPUT", socket_type="NodeSocketFloat")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = Nodi(g)
    gi, go = N.nodo("NodeGroupInput"), N.nodo("NodeGroupOutput")

    def att(nome, tipo):
        n = N.nodo("GeometryNodeInputNamedAttribute", data_type=tipo)
        n.inputs[0].default_value = nome
        return n.outputs[0]

    # unico comando per tutto il parco: nodo "Vento" (0 = aria ferma, 1 = brezza decisa), animabile con fotogrammi chiave
    forza = N.nodo("ShaderNodeValue", name="Vento", label="Vento")
    tempo = N.nodo("GeometryNodeInputSceneTime").outputs["Seconds"]
    pos = N.nodo("GeometryNodeInputPosition").outputs[0]
    # raffiche: rumore largo che scorre lungo +X; fremito: seno con fase propria di ogni istanza
    raffica = N.rum(N.v("ADD", N.v("SCALE", pos, scala=0.22), N.vet(N.m("MULTIPLY", tempo, -0.55), 0.0, N.m("MULTIPLY", tempo, 0.12))), 1.0, 2.0)
    fase = N.m("MULTIPLY", att("tinta", "FLOAT"), 40.0)
    fremito = N.m("SINE", N.m("ADD", N.m("MULTIPLY", tempo, 7.0), fase))
    ang = N.m("ADD", N.m("MULTIPLY", N.m("SUBTRACT", raffica, 0.35), 0.9), N.m("MULTIPLY", fremito, 0.06))
    ang = N.m("MULTIPLY", N.m("MULTIPLY", ang, forza.outputs[0]), gi.outputs["Cedevolezza"])
    piega = N.nodo("FunctionNodeAxisAngleToRotation", (-0.25, 0.97, 0.0), ang).outputs[0]
    rot = N.nodo("FunctionNodeEulerToRotation", att("rot", "FLOAT_VECTOR")).outputs[0]
    rot = N.nodo("FunctionNodeRotateRotation", rot, piega, rotation_space="GLOBAL").outputs[0]
    coll = N.nodo("GeometryNodeCollectionInfo", gi.outputs["Specie"], True, True)
    ist = N.nodo("GeometryNodeInstanceOnPoints", gi.outputs[0], None, coll.outputs[0], True, att("specie", "INT"),
                 rot, att("misura", "FLOAT_VECTOR"))
    g.links.new(ist.outputs[0], go.inputs[0])
    return g


def vento(forza):
    """Imposta il vento di tutto il parco. Per animarlo: keyframe_insert su questo stesso valore."""
    v = _gruppo_semina().nodes["Vento"].outputs[0]
    v.default_value = forza
    return v


def raccolta(nome, oggetti):
    """Collezione non collegata alla scena: contiene solo i modelli da istanziare, in ordine alfabetico."""
    c = bpy.data.collections.new(nome)
    for i, o in enumerate(oggetti):
        o.name = f"{nome}.{i:03d}"
        c.objects.link(o)
    return c


def semina(nome, coll, P, rot, misura, specie, tinta, cede=1.0):
    """Istanzia i modelli di coll nei punti P. Un attributo d'istanza "tinta" (0-1) arriva agli shader."""
    n = len(P)
    me = bpy.data.meshes.new(nome)
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    misura = np.asarray(misura, np.float32)
    misura = np.broadcast_to(misura[:, None], (n, 3)) if misura.ndim == 1 else misura
    for k, tipo, campo, d in (("rot", "FLOAT_VECTOR", "vector", np.asarray(rot, np.float32)),
                              ("misura", "FLOAT_VECTOR", "vector", misura),
                              ("specie", "INT", "value", np.asarray(specie, np.int32)),
                              ("tinta", "FLOAT", "value", np.asarray(tinta, np.float32))):
        me.attributes.new(k, tipo, "POINT").data.foreach_set(campo, np.ascontiguousarray(d).ravel())
    ob = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("Semina", "NODES")
    md.node_group = _gruppo_semina()
    # Blender 5.2: gli ingressi del modificatore stanno in properties.inputs, con il nome interno della presa
    for s in md.node_group.interface.items_tree:
        if s.in_out == "INPUT" and s.name in ("Specie", "Cedevolezza"):
            getattr(md.properties.inputs, s.identifier).value = coll if s.name == "Specie" else cede
    print(f"  semina {nome}: {n} istanze", flush=True)
    return ob


def verso(D, giro):
    """Angoli di Eulero XYZ che portano l'asse Z locale sulla direzione D (n, 3), con rotazione propria giro."""
    D = np.asarray(D, float)
    D = D / np.linalg.norm(D, axis=1, keepdims=True)
    # R = Rz(az) Ry(inc) Rz(giro), poi convertita in eulero XYZ (R = Rz Ry Rx)
    az, inc = np.arctan2(D[:, 1], D[:, 0]), np.arccos(np.clip(D[:, 2], -1, 1))
    ca, sa, ci, si, cg, sg = np.cos(az), np.sin(az), np.cos(inc), np.sin(inc), np.cos(giro), np.sin(giro)
    r00, r10, r20 = ca * ci * cg - sa * sg, sa * ci * cg + ca * sg, -si * cg
    r21, r22 = si * sg, ci
    return np.c_[np.arctan2(r21, r22), np.arcsin(np.clip(-r20, -1, 1)), np.arctan2(r10, r00)]
