extends SceneTree
## Builds the A07 Toy Showroom vertical-slice scene from the GLB kit + PBR materials.
## Run: godot --headless --path <project> -s res://Scripts/Editor/build_a07_scene.gd
##
## Coordinates: Blender metres (x, y, z) -> Godot (x, z, -y) via the GLB export.

const A07_GLB := "res://Assets/Architecture/A07_Showroom.glb"
const A07_COL := "res://Assets/Architecture/COL_A07.glb"
const MAT_DIR := "res://Assets/Materials/"
const LIGHT_DIR := "res://Assets/Lighting/"
const OUT_SCENE := "res://Scenes/Areas/A07_Toy_Showroom.tscn"

# Original A07 point lights from exports/unity/unity_lights.json (Blender metres, watt, rgb).
const LIGHTS := [
	{"name": "L_A07_0", "pos": Vector3(-65.0, 4.4, -110.0), "color": [1.0, 0.74, 0.46], "power": 575.0},
	{"name": "L_A07_1", "pos": Vector3(-76.25, 4.2, -113.6), "color": [1.0, 0.82, 0.56], "power": 650.0},
	{"name": "L_A07_2", "pos": Vector3(-71.75, 4.2, -102.4), "color": [1.0, 0.82, 0.56], "power": 575.0},
	{"name": "L_A07_3", "pos": Vector3(-67.25, 4.2, -113.6), "color": [1.0, 0.82, 0.56], "power": 650.0},
	{"name": "L_A07_4", "pos": Vector3(-62.75, 4.2, -102.4), "color": [1.0, 0.82, 0.56], "power": 575.0},
	{"name": "L_A07_5", "pos": Vector3(-58.25, 4.2, -113.6), "color": [1.0, 0.82, 0.56], "power": 650.0},
	{"name": "L_A07_6", "pos": Vector3(-53.75, 4.2, -102.4), "color": [1.0, 0.82, 0.56], "power": 575.0},
	{"name": "L_A07_7", "pos": Vector3(-49.25, 4.2, -113.6), "color": [1.0, 0.82, 0.56], "power": 650.0},
]

var _mat_cache := {}


func _initialize() -> void:
	var ok := _build()
	print("[GODOT_A07] ", "OK" if ok else "FAILED")
	quit(0 if ok else 1)


