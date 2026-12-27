"""Shared low-poly modular asset library for THE FORGOTTEN (Blender 4.2).
All meshes use one shared material slot list: MAT_ORDER.
Asset origin = base centre on floor (z = 0), units = metres.
"""
import bpy, bmesh, math
from mathutils import Matrix, Vector

MAT_ORDER = ["concrete", "metal", "rust", "tile", "carpet", "rubber", "wet", "nature",
             "hazard", "wood", "water", "glass", "emissive"]
M_CONCRETE, M_METAL, M_RUST, M_TILE, M_CARPET, M_RUBBER, M_WET, M_NATURE, M_HAZARD, M_WOOD, M_WATER, M_GLASS, M_EMISSIVE = range(13)

def _box(bm, cx, cy, cz, sx, sy, sz, mat):
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    r = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    mi = bm.faces.layers.int.get("mat") or bm.faces.layers.int.new("mat")
    for v in r["verts"]:
        for f in v.link_faces:
            f[mi] = mat
    return r["verts"]

def _cyl(bm, cx, cy, cz, radius, depth, mat, axis="z", segs=8):
    rot = Matrix.Identity(4)
    if axis == "x":
        rot = Matrix.Rotation(math.radians(90), 4, "Y")
    elif axis == "y":
        rot = Matrix.Rotation(math.radians(90), 4, "X")
    m = Matrix.Translation((cx, cy, cz)) @ rot @ Matrix.Diagonal((1, 1, 1, 1))
    r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth, matrix=m)
    mi = bm.faces.layers.int.get("mat") or bm.faces.layers.int.new("mat")
    for v in r["verts"]:
        for f in v.link_faces:
            f[mi] = mat
    return r["verts"]

