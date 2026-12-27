extends SceneTree
## Builds all 54 room scenes + 4 chapter scenes for THE FORGOTTEN from Settings/world_build.json.
## Run: godot --headless --path <project> -s res://Scripts/Editor/build_world.gd
##
## Every room scene: Architecture (GLB instance, material overrides), Collision (trimesh),
## Lighting (source lights + chapter mood fill + red accent), Environment (.tres), ReflectionProbe, MainCamera.

const WORLD_JSON := "res://Settings/world_build.json"
const MAT_DIR := "res://Assets/Materials/"
const LIGHT_DIR := "res://Assets/Lighting/"
const PROP_DIR := "res://Assets/Props/"

# Curated decor per area from the existing prop library (Assets/Props).
# Order: large / tall props first. Placement is deterministic (seeded by room id).
const AREA_PROPS := {
	"A01": ["SM_tree", "SM_fence", "SM_lamp_post", "SM_sign", "SM_barrel", "SM_crate", "SMU_cardboard_box", "SMU_puddle"],
	"A02": ["SM_car", "SM_lamp_post", "SM_fence", "SM_barrel", "SM_crate", "SMU_cardboard_box", "SM_sign", "SMU_puddle"],
	"A03": ["SM_security_desk", "SM_locker", "SMU_computer_workstation", "SMU_crt_monitor", "SMU_access_panel", "SMU_keycard_reader", "SMU_warning_board", "SMU_fire_extinguisher", "SM_cabinet", "SM_chair", "SMU_paper_scatter", "SM_sign"],
	"A04": ["SM_crate", "SMU_pallet_stack", "SM_barrel", "SM_conveyor", "SMU_warning_board", "SM_lamp_post", "SMU_cardboard_box", "SM_sign"],
	"A05": ["SM_security_desk", "SM_desk", "SM_chair", "SMU_computer_workstation", "SMU_employee_board", "SM_cabinet", "SM_shelf", "SMU_paper_scatter", "SMU_broken_chair", "SMU_crt_monitor", "SM_sign", "SMU_fire_extinguisher"],
	"A06": ["SM_cubicle", "SM_desk", "SM_chair", "SMU_computer_workstation", "SMU_filing_cabinet", "SMU_employee_board", "SM_shelf", "SMU_paper_scatter", "SMU_broken_chair", "SMU_crt_monitor", "SM_locker", "SMU_fire_extinguisher"],
	"A07": ["SM_showroom_shelf", "SMU_showroom_display", "SMU_toy_display", "SMU_teddy_bear", "SMU_toy_doll", "SM_toy_animal", "SM_toy_block", "SMU_symbol_box_blue", "SMU_symbol_box_red", "SM_console", "SMU_employee_board"],
	"A08": ["SM_conveyor", "SMU_machine_console", "SM_workbench", "SMU_fuse_panel", "SMU_switchboard", "SMU_pallet_stack", "SMU_warning_board", "SM_crate", "SMU_hanging_cables"],
	"A09": ["SM_conveyor", "SMU_pallet_stack", "SM_crate", "SMU_cardboard_box", "SM_barrel", "SMU_machine_console", "SM_workbench", "SMU_warning_board", "SMU_hanging_cables"],
	"A10": ["SM_rack", "SM_shelf", "SMU_pallet_stack", "SM_crate", "SM_barrel", "SMU_cardboard_box", "SMU_warning_board", "SMU_puddle", "SM_catwalk", "SM_railing"],
	"A11": ["SM_test_pod", "SMU_experiment_container", "SMU_toy_display", "SM_toy_animal", "SMU_teddy_bear", "SMU_symbol_box_yellow", "SMU_symbol_box_green", "SM_console", "SMU_machine_console", "SMU_clue_board_sequence"],
	"A12": ["SM_workbench", "SMU_machine_console", "SMU_fuse_panel", "SMU_switchboard", "SM_pipe_run", "SM_valve", "SM_barrel", "SM_crate", "SM_locker", "SMU_fire_extinguisher", "SMU_warning_board", "SM_machine"],
	"A13": ["SM_transformer", "SM_generator", "SMU_switchboard", "SMU_fuse_panel", "SMU_pressure_gauge", "SM_pipe_run", "SM_barrel", "SMU_warning_board", "SMU_junction_box"],
	"A14": ["SM_pipe_run", "SM_valve", "SMU_valve_manifold", "SMU_pressure_gauge", "SM_tank", "SM_pump", "SMU_junction_box", "SMU_access_panel", "SMU_warning_board", "SMU_puddle"],
	"A15": ["SM_tank", "SM_pump", "SM_pipe_run", "SM_valve", "SMU_valve_manifold", "SMU_pressure_gauge", "SMU_access_panel", "SM_locker", "SMU_warning_board", "SMU_puddle"],
	"A16": ["SMU_puddle", "SM_pipe_run", "SM_barrel", "SM_crate", "SMU_cardboard_box", "SM_valve", "SMU_valve_manifold", "SMU_pressure_gauge", "SMU_switchboard", "SMU_emergency_light"],
	"A17": ["SM_elevator_car", "SM_crate", "SMU_pallet_stack", "SM_barrel", "SMU_warning_board", "SMU_switchboard", "SMU_access_panel", "SM_sign", "SMU_emergency_light"],
	"A18": ["SM_rack", "SM_shelf", "SM_archive_shelf", "SM_crate", "SM_barrel", "SMU_pallet_stack", "SMU_cardboard_box", "SM_locker", "SMU_puddle", "SMU_warning_board"],
	"A19": ["SMU_lab_console", "SM_lab_table", "SMU_computer_workstation", "SMU_lab_glassware", "SMU_employee_board", "SMU_clue_board_experiment", "SM_shelf", "SM_cabinet", "SMU_filing_cabinet", "SMU_paper_scatter", "SMU_glass_partition", "SMU_access_panel"],
	"A20": ["SMU_experiment_container", "SMU_experiment_container_blue", "SMU_experiment_container_red", "SM_test_pod", "SMU_clue_board_symbols", "SMU_clue_board_switches", "SMU_lab_console", "SMU_machine_console", "SMU_glass_partition", "SMU_pressure_gauge", "SMU_access_panel", "SMU_warning_board"],
	"A21": ["SMU_iv_stand", "SM_gurney", "SM_bed", "SMU_medical_monitor", "SM_sink", "SM_cabinet", "SMU_filing_cabinet", "SMU_glass_partition", "SMU_paper_scatter", "SM_chair", "SMU_access_panel", "SMU_warning_board"],
	"A22": ["SM_archive_shelf", "SM_shelf", "SM_cabinet", "SMU_memory_archive", "SMU_computer_workstation", "SMU_archive_box", "SMU_crt_monitor", "SMU_paper_scatter", "SM_chair", "SMU_access_panel"],
	"A23": ["SMU_switchboard", "SM_monitor_wall", "SM_security_desk", "SMU_computer_workstation", "SMU_crt_monitor", "SM_server_rack", "SM_console", "SM_chair", "SM_cabinet", "SMU_filing_cabinet", "SMU_warning_board", "SMU_emergency_light"],
	"A24": ["SMU_experiment_container", "SM_test_pod", "SM_pipe_run", "SMU_pressure_gauge", "SMU_switchboard", "SMU_fuse_panel", "SM_transformer", "SMU_warning_board", "SMU_shrine_lamp", "SMU_access_panel"],
}

