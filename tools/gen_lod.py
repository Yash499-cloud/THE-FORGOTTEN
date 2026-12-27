"""Generate LOD1 (50%) and LOD2 (25%) variants for modular assets.

Run with Blender:
  blender -b -P tools/gen_lod.py -- --src exports/assets_fbx --out exports/assets_fbx_lod
"""
import bpy, os, glob, sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True
    return default

SRC = os.path.abspath(arg("--src", "exports/assets_fbx"))
OUT = os.path.abspath(arg("--out", "exports/assets_fbx_lod"))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0

os.makedirs(OUT, exist_ok=True)
files = sorted(glob.glob(os.path.join(SRC, "*.fbx")))
print("LOD source files:", len(files))
for lod, ratio in ((1, 0.5), (2, 0.25)):
    d = os.path.join(OUT, f"LOD{lod}")
    os.makedirs(d, exist_ok=True)
    for f in files:
        reset()
        bpy.ops.import_scene.fbx(filepath=f)
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        for o in meshes:
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            mod = o.modifiers.new("Decimate", "DECIMATE")
            mod.ratio = ratio
            mod.use_symmetry = False
            bpy.ops.object.modifier_apply(modifier=mod.name)
        base = os.path.splitext(os.path.basename(f))[0]
        outp = os.path.join(d, base + f"_LOD{lod}.fbx")
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.fbx(filepath=outp, use_selection=True, object_types={"MESH"},
            apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0, axis_forward="-Z", axis_up="Y",
            bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, path_mode="AUTO", embed_textures=False)
        print(f"[lod{lod}]", base, "->", os.path.basename(outp))
print("LOD_DONE")