def _finalize(bm, name, slots=None):
    """Apply material indices + box-projected UVs, return a new mesh datablock."""
    bm.normal_update()
    ml = bm.faces.layers.int.get("mat")
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.material_index = f[ml] if ml else 0
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 0: u, v = c.y, c.z
            elif ax == 1: u, v = c.x, c.z
            else: u, v = c.x, c.y
            l[uv].uv = (u * 0.5, v * 0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    from assets_lib import MAT_ORDER  # self-import safe inside Blender
    for mname in MAT_ORDER:
        me.materials.append(get_material(mname))
    return me

# ------------------------------------------------------------------ materials
def get_material(name):
    mat = bpy.data.materials.get("M_" + name)
    if mat:
        return mat
    mat = bpy.data.materials.new("M_" + name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    import os
    tex_dir = os.environ.get("TF_TEX_DIR", "")
    alb_path = tex_dir + "/T_%s_D.png" % name
    nrm_path = tex_dir + "/T_%s_N.png" % name
    try:
        img = bpy.data.images.load(alb_path, check_existing=True)
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        if name in ("metal", "rust", "tile", "wet", "glass", "water"):
            bsdf.inputs["Metallic"].default_value = 0.7 if name in ("metal", "rust") else 0.15
        bsdf.inputs["Roughness"].default_value = 0.75 if name not in ("water", "glass") else 0.15
        nimg = bpy.data.images.load(nrm_path, check_existing=True)
        ntxt = nt.nodes.new("ShaderNodeTexImage"); ntxt.image = nimg; ntxt.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 0.8
        nt.links.new(ntxt.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    except Exception:
        bsdf.inputs["Base Color"].default_value = {"concrete": (0.32, 0.31, 0.29, 1), "metal": (0.22, 0.24, 0.26, 1),
            "rust": (0.35, 0.18, 0.08, 1), "tile": (0.55, 0.55, 0.50, 1), "carpet": (0.14, 0.13, 0.16, 1),
            "rubber": (0.08, 0.08, 0.09, 1), "wet": (0.10, 0.14, 0.13, 1), "nature": (0.10, 0.14, 0.08, 1),
            "hazard": (0.7, 0.55, 0.05, 1), "wood": (0.30, 0.20, 0.10, 1), "water": (0.05, 0.14, 0.15, 1),
            "glass": (0.5, 0.65, 0.7, 1), "emissive": (1.0, 0.8, 0.5, 1)}.get(name, (0.5, 0.5, 0.5, 1))
    if name == "emissive":
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.35, 1)
        bsdf.inputs["Emission Strength"].default_value = 3.0
    if name == "water":
        mat.blend_method = "BLEND"
        bsdf.inputs["Alpha"].default_value = 0.85
    return mat

# ------------------------------------------------------------------ prop factories
# Each factory returns (mesh, [collider boxes (cx,cy,cz,sx,sy,sz)]).
def _mk(name, fn):
    me = _finalize(fn(bmesh.new()), name)
    return me

def _collider_for(kind, s=1.0):
    return {"crate": (0, 0, 0.4, 0.8, 0.8, 0.8), "barrel": (0, 0, 0.45, 0.62, 0.62, 0.9),
            "rack": (0, 0, 1.5, 3.6, 1.0, 3.0), "shelf": (0, 0.2, 1.0, 1.8, 0.6, 2.0),
            "workbench": (0, 0, 0.45, 2.0, 0.8, 0.9), "machine": (0, 0, 1.1, 2.2, 1.4, 2.2),
            "conveyor": (0, 0, 0.5, 4.0, 0.9, 1.0), "tank": (0, 0, 1.9, 1.9, 1.9, 3.8),
            "pipe_run": (0, 0, 1.0, 4.0, 0.35, 1.0), "generator": (0, 0, 1.0, 2.6, 1.5, 2.0),
            "transformer": (0, 0, 1.2, 1.8, 1.4, 2.4), "pump": (0, 0, 0.6, 1.4, 0.9, 1.2),
            "valve": (0, 0, 0.6, 0.7, 0.4, 1.2), "server_rack": (0, 0, 1.05, 1.0, 0.9, 2.1),
            "desk": (0, 0, 0.4, 1.8, 0.8, 0.8), "cubicle": (0, 0, 0.9, 2.4, 2.4, 1.8),
            "cabinet": (0, 0, 0.95, 0.9, 0.55, 1.9), "locker": (0, 0, 1.0, 0.9, 0.55, 2.0),
            "chair": (0, 0, 0.45, 0.55, 0.55, 0.9), "bed": (0, 0, 0.4, 2.0, 0.95, 0.8),
            "gurney": (0, 0, 0.45, 1.9, 0.7, 0.9), "sink": (0, 0, 0.45, 0.8, 0.6, 0.9),
            "lab_table": (0, 0, 0.45, 2.2, 0.9, 0.9), "showroom_shelf": (0, 0, 0.85, 2.2, 0.7, 1.7),
            "toy_block": (0, 0, 0.35, 0.7, 0.7, 0.7), "car": (0, 0, 0.8, 4.4, 1.9, 1.6),
            "fence": (0, 0, 1.0, 4.0, 0.15, 2.0), "tree": (0, 0, 2.0, 0.6, 0.6, 4.0),
            "lamp_post": (0, 0, 2.0, 0.3, 0.3, 4.0), "console": (0, 0, 0.55, 1.8, 0.8, 1.1),
            "sign": (0, 0, 1.1, 1.4, 0.12, 2.2), "monitor_wall": (0, 0, 1.3, 3.2, 0.4, 2.6),
            "security_desk": (0, 0, 0.5, 3.6, 1.2, 1.0), "test_pod": (0, 0, 1.4, 1.8, 1.8, 2.8),
            "archive_shelf": (0, 0, 1.2, 2.6, 0.7, 2.4), "cable_tray": (0, 0, 0.1, 4.0, 0.5, 0.2),
            "catwalk": (0, 0, 0.05, 4.0, 2.0, 0.1), "railing": (0, 0, 0.55, 4.0, 0.1, 1.1),
            "pillar": (0, 0, 2.0, 0.6, 0.6, 4.0), "core_reactor": (0, 0, 2.5, 4.0, 4.0, 5.0),
            "elevator_car": (0, 0, 1.5, 3.0, 3.0, 3.0), "toy_animal": (0, 0, 0.35, 0.7, 0.4, 0.7)}.get(kind, (0, 0, 0.5, 1, 1, 1))

def _prop_mesh(kind):
    """Return (mesh, collider list). Built once per asset kind."""
    bm = bmesh.new()
    c = _collider_for(kind)
    if kind == "crate":
        _box(bm, 0, 0, 0.4, 0.8, 0.8, 0.8, M_WOOD); _box(bm, 0, 0, 0.8, 0.84, 0.84, 0.06, M_RUST); _box(bm, 0, 0, 0.04, 0.86, 0.86, 0.06, M_WOOD)
    elif kind == "barrel":
        _cyl(bm, 0, 0, 0.45, 0.30, 0.9, M_RUST); _cyl(bm, 0, 0, 0.25, 0.32, 0.05, M_METAL); _cyl(bm, 0, 0, 0.65, 0.32, 0.05, M_METAL)
        _cyl(bm, 0, 0, 0.9, 0.28, 0.03, M_METAL)
    elif kind == "rack":
        for sx in (-1.7, 1.7):
            for sy in (-0.45, 0.45):
                _box(bm, sx, sy, 1.5, 0.1, 0.1, 3.0, M_METAL)
        for z in (0.15, 1.0, 1.9, 2.8):
            _box(bm, 0, 0, z, 3.6, 0.95, 0.08, M_METAL)
            for i in range(3):
                _box(bm, -1.15 + i * 1.15, 0, z + 0.38, 0.95, 0.8, 0.7, M_WOOD)
    elif kind == "shelf":
        _box(bm, 0, 0.25, 1.0, 1.8, 0.06, 2.0, M_METAL)
        for sx in (-0.87, 0.87): _box(bm, sx, 0, 1.0, 0.06, 0.6, 2.0, M_METAL)
        for z in (0.1, 0.7, 1.3, 1.9): _box(bm, 0, 0, z, 1.8, 0.6, 0.05, M_METAL)
        for z in (0.45, 1.05, 1.65): _box(bm, -0.4, 0, z, 0.5, 0.4, 0.5, M_WOOD); _box(bm, 0.45, 0, z, 0.45, 0.4, 0.45, M_RUST)
    elif kind == "workbench":
        _box(bm, 0, 0, 0.85, 2.0, 0.8, 0.1, M_WOOD)
        for sx in (-0.9, 0.9):
            for sy in (-0.32, 0.32): _box(bm, sx, sy, 0.4, 0.08, 0.08, 0.8, M_METAL)
        _box(bm, -0.5, 0, 0.95, 0.4, 0.3, 0.25, M_METAL); _box(bm, 0.45, 0.1, 0.95, 0.5, 0.25, 0.2, M_RUST)
    elif kind == "machine":
        _box(bm, 0, 0, 0.6, 2.2, 1.4, 1.2, M_METAL); _box(bm, 0, 0, 1.7, 1.4, 1.0, 1.0, M_RUST)
        _box(bm, 0.95, 0, 1.1, 0.3, 0.6, 0.4, M_HAZARD); _box(bm, -0.6, 0, 2.3, 0.25, 0.25, 0.5, M_METAL)
        _cyl(bm, 0, -0.85, 0.9, 0.14, 2.0, M_METAL, "x")
    elif kind == "conveyor":
        _box(bm, 0, 0, 0.75, 4.0, 0.9, 0.12, M_RUBBER)
        for sx in (-1.85, 1.85):
            _box(bm, sx, 0, 0.38, 0.12, 0.9, 0.75, M_METAL)
        for sx in (-1.2, 1.2): _box(bm, sx, 0, 0.3, 0.12, 0.8, 0.6, M_METAL)
        _box(bm, 0, 0.5, 0.95, 4.0, 0.08, 0.3, M_METAL)
    elif kind == "tank":
        _cyl(bm, 0, 0, 1.9, 0.95, 3.8, M_METAL, segs=12)
        _cyl(bm, 0, 0, 3.85, 0.7, 0.15, M_RUST, segs=12); _cyl(bm, 0, 0, 0.1, 1.0, 0.2, M_RUST, segs=12)
        _cyl(bm, 0, 0, 1.0, 0.97, 0.1, M_RUST, segs=12); _cyl(bm, 0, 0, 2.8, 0.97, 0.1, M_RUST, segs=12)
        _cyl(bm, 0.95, 0, 2.2, 0.1, 0.5, M_METAL, "x"); _box(bm, 0, 0, 4.0, 0.5, 0.5, 0.2, M_METAL)
    elif kind == "pipe_run":
        _cyl(bm, 0, 0, 1.0, 0.14, 4.0, M_RUST, "x"); _cyl(bm, 0, 0.45, 0.55, 0.09, 4.0, M_METAL, "x")
        for sx in (-1.6, 0, 1.6): _box(bm, sx, 0.2, 0.9, 0.08, 0.7, 0.55, M_METAL)
        for sx in (-1.2, 1.2): _cyl(bm, sx, 0, 1.0, 0.19, 0.06, M_METAL, "x")
    elif kind == "generator":
        _box(bm, 0, 0, 0.9, 2.6, 1.5, 1.8, M_METAL); _box(bm, 0.4, 0, 1.95, 1.2, 1.0, 0.5, M_RUST)
        _cyl(bm, -1.0, 0.3, 2.3, 0.16, 0.9, M_METAL, "z"); _box(bm, 0.9, 0.78, 1.1, 0.6, 0.08, 0.5, M_HAZARD)
        _box(bm, -0.8, 0.78, 1.2, 0.5, 0.08, 0.4, M_EMISSIVE)
    elif kind == "transformer":
        _box(bm, 0, 0, 0.25, 1.8, 1.4, 0.5, M_CONCRETE); _box(bm, 0, 0, 1.35, 1.4, 1.1, 1.7, M_METAL)
        for x in (-0.4, 0, 0.4): _cyl(bm, x, -0.45, 2.5, 0.09, 0.7, M_RUST, "z")
        _box(bm, 0, 0, 2.35, 1.5, 1.2, 0.12, M_RUST)
    elif kind == "pump":
        _box(bm, 0, 0, 0.2, 1.4, 0.9, 0.4, M_CONCRETE); _cyl(bm, 0, 0, 0.75, 0.36, 0.9, M_METAL, "x")
        _cyl(bm, 0.6, 0, 0.75, 0.18, 0.5, M_RUST, "z"); _box(bm, -0.5, 0, 0.95, 0.3, 0.4, 0.5, M_METAL)
    elif kind == "valve":
        _cyl(bm, 0, 0, 0.6, 0.13, 1.2, M_RUST, "z"); _cyl(bm, 0, 0, 1.05, 0.32, 0.06, M_HAZARD, "x")
        _cyl(bm, 0, 0, 1.05, 0.32, 0.06, M_HAZARD, "y"); _box(bm, 0, 0, 1.65, 0.1, 0.1, 0.5, M_METAL)
    elif kind == "server_rack":
        _box(bm, 0, 0, 1.05, 1.0, 0.9, 2.1, M_METAL); _box(bm, 0, -0.46, 1.1, 0.8, 0.05, 1.6, M_RUBBER)
        for z in (0.45, 0.75, 1.05, 1.35, 1.65):
            _box(bm, 0.2, -0.5, z, 0.08, 0.03, 0.08, M_EMISSIVE)
    elif kind == "desk":
        _box(bm, 0, 0, 0.75, 1.8, 0.8, 0.08, M_WOOD)
        for sx in (-0.8, 0.8): _box(bm, sx, 0, 0.37, 0.08, 0.7, 0.74, M_METAL)
        _box(bm, 0.55, 0.1, 0.9, 0.45, 0.06, 0.3, M_METAL)
    elif kind == "cubicle":
        for sx, sy, rx, ry in ((-1.2, 0, 0.08, 2.4), (1.2, 0, 0.08, 2.4), (0, 1.2, 2.4, 0.08), (0, -1.2, 2.4, 0.08)):
            _box(bm, sx, sy, 0.9, rx, ry, 1.8, M_CARPET)
        _box(bm, 0, 0.4, 0.75, 1.8, 0.75, 0.07, M_WOOD); _box(bm, 0.4, 0.45, 0.95, 0.45, 0.06, 0.3, M_METAL)
        _box(bm, -0.45, -0.45, 0.42, 0.5, 0.5, 0.84, M_CARPET)
    elif kind == "cabinet":
        _box(bm, 0, 0, 0.95, 0.9, 0.55, 1.9, M_METAL); _box(bm, 0, -0.28, 0.95, 0.02, 0.02, 1.6, M_RUST)
        _box(bm, 0.25, -0.3, 1.1, 0.1, 0.04, 0.06, M_METAL)
    elif kind == "locker":
        _box(bm, 0, 0, 1.0, 0.9, 0.55, 2.0, M_METAL)
        for x in (-0.22, 0.22):
            _box(bm, x, -0.29, 1.0, 0.02, 0.02, 1.9, M_RUST); _box(bm, x - 0.06, -0.3, 1.15, 0.05, 0.03, 0.08, M_METAL)
        for z in (0.1, 0.6, 1.1, 1.6): _box(bm, 0.22, -0.285, z, 0.3, 0.02, 0.03, M_RUST)
    elif kind == "chair":
        _box(bm, 0, 0, 0.45, 0.55, 0.55, 0.08, M_CARPET); _box(bm, 0, 0.25, 0.75, 0.5, 0.08, 0.55, M_CARPET)
        _box(bm, 0, 0, 0.22, 0.08, 0.08, 0.44, M_METAL); _box(bm, 0, 0, 0.03, 0.55, 0.55, 0.06, M_METAL)
    elif kind == "bed":
        _box(bm, 0, 0, 0.3, 2.0, 0.95, 0.12, M_METAL); _box(bm, 0, 0, 0.42, 1.9, 0.85, 0.14, M_TILE)
        _box(bm, -0.85, 0, 0.55, 0.3, 0.6, 0.12, M_TILE)
        for sx in (-0.9, 0.9):
            for sy in (-0.4, 0.4): _box(bm, sx, sy, 0.15, 0.06, 0.06, 0.3, M_METAL)
        _box(bm, -0.95, 0, 0.65, 0.08, 0.95, 0.7, M_METAL)
    elif kind == "gurney":
        _box(bm, 0, 0, 0.62, 1.9, 0.7, 0.08, M_METAL); _box(bm, 0, 0, 0.7, 1.8, 0.62, 0.08, M_TILE)
        for sx in (-0.8, 0.8):
            for sy in (-0.28, 0.28): _box(bm, sx, sy, 0.32, 0.05, 0.05, 0.6, M_METAL)
            _cyl(bm, sx, 0, 0.08, 0.08, 0.08, M_RUBBER, "y", 6)
    elif kind == "sink":
        _box(bm, 0, 0.05, 0.45, 0.8, 0.55, 0.9, M_TILE); _box(bm, 0, -0.2, 0.95, 0.75, 0.3, 0.2, M_METAL)
        _cyl(bm, 0, 0.15, 1.1, 0.03, 0.3, M_METAL, "z")
    elif kind == "lab_table":
        _box(bm, 0, 0, 0.85, 2.2, 0.9, 0.1, M_TILE)
        for sx in (-0.95, 0.95):
            for sy in (-0.35, 0.35): _box(bm, sx, sy, 0.4, 0.08, 0.08, 0.8, M_METAL)
        _box(bm, -0.5, 0.1, 1.05, 0.4, 0.3, 0.35, M_METAL); _box(bm, 0.55, -0.1, 1.0, 0.5, 0.35, 0.22, M_GLASS)
        _box(bm, 0.3, 0.35, 1.07, 0.05, 0.3, 0.3, M_METAL)
    elif kind == "showroom_shelf":
        _box(bm, 0, 0.28, 0.85, 2.2, 0.08, 1.7, M_WOOD)
        for sx in (-1.05, 1.05): _box(bm, sx, 0, 0.85, 0.08, 0.65, 1.7, M_WOOD)
        for z in (0.15, 0.65, 1.15, 1.62): _box(bm, 0, 0, z, 2.2, 0.65, 0.06, M_WOOD)
        for z in (0.4, 0.9, 1.4):
            _box(bm, -0.6, 0, z, 0.45, 0.4, 0.4, M_HAZARD); _box(bm, 0.15, 0, z, 0.5, 0.4, 0.42, M_TILE)
            _box(bm, 0.78, 0, z, 0.3, 0.35, 0.35, M_RUBBER)
    elif kind == "toy_block":
        _box(bm, 0, 0, 0.35, 0.7, 0.7, 0.7, M_HAZARD); _box(bm, 0, 0, 0.72, 0.72, 0.72, 0.05, M_TILE)
        _box(bm, 0, 0, 0.35, 0.72, 0.3, 0.3, M_TILE)
    elif kind == "toy_animal":
        _box(bm, 0, 0, 0.35, 0.6, 0.35, 0.5, M_WOOD); _box(bm, 0.36, 0, 0.55, 0.3, 0.3, 0.3, M_WOOD)
        for sx in (-0.2, 0.2): _box(bm, sx, 0.2, 0.55, 0.12, 0.1, 0.2, M_WOOD)
        _box(bm, 0.5, 0.1, 0.73, 0.08, 0.08, 0.14, M_WOOD); _box(bm, 0.5, -0.1, 0.73, 0.08, 0.08, 0.14, M_WOOD)
    elif kind == "car":
        _box(bm, 0, 0, 0.55, 4.4, 1.85, 0.7, M_RUST if True else M_METAL)
        _box(bm, -0.25, 0, 1.15, 2.2, 1.65, 0.55, M_GLASS)
        _box(bm, -0.25, 0, 1.45, 1.9, 1.6, 0.06, M_METAL)
        for sx in (-1.4, 1.4):
            for sy in (-0.95, 0.95): _cyl(bm, sx, sy, 0.34, 0.34, 0.22, M_RUBBER, "y", 8)
        _box(bm, 2.2, 0, 0.45, 0.08, 1.7, 0.25, M_METAL); _box(bm, -2.2, 0, 0.45, 0.08, 1.7, 0.25, M_EMISSIVE)
    elif kind == "fence":
        for sx in (-1.9, 0, 1.9): _box(bm, sx, 0, 1.0, 0.08, 0.08, 2.0, M_RUST)
        for z in (0.4, 1.0, 1.6): _box(bm, 0, 0, z, 4.0, 0.05, 0.06, M_RUST)
        for i in range(9): _box(bm, -1.8 + i * 0.45, 0, 1.0, 0.03, 0.03, 1.9, M_RUST)
    elif kind == "tree":
        _cyl(bm, 0, 0, 1.7, 0.22, 3.4, M_WOOD, "z", 7)
        for z, r, hgt in ((3.2, 2.4, 2.4), (4.6, 1.9, 2.2), (5.9, 1.3, 2.0)):
            _cyl(bm, 0, 0, z, r, hgt, M_NATURE, "z", 8)
    elif kind == "lamp_post":
        _cyl(bm, 0, 0, 2.0, 0.09, 4.0, M_METAL, "z", 6); _box(bm, 0.5, 0, 4.0, 1.0, 0.12, 0.1, M_METAL)
        _box(bm, 0.9, 0, 3.9, 0.35, 0.3, 0.12, M_EMISSIVE)
    elif kind == "console":
        _box(bm, 0, 0, 0.4, 1.8, 0.8, 0.8, M_METAL); _box(bm, 0, -0.15, 0.95, 1.7, 0.55, 0.3, M_RUBBER)
        _box(bm, -0.4, 0.32, 1.15, 0.6, 0.08, 0.3, M_EMISSIVE); _box(bm, 0.35, 0.32, 1.15, 0.6, 0.08, 0.3, M_EMISSIVE)
        _box(bm, 0.2, -0.25, 1.06, 0.5, 0.25, 0.04, M_HAZARD)
    elif kind == "sign":
        for sx in (-0.55, 0.55): _box(bm, sx, 0, 1.1, 0.07, 0.07, 2.2, M_RUST)
        _box(bm, 0, 0, 1.55, 1.4, 0.1, 1.0, M_HAZARD); _box(bm, 0, -0.06, 1.55, 1.1, 0.03, 0.6, M_RUBBER)
    elif kind == "monitor_wall":
        _box(bm, 0, 0, 1.3, 3.2, 0.25, 2.6, M_METAL)
        for ix in range(3):
            for iz in range(2):
                _box(bm, -1.05 + ix * 1.05, -0.14, 0.78 + iz * 1.0, 0.9, 0.05, 0.8, M_EMISSIVE if (ix + iz) % 2 == 0 else M_GLASS)
    elif kind == "security_desk":
        _box(bm, 0, 0, 0.45, 3.6, 1.2, 0.9, M_METAL); _box(bm, 0, -0.1, 0.95, 3.5, 1.0, 0.08, M_RUBBER)
        for i in range(4):
            _box(bm, -1.2 + i * 0.8, 0.35, 1.35, 0.65, 0.06, 0.45, M_EMISSIVE)
        for sx in (-1.4, 1.4): _box(bm, sx, 0.5, 0.05, 0.15, 0.15, 0.1, M_HAZARD)
    elif kind == "test_pod":
        _cyl(bm, 0, 0, 0.25, 1.05, 0.5, M_METAL, "z", 10); _cyl(bm, 0, 0, 1.5, 0.85, 2.0, M_GLASS, "z", 10)
        _cyl(bm, 0, 0, 2.65, 1.0, 0.3, M_RUST, "z", 10); _cyl(bm, 0, 0, 0.6, 0.95, 0.12, M_RUST, "z", 10)
        _cyl(bm, 0, 0, 0.9, 0.32, 0.12, M_METAL, "z", 8); _box(bm, 0.9, 0, 1.4, 0.18, 0.3, 0.5, M_EMISSIVE)
    elif kind == "archive_shelf":
        _box(bm, 0, 0.25, 1.2, 2.6, 0.05, 2.4, M_METAL)
        for sx in (-1.27, 1.27): _box(bm, sx, 0, 1.2, 0.06, 0.7, 2.4, M_METAL)
        for z in (0.15, 0.75, 1.35, 1.95): _box(bm, 0, 0, z, 2.6, 0.7, 0.06, M_METAL)
        for z in (0.48, 1.08, 1.68, 2.2):
            for i in range(5): _box(bm, -1.0 + i * 0.5, 0, z, 0.36, 0.5, 0.52, M_WOOD if i % 2 else M_TILE)
    elif kind == "cable_tray":
        _box(bm, 0, 0, 0.0, 4.0, 0.5, 0.06, M_METAL)
        for sy in (-0.24, 0.24): _box(bm, 0, sy, 0.08, 4.0, 0.04, 0.16, M_METAL)
        for sx in (-1.5, 0, 1.5): _box(bm, sx, 0, 0.12, 0.05, 0.5, 0.12, M_RUST)
    elif kind == "catwalk":
        _box(bm, 0, 0, 0.0, 4.0, 2.0, 0.12, M_METAL); _box(bm, 0, 0.94, 0.95, 4.0, 0.07, 1.7, M_METAL)
        for sx in (-1.9, 0, 1.9): _box(bm, sx, 0, -0.4, 0.12, 2.0, 0.8, M_METAL)
    elif kind == "railing":
        for sx in (-1.9, 0, 1.9): _box(bm, sx, 0, 0.55, 0.06, 0.06, 1.1, M_METAL)
        _box(bm, 0, 0, 1.08, 4.0, 0.07, 0.07, M_HAZARD); _box(bm, 0, 0, 0.6, 4.0, 0.05, 0.05, M_METAL)
    elif kind == "core_reactor":
        _cyl(bm, 0, 0, 0.5, 2.0, 1.0, M_CONCRETE, "z", 12)
        _cyl(bm, 0, 0, 3.0, 1.1, 4.0, M_METAL, "z", 12)
        _cyl(bm, 0, 0, 5.0, 1.3, 0.5, M_RUST, "z", 12)
        for z in (1.5, 2.6, 3.7, 4.6): _cyl(bm, 0, 0, z, 1.2, 0.16, M_EMISSIVE, "z", 12)
        for a in range(4):
            ang = a * math.pi / 2
            _cyl(bm, math.cos(ang) * 2.0, math.sin(ang) * 2.0, 1.4, 0.22, 2.0, M_RUST, "z", 8)
            _box(bm, math.cos(ang) * 2.0, math.sin(ang) * 2.0, 2.5, 0.4, 0.4, 0.2, M_METAL)
    elif kind == "elevator_car":
        _box(bm, 0, 0, 0.08, 3.0, 3.0, 0.16, M_METAL)
        for sx in (-1.5, 1.5): _box(bm, sx, 0, 1.5, 0.1, 3.0, 3.0, M_METAL)
        for sy in (-1.5, 1.5): _box(bm, 0, sy, 1.5, 3.0, 0.1, 3.0, M_METAL)
        _box(bm, 0, 0, 3.0, 3.2, 3.2, 0.14, M_RUST)
        _box(bm, 0, 1.56, 1.2, 1.8, 0.05, 2.2, M_HAZARD)
    elif kind == "pillar":
        _box(bm, 0, 0, 2.0, 0.6, 0.6, 4.0, M_CONCRETE); _box(bm, 0, 0, 0.2, 0.8, 0.8, 0.4, M_CONCRETE)
        _box(bm, 0, 0, 3.8, 0.8, 0.8, 0.3, M_CONCRETE)
    else:
        _box(bm, 0, 0, 0.5, 1, 1, 1, M_CONCRETE)
    me = _finalize(bm, "SM_" + kind)
    return me, c

ASSET_CACHE = {}
def get_prop(kind):
    if kind not in ASSET_CACHE:
        ASSET_CACHE[kind] = _prop_mesh(kind)
    return ASSET_CACHE[kind]
