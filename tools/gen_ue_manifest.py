import json, os, hashlib, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def sha256(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()

def size(p): return os.path.getsize(p)

def ue_folder(rel):
    r = rel.lower().replace("\\","/")
    if "assets_fbx_lod" in r:
        if "/lod1/" in r: return "/Game/TheForgotten/Assets/LOD1"
        if "/lod2/" in r: return "/Game/TheForgotten/Assets/LOD2"
        return "/Game/TheForgotten/Assets/LOD"
    if "assets_fbx" in r:
        if "upgraded" in r: return "/Game/TheForgotten/Assets/Upgraded"
        return "/Game/TheForgotten/Assets"
    if "collision" in r:
        if "upgraded" in r: return "/Game/TheForgotten/Collision/Upgraded"
        return "/Game/TheForgotten/Collision"
    if "upgraded" in r:
        if "areas" in r: return "/Game/TheForgotten/Areas/Upgraded"
        if "connector" in r: return "/Game/TheForgotten/Connectors/Upgraded"
        return "/Game/TheForgotten/Upgraded"
    if "areas" in r: return "/Game/TheForgotten/Areas"
    if "connector" in r: return "/Game/TheForgotten/Connectors"
    return "/Game/TheForgotten/Misc"

def source_blend(rel, fn):
    r = rel.lower().replace("\\","/")
    upgraded = "upgraded" in r
    blend_root = "exports/upgraded/blend" if upgraded else "exports/blend"
    name = fn[:-4]  # strip .fbx
    # collision
    if "collision" in r:
        # COL_Axx or COL_CHn...
        m = re.search(r"COL_(A\d+|CH\d+)", fn, re.I)
        if m:
            tag = m.group(1)
            if tag.startswith("A"):
                area = tag  # Axx
                # find blend file by area number
                # base blend name pattern Axx_*.blend
                blends_dir = os.path.join(ROOT, blend_root, "areas")
                if os.path.isdir(blends_dir):
                    for b in os.listdir(blends_dir):
                        if b.startswith(area + "_") and b.endswith(".blend"):
                            return os.path.join(blend_root, "areas", b)
            else:
                suffix = "_upgraded" if upgraded else ""
                cand = "CH{}_Connectors{}.blend".format(tag[2:], suffix)
                p = os.path.join(blend_root, "connectors", cand)
                if os.path.exists(os.path.join(ROOT, p)):
                    return p
                return os.path.join(blend_root, "connectors")
        return os.path.join(blend_root, "connectors")
    if "assets_fbx" in r:
        if upgraded:
            return os.path.join(blend_root, "ModularAssets_upgraded.blend")
        return os.path.join(blend_root, "ModularAssets.blend")
    if "areas" in r:
        # strip _upgraded
        base_name = name.replace("_upgraded", "")
        # area code Axx
        m = re.match(r"(A\d+)", base_name)
        if m:
            area = m.group(1)
            blends_dir = os.path.join(ROOT, blend_root, "areas")
            if os.path.isdir(blends_dir):
                for b in os.listdir(blends_dir):
                    if b.startswith(area + "_") and b.endswith(".blend"):
                        return os.path.join(blend_root, "areas", b)
        return os.path.join(blend_root, "areas")
    if "connector" in r:
        # CHn
        m = re.search(r"CH(\d+)", name, re.I)
        if m:
            n = m.group(1)
            suffix = "_upgraded" if upgraded else ""
            cand = "CH{}_Connectors{}.blend".format(n, suffix)
            p = os.path.join(blend_root, "connectors", cand)
            if os.path.exists(os.path.join(ROOT, p)):
                return p
        return os.path.join(blend_root, "connectors")
    return blend_root

entries = []
for base in ["exports/fbx", "exports/assets_fbx", "exports/assets_fbx_lod", "exports/upgraded/fbx", "exports/upgraded/assets_fbx", "exports/upgraded/assets_fbx_lod"]:
    fullbase = os.path.join(ROOT, base)
    if not os.path.isdir(fullbase): continue
    for dirpath,_,files in os.walk(fullbase):
        for fn in files:
            if not fn.lower().endswith(".fbx"): continue
            full = os.path.join(dirpath,fn)
            rel = os.path.relpath(full, ROOT)
            sb = source_blend(rel, fn)
            # verify source blend exists
            sb_full = os.path.join(ROOT, sb) if not os.path.isabs(sb) else sb
            src_exists = os.path.exists(sb_full) if isinstance(sb,str) and not sb.endswith(("areas","connectors")) else None
            entries.append({
                "asset_file": rel,
                "file_name": fn,
                "size_bytes": size(full),
                "sha256": sha256(full),
                "intended_ue_folder": ue_folder(rel),
                "source_blender": sb,
                "source_blend_exists": bool(src_exists) if src_exists is not None else "dir",
            })

manifest = {
    "project": "THE FORGOTTEN",
    "target_engine": "Unreal Engine 5.9",
    "generated": "2026-12-21",
    "note": "No UE5 import was performed. Intended folders and settings are recommendations. Verify scale/materials/collision on one asset first.",
    "units": "Blender source in metres; FBX export axis_forward=-Z, axis_up=Y, FBX_SCALE_UNITS. Keep Convert Scene Unit ON, Import Uniform Scale 1.0. Expected 4m wall = 400cm.",
    "total_fbx": len(entries),
    "entries": entries,
}
out = os.path.join(ROOT, "exports", "ue5_master_import_manifest.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out,"w") as f: json.dump(manifest, f, indent=2)
print("FBX entries:", len(entries))
# verify all source blends exist
missing = [e for e in entries if e["source_blend_exists"] is False]
print("entries with missing source blend:", len(missing))
if missing[:5]: print(missing[:5])