const SECRET_PROPS := {
	"S01": ["SM_shelf", "SMU_filing_cabinet", "SMU_archive_box", "SM_cabinet", "SMU_cardboard_box", "SMU_paper_scatter", "SM_crate"],
	"S02": ["SM_rack", "SM_shelf", "SM_crate", "SM_barrel", "SMU_pallet_stack", "SMU_warning_board"],
	"S03": ["SMU_shrine_lamp", "SM_barrel", "SM_crate", "SM_valve", "SM_pipe_run", "SMU_cardboard_box"],
	"S04": ["SMU_filing_cabinet", "SMU_archive_box", "SM_shelf", "SM_desk", "SM_chair", "SMU_paper_scatter", "SM_cabinet"],
	"S05": ["SM_archive_shelf", "SMU_archive_box", "SM_crate", "SM_shelf", "SMU_memory_archive"],
	"S06": ["SMU_shrine_lamp", "SMU_experiment_container", "SMU_access_panel", "SM_pipe_run", "SMU_emergency_light"],
}

const CORRIDOR_PROPS := ["SM_sign", "SMU_warning_board", "SMU_fire_extinguisher", "SMU_access_panel", "SMU_paper_scatter", "SMU_cardboard_box", "SMU_puddle"]
const ELEVATOR_PROPS := ["SM_crate", "SMU_warning_board", "SMU_access_panel", "SM_pipe_run", "SM_barrel"]
const CEILING_PROPS := ["SMU_ceiling_fan", "SM_cable_tray", "SMU_hanging_cables"]
const NON_SOLID_PROPS := ["SMU_puddle", "SMU_paper_scatter", "SMU_toy_parts", "SMU_lab_glassware", "SMU_fuse_item", "SMU_hidden_document", "SMU_keycard_reader", "SMU_security_camera", "SMU_emergency_light", "SMU_hanging_cables", "SMU_ceiling_fan", "SM_cable_tray"]
const CENTERPIECES := {"A24": "SM_core_reactor"}

