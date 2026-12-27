extends Node3D
## THE FORGOTTEN - opening cinematic.
## A dedicated NOVA TOYS factory exterior built from new geometry, existing
## world props and original audio. Camera: black -> slow reveal -> push-in ->
## protagonist walks to the staff entrance -> fade -> chapter title -> A01.
## No existing room scene is modified. The player receives control in A01.

const REVEAL_START := 1.0
const REVEAL_DUR := 3.3
const FADE_OUT_START := 15.2
const FADE_OUT_DUR := 2.0
const TITLE_START := 17.15
const TITLE_FADE_IN := 1.5
const TITLE_FADE_OUT_START := 20.75
const TITLE_FADE_OUT_DUR := 0.85
const TOTAL_TIME := 21.75
const CHAR_START := 5.0
const CHAR_DOOR := 12.4
const CHAR_START_POS := Vector3(2.9, 0.02, 4.4)
const CHAR_DOOR_POS := Vector3(1.6, 0.02, -4.85)

const CAM_KEYS := [
	{"t": 0.0, "pos": Vector3(7.2, 5.6, 15.0), "tgt": Vector3(0.0, 5.1, -8.0), "fov": 48.0},
	{"t": 7.0, "pos": Vector3(3.3, 2.35, 8.2), "tgt": Vector3(0.3, 4.1, -8.0), "fov": 52.0},
	{"t": 11.0, "pos": Vector3(0.6, 2.05, 3.6), "tgt": Vector3(1.7, 2.15, -4.5), "fov": 56.0},
	{"t": 15.2, "pos": Vector3(-0.7, 1.72, 1.7), "tgt": Vector3(1.2, 1.7, -6.6), "fov": 58.0},
]

var _t: float = 0.0
var _done: bool = false
var _entering: bool = false
var _manual_time: float = -1.0
var _char_state: String = ""
var _cam: Camera3D = null
var _protag: Node3D = null
var _protag_anim: AnimationPlayer = null
var _env: Environment = null
var _entrance_light: SpotLight3D = null
var _gate_light_l: OmniLight3D = null
var _gate_light_r: OmniLight3D = null
var _flicker_mat: StandardMaterial3D = null
var _flicker_window_light: OmniLight3D = null
var _sign_label: Label3D = null
var _mats: Dictionary = {}
var _ui: CanvasLayer = null
var _ui_root: Control = null
var _fade_rect: ColorRect = null
var _letter_top: ColorRect = null
var _letter_bottom: ColorRect = null
var _place_tag: VBoxContainer = null
var _skip_btn: Button = null
var _title_overlay: Control = null
var _title_content: VBoxContainer = null
var _title_line: ColorRect = null
var _amb: AudioStreamPlayer = null
var _wind: AudioStreamPlayer = null
var _hum: AudioStreamPlayer3D = null
var _flicker_phase: float = 0.0
var _qa_hold: bool = false
var _started_logged: bool = false
var _skipped: bool = false
var _milestone: int = 0
const MILESTONES := [
	[REVEAL_START, "CINE_REVEAL"],
	[CHAR_START, "CINE_CHARACTER"],
	[FADE_OUT_START, "CINE_FADE_OUT"],
	[TITLE_START, "CINE_TITLE"],
	[TOTAL_TIME - 0.02, "CINE_TIMELINE_END"],
]


func _ready() -> void:
	Game.input_enabled_control = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_mats = _make_materials()
	_build_environment_and_camera()
	_build_factory_set()
	_build_props()
	_build_character()
	_build_audio()
	_build_ui()
	if Game.has_arg("--skip-cine"):
		_t = TOTAL_TIME - 0.6
	elif Game.has_arg("--cine-title"):
		_t = TITLE_START + 1.6
	_apply_time(_t)
	_update_flicker(0.0)
	if Game.has_arg("--qa-boot-log"):
		print("[CINE] opening ready, duration=%.2f" % TOTAL_TIME)
	var vp_cam = get_viewport().get_camera_3d() if get_viewport() != null else null
	Game.flow_check("OPENING_READY", _cam != null and _cam.current and vp_cam == _cam, "duration=%.2f cam_current=%s viewport_cam=%s fade_a=%.2f protag=%s test=%s" % [TOTAL_TIME, str(_cam != null and _cam.current), String(vp_cam.name) if vp_cam != null else "null", _fade_rect.color.a if _fade_rect != null else -1.0, str(_protag != null), Game.diag_test if Game.diag_test != "" else "-"])


func _exit_tree() -> void:
	Game.input_enabled_control = true


