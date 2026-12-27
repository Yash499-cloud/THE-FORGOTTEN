"""Pack deliverables into ZIP archives below 25 MB each."""
import os, sys, zipfile, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DIST = os.path.join(ROOT, "dist")
LIMIT = 22 * 1024 * 1024  # keep each archive under 25 MB
os.makedirs(DIST, exist_ok=True)

def add_dir(z, rel):
    base = os.path.join(ROOT, rel)
    if os.path.isfile(base):
        z.write(base, rel); return
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if d != "__pycache__"]
        for f in sorted(fn):
            p = os.path.join(dp, f)
            z.write(p, os.path.relpath(p, ROOT))

def write_group(name, rels):
    parts = []
    i = 1
    cur = None; cur_size = 0
    for rel in rels:
        base = os.path.join(ROOT, rel)
        files = []
        if os.path.isfile(base):
            files = [(base, rel)]
        else:
            for dp, dn, fn in os.walk(base):
                dn[:] = [d for d in dn if d != "__pycache__"]
                for f in sorted(fn):
                    p = os.path.join(dp, f)
                    files.append((p, os.path.relpath(p, ROOT)))
        for p, arc in files:
            sz = os.path.getsize(p)
            if cur is None or cur_size + sz > LIMIT:
                if cur is not None:
                    cur.close()
                fn = f"{name}.zip" if i == 1 and len(rels) == 1 else f"{name}_part{i:02d}.zip"
                cur = zipfile.ZipFile(os.path.join(DIST, fn), "w", zipfile.ZIP_DEFLATED, compresslevel=6)
                parts.append((fn, 0))
                cur_size = 0; i += 1
            cur.write(p, arc)
            cur_size += sz
            parts[-1] = (parts[-1][0], cur_size)
    if cur is not None:
        cur.close()
    return parts

GROUPS = [
    ("TF_01_layout_docs_tools_textures", ["README.md", "layout", "docs", "tools", "textures"]),
    ("TF_02_fbx_geometry_placement", ["exports/fbx", "exports/assets_fbx", "exports/assets_fbx_lod", "exports/placement", "exports/metrics"]),
    ("TF_03_blender_source_ch1_ch2_A01_A12", ["exports/blend/ModularAssets.blend"] + [f"exports/blend/areas/{a}" for a in sorted(os.path.basename(x) for x in glob.glob(os.path.join(ROOT, "exports/blend/areas/A0[1-9]_*.blend")) + glob.glob(os.path.join(ROOT, "exports/blend/areas/A1[0-2]_*.blend")))]),
    ("TF_04_blender_source_ch3_ch4_A13_A24", [f"exports/blend/areas/{a}" for a in sorted(os.path.basename(x) for x in glob.glob(os.path.join(ROOT, "exports/blend/areas/A1[3-9]_*.blend")) + glob.glob(os.path.join(ROOT, "exports/blend/areas/A2[0-4]_*.blend")))] + ["exports/blend/connectors"]),
    ("TF_05_screenshots", ["exports/renders"]),
]

if __name__ == "__main__":
    out = []
    for name, rels in GROUPS:
        rels = [r for r in rels if os.path.exists(os.path.join(ROOT, r))]
        if not rels:
            continue
        parts = write_group(name, rels)
        # rename single-file groups to plain name
        if len(parts) == 1 and parts[0][0] != name + ".zip":
            os.replace(os.path.join(DIST, parts[0][0]), os.path.join(DIST, name + ".zip"))
            parts = [(name + ".zip", parts[0][1])]
        out += parts
    for fn, sz in out:
        print(f"{fn}  {sz/1048576:.2f} MB (uncompressed)")
    tot = sum(os.path.getsize(os.path.join(DIST, fn)) for fn, _ in out)
    print("total archive bytes:", tot, f"({tot/1048576:.2f} MB), files:", len(out))
