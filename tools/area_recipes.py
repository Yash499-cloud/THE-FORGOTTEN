"""Per-area prop, light and landmark recipes. Deterministic (seeded by area id)."""
import math, random
from world_data import AREAS, SECRET_ROOMS, PORTALS

def _h(s):
    return sum((i + 1) * ord(c) for i, c in enumerate(s))

# style -> (tile/material set, prop palette [(type, count, scale)], fog density, ambient)
STYLE = {
    "forest":     ("nature", [("tree", 46, 1.0), ("fence", 10, 1.0), ("lamp_post", 4, 1.0), ("crate", 3, 1.0), ("sign", 2, 1.0)], 0.035, (0.05, 0.07, 0.08)),
    "parking":    ("concrete", [("car", 7, 1.0), ("lamp_post", 6, 1.0), ("fence", 12, 1.0), ("barrel", 6, 1.0), ("crate", 5, 1.0), ("sign", 3, 1.0)], 0.018, (0.06, 0.07, 0.09)),
    "checkpoint": ("tile", [("desk", 1, 1.0), ("chair", 2, 1.0), ("locker", 3, 1.0), ("monitor_wall", 1, 1.0), ("console", 1, 1.0), ("cabinet", 2, 1.0)], 0.012, (0.05, 0.06, 0.07)),
    "dock":       ("concrete", [("crate", 14, 1.0), ("barrel", 8, 1.0), ("rack", 4, 1.0), ("machine", 3, 1.0), ("sign", 3, 1.0)], 0.016, (0.06, 0.06, 0.07)),
    "reception":  ("tile", [("desk", 3, 1.0), ("chair", 6, 1.0), ("cabinet", 6, 1.0), ("sign", 2, 1.0), ("crate", 6, 1.0), ("barrel", 4, 1.0)], 0.014, (0.07, 0.07, 0.08)),
    "office":     ("carpet", [("cubicle", 10, 1.0), ("desk", 5, 1.0), ("chair", 10, 1.0), ("cabinet", 8, 1.0), ("locker", 5, 1.0)], 0.012, (0.06, 0.07, 0.08)),
    "showroom":   ("tile", [("showroom_shelf", 10, 1.0), ("toy_block", 16, 1.0), ("toy_animal", 10, 1.0), ("sign", 3, 1.0)], 0.014, (0.08, 0.07, 0.07)),
    "assembly":   ("concrete", [("conveyor", 14, 1.0), ("machine", 10, 1.0), ("workbench", 4, 1.0), ("crate", 8, 1.0), ("generator", 2, 1.0)], 0.018, (0.07, 0.07, 0.07)),
    "packaging":  ("concrete", [("conveyor", 10, 1.0), ("machine", 6, 1.0), ("crate", 16, 1.0), ("rack", 5, 1.0), ("barrel", 5, 1.0)], 0.017, (0.07, 0.07, 0.07)),
    "warehouse":  ("concrete", [("rack", 16, 1.0), ("crate", 26, 1.0), ("barrel", 10, 1.0), ("shelf", 8, 1.0)], 0.02, (0.06, 0.065, 0.075)),
    "arena":      ("rubber", [("test_pod", 8, 1.0), ("toy_block", 12, 2.0), ("chair", 8, 1.0), ("console", 2, 1.0), ("monitor_wall", 1, 1.0)], 0.014, (0.07, 0.065, 0.075)),
    "workshop":   ("metal", [("workbench", 6, 1.0), ("machine", 6, 1.0), ("shelf", 8, 1.0), ("barrel", 8, 1.0), ("pipe_run", 6, 1.0), ("locker", 4, 1.0)], 0.016, (0.06, 0.065, 0.065)),
    "power":      ("metal", [("generator", 5, 1.0), ("transformer", 4, 1.0), ("console", 3, 1.0), ("pipe_run", 10, 1.0), ("railing", 6, 1.0), ("catwalk", 3, 1.0)], 0.02, (0.07, 0.06, 0.055)),
    "pipes":      ("metal", [("pipe_run", 22, 1.0), ("valve", 10, 1.0), ("pump", 4, 1.0), ("barrel", 4, 1.0)], 0.022, (0.05, 0.065, 0.065)),
    "water":      ("tile", [("tank", 6, 1.0), ("pump", 4, 1.0), ("pipe_run", 12, 1.0), ("railing", 8, 1.0), ("catwalk", 3, 1.0), ("valve", 5, 1.0)], 0.024, (0.045, 0.065, 0.065)),
    "flooded":    ("wet", [("pipe_run", 10, 1.0), ("barrel", 6, 1.0), ("crate", 6, 1.0), ("valve", 4, 1.0)], 0.03, (0.035, 0.055, 0.055)),
    "elevator":   ("metal", [("elevator_car", 1, 1.0), ("crate", 4, 1.0), ("console", 1, 1.0), ("barrel", 2, 1.0)], 0.016, (0.06, 0.06, 0.06)),
    "storage":    ("concrete", [("rack", 12, 1.0), ("crate", 22, 1.0), ("barrel", 10, 1.0), ("cabinet", 4, 1.0)], 0.022, (0.05, 0.055, 0.06)),
    "research":   ("tile", [("lab_table", 8, 1.0), ("server_rack", 6, 1.0), ("cabinet", 6, 1.0), ("console", 3, 1.0), ("monitor_wall", 2, 1.0), ("cable_tray", 6, 1.0)], 0.016, (0.05, 0.065, 0.07)),
    "chambers":   ("tile", [("test_pod", 6, 1.0), ("lab_table", 5, 1.0), ("console", 4, 1.0), ("monitor_wall", 2, 1.0), ("cable_tray", 6, 1.0), ("gurney", 4, 1.0)], 0.02, (0.05, 0.065, 0.075)),
    "medical":    ("tile", [("bed", 10, 1.0), ("gurney", 5, 1.0), ("cabinet", 8, 1.0), ("sink", 5, 1.0), ("chair", 8, 1.0), ("lab_table", 4, 1.0)], 0.016, (0.06, 0.07, 0.075)),
    "archive":    ("carpet", [("archive_shelf", 22, 1.0), ("server_rack", 12, 1.0), ("cabinet", 8, 1.0), ("desk", 3, 1.0), ("cable_tray", 8, 1.0)], 0.018, (0.045, 0.055, 0.065)),
    "control":    ("tile", [("security_desk", 3, 1.0), ("monitor_wall", 3, 1.0), ("console", 4, 1.0), ("chair", 6, 1.0), ("server_rack", 4, 1.0), ("cabinet", 4, 1.0)], 0.016, (0.045, 0.06, 0.065)),
    "core":       ("metal", [("core_reactor", 1, 1.0), ("test_pod", 6, 1.0), ("console", 4, 1.0), ("pipe_run", 10, 1.0), ("railing", 8, 1.0), ("cable_tray", 6, 1.0)], 0.026, (0.055, 0.05, 0.07)),
}