# ----------------------------------------------------------------------------- materials
func _mat(key: String, color: Color, rough: float = 0.85, metal: float = 0.0, emission: Color = Color(0, 0, 0), energy: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	m.metallic = metal
	if energy > 0.0:
		m.emission_enabled = true
		m.emission = emission
		m.emission_energy_multiplier = energy
	_mats[key] = m
	return m


func _make_materials() -> Dictionary:
	var d := {}
	d["facade"] = _mat("facade", Color(0.17, 0.185, 0.19), 0.92)
	d["concrete"] = _mat("concrete", Color(0.23, 0.24, 0.235), 0.88)
	d["concrete_dark"] = _mat("concrete_dark", Color(0.10, 0.11, 0.115), 0.92)
	d["asphalt"] = _mat("asphalt", Color(0.035, 0.038, 0.043), 0.82)
	d["rust"] = _mat("rust", Color(0.22, 0.105, 0.06), 0.72, 0.35)
	d["steel"] = _mat("steel", Color(0.07, 0.085, 0.095), 0.42, 0.72)
	d["steel_blue"] = _mat("steel_blue", Color(0.11, 0.16, 0.19), 0.48, 0.62)
	d["black"] = _mat("black", Color(0.006, 0.008, 0.01), 0.95)
	d["stripe"] = _mat("stripe", Color(0.44, 0.41, 0.34), 0.8)
	d["glass_dark"] = _mat("glass_dark", Color(0.025, 0.04, 0.055), 0.14, 0.25)
	d["glass_warm"] = _mat("glass_warm", Color(0.7, 0.42, 0.2), 0.5, 0.0, Color(1.0, 0.55, 0.24), 1.2)
	d["glass_cool"] = _mat("glass_cool", Color(0.2, 0.32, 0.42), 0.5, 0.0, Color(0.35, 0.56, 0.85), 1.8)
	_flicker_mat = _mat("glass_flicker", Color(0.45, 0.62, 0.8), 0.5, 0.0, Color(0.42, 0.65, 0.95), 2.2)
	d["glass_flicker"] = _flicker_mat
	d["amber"] = _mat("amber", Color(0.9, 0.55, 0.2), 0.5, 0.0, Color(1.0, 0.52, 0.18), 2.4)
	d["cool_white"] = _mat("cool_white", Color(0.55, 0.65, 0.78), 0.5, 0.0, Color(0.5, 0.65, 0.9), 1.4)
	d["moon"] = _mat("moon", Color(0.62, 0.72, 0.86), 1.0, 0.0, Color(0.62, 0.74, 0.92), 1.25)
	d["moon"].shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	d["moon"].disable_fog = true
	d["puddle"] = _mat("puddle", Color(0.025, 0.03, 0.04), 0.06, 0.55)
	return d


# ----------------------------------------------------------------------------- helpers
func _box(parent: Node, nm: String, pos: Vector3, size: Vector3, mat: Material, rot: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = nm
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi


func _cyl(parent: Node, nm: String, pos: Vector3, radius: float, height: float, mat: Material, rot: Vector3 = Vector3.ZERO, top_radius: float = -1.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = nm
	var cm := CylinderMesh.new()
	cm.bottom_radius = radius
	cm.top_radius = radius if top_radius < 0.0 else top_radius
	cm.height = height
	cm.radial_segments = 14
	cm.rings = 2
	mi.mesh = cm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi


func _label3d(parent: Node, nm: String, text_value: String, pos: Vector3, font: Font, size_px: int, pixel: float, color: Color, outline: int = 0, outline_col: Color = Color(0, 0, 0, 0.8), rot: Vector3 = Vector3.ZERO) -> Label3D:
	var l := Label3D.new()
	l.name = nm
	l.text = text_value
	l.font = font
	l.font_size = size_px
	l.pixel_size = pixel
	l.modulate = color
	l.outline_size = outline
	l.outline_modulate = outline_col
	l.shaded = false
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.position = pos
	l.rotation_degrees = rot
	parent.add_child(l)
	return l


func _place_prop(path: String, pos: Vector3, rot_y_deg: float, scale_f: float = 1.0) -> Node3D:
	if not ResourceLoader.exists(path):
		return null
	var ps: PackedScene = load(path)
	if ps == null:
		return null
	var n := ps.instantiate() as Node3D
	if n == null:
		return null
	n.position = pos
	n.rotation_degrees.y = rot_y_deg
	n.scale = Vector3(scale_f, scale_f, scale_f)
	add_child(n)
	return n


# ----------------------------------------------------------------------------- environment / camera
func _build_environment_and_camera() -> void:
	_env = Environment.new()
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color(0.006, 0.009, 0.018)
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color(0.2, 0.26, 0.37)
	_env.ambient_light_energy = 0.62
	_env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	_env.tonemap_mode = Environment.TONE_MAPPER_ACES
	_env.tonemap_exposure = 1.18
	_env.tonemap_white = 5.0
	_env.fog_enabled = true
	_env.fog_light_color = Color(0.17, 0.22, 0.3)
	_env.fog_light_energy = 0.7
	_env.fog_density = 0.014
	_env.fog_sky_affect = 0.0
	_env.glow_enabled = true
	_env.glow_intensity = 0.48
	_env.glow_strength = 0.95
	_env.glow_bloom = 0.08
	_env.glow_hdr_threshold = 0.95
	_env.adjustment_enabled = true
	_env.adjustment_contrast = 1.08
	_env.adjustment_saturation = 0.95
	_env.adjustment_brightness = 1.03

	_cam = Camera3D.new()
	_cam.name = "CinematicCamera"
	_cam.near = 0.05
	_cam.far = 160.0
	_cam.fov = 50.0
	_cam.environment = _env
	add_child(_cam)
	# Activate the camera only after it is in the tree.
	_cam.current = true
	_cam.make_current()

	# Cold moon key from camera-left, behind the viewer, gives the facade shape.
	var moon := DirectionalLight3D.new()
	moon.name = "MoonKey"
	moon.light_color = Color(0.48, 0.61, 0.86)
	moon.light_energy = 0.62
	moon.shadow_enabled = true
	moon.directional_shadow_max_distance = 60.0
	moon.rotation_degrees = Vector3(-46.0, -34.0, 0.0)
	add_child(moon)


# ----------------------------------------------------------------------------- factory exterior set
func _build_factory_set() -> void:
	var set_root := Node3D.new()
	set_root.name = "NovaToysExterior"
	add_child(set_root)

	# --- ground and markings
	_box(set_root, "Ground", Vector3(0, -0.11, 4.0), Vector3(80, 0.22, 80), _mats["asphalt"])
	for side in [-1.0, 1.0]:
		for i in 4:
			var x: float = side * (5.4 + i * 2.7)
			_box(set_root, "ParkLine", Vector3(x, 0.006, 5.8), Vector3(0.11, 0.012, 5.2), _mats["stripe"])
		_box(set_root, "ParkLineEnd", Vector3(side * 9.45, 0.006, 3.25), Vector3(8.4, 0.012, 0.11), _mats["stripe"])
	# wet pools that catch the moon and lamps
	_box(set_root, "PuddleA", Vector3(3.9, 0.008, 3.4), Vector3(4.6, 0.012, 2.1), _mats["puddle"], Vector3(0, 12, 0))
	_box(set_root, "PuddleB", Vector3(-4.6, 0.008, 1.1), Vector3(3.2, 0.012, 1.5), _mats["puddle"], Vector3(0, -18, 0))
	_box(set_root, "PuddleC", Vector3(0.6, 0.008, -2.8), Vector3(3.6, 0.012, 1.4), _mats["puddle"], Vector3(0, 4, 0))

	# --- main building mass
	var facade_z := -12.0
	_box(set_root, "MainBlock", Vector3(0, 5.55, facade_z), Vector3(28, 11.0, 8.0), _mats["facade"])
	_box(set_root, "Parapet", Vector3(0, 11.3, facade_z), Vector3(28.7, 0.55, 8.6), _mats["concrete_dark"])
	_box(set_root, "Plinth", Vector3(0, 0.45, facade_z + 4.06), Vector3(28.2, 0.9, 0.2), _mats["concrete_dark"])
	# side towers and rooftop plant
	for side in [-1.0, 1.0]:
		_box(set_root, "Tower", Vector3(side * 11.6, 8.0, -13.8), Vector3(4.3, 16.0, 5.4), _mats["concrete_dark"])
		_box(set_root, "TowerCap", Vector3(side * 11.6, 16.1, -13.8), Vector3(4.8, 0.35, 5.9), _mats["rust"])
		_cyl(set_root, "TowerVent", Vector3(side * 11.6, 17.3, -13.8), 0.55, 2.2, _mats["steel"], Vector3.ZERO, 0.42)
		_cyl(set_root, "DrainPipe", Vector3(side * 9.85, 5.6, -7.84), 0.13, 10.8, _mats["rust"])
		for k in 3:
			_box(set_root, "PipeBracket", Vector3(side * 9.85, 1.8 + k * 3.4, -7.88), Vector3(0.42, 0.12, 0.2), _mats["steel"])
	_box(set_root, "RoofUnit", Vector3(-4.6, 12.0, -13.5), Vector3(5.0, 1.4, 3.0), _mats["concrete_dark"])
	_box(set_root, "RoofUnit2", Vector3(3.4, 11.9, -14.0), Vector3(3.2, 1.1, 2.4), _mats["steel"])

	# --- entrance block, doors, canopy, steps
	var front_z := facade_z + 4.0  # -8.0
	_box(set_root, "EntranceBlock", Vector3(0, 3.65, front_z + 0.5), Vector3(7.6, 7.3, 1.1), _mats["concrete"])
	_box(set_root, "EntranceCap", Vector3(0, 7.42, front_z + 0.5), Vector3(8.3, 0.3, 1.5), _mats["concrete_dark"])
	_box(set_root, "DoorRecess", Vector3(0, 1.95, front_z + 0.98), Vector3(3.35, 3.9, 0.14), _mats["black"])
	for sx in [-1.0, 1.0]:
		_box(set_root, "DoorFrame", Vector3(sx * 1.86, 2.0, front_z + 1.1), Vector3(0.36, 4.05, 0.32), _mats["rust"])
		_box(set_root, "DoorLeaf", Vector3(sx * 0.78, 1.66, front_z + 1.12), Vector3(1.44, 3.25, 0.16), _mats["steel_blue"])
		_box(set_root, "DoorInset", Vector3(sx * 0.78, 2.42, front_z + 1.21), Vector3(0.42, 0.5, 0.05), _mats["glass_warm"])
		_box(set_root, "DoorPushBar", Vector3(sx * 0.78, 1.22, front_z + 1.23), Vector3(1.1, 0.1, 0.1), _mats["steel"])
		_box(set_root, "DoorHinge", Vector3(sx * 1.43, 1.65, front_z + 1.22), Vector3(0.08, 2.8, 0.08), _mats["rust"])
	_box(set_root, "DoorSeam", Vector3(0, 1.66, front_z + 1.215), Vector3(0.05, 3.25, 0.035), _mats["black"])
	_box(set_root, "DoorLintel", Vector3(0, 4.05, front_z + 1.1), Vector3(4.1, 0.34, 0.34), _mats["rust"])
	_box(set_root, "Canopy", Vector3(0, 4.48, front_z + 2.0), Vector3(5.8, 0.2, 2.7), _mats["steel"])
	_box(set_root, "CanopyEdge", Vector3(0, 4.54, front_z + 3.34), Vector3(5.9, 0.3, 0.14), _mats["rust"])
	_box(set_root, "CanopyLampStrip", Vector3(0, 4.35, front_z + 2.4), Vector3(2.4, 0.05, 0.16), _mats["amber"])
	for sx in [-1.0, 1.0]:
		_cyl(set_root, "CanopyRod", Vector3(sx * 2.55, 4.75, front_z + 3.0), 0.035, 1.1, _mats["steel"], Vector3(-28, 0, 0))
	_box(set_root, "StepLow", Vector3(0, 0.075, front_z + 2.35), Vector3(5.2, 0.15, 1.5), _mats["concrete"])
	_box(set_root, "StepHigh", Vector3(0, 0.16, front_z + 1.35), Vector3(4.2, 0.32, 0.9), _mats["concrete"])
	_box(set_root, "StepNosing", Vector3(0, 0.325, front_z + 0.96), Vector3(4.2, 0.035, 0.12), _mats["stripe"])

	# --- roof sign: NOVA TOYS
	_box(set_root, "SignBacking", Vector3(0, 9.25, front_z - 0.15), Vector3(12.4, 2.45, 0.34), _mats["steel"])
	_box(set_root, "SignTopBar", Vector3(0, 10.55, front_z + 0.02), Vector3(12.7, 0.14, 0.42), _mats["rust"])
	_box(set_root, "SignBottomBar", Vector3(0, 7.98, front_z + 0.02), Vector3(12.7, 0.14, 0.42), _mats["rust"])
	for sx in [-1.0, 1.0]:
		_box(set_root, "SignStrut", Vector3(sx * 4.9, 10.85, front_z - 0.4), Vector3(0.16, 1.2, 0.55), _mats["rust"], Vector3(-18, 0, 0))
		_box(set_root, "SignLampArm", Vector3(sx * 5.6, 7.05, front_z + 0.35), Vector3(0.12, 1.0, 0.12), _mats["rust"])
		_box(set_root, "SignLampHead", Vector3(sx * 5.6, 6.58, front_z + 0.65), Vector3(0.5, 0.16, 0.34), _mats["steel"], Vector3(24, 0, 0))
		_box(set_root, "SignLampGlow", Vector3(sx * 5.6, 6.48, front_z + 0.7), Vector3(0.36, 0.04, 0.2), _mats["amber"], Vector3(24, 0, 0))
	_sign_label = _label3d(set_root, "NovaToysSign", "NOVA TOYS", Vector3(0, 9.42, front_z + 0.06), UiKit.title_font(800), 320, 0.0062, Color(1.22, 1.02, 0.76, 1.0), 16, Color(0.05, 0.03, 0.02, 0.92))
	_label3d(set_root, "NovaToysStrapline", "F A C T O R Y   0 7   //   E S T .   1 9 7 1", Vector3(0, 8.16, front_z + 0.08), UiKit.body_font(600), 64, 0.0048, Color(0.92, 0.38, 0.24, 0.95))
	_label3d(set_root, "EntranceSign", "STAFF ENTRANCE  //  AUTHORISED PERSONNEL ONLY", Vector3(0, 4.08, front_z + 1.29), UiKit.body_font(600), 44, 0.0045, Color(0.82, 0.78, 0.69, 0.9), 6, Color(0.03, 0.025, 0.02, 0.85))

	# --- windows on both wings (two rows, some lit)
	var win_x := [5.2, 8.0, 10.8]
	for side in [-1.0, 1.0]:
		for i in 3:
			var x: float = side * float(win_x[i])
			_add_window(set_root, Vector3(x, 9.0, front_z - 0.04), 1.75, 2.35, _mats["glass_dark"], false)
			var lower_mat: Material = _mats["glass_dark"]
			if side < 0.0 and i == 1:
				lower_mat = _mats["glass_warm"]
			elif side > 0.0 and i == 0:
				lower_mat = _mats["glass_flicker"]
			elif side > 0.0 and i == 2:
				lower_mat = _mats["glass_warm"]
			elif side < 0.0 and i == 2:
				lower_mat = _mats["glass_cool"]
			_add_window(set_root, Vector3(x, 5.35, front_z - 0.04), 1.75, 2.05, lower_mat, true)
		# upper small lit window on each wing
		_add_window(set_root, Vector3(side * 8.0, 9.0, front_z - 0.04), 1.75, 2.35, _mats["glass_warm"] if side < 0.0 else _mats["glass_dark"], false)
	# rust streaks under sills
	for spec in [[-8.0, 7.65, 1.4], [-5.2, 7.65, 0.9], [8.0, 4.1, 1.7], [-10.8, 4.1, 1.1], [5.2, 4.1, 0.8], [-3.1, 6.0, 1.2], [3.2, 2.2, 1.1]]:
		_box(set_root, "RustStreak", Vector3(spec[0], spec[1], front_z + 0.02), Vector3(0.11, spec[2], 0.025), _mats["rust"])
	# wall pipework and electrical boxes
	_cyl(set_root, "WallPipeL", Vector3(-6.7, 4.9, front_z + 0.1), 0.07, 6.6, _mats["rust"])
	_cyl(set_root, "WallPipeR", Vector3(6.7, 3.1, front_z + 0.1), 0.07, 4.8, _mats["rust"])
	_box(set_root, "JunctionBox", Vector3(4.55, 2.4, front_z + 0.15), Vector3(0.55, 0.8, 0.28), _mats["steel"])
	_box(set_root, "JunctionLed", Vector3(4.55, 2.56, front_z + 0.31), Vector3(0.16, 0.06, 0.04), _mats["amber"])
	# blanked-out letters: faded painted panel to the left of the entrance
	_label3d(set_root, "SafetyNotice", "TOY SAFETY IS EVERYONE'S DUTY", Vector3(-8.0, 2.75, front_z + 0.03), UiKit.body_font(600), 54, 0.0045, Color(0.55, 0.48, 0.36, 0.62))

	# --- perimeter walls, gate posts and fences (foreground depth)
	for side in [-1.0, 1.0]:
		_box(set_root, "BoundaryWall", Vector3(side * 16.0, 0.85, 10.5), Vector3(11.0, 1.7, 0.45), _mats["concrete_dark"])
		_box(set_root, "BoundaryCap", Vector3(side * 16.0, 1.75, 10.5), Vector3(11.2, 0.14, 0.6), _mats["rust"])
		for k in 3:
			_box(set_root, "BoundaryPillar", Vector3(side * (10.5 + k * 5.2), 1.05, 10.5), Vector3(0.55, 2.1, 0.65), _mats["concrete"])
		# gate piers with lamp caps
		_box(set_root, "GatePier", Vector3(side * 3.6, 1.65, 10.4), Vector3(0.8, 3.3, 0.8), _mats["concrete"])
		_box(set_root, "GatePierCap", Vector3(side * 3.6, 3.36, 10.4), Vector3(1.02, 0.16, 1.02), _mats["rust"])
		_box(set_root, "GateLamp", Vector3(side * 3.6, 3.56, 10.4), Vector3(0.34, 0.28, 0.34), _mats["amber"])
		for k in 6:
			_box(set_root, "FenceBar", Vector3(side * (4.6 + k * 0.95), 0.95, 10.4), Vector3(0.045, 1.5, 0.045), _mats["steel"])
		_box(set_root, "FenceRailTop", Vector3(side * 7.0, 1.72, 10.4), Vector3(5.8, 0.07, 0.07), _mats["steel"])
		_box(set_root, "FenceRailMid", Vector3(side * 7.0, 1.05, 10.4), Vector3(5.8, 0.06, 0.06), _mats["steel"])

	# --- moon disc high over the roofline
	var moon_mesh := MeshInstance3D.new()
	moon_mesh.name = "MoonDisc"
	var qm := QuadMesh.new()
	qm.size = Vector2(7.2, 7.2)
	moon_mesh.mesh = qm
	moon_mesh.material_override = _mats["moon"]
	moon_mesh.position = Vector3(-13.5, 24.0, -46.0)
	set_root.add_child(moon_mesh)

	# --- practical lights
	_entrance_light = SpotLight3D.new()
	_entrance_light.name = "EntranceKey"
	_entrance_light.light_color = Color(1.0, 0.68, 0.4)
	_entrance_light.light_energy = 5.6
	_entrance_light.spot_range = 19.0
	_entrance_light.spot_angle = 46.0
	_entrance_light.spot_angle_attenuation = 0.7
	_entrance_light.shadow_enabled = true
	_entrance_light.shadow_bias = 0.05
	set_root.add_child(_entrance_light)
	_entrance_light.position = Vector3(0.0, 4.25, front_z + 2.0)
	_entrance_light.look_at(Vector3(0.8, 0.2, front_z + 4.8), Vector3.UP)

	var sign_wash := SpotLight3D.new()
	sign_wash.name = "SignWash"
	sign_wash.light_color = Color(0.85, 0.78, 0.68)
	sign_wash.light_energy = 2.6
	sign_wash.spot_range = 18.0
	sign_wash.spot_angle = 34.0
	sign_wash.shadow_enabled = false
	set_root.add_child(sign_wash)
	sign_wash.position = Vector3(0.0, 5.6, front_z + 5.2)
	sign_wash.look_at(Vector3(0.0, 9.3, front_z), Vector3.UP)

	# warm pools from the gate lamp caps and one cool spill from the lit window
	_gate_light_l = _omni(set_root, "GateLampL", Vector3(-3.6, 3.45, 10.1), Color(1.0, 0.64, 0.34), 2.4, 10.0)
	_gate_light_r = _omni(set_root, "GateLampR", Vector3(3.6, 3.45, 10.1), Color(1.0, 0.64, 0.34), 2.4, 10.0)
	_omni(set_root, "WindowWarmSpill", Vector3(8.0, 5.0, front_z + 1.2), Color(1.0, 0.6, 0.32), 1.3, 9.0)
	_omni(set_root, "WindowWarmSpillL", Vector3(-8.0, 5.0, front_z + 1.2), Color(1.0, 0.6, 0.32), 1.0, 8.0)
	_omni(set_root, "DrivewayFill", Vector3(0.5, 2.8, 4.0), Color(0.72, 0.62, 0.52), 0.5, 12.0)
	_flicker_window_light = _omni(set_root, "FlickerWindowSpill", Vector3(5.2, 5.0, front_z + 1.0), Color(0.42, 0.64, 0.95), 1.1, 9.0)

	# --- drifting dust in the lamp cones
	var dust := CPUParticles3D.new()
	dust.name = "DustMotes"
	dust.amount = 48
	dust.lifetime = 10.0
	dust.preprocess = 6.0
	dust.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	dust.emission_box_extents = Vector3(11.0, 2.8, 6.0)
	dust.direction = Vector3(0.25, 0.16, 0.0)
	dust.spread = 55.0
	dust.gravity = Vector3(0.04, 0.05, 0.0)
	dust.initial_velocity_min = 0.04
	dust.initial_velocity_max = 0.22
	dust.scale_amount_min = 0.035
	dust.scale_amount_max = 0.085
	dust.color = Color(0.95, 0.83, 0.64, 0.42)
	var dq := QuadMesh.new()
	dq.size = Vector2(0.07, 0.07)
	var dm := StandardMaterial3D.new()
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	dm.billboard_keep_scale = true
	dm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dm.albedo_color = Color(1.0, 0.88, 0.7, 0.55)
	dm.disable_receive_shadows = true
	dq.material = dm
	dust.mesh = dq
	dust.position = Vector3(0.0, 3.2, 1.5)
	set_root.add_child(dust)


func _omni(parent: Node, nm: String, pos: Vector3, color: Color, energy: float, rng: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.name = nm
	l.position = pos
	l.light_color = color
	l.light_energy = energy
	l.omni_range = rng
	l.omni_attenuation = 1.3
	l.shadow_enabled = false
	parent.add_child(l)
	return l


func _add_window(parent: Node, pos: Vector3, w: float, h: float, glass: Material, lower: bool) -> void:
	_box(parent, "WindowFrame", pos, Vector3(w + 0.26, h + 0.26, 0.1), _mats["concrete_dark"])
	_box(parent, "WindowGlass", pos + Vector3(0, 0, 0.065), Vector3(w, h, 0.04), glass)
	_box(parent, "WindowMullionV", pos + Vector3(0, 0, 0.095), Vector3(0.07, h, 0.04), _mats["rust"])
	_box(parent, "WindowMullionH", pos + Vector3(0, 0.1, 0.095), Vector3(w, 0.07, 0.04), _mats["rust"])
	_box(parent, "WindowSill", pos + Vector3(0, -h * 0.5 - 0.16, 0.14), Vector3(w + 0.45, 0.14, 0.34), _mats["concrete"])
	for sx in [-1.0, 1.0]:
		_box(parent, "WindowShutter", pos + Vector3(sx * (w * 0.5 + 0.25), 0, 0.1), Vector3(0.3, h + 0.2, 0.16), _mats["steel"] if not lower else _mats["concrete_dark"])


func _build_props() -> void:
	# Existing world props reused as set dressing (never modified).
	_place_prop("res://Assets/Props/SM_car.glb", Vector3(-7.6, 0.02, 6.1), 66.0, 1.0)
	_place_prop("res://Assets/Props/SM_car.glb", Vector3(8.4, 0.02, 1.2), 108.0, 1.0)
	_place_prop("res://Assets/Props/SM_tree.glb", Vector3(-18.5, 0.0, -4.0), 35.0, 1.35)
	_place_prop("res://Assets/Props/SM_tree.glb", Vector3(18.0, 0.0, -2.0), 130.0, 1.45)
	_place_prop("res://Assets/Props/SM_tree.glb", Vector3(-15.5, 0.0, 3.0), 210.0, 1.1)
	_place_prop("res://Assets/Props/SM_barrel.glb", Vector3(-2.9, 0.0, 8.6), 20.0, 1.0)
	_place_prop("res://Assets/Props/SM_crate.glb", Vector3(3.2, 0.0, 8.9), -15.0, 1.0)
	_place_prop("res://Assets/Props/SM_crate.glb", Vector3(4.1, 0.0, 8.2), 24.0, 0.85)
	_place_prop("res://Assets/Props/SM_cardboard_box.glb", Vector3(-3.8, 0.0, 8.0), 42.0, 1.0)
	# Hand-built street lamps framing the drive
	for side in [-1.0, 1.0]:
		var x: float = side * 6.9
		_cyl(self, "LampPole", Vector3(x, 2.6, 2.5), 0.075, 5.2, _mats["steel"])
		_box(self, "LampArm", Vector3(x - side * 0.55, 5.16, 2.5), Vector3(1.2, 0.08, 0.08), _mats["steel"])
		_box(self, "LampHead", Vector3(x - side * 1.15, 5.08, 2.5), Vector3(0.46, 0.14, 0.28), _mats["steel"])
		_box(self, "LampGlow", Vector3(x - side * 1.15, 4.99, 2.5), Vector3(0.32, 0.04, 0.18), _mats["amber"])
		_omni(self, "LampPool", Vector3(x - side * 1.15, 4.86, 2.6), Color(1.0, 0.66, 0.36), 2.9, 12.0)


func _build_character() -> void:
	var path := "res://Assets/Characters/Protagonist/protagonist.glb"
	if not ResourceLoader.exists(path):
		push_warning("[CINE] protagonist.glb missing")
		return
	var ps: PackedScene = load(path)
	_protag = ps.instantiate() as Node3D
	_protag.name = "Protagonist"
	add_child(_protag)
	_protag_anim = _protag.find_child("AnimationPlayer", true, false) as AnimationPlayer
	for mi in _protag.find_children("*", "MeshInstance3D", true, false):
		var mesh := mi as MeshInstance3D
		mesh.extra_cull_margin = 2.0
	if _protag_anim != null:
		if _protag_anim.has_animation("Walk"):
			_protag_anim.get_animation("Walk").loop_mode = Animation.LOOP_LINEAR
		if _protag_anim.has_animation("Idle"):
			_protag_anim.get_animation("Idle").loop_mode = Animation.LOOP_LINEAR


func _build_audio() -> void:
	_amb = Game.make_ambience_player("amb_cinematic", -2.0)
	add_child(_amb)
	if _amb.stream != null:
		_amb.play()
	_wind = Game.make_ambience_player("amb_wind_outdoor", -11.0)
	add_child(_wind)
	if _wind.stream != null:
		_wind.play()
	_hum = AudioStreamPlayer3D.new()
	_hum.name = "EntranceHum"
	_hum.stream = Game.load_audio("electric_hum_loop")
	_hum.bus = "Ambience"
	_hum.volume_db = -9.0
	_hum.unit_size = 4.0
	_hum.max_distance = 26.0
	_hum.position = Vector3(2.2, 1.6, -5.6)
	add_child(_hum)
	_hum.play()


# ----------------------------------------------------------------------------- UI
func _build_ui() -> void:
	_ui = CanvasLayer.new()
	_ui.layer = 40
	add_child(_ui)
	_ui_root = Control.new()
	_ui_root.name = "CinematicUI"
	_ui_root.theme = UiKit.make_theme()
	UiKit.full_rect(_ui_root)
	_ui_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(_ui_root)

	_letter_top = ColorRect.new()
	_letter_top.color = Color(0, 0, 0, 1)
	_letter_top.anchor_left = 0.0
	_letter_top.anchor_right = 1.0
	_letter_top.anchor_top = 0.0
	_letter_top.offset_bottom = 58
	_letter_top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui_root.add_child(_letter_top)
	_letter_bottom = ColorRect.new()
	_letter_bottom.color = Color(0, 0, 0, 1)
	_letter_bottom.anchor_left = 0.0
	_letter_bottom.anchor_right = 1.0
	_letter_bottom.anchor_top = 1.0
	_letter_bottom.anchor_bottom = 1.0
	_letter_bottom.offset_top = -58
	_letter_bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui_root.add_child(_letter_bottom)

	# location tag, lower-left above the letterbox
	_place_tag = VBoxContainer.new()
	_place_tag.name = "LocationTag"
	_place_tag.anchor_left = 0.0
	_place_tag.anchor_right = 0.0
	_place_tag.anchor_top = 1.0
	_place_tag.anchor_bottom = 1.0
	_place_tag.offset_left = 54
	_place_tag.offset_right = 700
	_place_tag.offset_top = -138
	_place_tag.offset_bottom = -78
	_place_tag.add_theme_constant_override("separation", 2)
	_place_tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui_root.add_child(_place_tag)
	var tag_row := HBoxContainer.new()
	tag_row.add_theme_constant_override("separation", 12)
	tag_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_place_tag.add_child(tag_row)
	var tag_line := ColorRect.new()
	tag_line.color = UiKit.C_RUST
	tag_line.custom_minimum_size = Vector2(34, 2)
	tag_line.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tag_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tag_row.add_child(tag_line)
	tag_row.add_child(UiKit.label("NOVA TOYS FACTORY   //   FACILITY 07   //   02:17", 22, Color(0.88, 0.83, 0.74), UiKit.body_font(600)))
	_place_tag.add_child(UiKit.label("FOREST ROAD  ·  NO SIGNAL  ·  NO RETURN", 18, Color(0.62, 0.65, 0.62), UiKit.body_font(500)))

	# black fade for the reveal and exit
	_fade_rect = ColorRect.new()
	_fade_rect.name = "FadeRect"
	_fade_rect.color = Color(0, 0, 0, 1)
	UiKit.full_rect(_fade_rect)
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui_root.add_child(_fade_rect)

	# skip button in the top bar
	_skip_btn = Button.new()
	_skip_btn.name = "SkipButton"
	_skip_btn.text = "SKIP   ›"
	_skip_btn.focus_mode = Control.FOCUS_NONE
	_skip_btn.anchor_left = 1.0
	_skip_btn.anchor_right = 1.0
	_skip_btn.offset_left = -178
	_skip_btn.offset_right = -28
	_skip_btn.offset_top = 9
	_skip_btn.offset_bottom = 49
	_skip_btn.add_theme_font_override("font", UiKit.body_font(600))
	_skip_btn.add_theme_font_size_override("font_size", 21)
	_skip_btn.add_theme_color_override("font_color", Color(0.78, 0.73, 0.65, 0.85))
	_skip_btn.add_theme_color_override("font_hover_color", Color("fff2de"))
	_skip_btn.add_theme_stylebox_override("normal", UiKit.flat_box(Color(0, 0, 0, 0), Color(0.7, 0.38, 0.2, 0.45), 0, 1, 2, 10, 4))
	_skip_btn.add_theme_stylebox_override("hover", UiKit.flat_box(Color(0.45, 0.2, 0.1, 0.9), UiKit.C_AMBER, 0, 1, 2, 10, 4))
	_skip_btn.add_theme_stylebox_override("pressed", UiKit.flat_box(Color(0.3, 0.13, 0.06, 0.95), UiKit.C_AMBER, 0, 1, 2, 10, 4))
	_skip_btn.pressed.connect(_on_skip_pressed)
	_ui_root.add_child(_skip_btn)

	# title card shown on black after the fade-out
	_title_overlay = Control.new()
	_title_overlay.name = "TitleCard"
	UiKit.full_rect(_title_overlay)
	_title_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	_title_overlay.visible = false
	_ui_root.add_child(_title_overlay)
	var tbg := ColorRect.new()
	tbg.color = Color(0.006, 0.009, 0.012, 1.0)
	UiKit.full_rect(tbg)
	tbg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_title_overlay.add_child(tbg)
	_title_content = VBoxContainer.new()
	_title_content.anchor_left = 0.0
	_title_content.anchor_right = 1.0
	_title_content.anchor_top = 0.0
	_title_content.anchor_bottom = 1.0
	_title_content.alignment = BoxContainer.ALIGNMENT_CENTER
	_title_content.add_theme_constant_override("separation", 10)
	_title_content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_title_overlay.add_child(_title_content)
	_title_content.add_child(UiKit.label("NOVA TOYS  //  FACILITY 07", 22, Color(0.82, 0.5, 0.33), UiKit.body_font(600), HORIZONTAL_ALIGNMENT_CENTER))
	_title_content.add_child(UiKit.title("THE FORGOTTEN", 92, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_CENTER, 800))
	_title_line = ColorRect.new()
	_title_line.color = UiKit.C_RUST
	_title_line.custom_minimum_size = Vector2(120, 2)
	_title_line.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_title_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_title_content.add_child(_title_line)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 8)
	_title_content.add_child(gap)
	_title_content.add_child(UiKit.title("CHAPTER I  —  THE ARRIVAL", 36, Color(0.9, 0.86, 0.78), HORIZONTAL_ALIGNMENT_CENTER, 500))
	_title_content.add_child(UiKit.label("FORGOTTEN FOREST ROAD  //  02:17", 22, Color(0.61, 0.64, 0.62), UiKit.body_font(500), HORIZONTAL_ALIGNMENT_CENTER))
	_title_overlay.gui_input.connect(func(event: InputEvent) -> void:
		if (event is InputEventScreenTouch and (event as InputEventScreenTouch).pressed) or (event is InputEventMouseButton and (event as InputEventMouseButton).pressed):
			_on_skip_pressed()
	)


func _on_skip_pressed() -> void:
	if _done or _entering:
		return
	Game.play_ui("ui_click", -8.0)
	_skipped = true
	Game.flow_log("OPENING_SKIP", "skip pressed at t=%.2f" % _t)
	_finish_and_go_to_world()


# ----------------------------------------------------------------------------- timeline
func _process(delta: float) -> void:
	_flicker_phase += delta
	if _manual_time >= 0.0:
		_apply_time(_manual_time)
		_update_flicker(_flicker_phase)
		return
	if _done:
		return
	if not _started_logged:
		_started_logged = true
		var vp_cam = get_viewport().get_camera_3d() if get_viewport() != null else null
		Game.flow_check("OPENING_START", _cam != null and _cam.current and vp_cam == _cam, "t=%.2f cam_current=%s viewport_cam=%s viewport=%s is_inside_tree=%s" % [_t, str(_cam != null and _cam.current), String(vp_cam.name) if vp_cam != null else "null", str(get_viewport().get_visible_rect().size) if get_viewport() != null else "?", str(is_inside_tree())])
	_t += delta
	_apply_time(_t)
	_update_flicker(_flicker_phase)
	while _milestone < MILESTONES.size() and _t >= float(MILESTONES[_milestone][0]) and _milestone < 4:
		var vp_cam2 = get_viewport().get_camera_3d() if get_viewport() != null else null
		Game.flow_log(String(MILESTONES[_milestone][1]), "t=%.2f cam_current=%s viewport_cam=%s fade_a=%.2f title=%s" % [_t, str(_cam != null and _cam.current), String(vp_cam2.name) if vp_cam2 != null else "null", _fade_rect.color.a if _fade_rect != null else -1.0, str(_title_overlay != null and _title_overlay.visible)])
		_milestone += 1
	if _t >= TOTAL_TIME:
		_finish_and_go_to_world()


func _ease(u: float) -> float:
	u = clampf(u, 0.0, 1.0)
	return u * u * (3.0 - 2.0 * u)


func _apply_time(t: float) -> void:
	# camera path
	var cam_pos: Vector3 = CAM_KEYS[0]["pos"]
	var cam_tgt: Vector3 = CAM_KEYS[0]["tgt"]
	var cam_fov: float = float(CAM_KEYS[0]["fov"])
	for i in range(CAM_KEYS.size() - 1):
		var a: Dictionary = CAM_KEYS[i]
		var b: Dictionary = CAM_KEYS[i + 1]
		if t >= float(a["t"]) and t <= float(b["t"]) or (i == CAM_KEYS.size() - 2 and t > float(b["t"])):
			var u := _ease((t - float(a["t"])) / (float(b["t"]) - float(a["t"])))
			cam_pos = (a["pos"] as Vector3).lerp(b["pos"] as Vector3, u)
			cam_tgt = (a["tgt"] as Vector3).lerp(b["tgt"] as Vector3, u)
			cam_fov = lerpf(float(a["fov"]), float(b["fov"]), u)
			break
	if _cam != null:
		_cam.global_position = cam_pos
		if cam_pos.distance_to(cam_tgt) > 0.1:
			_cam.look_at(cam_tgt, Vector3.UP)
		_cam.fov = cam_fov

	# protagonist walk and action
	if _protag != null:
		_protag.visible = t >= CHAR_START - 0.25
		var u := clampf((t - CHAR_START) / (CHAR_DOOR - CHAR_START), 0.0, 1.0)
		var ue := _ease(u)
		_protag.global_position = CHAR_START_POS.lerp(CHAR_DOOR_POS, ue)
		var dir := CHAR_DOOR_POS - CHAR_START_POS
		_protag.rotation.y = atan2(-dir.x, -dir.z)
		if _protag_anim != null:
			if t < CHAR_DOOR - 0.15:
				_set_char_anim("Walk")
			elif t < CHAR_DOOR + 2.35:
				_set_char_anim("DoorOpen")
			else:
				_set_char_anim("Idle")

	# reveal and fade-out
	var alpha := 1.0
	if t > REVEAL_START:
		alpha = 1.0 - _ease((t - REVEAL_START) / REVEAL_DUR)
	if t > FADE_OUT_START:
		alpha = maxf(alpha, _ease((t - FADE_OUT_START) / FADE_OUT_DUR))
	if _fade_rect != null:
		_fade_rect.color.a = clampf(alpha, 0.0, 1.0)

	# location tag
	if _place_tag != null:
		var a_in := clampf((t - 4.7) / 1.2, 0.0, 1.0)
		var a_out := clampf((9.7 - t) / 1.0, 0.0, 1.0)
		_place_tag.modulate.a = minf(a_in, a_out) if t < 17.0 else 0.0
		_place_tag.position.y = 0.0

	# skip button only while not on the title card
	if _skip_btn != null:
		_skip_btn.visible = t < TITLE_START - 0.2 and not _done

	# title card on black
	if _title_overlay != null:
		var show_title := t >= TITLE_START - 0.25
		_title_overlay.visible = show_title
		if show_title:
			var ti := _ease((t - TITLE_START) / TITLE_FADE_IN)
			var to := 1.0 - _ease((t - TITLE_FADE_OUT_START) / TITLE_FADE_OUT_DUR)
			_title_overlay.modulate.a = clampf(minf(ti, to), 0.0, 1.0)
			if _title_content != null:
				var rise := (1.0 - ti) * 16.0
				_title_content.offset_top = rise
				_title_content.offset_bottom = -rise
			if _title_line != null:
				_title_line.custom_minimum_size.x = 90.0 + 170.0 * ti
	# letterbox stays for the whole sequence
	if _letter_top != null:
		_letter_top.modulate.a = 1.0 if not show_title_visible() else 0.0
	if _letter_bottom != null:
		_letter_bottom.modulate.a = 1.0 if not show_title_visible() else 0.0


func show_title_visible() -> bool:
	return _title_overlay != null and _title_overlay.visible


func _set_char_anim(anim_name: String) -> void:
	if _protag_anim == null or _char_state == anim_name:
		return
	if not _protag_anim.has_animation(anim_name):
		return
	_char_state = anim_name
	if anim_name == "DoorOpen":
		_protag_anim.speed_scale = 1.0
		_protag_anim.play(anim_name, 0.25)
		_protag_anim.seek(0.0, true)
		_protag_anim.get_animation("DoorOpen").loop_mode = Animation.LOOP_NONE
	else:
		_protag_anim.speed_scale = 1.15 if anim_name == "Walk" else 1.0
		_protag_anim.play(anim_name, 0.3)


func _update_flicker(t: float) -> void:
	# warm entrance light and cool window flicker with rare dips, in sync
	var dip := 1.0
	var ph := fmod(t, 6.4)
	if ph < 0.10 or (ph > 0.22 and ph < 0.29) or (ph > 0.36 and ph < 0.40):
		dip = 0.38
	var shimmer := 0.92 + 0.08 * sin(t * 5.3) + 0.04 * sin(t * 17.1)
	if _entrance_light != null:
		_entrance_light.light_energy = 5.6 * (0.55 + 0.45 * dip) * shimmer
	if _flicker_mat != null:
		_flicker_mat.emission_energy_multiplier = 2.2 * dip
	if _flicker_window_light != null:
		_flicker_window_light.light_energy = 1.1 * dip
	if _sign_label != null:
		var s := 0.96 + 0.04 * sin(t * 1.7) + 0.02 * sin(t * 23.0)
		_sign_label.modulate = Color(1.22 * s, 1.02 * s, 0.76 * s, 1.0)
	if _gate_light_l != null:
		_gate_light_l.light_energy = 2.4 * (0.95 + 0.05 * sin(t * 2.3))
	if _gate_light_r != null:
		_gate_light_r.light_energy = 2.4 * (0.95 + 0.05 * sin(t * 2.3 + 0.9))


func _finish_and_go_to_world() -> void:
	if _done or _entering or _qa_hold:
		return
	_entering = true
	_done = true
	Game.input_enabled_control = true
	Game.note_opening_finish(_t, "skip" if _skipped else "timeline")
	if Game.diag_test == "opening_only":
		Game.finish_opening_only_test(self)
		return
	Game.flow_log("OPENING_ENTER_WORLD", "t=%.2f test=%s" % [_t, Game.diag_test if Game.diag_test != "" else "-"])
	await get_tree().create_timer(0.15).timeout
	var ok: bool = await Game.change_scene(Game.GAME_WORLD, "ENTERING THE FACILITY...", "Chapter I — The Arrival  //  Forgotten Forest Road", 0.35, Game.FlowState.LOADING_WORLD)
	if not ok:
		Game.flow_log("OPENING_ENTER_WORLD_FAIL", "Game.change_scene returned false; see ERROR above")


# ----------------------------------------------------------------------------- QA helpers
func qa_freeze_at(time_sec: float, hide_cinematic_ui: bool = false) -> void:
	_qa_hold = true
	_manual_time = clampf(time_sec, 0.0, TOTAL_TIME)
	_t = _manual_time
	if _ui != null:
		_ui.visible = not hide_cinematic_ui
	_apply_time(_manual_time)
	_update_flicker(_manual_time)


func qa_resume_free(time_sec: float = -1.0) -> void:
	_qa_hold = false
	_manual_time = -1.0
	if _ui != null:
		_ui.visible = true
	if time_sec >= 0.0:
		_t = time_sec
