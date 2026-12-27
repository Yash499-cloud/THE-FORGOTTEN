"""Generate the Godot 4.8 material table from the existing Unity-era material map.

Input : exports/unity/urp_material_map.json  (albedo + normal + PBR scalars)
Output: godot/THE_FORGOTTEN/Settings/material_map_godot.json

Nothing in the source map is changed. Values are re-expressed for Godot
StandardMaterial3D (roughness = 1 - smoothness, roughness texture derived from
the albedo at build time, emission energy, transparency, culling).
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "exports", "unity", "urp_material_map.json")
DST = os.path.join(ROOT, "godot", "THE_FORGOTTEN", "Settings", "material_map_godot.json")

# Gentle realism tuning on top of the source scalars (kept close to source).
ROUGH_BIAS = {"M_concrete": 1.08, "M_metal": 0.92, "M_rust": 1.15, "M_tile": 1.0,
              "M_wet": 0.7, "M_glass": 0.9, "M_water": 0.9, "U_steel": 0.9,
              "U_glass": 0.9, "U_stain": 0.9}
METAL_OVERRIDE = {}


def clamp(v, a, b):
    return max(a, min(b, v))


def main():
    data = json.load(open(SRC))
    out = {"source": "exports/unity/urp_material_map.json",
           "note": "Godot 4.8 StandardMaterial3D table. roughness = clamp((1 - smoothness) * bias). "
                   "roughness_map = derived '<name>_R.png' (see tools/make_godot_roughness.py).",
           "materials": {}}
    for m in data["materials"]:
        n = m["name"]
        ns = 1.0 - float(m.get("smoothness", 0.25))
        rough = clamp(ns * ROUGH_BIAS.get(n, 1.0), 0.04, 0.97)
        base = m.get("base_map")
        nrm = m.get("normal_map")
        rmap = None
        if base:
            rmap = base.replace("_D.png", "_R.png")
        e = m.get("emission_color") or [0, 0, 0]
        e_int = float(m.get("emission_intensity", 0.0))
        out["materials"][n] = {
            "albedo": base,
            "normal": nrm,
            "roughness_map": rmap,
            "base_color": m.get("base_color", [1, 1, 1, 1]),
            "metallic": METAL_OVERRIDE.get(n, float(m.get("metallic", 0.0))),
            "roughness": round(rough, 3),
            "emission": e,
            "emission_energy": e_int,
            "transparent": bool(m.get("transparent", False)),
            "alpha": float(m.get("alpha", 1.0)),
            "double_sided": bool(m.get("double_sided", False)),
            "family": m.get("family", "base"),
        }
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    json.dump(out, open(DST, "w"), indent=1)
    print("wrote", DST, len(out["materials"]), "materials")


if __name__ == "__main__":
    main()