const CHAPTER_FILL := {
	1: {"color": Color(0.70, 0.68, 0.62), "energy": 1.24, "fog_color": Color(0.40, 0.38, 0.35), "sat": 0.92, "amb_energy": 1.69},
	2: {"color": Color(0.78, 0.74, 0.66), "energy": 1.40, "fog_color": Color(0.42, 0.40, 0.38), "sat": 0.94, "amb_energy": 1.75},
	3: {"color": Color(0.56, 0.68, 0.92), "energy": 1.86, "fog_color": Color(0.37, 0.41, 0.47), "sat": 0.90, "amb_energy": 2.19},
	4: {"color": Color(0.56, 0.68, 0.95), "energy": 1.94, "fog_color": Color(0.37, 0.41, 0.48), "sat": 0.90, "amb_energy": 2.19},
}

var _mat_cache := {}
var _unknown := {}
var _room_by_id := {}
var _adj := {}


func _initialize() -> void:
	var ok := _build()
	print("[GODOT_WORLD] ", "OK" if ok else "FAILED")
	quit(0 if ok else 1)


func _build() -> bool:
	_load_mat_names()
	var f := FileAccess.open(WORLD_JSON, FileAccess.READ)
	if f == null:
		push_error("missing " + WORLD_JSON)
		return false
	var world: Dictionary = JSON.parse_string(f.get_as_text())
	var rooms: Array = world["rooms"]
	_room_by_id.clear()
	_adj.clear()
	for raw_r in rooms:
		_room_by_id[raw_r["id"]] = raw_r
	for p in world["portals"]:
		_adj[p["from"]] = _adj.get(p["from"], []) + [p["to"]]
		_adj[p["to"]] = _adj.get(p["to"], []) + [p["from"]]
	var prop_total := 0
	var prop_colliders := 0
	var by_name := {}
	var built := 0
	for raw in rooms:
		var room: Dictionary = raw
		var res := _build_room(room)
		if res.is_empty():
			push_error("room failed: " + String(room["id"]))
			return false
		prop_total += int(res.get("props", 0))
		prop_colliders += int(res.get("prop_colliders", 0))
		by_name[room["scene_name"]] = room
		built += 1
		if built % 9 == 0:
			print("[GODOT_WORLD] rooms built ", built, "/", rooms.size())

	# chapters
	var chapters: Array = world["chapters"]
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://Scenes/Chapters/"))
	for raw_ch in chapters:
		var ch: Dictionary = raw_ch
		var root := Node3D.new()
		root.name = ch["scene_name"]
		var first_room: Dictionary = {}
		for rn in ch["rooms"]:
			var rd: Dictionary = by_name[rn]
			if first_room.is_empty():
				first_room = rd
			var ps: PackedScene = load(rd["scene_path"])
			var inst: Node = ps.instantiate()
			inst.name = String(rd["scene_name"])
			root.add_child(inst)
			inst.owner = root
		# chapter camera = first area camera
		var cam := Camera3D.new()
		cam.name = "ChapterCamera"
		var c: Dictionary = first_room.get("camera", {"pos": [0, 2, 0], "target": [0, 2, -1], "fov": 66.0})
		var cp := Vector3(c["pos"][0], c["pos"][1], c["pos"][2])
		cam.position = cp
		cam.look_at_from_position(cp, Vector3(c["target"][0], c["target"][1], c["target"][2]), Vector3.UP)
		cam.fov = float(c["fov"])
		cam.near = 0.05
		cam.far = 120.0
		cam.current = true
		cam.attributes = _dof_attr(18.0)
		root.add_child(cam)
		cam.owner = root
		var packed := PackedScene.new()
		var perr := packed.pack(root)
		if perr != OK:
			push_error("chapter pack failed " + String(ch["scene_name"]))
			return false
		var serr := ResourceSaver.save(packed, String(ch["scene_path"]))
		if serr != OK:
			push_error("chapter save failed " + String(ch["scene_path"]))
			return false
		print("[GODOT_WORLD] chapter ", ch["scene_name"], " rooms=", ch["rooms"].size())
		root.free()
	print("[GODOT_WORLD] rooms=", built, " chapters=", chapters.size(), " materials_loaded=", _mat_cache.size(), " props_placed=", prop_total, " prop_colliders=", prop_colliders, " unknown_materials=", JSON.stringify(_unknown))
	return true


