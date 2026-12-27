#!/usr/bin/env python3
"""apply_lighting_v14.py - brighten THE FORGOTTEN (v1.4) without rebuilding scenes.

Run from the_forgotten/tools or with --root. Idempotent via Settings/lighting_profile.json.
"""
import argparse
import glob
import json
import os
import re
import sys

PROFILE_VERSION = "1.4.0"


def root_of(arg_root):
    return os.path.abspath(arg_root)


def fmt(x):
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    if s == "" or s == "-":
        s = "0"
    return s


def role_of(name):
    if name.startswith("L_") and name.endswith("_Moon"):
        return "moon"
    if name.startswith("L_"):
        return "source"
    if name.startswith("UPG_"):
        return "upg"
    if name.startswith("Fill"):
        return "fill"
    if name.startswith("Rim"):
        return "rim"
    if name.startswith("Emergency"):
        return "red"
    return "source"


def boost_scene(path, report):
    src = open(path).read()
    room_id = os.path.basename(path).split("_")[1] if "_" in os.path.basename(path) else ""
    # Match OmniLight3D node blocks.
    def repl_block(m):
        header = m.group("header")
        name = m.group("name")
        body = m.group("body")
        role = role_of(name)
        # capture current values
        def getv(key, default=None):
            mm = re.search(r'^' + re.escape(key) + r' = (.+)$', body, re.M)
            return mm.group(1).strip() if mm else default

        energy = float(getv("light_energy", "1.0"))
        rng = getv("omni_range", None)
        atten = float(getv("omni_attenuation", "1.6"))

        if role == "source":
            ne = energy * 1.32
            nr = (float(rng) if rng else 7.0) * 1.15
            na = 1.35
            nr = min(max(nr, 6.9), 27.6)
        elif role == "moon":
            ne = energy * 2.20
            nr = (float(rng) if rng else 19.0) * 1.15
            na = 1.30
            nr = min(max(nr, 19.0), 24.0)
        elif role == "upg":
            ne = energy * 1.30
            base_r = float(rng) if rng else 6.5
            nr = base_r * 1.15
            na = 1.40
            nr = min(max(nr, 5.75), 24.0)
        elif role == "fill":
            ne = energy * 1.55
            nr = (float(rng) if rng else 34.0) * 1.20
            na = 0.95
            nr = min(max(nr, 8.5), 42.0)
        elif role == "rim":
            ne = energy * 1.45
            nr = (float(rng) if rng else 26.0) * 1.15
            na = 1.25
            nr = min(max(nr, 8.0), 30.0)
        elif role == "red":
            ne = energy * 1.10
            nr = float(rng) if rng else 7.0
            na = 1.45
            nr = min(max(nr, 5.5), 7.5)
        else:
            ne = energy * 1.30
            nr = (float(rng) if rng else 7.0) * 1.12
            na = 1.40
            nr = min(max(nr, 6.0), 24.0)

        # Replace or add properties in body.
        new_body = body
        # light_energy
        if re.search(r'^light_energy = .+$', new_body, re.M):
            new_body = re.sub(r'^light_energy = .+$', f'light_energy = {fmt(ne)}', new_body, flags=re.M)
        else:
            new_body = new_body.rstrip("\n") + f"\nlight_energy = {fmt(ne)}\n"
        # omni_range
        if rng is None:
            # add after omni_attenuation line if present else append
            if re.search(r'^omni_attenuation = .+$', new_body, re.M):
                new_body = re.sub(r'^(omni_attenuation = .+)$', r'\1\nomni_range = ' + fmt(nr), new_body, flags=re.M, count=1)
            else:
                new_body = new_body.rstrip("\n") + f"\nomni_range = {fmt(nr)}\n"
        else:
            if re.search(r'^omni_range = .+$', new_body, re.M):
                new_body = re.sub(r'^omni_range = .+$', f'omni_range = {fmt(nr)}', new_body, flags=re.M)
            else:
                new_body = new_body.rstrip("\n") + f"\nomni_range = {fmt(nr)}\n"
        # omni_attenuation
        if re.search(r'^omni_attenuation = .+$', new_body, re.M):
            new_body = re.sub(r'^omni_attenuation = .+$', f'omni_attenuation = {fmt(na)}', new_body, flags=re.M)
        else:
            new_body = new_body.rstrip("\n") + f"\nomni_attenuation = {fmt(na)}\n"

        report["roles"][role] = report["roles"].get(role, 0) + 1
        report["energy_before"][role] = report["energy_before"].get(role, 0.0) + energy
        report["energy_after"][role] = report["energy_after"].get(role, 0.0) + ne
        return header + new_body

    new_text, n = re.subn(
        r'(?P<header>\[node name="(?P<name>[^"]+)" type="OmniLight3D" parent="Lighting"\]\n)(?P<body>(?:[^\[\n][^\n]*\n)*)',
        repl_block,
        src,
    )
    if n == 0:
        raise RuntimeError(f"no OmniLight3D nodes found in {path}")
    # Save scene.
    with open(path, "w") as fh:
        fh.write(new_text)
    report["scenes"] += 1
    report["lights"] += n


