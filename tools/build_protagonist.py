"""THE FORGOTTEN - original protagonist + first-person arms builder (Blender 4.2 LTS).

Run: blender -b -P tools/build_protagonist.py -- <output_dir>

Builds two GLB files from scratch with generated fabric/leather/skin textures:
  protagonist.glb  full-body explorer (1.82 m), rigged, 9 actions
  fp_arms.glb      first-person sleeves, gloved hands and flashlight, rigged, 5 actions
All geometry, textures and animation curves are original to this project.
"""
import bpy
import bmesh
import math
import os
import random
import sys
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/character_out"
os.makedirs(OUT, exist_ok=True)
TEX_DIR = os.path.join(OUT, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

random.seed(7)


# ----------------------------------------------------------------------------- utils
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    return sc


def make_texture(name, base, kind):
    """Original procedural 256x256 texture (fabric weave, leather grain, brushed metal, skin)."""
    n = 256
    img = bpy.data.images.new(name, n, n, alpha=False)
    px = [0.0] * (n * n * 4)
    rnd = random.Random(name)
    for y in range(n):
        for x in range(n):
            weave = 0.5 + 0.5 * math.sin(x * 1.35) * math.sin(y * 1.35)
            if kind == "fabric":
                v = (rnd.random() - 0.5) * 0.13 + (0.045 if weave > 0.55 else -0.035)
                if (x + y) % 16 == 0:
                    v -= 0.06
            elif kind == "leather":
                v = (rnd.random() - 0.5) * 0.10 + 0.035 * math.sin((x + y) * 0.42)
                if (x * 7 + y * 13) % 53 == 0:
                    v -= 0.08
            elif kind == "metal":
                v = (rnd.random() - 0.5) * 0.055 + 0.025 * math.sin(y * 0.9)
            else:  # skin
                v = (rnd.random() - 0.5) * 0.035 + 0.015 * math.sin(x * 0.11) * math.sin(y * 0.13)
            i = (y * n + x) * 4
            px[i] = max(0.0, min(1.0, base[0] + v))
            px[i + 1] = max(0.0, min(1.0, base[1] + v))
            px[i + 2] = max(0.0, min(1.0, base[2] + v))
            px[i + 3] = 1.0
    img.pixels.foreach_set(px)
    path = os.path.join(TEX_DIR, name + ".png")
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    img.pack()
    return img


TEXTURES = {}
MATS = {}
IMAGES = {}


def material(name, color, rough=0.7, metal=0.0, tex=None, emission=None, emission_strength=0.0, uv_scale=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if tex and tex in IMAGES:
        tex_node = m.node_tree.nodes.new("ShaderNodeTexImage")
        tex_node.image = IMAGES[tex]
        mapping = m.node_tree.nodes.new("ShaderNodeMapping")
        uvn = m.node_tree.nodes.new("ShaderNodeTexCoord")
        mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        m.node_tree.links.new(uvn.outputs["UV"], mapping.inputs["Vector"])
        m.node_tree.links.new(mapping.outputs["Vector"], tex_node.inputs["Vector"])
        m.node_tree.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    MATS[name] = m
    return m


def build_textures():
    specs = {
        "T_Jacket": ((0.205, 0.205, 0.155), "fabric"),
        "T_Pants": ((0.10, 0.105, 0.115), "fabric"),
        "T_Backpack": ((0.155, 0.14, 0.105), "fabric"),
        "T_Leather": ((0.085, 0.062, 0.046), "leather"),
        "T_Glove": ((0.045, 0.045, 0.05), "leather"),
        "T_Skin": ((0.60, 0.415, 0.32), "skin"),
        "T_Metal": ((0.29, 0.30, 0.31), "metal"),
        "T_Boot": ((0.07, 0.055, 0.045), "leather"),
    }
    for name, (base, kind) in specs.items():
        IMAGES[name] = make_texture(name, base, kind)


def make_materials():
    material("M_Jacket", (0.205, 0.205, 0.155), 0.86, 0.0, "T_Jacket", uv_scale=3.0)
    material("M_JacketTrim", (0.105, 0.105, 0.085), 0.9, 0.0, "T_Jacket", uv_scale=4.0)
    material("M_Pants", (0.10, 0.105, 0.115), 0.9, 0.0, "T_Pants", uv_scale=3.5)
    material("M_PantsTrim", (0.07, 0.072, 0.08), 0.92, 0.0, "T_Pants", uv_scale=4.0)
    material("M_Backpack", (0.155, 0.14, 0.105), 0.88, 0.0, "T_Backpack", uv_scale=3.0)
    material("M_BackpackTrim", (0.07, 0.063, 0.05), 0.8, 0.0, "T_Leather", uv_scale=3.0)
    material("M_Leather", (0.085, 0.062, 0.046), 0.55, 0.0, "T_Leather", uv_scale=2.5)
    material("M_Boot", (0.07, 0.055, 0.045), 0.5, 0.0, "T_Boot", uv_scale=2.5)
    material("M_Sole", (0.022, 0.022, 0.024), 0.95, 0.0)
    material("M_Glove", (0.045, 0.045, 0.05), 0.52, 0.0, "T_Glove", uv_scale=3.0)
    material("M_GloveTip", (0.12, 0.115, 0.10), 0.65, 0.0)
    material("M_Skin", (0.60, 0.415, 0.32), 0.62, 0.0, "T_Skin", uv_scale=1.5)
    material("M_Hair", (0.035, 0.028, 0.024), 0.8, 0.0)
    material("M_Eye", (0.06, 0.055, 0.05), 0.25, 0.0)
    material("M_Metal", (0.29, 0.30, 0.31), 0.36, 0.85, "T_Metal", uv_scale=2.0)
    material("M_DarkMetal", (0.055, 0.057, 0.06), 0.42, 0.8)
    material("M_Accent", (0.55, 0.22, 0.055), 0.6, 0.15)  # worn safety-orange patch
    material("M_Lens", (0.95, 0.82, 0.56), 0.15, 0.0, emission=(1.0, 0.78, 0.45), emission_strength=3.2)
    material("M_Rubber", (0.03, 0.03, 0.032), 0.9, 0.0)


# ----------------------------------------------------------------------------- geometry helpers
COLLECTION = None
ARMATURE = None


def _finish(obj, mat, bone, smooth=True):
    obj.data.materials.append(MATS[mat])
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bone:
        vg = obj.vertex_groups.new(name=bone)
        vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    return obj


def sphere(name, loc, scale, mat, bone, seg=20, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(o, mat, bone)


def box(name, loc, size, mat, bone, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new("bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return _finish(o, mat, bone, smooth=False)


def limb(name, p1, p2, r1, r2, mat, bone, verts=16, cap=True):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    ln = d.length
    mid = (p1 + p2) * 0.5
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=ln, location=mid)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    _finish(o, mat, bone)
    if cap:
        sphere(name + "_capA", p1, (r1, r1, r1), mat, bone, 14, 7)
        sphere(name + "_capB", p2, (r2, r2, r2), mat, bone, 14, 7)
    return o


def disc(name, loc, radius, depth, mat, bone, axis='Z', vertices=20):
    rot = (0, math.pi / 2, 0) if axis == 'X' else ((math.pi / 2, 0, 0) if axis == 'Y' else (0, 0, 0))
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return _finish(o, mat, bone)


def torus(name, loc, major, minor, mat, bone, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=20, minor_segments=8,
                                     location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    return _finish(o, mat, bone)


def join_and_bind(name, objs, armature, materials_keep=True):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    o.parent = armature
    o.matrix_parent_inverse = armature.matrix_world.inverted()
    mod = o.modifiers.new("Armature", 'ARMATURE')
    mod.object = armature
    return o


def add_bone(edit_bones, name, head, tail, parent=None):
    b = edit_bones.new(name)
    b.head = head
    b.tail = tail
    if parent:
        b.parent = edit_bones[parent]
        b.use_connect = False
    return b


def armature_object(name, bones):
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = name
    arm.data.name = name + "_Rig"
    eb = arm.data.edit_bones
    for b in list(eb):
        eb.remove(b)
    for spec in bones:
        add_bone(eb, spec[0], spec[1], spec[2], spec[3] if len(spec) > 3 else None)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.show_in_front = False
    return arm


# ----------------------------------------------------------------------------- full body
def build_protagonist():
    global ARMATURE
    reset_scene()
    MATS.clear()
    build_textures()
    make_materials()

    # facing +Y (exports facing -Z in Godot). +X is the character's right.
    bones = [
        ("root", (0, 0, 0.0), (0, 0, 0.15), None),
        ("pelvis", (0, 0, 0.95), (0, 0, 1.10), "root"),
        ("spine", (0, 0, 1.08), (0, 0, 1.29), "pelvis"),
        ("chest", (0, 0, 1.29), (0, 0, 1.47), "spine"),
        ("neck", (0, 0, 1.47), (0, 0, 1.56), "chest"),
        ("head", (0, 0, 1.56), (0, 0, 1.80), "neck"),
        ("shoulder.R", (0.05, 0, 1.44), (0.215, 0, 1.435), "chest"),
        ("upper_arm.R", (0.225, 0, 1.43), (0.265, 0, 1.15), "shoulder.R"),
        ("forearm.R", (0.265, 0, 1.15), (0.295, 0.015, 0.90), "upper_arm.R"),
        ("hand.R", (0.295, 0.015, 0.90), (0.305, 0.035, 0.79), "forearm.R"),
        ("shoulder.L", (-0.05, 0, 1.44), (-0.215, 0, 1.435), "chest"),
        ("upper_arm.L", (-0.225, 0, 1.43), (-0.265, 0, 1.15), "shoulder.L"),
        ("forearm.L", (-0.265, 0, 1.15), (-0.295, 0.015, 0.90), "upper_arm.L"),
        ("hand.L", (-0.295, 0.015, 0.90), (-0.305, 0.035, 0.79), "forearm.L"),
        ("thigh.R", (0.105, 0, 0.96), (0.105, 0, 0.57), "pelvis"),
        ("shin.R", (0.105, 0, 0.57), (0.105, 0, 0.13), "thigh.R"),
        ("foot.R", (0.105, 0, 0.13), (0.105, 0.19, 0.04), "shin.R"),
        ("thigh.L", (-0.105, 0, 0.96), (-0.105, 0, 0.57), "pelvis"),
        ("shin.L", (-0.105, 0, 0.57), (-0.105, 0, 0.13), "thigh.L"),
        ("foot.L", (-0.105, 0, 0.13), (-0.105, 0.19, 0.04), "shin.L"),
    ]
    arm = armature_object("ProtagonistRig", bones)
    ARMATURE = arm
    parts = []

    def P(*args, **kw):
        parts.append(sphere(*args, **kw))

    # ---- boots and legs
    for s, sx in (("R", 1), ("L", -1)):
        x = 0.105 * sx
        # sole, boot toe, upper, shaft, laces
        parts.append(box("boot_sole." + s, (x, 0.065, 0.035), (0.125, 0.32, 0.05), "M_Sole", "foot." + s, bevel=0.02))
        P("boot_toe." + s, (x, 0.135, 0.085), (0.065, 0.135, 0.065), "M_Boot", "foot." + s)
        P("boot_heel." + s, (x, -0.015, 0.12), (0.062, 0.085, 0.095), "M_Boot", "foot." + s)
        parts.append(limb("boot_shaft." + s, (x, 0.0, 0.10), (x, 0.0, 0.31), 0.068, 0.077, "M_Boot", "shin." + s))
        parts.append(torus("boot_cuff." + s, (x, 0.0, 0.305), 0.079, 0.014, "M_Leather", "shin." + s))
        parts.append(torus("boot_strap." + s, (x, 0.0, 0.20), 0.074, 0.011, "M_Leather", "foot." + s))
        parts.append(box("boot_buckle." + s, (x + 0.074 * sx, 0.0, 0.20), (0.018, 0.035, 0.035), "M_Metal", "foot." + s, bevel=0.006))
        for k in range(3):
            parts.append(limb("lace_%d.%s" % (k, s), (x - 0.035, 0.062, 0.16 + k * 0.045), (x + 0.035, 0.066, 0.17 + k * 0.045),
                              0.005, 0.005, "M_Leather", "shin." + s, verts=6, cap=False))
        # trousers
        parts.append(limb("thigh." + s, (x, 0, 0.99), (x, 0, 0.60), 0.108, 0.086, "M_Pants", "thigh." + s, verts=20))
        P("knee." + s, (x, 0.012, 0.585), (0.09, 0.095, 0.085), "M_PantsTrim", "shin." + s)
        parts.append(limb("shin." + s, (x, 0, 0.59), (x, 0, 0.29), 0.086, 0.071, "M_Pants", "shin." + s, verts=20))
        # cargo pocket on outer thigh + flap
        parts.append(box("cargo_pocket." + s, (x + 0.098 * sx, 0.018, 0.75), (0.038, 0.135, 0.16), "M_PantsTrim", "thigh." + s, bevel=0.012))
        parts.append(box("cargo_flap." + s, (x + 0.101 * sx, 0.018, 0.83), (0.042, 0.145, 0.045), "M_Pants", "thigh." + s, bevel=0.008))
        # knee reinforcement seam
        parts.append(box("knee_patch." + s, (x, 0.097, 0.585), (0.10, 0.025, 0.105), "M_PantsTrim", "shin." + s, bevel=0.025))

    # ---- pelvis / belt
    P("pelvis", (0, 0, 1.00), (0.19, 0.135, 0.14), "M_Pants", "pelvis", 24, 12)
    parts.append(torus("belt", (0, 0, 1.075), 0.182, 0.022, "M_Leather", "pelvis"))
    parts.append(box("belt_buckle", (0, 0.138, 1.075), (0.07, 0.022, 0.055), "M_Metal", "pelvis", bevel=0.008))
    parts.append(box("belt_pouch.R", (0.175, 0.065, 1.02), (0.075, 0.085, 0.11), "M_BackpackTrim", "pelvis", bevel=0.02))
    parts.append(box("belt_pouch.L", (-0.175, 0.05, 1.01), (0.07, 0.095, 0.13), "M_BackpackTrim", "pelvis", bevel=0.02))
    parts.append(box("belt_pouch_flap.L", (-0.18, 0.06, 1.065), (0.078, 0.10, 0.04), "M_Leather", "pelvis", bevel=0.01))
    # thigh strap + small holster (exploration equipment)
    parts.append(torus("thigh_strap.R", (0.108, 0, 0.79), 0.10, 0.011, "M_Leather", "thigh.R"))
    parts.append(box("thigh_pouch.R", (0.18, 0.04, 0.80), (0.05, 0.09, 0.13), "M_BackpackTrim", "thigh.R", bevel=0.015))

    # ---- torso jacket (facing +Y: chest at +Y)
    parts.append(limb("jacket_lower", (0, 0, 1.07), (0, 0, 1.31), 0.195, 0.225, "M_Jacket", "spine", verts=28))
    # flatten torso depth by scaling only new parts? create chest sphere + shoulder yoke
    P("jacket_waist", (0, 0, 1.12), (0.215, 0.145, 0.14), "M_Jacket", "spine", 28, 14)
    P("jacket_chest", (0, 0.012, 1.335), (0.255, 0.155, 0.20), "M_Jacket", "chest", 28, 16)
    P("shoulder_yoke", (0, 0, 1.435), (0.265, 0.13, 0.085), "M_Jacket", "chest", 24, 12)
    parts.append(torus("jacket_hem", (0, 0, 1.085), 0.205, 0.025, "M_JacketTrim", "spine"))
    # zipper front, storm flap, collar
    parts.append(box("zipper", (0, 0.164, 1.29), (0.022, 0.018, 0.39), "M_DarkMetal", "chest", bevel=0.006))
    parts.append(box("storm_flap", (0.026, 0.166, 1.30), (0.042, 0.014, 0.36), "M_JacketTrim", "chest", bevel=0.006))
    parts.append(box("z_pull", (0, 0.178, 1.445), (0.022, 0.014, 0.035), "M_Metal", "chest", bevel=0.005))
    parts.append(torus("collar", (0, 0.005, 1.505), 0.095, 0.032, "M_JacketTrim", "chest"))
    P("inner_collar", (0, 0.01, 1.52), (0.082, 0.08, 0.055), "M_JacketTrim", "chest", 18, 9)
    # chest pockets with flaps + metal snap
    for sx in (1, -1):
        parts.append(box("chest_pocket_%d" % sx, (0.118 * sx, 0.148, 1.335), (0.115, 0.036, 0.115), "M_JacketTrim", "chest", bevel=0.018))
        parts.append(box("chest_flap_%d" % sx, (0.118 * sx, 0.165, 1.382), (0.122, 0.03, 0.042), "M_Jacket", "chest", bevel=0.012))
        P("chest_snap_%d" % sx, (0.118 * sx, 0.182, 1.378), (0.012, 0.008, 0.012), "M_Metal", "chest", 10, 5)
    # lower pockets
    for sx in (1, -1):
        parts.append(box("lower_pocket_%d" % sx, (0.145 * sx, 0.117, 1.16), (0.12, 0.04, 0.13), "M_JacketTrim", "spine", bevel=0.02, rot=(0, 0, 0.25 * sx)))
    # shoulder seams and arm patches
    for sx in (1, -1):
        parts.append(torus("sleeve_seam_%d" % sx, (0.225 * sx, 0, 1.395), 0.086, 0.016, "M_JacketTrim", "upper_arm." + ("R" if sx > 0 else "L")))
        parts.append(box("shoulder_patch_%d" % sx, (0.274 * sx, 0.0, 1.36), (0.018, 0.085, 0.075), "M_JacketTrim", "upper_arm." + ("R" if sx > 0 else "L"), bevel=0.01))
        parts.append(box("orange_tab_%d" % sx, (0.286 * sx, 0.0, 1.36), (0.008, 0.062, 0.022), "M_Accent", "upper_arm." + ("R" if sx > 0 else "L"), bevel=0.005))
    # NOVA TOYS embroidered name strip (small, environmental identity)
    parts.append(box("namestrip", (-0.118, 0.183, 1.397), (0.085, 0.008, 0.018), "M_Accent", "chest", bevel=0.004))

    # ---- backpack (on -Y side because front is +Y)
    parts.append(box("backpack_main", (0, -0.20, 1.30), (0.34, 0.20, 0.42), "M_Backpack", "chest", bevel=0.055))
    parts.append(box("backpack_lid", (0, -0.205, 1.485), (0.35, 0.215, 0.11), "M_BackpackTrim", "chest", bevel=0.045))
    parts.append(box("backpack_front_pocket", (0, -0.318, 1.24), (0.26, 0.075, 0.22), "M_Backpack", "chest", bevel=0.035))
    parts.append(box("backpack_front_flap", (0, -0.325, 1.34), (0.27, 0.07, 0.06), "M_BackpackTrim", "chest", bevel=0.02))
    for sx in (1, -1):
        parts.append(box("backpack_side_%d" % sx, (0.185 * sx, -0.20, 1.21), (0.075, 0.15, 0.22), "M_Backpack", "chest", bevel=0.028))
        parts.append(box("backpack_side_flap_%d" % sx, (0.19 * sx, -0.20, 1.31), (0.08, 0.16, 0.045), "M_BackpackTrim", "chest", bevel=0.016))
        # shoulder straps: over shoulder down the chest
        parts.append(limb("strap_front_%d" % sx, (0.125 * sx, 0.132, 1.46), (0.145 * sx, 0.148, 1.21), 0.026, 0.03, "M_BackpackTrim", "chest", verts=10))
        parts.append(limb("strap_top_%d" % sx, (0.125 * sx, 0.132, 1.46), (0.125 * sx, -0.13, 1.47), 0.028, 0.028, "M_BackpackTrim", "chest", verts=10))
        parts.append(box("strap_buckle_%d" % sx, (0.142 * sx, 0.162, 1.275), (0.05, 0.024, 0.06), "M_DarkMetal", "chest", bevel=0.01))
    parts.append(torus("backpack_handle", (0, -0.15, 1.545), 0.06, 0.015, "M_BackpackTrim", "chest", rot=(0, math.pi / 2, 0)))
    # bedroll under the lid, side straps
    parts.append(disc("bedroll", (0, -0.20, 1.535), 0.067, 0.36, "M_BackpackTrim", "chest", axis='X'))
    for sx in (1, -1):
        parts.append(torus("bedroll_strap_%d" % sx, (0.11 * sx, -0.20, 1.535), 0.072, 0.009, "M_Leather", "chest", rot=(0, math.pi / 2, 0)))
    # radio on strap
    parts.append(box("radio", (0.162, 0.172, 1.37), (0.05, 0.032, 0.095), "M_DarkMetal", "chest", bevel=0.012))
    parts.append(limb("radio_antenna", (0.175, 0.17, 1.415), (0.175, 0.17, 1.50), 0.008, 0.004, "M_Rubber", "chest", verts=8, cap=False))
    # canteen on left hip
    parts.append(disc("canteen", (-0.235, -0.02, 1.00), 0.062, 0.085, "M_Metal", "pelvis", axis='X'))
    parts.append(disc("canteen_cap", (-0.235, -0.02, 1.065), 0.026, 0.03, "M_DarkMetal", "pelvis"))

    # ---- arms (A-pose, slightly out). Pants: sleeves to wrists, gloves, cuffs
    for s, sx in (("R", 1), ("L", -1)):
        sh = (0.225 * sx, 0, 1.425)
        el = (0.268 * sx, 0.0, 1.15)
        wr = (0.300 * sx, 0.03, 0.895)
        hd = (0.310 * sx, 0.045, 0.80)
        parts.append(sphere("shoulder_arm." + s, sh, (0.098, 0.10, 0.10), "M_Jacket", "upper_arm." + s, 20, 10))
        parts.append(limb("upper_sleeve." + s, sh, el, 0.095, 0.078, "M_Jacket", "upper_arm." + s, verts=20))
        parts.append(sphere("elbow." + s, el, (0.081, 0.083, 0.082), "M_Jacket", "forearm." + s, 18, 9))
        parts.append(limb("forearm_sleeve." + s, el, wr, 0.078, 0.062, "M_Jacket", "forearm." + s, verts=20))
        parts.append(torus("cuff." + s, (0.298 * sx, 0.028, 0.912), 0.062, 0.016, "M_JacketTrim", "forearm." + s, rot=(math.radians(95 * sx), 0, 0)))
        # elbow patch
        parts.append(sphere("elbow_patch." + s, (0.27 * sx, -0.06, 1.155), (0.058, 0.03, 0.07), "M_JacketTrim", "forearm." + s, 14, 7))
        # glove palm + knuckles + fingers
        P("palm." + s, (0.312 * sx, 0.043, 0.835), (0.048, 0.038, 0.072), "M_Glove", "hand." + s, 18, 9)
        P("palm_back." + s, (0.318 * sx, 0.068, 0.84), (0.042, 0.02, 0.055), "M_GloveTip", "hand." + s, 14, 7)
        for fi in range(4):
            fx = (0.312 + (fi - 1.5) * 0.021) * sx
            fl = [0.072, 0.082, 0.077, 0.060][fi]
            base = (fx, 0.06 - 0.004 * fi, 0.792)
            tip = (fx + 0.006 * sx, 0.082 - 0.004 * fi, 0.792 - fl)
            parts.append(limb("finger_%d.%s" % (fi, s), base, tip, 0.0125, 0.010, "M_Glove", "hand." + s, verts=10))
            parts.append(sphere("knuckle_%d.%s" % (fi, s), base, (0.014, 0.015, 0.014), "M_GloveTip", "hand." + s, 10, 5))
        parts.append(limb("thumb." + s, (0.278 * sx, 0.065, 0.845), (0.272 * sx, 0.088, 0.795), 0.016, 0.012, "M_Glove", "hand." + s, verts=10))
        parts.append(torus("wrist_strap." + s, (0.302 * sx, 0.032, 0.885), 0.051, 0.010, "M_Leather", "hand." + s, rot=(math.radians(95 * sx), 0, 0)))

    # ---- full-body flashlight in the right hand, lens down
    fx, fy = 0.36, 0.075
    parts.append(disc("fl_body", (fx, fy, 0.76), 0.026, 0.17, "M_DarkMetal", "hand.R", axis='Z', vertices=18))
    parts.append(disc("fl_head", (fx, fy, 0.665), 0.038, 0.05, "M_Metal", "hand.R", axis='Z', vertices=18))
    parts.append(torus("fl_ring", (fx, fy, 0.642), 0.038, 0.007, "M_DarkMetal", "hand.R"))
    parts.append(disc("fl_lens", (fx, fy, 0.638), 0.032, 0.008, "M_Lens", "hand.R", axis='Z', vertices=18))
    parts.append(box("fl_switch", (fx + 0.027, fy, 0.80), (0.02, 0.034, 0.044), "M_Accent", "hand.R", bevel=0.006))

    # ---- neck, head, face, hair
    parts.append(limb("neck", (0, 0, 1.47), (0, 0.005, 1.59), 0.058, 0.055, "M_Skin", "neck", verts=18))
    P("skull", (0, 0.005, 1.695), (0.094, 0.106, 0.122), "M_Skin", "head", 28, 16)
    P("jaw", (0, 0.035, 1.63), (0.075, 0.078, 0.067), "M_Skin", "head", 22, 11)
    P("chin", (0, 0.095, 1.606), (0.04, 0.036, 0.028), "M_Skin", "head", 16, 8)
    P("nose_bridge", (0, 0.108, 1.698), (0.017, 0.025, 0.041), "M_Skin", "head", 16, 8)
    P("nose_tip", (0, 0.127, 1.674), (0.022, 0.019, 0.017), "M_Skin", "head", 14, 7)
    P("brow", (0, 0.095, 1.731), (0.078, 0.028, 0.014), "M_Hair", "head", 18, 8)
    P("upper_lip", (0, 0.112, 1.642), (0.037, 0.012, 0.009), "M_Leather", "head", 14, 7)
    P("lower_lip", (0, 0.112, 1.633), (0.032, 0.012, 0.008), "M_Leather", "head", 14, 7)
    for sx in (1, -1):
        P("eye_%d" % sx, (0.037 * sx, 0.099, 1.704), (0.015, 0.011, 0.009), "M_Eye", "head", 14, 7)
        P("eyelid_%d" % sx, (0.037 * sx, 0.100, 1.712), (0.021, 0.012, 0.006), "M_Skin", "head", 14, 7)
        P("ear_%d" % sx, (0.096 * sx, 0.004, 1.69), (0.016, 0.028, 0.039), "M_Skin", "head", 14, 8)
        P("cheek_%d" % sx, (0.052 * sx, 0.083, 1.657), (0.034, 0.026, 0.034), "M_Skin", "head", 16, 8)
        P("sideburn_%d" % sx, (0.086 * sx, 0.035, 1.705), (0.013, 0.038, 0.052), "M_Hair", "head", 12, 6)
    # hair cap (short, swept back) and stubble shading
    P("hair_top", (0, -0.006, 1.752), (0.101, 0.108, 0.085), "M_Hair", "head", 26, 14)
    P("hair_back", (0, -0.055, 1.70), (0.096, 0.065, 0.105), "M_Hair", "head", 22, 12)
    P("hair_fringe", (0.035, 0.077, 1.782), (0.065, 0.035, 0.03), "M_Hair", "head", 18, 8, )
    parts.append(torus("headset_band", (0, 0.0, 1.705), 0.106, 0.013, "M_DarkMetal", "head", rot=(math.pi / 2, 0, 0)))
    for sx in (1, -1):
        P("headset_cup_%d" % sx, (0.104 * sx, 0.005, 1.69), (0.028, 0.042, 0.052), "M_DarkMetal", "head", 16, 9)
    parts.append(limb("headset_mic", (0.10, 0.035, 1.665), (0.038, 0.112, 1.632), 0.007, 0.006, "M_DarkMetal", "head", verts=8, cap=False))
    P("headset_mic_tip", (0.035, 0.115, 1.63), (0.012, 0.014, 0.011), "M_Rubber", "head", 10, 5)

    # ---- join, bind
    body = join_and_bind("Protagonist_Body", parts, arm)
    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print("[PROTAG] body parts=%d verts=%d tris=%d materials=%d" % (len(parts), len(body.data.vertices), tris, len(body.data.materials)))

    # ---- animations
    build_body_actions(arm)
    export_glb(os.path.join(OUT, "protagonist.glb"), arm, body)
    return arm


# ----------------------------------------------------------------------------- actions
def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def set_pose(arm, frame, rots=None, locs=None):
    rots = rots or {}
    locs = locs or {}
    for pb in arm.pose.bones:
        r = rots.get(pb.name, (0, 0, 0))
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (math.radians(r[0]), math.radians(r[1]), math.radians(r[2]))
        pb.keyframe_insert("rotation_euler", frame=frame)
        if pb.name == "root" or pb.name in locs:
            pb.location = locs.get(pb.name, (0, 0, 0))
            pb.keyframe_insert("location", frame=frame)


def make_action(arm, name, frames, poses, locs=None, interp='BEZIER'):
    arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    locs = locs or {}
    reset_pose(arm)
    for i, fr in enumerate(frames):
        set_pose(arm, fr, poses[i], locs[i] if isinstance(locs, list) else {locs_key: locs[locs_key][i] for locs_key in locs} if locs else None)
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = interp
    act.frame_range  # touch
    print("[ACTION]", name, "frames", int(act.frame_range[0]), int(act.frame_range[1]))
    arm.animation_data.action = None
    return act


def _loc(frames, zs, xs=None, ys=None):
    xs = xs or [0] * len(frames)
    ys = ys or [0] * len(frames)
    return [{"root": (xs[i], ys[i], zs[i])} for i in range(len(frames))]


def build_body_actions(arm):
    # Idle breathing (3 s loop)
    f = [1, 23, 46, 68, 91]
    p = [
        {"chest": (-1.2, 0, 0), "spine": (0.6, 0, 0), "head": (0.5, 2.0, 0), "upper_arm.R": (1.5, 0, -1.5), "upper_arm.L": (1.5, 0, 1.5)},
        {"chest": (0.6, 0, 0), "spine": (-0.5, 0, 0), "head": (-0.6, -2.0, 0), "upper_arm.R": (0.0, 0, -2.0), "upper_arm.L": (0.0, 0, 2.0)},
        {"chest": (1.4, 0, 0), "spine": (-0.8, 0, 0), "head": (0.4, -2.0, 0), "upper_arm.R": (-1.2, 0, -1.0), "upper_arm.L": (-1.2, 0, 1.0)},
        {"chest": (0.3, 0, 0), "spine": (-0.2, 0, 0), "head": (-0.2, 2.0, 0), "upper_arm.R": (0.6, 0, -2.0), "upper_arm.L": (0.6, 0, 2.0)},
        {"chest": (-1.2, 0, 0), "spine": (0.6, 0, 0), "head": (0.5, 2.0, 0), "upper_arm.R": (1.5, 0, -1.5), "upper_arm.L": (1.5, 0, 1.5)},
    ]
    make_action(arm, "Idle", f, p, _loc(f, [0, 0.006, 0.012, 0.006, 0]))

    # Walk (1.2 s loop, 36 frames)
    f = [1, 10, 19, 28, 37]
    p = [
        {"thigh.R": (26, 0, 0), "shin.R": (-8, 0, 0), "foot.R": (-10, 0, 0), "thigh.L": (-22, 0, 0), "shin.L": (-26, 0, 0), "foot.L": (12, 0, 0),
         "upper_arm.R": (-20, 0, -3), "forearm.R": (26, 0, 0), "upper_arm.L": (20, 0, 3), "forearm.L": (14, 0, 0),
         "spine": (3, 0, 2), "chest": (2, 0, -5), "head": (-2, 0, 3)},
        {"thigh.R": (8, 0, 0), "shin.R": (2, 0, 0), "foot.R": (0, 0, 0), "thigh.L": (-8, 0, 0), "shin.L": (-44, 0, 0), "foot.L": (22, 0, 0),
         "upper_arm.R": (-6, 0, -3), "forearm.R": (18, 0, 0), "upper_arm.L": (6, 0, 3), "forearm.L": (22, 0, 0),
         "spine": (3, 0, 0), "chest": (2, 0, 0), "head": (-2, 0, 0)},
        {"thigh.R": (-22, 0, 0), "shin.R": (-26, 0, 0), "foot.R": (12, 0, 0), "thigh.L": (26, 0, 0), "shin.L": (-8, 0, 0), "foot.L": (-10, 0, 0),
         "upper_arm.R": (20, 0, -3), "forearm.R": (14, 0, 0), "upper_arm.L": (-20, 0, 3), "forearm.L": (26, 0, 0),
         "spine": (3, 0, -2), "chest": (2, 0, 5), "head": (-2, 0, -3)},
        {"thigh.R": (-8, 0, 0), "shin.R": (-44, 0, 0), "foot.R": (22, 0, 0), "thigh.L": (8, 0, 0), "shin.L": (2, 0, 0), "foot.L": (0, 0, 0),
         "upper_arm.R": (6, 0, -3), "forearm.R": (22, 0, 0), "upper_arm.L": (-6, 0, 3), "forearm.L": (18, 0, 0),
         "spine": (3, 0, 0), "chest": (2, 0, 0), "head": (-2, 0, 0)},
        {"thigh.R": (26, 0, 0), "shin.R": (-8, 0, 0), "foot.R": (-10, 0, 0), "thigh.L": (-22, 0, 0), "shin.L": (-26, 0, 0), "foot.L": (12, 0, 0),
         "upper_arm.R": (-20, 0, -3), "forearm.R": (26, 0, 0), "upper_arm.L": (20, 0, 3), "forearm.L": (14, 0, 0),
         "spine": (3, 0, 2), "chest": (2, 0, -5), "head": (-2, 0, 3)},
    ]
    make_action(arm, "Walk", f, p, _loc(f, [-0.02, 0.02, -0.02, 0.02, -0.02]))

    # Run (0.67 s loop, 20 frames)
    f = [1, 6, 11, 16, 21]
    p = [
        {"thigh.R": (48, 0, 0), "shin.R": (-22, 0, 0), "foot.R": (-12, 0, 0), "thigh.L": (-36, 0, 0), "shin.L": (-68, 0, 0), "foot.L": (20, 0, 0),
         "upper_arm.R": (-44, 0, -5), "forearm.R": (72, 0, 0), "upper_arm.L": (40, 0, 5), "forearm.L": (62, 0, 0),
         "spine": (9, 0, 3), "chest": (5, 0, -8), "head": (-8, 0, 4), "pelvis": (3, 0, 0)},
        {"thigh.R": (14, 0, 0), "shin.R": (-16, 0, 0), "foot.R": (0, 0, 0), "thigh.L": (-16, 0, 0), "shin.L": (-92, 0, 0), "foot.L": (28, 0, 0),
         "upper_arm.R": (-10, 0, -5), "forearm.R": (66, 0, 0), "upper_arm.L": (8, 0, 5), "forearm.L": (70, 0, 0),
         "spine": (9, 0, 0), "chest": (5, 0, 0), "head": (-8, 0, 0), "pelvis": (3, 0, 0)},
        {"thigh.R": (-36, 0, 0), "shin.R": (-68, 0, 0), "foot.R": (20, 0, 0), "thigh.L": (48, 0, 0), "shin.L": (-22, 0, 0), "foot.L": (-12, 0, 0),
         "upper_arm.R": (40, 0, -5), "forearm.R": (62, 0, 0), "upper_arm.L": (-44, 0, 5), "forearm.L": (72, 0, 0),
         "spine": (9, 0, -3), "chest": (5, 0, 8), "head": (-8, 0, -4), "pelvis": (3, 0, 0)},
        {"thigh.R": (-16, 0, 0), "shin.R": (-92, 0, 0), "foot.R": (28, 0, 0), "thigh.L": (14, 0, 0), "shin.L": (-16, 0, 0), "foot.L": (0, 0, 0),
         "upper_arm.R": (8, 0, -5), "forearm.R": (70, 0, 0), "upper_arm.L": (-10, 0, 5), "forearm.L": (66, 0, 0),
         "spine": (9, 0, 0), "chest": (5, 0, 0), "head": (-8, 0, 0), "pelvis": (3, 0, 0)},
        {"thigh.R": (48, 0, 0), "shin.R": (-22, 0, 0), "foot.R": (-12, 0, 0), "thigh.L": (-36, 0, 0), "shin.L": (-68, 0, 0), "foot.L": (20, 0, 0),
         "upper_arm.R": (-44, 0, -5), "forearm.R": (72, 0, 0), "upper_arm.L": (40, 0, 5), "forearm.L": (62, 0, 0),
         "spine": (9, 0, 3), "chest": (5, 0, -8), "head": (-8, 0, 4), "pelvis": (3, 0, 0)},
    ]
    make_action(arm, "Run", f, p, _loc(f, [0.0, 0.055, 0.0, 0.055, 0.0]))

    # Crouch idle breathing (2.7 s loop, lowered root)
    f = [1, 23, 46, 68, 81]
    base = {"thigh.R": (58, 0, 4), "shin.R": (-96, 0, 0), "foot.R": (36, 0, 0), "thigh.L": (58, 0, -4), "shin.L": (-96, 0, 0), "foot.L": (36, 0, 0),
            "spine": (18, 0, 0), "chest": (8, 0, 0), "head": (-14, 0, 0), "upper_arm.R": (22, 0, -4), "upper_arm.L": (22, 0, 4),
            "forearm.R": (36, 0, 0), "forearm.L": (36, 0, 0), "pelvis": (10, 0, 0)}
    p = []
    for k, br in enumerate([0.0, 1.6, 0.6, -1.0, 0.0]):
        d = dict(base)
        d["chest"] = (8 + br, 0, 0)
        d["head"] = (-14 - br * 0.5, 0, 0)
        p.append(d)
    make_action(arm, "Crouch", f, p, _loc(f, [-0.31, -0.305, -0.30, -0.305, -0.31]))

    # Turn in place (weight shift + torso twist)
    f = [1, 11, 21, 31, 41]
    p = [
        {"chest": (0, 0, 0), "spine": (0, 0, 0), "head": (0, 0, 0), "pelvis": (0, 0, 0), "thigh.R": (4, 0, 0), "thigh.L": (-4, 0, 0)},
        {"chest": (0, 28, 8), "spine": (0, 12, 4), "head": (0, 34, 0), "pelvis": (0, 8, -3), "thigh.R": (12, 0, 5), "thigh.L": (-10, 0, 0), "shin.R": (-10, 0, 0)},
        {"chest": (0, 10, 0), "spine": (0, 4, 0), "head": (0, 8, 0), "pelvis": (0, 0, 0), "thigh.R": (0, 0, 0), "thigh.L": (0, 0, 0)},
        {"chest": (0, -30, -8), "spine": (0, -12, -4), "head": (0, -36, 0), "pelvis": (0, -8, 3), "thigh.R": (-10, 0, 0), "thigh.L": (12, 0, -5), "shin.L": (-10, 0, 0)},
        {"chest": (0, 0, 0), "spine": (0, 0, 0), "head": (0, 0, 0), "pelvis": (0, 0, 0), "thigh.R": (4, 0, 0), "thigh.L": (-4, 0, 0)},
    ]
    make_action(arm, "Turn", f, p)

    # Look around
    f = [1, 21, 41, 61, 81, 101]
    p = [
        {"head": (0, 0, 0), "neck": (0, 0, 0), "chest": (0, 0, 0)},
        {"head": (-3, 38, 0), "neck": (0, 12, 0), "chest": (0, 7, 0), "upper_arm.R": (4, 0, 0)},
        {"head": (2, 8, 0), "neck": (0, 3, 0), "chest": (0, 0, 0)},
        {"head": (-5, -40, 0), "neck": (0, -12, 0), "chest": (0, -7, 0), "upper_arm.L": (4, 0, 0)},
        {"head": (6, -4, 0), "neck": (0, 0, 0), "chest": (0, 0, 0)},
        {"head": (0, 0, 0), "neck": (0, 0, 0), "chest": (0, 0, 0)},
    ]
    make_action(arm, "LookAround", f, p)

    # Interact (reach forward with right hand, brace with left)
    f = [1, 13, 25, 34, 46]
    p = [
        {"upper_arm.R": (0, 0, 0), "forearm.R": (0, 0, 0), "hand.R": (0, 0, 0), "chest": (0, 0, 0), "spine": (0, 0, 0)},
        {"upper_arm.R": (58, 0, -12), "forearm.R": (42, 0, 0), "hand.R": (-12, 0, 0), "chest": (7, 0, -5), "spine": (5, 0, -2), "head": (-4, 4, 0), "upper_arm.L": (10, 0, 2)},
        {"upper_arm.R": (74, 0, -8), "forearm.R": (22, 0, 0), "hand.R": (-22, 0, 0), "chest": (11, 0, -7), "spine": (7, 0, -3), "head": (-6, 5, 0), "upper_arm.L": (16, 0, 2), "forearm.L": (22, 0, 0)},
        {"upper_arm.R": (66, 0, -10), "forearm.R": (34, 0, 0), "hand.R": (-8, 0, 0), "chest": (8, 0, -5), "spine": (5, 0, -2), "head": (-4, 4, 0), "upper_arm.L": (10, 0, 2)},
        {"upper_arm.R": (0, 0, 0), "forearm.R": (0, 0, 0), "hand.R": (0, 0, 0), "chest": (0, 0, 0), "spine": (0, 0, 0)},
    ]
    make_action(arm, "Interact", f, p)

    # Door opening (push with left hand, hold, release)
    f = [1, 15, 31, 47, 61]
    p = [
        {"upper_arm.L": (0, 0, 0), "forearm.L": (0, 0, 0), "hand.L": (0, 0, 0), "chest": (0, 0, 0)},
        {"upper_arm.L": (66, 0, 10), "forearm.L": (34, 0, 0), "hand.L": (-10, 0, 0), "chest": (8, 0, 6), "spine": (5, 0, 2), "thigh.R": (16, 0, 0), "shin.R": (-22, 0, 0), "thigh.L": (-9, 0, 0), "shin.L": (-8, 0, 0)},
        {"upper_arm.L": (82, 0, 5), "forearm.L": (10, 0, 0), "hand.L": (-16, 0, 0), "chest": (14, 0, 7), "spine": (8, 0, 3), "head": (-6, 0, 0), "thigh.R": (24, 0, 0), "shin.R": (-32, 0, 0), "thigh.L": (-12, 0, 0), "shin.L": (-8, 0, 0)},
        {"upper_arm.L": (50, 0, 9), "forearm.L": (28, 0, 0), "hand.L": (-6, 0, 0), "chest": (6, 0, 4), "spine": (3, 0, 1), "thigh.R": (8, 0, 0), "shin.R": (-10, 0, 0)},
        {"upper_arm.L": (0, 0, 0), "forearm.L": (0, 0, 0), "hand.L": (0, 0, 0), "chest": (0, 0, 0)},
    ]
    make_action(arm, "DoorOpen", f, p)

    # Flashlight raised / steady / lowered
    f = [1, 13, 25, 37, 49]
    p = [
        {"upper_arm.R": (0, 0, 0), "forearm.R": (0, 0, 0), "hand.R": (0, 0, 0)},
        {"upper_arm.R": (40, 0, -10), "forearm.R": (60, 0, 0), "hand.R": (-14, 0, 8), "chest": (2, 0, -3)},
        {"upper_arm.R": (55, 0, -14), "forearm.R": (74, 0, 0), "hand.R": (-20, 0, 12), "chest": (3, 0, -4), "head": (-2, -3, 0)},
        {"upper_arm.R": (52, 0, -13), "forearm.R": (70, 0, 0), "hand.R": (-18, 0, 11), "chest": (2, 0, -3), "head": (-1, -2, 0)},
        {"upper_arm.R": (0, 0, 0), "forearm.R": (0, 0, 0), "hand.R": (0, 0, 0)},
    ]
    make_action(arm, "Flashlight", f, p)


def export_glb(path, arm, mesh):
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True,
        export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True,
        export_frame_range=False, export_nla_strips=False, export_bake_animation=False,
        export_apply=False, export_yup=True, export_texcoords=True, export_normals=True,
        export_materials='EXPORT', export_image_format='AUTO', export_skins=True,
        export_def_bones=False, export_optimize_animation_size=True, export_anim_single_armature=True,
    )
    print("[EXPORT]", path, os.path.getsize(path))


# ----------------------------------------------------------------------------- first-person arms
def build_fp_arms():
    global ARMATURE
    reset_scene()
    MATS.clear()
    build_textures()
    make_materials()

    # Blender axes here: camera at origin looks along +Y; +X is screen right; +Z is screen up.
    bones = [
        ("fp_root", (0, 0, 0), (0, 0.12, 0), None),
        ("arm_r", (0.40, 0.0, -0.48), (0.23, 0.38, -0.225), "fp_root"),
        ("hand_r", (0.23, 0.38, -0.225), (0.22, 0.56, -0.215), "arm_r"),
        ("arm_l", (-0.40, 0.0, -0.50), (-0.25, 0.38, -0.285), "fp_root"),
        ("hand_l", (-0.25, 0.38, -0.285), (-0.24, 0.54, -0.275), "arm_l"),
    ]
    arm = armature_object("FPArmsRig", bones)
    ARMATURE = arm
    parts = []

    def P(*args, **kw):
        parts.append(sphere(*args, **kw))

    # ---- right arm (screen right, holds flashlight pointing forward +Y)
    r_elbow = (0.41, 0.005, -0.49)
    r_wrist = (0.245, 0.335, -0.245)
    parts.append(sphere("r_elbow", r_elbow, (0.085, 0.085, 0.085), "M_Jacket", "arm_r", 20, 10))
    parts.append(limb("r_forearm_sleeve", r_elbow, r_wrist, 0.083, 0.062, "M_Jacket", "arm_r", verts=22))
    # wrinkles on sleeve
    for k, t in enumerate((0.28, 0.46, 0.63)):
        pos = Vector(r_elbow).lerp(Vector(r_wrist), t)
        parts.append(torus("r_wrinkle_%d" % k, pos, 0.079 - 0.006 * k, 0.010, "M_JacketTrim", "arm_r", rot=(math.radians(72), 0, math.radians(-22))))
    parts.append(torus("r_cuff", (0.25, 0.315, -0.251), 0.066, 0.017, "M_JacketTrim", "arm_r", rot=(math.radians(74), 0, math.radians(-24))))
    parts.append(box("r_cuff_strap", (0.287, 0.30, -0.213), (0.03, 0.09, 0.018), "M_Leather", "arm_r", rot=(0.2, 0.2, -0.35), bevel=0.008))
    # right glove/palm gripping the torch from below-left
    P("r_palm", (0.236, 0.39, -0.225), (0.044, 0.060, 0.045), "M_Glove", "hand_r", 20, 10)
    P("r_thumb", (0.198, 0.405, -0.185), (0.022, 0.050, 0.022), "M_GloveTip", "hand_r", 16, 8)
    P("r_thumb_tip", (0.19, 0.445, -0.178), (0.020, 0.030, 0.020), "M_Glove", "hand_r", 14, 7)
    for fi in range(4):
        # fingers wrap across the top of the flashlight body
        y = 0.355 + fi * 0.032
        parts.append(limb("r_finger_%d" % fi, (0.268, y, -0.18), (0.238, y + 0.025, -0.148), 0.017, 0.014, "M_Glove", "hand_r", verts=12))
        parts.append(sphere("r_knuckle_%d" % fi, (0.268, y, -0.178), (0.019, 0.020, 0.018), "M_GloveTip", "hand_r", 12, 6))
        parts.append(limb("r_fingertip_%d" % fi, (0.238, y + 0.025, -0.148), (0.212, y + 0.032, -0.168), 0.014, 0.012, "M_Glove", "hand_r", verts=12))
    # flashlight body: from tail near camera to lens forward
    fx, fz = 0.222, -0.185
    parts.append(disc("fp_fl_body", (fx, 0.48, fz), 0.030, 0.25, "M_DarkMetal", "hand_r", axis='Y', vertices=24))
    parts.append(disc("fp_fl_tail", (fx, 0.345, fz), 0.034, 0.035, "M_Rubber", "hand_r", axis='Y', vertices=24))
    parts.append(disc("fp_fl_collar", (fx, 0.595, fz), 0.036, 0.025, "M_Metal", "hand_r", axis='Y', vertices=24))
    parts.append(limb("fp_fl_head", (fx, 0.602, fz), (fx, 0.655, fz), 0.036, 0.054, "M_Metal", "hand_r", verts=24))
    parts.append(torus("fp_fl_bezel", (fx, 0.66, fz), 0.055, 0.008, "M_DarkMetal", "hand_r", rot=(math.pi / 2, 0, 0)))
    parts.append(disc("fp_fl_lens", (fx, 0.663, fz), 0.048, 0.008, "M_Lens", "hand_r", axis='Y', vertices=24))
    # knurled rings along the torch body
    for k in range(5):
        parts.append(torus("fp_fl_ring_%d" % k, (fx, 0.40 + k * 0.038, fz), 0.0315, 0.004, "M_DarkMetal", "hand_r", rot=(math.pi / 2, 0, 0)))
    parts.append(box("fp_fl_switch", (fx + 0.012, 0.50, fz + 0.033), (0.02, 0.05, 0.014), "M_Accent", "hand_r", bevel=0.005))
    # lanyard loop
    parts.append(torus("fp_fl_lanyard", (fx - 0.04, 0.36, fz - 0.005), 0.025, 0.005, "M_Leather", "hand_r", rot=(math.pi / 2, 0, 0)))

    # ---- left arm (screen left, relaxed, slightly cupped, ready to interact)
    l_elbow = (-0.42, 0.005, -0.51)
    l_wrist = (-0.262, 0.335, -0.305)
    parts.append(sphere("l_elbow", l_elbow, (0.085, 0.085, 0.085), "M_Jacket", "arm_l", 20, 10))
    parts.append(limb("l_forearm_sleeve", l_elbow, l_wrist, 0.083, 0.062, "M_Jacket", "arm_l", verts=22))
    for k, t in enumerate((0.28, 0.46, 0.63)):
        pos = Vector(l_elbow).lerp(Vector(l_wrist), t)
        parts.append(torus("l_wrinkle_%d" % k, pos, 0.079 - 0.006 * k, 0.010, "M_JacketTrim", "arm_l", rot=(math.radians(74), 0, math.radians(24))))
    parts.append(torus("l_cuff", (-0.268, 0.315, -0.309), 0.066, 0.017, "M_JacketTrim", "arm_l", rot=(math.radians(74), 0, math.radians(24))))
    parts.append(box("l_cuff_strap", (-0.303, 0.30, -0.268), (0.03, 0.09, 0.018), "M_Leather", "arm_l", rot=(0.2, -0.2, 0.35), bevel=0.008))
    # left hand: open, fingers half-curled, palm angled up/inward
    P("l_palm", (-0.242, 0.39, -0.292), (0.048, 0.062, 0.028), "M_Glove", "hand_l", 20, 10)
    P("l_palm_back", (-0.245, 0.40, -0.267), (0.046, 0.056, 0.020), "M_GloveTip", "hand_l", 18, 9)
    P("l_thumb", (-0.20, 0.405, -0.285), (0.035, 0.022, 0.022), "M_Glove", "hand_l", 16, 8)
    P("l_thumb_tip", (-0.183, 0.435, -0.292), (0.028, 0.020, 0.019), "M_GloveTip", "hand_l", 14, 7)
    for fi in range(4):
        x = -0.28 + fi * 0.023
        base = (x, 0.445, -0.294)
        mid = (x + 0.005, 0.50, -0.30)
        tip = (x + 0.008, 0.535, -0.278)
        parts.append(limb("l_finger_%d" % fi, base, mid, 0.0145, 0.013, "M_Glove", "hand_l", verts=12))
        parts.append(sphere("l_knuckle_%d" % fi, base, (0.017, 0.018, 0.016), "M_GloveTip", "hand_l", 12, 6))
        parts.append(limb("l_fingertip_%d" % fi, mid, tip, 0.013, 0.011, "M_Glove", "hand_l", verts=12))
    # wristwatch on left cuff for character detail
    parts.append(torus("l_watch_band", (-0.272, 0.325, -0.31), 0.056, 0.012, "M_Leather", "arm_l", rot=(math.radians(74), 0, math.radians(24))))
    parts.append(box("l_watch_face", (-0.30, 0.33, -0.265), (0.045, 0.040, 0.014), "M_DarkMetal", "arm_l", rot=(0.2, -0.2, 0.35), bevel=0.006))
    parts.append(box("l_watch_glow", (-0.30, 0.332, -0.256), (0.028, 0.024, 0.004), "M_Lens", "arm_l", rot=(0.2, -0.2, 0.35)))

    mesh = join_and_bind("FP_Arms", parts, arm)
    tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    print("[FPARMS] parts=%d verts=%d tris=%d" % (len(parts), len(mesh.data.vertices), tris))

    # First-person actions (short, looped/procedural in game)
    f = [1, 23, 46, 68, 91]
    p = [
        {"arm_r": (0.0, 0.0, 0.0), "hand_r": (0, 0, 0), "arm_l": (0, 0, 0), "hand_l": (0, 0, 0)},
        {"arm_r": (0.8, 0.4, 0.4), "hand_r": (0.5, 0, 0.4), "arm_l": (-0.5, 0.2, 0.5), "hand_l": (0, 0.3, 0)},
        {"arm_r": (-0.5, -0.3, -0.3), "hand_r": (-0.4, 0, -0.3), "arm_l": (0.4, -0.2, -0.4), "hand_l": (0, -0.2, 0)},
        {"arm_r": (0.5, 0.2, 0.2), "hand_r": (0.2, 0, 0.2), "arm_l": (-0.3, 0.1, 0.3), "hand_l": (0, 0.2, 0)},
        {"arm_r": (0.0, 0.0, 0.0), "hand_r": (0, 0, 0), "arm_l": (0, 0, 0), "hand_l": (0, 0, 0)},
    ]
    locs = [{"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)}, {"arm_r": (0.004, 0, 0.008), "arm_l": (-0.004, 0, 0.006)},
            {"arm_r": (-0.004, 0, -0.008), "arm_l": (0.004, 0, -0.006)}, {"arm_r": (0.003, 0, 0.005), "arm_l": (-0.003, 0, 0.004)},
            {"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)}]
    make_action(arm, "FP_Idle", f, p, locs)

    f = [1, 7, 13, 19, 25]
    p = []
    locs = []
    for i in range(5):
        s = 1 if i % 2 == 0 else -1
        p.append({"arm_r": (1.8 * s, 0.6 * s, 0.8 * s), "hand_r": (1.2 * s, 0, 0.8 * s), "arm_l": (-2.6 * s, 0.8 * s, 1.2 * s), "hand_l": (0, 1.0 * s, 0)})
        locs.append({"arm_r": (0.006 * s, 0, 0.012 if i == 1 else (-0.012 if i == 3 else 0)),
                     "arm_l": (-0.009 * s, 0, 0.014 if i == 1 else (-0.014 if i == 3 else 0))})
    p[-1] = dict(p[0]); locs[-1] = dict(locs[0])
    make_action(arm, "FP_Walk", f, p, locs)

    f = [1, 5, 9, 13, 17]
    p = []
    locs = []
    for i in range(5):
        s = 1 if i % 2 == 0 else -1
        p.append({"arm_r": (4.0 * s, 1.2 * s, 1.8 * s), "hand_r": (2.4 * s, 0, 1.6 * s), "arm_l": (-5.0 * s, 1.6 * s, 2.5 * s), "hand_l": (0, 2.0 * s, 0)})
        locs.append({"arm_r": (0.012 * s, 0, 0.026 if i == 1 else (-0.026 if i == 3 else 0)),
                     "arm_l": (-0.016 * s, 0, 0.03 if i == 1 else (-0.03 if i == 3 else 0))})
    p[-1] = dict(p[0]); locs[-1] = dict(locs[0])
    make_action(arm, "FP_Run", f, p, locs)

    f = [1, 8, 16, 24, 34, 42]
    p = [
        {"arm_r": (0, 0, 0), "hand_r": (0, 0, 0), "arm_l": (0, 0, 0), "hand_l": (0, 0, 0)},
        {"arm_r": (-2, 0, -1.5), "hand_r": (0, -3, 0), "arm_l": (10, -5, -8), "hand_l": (-8, -12, 0)},
        {"arm_r": (-3, 0, -2.5), "hand_r": (0, -6, 0), "arm_l": (22, -10, -14), "hand_l": (-16, -24, 0)},
        {"arm_r": (-3, 0, -2.0), "hand_r": (0, -5, 0), "arm_l": (15, -7, -10), "hand_l": (-10, -15, 0)},
        {"arm_r": (-1, 0, -0.5), "hand_r": (0, -2, 0), "arm_l": (4, -2, -3), "hand_l": (-3, -4, 0)},
        {"arm_r": (0, 0, 0), "hand_r": (0, 0, 0), "arm_l": (0, 0, 0), "hand_l": (0, 0, 0)},
    ]
    locs = [{"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)}, {"arm_r": (0, 0, 0), "arm_l": (0.02, 0.02, -0.01)},
            {"arm_r": (0, 0, 0), "arm_l": (0.045, 0.06, 0.02)}, {"arm_r": (0, 0, 0), "arm_l": (0.035, 0.045, 0.01)},
            {"arm_r": (0, 0, 0), "arm_l": (0.01, 0.01, 0)}, {"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)}]
    make_action(arm, "FP_Interact", f, p, locs)

    f = [1, 7, 13, 19, 25]
    p = [
        {"arm_r": (0, 0, 0), "hand_r": (0, 0, 0), "arm_l": (0, 0, 0)},
        {"arm_r": (7, 0, -3), "hand_r": (-7, 0, 4), "arm_l": (0, 0, 0)},
        {"arm_r": (11, 0, -5), "hand_r": (-11, 0, 7), "arm_l": (0, 0, 0)},
        {"arm_r": (7, 0, -3), "hand_r": (-7, 0, 4), "arm_l": (0, 0, 0)},
        {"arm_r": (0, 0, 0), "hand_r": (0, 0, 0), "arm_l": (0, 0, 0)},
    ]
    locs = [{"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)}, {"arm_r": (0, -0.012, 0.02), "arm_l": (0, 0, 0)},
            {"arm_r": (0, -0.022, 0.035), "arm_l": (0, 0, 0)}, {"arm_r": (0, -0.012, 0.02), "arm_l": (0, 0, 0)},
            {"arm_r": (0, 0, 0), "arm_l": (0, 0, 0)}]
    make_action(arm, "FP_Flashlight", f, p, locs)

    export_glb(os.path.join(OUT, "fp_arms.glb"), arm, mesh)


if __name__ == "__main__":
    build_protagonist()
    build_fp_arms()
    print("[DONE] protagonist + fp_arms written to", OUT)
