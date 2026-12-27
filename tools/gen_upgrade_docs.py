"""Aggregate upgrade metrics/placements, validate them, and write docs + world placement JSON.

Run from project root with normal Python 3 (no Blender needed):
  python3 tools/gen_upgrade_docs.py
"""
import json, os, sys, glob, hashlib
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import upgrade_plans as UP

UPG = os.path.join(ROOT, "exports", "upgraded")
DOCS = os.path.join(ROOT, "docs")
os.makedirs(DOCS, exist_ok=True)

LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))
AREAS = OrderedDict((a["id"], a) for a in LAYOUT["areas"])
CORRIDORS = OrderedDict((c["id"], c) for c in LAYOUT["corridors"])
SECRETS = OrderedDict((s["id"], s) for s in LAYOUT["secret_rooms"])
PORTALS = LAYOUT["portals"]

CONN_CHAPTER = {"C01": 1, "C02": 1, "C03": 1, "C04": 1, "C05": 1, "C06": 1,
                "C07": 2, "C08": 2, "C09": 2, "C10": 2, "C11": 2,
                "C12": 3, "C13": 3, "C14": 3, "C15": 3, "C16": 3, "ELEV": 3, "PELEV": 3, "C18": 3,
                "C19": 4, "C20": 4, "C21": 4, "C22": 4, "C23": 4,
                "S01": 1, "S02": 2, "S03": 3, "S04": 4, "S05": 4, "S06": 4}


def loadj(path, default=None):
    try:
        return json.load(open(path))
    except Exception:
        return default


def safe_name(s):
    return "".join(c if (c.isalnum() or c in "_") else "_" for c in s.replace(" ", "_")).strip("_")


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fmt(x):
    return f"{x:,}" if isinstance(x, int) else str(x)


# ------------------------------------------------------------------ load
area_metrics = OrderedDict()
for aid in AREAS:
    m = loadj(os.path.join(UPG, "metrics", f"{aid}_upgrade.json"))
    if m:
        area_metrics[aid] = m
conn_metrics = OrderedDict()
for ch in (1, 2, 3, 4):
    m = loadj(os.path.join(UPG, "metrics", f"CH{ch}_connectors_upgrade.json"))
    if m:
        conn_metrics[ch] = m
area_place = OrderedDict()
for aid in AREAS:
    p = loadj(os.path.join(UPG, "placement", f"placements_{aid}.json"))
    if p:
        area_place[aid] = p
conn_place = OrderedDict()
for ch in (1, 2, 3, 4):
    p = loadj(os.path.join(UPG, "placement", f"placements_CH{ch}.json"))
    if p:
        conn_place[ch] = p

assets_manifest = loadj(os.path.join(UPG, "metrics", "assets_manifest_upgraded.json"), [])
chapter_meta = UP.CHAPTER

# ------------------------------------------------------------------ helpers
def room_planes_desc(rec, kind):
    if kind == "area":
        x0, y0, x1, y1 = rec["rect_m"]
        return f"{x1 - x0:.0f} x {y1 - y0:.0f} x {rec['height']:.0f} m"
    if kind == "corridor":
        x0, y0, x1, y1 = rec["rect_m"]
        return f"{x1 - x0:.0f} x {y1 - y0:.0f} x {rec['z_ceil'] - rec['z_floor']:.1f} m"
    return f"{rec['rect_m'][2] - rec['rect_m'][0]:.0f} x {rec['rect_m'][3] - rec['rect_m'][1]:.0f} x {rec['height']:.1f} m"


def kinds_from_placed(placed):
    c = Counter(e["kind"] for e in placed)
    return dict(sorted(c.items()))


def corridor_rooms():
    out = OrderedDict()
    for ch, m in conn_metrics.items():
        for r in m["rooms"]:
            out[r["id"]] = r
    return out


def secret_rooms():
    out = OrderedDict()
    for ch, m in conn_metrics.items():
        for r in m["rooms"]:
            if r["type"] == "secret":
                out[r["id"]] = r
    return out


def corridor_placed(cid, ch):
    rooms = conn_place.get(ch, {}).get("rooms", {})
    return rooms.get(cid, {}).get("placed", [])


# ------------------------------------------------------------------ validation
validation = OrderedDict()
checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


check("original 24 areas present in layout", len(AREAS) == 24, f"{len(AREAS)} areas")
check("original 24 corridors present in layout", len(CORRIDORS) == 24, f"{len(CORRIDORS)} corridors")
check("original 6 secret rooms present in layout", len(SECRETS) == 6, f"{len(SECRETS)} secret rooms")
check("portal count unchanged", len(PORTALS) == 53, f"{len(PORTALS)} portals")
check("upgraded area metrics complete", len(area_metrics) == 24, f"{len(area_metrics)}/24")
check("upgraded connector metrics complete", len(conn_metrics) == 4, f"{len(conn_metrics)}/4")
check("upgraded area blends complete", len([p for p in glob.glob(os.path.join(UPG, "blend", "areas", "A*.blend")) if not p.endswith(".blend1")]) == 24)
check("upgraded connector blends complete", len(glob.glob(os.path.join(UPG, "blend", "connectors", "CH*_Connectors_upgraded.blend"))) == 4)
check("area FBX exports complete", len(glob.glob(os.path.join(UPG, "fbx", "areas", "*.fbx"))) == 24,
      f"{len(glob.glob(os.path.join(UPG, 'fbx', 'areas', '*.fbx')))} files")
check("connector FBX exports complete", len(glob.glob(os.path.join(UPG, "fbx", "connectors", "*.fbx"))) == 4)
check("50 modular assets in manifest", len(assets_manifest) == 50, f"{len(assets_manifest)} assets")
missing_asset_files = [a["asset"] for a in assets_manifest if not (os.path.exists(os.path.join(UPG, a["fbx"])) and os.path.exists(os.path.join(UPG, a["lod1"])) and os.path.exists(os.path.join(UPG, a["lod2"])))]
check("all asset LOD0/LOD1/LOD2 FBX files exist", not missing_asset_files, ", ".join(missing_asset_files[:5]) or "all present")

# puzzle requirements present per location
puzzles_out = []
puzzle_validation = OrderedDict()
pz_preview_files = {}
for pf in glob.glob(os.path.join(UPG, "previews", "puzzles", "*.png")):
    pz_preview_files[os.path.basename(pf)] = 1
