"""Derive per-texture roughness maps for Godot PBR materials.

Only albedo + normal maps exist in the project. This tool builds a grayscale
roughness map per albedo: base roughness (from material calibration) + albedo
luminance variation + fine multi-octave noise. Source textures are not changed.

Usage: python3 tools/make_godot_roughness.py <src_texture_dir> <dst_texture_dir> [<extra_src_dir> ...]
"""
import os
import sys

import numpy as np
from PIL import Image

# per-texture roughness centre (1 - smoothness of the matching M_* material)
CENTRE = {
    "T_concrete_D.png": 0.78, "T_metal_D.png": 0.70, "T_rust_D.png": 0.85,
    "T_tile_D.png": 0.74, "T_carpet_D.png": 0.92, "T_rubber_D.png": 0.72,
    "T_wet_D.png": 0.22, "T_nature_D.png": 0.88, "T_hazard_D.png": 0.60,
    "T_wood_D.png": 0.80, "T_water_D.png": 0.10, "T_glass_D.png": 0.06,
    "T_emissive_D.png": 0.35, "T_TrimSheet_D.png": 0.65,
    "T_ColorTrim_D.png": 0.55, "T_UI_Atlas.png": 0.55, "T_Stain_Atlas.png": 0.35,
}


def tile_noise(h, w, rng, octaves=(4, 16, 64)):
    acc = np.zeros((h, w), np.float32)
    for cells in octaves:
        g = rng.random((cells, cells)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += np.asarray(im, np.float32) / 255.0
    return acc / len(octaves)


def make(src, dst):
    im = Image.open(src).convert("RGB")
    arr = np.asarray(im, np.float32) / 255.0
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    h, w = lum.shape
    rng = np.random.default_rng(abs(hash(os.path.basename(src))) % (2 ** 32))
    noise = tile_noise(h, w, rng)
    centre = CENTRE.get(os.path.basename(src), 0.65)
    # darker = rougher (dust / oxidation), with gentle albedo contrast
    rough = centre + (0.5 - lum) * 0.45 + (noise - 0.5) * 0.16
    rough = np.clip(rough, 0.03, 0.98)
    out = Image.fromarray((rough * 255).astype(np.uint8), "L")
    out.save(dst)
    return dst, float(rough.mean())


def main():
    src_dir, dst_dir = sys.argv[1], sys.argv[2]
    extras = sys.argv[3:]
    os.makedirs(dst_dir, exist_ok=True)
    sources = []
    for d in [src_dir] + extras:
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.endswith(".png") and ("_D.png" in f or f in ("T_UI_Atlas.png", "T_Stain_Atlas.png")):
                    sources.append(os.path.join(d, f))
    n = 0
    for p in sources:
        base = os.path.basename(p)
        if base.endswith("_D.png"):
            dst = os.path.join(dst_dir, base.replace("_D.png", "_R.png"))
        else:
            dst = os.path.join(dst_dir, base.replace(".png", "_R.png"))
        if os.path.exists(dst):
            n += 1
            continue
        make(p, dst)
        n += 1
        print("rough:", os.path.basename(dst))
    print("done", n)


if __name__ == "__main__":
    main()