func _build() -> bool:
	_load_mat_names()
	var root := Node3D.new()
	root.name = "A07_Toy_Showroom"

	# --- Architecture (GLB instance, material overrides by material name)
	var glb: PackedScene = load(A07_GLB)
	if glb == null:
		push_error("missing " + A07_GLB)
		return false
	var arch := glb.instantiate()
	arch.name = "Architecture"
	root.add_child(arch)
	arch.owner = root
	root.set_editable_instance(arch, true)
	var stats := _apply_materials(arch)
	_emit_node_positions(arch)

	# --- Collision (trimesh from the collision GLB)
	var body := StaticBody3D.new()
	body.name = "Collision"
	body.collision_layer = 1
	body.collision_mask = 0
	root.add_child(body)
	body.owner = root
	var col_scene: PackedScene = load(A07_COL)
	if col_scene != null:
		var col_root: Node = col_scene.instantiate()
		var col_meshes := col_root.find_children("*", "MeshInstance3D", true, false)
		for cm in col_meshes:
			var mi := cm as MeshInstance3D
			if mi.mesh == null:
				continue
			var cs := CollisionShape3D.new()
			cs.name = "A07_Collision"
			var shape := mi.mesh.create_trimesh_shape()
			if shape != null:
				shape.backface_collision = true
				cs.shape = shape
				body.add_child(cs)
				cs.owner = root
		col_root.free()
	else:
		# fall back: trimesh of the visual architecture
		for m in arch.find_children("*", "MeshInstance3D", true, false):
			var mi2 := m as MeshInstance3D
			if mi2.mesh != null:
				var cs2 := CollisionShape3D.new()
				var sh := mi2.mesh.create_trimesh_shape()
				if sh != null:
					cs2.shape = sh
					body.add_child(cs2)
					cs2.owner = root

	# --- Lighting
	var lighting := Node3D.new()
	lighting.name = "Lighting"
	root.add_child(lighting)
	lighting.owner = root
	var shadow_idx := 0
	for i in LIGHTS.size():
		var d: Dictionary = LIGHTS[i]
		var l := OmniLight3D.new()
		l.name = d["name"]
		l.position = d["pos"]
		l.light_color = Color(d["color"][0], d["color"][1], d["color"][2])
		l.light_energy = clampf(float(d["power"]) / 110.0, 1.32, 6.6)
		l.omni_range = 15.5
		l.omni_attenuation = 1.15
		l.light_specular = 0.45
		l.shadow_enabled = shadow_idx < 4
		l.shadow_bias = 0.06
		l.shadow_normal_bias = 1.2
		l.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID
		l.shadow_blur = 1.6
		if l.shadow_enabled:
			shadow_idx += 1
		lighting.add_child(l)
		l.owner = root

	# Cold fill (very low) so the shadows keep readable shape instead of pure black.
	var fill := OmniLight3D.new()
	fill.name = "Fill_Cold_Center"
	fill.position = Vector3(-65.0, 5.9, -108.0)
	fill.light_color = Color(0.55, 0.68, 0.9)
	fill.light_energy = 1.4
	fill.omni_range = 27.6
	fill.omni_attenuation = 0.9
	fill.light_specular = 0.2
	fill.shadow_enabled = false
	lighting.add_child(fill)
	fill.owner = root

	# Emergency red accents at the emergency light prop and the exit sign side.
	var red_pos := _find_node_center(arch, "UPG_A07_emergency_light_16")
	if red_pos == Vector3.ZERO:
		red_pos = Vector3(-80.5, 3.6, -121.0)
	var red := OmniLight3D.new()
	red.name = "Emergency_Red_A"
	red.position = red_pos + Vector3(0, -0.25, 0)
	red.light_color = Color(1.0, 0.09, 0.05)
	red.light_energy = 1.54
	red.omni_range = 8.5
	red.omni_attenuation = 1.45
	red.light_specular = 0.5
	red.shadow_enabled = false
	lighting.add_child(red)
	red.owner = root

	var red2 := OmniLight3D.new()
	red2.name = "Emergency_Red_B"
	red2.position = Vector3(-48.6, 3.3, -92.6)
	red2.light_color = Color(1.0, 0.09, 0.05)
	red2.light_energy = 1.32
	red2.omni_range = 7.5
	red2.omni_attenuation = 1.45
	red2.light_specular = 0.4
	red2.shadow_enabled = false
	lighting.add_child(red2)
	red2.owner = root

	# Cold spill from the two corridor doors on the north wall (dark doorways stay readable).
	for dp in [Vector3(-73.0, 1.7, -123.0), Vector3(-59.0, 1.7, -123.0)]:
		var spill := OmniLight3D.new()
		spill.name = "DoorSpill_Cold"
		spill.position = dp
		spill.light_color = Color(0.45, 0.6, 0.85)
		spill.light_energy = 1.02
		spill.omni_range = 6.3
		spill.omni_attenuation = 1.3
		spill.light_specular = 0.3
		spill.shadow_enabled = false
		lighting.add_child(spill)
		spill.owner = root

	# --- Environment + post
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(LIGHT_DIR))
	var env := _make_environment()
	var env_path := LIGHT_DIR + "A07_Environment.tres"
	ResourceSaver.save(env, env_path)
	env.take_over_path(env_path)
	var we := WorldEnvironment.new()
	we.name = "WorldEnvironment"
	we.environment = load(env_path)
	root.add_child(we)
	we.owner = root

	# --- Reflection probe (room interior)
	var probe := ReflectionProbe.new()
	probe.name = "ReflectionProbe_A07"
	probe.position = Vector3(-65.0, 2.9, -108.0)
	probe.size = Vector3(36.0, 7.4, 32.0)
	probe.origin_offset = Vector3(0.0, 0.2, 0.0)
	probe.box_projection = true
	probe.interior = true
	probe.enable_shadows = true
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.intensity = 0.85
	probe.max_distance = 42.0
	probe.blend_distance = 0.6
	probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	root.add_child(probe)
	probe.owner = root

	# --- Main camera (upgrade camera: Blender loc (-48.3, 93.5, 2.25) -> target (-65.88, 108.3, 1.27), 16 mm)
	var cam := Camera3D.new()
	cam.name = "MainCamera"
	cam.position = Vector3(-48.3, 2.25, -93.5)
	cam.look_at_from_position(cam.position, Vector3(-65.88, 1.27, -108.3), Vector3.UP)
	cam.fov = 64.7
	cam.near = 0.05
	cam.far = 90.0
	cam.current = true
	var attr := CameraAttributesPractical.new()
	attr.dof_blur_far_enabled = true
	attr.dof_blur_far_distance = 24.0
	attr.dof_blur_far_transition = 14.0
	attr.dof_blur_amount = 0.03
	cam.attributes = attr
	root.add_child(cam)
	cam.owner = root

	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://Scenes/Areas/"))
	var packed := PackedScene.new()
	var perr := packed.pack(root)
	if perr != OK:
		push_error("pack failed %d" % perr)
		return false
	var serr := ResourceSaver.save(packed, OUT_SCENE)
	if serr != OK:
		push_error("save failed %d" % serr)
		return false
	print("[GODOT_A07] saved ", OUT_SCENE, " surfaces=", stats, " materials_loaded=", _mat_cache.size())
	root.free()
	return true