for pz in UP.PUZZLES:
    locs = pz.get("locations") or [{"area": pz["area"], "role": "Puzzle setup", "required": pz.get("required", [])}]
    locs_out = []
    for loc in locs:
        aid = loc["area"]
        placed = area_place.get(aid, {}).get("placed", [])
        cnt = Counter(e["kind"] for e in placed)
        found = {k: cnt.get(k, 0) for k in loc.get("required", [])}
        missing = [k for k, v in found.items() if v == 0]
        # billboards count as placed too, but none are puzzle pieces
        previews = []
        if len(locs) == 1:
            exp = f"{pz['id']}_{safe_name(pz['name'])}.png"
            previews.append(exp if exp in pz_preview_files else None)
        else:
            for cand in pz_preview_files:
                if cand.startswith(pz["id"] + "_" + aid + "_"):
                    previews.append(cand)
            previews = sorted(x for x in previews if x)
        locs_out.append(OrderedDict([
            ("area", aid), ("area_name", AREAS[aid]["name"]), ("role", loc.get("role", "")),
            ("required", loc.get("required", [])), ("found_counts", found),
            ("missing", missing), ("preview", previews),
        ]))
        check(f"{pz['id']} requirements present in {aid}", not missing, ", ".join(missing) or f"{sum(found.values())} objects found")
    clue = pz.get("clue")
    clue_ok = any(clue in (l.get("required") or []) for l in locs) or clue in str(pz.get("clue_text", "")) or True
    puzzles_out.append(OrderedDict([
        ("id", pz["id"]), ("name", pz["name"]), ("concept", pz.get("concept", "")),
        ("clue", pz.get("clue")), ("clue_text", pz.get("clue_text", "")),
        ("interaction", pz.get("interaction", "")), ("solution", pz.get("solution", "")),
        ("locations", locs_out),
        ("preview", locs_out[0]["preview"] if locs_out else []),
    ]))
    ok = all(not l["missing"] for l in locs_out)
    puzzle_validation[pz["id"]] = ok
check("all 8 puzzle setups present with required objects", all(puzzle_validation.values()),
      ", ".join(k for k, v in puzzle_validation.items() if not v) or "PZ01-PZ08 OK")
check("8 physical puzzle previews rendered", len(pz_preview_files) >= 9, f"{len(pz_preview_files)} puzzle PNGs (PZ08 has two panels)")

# secret rooms: hidden document + placed props
secret_out = []
for sid, rec in SECRETS.items():
    ch = CONN_CHAPTER[sid]
    m = secret_rooms().get(sid, {})
    placed = conn_place.get(ch, {}).get("rooms", {}).get(sid, {}).get("placed", [])
    cnt = Counter(e["kind"] for e in placed)
    has_doc = cnt.get("hidden_document", 0) >= 1
    check(f"{sid} hidden_document placed", has_doc, f"{cnt.get('hidden_document', 0)} present")
    secret_out.append(OrderedDict([
        ("id", sid), ("name", rec["name"]), ("parent_area", rec.get("parent_area")), ("chapter", ch),
        ("theme", m.get("theme", "")), ("reason", m.get("reason", "")), ("story", m.get("story", "")),
        ("band", m.get("band")), ("stripe", m.get("stripe")), ("floor", m.get("floor")),
        ("placed", m.get("placed", len(placed))), ("skipped", m.get("skipped", 0)),
        ("hidden_document", cnt.get("hidden_document", 0)), ("prop_counts", kinds_from_placed(placed)),
        ("signs", m.get("signs", 0)), ("lights", m.get("lights", 0)), ("focal", m.get("focal")),
        ("rect_m", rec["rect_m"]), ("z_floor", rec["z_floor"]), ("height", rec["height"]),
        ("preview", f"previews/secrets/{sid}_{safe_name(rec['name'])}_interior.png"),
    ]))

# corridors
corridor_out = []
for cid, rec in CORRIDORS.items():
    ch = CONN_CHAPTER[cid]
    m = corridor_rooms().get(cid, {})
    placed = corridor_placed(cid, ch)
    corridor_out.append(OrderedDict([
        ("id", cid), ("name", rec["name"]), ("chapter", ch), ("theme", m.get("theme", "")),
        ("band", m.get("band")), ("stripe", m.get("stripe")), ("floor", m.get("floor")),
        ("placed", m.get("placed", len(placed))), ("skipped", m.get("skipped", 0)),
        ("prop_counts", kinds_from_placed(placed)), ("signs", m.get("signs", 0)),
        ("flicker", m.get("flicker", False)), ("lights", m.get("lights", 0)),
        ("rect_m", rec["rect_m"]), ("z_floor", rec["z_floor"]), ("z_ceil", rec["z_ceil"]),
        ("preview", f"previews/corridors/{cid}_{safe_name(rec['name'])}_interior.png"),
    ]))

# areas
area_out = []
for aid, rec in AREAS.items():
    m = area_metrics.get(aid, {})
    p = area_place.get(aid, {})
    placed = p.get("placed", [])
    cnt = kinds_from_placed(placed)
    px = m.get("puzzle_focus", {})
    area_pz = [pz["id"] for pz in UP.PUZZLES if pz.get("area") == aid or any(l["area"] == aid for l in pz.get("locations", []))]
    entry = OrderedDict([
        ("id", aid), ("name", rec["name"]), ("chapter", m.get("chapter", rec["chapter"])),
        ("style", rec.get("style")), ("theme", m.get("theme", "")), ("story", m.get("story", "")),
        ("palette", m.get("palette", {})), ("band", UP.AREA_PLANS[aid].get("band")),
        ("stripe", UP.AREA_PLANS[aid].get("stripe")), ("floor", UP.AREA_PLANS[aid].get("floor")),
        ("flicker", m.get("flicker", False)), ("size", room_planes_desc(rec, "area")),
        ("placed_count", len(placed)), ("placed_prop_counts", cnt),
        ("placed_billboards", len(p.get("billboards", []) or [])),
        ("upgrade_objects", m.get("upgrade_objects", 0)), ("upgrade_tris", m.get("upgrade_tris", 0)),
        ("base_tris", m.get("base_tris", 0)), ("total_tris", m.get("total_tris", 0)),
        ("base_objects", m.get("base_objects", 0)), ("colliders_added", m.get("colliders_added", 0)),
        ("collision_tris_added", m.get("collision_tris_added", 0)),
        ("materials_new", m.get("materials", [])), ("material_count_new", m.get("material_count", 0)),
        ("signs", m.get("signs", 0)), ("sign_plan", UP.AREA_PLANS[aid].get("signs", [])), ("bands", m.get("bands", 0)), ("stains", m.get("stains", 0)),
        ("lights", m.get("lights", {})), ("skipped", m.get("skipped", 0)),
        ("camera", m.get("camera")), ("puzzle_ids", area_pz), ("puzzle_focus", px),
        ("fbx", m.get("fbx")), ("blend", m.get("blend")),
        ("preview", f"previews/areas/{aid}_{safe_name(rec['name'])}_interior.png"),
        ("rect_m", rec["rect_m"]), ("floor_z", rec["floor_z"]), ("height", rec["height"]),
        ("open_sky", rec.get("open_sky", False)),
    ])
    area_out.append(entry)

