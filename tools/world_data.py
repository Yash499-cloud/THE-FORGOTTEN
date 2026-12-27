"""THE FORGOTTEN - authoritative world layout data (metres, Z up, Unreal cm = m * 100).

No existing layout file was present in the workspace, so this file is the single
source of truth. Every area, corridor, portal and secret room is defined here.
"""

# Area tuple: (id, name, chapter, style, x0, y0, x1, y1, floor_z, height)
AREAS = [
    # ---------------- Chapter 1 - The Arrival (surface, z = 0) ----------------
    ("A01", "Forgotten Forest Road", 1, "forest",   -7, -60,   7,   0,  0, 18),
    ("A02", "Abandoned Parking Lot", 1, "parking", -25,   6,  25,  50,  0, 10),
    ("A03", "Security Checkpoint",   1, "checkpoint", 33, 36, 45,  52,  0, 4.5),
    ("A04", "Loading Dock",          1, "dock",     13,  60,  57,  88,  0, 11),
    ("A05", "Main Reception",        1, "reception", -21, 64,   3,  86,  0, 5.5),
    ("A06", "Office Wing",           1, "office",   -37,  94,  -1, 120,  0, 4.2),
    # ---------------- Chapter 2 - The Playground (factory, z = 0) -------------
    ("A07", "Toy Showroom",          2, "showroom", -83,  92, -47, 124,  0, 6.5),
    ("A08", "Assembly Hall",         2, "assembly", -105, 130, -41, 172,  0, 12),
    ("A09", "Packaging Hall",        2, "packaging", -137, 108, -113, 164, 0, 9),
    ("A10", "Main Warehouse",        2, "warehouse", -165, 52, -97, 100,  0, 13),
    ("A11", "Toy Testing Arena",     2, "arena",   -197,  60, -173,  94,  0, 8),
    ("A12", "Maintenance Workshop",  2, "workshop", -221, 102, -187, 130, 0, 7),
    # ---------------- Chapter 3 - The Descent (underground) ------------------
    ("A13", "Power Station",         3, "power",   -289,  98, -245, 136, -9, 10),
    ("A14", "Pipe Network",          3, "pipes",   -303, 144, -243, 180, -9, 4.5),
    ("A15", "Water Treatment Facility", 3, "water", -355, 144, -311, 188, -9, 10),
    ("A16", "Flooded Tunnels",       3, "flooded", -375, 104, -305, 132, -9, 5),
    ("A17", "Cargo Elevator",        3, "elevator", -399, 108, -383, 128, -9, 7),
    ("A18", "Underground Storage",   3, "storage", -447,  96, -399, 144, -21, 8),
    # ---------------- Chapter 4 - The Forgotten Truth ------------------------
    ("A19", "Research Wing",         4, "research", -507, 106, -457, 140, -21, 6),
    ("A20", "Experiment Chambers",   4, "chambers", -512, 146, -460, 184, -21, 7),
    ("A21", "Medical Section",       4, "medical", -556, 152, -520, 180, -21, 5),
    ("A22", "Memory Archive",        4, "archive", -570, 110, -526, 142, -21, 6),
    ("A23", "Security Control Center", 4, "control", -612, 112, -578, 140, -21, 5.5),
    ("A24", "The Core",              4, "core",    -625, 152, -565, 196, -21, 14),
]