def boost_env(path, report):
    src = open(path).read()

    def color_mul(m):
        r = float(m.group(1)); g = float(m.group(2)); b = float(m.group(3))
        nr = min(r * 1.5, 0.36); ng = min(g * 1.5, 0.36); nb = min(b * 1.5, 0.36)
        return f'ambient_light_color = Color({fmt(nr)}, {fmt(ng)}, {fmt(nb)}, 1)'

    src2 = re.sub(r'ambient_light_color = Color\(([^,]+), ([^,]+), ([^,]+), 1\)',
                  color_mul, src)
    # ambient_light_energy
    def mul_line(key, factor, clamp=None):
        nonlocal src2
        def repl(m):
            v = float(m.group(1))
            nv = v * factor
            if clamp is not None:
                nv = min(nv, clamp)
            return f'{key} = {fmt(nv)}'
        src2 = re.sub(r'^' + re.escape(key) + r' = (.+)$', repl, src2, flags=re.M)

    mul_line("ambient_light_energy", 1.25)
    mul_line("tonemap_exposure", 1.12)
    mul_line("fog_density", 0.72)
    mul_line("fog_light_energy", 1.20)
    mul_line("adjustment_contrast", 0.945)

    # add adjustment_brightness if missing
    if "adjustment_brightness" not in src2:
        src2 = src2.replace("adjustment_contrast =", "adjustment_brightness = 1.05\nadjustment_contrast =", 1)

    # track
    def grab(key):
        mm = re.search(r'^' + re.escape(key) + r' = (.+)$', src2, re.M)
        return mm.group(1).strip() if mm else None

    report["envs"] += 1
    report["env_ambient_energy_sum"] += float(grab("ambient_light_energy"))
    report["env_exposure_sum"] += float(grab("tonemap_exposure"))
    report["env_fog_density_sum"] += float(grab("fog_density"))

    with open(path, "w") as fh:
        fh.write(src2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.join(os.path.dirname(__file__), "..", "godot", "THE_FORGOTTEN"))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    root = root_of(args.root)
    proj = os.path.join(root, "project.godot")
    if not os.path.exists(proj):
        print("ERROR: project not found:", root)
        sys.exit(1)

    profile_path = os.path.join(root, "Settings", "lighting_profile.json")
    if os.path.exists(profile_path) and not args.force:
        try:
            prof = json.load(open(profile_path))
            if prof.get("version") == PROFILE_VERSION:
                print("Already applied (version %s). Use --force to re-run." % PROFILE_VERSION)
                sys.exit(0)
        except Exception:
            pass

    report = {
        "version": PROFILE_VERSION,
        "scenes": 0,
        "lights": 0,
        "envs": 0,
        "roles": {},
        "energy_before": {},
        "energy_after": {},
        "env_ambient_energy_sum": 0.0,
        "env_exposure_sum": 0.0,
        "env_fog_density_sum": 0.0,
    }

    scene_glob = os.path.join(root, "Scenes", "**", "*.tscn")
    for path in sorted(glob.glob(scene_glob, recursive=True)):
        # only room scenes that contain a Lighting node with OmniLights
        try:
            boost_scene(path, report)
        except Exception as e:
            print("SKIP (no lighting nodes?):", path, "->", e)

    env_dir = os.path.join(root, "Assets", "Lighting")
    for path in sorted(glob.glob(os.path.join(env_dir, "*_Environment.tres"))):
        boost_env(path, report)

    # write profile marker
    os.makedirs(os.path.dirname(profile_path), exist_ok=True)
    with open(profile_path, "w") as fh:
        json.dump({"version": PROFILE_VERSION, "scenes": report["scenes"], "lights": report["lights"], "envs": report["envs"]}, fh, indent=2)

    # report
    out_dir = os.path.join(os.path.dirname(root), "..", "docs", "qa_logs", "v1.4.0")
    os.makedirs(out_dir, exist_ok=True)
    report_path = os.path.join(out_dir, "lighting_report.json")
    with open(report_path, "w") as fh:
        json.dump(report, fh, indent=2)

    print("v1.4 lighting applied: scenes=%d lights=%d envs=%d" % (report["scenes"], report["lights"], report["envs"]))
    print("roles:", report["roles"])
    for r in report["roles"]:
        print("  %s: before=%.2f after=%.2f" % (r, report["energy_before"].get(r, 0.0), report["energy_after"].get(r, 0.0)))
    print("env ambient_energy avg=%.3f exposure avg=%.3f fog_density avg=%.5f" % (
        report["env_ambient_energy_sum"] / max(report["envs"], 1),
        report["env_exposure_sum"] / max(report["envs"], 1),
        report["env_fog_density_sum"] / max(report["envs"], 1)))
    print("report written:", report_path)


if __name__ == "__main__":
    main()