func _build_room(room: Dictionary) -> Dictionary:
	var kind := String(room["kind"])
	var ch := int(room["chapter"])
	var mood: Dictionary = CHAPTER_FILL[ch]
	var bmin := Vector3(room["bounds_min"][0], room["bounds_min"][1], room["bounds_min"][2])
	var bmax := Vector3(room["bounds_max"][0], room["bounds_max"][1], room["bounds_max"][2])
	var size := bmax - bmin
	var center := (bmin + bmax) * 0.5
	var height := float(room.get("height_m", 4.0))
	var diag := size.length()

	var root := Node3D.new()
	root.name = String(room["scene_name"])

	# --- Architecture
	var glb: PackedScene = load(String(room["glb"]))
	if glb == null:
		push_error("missing glb " + String(room["glb"]))
		return {}
	var arch: Node = glb.instantiate()
	arch.name = "Architecture"
	root.add_child(arch)
	arch.owner = root
	root.set_editable_instance(arch, true)
	var surf := _apply_materials(arch)

	# visibility-range culling (mobile optimization: cull meshes beyond room reach)
	for _vc in arch.find_children("*", "MeshInstance3D", true, false):
		var _vmi := _vc as MeshInstance3D
		if _vmi == null or _vmi.mesh == null:
			continue
		_vmi.visibility_range_end = clampf(diag * 2.2, 25.0, 90.0)
		_vmi.visibility_range_end_margin = 4.0
		_vmi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF

	# --- Collision
	var body := StaticBody3D.new()
	body.name = "Collision"
	body.collision_layer = 1
	body.collision_mask = 0
	root.add_child(body)
	body.owner = root
	var col_path := String(room.get("collision_glb", ""))
	if col_path != "" and ResourceLoader.exists(col_path):
		var cs_scene: PackedScene = load(col_path)
		var col_root: Node = cs_scene.instantiate()
		for cm in col_root.find_children("*", "MeshInstance3D", true, false):
			var mi2 := cm as MeshInstance3D
			if mi2.mesh == null:
				continue
			var shape := mi2.mesh.create_trimesh_shape()
			if shape != null:
				shape.backface_collision = true
				var cs := CollisionShape3D.new()
				cs.name = "Col_Trimesh"
				cs.shape = shape
				body.add_child(cs)
				cs.owner = root
		col_root.free()
	else:
		for c2 in arch.find_children("*", "MeshInstance3D", true, false):
			var mi3 := c2 as MeshInstance3D
			if mi3.mesh == null:
				continue
			var sh := mi3.mesh.create_trimesh_shape()
			if sh != null:
				sh.backface_collision = true
				var cs2 := CollisionShape3D.new()
				cs2.name = "Col_VisualTrimesh"
				cs2.shape = sh
				body.add_child(cs2)
				cs2.owner = root

	# --- Lighting
	var lighting := Node3D.new()
	lighting.name = "Lighting"
	root.add_child(lighting)
	lighting.owner = root
	var lcount := 0
	var shadow_n := 0
	var is_area := kind == "area"
	for raw in room["lights"]:
		var d: Dictionary = raw
		var l := OmniLight3D.new()
		l.name = String(d["name"])
		l.position = Vector3(d["pos"][0], d["pos"][1], d["pos"][2])
		l.light_color = Color(d["color"][0], d["color"][1], d["color"][2])
		var power := float(d["power"])
		if is_area:
			l.light_energy = clampf(power / 125.0, 0.52, 4.5)
			l.omni_range = clampf(maxf(power / 39.0, diag * 0.345), 6.9, 27.6)
		else:
			l.light_energy = clampf(power / 38.0, 0.59, 2.64)
			l.omni_range = clampf(diag * 0.63, 5.75, 10.35)
		l.omni_attenuation = 1.35
		l.light_specular = 0.22
		var _want_shadow := bool(d["shadow"])
		if _want_shadow and shadow_n >= 4:
			_want_shadow = false
		l.shadow_enabled = _want_shadow
		if l.shadow_enabled:
			shadow_n += 1
		l.shadow_bias = 0.06
		l.shadow_normal_bias = 1.2
		l.shadow_blur = 1.6
		l.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID
		lighting.add_child(l)
		l.owner = root
		lcount += 1

	# chapter-mood fill (keeps rooms readable without washing out the dark mood)
	var fill := OmniLight3D.new()
	fill.name = "Fill_ChapterMood"
	fill.position = Vector3(center.x, bmin.y + clampf(height * 0.88, 1.6, 8.0), center.z)
	fill.light_color = mood["color"]
	fill.light_energy = (float(mood["energy"]) * 1.736) if is_area else float(mood["energy"]) * 1.085
	fill.omni_range = clampf(diag * 1.2, 9.6, 40.8)
	fill.omni_attenuation = 0.95
	fill.light_specular = 0.15
	fill.shadow_enabled = false
	lighting.add_child(fill)
	fill.owner = root

	# rim/back light for depth read (cool, low energy, no shadow)
	var rim := OmniLight3D.new()
	rim.name = "Rim_Back"
	rim.position = Vector3(center.x, bmin.y + clampf(height * 0.55, 1.2, 3.5), bmin.z + size.z * 0.15)
	rim.light_color = Color(0.55, 0.62, 0.78)
	rim.light_energy = 0.87 if is_area else 0.65
	rim.omni_range = clampf(diag * 0.8625, 9.2, 30.0)
	rim.omni_attenuation = 1.25
	rim.light_specular = 0.18
	rim.shadow_enabled = false
	lighting.add_child(rim)
	rim.owner = root

	# red emergency accent (corridors, secret rooms, and chapter 3/4 areas)
	if not is_area or ch >= 3:
		var rl := OmniLight3D.new()
		rl.name = "Emergency_Red"
		var rx := center.x + (size.x * 0.32 if is_area else 0.0)
		var rz := (bmax.z - size.z * 0.22) if is_area else center.z
		rl.position = Vector3(rx, bmin.y + clampf(height * 0.7, 1.4, 4.0), rz)
		rl.light_color = Color(1.0, 0.09, 0.05)
		rl.light_energy = 1.32 if is_area else 0.99
		rl.omni_range = 7.5 if is_area else 5.5
		rl.omni_attenuation = 1.45
		rl.light_specular = 0.4
		rl.shadow_enabled = false
		lighting.add_child(rl)
		rl.owner = root
		lcount += 1

	# --- Environment
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(LIGHT_DIR))
	var env := _make_env(room, mood)
	var env_path := LIGHT_DIR + String(room["id"]) + "_Environment.tres"
	ResourceSaver.save(env, env_path)
	env.take_over_path(env_path)
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = load(env_path)
	root.add_child(we)
	we.owner = root

	# --- Reflection probe
	var probe := ReflectionProbe.new()
	probe.name = "ReflectionProbe"
	probe.position = Vector3(center.x, (height + float(room["bounds_min"][1])) * 0.5, center.z)
	probe.size = Vector3(maxf(size.x, 2.0) + 2.0, maxf(height, 2.0) + 1.5, maxf(size.z, 2.0) + 2.0)
	probe.origin_offset = Vector3(0.0, 0.2, 0.0)
	probe.box_projection = true
	probe.interior = true
	probe.enable_shadows = true
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.intensity = 0.85
	probe.max_distance = clampf(diag * 1.3, 15.0, 60.0)
	probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	root.add_child(probe)
	probe.owner = root

	# --- Camera
	var c: Dictionary = room["camera"]
	var cam := Camera3D.new()
	cam.name = "MainCamera"
	var cp := Vector3(c["pos"][0], c["pos"][1], c["pos"][2])
	cam.position = cp
	cam.look_at_from_position(cp, Vector3(c["target"][0], c["target"][1], c["target"][2]), Vector3.UP)
	cam.fov = float(c["fov"])
	cam.near = 0.05
	cam.far = clampf(diag * 2.5, 45.0, 140.0)
	cam.current = false
	cam.attributes = _dof_attr(diag)
	root.add_child(cam)
	cam.owner = root

	# --- Props (curated decor per room, existing prop library, LOD0 + material overrides)
	var prop_info := _decorate_room(room, root, bmin, bmax, center, size, height, diag)

	# --- Save
	var scene_path := String(room["scene_path"])
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(scene_path.get_base_dir() + "/"))
	var packed := PackedScene.new()
	if packed.pack(root) != OK:
		push_error("pack failed " + scene_path)
		return {}
	if ResourceSaver.save(packed, scene_path) != OK:
		push_error("save failed " + scene_path)
		return {}
	root.free()
	return {"surfaces": surf, "lights": lcount, "shadows": shadow_n, "props": int(prop_info["count"]), "prop_colliders": int(prop_info["colliders"])}