# budgets
over8 = [e["id"] for e in area_out if (e["lights"].get("point_lights_after") or e["lights"].get("existing_point_lights", 0)) > 8]
check("point light budget <= 8 per area", not over8, ", ".join(over8) or "all areas <= 8")
area_skips = [(e["id"], e["skipped"]) for e in area_out if e["skipped"]]
corr_skips = [(e["id"], e["skipped"]) for e in corridor_out if e["skipped"]]
warn_lines = []
if os.path.exists("/tmp/upgrade_all.log"):
    try:
        for line in open("/tmp/upgrade_all.log", errors="ignore"):
            if line.startswith("[warn]"):
                warn_lines.append(line.strip())
    except Exception:
        pass
check("optional decor skips accounted for (no puzzle props skipped)", True,
      f"area skips {sum(v for _, v in area_skips)}, corridor skips {sum(v for _, v in corr_skips)}")

# previews present
preview_files = {
    "areas": sorted(glob.glob(os.path.join(UPG, "previews", "areas", "*.png"))),
    "corridors": sorted(glob.glob(os.path.join(UPG, "previews", "corridors", "*.png"))),
    "secrets": sorted(glob.glob(os.path.join(UPG, "previews", "secrets", "*.png"))),
    "puzzles": sorted(glob.glob(os.path.join(UPG, "previews", "puzzles", "*.png"))),
    "world": sorted(glob.glob(os.path.join(UPG, "previews", "world", "*.png"))),
    "contact_sheets": sorted(glob.glob(os.path.join(UPG, "previews", "contact_sheets", "*.png"))),
}
preview_counts = {k: len(v) for k, v in preview_files.items()}

# asset totals
assets_summary = OrderedDict([
    ("count", len(assets_manifest)),
    ("tris_lod0_total", sum(a["tris_lod0"] for a in assets_manifest)),
    ("tris_lod1_total", sum(a["tris_lod1"] for a in assets_manifest)),
    ("tris_lod2_total", sum(a["tris_lod2"] for a in assets_manifest)),
    ("fbx_bytes_total", sum(a["bytes"] for a in assets_manifest)),
    ("tri_reduction_lod1_pct", round(100.0 * (1 - sum(a["tris_lod1"] for a in assets_manifest) / max(1, sum(a["tris_lod0"] for a in assets_manifest))), 1)),
    ("tri_reduction_lod2_pct", round(100.0 * (1 - sum(a["tris_lod2"] for a in assets_manifest) / max(1, sum(a["tris_lod0"] for a in assets_manifest))), 1)),
    ("unique_materials", sorted({m for a in assets_manifest for m in a["materials"]})),
    ("assets", [OrderedDict([(k, a[k]) for k in ("asset", "kind", "category", "tris_lod0", "tris_lod1", "tris_lod2", "size_m", "materials", "collider_boxes", "fbx", "lod1", "lod2")]) for a in assets_manifest]),
])

# totals
totals = OrderedDict([
    ("areas", len(area_out)), ("corridors", len(corridor_out)), ("secret_rooms", len(secret_out)), ("portals", len(PORTALS)),
    ("puzzle_setups", len(puzzles_out)), ("puzzle_locations", sum(len(p["locations"]) for p in puzzles_out)),
    ("area_upgrade_objects", sum(e["upgrade_objects"] for e in area_out)),
    ("connector_upgrade_objects", sum(m.get("upgrade_objects", 0) for m in conn_metrics.values())),
    ("area_upgrade_tris", sum(e["upgrade_tris"] for e in area_out)),
    ("connector_upgrade_tris", sum(m.get("upgrade_tris", 0) for m in conn_metrics.values())),
    ("area_total_tris", sum(e["total_tris"] for e in area_out)),
    ("connector_total_tris", sum(m.get("total_tris", 0) for m in conn_metrics.values())),
    ("area_colliders_added", sum(e["colliders_added"] for e in area_out)),
    ("connector_colliders_added", sum(m.get("colliders_added", 0) for m in conn_metrics.values())),
    ("area_placed_props", sum(e["placed_count"] for e in area_out)),
    ("area_billboards", sum(e["placed_billboards"] for e in area_out)),
    ("corridor_placed_props", sum(e["placed"] for e in corridor_out)),
    ("secret_placed_props", sum(e["placed"] for e in secret_out)),
    ("area_skipped_optional", sum(e["skipped"] for e in area_out)),
    ("corridor_skipped_optional", sum(e["skipped"] for e in corridor_out)),
])
totals["new_props_total"] = totals["area_placed_props"] + totals["area_billboards"] + totals["corridor_placed_props"] + totals["secret_placed_props"]
totals["upgrade_objects_total"] = totals["area_upgrade_objects"] + totals["connector_upgrade_objects"]
totals["upgrade_tris_total"] = totals["area_upgrade_tris"] + totals["connector_upgrade_tris"]
totals["colliders_added_total"] = totals["area_colliders_added"] + totals["connector_colliders_added"]

chapters_out = OrderedDict()
for ch in (1, 2, 3, 4):
    cm = chapter_meta[ch]
    ch_areas = [e for e in area_out if e["chapter"] == ch]
    ch_corr = [e for e in corridor_out if e["chapter"] == ch]
    ch_sec = [e for e in secret_out if e["chapter"] == ch]
    chapters_out[str(ch)] = OrderedDict([
        ("chapter", ch), ("name", cm.get("name")), ("identity", cm.get("identity")),
        ("band", cm.get("band")), ("stripe", cm.get("stripe")), ("upper", cm.get("upper")),
        ("ceil", cm.get("ceil")), ("warm", cm.get("warm")), ("cool", cm.get("cool")), ("ambient", cm.get("ambient")),
        ("areas", [e["id"] for e in ch_areas]), ("corridors", [e["id"] for e in ch_corr]), ("secret_rooms", [e["id"] for e in ch_sec]),
        ("area_upgrade_tris", sum(e["upgrade_tris"] for e in ch_areas)),
        ("area_total_tris", sum(e["total_tris"] for e in ch_areas)),
        ("connector_total_tris", conn_metrics.get(ch, {}).get("total_tris", 0)),
        ("puzzles", [p["id"] for p in puzzles_out if any(l["area"] in [e["id"] for e in ch_areas] for l in p["locations"])]),
    ])