func _load_mat_names() -> void:
	_mat_cache.clear()
	var da := DirAccess.open(MAT_DIR)
	if da == null:
		push_error("no materials dir: " + MAT_DIR)
		return
	for f in da.get_files():
		if f.ends_with(".tres"):
			var m: Material = load(MAT_DIR + f)
			if m != null:
				_mat_cache[m.resource_name] = m


func _apply_materials(node: Node) -> int:
	var n := 0
	for c in node.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var mat := mi.get_active_material(i)
			if mat == null:
				continue
			var nm := mat.resource_name
			var key := nm
			if not _mat_cache.has(key):
				key = nm.split(".")[0]
			if _mat_cache.has(key):
				mi.set_surface_override_material(i, _mat_cache[key])
				n += 1
			else:
				push_warning("no Godot material for surface material '%s' on %s" % [nm, mi.name])
	return n


func _find_node_center(root: Node, name_part: String) -> Vector3:
	for c in root.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if String(mi.name).begins_with(name_part) and mi.mesh != null:
			var xf := Transform3D.IDENTITY
			var n: Node = mi
			while n != root and n != null and n is Node3D:
				xf = (n as Node3D).transform * xf
				n = n.get_parent()
			return xf * mi.get_aabb().get_center()
	return Vector3.ZERO


func _emit_node_positions(arch: Node) -> void:
	for c in arch.find_children("*", "MeshInstance3D", true, false):
		var mi := c as MeshInstance3D
		if String(mi.name).begins_with("UPG_A07_") and mi.mesh != null:
			pass


func _make_environment() -> Environment:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.008, 0.009, 0.012)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.1725, 0.1875, 0.2325)
	env.ambient_light_energy = 1.44
	env.ambient_light_sky_contribution = 0.0
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.55
	env.tonemap_white = 4.2
	env.glow_enabled = true
	env.glow_intensity = 0.5
	env.glow_strength = 0.9
	env.glow_bloom = 0.04
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	env.glow_hdr_threshold = 1.25
	env.glow_hdr_scale = 2.0
	env.set("glow_levels/1", 0.0)
	env.set("glow_levels/2", 0.3)
	env.set("glow_levels/3", 0.8)
	env.set("glow_levels/4", 0.6)
	env.set("glow_levels/5", 0.35)
	env.set("glow_levels/6", 0.15)
	# Depth fog: thin cold haze, Mobile renderer supports depth/height fog (not volumetric).
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_density = 0.00648
	env.fog_light_color = Color(0.36, 0.40, 0.48)
	env.fog_light_energy = 0.78
	env.fog_sun_scatter = 0.0
	env.fog_sky_affect = 0.0
	env.fog_aerial_perspective = 0.0
	# Cinematic colour grade: cool shadows, controlled contrast, slightly desaturated.
	env.adjustment_enabled = true
	env.adjustment_brightness = 1.05
	env.adjustment_contrast = 1.02
	env.adjustment_saturation = 0.9
	env.volumetric_fog_enabled = false
	env.ssao_enabled = false
	env.ssr_enabled = false
	env.sdfgi_enabled = false
	return env