LANDMARKS = {
    "A01": ["Abandoned forest gate", "Roadside warning sign", "Wooden fence line", "Distant lamp posts"],
    "A02": ["Rusted car cluster", "Overgrown perimeter fence", "Flickering lot lights", "Checkpoint access door"],
    "A03": ["Guard booth console", "Monitor wall over desk", "Lockers"],
    "A04": ["Loading bay roller doors", "Stacked crate rows", "Cargo lane markings"],
    "A05": ["Reception counter", "Company sign wall", "Waiting chairs"],
    "A06": ["Cubicle grid", "Collapsed ceiling panel", "Hidden storage door (north wall)"],
    "A07": ["Toy display islands", "Oversized toy blocks", "Ominous showroom sign"],
    "A08": ["Twin conveyor lines", "Overhead crane beams", "Machine row"],
    "A09": ["Packaging conveyor", "Crate stack wall", "Racking rows"],
    "A10": ["Tall racking aisles", "Vault door (south wall)", "Crate pyramid"],
    "A11": ["Testing pods ring", "Oversized toy blocks", "Observation console"],
    "A12": ["Workbenches", "Pipe manifold wall", "Tool shelves"],
    "A13": ["Main generators", "Transformers", "Control desks", "Mezzanine catwalk"],
    "A14": ["Pipe manifold crossroads", "Valve wheels", "Low ceiling bends"],
    "A15": ["Treatment tanks", "Catwalk ring", "Pump row"],
    "A16": ["Shallow water channel", "Pipe clusters", "Shrine alcove (south wall)"],
    "A17": ["Cargo elevator car", "Shaft warning markings", "Call console"],
    "A18": ["Storage rack rows", "Crate stacks", "Elevator exit passage"],
    "A19": ["Lab tables", "Server racks", "File room door (south wall)"],
    "A20": ["Test pods", "Observation consoles", "Monitor walls"],
    "A21": ["Hospital beds", "Gurneys", "Medicine cabinets"],
    "A22": ["Archive shelf maze", "Server racks", "Vault door (south wall)"],
    "A23": ["Security desk bank", "Monitor wall", "Server cabinets"],
    "A24": ["The Core reactor", "Observation ring", "Core alcove (south wall)"],
}