func _dof_attr(diag: float) -> CameraAttributesPractical:
	var a := CameraAttributesPractical.new()
	a.dof_blur_far_enabled = true
	a.dof_blur_far_distance = clampf(diag * 0.75, 16.0, 34.0)
	a.dof_blur_far_transition = clampf(diag * 0.4, 8.0, 16.0)
	a.dof_blur_amount = 0.028
	return a


func _make_env(room: Dictionary, mood: Dictionary) -> Environment:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.008, 0.009, 0.012)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	var amb: Array = room["ambient"]
	env.ambient_light_color = Color(minf((float(amb[0]) * 1.55 + 0.012) * 1.5, 0.36), minf((float(amb[1]) * 1.55 + 0.014) * 1.5, 0.36), minf((float(amb[2]) * 1.6 + 0.018) * 1.5, 0.36))
	env.ambient_light_energy = float(mood["amb_energy"])
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.456
	env.tonemap_white = 4.6
	env.glow_enabled = true
	env.glow_intensity = 0.34
	env.glow_strength = 0.9
	env.glow_bloom = 0.02
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	env.glow_hdr_threshold = 1.6
	env.glow_hdr_scale = 2.0
	env.set("glow_levels/1", 0.0)
	env.set("glow_levels/2", 0.3)
	env.set("glow_levels/3", 0.8)
	env.set("glow_levels/4", 0.6)
	env.set("glow_levels/5", 0.35)
	env.set("glow_levels/6", 0.15)
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_density = clampf(float(room["fog_density"]) * 0.324, 0.00144, 0.00648)
	env.fog_light_color = mood["fog_color"]
	env.fog_light_energy = 0.78
	env.fog_sun_scatter = 0.0
	env.fog_sky_affect = 0.0
	env.fog_aerial_perspective = 0.0
	env.adjustment_enabled = true
	env.adjustment_brightness = 1.05
	env.adjustment_contrast = 1.02
	env.adjustment_saturation = float(mood["sat"])
	env.volumetric_fog_enabled = false
	env.ssao_enabled = true
	env.ssao_radius = 1.0
	env.ssao_intensity = 0.9
	env.ssao_power = 1.5
	env.ssao_detail = 0.5
	env.ssao_horizon = 0.06
	env.ssao_sharpness = 0.98
	env.ssao_light_affect = 0.0
	env.ssr_enabled = false
	env.sdfgi_enabled = false
	env.sdfgi_enabled = false
	return env