# Corridor tuple: (id, name, x0, y0, x1, y1, z_floor, z_ceil, kind)
# kind: "corridor" (flat), "stair" (switchback-free straight stair, z_floor is
# the LOWER end), "shaft" (vertical elevator shaft, z_floor is BOTTOM).
CORRIDORS = [
    ("C01", "Forest Gate Path",      -3,   0,   3,   6,   0,   5.0, "corridor"),
    ("C02", "Lot Service Passage",   25,  42,  33,  46,   0,   4.0, "corridor"),
    ("C03", "Checkpoint Ramp Hall",  37,  52,  41,  60,   0,   4.5, "corridor"),
    ("C04", "Dock Access Tunnel",     3,  72,  13,  76,   0,   4.5, "corridor"),
    ("C05", "Reception Back Hall",  -11,  86,  -7,  94,   0,   4.5, "corridor"),
    ("C06", "Office Link Bridge",   -47, 106, -37, 110,   0,   4.5, "corridor"),
    ("C07", "Showroom Corridor",    -67, 124, -63, 130,   0,   4.5, "corridor"),
    ("C08", "Assembly Service Corridor", -113, 148, -105, 152, 0, 5.0, "corridor"),
    ("C09", "Packaging Ramp",       -127, 100, -123, 108,  0,   5.0, "corridor"),
    ("C10", "Warehouse Transfer Hall", -173, 74, -165, 78,  0,   5.0, "corridor"),
    ("C11", "Testing Wing Corridor", -191, 94, -187, 102,  0,   4.5, "corridor"),
    ("C12", "Descent Stairwell",    -245, 107, -221, 127, -9,   3.5, "stair"),
    ("C13", "Power Station Corridor", -269, 136, -265, 144, -9,  4.5, "corridor"),
    ("C14", "Pipe Junction",        -311, 160, -303, 164, -9,   4.2, "corridor"),
    ("C15", "Treatment Access",     -335, 132, -331, 144, -9,   4.5, "corridor"),
    ("C16", "Flooded Passage",      -383, 116, -375, 120, -9,   4.2, "corridor"),
    ("ELEV", "Cargo Elevator Shaft", -395, 114, -389, 122, -21, -5.8, "shaft"),
    ("PELEV", "Elevator Bottom Passage", -399, 114, -395, 122, -21, -17.8, "passage"),
    ("C18", "Storage Exit Passage", -457, 118, -447, 122, -21, -16.5, "corridor"),
    ("C19", "Research Hallway",     -492, 140, -488, 146, -21, -16.5, "corridor"),
    ("C20", "Chamber Access",       -520, 163, -512, 167, -21, -16.5, "corridor"),
    ("C21", "Medical Corridor",     -540, 142, -536, 152, -21, -16.5, "corridor"),
    ("C22", "Archive Corridor",     -578, 124, -570, 128, -21, -16.5, "corridor"),
    ("C23", "Core Antechamber",     -597, 140, -593, 152, -21, -16.5, "corridor"),
]

# Secret room tuple: (id, name, parent_area, x0, y0, x1, y1, floor_z, height)
SECRET_ROOMS = [
    ("S01", "Office Storage Room",     "A06", -37, 120, -29, 128,   0, 3.5),
    ("S02", "Warehouse Vault",         "A10", -137, 38, -121, 52,   0, 4.5),
    ("S03", "Tunnel Shrine",           "A16", -359, 86, -345, 104,  -9, 4.0),
    ("S04", "Research File Room",      "A19", -507, 88, -495, 106, -21, 3.5),
    ("S05", "Archive Vault",           "A22", -570, 84, -554, 110, -21, 4.0),
    ("S06", "Core Alcove",             "A24", -578, 142, -566, 152, -21, 4.0),
]

