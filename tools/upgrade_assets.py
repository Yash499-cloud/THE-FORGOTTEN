"""THE FORGOTTEN upgrade kit: shared PBR materials, atlas materials and modular props.

Blender 4.2 only. Origin = base centre on floor for floor props; wall props use the
back plane on y=0 and extend into +y; ceiling props hang down from z=0. Units = metres.
All meshes use dynamic material slots, shared material datablocks and low poly counts.
"""
import bpy, bmesh, math, os
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.environ.get("TF_TEX_DIR", os.path.abspath(os.path.join(HERE, "..", "textures")))
UPG_TEX_DIR = os.environ.get("TF_UPG_TEX_DIR", os.path.join(TEX_DIR, "upgraded"))

# Colour swatch order must match tools/make_upgrade_textures.py.
SWATCHES = ["company_blue", "rust_orange", "dirty_teal", "faded_yellow", "toy_red", "toy_blue",
            "toy_green", "emergency_red", "cold_white", "hospital_green", "dark_grey", "cream",
            "black_steel", "concrete_dirty", "warning_yellow", "wet_floor"]
SWATCH_INDEX = {n: i for i, n in enumerate(SWATCHES)}

# name: (kind, base or colour, tint, roughness, metallic, emission strength)
MAT_DEFS = {
    "U_steel": ("pbr", "metal", (0.80, 0.84, 0.88), 0.45, 0.65, 0),
    "U_steel_dark": ("pbr", "metal", (0.36, 0.40, 0.44), 0.50, 0.60, 0),
    "U_steel_blue": ("pbr", "metal", (0.36, 0.54, 0.70), 0.52, 0.45, 0),
    "U_steel_white": ("pbr", "metal", (0.90, 0.92, 0.88), 0.52, 0.35, 0),
    "U_rust": ("pbr", "rust", (1.0, 0.92, 0.85), 0.82, 0.25, 0),
    "U_rust_orange": ("pbr", "rust", (1.0, 0.72, 0.48), 0.78, 0.20, 0),
    "U_company_blue": ("pbr", "concrete", (0.34, 0.53, 0.70), 0.72, 0.05, 0),
    "U_teal": ("pbr", "metal", (0.26, 0.64, 0.66), 0.58, 0.35, 0),
    "U_toy_red": ("pbr", "metal", (0.80, 0.26, 0.22), 0.50, 0.08, 0),
    "U_toy_blue": ("pbr", "metal", (0.28, 0.48, 0.74), 0.50, 0.08, 0),
    "U_toy_yellow": ("pbr", "metal", (0.88, 0.72, 0.28), 0.52, 0.05, 0),
    "U_toy_green": ("pbr", "metal", (0.32, 0.60, 0.38), 0.52, 0.05, 0),
    "U_emergency_red": ("pbr", "metal", (0.64, 0.12, 0.10), 0.55, 0.20, 0),
    "U_cold_white": ("pbr", "concrete", (0.84, 0.88, 0.86), 0.72, 0.02, 0),
    "U_hosp_green": ("pbr", "concrete", (0.50, 0.68, 0.56), 0.74, 0.02, 0),
    "U_dark_grey": ("pbr", "concrete", (0.34, 0.36, 0.39), 0.76, 0.04, 0),
    "U_cream": ("pbr", "concrete", (0.74, 0.70, 0.60), 0.74, 0.02, 0),
    "U_cardboard": ("pbr", "wood", (1.0, 0.84, 0.62), 0.90, 0.0, 0),
    "U_paper": ("pbr", "tile", (0.95, 0.93, 0.86), 0.92, 0.0, 0),
    "U_plastic_dark": ("pbr", "rubber", (0.34, 0.36, 0.39), 0.46, 0.05, 0),
    "U_rubber": ("pbr", "rubber", (1.0, 1.0, 1.0), 0.70, 0.0, 0),
    "U_wood": ("pbr", "wood", (1.0, 1.0, 1.0), 0.80, 0.0, 0),
    "U_glass": ("pbr", "glass", (0.72, 0.88, 0.94), 0.08, 0.05, 0),
    "U_glass_dirty": ("pbr", "wet", (0.62, 0.78, 0.80), 0.24, 0.05, 0),
    "U_water": ("pbr", "water", (0.65, 0.92, 0.95), 0.06, 0.0, 0),
    "U_nature": ("pbr", "nature", (0.55, 0.80, 0.50), 0.86, 0.0, 0),
    "U_concrete": ("pbr", "concrete", (0.58, 0.58, 0.56), 0.82, 0.02, 0),
    "U_carpet": ("pbr", "carpet", (0.55, 0.48, 0.58), 0.90, 0.0, 0),
    "U_hazard": ("pbr", "hazard", (0.90, 0.80, 0.50), 0.62, 0.25, 0),
    "U_screen_blue": ("emissive", (0.22, 0.62, 1.0), None, 0.25, 0, 2.2),
    "U_screen_green": ("emissive", (0.22, 1.0, 0.52), None, 0.25, 0, 2.0),
    "U_screen_red": ("emissive", (1.0, 0.20, 0.14), None, 0.25, 0, 2.4),
    "U_em_red": ("emissive", (1.0, 0.09, 0.05), None, 0.3, 0, 6.0),
    "U_em_blue": ("emissive", (0.14, 0.46, 1.0), None, 0.3, 0, 4.5),
    "U_em_cold": ("emissive", (0.86, 0.93, 1.0), None, 0.3, 0, 4.0),
    "U_em_green": ("emissive", (0.24, 1.0, 0.46), None, 0.3, 0, 4.0),
    "U_em_amber": ("emissive", (1.0, 0.55, 0.18), None, 0.3, 0, 4.5),
    "U_atlas_ui": ("atlas", "T_UI_Atlas.png", None, 0.85, 0, 0),
    "U_stain": ("stain", "T_Stain_Atlas.png", None, 0.90, 0, 0),
    "U_color_trim": ("trim", "T_ColorTrim_D.png", None, 0.72, 0.12, 0),
}

_MATS = {}