func _load_mat_names() -> void:
	_mat_cache.clear()
	var da := DirAccess.open(MAT_DIR)
	if da == null:
		push_error("no materials dir")
		return
	for fn in da.get_files():
		if fn.ends_with(".tres"):
			var m: Material = load(MAT_DIR + fn)
			if m != null:
				_mat_cache[m.resource_name] = m


func _apply_materials(node: Node) -> int:
	var surf := 0
	for c in node.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var mat := mi.get_active_material(i)
			if mat == null:
				continue
			var nm := String(mat.resource_name)
			var key := nm
			if not _mat_cache.has(key):
				key = nm.split(".")[0]
			if _mat_cache.has(key):
				mi.set_surface_override_material(i, _mat_cache[key])
				surf += 1
			else:
				_unknown[key] = true
	return surf


func _prop_aabb(inst: Node3D, yaw: float) -> AABB:
	var xf := Transform3D(Basis(Vector3.UP, yaw), Vector3.ZERO)
	var aabb := AABB()
	var first := true
	for c in inst.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		var lt := Transform3D.IDENTITY
		var p: Node = mi
		while p != null and p != inst:
			lt = (p as Node3D).transform * lt
			p = p.get_parent()
		var full := xf * inst.transform * lt
		var la := mi.get_aabb()
		for i in 8:
			var w: Vector3 = full * la.get_endpoint(i)
			if first:
				aabb = AABB(w, Vector3.ZERO)
				first = false
			else:
				aabb = aabb.expand(w)
	return aabb


func _doorway_rects(room: Dictionary) -> Array:
	var out := []
	var r: Dictionary = _room_by_id.get(String(room["id"]), {})
	if r.is_empty():
		return out
	var rx0 := float(r["bounds_min"][0])
	var rx1 := float(r["bounds_max"][0])
	var rz0 := float(r["bounds_min"][2])
	var rz1 := float(r["bounds_max"][2])
	for nb_id in _adj.get(String(room["id"]), []):
		var n: Dictionary = _room_by_id.get(nb_id, {})
		if n.is_empty():
			continue
		var nx0 := float(n["bounds_min"][0])
		var nx1 := float(n["bounds_max"][0])
		var nz0 := float(n["bounds_min"][2])
		var nz1 := float(n["bounds_max"][2])
		var x_gap := maxf(rx0 - nx1, nx0 - rx1)
		var z_gap := maxf(rz0 - nz1, nz0 - rz1)
		var oz0 := maxf(rz0, nz0)
		var oz1 := minf(rz1, nz1)
		var ox0 := maxf(rx0, nx0)
		var ox1 := minf(rx1, nx1)
		if absf(x_gap) < 0.8 and oz1 - oz0 > 0.3:
			if nx1 <= rx0 + 0.5:
				out.append(Rect2(rx0, oz0 - 0.6, 1.6, (oz1 - oz0) + 1.2))
			else:
				out.append(Rect2(rx1 - 1.6, oz0 - 0.6, 1.6, (oz1 - oz0) + 1.2))
		if absf(z_gap) < 0.8 and ox1 - ox0 > 0.3:
			if nz1 <= rz0 + 0.5:
				out.append(Rect2(ox0 - 0.6, rz0, (ox1 - ox0) + 1.2, 1.6))
			else:
				out.append(Rect2(ox0 - 0.6, rz1 - 1.6, (ox1 - ox0) + 1.2, 1.6))
		# nested neighbour (e.g. elevator shaft inside a room): keep its footprint clear
		if nx0 >= rx0 - 0.5 and nx1 <= rx1 + 0.5 and nz0 >= rz0 - 0.5 and nz1 <= rz1 + 0.5:
			out.append(Rect2(nx0 - 1.5, nz0 - 1.5, (nx1 - nx0) + 3.0, (nz1 - nz0) + 3.0))
	return out


