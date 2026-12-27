extends SceneTree
## Builds Godot 4.8 StandardMaterial3D resources from Settings/material_map_godot.json.
## Run: godot --headless --path <project> -s res://Scripts/Editor/build_materials.gd

const MAP_PATH := "res://Settings/material_map_godot.json"
const TEX_DIR := "res://Assets/Textures/"
const OUT_DIR := "res://Assets/Materials/"


func _initialize() -> void:
	var f := FileAccess.open(MAP_PATH, FileAccess.READ)
	if f == null:
		push_error("material map missing: " + MAP_PATH)
		quit(1)
		return
	var data: Dictionary = JSON.parse_string(f.get_as_text())
	var mats: Dictionary = data["materials"]
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
	var count := 0
	for raw_name in mats:
		var name := String(raw_name)
		var d: Dictionary = mats[raw_name]
		var m := StandardMaterial3D.new()
		m.resource_name = name
		m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		var col: Array = d["base_color"]
		var a: float = d["alpha"]
		var albedo_png := _tex_path(d["albedo"])
		if albedo_png != "":
			m.albedo_texture = load(TEX_DIR + albedo_png)
		var nrm_png := _tex_path(d["normal"])
		if nrm_png != "" and ResourceLoader.exists(TEX_DIR + nrm_png):
			m.normal_enabled = true
			m.normal_texture = load(TEX_DIR + nrm_png)
			m.normal_scale = 1.15
		var r_png := _tex_path(d["roughness_map"])
		m.roughness = float(d["roughness"])
		if r_png != "" and ResourceLoader.exists(TEX_DIR + r_png):
			m.roughness_texture = load(TEX_DIR + r_png)
			m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GRAYSCALE
		m.metallic = float(d["metallic"])
		m.metallic_specular = 0.5
		m.albedo_color = Color(col[0], col[1], col[2], a)
		if name == "U_color_trim":
			m.albedo_color = Color(0.72, 0.76, 0.80, 1.0)
		if bool(d["transparent"]):
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.albedo_color.a = 0.30 if name in ["M_glass", "U_glass"] else a
		if bool(d["double_sided"]):
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		# subtle depth/scale cues for the horror read
		if name in ["M_glass", "U_glass"]:
			m.roughness = 0.06
			m.metallic = 0.0
		if name in ["M_water", "U_water"]:
			m.roughness = 0.08
			m.metallic = 0.15
		if name == "U_stain":
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.albedo_color.a = 0.55
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
		var e: Array = d["emission"]
		var e_int: float = d["emission_energy"]
		if e_int > 0.0 and (e[0] + e[1] + e[2]) > 0.0:
			m.emission_enabled = true
			m.emission = Color(e[0], e[1], e[2])
			m.emission_energy_multiplier = clampf(e_int * 0.65, 0.5, 5.0)
		var path := OUT_DIR + name + ".tres"
		var err := ResourceSaver.save(m, path)
		if err != OK:
			push_error("save failed: " + path)
		else:
			m.take_over_path(path)
			count += 1
	print("[GODOT_MATERIALS] built=", count)
	quit(0)


func _tex_path(n: Variant) -> String:
	if n == null:
		return ""
	var s := String(n)
	if s == "" or s == "null" or s == "None":
		return ""
	return s