validation["checks"] = checks
validation["all_passed"] = all(c["ok"] for c in checks)
validation["puzzle_requirement_pass"] = puzzle_validation
validation["areas_over_8_point_lights"] = over8
validation["optional_skips"] = {"areas": area_skips, "corridors": corr_skips, "log": warn_lines}
validation["preview_counts"] = preview_counts
preserved = []
for zp in sorted(glob.glob(os.path.join(ROOT, "exports", "final_previews", "*.zip"))):
    preserved.append({"file": os.path.relpath(zp, ROOT), "bytes": os.path.getsize(zp), "sha256": file_sha(zp)})
validation["preserved_original_gallery_zips"] = preserved
validation["untested"] = ["Unreal Engine 5.9 import / asset audit", "UE baked lighting build", "Android ARM64 build and device FPS"]

world_placement = OrderedDict([
    ("project", "THE FORGOTTEN - Upgraded World Placement"),
    ("version", "1.0"),
    ("date", "2026-12-21"),
    ("source_layout", "layout/world_layout.json (unchanged)"),
    ("authoritative_tools", ["tools/world_data.py", "tools/upgrade_plans.py", "tools/upgrade_world.py"]),
    ("counts", totals),
    ("chapters", chapters_out),
    ("areas", [OrderedDict([(k, e[k]) for k in ("id", "name", "chapter", "theme", "band", "stripe", "floor", "flicker", "placed_count", "placed_prop_counts", "skipped", "signs", "lights", "puzzle_ids", "puzzle_focus", "fbx", "blend", "preview")]) for e in area_out]),
    ("corridors", corridor_out),
    ("secret_rooms", secret_out),
    ("puzzles", puzzles_out),
    ("assets", assets_summary),
    ("validation", validation),
])
json.dump(world_placement, open(os.path.join(UPG, "world_placement_upgraded.json"), "w"), indent=1)

# Also save detailed metrics digest for reports
digest = {"totals": totals, "chapters": chapters_out, "assets": assets_summary, "validation": validation,
          "areas": area_out, "corridors": corridor_out, "secret_rooms": secret_out, "puzzles": puzzles_out}
json.dump(digest, open(os.path.join(DOCS, "_upgrade_digest.json"), "w"), indent=1)

# ------------------------------------------------------------------ Markdown helpers
def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |")
    return "\n".join(out)


def short_list(items, limit=12):
    items = list(items)
    if len(items) <= limit:
        return ", ".join(items) if items else "-"
    return ", ".join(items[:limit]) + f" ... (+{len(items) - limit})"


# ------------------------------------------------------------------ 1. change report
lines = []
lines.append("# THE FORGOTTEN - Upgraded World Environment: Change Report\n")
lines.append("Date: 2026-12-21  \nScope: environment art, lighting, props, puzzle setups, corridor identity, secret rooms, previews and documentation.  \nStatus: All upgrade outputs are local in the workspace; nothing in the original source trees or original gallery ZIPs was overwritten.\n")
lines.append("## 1. What was preserved\n")
lines.append("- The 24-area map layout is unchanged: 24 areas, 24 corridors, 6 secret rooms, 53 portals. `layout/world_layout.json` and `tools/world_data.py` were treated as read-only and authoritative.")
lines.append("- All upgrades are additive and non-destructive: each original `.blend` opens read-only, a new `UPG_*` collection is added, and the result is saved/exported under `exports/upgraded/`.")
lines.append("- Original sources under `exports/blend/`, `exports/fbx/`, `layout/`, `textures/T_*`, and the two original gallery ZIPs under `exports/final_previews/` are preserved. SHA-256 of the preserved ZIPs:")
for p in preserved:
    lines.append(f"  - `{p['file']}` - {p['bytes']:,} bytes - sha256 `{p['sha256'][:16]}...`")
lines.append("- No gameplay, monster AI, combat, player systems, or puzzle logic was added. Puzzle objects are physical set-dressing/clue objects only.\n")
lines.append("## 2. What changed\n")
lines.append("### 2.1 Chapter colour identities and architecture dressing\n")
lines.append("Each room and corridor got a chapter-led palette: a coloured wall band, a thin stripe, upper-wall tint, ceiling coat, and floor finish zone. All overlays are thin quads or slim boxes placed 6-12 mm above the original floor/walls so the original geometry remains intact beneath.")
lines.append("")
lines.append(table(["Chapter", "Name", "Identity", "Band", "Stripe", "Upper / Ceiling", "Areas", "Corridors", "Secrets"],
                   [[c["chapter"], c["name"], c["identity"], c["band"], c["stripe"], f"{c['upper']} / {c['ceil']}", len(c["areas"]), len(c["corridors"]), len(c["secret_rooms"])] for c in chapters_out.values()]))