# Portal tuple: (id, kind, from_id, to_id, axis, plane, center, z_floor, width, height)
# axis "x": door lies on wall x=plane, spans y in [center-w/2, center+w/2].
# axis "y": door lies on wall y=plane, spans x in [center-w/2, center+w/2].
# kind: "walk" (normal), "hidden" (secret room door), "elevator" (vertical link).
PORTALS = [
    # Chapter 1 chain
    ("P01", "walk", "A01", "C01", "y",   0,   0,   0, 5.0, 4.5),
    ("P02", "walk", "C01", "A02", "y",   6,   0,   0, 5.0, 4.5),
    ("P03", "walk", "A02", "C02", "x",  25,  44,   0, 2.4, 3.0),
    ("P04", "walk", "C02", "A03", "x",  33,  44,   0, 2.4, 3.0),
    ("P05", "walk", "A03", "C03", "y",  52,  39,   0, 2.4, 3.0),
    ("P06", "walk", "C03", "A04", "y",  60,  39,   0, 4.0, 4.0),
    ("P07", "walk", "A04", "C04", "x",  13,  74,   0, 2.4, 3.0),
    ("P08", "walk", "C04", "A05", "x",   3,  74,   0, 2.4, 3.0),
    ("P09", "walk", "A05", "C05", "y",  86,  -9,   0, 2.4, 3.0),
    ("P10", "walk", "C05", "A06", "y",  94,  -9,   0, 2.4, 3.0),
    ("P11", "walk", "A06", "C06", "x", -37, 108,   0, 2.4, 3.0),
    ("P12", "walk", "C06", "A07", "x", -47, 108,   0, 2.4, 3.0),
    # Chapter 2 chain
    ("P13", "walk", "A07", "C07", "y", 124, -65,   0, 2.4, 3.0),
    ("P14", "walk", "C07", "A08", "y", 130, -65,   0, 2.4, 3.0),
    ("P15", "walk", "A08", "C08", "x", -105, 150,  0, 2.4, 3.0),
    ("P16", "walk", "C08", "A09", "x", -113, 150,  0, 2.4, 3.0),
    ("P17", "walk", "A09", "C09", "y", 108, -125,  0, 2.4, 3.0),
    ("P18", "walk", "C09", "A10", "y", 100, -125,  0, 2.4, 3.0),
    ("P19", "walk", "A10", "C10", "x", -165,  76,  0, 2.4, 3.0),
    ("P20", "walk", "C10", "A11", "x", -173,  76,  0, 2.4, 3.0),
    ("P21", "walk", "A11", "C11", "y",  94, -189,  0, 2.4, 3.0),
    ("P22", "walk", "C11", "A12", "y", 102, -189,  0, 2.4, 3.0),
    ("P23", "walk", "A12", "C12", "x", -221, 116,  0, 2.4, 3.0),
    ("P24", "walk", "C12", "A13", "x", -245, 116, -9, 2.4, 3.0),
    # Chapter 3 chain
    ("P25", "walk", "A13", "C13", "y", 136, -267, -9, 2.4, 3.0),
    ("P26", "walk", "C13", "A14", "y", 144, -267, -9, 2.4, 3.0),
    ("P27", "walk", "A14", "C14", "x", -303, 162, -9, 2.4, 3.0),
    ("P28", "walk", "C14", "A15", "x", -311, 162, -9, 2.4, 3.0),
    ("P29", "walk", "A15", "C15", "y", 144, -333, -9, 2.4, 3.0),
    ("P30", "walk", "C15", "A16", "y", 132, -333, -9, 2.4, 3.0),
    ("P31", "walk", "A16", "C16", "x", -375, 118, -9, 2.4, 3.0),
    ("P32", "walk", "C16", "A17", "x", -383, 118, -9, 2.4, 3.0),
    ("P33", "elevator", "A17", "ELEV", "z", -9, 118, -9, 3.0, 3.0),
    ("P34", "elevator", "ELEV", "PELEV", "x", -395, 118, -21, 2.4, 3.0),
    ("P35", "walk", "PELEV", "A18", "x", -399, 118, -21, 2.4, 3.0),
    ("P36", "walk", "A18", "C18", "x", -447, 120, -21, 2.4, 3.0),
    ("P37", "walk", "C18", "A19", "x", -457, 120, -21, 2.4, 3.0),
    # Chapter 4 chain
    ("P38", "walk", "A19", "C19", "y", 140, -490, -21, 2.4, 3.0),
    ("P39", "walk", "C19", "A20", "y", 146, -490, -21, 2.4, 3.0),
    ("P40", "walk", "A20", "C20", "x", -512, 165, -21, 2.4, 3.0),
    ("P41", "walk", "C20", "A21", "x", -520, 165, -21, 2.4, 3.0),
    ("P42", "walk", "A21", "C21", "y", 152, -538, -21, 2.4, 3.0),
    ("P43", "walk", "C21", "A22", "y", 142, -538, -21, 2.4, 3.0),
    ("P44", "walk", "A22", "C22", "x", -570, 126, -21, 2.4, 3.0),
    ("P45", "walk", "C22", "A23", "x", -578, 126, -21, 2.4, 3.0),
    ("P46", "walk", "A23", "C23", "y", 140, -595, -21, 2.4, 3.0),
    ("P47", "walk", "C23", "A24", "y", 152, -595, -21, 2.4, 3.0),
    # Secret rooms (hidden doors)
    ("P48", "hidden", "A06", "S01", "y", 120, -33,   0, 1.6, 2.4),
    ("P49", "hidden", "A10", "S02", "y",  52, -129,  0, 1.6, 2.4),
    ("P50", "hidden", "A16", "S03", "y", 104, -352, -9, 1.6, 2.4),
    ("P51", "hidden", "A19", "S04", "y", 106, -501, -21, 1.6, 2.4),
    ("P52", "hidden", "A22", "S05", "y", 110, -562, -21, 1.6, 2.4),
    ("P53", "hidden", "A24", "S06", "y", 152, -572, -21, 1.6, 2.4),
]