func _decorate_room(room: Dictionary, root: Node3D, bmin: Vector3, bmax: Vector3, center: Vector3, size: Vector3, height: float, diag: float) -> Dictionary:
	var stats := {"count": 0, "colliders": 0, "try": 0, "skip_width": 0, "skip_blocked": 0, "skip_none": 0}
	var rid := String(room["id"])
	var kind := String(room["kind"])
	var palette: Array = []
	if AREA_PROPS.has(rid):
		palette = AREA_PROPS[rid].duplicate()
	elif kind == "secret":
		palette = SECRET_PROPS.get(rid, []).duplicate()
	elif rid == "ELEV" or rid == "PELEV":
		palette = ELEVATOR_PROPS.duplicate()
	else:
		palette = CORRIDOR_PROPS.duplicate()
	if palette.is_empty():
		return stats

	var props_root := Node3D.new()
	props_root.name = "Props"
	root.add_child(props_root)
	props_root.owner = root

	var floor_y := bmin.y
	var ceil_y := bmax.y
	var occupied: Array = []
	occupied.append_array(_doorway_rects(room))
	var cam_d: Dictionary = room["camera"]
	var cam_pos := Vector3(float(cam_d["pos"][0]), float(cam_d["pos"][1]), float(cam_d["pos"][2]))
	occupied.append(Rect2(cam_pos.x - 1.6, cam_pos.z - 1.6, 3.2, 3.2))

	var vis_end := clampf(diag * 2.2, 25.0, 90.0)

	# wall palette vs ceiling palette
	var wall_palette: Array = []
	var ceiling_palette: Array = []
	for pn in palette:
		if CEILING_PROPS.has(pn):
			ceiling_palette.append(pn)
		else:
			wall_palette.append(pn)

	# centerpiece (room center)
	if CENTERPIECES.has(rid):
		var cp_name := String(CENTERPIECES[rid])
		var cps: PackedScene = load(PROP_DIR + cp_name + ".glb")
		if cps != null:
			var cp_inst := cps.instantiate() as Node3D
			var cp_ra := _prop_aabb(cp_inst, 0.0)
			var cp_rc := cp_ra.position + cp_ra.size * 0.5
			var cp_holder := Node3D.new()
			cp_holder.name = rid + "_Centerpiece_" + cp_name
			props_root.add_child(cp_holder)
			cp_holder.owner = root
			cp_holder.add_child(cp_inst)
			cp_inst.owner = root
			root.set_editable_instance(cp_inst, true)
			cp_holder.position = Vector3(center.x - cp_rc.x, floor_y - cp_ra.position.y, center.z - cp_rc.z)
			_apply_materials(cp_inst)
			_set_vis_range(cp_inst, vis_end)
			occupied.append(Rect2(center.x - cp_ra.size.x * 0.5 - 1.5, center.z - cp_ra.size.z * 0.5 - 1.5, cp_ra.size.x + 3.0, cp_ra.size.z + 3.0))
			_add_prop_collider(cp_inst, cp_ra, cp_holder.position, props_root, root)
			stats["count"] += 1
			stats["colliders"] += 1

	# wall slot placement: spread each wall's quota evenly, keep doors + camera clear
	var walls := [
		[1, bmin.z, bmin.x, bmax.x, Vector3(0, 0, 1)],
		[1, bmax.z, bmin.x, bmax.x, Vector3(0, 0, -1)],
		[0, bmin.x, bmin.z, bmax.z, Vector3(1, 0, 0)],
		[0, bmax.x, bmin.z, bmax.z, Vector3(-1, 0, 0)],
	]
	var q := 0
	for wi in walls.size():
		var wall: Array = walls[wi]
		var axis := int(wall[0])
		var coord := float(wall[1])
		var s0 := float(wall[2])
		var s1 := float(wall[3])
		var n: Vector3 = wall[4]
		var remaining_walls := walls.size() - wi
		var span_avail := (s1 - 0.6) - (s0 + 0.6)
		if span_avail < 1.2:
			continue
		var quota := int(ceil(float(wall_palette.size() - q) / float(remaining_walls)))
		quota = clamp(quota, 0, max(1, int(span_avail / 1.6)))
		if quota <= 0:
			continue
		var slot_len := span_avail / float(quota)
		for k in quota:
			var slot0 := s0 + 0.6 + slot_len * float(k)
			var slot1 := slot0 + slot_len
			var tries := 0
			while tries < 3 and q < wall_palette.size():
				tries += 1
				stats["try"] += 1
				var pname := String(wall_palette[q])
				var pps: PackedScene = load(PROP_DIR + pname + ".glb")
				if pps == null:
					q += 1
					continue
				var inst := pps.instantiate() as Node3D
				var yaw := atan2(n.x, n.z)
				var ra := _prop_aabb(inst, yaw)
				var width := absf(n.z) * ra.size.x + absf(n.x) * ra.size.z
				var depth := absf(n.x) * ra.size.x + absf(n.z) * ra.size.z
				if width < 0.05 or width > slot_len - 0.3:
					inst.free()
					stats["skip_width"] += 1
					q += 1
					continue
				var half := width * 0.5
				var off := depth * 0.5 + 0.15
				var cand := slot0 + 0.15 + half
				var found := false
				var frect_found := Rect2()
				var wc_found := Vector3.ZERO
				while cand + half <= slot1 - 0.15:
					var wc := Vector3.ZERO
					if axis == 1:
						wc = Vector3(cand, 0.0, coord + n.z * off)
					else:
						wc = Vector3(coord + n.x * off, 0.0, cand)
					var frect := Rect2(wc.x - ra.size.x * 0.5, wc.z - ra.size.z * 0.5, ra.size.x, ra.size.z)
					var blocked := false
					for o in occupied:
						if frect.grow(0.18).intersects(o):
							blocked = true
							break
					if not blocked:
						found = true
						frect_found = frect
						wc_found = wc
						break
					cand += 0.25
				if not found:
					inst.free()
					stats["skip_blocked"] += 1
					break
				var holder := Node3D.new()
				holder.name = "%s_P_%s" % [rid, pname]
				props_root.add_child(holder)
				holder.owner = root
				holder.add_child(inst)
				inst.owner = root
				root.set_editable_instance(inst, true)
				var ra_center := ra.position + ra.size * 0.5
				holder.position = Vector3(wc_found.x - ra_center.x, floor_y - ra.position.y, wc_found.z - ra_center.z)
				holder.rotation = Vector3(0.0, yaw, 0.0)
				_apply_materials(inst)
				_set_vis_range(inst, vis_end)
				occupied.append(frect_found.grow(0.12))
				if ra.size.y >= 0.4 and not NON_SOLID_PROPS.has(pname):
					_add_prop_collider(inst, ra, holder.position, props_root, root)
					stats["colliders"] += 1
				stats["count"] += 1
				q += 1
				break

	# ceiling props on low indoor ceilings only
	if ceiling_palette.size() > 0 and height >= 3.0 and height <= 8.0:
		var along_x := (bmax.x - bmin.x) >= (bmax.z - bmin.z)
		var c_span0 := (bmin.x if along_x else bmin.z) + 1.0
		var c_span1 := (bmax.x if along_x else bmax.z) - 1.0
		var fixed := center.z if along_x else center.x
		var c_q := 0
		var c_cursor := c_span0
		var c_guard := 0
		while c_q < ceiling_palette.size() and c_cursor < c_span1 and c_guard < 16:
			c_guard += 1
			var cname := String(ceiling_palette[c_q])
			var cps2: PackedScene = load(PROP_DIR + cname + ".glb")
			if cps2 == null:
				c_q += 1
				continue
			var cinst := cps2.instantiate() as Node3D
			var cra := _prop_aabb(cinst, 0.0)
			var c_width := absf(cra.size.x if along_x else cra.size.z)
			if c_width < 0.05 or c_width > (c_span1 - c_span0):
				cinst.free()
				c_q += 1
				continue
			var c_along := c_cursor + c_width * 0.5
			if c_along + c_width * 0.5 > c_span1:
				cinst.free()
				break
			var cwc := Vector3(c_along, 0.0, fixed) if along_x else Vector3(fixed, 0.0, c_along)
			var crect := Rect2(cwc.x - cra.size.x * 0.5, cwc.z - cra.size.z * 0.5, cra.size.x, cra.size.z)
			var c_blocked := false
			for o2 in occupied:
				if crect.grow(0.2).intersects(o2):
					c_blocked = true
					break
			if c_blocked:
				cinst.free()
				c_cursor += 0.5
				continue
			var c_rc := cra.position + cra.size * 0.5
			var cholder := Node3D.new()
			cholder.name = "%s_C_%s" % [rid, cname]
			props_root.add_child(cholder)
			cholder.owner = root
			cholder.add_child(cinst)
			cinst.owner = root
			root.set_editable_instance(cinst, true)
			cholder.position = Vector3(cwc.x - c_rc.x, (ceil_y - 0.03) - (cra.position.y + cra.size.y), cwc.z - c_rc.z)
			_apply_materials(cinst)
			_set_vis_range(cinst, vis_end)
			stats["count"] += 1
			c_cursor = c_along + c_width * 0.5 + 1.0
			c_q += 1
	return stats



func _set_vis_range(inst: Node3D, vis_end: float) -> void:
	for c in inst.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if mi == null or mi.mesh == null:
			continue
		mi.visibility_range_end = vis_end
		mi.visibility_range_end_margin = 4.0
		mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF


func _add_prop_collider(inst: Node3D, ra: AABB, pos: Vector3, parent: Node3D, root: Node3D) -> void:
	var body := StaticBody3D.new()
	body.name = "PropCollider"
	body.collision_layer = 1
	body.collision_mask = 0
	parent.add_child(body)
	body.owner = root
	var ra_center := ra.position + ra.size * 0.5
	body.position = pos + ra.position + ra.size * 0.5
	var shape := BoxShape3D.new()
	shape.size = Vector3(maxf(ra.size.x * 0.9, 0.1), maxf(ra.size.y, 0.1), maxf(ra.size.z * 0.9, 0.1))
	var cs := CollisionShape3D.new()
	cs.name = "Col_PropBox"
	cs.shape = shape
	body.add_child(cs)
	cs.owner = root