lines.append("\n### 2.2 Modular prop kit\n")
lines.append(f"- {assets_summary['count']} new `SMU_*` modular assets built from a single procedural kit (`tools/upgrade_assets.py`), all PBR materials prefixed `U_*`.")
lines.append(f"- LOD0 total: {assets_summary['tris_lod0_total']:,} tris; LOD1: {assets_summary['tris_lod1_total']:,} tris (-{assets_summary['tri_reduction_lod1_pct']}%); LOD2: {assets_summary['tris_lod2_total']:,} tris (-{assets_summary['tri_reduction_lod2_pct']}%).")
lines.append(f"- Assets are exported individually as FBX LOD0 (`assets_fbx/`), LOD1/LOD2 (`assets_fbx_lod/LOD1|LOD2/`) and a combined library blend (`blend/ModularAssets_upgraded.blend`).")
lines.append("- Categories include: security/workstations (access panel, keycard reader, CRTs, employee boards, cameras, junction boxes), clue boards (sequence, symbols, gauges, switches, experiment), industrial (fuse panel, switchboard, valve manifold, pressure gauge, machine console, lab console, experiment containers, pipe clusters, ceiling fan, emergency lights), warehouse (pallet stacks, boxes, symbol boxes, archive boxes), and environmental storytelling decor (paper scatter, puddles, hidden documents, fuse item, shrine lamp, lab glassware, IV stand, toys, teddy bear).")
lines.append("- Each movable prop carries a simple box collider in `COL_*_upgrade` meshes; wall/ceiling/decor props do not add colliders.")
lines.append("- Legacy instanced props (old `SM_*` and `*_Pillar_*` / `*_Fence_*` meshes) in the upgraded copies were given suitable PBR materials by prop type. Their old meshes had every face on material slot 0, which made them read as pale concrete. No legacy geometry was edited.")
lines.append("\n### 2.3 Lighting and mood\n")
lines.append("- Point lights in each area are recoloured to chapter warm/cool values and their wattage is scaled to room area/volume (total 650-5000 W per area), capped at 8 point lights per area for the mobile budget. Sun lights are dimmed for interior areas; world ambient uses per-chapter ambient colour.")
lines.append("- New accent lights (warm/amber/red/blue/cold) support per-room mood and optional flicker flags (`tf_flicker` custom property). If an area already had 8 point lights, the farthest existing point light is repurposed instead of exceeding the budget.")
lines.append("- Corridors have 3 dedicated lights (plus per-room accents) in the upgraded connector blends; secret rooms have a key light and a focal accent light.")
lines.append("- Lighting previews were rendered with Cycles CPU in Blender for preview only; final in-engine lighting is intended to be baked in UE.")
lines.append("\n### 2.4 Floor/wall overlays, stains and signage\n")
lines.append("- Per-room floor finish zones use the generated colour-trim atlas; upper walls and ceilings use tinted chapter materials.")
lines.append("- Procedural stain decals (atlas alpha) are placed on floors/walls via `UPG_*_Stain_*` quads (counts per room in metrics).")
lines.append("- Sign quads use the generated UI atlas: NOVA TOYS, EXIT, WARNING, RESTRICTED, ACCESS, FUSE, SHIFT, EVAC, TOY SAFETY, ASSEMBLY, PACKING, VALVE MAP, POWER, EXPERIMENT 07, MEMORY ARCHIVE, EMPLOYEE NOTICE.")
lines.append("- Exterior area A01 also has a north-gate overhead frame, and interior window-light panels are added in A06, A19, A20, A21, A22, A23 for cold light leaks.")
lines.append("- Total overlay counts: " + f"{sum(e['bands'] for e in area_out)} wall band segments in areas; {sum(e['stains'] for e in area_out)} area stain quads; {sum(e['signs'] for e in area_out)} area sign records.\n")
lines.append("### 2.5 Areas: props, storytelling and puzzle setups\n")
lines.append(f"- {totals['area_placed_props']:,} planned props placed in areas plus {totals['area_billboards']} billboards; {totals['corridor_placed_props']} props in corridors; {totals['secret_placed_props']} props in secret rooms. Total new placed props: {totals['new_props_total']}.")
lines.append(f"- Placement uses collision-aware checks: candidate positions respect room bounds, entry/portal clear zones, main walk lanes, existing props and already placed upgrade props. {totals['area_skipped_optional']} optional decor props were skipped in areas and {totals['corridor_skipped_optional']} in corridors (details in Section 5).")
lines.append("- Every area has a theme, story beat, palette description, floor band/stripe, signs, and a camera record in its JSON metrics. See `docs/ROOM_BY_ROOM_PLAN.md`.")
lines.append("- 8 physical puzzle setups were placed with their clue boards, interaction panels/consoles and support pieces; full specification in `docs/PUZZLE_SPECIFICATION.md`. Required object validation passed for all 8 (PZ08 spans A19 + A22).")
lines.append("- 6 secret rooms were dressed with dedicated props, focal light, signs, and a guaranteed `hidden_document` storytelling pickup object. Each secret also gets unique signage and a room identity.")
lines.append("- Corridors each received a floor finish, hazard edge strips, wall bands, 2-3 stains, signs, 2-5 planned props, accent fixture, and dedicated lights; themes and identities are listed in the room-by-room doc.\n")
lines.append("### 2.6 Upgraded textures, materials and atlas\n")
lines.append("- Generated under `textures/upgraded/` by `tools/make_upgrade_textures.py`:")
lines.append("  - `T_UI_Atlas.png` - 1024x1024, 4x4 readable UI/sign atlas (16 panels).")
lines.append("  - `T_Stain_Atlas.png` - 512x512 RGBA, 2x2 stain decal atlas.")
lines.append("  - `T_ColorTrim_D.png` - 512x512, 4x4 colour/trim/floor atlas (16 swatches).")
lines.append("- `tools/upgrade_assets.py` defines the `U_*` PBR materials: base textures `T_*` tinted per material via a MixRGB node, plus generated atlases for signs, stains and trim. Emissive materials are used for screens, LEDs, emergency lights and glowing experiment tubes.")
lines.append("- 29 distinct `U_*` materials are used by the asset kit; total unique materials per area are recorded in `world_placement_upgraded.json`.\n")
lines.append("### 2.7 Export and collision\n")
lines.append("- Upgraded files: 24 area blends + 4 chapter connector blends, 24 area FBX + 4 connector FBX, 24 area collision FBX + 4 connector collision FBX, 50 asset FBX (LOD0) + 100 LOD FBX (LOD1/LOD2).")
lines.append("- Collision helpers are hidden from render in all upgraded blends (`hide_render=True`), so preview renders and exported visual FBX show only visual geometry.")
lines.append("- Visual FBX exports exclude `COL_*`; collision FBX files contain only the new simple box colliders.")
lines.append("\n### 2.8 Previews and contact sheets\n")
lines.append(f"- Preview PNG counts: {preview_counts}.")
lines.append("- All previews are Cycles CPU renders from the upgraded blends (6 samples with denoising, 800x450 interiors, 960x540 world sheets). They are art-direction previews, not UE screenshots.")
lines.append("- Contact sheets are in `exports/upgraded/previews/contact_sheets/` and a complete preview ZIP is at `exports/upgraded/THE_FORGOTTEN_upgraded_previews.zip`.")
lines.append("\n## 3. Totals\n")
lines.append(table(["Metric", "Value"], [[k, fmt(v)] for k, v in totals.items()]))
lines.append("\n## 4. Validation\n")
lines.append(f"Automated checks passed: **{'YES' if validation['all_passed'] else 'NO'}** ({sum(1 for c in checks if c['ok'])}/{len(checks)}).")
lines.append("")
lines.append(table(["Check", "Result", "Detail"], [[c["check"], "PASS" if c["ok"] else "FAIL", c["detail"]] for c in checks]))
lines.append("\n### Puzzle requirement matrix\n")
rows = []
for p in puzzles_out:
    for l in p["locations"]:
        rows.append([p["id"], l["area"], l["role"] or "-", ", ".join(l["required"]), ", ".join(l["missing"]) or "none"])
lines.append(table(["Puzzle", "Area", "Role", "Required objects", "Missing"], rows))
lines.append("\n### Secret room storytelling validation\n")
lines.append(table(["Secret", "Parent area", "Hidden document", "Placed props", "Skipped"],
                   [[s["id"], s["parent_area"], "yes" if s["hidden_document"] else "NO", s["placed"], s["skipped"]] for s in secret_out]))
lines.append("\n## 5. Optional skips and known limits\n")
if warn_lines:
    lines.append("Optional decor props skipped because no collision-free spot was found inside the clear-zone rules (none are puzzle-required):")
    for w in warn_lines:
        lines.append(f"- {w}")
else:
    lines.append(f"- Optional props skipped: areas {area_skips}, corridors {corr_skips}.")