def get_mat(name):
    # after open_mainfile the old _MATS pointers are dead; always resolve from bpy.data first
    mat = bpy.data.materials.get(name)
    if mat is not None:
        _MATS[name] = mat
        return mat
    _MATS.pop(name, None)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        kind, base, tint, rough, metal, emit_s = MAT_DEFS[name]
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if kind in ("emissive",):
            col = base
            bsdf.inputs["Base Color"].default_value = (col[0] * 0.4, col[1] * 0.4, col[2] * 0.4, 1)
            bsdf.inputs["Emission Color"].default_value = (col[0], col[1], col[2], 1)
            bsdf.inputs["Emission Strength"].default_value = emit_s
        elif kind == "atlas":
            img = bpy.data.images.load(os.path.join(UPG_TEX_DIR, base), check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        elif kind == "stain":
            img = bpy.data.images.load(os.path.join(UPG_TEX_DIR, base), check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            try:
                mat.surface_render_method = "DITHERED"
            except Exception:
                mat.blend_method = "BLEND"
        elif kind == "trim":
            img = bpy.data.images.load(os.path.join(UPG_TEX_DIR, base), check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            npath = os.path.join(TEX_DIR, "T_concrete_N.png")
            if os.path.exists(npath):
                nimg = bpy.data.images.load(npath, check_existing=True)
                nimg.colorspace_settings.name = "Non-Color"
                ntex = nt.nodes.new("ShaderNodeTexImage"); ntex.image = nimg
                nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 0.7
                nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
                nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            # image-based PBR material with tint and normal map
            alb = os.path.join(TEX_DIR, "T_%s_D.png" % base)
            nrm = os.path.join(TEX_DIR, "T_%s_N.png" % base)
            if os.path.exists(alb):
                img = bpy.data.images.load(alb, check_existing=True)
                tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
                if tint is not None and tuple(round(v, 3) for v in tint) != (1.0, 1.0, 1.0):
                    mix = nt.nodes.new("ShaderNodeMixRGB")
                    mix.blend_type = "MULTIPLY"
                    mix.inputs[0].default_value = 1.0
                    nt.links.new(tex.outputs["Color"], mix.inputs[1])
                    mix.inputs[2].default_value = (tint[0], tint[1], tint[2], 1.0)
                    nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
                else:
                    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                if os.path.exists(nrm):
                    nimg = bpy.data.images.load(nrm, check_existing=True)
                    nimg.colorspace_settings.name = "Non-Color"
                    ntex = nt.nodes.new("ShaderNodeTexImage"); ntex.image = nimg
                    nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 0.8
                    nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
                    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
            else:
                bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1)
            if base in ("glass", "water", "wet"):
                alpha = 0.35 if base == "glass" else (0.72 if base == "water" else 0.62)
                bsdf.inputs["Alpha"].default_value = alpha
                try:
                    mat.surface_render_method = "DITHERED"
                except Exception:
                    mat.blend_method = "BLEND"
                # add a little transmission so glass reads in Cycles previews
                if base == "glass":
                    try:
                        bsdf.inputs["Transmission Weight"].default_value = 0.35
                    except Exception:
                        pass
    _MATS[name] = mat
    return mat


def make_decal_material(name, image_path, alpha=False, rough=0.85, emit=0.0):
    """Create a standalone opaque or alpha decal material."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    if os.path.exists(image_path):
        img = bpy.data.images.load(image_path, check_existing=True)
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha:
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            try:
                mat.surface_render_method = "DITHERED"
            except Exception:
                mat.blend_method = "BLEND"
    if emit > 0:
        bsdf.inputs["Emission Strength"].default_value = emit
    return mat


# ---------------------------------------------------------------- mesh builder
def _set_mat(verts, mi):
    for v in verts:
        for f in v.link_faces:
            f[MAT_LAYER] = mi


MAT_LAYER = None  # bmesh face int layer, set per builder


class MB:
    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []
        self.mi = {}
        # create loop layers first, then face layers; layer handles are re-fetched in finalize
        self.bm.loops.layers.uv.verify()
        self.bm.faces.layers.int.new("mat")
        self.bm.faces.layers.int.new("keep")

    def mat(self, name):
        if name not in self.mi:
            self.mi[name] = len(self.mats)
            self.mats.append(name)
        return self.mi[name]

    def box(self, cx, cy, cz, sx, sy, sz, mat):
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        mi = self.mat(mat)
        for v in r["verts"]:
            for f in v.link_faces:
                f[self.bm.faces.layers.int.get("mat")] = mi
        return r["verts"]

    def cyl(self, cx, cy, cz, radius, depth, mat, axis="z", segs=8, r2=None, rot=None):
        M = Matrix.Translation((cx, cy, cz))
        if axis == "x":
            M = M @ Matrix.Rotation(math.radians(90), 4, "Y")
        elif axis == "y":
            M = M @ Matrix.Rotation(math.radians(90), 4, "X")
        if rot is not None:
            M = M @ rot
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                  radius1=radius, radius2=radius if r2 is None else r2,
                                  depth=depth, matrix=M)
        mi = self.mat(mat)
        for v in r["verts"]:
            for f in v.link_faces:
                f[self.bm.faces.layers.int.get("mat")] = mi
        return r["verts"]

    def tube(self, p1, p2, radius, mat, segs=6):
        p1, p2 = Vector(p1), Vector(p2)
        d = p2 - p1
        ln = d.length
        if ln < 1e-5:
            return []
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        M = Matrix.Translation((p1 + p2) / 2) @ q.to_matrix().to_4x4()
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                  radius1=radius, radius2=radius, depth=ln, matrix=M)
        mi = self.mat(mat)
        for v in r["verts"]:
            for f in v.link_faces:
                f[self.bm.faces.layers.int.get("mat")] = mi
        return r["verts"]

    def disc(self, cx, cy, cz, rx, ry, mat, segs=10, thick=0.012):
        M = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((rx, ry, thick * 0.5, 1.0))
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                  radius1=1.0, radius2=1.0, depth=1.0, matrix=M)
        mi = self.mat(mat)
        for v in r["verts"]:
            for f in v.link_faces:
                f[self.bm.faces.layers.int.get("mat")] = mi
        return r["verts"]

    def finalize(self, name):
        self.bm.normal_update()
        uv = self.bm.loops.layers.uv.verify()
        ml = self.bm.faces.layers.int.get("mat")
        keep = self.bm.faces.layers.int.get("keep")
        for f in self.bm.faces:
            f.material_index = f[ml] if ml is not None else 0
            if keep is not None and f[keep]:
                continue
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                c = l.vert.co
                if ax == 0:
                    u, v = c.y, c.z
                elif ax == 1:
                    u, v = c.x, c.z
                else:
                    u, v = c.x, c.y
                l[uv].uv = (u * 0.5, v * 0.5)
        me = bpy.data.meshes.new(name)
        # material slots must exist before to_mesh, otherwise material_index is clamped to 0
        for mname in self.mats:
            me.materials.append(get_mat(mname))
        self.bm.to_mesh(me)
        self.bm.free()
        return me


# ---------------------------------------------------------------- asset helpers
def _g(mat, lo, hi):
    return mat


WALL_ASSETS = {"junction_box", "emergency_light", "security_camera", "keycard_reader", "hanging_cables", "ceiling_fan"}
DECOR_ASSETS = {"toy_doll", "teddy_bear", "toy_parts", "paper_scatter", "puddle", "hidden_document", "fuse_item",
                "shrine_lamp", "lab_glassware", "archive_box", "iv_stand"}

CBOX = {
    "computer_workstation": (0, 0, 0.48, 0.95, 0.45, 0.96), "crt_monitor": (0, 0, 0.35, 0.35, 0.28, 0.70),
    "broken_chair": (0, 0, 0.30, 0.32, 0.32, 0.60), "employee_board": (0, 0, 0.95, 0.90, 0.14, 1.90),
    "filing_cabinet": (0, 0, 0.90, 0.42, 0.30, 1.80), "access_panel": (0, 0, 0.78, 0.52, 0.22, 1.56),
    "fuse_panel": (0, 0, 0.98, 0.82, 0.22, 1.96), "toy_display": (0, 0, 0.36, 1.25, 0.52, 0.72),
    "machine_console": (0, 0, 0.60, 0.72, 0.40, 1.20), "clue_board_sequence": (0, 0, 0.95, 0.90, 0.14, 1.90),
    "clue_board_symbols": (0, 0, 0.95, 0.90, 0.14, 1.90), "clue_board_gauges": (0, 0, 0.95, 0.90, 0.14, 1.90),
    "clue_board_switches": (0, 0, 0.95, 0.90, 0.14, 1.90), "clue_board_experiment": (0, 0, 0.95, 0.90, 0.14, 1.90),
    "cardboard_box": (0, 0, 0.25, 0.36, 0.30, 0.50), "pallet_stack": (0, 0, 0.48, 0.64, 0.54, 0.96),
    "symbol_box_red": (0, 0, 0.25, 0.36, 0.30, 0.50), "symbol_box_blue": (0, 0, 0.25, 0.36, 0.30, 0.50),
    "symbol_box_yellow": (0, 0, 0.25, 0.36, 0.30, 0.50), "symbol_box_green": (0, 0, 0.25, 0.36, 0.30, 0.50),
    "valve_manifold": (0, 0, 0.88, 1.15, 0.22, 1.76), "pressure_gauge": (0, 0, 0.98, 0.26, 0.20, 1.96),
    "switchboard": (0, 0, 1.0, 0.98, 0.24, 2.0), "glass_partition": (0, 0, 1.30, 1.22, 0.10, 2.6),
    "lab_console": (0, 0, 0.60, 0.98, 0.42, 1.20), "experiment_container": (0, 0, 1.15, 0.66, 0.66, 2.3),
    "experiment_container_blue": (0, 0, 1.15, 0.66, 0.66, 2.3), "experiment_container_red": (0, 0, 1.15, 0.66, 0.66, 2.3),
    "memory_archive": (0, 0, 1.15, 0.56, 0.42, 2.3), "medical_monitor": (0, 0, 0.85, 0.30, 0.22, 1.7),
    "fire_extinguisher": (0, 0, 0.35, 0.20, 0.20, 0.70), "warning_board": (0, 0, 0.55, 0.60, 0.28, 1.10),
    "showroom_display": (0, 0, 0.50, 1.05, 0.48, 1.0),
}

_CACHE = {}


def get_asset(kind):
    """Return (mesh, collider_tuple_or_None) for an upgrade asset kind."""
    if kind in _CACHE:
        cached = _CACHE[kind]
        try:
            if cached[0].name in bpy.data.meshes:
                return cached
        except ReferenceError:
            pass
        _CACHE.pop(kind, None)
    mb = MB()
    _build(mb, kind)
    me = mb.finalize("SMU_" + kind)
    cbox = CBOX.get(kind)
    if kind in WALL_ASSETS or kind in DECOR_ASSETS:
        cbox = None
    _CACHE[kind] = (me, cbox)
    return _CACHE[kind]


def asset_kinds():
    return sorted(set(CBOX.keys()) | WALL_ASSETS | DECOR_ASSETS)


def build_library():
    """Build all assets and return a list of (kind, object, mesh, collider, tris)."""
    out = []
    for i, kind in enumerate(asset_kinds()):
        me, cbox = get_asset(kind)
        ob = bpy.data.objects.new("SMU_" + kind, me)
        ob.location = ((i % 8) * 4.0, (i // 8) * 5.0, 0)
        me.calc_loop_triangles()
        out.append((kind, ob, me, cbox, len(me.loop_triangles)))
    return out


# ---------------------------------------------------------------- prop definitions
def _build(mb, kind):
    if kind == "computer_workstation":
        mb.box(0, 0, 0.74, 1.8, 0.8, 0.07, "U_wood")
        for sx in (-0.8, 0.8):
            mb.box(sx, 0, 0.37, 0.07, 0.7, 0.72, "U_steel_dark")
        mb.box(0.58, 0, 0.4, 0.45, 0.66, 0.55, "U_steel_dark")
        mb.box(-0.25, 0.08, 1.02, 0.56, 0.42, 0.42, "U_steel")
        mb.box(-0.25, -0.14, 1.04, 0.46, 0.03, 0.32, "U_screen_blue")
        mb.box(-0.15, -0.27, 0.795, 0.5, 0.18, 0.035, "U_plastic_dark")
        mb.box(-0.15, -0.27, 0.815, 0.44, 0.12, 0.012, "U_paper")
        mb.box(0.68, 0.12, 0.34, 0.22, 0.42, 0.52, "U_steel_dark")
        mb.box(0.68, -0.10, 0.45, 0.14, 0.02, 0.05, "U_em_blue")
        mb.box(-0.58, -0.25, 0.785, 0.26, 0.21, 0.012, "U_paper")
        mb.box(-0.72, -0.14, 0.792, 0.22, 0.19, 0.012, "U_paper")
        mb.cyl(0.1, 0.22, 0.86, 0.06, 0.13, "U_cream", "z", 8)
    elif kind == "crt_monitor":
        mb.box(0, 0, 0.28, 0.5, 0.4, 0.06, "U_steel_dark")
        mb.box(0, 0.02, 0.58, 0.52, 0.42, 0.42, "U_steel")
        mb.box(0, -0.20, 0.60, 0.43, 0.025, 0.32, "U_screen_green")
        mb.box(0, -0.22, 0.095, 0.46, 0.16, 0.035, "U_plastic_dark")
        mb.box(0, -0.22, 0.113, 0.4, 0.1, 0.01, "U_paper")
    elif kind == "broken_chair":
        mb.box(0.05, 0, 0.32, 0.52, 0.52, 0.08, "U_company_blue")
        mb.box(-0.06, 0.25, 0.52, 0.5, 0.08, 0.5, "U_company_blue")
        mb.box(0.1, 0, 0.17, 0.07, 0.07, 0.34, "U_steel_dark")
        mb.box(0.02, 0.18, 0.03, 0.55, 0.06, 0.05, "U_steel_dark")
        mb.box(0.12, -0.12, 0.55, 0.5, 0.5, 0.06, "U_company_blue")
    elif kind == "employee_board":
        mb.box(0, 0.02, 1.35, 1.7, 0.07, 1.1, "U_wood")
        for sx in (-0.75, 0.75):
            mb.box(sx, 0.02, 0.4, 0.07, 0.09, 0.8, "U_steel_dark")
        mb.box(0, -0.028, 1.76, 1.5, 0.02, 0.16, "U_emergency_red")
        for i, (px, pz, w, h, mat) in enumerate(((-0.5, 1.48, 0.38, 0.3, "U_paper"), (0.05, 1.52, 0.32, 0.36, "U_cream"),
                                                (0.55, 1.45, 0.3, 0.28, "U_paper"), (-0.32, 1.06, 0.36, 0.32, "U_paper"),
                                                (0.4, 1.04, 0.4, 0.28, "U_cream"), (-0.62, 1.04, 0.22, 0.26, "U_toy_yellow"))):
            mb.box(px, -0.035, pz, w, 0.015, h, mat)
            mb.box(px, -0.047, pz + h * 0.5 - 0.02, 0.04, 0.012, 0.04, "U_toy_red")
    elif kind == "filing_cabinet":
        mb.box(0, 0, 0.88, 0.8, 0.55, 1.75, "U_dark_grey")
        for i, z in enumerate((0.25, 0.68, 1.1, 1.54)):
            mb.box(0, -0.285, z, 0.7, 0.04, 0.36, "U_steel_white" if i % 2 else "U_steel_blue")
            mb.box(0, -0.32, z + 0.05, 0.24, 0.04, 0.06, "U_steel_dark")
            mb.box(-0.2, -0.31, z - 0.1, 0.16, 0.015, 0.07, "U_paper")
    elif kind == "access_panel":
        mb.box(0, 0.05, 0.55, 0.72, 0.38, 1.1, "U_steel_dark")
        mb.box(0, -0.02, 1.36, 0.98, 0.22, 0.58, "U_black_steel" if False else "U_plastic_dark")
        mb.box(0, -0.15, 1.52, 0.42, 0.03, 0.15, "U_screen_blue")
        for sx, mat in ((-0.3, "U_toy_blue"), (-0.1, "U_toy_red"), (0.1, "U_toy_yellow"), (0.3, "U_toy_green")):
            mb.box(sx, -0.145, 1.3, 0.12, 0.05, 0.12, mat)
        mb.box(0, -0.15, 1.15, 0.25, 0.04, 0.05, "U_plastic_dark")
        mb.box(0, -0.158, 1.15, 0.16, 0.02, 0.02, "U_em_green")
        mb.box(0, 0.05, 1.1, 0.78, 0.42, 0.08, "U_company_blue")
    elif kind == "fuse_panel":
        mb.box(0, 0.05, 0.98, 1.5, 0.34, 1.9, "U_steel_dark")
        mb.box(0, -0.14, 1.35, 1.28, 0.05, 1.0, "U_plastic_dark")
        for i in range(6):
            x = -0.5 + i * 0.2
            if i in (1, 4):
                mb.box(x, -0.18, 1.62, 0.1, 0.05, 0.24, "U_rubber")
            else:
                mb.box(x, -0.19, 1.62, 0.08, 0.07, 0.22, "U_cream")
                mb.box(x, -0.24, 1.62, 0.1, 0.025, 0.06, "U_steel")
        for i, mat in enumerate(("U_em_green", "U_em_amber", "U_em_red", "U_em_green")):
            mb.box(-0.45 + i * 0.22, -0.185, 1.2, 0.12, 0.04, 0.06, mat)
        mb.box(0.5, -0.2, 0.98, 0.22, 0.08, 0.3, "U_emergency_red")
        mb.box(0, -0.22, 1.0, 0.6, 0.04, 0.24, "U_paper")
        mb.box(0, 0.02, 0.06, 1.6, 0.38, 0.12, "U_rust_orange")
    elif kind == "toy_display":
        mb.box(0, 0, 0.28, 2.4, 0.95, 0.55, "U_cream")
        mb.box(0, 0, 0.56, 2.44, 0.99, 0.09, "U_company_blue")
        mb.box(0, -0.49, 0.32, 2.2, 0.03, 0.12, "U_toy_yellow")
        for x, mat in ((-0.86, "U_toy_blue"), (-0.29, "U_toy_red"), (0.29, "U_toy_yellow"), (0.86, "U_toy_green")):
            mb.box(x, 0, 0.76, 0.28, 0.3, 0.3, mat)
            mb.cyl(x, 0, 0.99, 0.1, 0.16, mat, "z", 8)
            mb.box(x, -0.15, 0.64, 0.3, 0.02, 0.08, "U_paper")
    elif kind == "machine_console":
        mb.box(0, 0, 0.48, 1.45, 0.7, 0.95, "U_steel_blue")
        mb.box(0, -0.05, 1.02, 1.32, 0.6, 0.16, "U_plastic_dark")
        mb.box(0, -0.05, 1.3, 0.9, 0.12, 0.42, "U_steel_dark")
        mb.box(0, -0.115, 1.33, 0.72, 0.025, 0.28, "U_screen_blue")
        for x, mat in ((-0.42, "U_toy_blue"), (-0.14, "U_toy_red"), (0.14, "U_toy_yellow"), (0.42, "U_toy_green")):
            mb.box(x, -0.37, 1.05, 0.14, 0.06, 0.08, mat)
        mb.tube((0.55, -0.3, 0.98), (0.62, -0.3, 1.25), 0.025, "U_steel", 6)
        mb.cyl(0.62, -0.3, 1.28, 0.05, 0.08, "U_emergency_red", "y", 8)
        mb.box(0, -0.36, 0.76, 1.1, 0.03, 0.18, "U_paper")
    else:
        _build_part2(mb, kind)


def _build_part2(mb, kind):
    if kind.startswith("clue_board_"):
        variant = kind.replace("clue_board_", "")
        mb.box(0, 0.02, 1.35, 1.7, 0.07, 1.1, "U_dark_grey")
        for sx in (-0.74, 0.74):
            mb.box(sx, 0.02, 0.4, 0.07, 0.1, 0.8, "U_steel_dark")
        mb.box(0, -0.025, 1.82, 1.5, 0.02, 0.12, "U_paper")
        if variant in ("sequence", "symbols"):
            cols = [("U_toy_blue", 1), ("U_toy_red", 2), ("U_toy_yellow", 3), ("U_toy_green", 4)]
            if variant == "symbols":
                cols = [("U_toy_red", 1), ("U_toy_blue", 2), ("U_toy_yellow", 3), ("U_toy_green", 4)]
            for i, (mat, pip) in enumerate(cols):
                x = -0.54 + i * 0.36
                mb.box(x, -0.04, 1.48, 0.26, 0.025, 0.26, mat)
                for p in range(pip):
                    mb.box(x - 0.1 + p * 0.065, -0.06, 1.21, 0.04, 0.02, 0.05, "U_paper")
                mb.box(x + 0.1, -0.06, 1.67, 0.06, 0.02, 0.06, "U_paper")
            if variant == "symbols":
                for i, mat in enumerate(("U_toy_red", "U_toy_blue", "U_toy_yellow", "U_toy_green")):
                    x = -0.54 + i * 0.36
                    if i == 0:
                        mb.box(x, -0.062, 1.48, 0.12, 0.02, 0.12, "U_paper")
                    elif i == 1:
                        mb.cyl(x, -0.062, 1.48, 0.07, 0.02, "U_paper", "y", 8)
                    elif i == 2:
                        mb.tube((x - 0.07, -0.062, 1.42), (x, -0.062, 1.56), 0.045, "U_paper", 3)
                        mb.tube((x, -0.062, 1.56), (x + 0.07, -0.062, 1.42), 0.045, "U_paper", 3)
                    else:
                        mb.box(x, -0.062, 1.48, 0.14, 0.02, 0.04, "U_paper")
                        mb.box(x, -0.062, 1.48, 0.04, 0.02, 0.14, "U_paper")
        elif variant == "gauges":
            for i, (x, mat, ang) in enumerate(((-0.46, "U_rust_orange", 30), (0.0, "U_teal", 0), (0.46, "U_emergency_red", 60))):
                mb.cyl(x, -0.045, 1.47, 0.22, 0.05, mat, "y", 12)
                mb.cyl(x, -0.075, 1.47, 0.16, 0.02, "U_paper", "y", 12)
                r = math.radians(ang)
                mb.tube((x, -0.09, 1.47), (x + math.sin(r) * 0.13, -0.09, 1.47 + math.cos(r) * 0.13), 0.015, "U_plastic_dark", 5)
                mb.box(x, -0.055, 1.19, 0.1, 0.02, 0.05, "U_paper")
            mb.box(0, -0.05, 1.8, 0.7, 0.02, 0.08, "U_teal")
        elif variant == "switches":
            for i, mat in enumerate(("U_toy_blue", "U_rust_orange", "U_emergency_red", "U_toy_green")):
                x = -0.54 + i * 0.36
                mb.box(x, -0.04, 1.5, 0.2, 0.03, 0.3, mat)
                mb.tube((x, -0.065, 1.38), (x + (0.07 if i % 2 == 0 else -0.07), -0.065, 1.65), 0.02, "U_steel", 6)
                mb.box(x, -0.065, 1.2, 0.05, 0.02, 0.06, "U_paper")
            mb.box(0, -0.04, 1.8, 0.7, 0.02, 0.08, "U_em_amber")
        elif variant == "experiment":
            for i, (x, mat, em) in enumerate(((-0.46, "U_toy_green", "U_em_green"), (0.0, "U_toy_blue", "U_em_blue"), (0.46, "U_toy_red", "U_em_red"))):
                mb.cyl(x, -0.06, 1.42, 0.14, 0.42, "U_glass", "z", 10)
                mb.cyl(x, -0.06, 1.42, 0.09, 0.28, em, "z", 8)
                mb.box(x, -0.06, 1.68, 0.3, 0.2, 0.04, "U_steel_dark")
                mb.box(x, -0.06, 1.19, 0.3, 0.2, 0.05, "U_steel_dark")
            mb.box(0.0, -0.17, 1.43, 0.42, 0.03, 0.42, "U_em_blue")
            mb.box(0, -0.04, 1.8, 0.7, 0.02, 0.08, "U_em_blue")
        return
    elif kind == "cardboard_box":
        mb.box(0, 0, 0.24, 0.68, 0.56, 0.46, "U_cardboard")
        mb.box(0, 0, 0.48, 0.72, 0.6, 0.03, "U_cardboard")
        mb.box(0, 0, 0.50, 0.13, 0.6, 0.02, "U_paper")
        mb.box(0, -0.29, 0.25, 0.28, 0.02, 0.18, "U_paper")
        mb.box(-0.28, 0.1, 0.52, 0.16, 0.35, 0.03, "U_cardboard")
    elif kind == "pallet_stack":
        mb.box(0, 0, 0.06, 1.2, 1.0, 0.1, "U_wood")
        for sy in (-0.38, 0.0, 0.38):
            mb.box(0, sy, 0.13, 1.2, 0.12, 0.08, "U_wood")
        for i, (x, y, z, s) in enumerate(((-0.3, -0.25, 0.36, 0.5), (0.3, -0.25, 0.36, 0.5), (-0.3, 0.25, 0.36, 0.5),
                                           (0.3, 0.25, 0.36, 0.5), (-0.15, 0.0, 0.77, 0.55), (0.25, 0.1, 0.77, 0.4))):
            mb.box(x, y, z, s, 0.44, 0.4, "U_cardboard")
            mb.box(x, y, z + 0.2, s * 0.5, 0.05, 0.015, "U_paper")
    elif kind.startswith("symbol_box_"):
        col = kind.replace("symbol_box_", "")
        mat = {"red": "U_toy_red", "blue": "U_toy_blue", "yellow": "U_toy_yellow", "green": "U_toy_green"}[col]
        mb.box(0, 0, 0.24, 0.68, 0.56, 0.46, "U_cardboard")
        mb.box(0, 0, 0.48, 0.72, 0.6, 0.03, "U_cardboard")
        mb.box(0, -0.285, 0.26, 0.36, 0.025, 0.32, mat)
        if col == "red":
            mb.box(0, -0.302, 0.26, 0.16, 0.015, 0.16, "U_paper")
        elif col == "blue":
            mb.cyl(0, -0.302, 0.26, 0.09, 0.015, "U_paper", "y", 10)
        elif col == "yellow":
            mb.tube((-0.09, -0.302, 0.19), (0.0, -0.302, 0.35), 0.055, "U_paper", 3)
            mb.tube((0.0, -0.302, 0.35), (0.09, -0.302, 0.19), 0.055, "U_paper", 3)
        else:
            mb.box(0, -0.302, 0.26, 0.18, 0.015, 0.05, "U_paper")
            mb.box(0, -0.302, 0.26, 0.05, 0.015, 0.18, "U_paper")
        mb.box(0, -0.302, 0.07, 0.22, 0.015, 0.04, "U_paper")
    else:
        _build_part3(mb, kind)


def _build_part3(mb, kind):
    if kind == "valve_manifold":
        mb.box(0, 0.06, 0.88, 2.2, 0.34, 1.7, "U_steel_dark")
        mb.box(0, -0.14, 0.12, 2.3, 0.42, 0.18, "U_rust_orange")
        for i, (x, mat) in enumerate(((-0.7, "U_rust_orange"), (0.0, "U_teal"), (0.7, "U_emergency_red"))):
            mb.cyl(x, -0.12, 0.9, 0.075, 1.55, "U_steel", "z", 8)
            mb.cyl(x, -0.24, 1.25, 0.24, 0.08, mat, "y", 10)
            mb.cyl(x, -0.29, 1.25, 0.06, 0.06, "U_steel_dark", "y", 6)
            mb.box(x, -0.31, 1.25, 0.4, 0.04, 0.05, "U_steel")
            mb.box(x, -0.31, 1.25, 0.05, 0.04, 0.4, "U_steel")
            mb.cyl(x, -0.21, 1.66, 0.15, 0.08, "U_steel", "y", 10)
            mb.cyl(x, -0.26, 1.66, 0.105, 0.02, "U_paper", "y", 10)
            mb.tube((x, -0.28, 1.66), (x + 0.06, -0.28, 1.73), 0.015, "U_plastic_dark", 5)
            mb.box(x, -0.26, 0.42, 0.3, 0.03, 0.12, "U_paper")
        mb.tube((-1.05, -0.12, 1.25), (1.05, -0.12, 1.25), 0.06, "U_rust", 6)
    elif kind == "pressure_gauge":
        mb.box(0, 0, 0.06, 0.55, 0.45, 0.12, "U_steel_dark")
        mb.cyl(0, 0.03, 0.95, 0.09, 1.8, "U_teal", "z", 8)
        mb.cyl(0, 0.03, 1.6, 0.13, 0.1, "U_rust", "z", 8)
        mb.cyl(0, -0.1, 1.96, 0.42, 0.18, "U_rust_orange", "y", 14)
        mb.cyl(0, -0.2, 1.96, 0.34, 0.02, "U_paper", "y", 14)
        mb.tube((0, -0.23, 1.96), (0.18, -0.23, 2.14), 0.025, "U_emergency_red", 6)
        mb.cyl(0, -0.23, 1.96, 0.05, 0.03, "U_steel_dark", "y", 8)
        for a in range(8):
            ang = a * math.pi / 4
            mb.box(math.cos(ang) * 0.27, -0.215, 1.96 + math.sin(ang) * 0.27, 0.035, 0.015, 0.035, "U_steel_dark")
    elif kind == "switchboard":
        mb.box(0, 0.05, 1.0, 1.9, 0.42, 2.0, "U_steel_dark")
        mb.box(0, -0.17, 1.36, 1.62, 0.05, 1.2, "U_plastic_dark")
        mb.box(0, 0.05, 0.08, 2.0, 0.5, 0.16, "U_rust_orange")
        for i, mat in enumerate(("U_toy_blue", "U_rust_orange", "U_emergency_red", "U_toy_green")):
            x = -0.6 + i * 0.4
            mb.box(x, -0.205, 1.42, 0.24, 0.03, 0.36, mat)
            up = i % 2 == 0
            mb.tube((x, -0.24, 1.42), (x + (0.08 if up else -0.08), -0.24, 1.66 if up else 1.18), 0.028, "U_steel", 6)
            mb.cyl(x + (0.08 if up else -0.08), -0.24, 1.66 if up else 1.18, 0.06, 0.06, "U_emergency_red", "y", 8)
        for i, mat in enumerate(("U_em_amber", "U_em_green", "U_em_red", "U_em_amber")):
            mb.box(-0.45 + i * 0.3, -0.205, 1.82, 0.12, 0.03, 0.06, mat)
        mb.box(0, -0.205, 0.86, 0.8, 0.03, 0.22, "U_paper")
    elif kind == "glass_partition":
        mb.box(-1.2, 0, 1.3, 0.1, 0.12, 2.6, "U_steel_white")
        mb.box(1.2, 0, 1.3, 0.1, 0.12, 2.6, "U_steel_white")
        mb.box(0, 0, 0.08, 2.4, 0.12, 0.12, "U_steel_white")
        mb.box(0, 0, 2.54, 2.4, 0.12, 0.12, "U_steel_white")
        mb.box(0, 0, 1.3, 2.28, 0.035, 2.36, "U_glass_dirty")
        mb.box(0, 0, 1.3, 0.08, 0.12, 2.5, "U_steel_white")
        mb.box(0, -0.07, 1.22, 0.45, 0.03, 0.06, "U_steel")
    elif kind == "lab_console":
        mb.box(0, 0, 0.47, 1.9, 0.8, 0.95, "U_steel_white")
        mb.box(0, -0.04, 1.0, 1.75, 0.7, 0.14, "U_steel_dark")
        mb.box(-0.15, -0.05, 1.34, 1.05, 0.12, 0.44, "U_steel_dark")
        mb.box(-0.15, -0.12, 1.35, 0.86, 0.025, 0.3, "U_screen_blue")
        mb.box(-0.2, -0.34, 1.09, 0.7, 0.18, 0.035, "U_plastic_dark")
        mb.box(0.62, -0.26, 1.1, 0.44, 0.3, 0.12, "U_steel")
        for i, mat in enumerate(("U_toy_green", "U_toy_blue", "U_toy_red")):
            mb.cyl(0.48 + i * 0.14, -0.26, 1.27, 0.045, 0.22, "U_glass", "z", 8)
            mb.cyl(0.48 + i * 0.14, -0.26, 1.2, 0.035, 0.1, mat, "z", 8)
        mb.box(0.5, 0.05, 0.75, 0.36, 0.55, 0.6, "U_steel_dark")
    elif kind.startswith("experiment_container"):
        em = {"experiment_container": "U_em_green", "experiment_container_blue": "U_em_blue",
              "experiment_container_red": "U_em_red"}.get(kind, "U_em_green")
        mb.cyl(0, 0, 0.17, 0.66, 0.34, "U_steel_dark", "z", 12)
        mb.cyl(0, 0, 1.26, 0.5, 1.85, "U_glass_dirty", "z", 12)
        mb.cyl(0, 0, 1.26, 0.18, 0.85, em, "z", 10)
        mb.cyl(0, 0, 2.24, 0.62, 0.22, "U_rust", "z", 12)
        mb.cyl(0, 0, 0.42, 0.55, 0.12, "U_rust_orange", "z", 12)
        mb.cyl(0, 0, 2.42, 0.16, 0.18, "U_steel", "z", 8)
        mb.tube((0.15, 0.1, 2.42), (0.35, 0.42, 1.8), 0.045, "U_steel_dark", 6)
        mb.tube((-0.15, 0.1, 2.42), (-0.35, 0.42, 1.8), 0.045, "U_steel_dark", 6)
        mb.box(0, -0.53, 1.6, 0.34, 0.05, 0.2, "U_paper")
        mb.box(0, -0.56, 1.6, 0.24, 0.02, 0.08, "U_em_amber")
    elif kind == "memory_archive":
        mb.box(0, 0, 0.13, 1.3, 1.0, 0.26, "U_steel_dark")
        mb.box(0, 0.06, 1.32, 1.0, 0.7, 2.1, "U_steel_dark")
        mb.box(0, -0.31, 1.32, 0.22, 0.05, 1.5, "U_em_blue")
        mb.box(-0.42, -0.31, 1.42, 0.07, 0.05, 1.1, "U_em_blue")
        mb.box(0.42, -0.31, 1.42, 0.07, 0.05, 1.1, "U_em_blue")
        mb.box(0, -0.33, 1.95, 0.6, 0.03, 0.3, "U_screen_blue")
        mb.box(0, 0, 2.43, 1.16, 0.86, 0.16, "U_steel")
        mb.tube((0.55, 0.2, 0.4), (0.9, 0.6, 0.1), 0.05, "U_steel_dark", 6)
        mb.tube((-0.55, 0.2, 0.4), (-0.9, 0.6, 0.1), 0.05, "U_steel_dark", 6)
        mb.box(0, -0.34, 0.75, 0.5, 0.03, 0.2, "U_paper")
    elif kind == "medical_monitor":
        mb.box(0, 0, 0.05, 0.5, 0.5, 0.08, "U_steel_dark")
        mb.cyl(0, 0, 0.85, 0.04, 1.55, "U_steel", "z", 6)
        mb.box(0, -0.05, 1.55, 0.52, 0.26, 0.4, "U_steel_white")
        mb.box(0, -0.19, 1.57, 0.42, 0.025, 0.28, "U_screen_green")
        mb.box(0.2, -0.19, 1.4, 0.06, 0.03, 0.04, "U_em_red")
    elif kind == "iv_stand":
        mb.box(0, 0, 0.03, 0.45, 0.45, 0.05, "U_steel")
        mb.cyl(0, 0, 0.98, 0.025, 1.9, "U_steel", "z", 6)
        mb.box(0, 0, 1.9, 0.5, 0.04, 0.04, "U_steel")
        mb.box(0.2, 0, 1.72, 0.22, 0.08, 0.34, "U_glass_dirty")
        mb.box(0.2, 0, 1.62, 0.1, 0.085, 0.12, "U_teal")
        mb.tube((0.2, 0, 1.55), (0.05, 0, 1.1), 0.012, "U_cream", 4)
    elif kind == "lab_glassware":
        mb.box(0, 0, 0.025, 1.0, 0.55, 0.05, "U_steel")
        for x, r, h, mat in ((-0.28, 0.08, 0.24, "U_toy_green"), (0.0, 0.1, 0.3, "U_toy_blue"), (0.28, 0.07, 0.2, "U_toy_red")):
            mb.cyl(x, 0, 0.06 + h * 0.5, r, h, "U_glass", "z", 8)
            mb.cyl(x, 0, 0.07 + h * 0.3, r * 0.78, h * 0.5, mat, "z", 8)
    elif kind == "fire_extinguisher":
        mb.cyl(0, 0, 0.34, 0.14, 0.64, "U_emergency_red", "z", 10)
        mb.cyl(0, 0, 0.68, 0.08, 0.1, "U_steel_dark", "z", 8)
        mb.box(0, 0, 0.76, 0.07, 0.07, 0.12, "U_steel")
        mb.tube((0.04, 0, 0.78), (0.22, 0.05, 0.45), 0.025, "U_rubber", 6)
        mb.box(0, -0.145, 0.36, 0.16, 0.025, 0.2, "U_paper")
    elif kind == "junction_box":
        mb.box(0, 0.09, 0, 0.62, 0.18, 0.76, "U_steel_dark")
        mb.box(0, 0.19, 0, 0.5, 0.03, 0.62, "U_steel_blue")
        mb.box(0, 0.21, 0.2, 0.08, 0.03, 0.08, "U_em_red")
        mb.box(0.16, 0.21, 0.2, 0.06, 0.03, 0.06, "U_em_green")
        for sx in (-0.18, 0.18):
            mb.cyl(sx, 0.08, 0.61, 0.045, 0.48, "U_rust", "z", 6)
            mb.cyl(sx, 0.08, -0.61, 0.045, 0.48, "U_rust", "z", 6)
        mb.tube((-0.18, 0.3, 0.35), (-0.15, 0.34, -0.05), 0.035, "U_rubber", 5)
    elif kind == "hanging_cables":
        for i, (x, y, ln) in enumerate(((-0.34, 0.05, 0.85), (-0.15, -0.08, 1.25), (0.12, 0.06, 0.7), (0.3, -0.04, 1.05))):
            mb.cyl(x, y, -ln * 0.5, 0.028, ln, "U_rubber" if i % 2 else "U_rust_orange", "z", 5)
            mb.cyl(x, y, -ln, 0.045, 0.08, "U_steel_dark", "z", 6)
        mb.tube((-0.45, 0.14, -0.28), (-0.3, 0.05, -0.55), 0.03, "U_rubber", 5)
        mb.tube((-0.3, 0.05, -0.55), (-0.04, -0.07, -0.42), 0.03, "U_rubber", 5)
        mb.tube((-0.04, -0.07, -0.42), (0.28, 0.04, -0.7), 0.03, "U_rubber", 5)
    elif kind == "ceiling_fan":
        mb.cyl(0, 0, -0.06, 0.14, 0.12, "U_steel_dark", "z", 8)
        mb.cyl(0, 0, -0.2, 0.09, 0.18, "U_steel", "z", 8)
        for sx, sy, w, d in ((0.5, 0, 0.9, 0.15), (-0.5, 0, 0.9, 0.15), (0, 0.5, 0.15, 0.9), (0, -0.5, 0.15, 0.9)):
            mb.box(sx, sy, -0.28, w, d, 0.025, "U_steel_blue")
        for a in range(8):
            ang = a * math.pi / 4
            mb.box(math.cos(ang) * 0.42, math.sin(ang) * 0.42, -0.4, 0.012, 0.012, 0.4, "U_rubber")
    elif kind == "pipe_cluster":
        for z, y, r, mat in ((0.9, 0.1, 0.1, "U_rust_orange"), (1.14, 0.25, 0.075, "U_teal"), (1.36, 0.08, 0.09, "U_steel")):
            mb.cyl(0, y, z, r, 3.0, mat, "x", 8)
            mb.cyl(-1.5, y, z - 0.25, r, 0.5, mat, "z", 8)
            mb.box(-1.1, y + 0.06, z, 0.08, 0.28, 0.26, "U_steel_dark")
            mb.box(1.1, y + 0.06, z, 0.08, 0.28, 0.26, "U_steel_dark")
        mb.cyl(0.6, 0.25, 1.14, 0.18, 0.06, "U_emergency_red", "z", 8)
    elif kind == "emergency_light":
        mb.box(0, 0.06, 0, 0.6, 0.12, 0.22, "U_steel_dark")
        for sx in (-0.17, 0.17):
            mb.box(sx, 0.135, 0, 0.22, 0.04, 0.15, "U_em_red")
            for bx in (-0.08, 0, 0.08):
                mb.box(sx + bx, 0.16, 0, 0.015, 0.02, 0.18, "U_steel_dark")
    elif kind == "security_camera":
        mb.box(0, 0.02, 0, 0.14, 0.06, 0.14, "U_steel_dark")
        mb.tube((0, 0.02, 0), (0, 0.3, 0.06), 0.03, "U_steel", 5)
        mb.box(0, 0.42, 0.03, 0.17, 0.34, 0.16, "U_steel_white")
        mb.cyl(0, 0.62, 0.03, 0.07, 0.12, "U_plastic_dark", "y", 8)
        mb.box(0.055, 0.5, 0.13, 0.04, 0.04, 0.03, "U_em_red")
    elif kind == "keycard_reader":
        mb.box(0, 0.045, 0, 0.18, 0.09, 0.28, "U_plastic_dark")
        mb.box(0, 0.098, 0.04, 0.12, 0.02, 0.03, "U_black_steel" if False else "U_rubber")
        mb.box(0, 0.1, -0.06, 0.07, 0.02, 0.04, "U_em_red")
        mb.box(0.055, 0.1, -0.06, 0.025, 0.02, 0.04, "U_em_green")
    elif kind == "toy_doll":
        mb.box(0, 0, 0.32, 0.2, 0.14, 0.3, "U_toy_red")
        mb.cyl(0, 0, 0.57, 0.11, 0.18, "U_cream", "z", 8)
        mb.cyl(0, 0, 0.68, 0.115, 0.07, "U_plastic_dark", "z", 8)
        mb.tube((0.1, 0, 0.44), (0.28, 0.03, 0.62), 0.035, "U_toy_red", 6)
        mb.tube((-0.1, 0, 0.44), (-0.17, 0.05, 0.24), 0.035, "U_toy_red", 6)
        mb.box(-0.07, 0, 0.1, 0.07, 0.08, 0.22, "U_cream")
        mb.box(0.07, 0.04, 0.1, 0.07, 0.08, 0.22, "U_cream")
        mb.box(0.02, -0.075, 0.57, 0.03, 0.015, 0.03, "U_plastic_dark")
        mb.box(-0.04, -0.075, 0.57, 0.03, 0.015, 0.03, "U_plastic_dark")
    elif kind == "teddy_bear":
        mb.box(0, 0, 0.28, 0.3, 0.22, 0.34, "U_cardboard")
        mb.box(0, 0, 0.53, 0.26, 0.22, 0.24, "U_cardboard")
        mb.cyl(-0.11, 0, 0.68, 0.07, 0.06, "U_cardboard", "z", 8)
        mb.cyl(0.11, 0, 0.68, 0.07, 0.06, "U_cardboard", "z", 8)
        mb.tube((-0.15, 0, 0.38), (-0.31, 0.03, 0.28), 0.06, "U_cardboard", 6)
        mb.tube((0.15, 0, 0.38), (0.33, 0.03, 0.48), 0.06, "U_cardboard", 6)
        mb.box(-0.11, 0.02, 0.1, 0.12, 0.18, 0.18, "U_cardboard")
        mb.box(0.12, 0.04, 0.1, 0.12, 0.18, 0.18, "U_cardboard")
        mb.box(0, -0.115, 0.5, 0.1, 0.04, 0.08, "U_cream")
        mb.box(-0.055, -0.12, 0.58, 0.025, 0.02, 0.025, "U_plastic_dark")
        mb.box(0.055, -0.12, 0.58, 0.025, 0.02, 0.025, "U_plastic_dark")
    elif kind == "toy_parts":
        parts = ((0, 0, "U_toy_red", .22), (0.28, 0.1, "U_toy_blue", .16), (-0.3, 0.14, "U_toy_yellow", .18),
                 (0.08, -0.25, "U_toy_green", .14), (-0.15, -0.18, "U_cream", .2), (0.42, -0.12, "U_toy_red", .12))
        for x, y, mat, s in parts:
            mb.box(x, y, 0.06 + s * 0.25, s, s * 0.8, s * 0.5, mat)
        mb.cyl(-0.05, 0.3, 0.08, 0.08, 0.14, "U_toy_blue", "x", 8)
        mb.box(0.25, -0.3, 0.04, 0.3, 0.05, 0.05, "U_cream")
    elif kind == "paper_scatter":
        pages = ((0, 0, 0.1, "U_paper"), (0.3, 0.14, -0.25, "U_paper"), (-0.28, 0.12, 0.4, "U_cream"),
                 (0.12, -0.26, 0.7, "U_paper"), (-0.18, -0.2, -0.5, "U_paper"), (0.38, -0.12, 0.2, "U_cream"),
                 (-0.42, -0.05, 0.05, "U_paper"))
        for x, y, ang, mat in pages:
            rot = Matrix.Rotation(ang, 3, "Z")
            yaw = Matrix.Rotation(ang, 4, "Z")
            mb.box(x, y, 0.012, 0.21, 0.3, 0.012, mat)
    elif kind == "puddle":
        mb.disc(0, 0, 0.014, 0.62, 0.42, "U_water", segs=10, thick=0.012)
        mb.disc(0.35, 0.2, 0.016, 0.22, 0.16, "U_water", segs=8, thick=0.008)
    elif kind == "hidden_document":
        mb.box(0, 0, 0.025, 0.34, 0.26, 0.04, "U_cream")
        mb.box(0.02, 0.02, 0.052, 0.26, 0.2, 0.015, "U_paper")
        mb.box(0.12, 0, 0.065, 0.035, 0.19, 0.014, "U_em_amber")
        mb.box(-0.02, -0.14, 0.02, 0.28, 0.02, 0.012, "U_em_amber")
    elif kind == "fuse_item":
        mb.cyl(0, 0, 0.12, 0.05, 0.24, "U_cream", "x", 8)
        mb.cyl(-0.1, 0, 0.12, 0.055, 0.05, "U_steel", "x", 8)
        mb.cyl(0.1, 0, 0.12, 0.055, 0.05, "U_steel", "x", 8)
        mb.box(0, -0.055, 0.12, 0.1, 0.025, 0.04, "U_em_amber")
    elif kind == "shrine_lamp":
        mb.box(0, 0, 0.03, 0.26, 0.26, 0.06, "U_rust")
        for sx in (-0.09, 0.09):
            for sy in (-0.09, 0.09):
                mb.box(sx, sy, 0.2, 0.025, 0.025, 0.3, "U_steel_dark")
        mb.box(0, 0, 0.2, 0.17, 0.17, 0.24, "U_glass")
        mb.box(0, 0, 0.2, 0.08, 0.08, 0.14, "U_em_green")
        mb.box(0, 0, 0.37, 0.3, 0.3, 0.04, "U_rust_orange")
        mb.cyl(0, 0, 0.44, 0.04, 0.12, "U_steel", "z", 6)
    elif kind == "warning_board":
        mb.box(0, 0, 0.78, 1.1, 0.08, 0.85, "U_plastic_dark")
        mb.box(0, 0, 0.12, 1.15, 0.5, 0.1, "U_steel_dark")
        mb.box(0, -0.05, 0.98, 1.0, 0.03, 0.16, "U_warning_yellow" if False else "U_toy_yellow")
        mb.box(0, -0.065, 0.78, 0.36, 0.03, 0.36, "U_toy_yellow")
        mb.box(0, -0.085, 0.8, 0.08, 0.02, 0.22, "U_plastic_dark")
        mb.box(0, -0.085, 0.64, 0.08, 0.02, 0.06, "U_plastic_dark")
        mb.box(0, 0.4, 0.65, 1.0, 0.06, 1.1, "U_steel_dark")
    elif kind == "showroom_display":
        mb.box(0, 0, 0.36, 2.0, 0.9, 0.7, "U_cream")
        mb.box(0, 0, 0.73, 2.04, 0.94, 0.08, "U_toy_yellow")
        mb.box(0, 0.2, 1.05, 1.6, 0.35, 0.5, "U_company_blue")
        mb.box(0, 0.0, 1.32, 1.7, 0.5, 0.06, "U_toy_red")
        for i, (x, mat) in enumerate(((-0.62, "U_toy_blue"), (-0.22, "U_toy_red"), (0.2, "U_toy_yellow"), (0.6, "U_toy_green"))):
            mb.box(x, -0.15, 0.9, 0.22, 0.24, 0.24, mat)
            mb.cyl(x, 0.2, 1.62, 0.12, 0.18, mat, "z", 8)
        mb.box(0, -0.455, 0.4, 1.6, 0.03, 0.16, "U_paper")
    elif kind == "archive_box":
        mb.box(0, 0, 0.18, 0.5, 0.4, 0.36, "U_cardboard")
        mb.box(0, 0, 0.38, 0.53, 0.43, 0.04, "U_cardboard")
        mb.box(0, -0.205, 0.2, 0.22, 0.02, 0.12, "U_paper")
        mb.box(0, 0, 0.405, 0.12, 0.2, 0.015, "U_cream")
    else:
        mb.box(0, 0, 0.5, 1, 1, 1, "U_steel")
