#!/usr/bin/env python3
"""Backup original source files into verified ZIP archives with a SHA256 manifest."""
import hashlib, json, os, zipfile, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "backups", "original_source_archive")
os.makedirs(OUT, exist_ok=True)

# Base (non-upgraded, non-dist) original sources. Upgraded outputs and dist/ are excluded.
EXCLUDE_DIRS = {"exports/upgraded", "dist", "backups", "__pycache__"}

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def collect(rel_root):
    """Collect files under rel_root (relative to ROOT), excluding EXCLUDE_DIRS."""
    files = []
    base = os.path.join(ROOT, rel_root) if rel_root else ROOT
    for dirpath, dirnames, filenames in os.walk(base):
        # prune
        rel_dir = os.path.relpath(dirpath, ROOT)
        pruned = []
        for d in dirnames:
            rel = os.path.join(rel_dir, d) if rel_dir != "." else d
            if rel in EXCLUDE_DIRS or rel.startswith("exports/upgraded") or rel.startswith("dist") or rel.startswith("backups") or rel == "textures/upgraded":
                continue
            pruned.append(d)
        dirnames[:] = pruned
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            if rel.startswith("exports/upgraded") or rel.startswith("dist") or rel.startswith("backups") or rel.startswith("textures/upgraded"):
                continue
            files.append(rel)
    return files

# Partition into logical archives
groups = {
    "original_sources_tools_layout_textures_docs": ["tools", "layout", "textures", "docs", "README.md"],
    "original_sources_exports_base": ["exports"],
}

manifest = {"created": datetime.datetime.utcnow().isoformat() + "Z",
            "root": ROOT, "archives": {}}

for arch_name, roots in groups.items():
    # collect files
    all_files = []
    for r in roots:
        if r == "README.md":
            all_files.append("README.md")
        else:
            all_files += collect(r)
    all_files = sorted(set(all_files))
    # filter: for exports group, exclude upgraded/dist already handled by collect; but exports/upgraded excluded via collect pruning? collect("exports") prunes upgraded. good.
    zip_path = os.path.join(OUT, arch_name + ".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in all_files:
            full = os.path.join(ROOT, rel)
            z.write(full, rel)
    # verify
    with zipfile.ZipFile(zip_path) as z:
        bad = z.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP corrupt: {bad}")
        n = len(z.namelist())
    # manifest entry
    entries = []
    for rel in all_files:
        full = os.path.join(ROOT, rel)
        entries.append({"path": rel, "size": os.path.getsize(full), "sha256": sha256_file(full)})
    manifest["archives"][arch_name + ".zip"] = {
        "file_count": len(all_files),
        "zip_size": os.path.getsize(zip_path),
        "zip_sha256": sha256_file(zip_path),
        "entries": entries,
    }
    print(f"{arch_name}.zip: {len(all_files)} files, {os.path.getsize(zip_path)} bytes, testzip OK")

# Write manifest
manifest_path = os.path.join(OUT, "ORIGINAL_SOURCE_MANIFEST.json")
with open(manifest_path, "w") as f:
    json.dump(manifest, f, indent=2)
print("Manifest written:", manifest_path)
print("Total files archived:", sum(v["file_count"] for v in manifest["archives"].values()))