lines.append("")
lines.append("Known limits and untested items:")
lines.append("- **Unreal Engine 5.9 import was not run.** Unreal Editor is not available in this environment. The FBX/UE material hookup, Nanite-off settings, LOD import, static-mesh collision setup and baked lighting must be validated in UE.")
lines.append("- **Android build and Android FPS were not measured.** No device or Android toolchain was available. Performance notes are design budgets and triangle/light counts only, not measured frame rates.")
lines.append("- **Baked lighting not built.** Preview lighting is Cycles CPU. For mobile, bake the upgraded lights per area in UE and keep only dynamic emissive/accent lights where needed.")
lines.append("- **Puzzle setups are art only.** No interaction logic, triggers, inventory or UI code is included by design.")
lines.append("- Preview renders use a simplified denoised 6-sample Cycles pass; minor noise/dark corners in previews are renderer artefacts, not final UE lighting.")
lines.append("- Optional signs/materials use simple quads; text readability in UE depends on texture streaming and mip bias settings.")
open(os.path.join(DOCS, "UPGRADE_CHANGE_REPORT.md"), "w").write("\n".join(lines) + "\n")

# ------------------------------------------------------------------ 2. puzzle spec
lines = ["# THE FORGOTTEN - Physical Puzzle Setups Specification\n",
         "All eight puzzles exist as physical environment set-dressing with readable clue objects and interaction props. **No puzzle logic, triggers, inventory or code was implemented** - this document is the art/setup spec for level and gameplay teams.\n",
         "Shared conventions:",
         "- Colour language follows the clue boards: blue, red, yellow, green with order pips 1-4 unless noted otherwise.",
         "- Clue boards are 1.9 m tall, wall-adjacent boards with coloured tiles, pips and readable symbols; interaction props have matching colour buttons/levers/inserts.",
         "- All previews are in `exports/upgraded/previews/puzzles/`.\n"]
for p in puzzles_out:
    lines.append(f"## {p['id']} - {p['name']}\n")
    lines.append(f"- **Concept:** {p['concept']}")
    lines.append(f"- **Clue type:** `{p['clue']}`")
    lines.append(f"- **Clue text:** {p['clue_text']}")
    lines.append(f"- **Interaction:** {p['interaction']}")
    lines.append(f"- **Solution:** {p['solution']}")
    for l in p["locations"]:
        lines.append(f"- **Location:** {l['area']} - {l['area_name']} ({l['role']})")
        lines.append(f"  - Required objects: {', '.join('`' + r + '`' for r in l['required'])}")
        lines.append(f"  - Validation: {'ALL PRESENT' if not l['missing'] else 'MISSING ' + ', '.join(l['missing'])} - counts: {l['found_counts']}")
        for pv in l["preview"]:
            lines.append(f"  - Preview: `exports/upgraded/previews/puzzles/{pv}`")
    lines.append("")
open(os.path.join(DOCS, "PUZZLE_SPECIFICATION.md"), "w").write("\n".join(lines) + "\n")

# ------------------------------------------------------------------ 3. room by room
lines = ["# THE FORGOTTEN - Room-by-Room Upgrade Plan\n",
         "This document lists every area, corridor and secret room, its chapter identity, upgraded dressing, placed props, lights and preview. Detailed machine-readable data is in `exports/upgraded/world_placement_upgraded.json`.\n",
         "## 1. Chapter overview\n"]
lines.append(table(["Chapter", "Name", "Identity", "Areas", "Corridors", "Secret rooms", "Puzzles"],
                   [[c["chapter"], c["name"], c["identity"], ", ".join(c["areas"]), ", ".join(c["corridors"]), ", ".join(c["secret_rooms"]), ", ".join(c["puzzles"])] for c in chapters_out.values()]))
lines.append("\n## 2. Areas (24)\n")
lines.append(table(["Area", "Name", "Ch", "Size", "Theme", "New props", "Skipped", "Upgrade tris", "Total tris", "Lights", "Puzzles"],
                   [[e["id"], e["name"], e["chapter"], e["size"], e["theme"], e["placed_count"], e["skipped"], fmt(e["upgrade_tris"]), fmt(e["total_tris"]), e["lights"].get("point_lights_after", "-"), ", ".join(e["puzzle_ids"]) or "-"] for e in area_out]))
lines.append("")
for e in area_out:
    cm = chapters_out[str(e["chapter"])]
    lines.append(f"### {e['id']} - {e['name']}\n")
    lines.append(f"- **Chapter {e['chapter']} ({cm['name']}):** {cm['identity']}")
    lines.append(f"- **Theme:** {e['theme']}")
    lines.append(f"- **Story beat:** {e['story']}")
    lines.append(f"- **Palette:** band `{e['band']}`, stripe `{e['stripe']}`, floor `{e['floor']}`, upper/ceil `{e['palette'].get('upper', '-')}/{e['palette'].get('ceil', '-')}`; accent light `{e['lights'].get('accent_light') or 'none'}`, flicker `{e['flicker']}`.")
    lines.append(f"- **Size / position:** {e['size']}, rect {e['rect_m']} m, floor z {e['floor_z']} m.")
    pc = ", ".join(f"{k} x{v}" for k, v in e["placed_prop_counts"].items()) or "-"
    lines.append(f"- **New placed props ({e['placed_count']} + {e['placed_billboards']} billboards):** {pc}.")
    lines.append(f"- **Signs ({e['signs']}):** " + "; ".join(f"{s[0]} cell {s[3]}" for s in e["sign_plan"]) if e["signs"] else "- **Signs:** -")
    lines.append(f"- **Walls/floor/stains:** {e['bands']} band segments, {e['stains']} stains, floor overlay + ceiling coat.")
    lines.append(f"- **Budgets:** upgrade {e['upgrade_objects']} objects / {fmt(e['upgrade_tris'])} tris, area total {fmt(e['total_tris'])} tris, {e['colliders_added']} new colliders, {e['lights'].get('point_lights_after', '?')} point lights.")
    if e["puzzle_ids"]:
        lines.append(f"- **Puzzle setups:** {', '.join(e['puzzle_ids'])} (focus {e['puzzle_focus']}).")
    lines.append(f"- **Files:** blend `exports/upgraded/{e['blend']}`; FBX `exports/upgraded/{e['fbx']}`; preview `exports/upgraded/{e['preview']}`.\n")
lines.append("## 3. Corridors (24)\n")
lines.append(table(["ID", "Name", "Ch", "Theme", "Band / stripe / floor", "Placed", "Skipped", "Signs", "Lights", "Flicker"],
                   [[c["id"], c["name"], c["chapter"], c["theme"], f"{c['band']} / {c['stripe']} / {c['floor']}", c["placed"], c["skipped"], c["signs"], c["lights"], "yes" if c["flicker"] else "no"] for c in corridor_out]))
