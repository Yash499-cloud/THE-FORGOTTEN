extends SceneTree
## Visual-polish stage: material quality pass (albedo / metallic / emission balance for the Mobile renderer).
## Run: godot --headless --path <project> -s res://Scripts/Editor/polish_materials.gd
## Only touches the listed material .tres files in Assets/Materials (textures and names are unchanged).

const MAT_DIR := "res://Assets/Materials/"

# Dark metals/rubbers rendered almost black under point lights; emissive materials bloomed into
# ceiling hot-spots. These values lift the dark read and tame the emission.
const TWEAKS := {
	"U_plastic_dark": {"albedo_color": Color(0.62, 0.64, 0.68, 1.0), "roughness": 0.55},
	"U_dark_grey": {"albedo_color": Color(0.56, 0.58, 0.62, 1.0)},
	"U_steel_dark": {"albedo_color": Color(0.62, 0.66, 0.72, 1.0), "metallic": 0.35, "roughness": 0.55},
	"U_steel": {"metallic": 0.40},
	"U_steel_blue": {"albedo_color": Color(0.50, 0.68, 0.86, 1.0), "metallic": 0.25},
	"U_steel_white": {"metallic": 0.20},
	"U_rubber": {"albedo_color": Color(1.5, 1.5, 1.5, 1.0)},
	"U_wood": {"albedo_color": Color(1.5, 1.35, 1.15, 1.0), "roughness": 0.75},
	"U_rust": {"albedo_color": Color(1.3, 1.15, 1.0, 1.0), "roughness": 0.85},
	"U_rust_orange": {"albedo_color": Color(1.2, 0.95, 0.7, 1.0)},
	"U_em_cold": {"emission_energy_multiplier": 2.0},
	"U_em_amber": {"emission_energy_multiplier": 2.2},
	"U_em_blue": {"emission_energy_multiplier": 2.2},
	"U_em_red": {"emission_energy_multiplier": 2.8},
	"U_em_green": {"emission_energy_multiplier": 1.8},
	"U_cold_white": {"albedo_color": Color(0.85, 0.88, 0.92, 1.0), "metallic": 0.05, "roughness": 0.45},
	"U_company_blue": {"metallic": 0.15, "roughness": 0.40},
	"U_concrete": {"roughness": 0.92},
	"U_glass": {"roughness": 0.05, "metallic": 0.05},
	"U_glass_dirty": {"roughness": 0.25, "metallic": 0.0},
	"U_water": {"roughness": 0.06, "metallic": 0.12},
	"M_concrete": {"roughness": 0.90},
	"M_metal": {"metallic": 0.60, "roughness": 0.42},
	"M_glass": {"roughness": 0.05},
	"M_rust": {"roughness": 0.88},
	"M_water": {"roughness": 0.06},
}


func _initialize() -> void:
	var done := 0
	for nm in TWEAKS.keys():
		var path: String = MAT_DIR + String(nm) + ".tres"
		var m := load(path) as StandardMaterial3D
		if m == null:
			push_error("missing material " + path)
			continue
		var t: Dictionary = TWEAKS[nm]
		for k in t.keys():
			m.set(k, t[k])
		var err := ResourceSaver.save(m, path)
		if err != OK:
			push_error("save failed " + path)
			continue
		done += 1
		print("[POLISH_MAT] ", nm, " ", JSON.stringify(t))
	print("[POLISH_MAT] updated=", done, "/", TWEAKS.size())
	quit(0 if done == TWEAKS.size() else 1)