def _rects_avoid(area_id):
    """Door clearance circles in LOCAL centred coordinates for the area."""
    a = [x for x in AREAS if x[0] == area_id][0]
    cx, cy = (a[4] + a[6]) / 2, (a[5] + a[7]) / 2
    zones = []
    for p in PORTALS:
        if area_id in (p[2], p[3]):
            pid, kind, pa, pb, axis, plane, center, z, w, h = p
            if axis == "x":
                gx, gy = plane, center
            elif axis == "y":
                gx, gy = center, plane
            else:
                gx, gy = center, plane
            zones.append((gx - cx, gy - cy, max(w, 3.0) * 0.9 + 2.2))
    return zones, cx, cy

def _dist_to_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

def build_areas():
    out = []
    for a in AREAS:
        aid, name, chap, style, x0, y0, x1, y1, fz, h = a
        rng = random.Random(_h(aid))
        matset, palette, fog, amb = STYLE[style]
        zones, cx, cy = _rects_avoid(aid)
        W, D = x1 - x0, y1 - y0
        m = 2.2
        props = []
        # entry -> centre view lane stays clear so entry sightlines are readable
        lane = None
        for p in PORTALS:
            if p[3] == aid:
                lane = (p[5] - cx if p[4] == "x" else p[6] - cx, p[6] - cy if p[4] == "x" else p[5] - cy)
                break
        # deterministic scatter: choose grid cell, jitter, reject door clearance and collisions
        occupied = []
        if aid == "A01":
            # Forest road: keep the 10 m road lane (|x| < 5) clear. Trees and fences line both sides.
            palette = []
            n = 0
            y = -28.0
            while y < 27.0:
                for sx in (-1, 1):
                    props.append({"type": "tree", "x": round(sx * rng.uniform(5.6, 6.5), 2), "y": round(y + rng.uniform(-0.8, 0.8), 2), "z": 0.0,
                                  "rot": round(rng.uniform(0, 360), 1), "scale": round(rng.uniform(0.85, 1.35), 2)})
                    if n % 2 == 0:
                        props.append({"type": "fence", "x": round(sx * 5.05, 2), "y": round(y, 2), "z": 0.0, "rot": 90.0, "scale": 1.0})
                n += 1
                y += 2.4
            for i, ly in enumerate((-24.0, -10.0, 4.0, 18.0)):
                props.append({"type": "lamp_post", "x": -4.5 if i % 2 == 0 else 4.5, "y": ly, "z": 0.0, "rot": 0.0 if i % 2 == 0 else 180.0, "scale": 1.0})
            props += [{"type": "sign", "x": -4.5, "y": 19.0, "z": 0.0, "rot": 0.0, "scale": 1.0},
                      {"type": "sign", "x": 4.5, "y": 0.0, "z": 0.0, "rot": 0.0, "scale": 1.0},
                      {"type": "crate", "x": -4.2, "y": -12.0, "z": 0.0, "rot": 20.0, "scale": 1.0},
                      {"type": "barrel", "x": 4.2, "y": -15.0, "z": 0.0, "rot": 0.0, "scale": 1.0}]
        for ptype, count, scale in palette:
            placed, tries = 0, 0
            while placed < count and tries < count * 25:
                tries += 1
                px = rng.uniform(-W / 2 + m, W / 2 - m)
                py = rng.uniform(-D / 2 + m, D / 2 - m)
                s = scale * rng.uniform(0.85, 1.15)
                if any(math.hypot(px - zx, py - zy) < zr for zx, zy, zr in zones):
                    continue
                if lane is not None and _dist_to_seg(px, py, lane[0], lane[1], 0.0, 0.0) < 2.0:
                    continue
                rad = 1.1 * s
                if any(math.hypot(px - ox, py - oy) < rad + orad for ox, oy, orad in occupied):
                    continue
                # big landmarks keep a centre lane clear on narrow areas
                if min(W, D) < 12 and abs(px) < 1.6 and abs(py) < D / 2 - 3:
                    continue
                occupied.append((px, py, rad))
                props.append({"type": ptype, "x": round(px, 2), "y": round(py, 2), "z": 0.0,
                              "rot": round(rng.choice([0, 90, 180, 270]) + rng.uniform(-12, 12), 1),
                              "scale": round(s, 2)})
                placed += 1
        # special landmark props
        special = {
            "A24": [("core_reactor", 0, 0, 0)],
            "A17": [("elevator_car", 0, 0, 0)], "A05": [("desk", -W / 4, 0, 0)],
            "A03": [("desk", 0, -1, 0), ("monitor_wall", 0, -D / 2 + 1.0, 180)],
            "A23": [("security_desk", 0, 0, 0), ("monitor_wall", 0, D / 2 - 1.0, 180)],
        }
        for ptype, px, py, rot in special.get(aid, []):
            props.append({"type": ptype, "x": round(px, 2), "y": round(py, 2), "z": 0.0, "rot": rot, "scale": 1.0})
        # lights: 4-8 per area, deterministic positions relative to floor
        nlights = 8 if W * D > 900 else (6 if W * D > 300 else 4)
        if style in ("forest", "parking"):
            nlights = 5
        lights = []
        for i in range(nlights):
            lx = round(-W / 2 + (i + 0.5) * W / nlights, 2)
            ly = round((-D / 4 if i % 2 == 0 else D / 4) * 0.7, 2)
            lights.append({"type": "point", "x": lx, "y": ly,
                           "z": round(min(h - 0.6, 4.2 if h < 8 else h * 0.62), 2),
                           "power_w": 450 if style not in ("forest", "parking") else 700,
                           "color": [1.0, 0.86, 0.68] if style not in ("research", "chambers", "core", "archive") else [0.72, 0.86, 1.0],
                           "radius_m": round(min(max(W, D) * 0.55, 22), 1), "intensity": 1.0})
        doors = [p[0] for p in PORTALS if aid in (p[2], p[3])]
        chain = [p for p in PORTALS if aid in (p[2], p[3])]
        entry = None; exit_ = None
        for p in sorted(chain, key=lambda q: q[0]):
            w = {"id": p[0], "x": (p[6] if p[4] == "y" else p[5]), "y": (p[5] if p[4] == "y" else p[6]),
                 "z": p[7] - fz, "axis": p[4]}
            if p[3] == aid and entry is None:
                entry = w
            if p[2] == aid:
                exit_ = w
        if entry is None: entry = exit_
        if exit_ is None: exit_ = entry
        secrets = [s[0] for s in SECRET_ROOMS if s[2] == aid]
        # rough triangle estimate for planning (refined by Blender metrics)
        wall_modules = int(math.ceil((2 * (W + D)) / 2.0))
        est = wall_modules * 12 + 60 + sum({"tree": 70, "car": 120, "rack": 90, "machine": 90, "conveyor": 80, "tank": 140,
              "pipe_run": 70, "generator": 110, "server_rack": 50, "cubicle": 60, "showroom_shelf": 60, "test_pod": 130,
              "core_reactor": 700, "elevator_car": 120, "catwalk": 90, "railing": 40, "toy_block": 12, "toy_animal": 40,
              "desk": 30, "chair": 20, "cabinet": 24, "bed": 40, "gurney": 40, "sink": 24, "archive_shelf": 60,
              "lab_table": 30, "monitor_wall": 30, "security_desk": 40, "transformer": 90, "valve": 20, "pump": 80,
              "locker": 24, "workbench": 30, "shelf": 50, "crate": 12, "barrel": 28, "fence": 8, "lamp_post": 30,
              "sign": 8, "console": 40, "cable_tray": 30, "water": 2}.get(p["type"], 40) for p in props)
        entry_obj = {
            "id": aid, "name": name, "chapter": chap, "style": style, "material_set": matset,
            "rect_m": [x0, y0, x1, y1], "x0": x0, "y0": y0, "x1": x1, "y1": y1,
            "center_m": [round(cx, 2), round(cy, 2), fz], "center_ue_cm": [round(cx * 100), round(cy * 100), round(fz * 100)],
            "size_m": [W, D, h], "size_ue_cm": [round(W * 100), round(D * 100), round(h * 100)],
            "floor_z": fz, "height": h, "entry": entry, "exit": exit_, "doors": doors,
            "vertical_connections": [p[0] for p in PORTALS if p[0] in ("P23", "P24", "P33", "P34", "P35") and aid in (p[2], p[3])],
            "secret_rooms": secrets, "landmarks": LANDMARKS.get(aid, []),
            "ambient_rgb": list(amb), "fog": {"enabled": style not in ("reception", "office"), "density": fog},
            "open_sky": style in ("forest", "parking"), "props": props, "lights": lights, "est_tris": est,
        }
        out.append(entry_obj)
    return out