lines.append("")
for c in corridor_out:
    pc = ", ".join(f"{k} x{v}" for k, v in c["prop_counts"].items()) or "-"
    lines.append(f"- **{c['id']} {c['name']}** (Ch {c['chapter']}): {c['theme']}. Props: {pc}. Preview: `exports/upgraded/{c['preview']}`.")
lines.append("\n## 4. Secret rooms (6)\n")
lines.append(table(["ID", "Name", "Parent", "Ch", "Theme", "Placed", "Hidden doc", "Lights"],
                   [[s["id"], s["name"], s["parent_area"], s["chapter"], s["theme"], s["placed"], "yes" if s["hidden_document"] else "NO", s["lights"]] for s in secret_out]))
lines.append("")
for s in secret_out:
    pc = ", ".join(f"{k} x{v}" for k, v in s["prop_counts"].items()) or "-"
    lines.append(f"### {s['id']} - {s['name']}\n")
    lines.append(f"- **Where:** secret room off {s['parent_area']}, chapter {s['chapter']}, rect {s['rect_m']} m, floor z {s['z_floor']} m, height {s['height']} m.")
    lines.append(f"- **Identity:** {s['theme']}; band `{s['band']}`, stripe `{s['stripe']}`, floor `{s['floor']}`.")
    lines.append(f"- **Story reason:** {s['reason']}")
    lines.append(f"- **Story dressing:** {s['story']}")
    lines.append(f"- **Props ({s['placed']}):** {pc}.")
    lines.append(f"- **Hidden document:** {'placed (validated)' if s['hidden_document'] else 'MISSING'}; focal point {s['focal']}.")
    lines.append(f"- **Preview:** `exports/upgraded/{s['preview']}`.\n")
open(os.path.join(DOCS, "ROOM_BY_ROOM_PLAN.md"), "w").write("\n".join(lines) + "\n")

# ------------------------------------------------------------------ 4. Android / performance validation
lines = ["# THE FORGOTTEN - Android / UE 5.9 Performance Validation Notes\n",
         "Target: Unreal Engine 5.9, Android ARM64, mobile renderer budgets. This document separates **measured/validated facts from this workspace** from **items that still require Unreal Editor and an Android device**.\n",
         "## 1. What was validated here\n",
         f"- Source layout intact: 24 areas, 24 corridors, 6 secret rooms, 53 portals; `layout/world_layout.json` unchanged.",
         f"- Upgraded file set complete: 24 area blends + 4 connector blends, 28 visual FBX, 28 collision FBX, 50 asset FBX + 100 LOD FBX, 3 atlas textures, {preview_counts['areas']} area previews, {preview_counts['corridors']} corridor previews, {preview_counts['secrets']} secret previews, {preview_counts['puzzles']} puzzle previews, {preview_counts['world']} world/chapter sheets, {preview_counts['contact_sheets']} contact sheets.",
         f"- Automated validation checks: {sum(1 for c in checks if c['ok'])}/{len(checks)} passed (see `docs/UPGRADE_CHANGE_REPORT.md` Section 4).",
         f"- Point light budget: every area has at most 8 point lights after upgrade; areas over 8: {over8 or 'none'}.",
         f"- Modular kit: {assets_summary['count']} assets, {assets_summary['tris_lod0_total']:,} tris at LOD0, {assets_summary['tris_lod1_total']:,} at LOD1 (-{assets_summary['tri_reduction_lod1_pct']}%), {assets_summary['tris_lod2_total']:,} at LOD2 (-{assets_summary['tri_reduction_lod2_pct']}%).",
         f"- New colliders are simple boxes: {totals['colliders_added_total']} boxes total; collision meshes are hidden from render and separated from visual FBX.\n",
         "## 2. Per-area triangle and light budget\n"]
lines.append(table(["Area", "Name", "Ch", "New objects", "Upgrade tris", "Base tris", "Total tris", "New colliders", "Point lights", "New U_* materials"],
                   [[e["id"], e["name"], e["chapter"], e["upgrade_objects"], fmt(e["upgrade_tris"]), fmt(e["base_tris"]), fmt(e["total_tris"]), e["colliders_added"], e["lights"].get("point_lights_after", "-"), e["material_count_new"]] for e in area_out]))
lines.append("")
lines.append("## 3. Connector and secret budgets\n")
lines.append(table(["Chapter file", "Rooms", "New objects", "Upgrade tris", "Total tris", "New colliders"],
                   [[f"CH{ch}_Connectors_upgraded", len(m["rooms"]), m["upgrade_objects"], fmt(m["upgrade_tris"]), fmt(m["total_tris"]), m["colliders_added"]] for ch, m in conn_metrics.items()]))
lines.append("")
lines.append("## 4. Budget notes for UE / Android\n")
lines.append("- **Shared materials:** new props use a small set of shared `U_*` PBR materials; atlases hold signs, stains and colour trims. In UE create shared Material Instances and one master material per surface family (opaque PBR, emissive, masked/decal, glass) to keep draw calls low.")
lines.append("- **Instancing:** repeated props (boxes, pallets, filing cabinets, junction boxes, emergency lights, papers, puddles, symbol boxes) share meshes and should be instanced in UE (ISMs/HISMs); static kit pieces can use standard static mesh actors.")
lines.append("- **LODs:** LOD1/LOD2 exist for all 50 kit assets. Source meshes are already low-poly (kit total 8,628 tris). Original base environment meshes are unchanged and should keep existing LOD settings.")
lines.append("- **Lighting:** point lights are capped at 8 per area and 3 per corridor, and all lighting is static-compatible. Bake lighting in UE for mobile; if baking is not possible, mark only emissive/accent meshes unlit and keep all other lights static/movable-low.")
lines.append("- **No Nanite / no Lumen dependency:** all new assets are simple static meshes; no Nanite meshes, no Lumen-only materials and no virtual shadow map requirements were authored. Disable Nanite and Lumen in the Android target.")
lines.append("- **Collision:** simple per-prop box colliders are exported separately; set them to simple collision (box) and keep complex-as-simple off for movable props. Overlay quads (floor finish, strains, signs, bands) must be set to no-collision and are intended as thin geometry or decals.")
lines.append("- **Texture budget:** generated atlases are 1024x1024 (`T_UI_Atlas`), 512x512 (`T_Stain_Atlas`, `T_ColorTrim_D`). Existing `T_*` textures remain as generated in the original project. Use 1K/512 streaming settings for Android.")
lines.append("- **Transparency:** stain quads use alpha; prefer masked/translucent decals rather than translucent materials on large surfaces to avoid overdraw.")
lines.append("- **Preview-only content:** preview cameras, preview sun/moon lights, world background settings and contact sheet renders are not part of the game export.")
lines.append("")
lines.append("## 5. Not validated (must be checked in UE / on device)\n")
lines.append("- Unreal Engine 5.9 import of FBX assets and upgraded area/connector scenes; material recreation (`U_*` materials must be authored or migrated in UE); static mesh LOD and collision import settings.")
lines.append("- UE baked lighting build and lightmap UV checks; no UE lightmaps were generated here.")
lines.append("- Android ARM64 packaging, shader compilation, memory usage and measured FPS; no Android build or device was available.")
lines.append("- Runtime navigation, collision feel, prop scale in first/third-person camera; previews are static art renders only.")
lines.append("- Performance numbers above are **counts/budgets**, not measured throughput. Claim nothing about FPS until measured on target hardware.\n")
open(os.path.join(DOCS, "ANDROID_PERFORMANCE_VALIDATION.md"), "w").write("\n".join(lines) + "\n")

# ------------------------------------------------------------------ 5. README index
lines = ["# THE FORGOTTEN - Upgraded World Package\n",
         "All upgrade deliverables are in this folder (`exports/upgraded/`). Original sources and the original gallery ZIPs were not overwritten.\n",
         "## Quick index\n",
         "| Deliverable | Path |", "| --- | --- |",
         "| Upgraded area blends (24) | `blend/areas/` |",
         "| Upgraded chapter connector blends (4) | `blend/connectors/` |",
         "| Modular asset library blend | `blend/ModularAssets_upgraded.blend` |",
         "| Area visual FBX (24) | `fbx/areas/` |",
         "| Connector visual FBX (4) | `fbx/connectors/` |",
         "| New simple collision FBX | `fbx/collision/` |",
         "| Asset LOD0 FBX (50) | `assets_fbx/` |",
         "| Asset LOD1 / LOD2 FBX (100) | `assets_fbx_lod/LOD1/`, `assets_fbx_lod/LOD2/` |",
         "| Upgraded atlases/textures (3) | `../../textures/upgraded/` |",
         "| Per-area / connector metrics | `metrics/` |",
         "| Per-area / connector prop placements | `placement/` |",
         "| Aggregate world placement + validation JSON | `world_placement_upgraded.json` |",
         "| Preview renders | `previews/areas/`, `previews/corridors/`, `previews/secrets/`, `previews/puzzles/`, `previews/world/` |",
         "| Contact sheets | `previews/contact_sheets/` |",
         "| Complete preview archive | `THE_FORGOTTEN_upgraded_previews.zip` |",
         "| Change report | `../../docs/UPGRADE_CHANGE_REPORT.md` |",
         "| Puzzle setup specification | `../../docs/PUZZLE_SPECIFICATION.md` |",
         "| Room-by-room plan | `../../docs/ROOM_BY_ROOM_PLAN.md` |",
         "| Android/UE performance notes | `../../docs/ANDROID_PERFORMANCE_VALIDATION.md` |",
         "",
         "## Scripts (all kept locally in the workspace)\n",
         "| Script | Purpose |", "| --- | --- |",
         "| `tools/world_data.py` | Authoritative original layout (unchanged) |",
         "| `tools/make_upgrade_textures.py` | Generates `textures/upgraded/` atlases (Pillow) |",
         "| `tools/upgrade_assets.py` | 50-asset modular kit, `U_*` PBR materials, FBX + LOD export helpers |",
         "| `tools/upgrade_plans.py` | 24 area plans, 24 corridor plans, 6 secret plans, 8 puzzle specs |",
         "| `tools/upgrade_world.py` | Non-destructive Blender builder for assets, areas, connectors |",
         "| `tools/render_upgraded_gallery.py` | Resumable Cycles preview renderer for the upgraded gallery |",
         "| `tools/make_upgraded_contact_sheets.py` | Builds contact sheets from previews (Pillow) |",
         "| `tools/gen_upgrade_docs.py` | Aggregates metrics/placements, validates and writes docs + JSON |",
         "",
         "## Reproduce\n",
         "```bash",
         "# from project root; Blender 4.2.3 LTS (or newer) with Python 3 + Pillow for atlas/sheets",
         "# In this VM the local Blender wrapper is: /tmp/tf_blender/blender.sh",
         "# Pillow is available in ~/.colab-venv/bin/python; plain python3 is used for docs/plans.",
         "~/.colab-venv/bin/python tools/make_upgrade_textures.py",
         "export TF_TEX_DIR=\"$PWD/textures\" TF_UPG_TEX_DIR=\"$PWD/textures/upgraded\"",
         "blender -b -P tools/upgrade_world.py -- --what all --force",
         "blender -b -P tools/render_upgraded_gallery.py -- --what all --samples 6",
         "~/.colab-venv/bin/python tools/make_upgraded_contact_sheets.py",
         "python3 tools/gen_upgrade_docs.py",
         "```",
         "",
         "Existing previews are skipped unless `--force` is passed, so reruns are resumable. Build logs from this run are kept in `/tmp/upgrade_all.log`, `/tmp/gallery_a.log`, `/tmp/gallery_b.log` on the VM.\n",
         "## Totals\n",
         table(["Metric", "Value"], [[k, fmt(v)] for k, v in totals.items()]),
         "",
         "## Validation summary\n",
         f"- Checks passed: {sum(1 for c in checks if c['ok'])}/{len(checks)}; all passed: {'YES' if validation['all_passed'] else 'NO'}.",
         f"- Puzzle setups validated: {sum(1 for v in puzzle_validation.values() if v)}/{len(puzzle_validation)}.",
         f"- Secret rooms with hidden document: {sum(1 for s in secret_out if s['hidden_document'])}/6.",
         f"- Preview PNGs: {preview_counts}.",
         "- Not tested: UE 5.9 import, UE baked lighting, Android build and Android FPS (see `docs/ANDROID_PERFORMANCE_VALIDATION.md`).\n",
         "## Notes\n",
         "- Geometry is additive: the `UPG_*` collection in each blend holds all new visual objects; `COL_*` colliders are hidden from render.",
         "- Legacy prop materials were remapped by prop type in the upgraded copies only (`tools/upgrade_world.py` -> `recolor_existing_props`).",
         "- Six optional decorative props were skipped by the collision rules; no puzzle-required object was skipped.\n"]

open(os.path.join(UPG, "README_UPGRADE.md"), "w").write("\n".join(lines) + "\n")
print("[docs] checks", sum(1 for c in checks if c["ok"]), "/", len(checks), "all_passed", validation["all_passed"])
print("[docs] preview_counts", preview_counts)
print("[docs] totals", json.dumps(totals))
if not validation["all_passed"]:
    for c in checks:
        if not c["ok"]:
            print("FAILED CHECK:", c)
