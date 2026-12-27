extends Node
## THE FORGOTTEN - global game state (autoload "Game").
## Owns settings, save data, audio, input actions, fades and loading transitions.

signal settings_changed
signal flow_state_changed(state: int)
signal flow_error(message: String)

const TITLE := "THE FORGOTTEN"
const VERSION := "1.4.0"
const SAVE_PATH := "user://save_game.json"
const SETTINGS_PATH := "user://settings.cfg"
const AUDIO_DIR := "res://Assets/Audio/"
const MAIN_MENU := "res://Scenes/UI/MainMenu.tscn"
const OPENING := "res://Scenes/Cinematic/OpeningCinematic.tscn"
const GAME_WORLD := "res://Scenes/Game/GameWorld.tscn"

# Game-flow state machine. Every scene change and every New Game run passes
# through these states; a watchdog turns a silent stall into a visible error.
enum FlowState { IDLE, STARTING, OPENING, LOADING_WORLD, INITIALIZING_PLAYER, GAMEPLAY, TEST_DONE, ERROR }
const FLOW_STATE_NAMES: Array[String] = ["IDLE", "STARTING", "OPENING", "LOADING_WORLD", "INITIALIZING_PLAYER", "GAMEPLAY", "TEST_DONE", "ERROR"]
const FLOW_TIMEOUTS := {FlowState.STARTING: 25.0, FlowState.OPENING: 45.0, FlowState.LOADING_WORLD: 30.0, FlowState.INITIALIZING_PLAYER: 25.0}
const FLOW_LOG_PATH := "user://flow_log.txt"
const FLOW_LOG_MAX_BYTES := 262144
const DIAG_OVERLAY_SCRIPT := preload("res://Scripts/UI/diag_overlay.gd")

const CHAPTERS := [
	{"num": 1, "roman": "I", "scene": "res://Scenes/Chapters/Chapter01_TheArrival.tscn", "title": "THE ARRIVAL", "subtitle": "NOVA TOYS  //  FOREST ROAD  //  02:17", "start_room": "A01", "amb": "amb_factory_hum"},
	{"num": 2, "roman": "II", "scene": "res://Scenes/Chapters/Chapter02_ThePlayground.tscn", "title": "THE PLAYGROUND", "subtitle": "NOVA TOYS  //  SHOWROOM FLOOR  //  02:41", "start_room": "A07", "amb": "amb_factory_hum"},
	{"num": 3, "roman": "III", "scene": "res://Scenes/Chapters/Chapter03_TheDescent.tscn", "title": "THE DESCENT", "subtitle": "NOVA TOYS  //  LOWER LEVELS  //  03:06", "start_room": "A13", "amb": "amb_tunnel_drone"},
	{"num": 4, "roman": "IV", "scene": "res://Scenes/Chapters/Chapter04_TheForgottenTruth.tscn", "title": "THE FORGOTTEN TRUTH", "subtitle": "NOVA TOYS  //  THE CORE  //  03:34", "start_room": "A19", "amb": "amb_tunnel_drone"},
]

const AREA_NAMES := {
	"A01": "Forgotten Forest Road", "A02": "Abandoned Parking Lot", "A03": "Security Checkpoint", "A04": "Loading Dock",
	"A05": "Main Reception", "A06": "Office Wing", "A07": "Toy Showroom", "A08": "Assembly Hall", "A09": "Packaging Hall",
	"A10": "Main Warehouse", "A11": "Toy Testing Arena", "A12": "Maintenance Workshop", "A13": "Power Station",
	"A14": "Pipe Network", "A15": "Water Treatment Facility", "A16": "Flooded Tunnels", "A17": "Cargo Elevator",
	"A18": "Underground Storage", "A19": "Research Wing", "A20": "Experiment Chambers", "A21": "Medical Section",
	"A22": "Memory Archive", "A23": "Security Control Center", "A24": "The Core",
	"S01": "Office Storage Room", "S02": "Warehouse Vault", "S03": "Tunnel Shrine", "S04": "Research File Room",
	"S05": "Archive Vault", "S06": "Core Alcove",
}

const DEFAULT_SETTINGS := {
	"master": 0.9, "music": 0.65, "sfx": 0.9, "sensitivity": 1.0,
	"brightness": 0.75, "quality": 2, "motion": 1, "touch_ui": 0, "diag_panel": 0,
}

var settings: Dictionary = {}
var save_data: Dictionary = {}
var args: PackedStringArray = PackedStringArray()
var current_chapter: int = 1
var current_room: String = "A01"
var collected_docs: Array = []
var inspected: Array = []
var input_enabled_control: bool = true
var _audio_cache: Dictionary = {}
var _sfx_pool: Array = []
var _sfx_next: int = 0
var _overlay: CanvasLayer = null
var _fade_rect: ColorRect = null
var _loading_box: Control = null
var _loading_label: Label = null
var _loading_bar: ColorRect = null
var _loading_bar_bg: ColorRect = null
var _loading_tip: Label = null
var _fade_tween: Tween = null
var _transitioning: bool = false
var _boot_done: bool = false

# --- flow / diagnostics state
var flow_state: int = FlowState.IDLE
var flow_state_since_ms: int = 0
var flow_state_elapsed: float = 0.0
var flow_last_ok: String = "APP_START"
var flow_last_ok_ms: int = 0
var flow_last_error: String = ""
var flow_error_at: String = ""
var flow_scene_load: String = ""
var flow_scene_load_ms: int = 0
var opening_complete_count: int = 0
var diag_test: String = ""
var diag_test_result: String = ""
var diag_fresh_spawn: bool = false
var diag_world: Dictionary = {}
var _diag_overlay: CanvasLayer = null
var _flow_error_layer: CanvasLayer = null
var _flow_error_body: Label = null
var _flow_notice_layer: CanvasLayer = null
var _flow_notice_title: Label = null
var _flow_notice_body: Label = null
var _last_flow_request: Dictionary = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	args = OS.get_cmdline_user_args()
	_setup_input()
	_setup_audio()
	load_settings()
	load_save()
	_ensure_overlay()
	apply_settings()
	flow_state_since_ms = Time.get_ticks_msec()
	flow_last_ok_ms = flow_state_since_ms
	_boot_done = true
	_ensure_diag_overlay()
	flow_log("APP_START", "version=%s godot=%s os=%s model=%s renderer=%s adapter=%s viewport=%s window=%s userdir=%s args=%s" % [VERSION, Engine.get_version_info().get("string", "?"), OS.get_name(), OS.get_model_name(), render_info(), RenderingServer.get_video_adapter_name(), str(get_viewport().get_visible_rect().size) if get_viewport() != null else "?", str(DisplayServer.window_get_size()), ProjectSettings.globalize_path("user://"), str(args)])


func _setup_input() -> void:
	var binds := {
		"move_forward": [KEY_W, KEY_UP], "move_back": [KEY_S, KEY_DOWN], "move_left": [KEY_A, KEY_LEFT], "move_right": [KEY_D, KEY_RIGHT],
		"sprint": [KEY_SHIFT], "crouch": [KEY_CTRL, KEY_C], "interact": [KEY_E], "flashlight": [KEY_F], "pause": [KEY_ESCAPE],
		"ui_skip": [KEY_SPACE],
	}
	for action in binds.keys():
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for key in binds[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(action, ev)
	# Gamepad: left stick / A / X / shoulder buttons.
	var axis_ev := InputEventJoypadMotion.new()
	axis_ev.axis = JOY_AXIS_LEFT_X
	axis_ev.axis_value = 1.0
	InputMap.action_add_event("move_right", axis_ev)
	axis_ev = InputEventJoypadMotion.new()
	axis_ev.axis = JOY_AXIS_LEFT_X
	axis_ev.axis_value = -1.0
	InputMap.action_add_event("move_left", axis_ev)


func _setup_audio() -> void:
	for bus_name in ["Music", "SFX", "Ambience", "UI"]:
		if AudioServer.get_bus_index(bus_name) == -1:
			AudioServer.add_bus()
			var idx := AudioServer.bus_count - 1
			AudioServer.set_bus_name(idx, bus_name)
			AudioServer.set_bus_send(idx, "Master")
	for i in 10:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		_sfx_pool.append(p)


# ----------------------------------------------------------------------------- settings
func load_settings() -> void:
	settings = DEFAULT_SETTINGS.duplicate(true)
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) == OK:
		for key in DEFAULT_SETTINGS.keys():
			settings[key] = cfg.get_value("settings", key, DEFAULT_SETTINGS[key])
	if has_arg("--fresh-settings"):
		settings = DEFAULT_SETTINGS.duplicate(true)


func save_settings() -> void:
	var cfg := ConfigFile.new()
	for key in settings.keys():
		cfg.set_value("settings", key, settings[key])
	cfg.save(SETTINGS_PATH)


func set_setting(key: String, value: Variant, emit: bool = true) -> void:
	settings[key] = value
	apply_settings(emit)
	save_settings()


func apply_settings(emit: bool = true) -> void:
	_apply_bus("Master", float(settings.get("master", 0.9)))
	_apply_bus("Music", float(settings.get("music", 0.65)))
	_apply_bus("SFX", float(settings.get("sfx", 0.9)))
	_apply_bus("UI", float(settings.get("sfx", 0.9)))
	_apply_bus("Ambience", float(settings.get("sfx", 0.9)))
	if emit:
		settings_changed.emit()


func _apply_bus(bus_name: String, linear: float) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx >= 0:
		AudioServer.set_bus_mute(idx, linear <= 0.001)
		AudioServer.set_bus_volume_db(idx, linear_to_db(clampf(linear, 0.001, 1.0)))


func brightness_overlay_alpha() -> float:
	return (1.0 - clampf(float(settings.get("brightness", 0.75)), 0.3, 1.0)) * 0.20


func motion_scale() -> float:
	return [1.0, 0.45, 0.0][clampi(int(settings.get("motion", 1)), 0, 2)]


func quality_scale() -> float:
	return [0.72, 0.86, 1.0][clampi(int(settings.get("quality", 2)), 0, 2)]


func is_touch_ui() -> bool:
	var mode := int(settings.get("touch_ui", 0))
	if mode == 1 or has_arg("--touch-ui"):
		return true
	if mode == 2:
		return false
	return DisplayServer.is_touchscreen_available() or OS.has_feature("mobile")


# ----------------------------------------------------------------------------- args
func has_arg(flag: String) -> bool:
	return args.has(flag)


func arg_value(prefix: String, default_value: String = "") -> String:
	for a in args:
		if a.begins_with(prefix):
			return a.substr(prefix.length())
	return default_value


# ----------------------------------------------------------------------------- audio
func load_audio(sound: String) -> AudioStream:
	var key := sound
	if _audio_cache.has(key):
		return _audio_cache[key]
	var path := AUDIO_DIR + sound + ".ogg"
	if not ResourceLoader.exists(path):
		push_warning("[AUDIO] missing " + path)
		return null
	var st: AudioStream = load(path)
	if st is AudioStreamOggVorbis:
		# Ambient files are authored as seamless loops; one-shots must not loop.
		(st as AudioStreamOggVorbis).loop = sound.begins_with("amb_") or sound == "electric_hum_loop"
	_audio_cache[key] = st
	return st


func play_ui(sound: String = "ui_click", db: float = 0.0) -> void:
	_play_on_bus(sound, "UI", db, 1.0)


func play_sfx(sound: String = "ui_click", db: float = 0.0, pitch: float = 1.0) -> void:
	_play_on_bus(sound, "SFX", db, pitch)


func _play_on_bus(sound: String, bus: String, db: float, pitch: float) -> void:
	var st := load_audio(sound)
	if st == null:
		return
	var player: AudioStreamPlayer = null
	for p in _sfx_pool:
		if not (p as AudioStreamPlayer).playing:
			player = p
			break
	if player == null:
		player = _sfx_pool[_sfx_next % _sfx_pool.size()]
		_sfx_next += 1
	player.bus = bus
	player.stream = st
	player.volume_db = db
	player.pitch_scale = pitch
	player.play()


func make_ambience_player(sound: String, db: float = -8.0, bus: String = "Ambience") -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	p.stream = load_audio(sound)
	p.volume_db = db
	return p


# ----------------------------------------------------------------------------- save data
func load_save() -> void:
	save_data = {}
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if f == null:
		return
	var parsed = JSON.parse_string(f.get_as_text())
	if parsed is Dictionary and int(parsed.get("chapter", 0)) >= 1 and int(parsed.get("chapter", 0)) <= 4:
		save_data = parsed
		collected_docs = save_data.get("collected_docs", [])
		inspected = save_data.get("inspected", [])
	else:
		save_data = {}


func has_save() -> bool:
	return not save_data.is_empty() and int(save_data.get("chapter", 0)) >= 1


func write_save(chapter_num: int, room: String, pos: Vector3, yaw: float, battery: float = 100.0, extra: Dictionary = {}) -> void:
	var chapter_changed := int(save_data.get("chapter", 0)) != chapter_num or String(save_data.get("room", "")) != room
	save_data = {
		"version": 1, "chapter": chapter_num, "room": room, "position": [pos.x, pos.y, pos.z],
		"yaw": yaw, "battery": battery, "collected_docs": collected_docs.duplicate(), "inspected": inspected.duplicate(),
		"timestamp": int(Time.get_unix_time_from_system()), "saved_at": Time.get_datetime_string_from_system(false, true),
	}
	for key in extra.keys():
		save_data[key] = extra[key]
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(save_data, " "))
	return


func update_progress_arrays() -> void:
	if not save_data.is_empty():
		save_data["collected_docs"] = collected_docs.duplicate()
		save_data["inspected"] = inspected.duplicate()


func clear_save() -> void:
	save_data = {}
	collected_docs = []
	inspected = []
	if FileAccess.file_exists(SAVE_PATH):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE_PATH))


func chapter_info(chapter_num: int) -> Dictionary:
	return CHAPTERS[clampi(chapter_num - 1, 0, CHAPTERS.size() - 1)]


func area_label(room_id: String) -> String:
	return AREA_NAMES.get(room_id, room_id)


func format_time(ts: int) -> String:
	if ts <= 0:
		return ""
	var d := Time.get_datetime_dict_from_unix_time(ts)
	return "%04d-%02d-%02d %02d:%02d" % [d.year, d.month, d.day, d.hour, d.minute]


# ----------------------------------------------------------------------------- overlays / transitions
func _ensure_overlay() -> void:
	if _overlay != null:
		return
	_overlay = CanvasLayer.new()
	_overlay.layer = 90
	_overlay.name = "GameOverlay"
	add_child(_overlay)
	var root := Control.new()
	root.name = "OverlayRoot"
	UiKit.full_rect(root)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.add_child(root)

	# Loading screen
	_loading_box = Control.new()
	_loading_box.name = "LoadingBox"
	UiKit.full_rect(_loading_box)
	_loading_box.visible = false
	_loading_box.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(_loading_box)
	var bg := ColorRect.new()
	bg.color = Color("05080a")
	UiKit.full_rect(bg)
	_loading_box.add_child(bg)
	var center := VBoxContainer.new()
	center.set_anchors_preset(Control.PRESET_CENTER)
	center.position = Vector2(-330, -150)
	center.custom_minimum_size = Vector2(660, 300)
	center.alignment = BoxContainer.ALIGNMENT_CENTER
	center.add_theme_constant_override("separation", 14)
	_loading_box.add_child(center)
	var mark := UiKit.label("N O V A   T O Y S   //   F A C I L I T Y   0 7", 20, UiKit.C_RUST, null, HORIZONTAL_ALIGNMENT_CENTER)
	center.add_child(mark)
	center.add_child(UiKit.title("THE FORGOTTEN", 54, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_CENTER, 700))
	center.add_child(UiKit.hsep(Color(0.75, 0.35, 0.18, 0.7), 2))
	_loading_label = UiKit.label("DESCENDING INTO THE DARK...", 24, UiKit.C_DIM, null, HORIZONTAL_ALIGNMENT_CENTER)
	center.add_child(_loading_label)
	var bar_wrap := Control.new()
	bar_wrap.custom_minimum_size = Vector2(460, 6)
	bar_wrap.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	center.add_child(bar_wrap)
	_loading_bar_bg = ColorRect.new()
	_loading_bar_bg.color = Color(0.16, 0.19, 0.2, 0.9)
	_loading_bar_bg.position = Vector2(0, 0)
	_loading_bar_bg.size = Vector2(460, 4)
	bar_wrap.add_child(_loading_bar_bg)
	_loading_bar = ColorRect.new()
	_loading_bar.color = UiKit.C_RUST
	_loading_bar.position = Vector2(0, 0)
	_loading_bar.size = Vector2(0, 4)
	bar_wrap.add_child(_loading_bar)
	_loading_tip = UiKit.label("", 22, UiKit.C_FAINT, null, HORIZONTAL_ALIGNMENT_CENTER)
	_loading_tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_loading_tip.custom_minimum_size = Vector2(620, 0)
	center.add_child(_loading_tip)

	# Fade rect (drawn above everything, including loading box)
	_fade_rect = ColorRect.new()
	_fade_rect.name = "FadeRect"
	_fade_rect.color = Color(0, 0, 0, 0)
	UiKit.full_rect(_fade_rect)
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_fade_rect)


func fade_to_black(duration: float = 0.45) -> void:
	_ensure_overlay()
	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_STOP
	_fade_tween = create_tween()
	_fade_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_fade_tween.tween_property(_fade_rect, "color:a", 1.0, duration)
	# Wait on a timer, not tween.finished: a killed tween never emits finished.
	await get_tree().create_timer(duration).timeout


func fade_from_black(duration: float = 0.6) -> void:
	_ensure_overlay()
	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_fade_tween = create_tween()
	_fade_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_fade_tween.tween_property(_fade_rect, "color:a", 0.0, duration)
	await get_tree().create_timer(duration).timeout
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE


func set_black(alpha: float) -> void:
	_ensure_overlay()
	_fade_rect.color.a = clampf(alpha, 0.0, 1.0)


func loading_show(title_text: String, tip: String = "", progress: float = 0.0) -> void:
	_ensure_overlay()
	_loading_label.text = title_text
	_loading_tip.text = tip
	_loading_bar.size.x = 460.0 * clampf(progress, 0.0, 1.0)
	_loading_box.visible = true
	_loading_box.modulate.a = 1.0
	_fade_rect.color.a = 0.0


func loading_progress(value: float) -> void:
	_loading_bar.size.x = 460.0 * clampf(value, 0.0, 1.0)


func loading_hide() -> void:
	_loading_box.visible = false


# ----------------------------------------------------------------------------- flow state machine / diagnostics
func scene_name() -> String:
	var tree := get_tree()
	if tree != null and tree.current_scene != null:
		return String(tree.current_scene.name)
	return "none"


func render_info() -> String:
	# Godot 4.3 has no RenderingServer.get_current_rendering_method(); use the
	# active renderer's feature tag instead ("opengl3" = Compatibility, "vulkan").
	if OS.has_feature("opengl3"):
		return "gl_compatibility/%s" % ("opengles3" if OS.has_feature("opengl3_es") else "opengl3")
	if OS.has_feature("vulkan"):
		return "mobile_or_forward/vulkan"
	return "unknown"


func flow_state_name() -> String:
	return FLOW_STATE_NAMES[clampi(flow_state, 0, FLOW_STATE_NAMES.size() - 1)]


func flow_log(stage: String, detail: String = "") -> void:
	var now := Time.get_ticks_msec()
	var line := "[%s.%03d] t=%.2f scene=%s state=%s | %s | %s" % [Time.get_time_string_from_system(), now % 1000, now / 1000.0, scene_name(), flow_state_name(), stage, detail]
	print("[FLOW] ", line)
	_write_flow_log(line)


func _write_flow_log(line: String) -> void:
	if FileAccess.file_exists(FLOW_LOG_PATH):
		var chk := FileAccess.open(FLOW_LOG_PATH, FileAccess.READ)
		if chk != null:
			var too_big := chk.get_length() > FLOW_LOG_MAX_BYTES
			chk.close()
			if too_big:
				DirAccess.rename_absolute(ProjectSettings.globalize_path(FLOW_LOG_PATH), ProjectSettings.globalize_path("user://flow_log_prev.txt"))
	var f := FileAccess.open(FLOW_LOG_PATH, FileAccess.READ_WRITE)
	if f == null:
		f = FileAccess.open(FLOW_LOG_PATH, FileAccess.WRITE)
		if f == null:
			return
	f.seek_end()
	f.store_line(line)
	f.close()


func read_flow_log(max_lines: int = 160) -> String:
	if not FileAccess.file_exists(FLOW_LOG_PATH):
		return "(no flow log yet: %s)" % ProjectSettings.globalize_path(FLOW_LOG_PATH)
	var f := FileAccess.open(FLOW_LOG_PATH, FileAccess.READ)
	if f == null:
		return "(cannot open flow log)"
	var lines := f.get_as_text().split("\n", false)
	f.close()
	var start := maxi(0, lines.size() - max_lines)
	return "\n".join(lines.slice(start))


func clear_flow_log() -> void:
	for p in [FLOW_LOG_PATH, "user://flow_log_prev.txt"]:
		if FileAccess.file_exists(p):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(p))
	flow_log("LOG_CLEARED", "flow log cleared from the diagnostics menu")


func flow_check(stage: String, ok: bool, detail: String = "") -> bool:
	flow_log(stage + (" ok" if ok else " FAIL"), detail)
	return ok


func set_flow_state(state: int, last_ok: String = "") -> void:
	if flow_state != state:
		flow_state = state
		flow_state_since_ms = Time.get_ticks_msec()
		flow_state_elapsed = 0.0
		flow_state_changed.emit(state)
	if last_ok != "":
		flow_last_ok = last_ok
		flow_last_ok_ms = Time.get_ticks_msec()


func note_opening_finish(t: float, reason: String) -> void:
	opening_complete_count += 1
	flow_log("OPENING_FINISH", "count=%d t=%.2f reason=%s" % [opening_complete_count, t, reason])


func note_gameplay_ready() -> void:
	var previous := flow_state_name()
	if flow_state in [FlowState.STARTING, FlowState.OPENING, FlowState.LOADING_WORLD, FlowState.INITIALIZING_PLAYER]:
		set_flow_state(FlowState.GAMEPLAY, "GAMEPLAY_FIRST_FRAME")
	flow_log("GAMEPLAY", "previous_state=%s room=%s renderer=%s test=%s paused=%s" % [previous, current_room, render_info(), diag_test if diag_test != "" else "-", str(get_tree().paused) if get_tree() != null else "?"])


func _process(delta: float) -> void:
	flow_state_elapsed += delta
	if not FLOW_TIMEOUTS.has(flow_state):
		return
	if flow_state_elapsed > float(FLOW_TIMEOUTS[flow_state]):
		_fail_flow("TIMEOUT in state %s after %.1fs (scene=%s, last ok=%s)" % [flow_state_name(), flow_state_elapsed, scene_name(), flow_last_ok])


# ----------------------------------------------------------------------------- flow entry points
func start_new_game() -> bool:
	if _transitioning:
		flow_log("NEW_GAME_IGNORED", "a transition is already running")
		return false
	if flow_state == FlowState.ERROR or flow_state == FlowState.TEST_DONE:
		_hide_flow_error()
		_hide_flow_notice()
		flow_state = FlowState.IDLE
	flow_log("NEW_GAME_CALLBACK", "start_new_game entered")
	_last_flow_request = {"kind": "new_game"}
	diag_test = "full_flow"
	diag_test_result = ""
	diag_fresh_spawn = true
	diag_world = {}
	opening_complete_count = 0
	flow_log("SAVE_INIT_START", "clearing previous save and resetting progress")
	clear_save()
	current_chapter = 1
	current_room = "A01"
	flow_log("SAVE_INIT_DONE", "save cleared; chapter=1 room=A01")
	return await change_scene(OPENING, "NOVA TOYS  //  FACILITY 07", "Forest Road. 02:17. The gates are open.", 0.4, FlowState.OPENING)


func resume_from_checkpoint(chapter_num: int = 0, room_id: String = "") -> bool:
	if _transitioning:
		flow_log("CONTINUE_IGNORED", "a transition is already running")
		return false
	if flow_state == FlowState.ERROR or flow_state == FlowState.TEST_DONE:
		_hide_flow_error()
		_hide_flow_notice()
		flow_state = FlowState.IDLE
	load_save()
	if chapter_num <= 0:
		chapter_num = int(save_data.get("chapter", 1))
	if room_id == "":
		room_id = String(save_data.get("room", "A01"))
	current_chapter = clampi(chapter_num, 1, 4)
	current_room = room_id
	_last_flow_request = {"kind": "continue", "chapter": current_chapter, "room": current_room}
	diag_test = ""
	diag_test_result = ""
	diag_fresh_spawn = false
	diag_world = {}
	flow_log("CONTINUE_START", "chapter=%d room=%s" % [current_chapter, current_room])
	return await change_scene(GAME_WORLD, "RESTORING CHECKPOINT...", "Chapter %s — %s" % [chapter_info(current_chapter)["roman"], chapter_info(current_chapter)["title"]], 0.35, FlowState.LOADING_WORLD)


func test_direct_a01() -> bool:
	# TEST A: original A01 through the original GameWorld, without menu, New Game
	# callback, save/checkpoint initialisation or opening cinematic.
	if _transitioning:
		return false
	if flow_state == FlowState.ERROR or flow_state == FlowState.TEST_DONE:
		_hide_flow_error()
		_hide_flow_notice()
		flow_state = FlowState.IDLE
	_last_flow_request = {"kind": "test_a01"}
	diag_test = "a01"
	diag_test_result = ""
	diag_fresh_spawn = true
	diag_world = {}
	opening_complete_count = 0
	current_chapter = 1
	current_room = "A01"
	flow_log("TEST_A_START", "direct A01 start; bypasses main menu, New Game callback, save init and opening cinematic")
	flow_log("SAVE_INIT_SKIPPED", "test A does not read or write checkpoints")
	return await change_scene(GAME_WORLD, "TEST A  //  DIRECT A01 START", "Bypassing menu, save and opening cinematic", 0.25, FlowState.LOADING_WORLD)


func test_opening_only() -> bool:
	# TEST B: the original opening cinematic only. When it finishes it shows a
	# visible 2D result card instead of loading the world.
	if _transitioning:
		return false
	if flow_state == FlowState.ERROR or flow_state == FlowState.TEST_DONE:
		_hide_flow_error()
		_hide_flow_notice()
		flow_state = FlowState.IDLE
	_last_flow_request = {"kind": "test_opening"}
	diag_test = "opening_only"
	diag_test_result = ""
	diag_fresh_spawn = false
	diag_world = {}
	opening_complete_count = 0
	flow_log("TEST_B_START", "opening cinematic only; world load is skipped until CONTINUE TO A01 is pressed")
	flow_log("SAVE_INIT_SKIPPED", "test B does not read or write checkpoints")
	return await change_scene(OPENING, "TEST B  //  OPENING CINEMATIC ONLY", "Cinematic plays; world load skipped", 0.25, FlowState.OPENING)


func finish_opening_only_test(cine: Node) -> void:
	var cam_ok := false
	var cam_pos := "?"
	if cine != null:
		var cam = cine.get("_cam")
		if cam is Camera3D:
			var c3: Camera3D = cam
			cam_ok = c3.current and get_viewport() != null and get_viewport().get_camera_3d() == c3
			cam_pos = str(c3.global_position)
	var fade_a := -1.0
	if cine != null:
		var fr = cine.get("_fade_rect")
		if fr is ColorRect:
			fade_a = (fr as ColorRect).color.a
	if cine != null and cine.has_method("qa_freeze_at"):
		cine.call("qa_freeze_at", 21.75)
	diag_test_result = "TEST B: cinematic complete x%d, camera current=%s (pos %s)" % [opening_complete_count, str(cam_ok), cam_pos]
	flow_log("TEST_B_CINEMATIC_COMPLETE", "count=%d cam_current=%s cam_pos=%s fade_a=%.2f" % [opening_complete_count, str(cam_ok), cam_pos, fade_a])
	set_flow_state(FlowState.TEST_DONE, "TEST_B_CINEMATIC_COMPLETE")
	_show_flow_notice("TEST B COMPLETE  //  OPENING CINEMATIC", [
		"The opening cinematic ran to its end.",
		"Cinematic 3D camera current: %s" % ("YES" if cam_ok else "NO"),
		"Camera position: %s" % cam_pos,
		"Fade overlay alpha at the end: %.2f" % fade_a,
		"Completion callback count: %d (must be 1)" % opening_complete_count,
		"The screen now shows this 2D result card. If the 3D cinematic was visible before this card, Test B passed.",
	], [{"label": "CONTINUE TO A01", "action": "test_b_continue"}, {"label": "BACK TO MENU", "action": "test_b_menu"}])


# ----------------------------------------------------------------------------- scene transition
func change_scene(path: String, loading_title: String = "DESCENDING INTO THE DARK...", tip: String = "", fade_time: float = 0.35, target_state: int = -1, show_loading: bool = true) -> bool:
	# Single-flight transition: fade -> load -> instantiate -> swap -> verify -> reveal.
	# The old scene is removed only after the new scene is in the tree.
	if _transitioning:
		flow_log("SCENE_CHANGE_IGNORED", "transition already running; path=" + path)
		return false
	_transitioning = true
	_hide_flow_error()
	_hide_flow_notice()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var next_state := target_state
	if next_state < 0:
		next_state = FlowState.IDLE if path == MAIN_MENU else FlowState.STARTING
	set_flow_state(FlowState.STARTING, "SCENE_CHANGE_START")
	flow_log("SCENE_LOAD_START", "path=%s target_state=%s fade=%.2fs" % [path, FLOW_STATE_NAMES[next_state], fade_time])
	var t0 := Time.get_ticks_msec()
	await fade_to_black(fade_time)
	if show_loading:
		loading_show(loading_title, tip, 0.05)
	else:
		_fade_rect.color.a = 0.0
	await get_tree().process_frame
	var loaded: Dictionary = await _load_scene_resource(path, 25.0)
	var packed = loaded.get("scene", null)
	if not (packed is PackedScene):
		_fail_flow("Scene resource failed to load: %s (%s)" % [path, String(loaded.get("error", "unknown"))])
		return false
	flow_scene_load = path
	flow_scene_load_ms = Time.get_ticks_msec() - t0
	flow_log("SCENE_RESOURCE_LOADED", "%s in %d ms" % [path, flow_scene_load_ms])
	var new_scene: Node = (packed as PackedScene).instantiate()
	if new_scene == null:
		_fail_flow("Scene instantiate failed: " + path)
		return false
	var tree := get_tree()
	var old_scene := tree.current_scene
	var old_name := "none"
	if old_scene != null:
		old_name = String(old_scene.name)
	set_flow_state(next_state, "SCENE_CHANGE_START")
	loading_progress(0.95)
	# The new scene is fully instantiated at this point. Detach the old scene from
	# the root first, so the new scene keeps its own node name when the same
	# scene is loaded again. The old scene is freed only after the swap.
	if old_scene != null and old_scene != new_scene:
		tree.root.remove_child(old_scene)
	tree.root.add_child(new_scene)
	if String(new_scene.name).begins_with("@"):
		new_scene.name = path.get_file().get_basename()
	tree.current_scene = new_scene
	if old_scene != null and old_scene != new_scene:
		old_scene.queue_free()
	flow_log("SCENE_SWAPPED", "old=%s new=%s total=%d ms" % [old_name, new_scene.name, Time.get_ticks_msec() - t0])
	await get_tree().process_frame
	await get_tree().process_frame
	loading_progress(1.0)
	loading_hide()
	# Release the single-flight lock once the new scene is current and visible, so
	# an early New Game tap (or a scene's own deferred start) is not dropped while
	# the reveal fade is still finishing. The fade rect still blocks stray taps.
	_transitioning = false
	flow_log("SCENE_CHANGE_DONE", "scene=%s state=%s loading=%d ms total=%d ms" % [new_scene.name, flow_state_name(), flow_scene_load_ms, Time.get_ticks_msec() - t0])
	await fade_from_black(0.6)
	return true


func _load_scene_resource(path: String, timeout_sec: float) -> Dictionary:
	# Load the scene on the main thread. The threaded ResourceLoader reported
	# spurious "Parse Error: Failed." errors for small .tscn scenes on Linux
	# headless runs; the scenes here are small, so a direct load is reliable.
	# (timeout_sec is kept for API compatibility; see scene_timeout.)
	if not ResourceLoader.exists(path):
		return {"scene": null, "error": "scene not found: %s" % path}
	var t0 := Time.get_ticks_msec()
	loading_progress(0.2)
	var ps: PackedScene = load(path)
	loading_progress(1.0)
	if ps == null:
		return {"scene": null, "error": "scene failed to load: %s" % path}
	flow_log("SCENE_LOAD_MS", "%s load=%d ms" % [path, Time.get_ticks_msec() - t0])
	return {"scene": ps, "error": ""}


func is_transitioning() -> bool:
	return _transitioning


func goto_main_menu(from_boot: bool = false) -> void:
	if _transitioning:
		flow_log("MENU_IGNORED", "a transition is already running")
		return
	if not from_boot:
		diag_test = ""
		diag_test_result = ""
		diag_fresh_spawn = false
		diag_world = {}
	flow_log("MAIN_MENU_OPEN", "from_boot=%s" % str(from_boot))
	if from_boot:
		await change_scene(MAIN_MENU, "", "", 0.0, FlowState.IDLE, false)
	else:
		await change_scene(MAIN_MENU, "RETURNING TO THE SURFACE...", "", 0.35, FlowState.IDLE)


# ----------------------------------------------------------------------------- failure / result cards
func _fail_flow(message: String) -> void:
	flow_log("ERROR", message)
	flow_last_error = message
	flow_error_at = Time.get_time_string_from_system()
	_transitioning = false
	var tree := get_tree()
	if tree != null:
		tree.paused = false
	loading_hide()
	if _fade_rect != null:
		_fade_rect.color.a = 0.0
		_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	flow_state = FlowState.ERROR
	flow_state_since_ms = Time.get_ticks_msec()
	flow_state_elapsed = 0.0
	_show_flow_error()
	if _diag_overlay != null and _diag_overlay.has_method("refresh"):
		_diag_overlay.call("refresh")
	flow_error.emit(message)


func _show_flow_error() -> void:
	_ensure_overlay()
	if _flow_error_layer == null:
		_flow_error_layer = CanvasLayer.new()
		_flow_error_layer.name = "FlowErrorLayer"
		_flow_error_layer.layer = 95
		_flow_error_layer.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(_flow_error_layer)
		var dim := ColorRect.new()
		dim.color = Color(0.02, 0.01, 0.01, 0.93)
		UiKit.full_rect(dim)
		_flow_error_layer.add_child(dim)
		var center := CenterContainer.new()
		UiKit.full_rect(center)
		_flow_error_layer.add_child(center)
		var panel := PanelContainer.new()
		panel.custom_minimum_size = Vector2(900, 0)
		panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.06, 0.045, 0.045, 0.98), Color(0.85, 0.32, 0.24, 0.9), 0, 1, 3, 36, 28))
		center.add_child(panel)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 12)
		panel.add_child(v)
		v.add_child(UiKit.label("THE FORGOTTEN  //  GAME FLOW STOPPED", 20, Color(0.95, 0.45, 0.32), UiKit.body_font(600)))
		v.add_child(UiKit.title("THE FLOW DID NOT COMPLETE", 40, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700))
		v.add_child(UiKit.hsep(Color(0.6, 0.3, 0.22, 0.6), 1))
		_flow_error_body = UiKit.label("", 22, Color(0.95, 0.9, 0.84))
		_flow_error_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_flow_error_body.custom_minimum_size = Vector2(820, 0)
		v.add_child(_flow_error_body)
		var hint := UiKit.label("The full trace is saved to user://flow_log.txt. Open DIAGNOSTICS > VIEW FLOW LOG from the main menu.", 18, UiKit.C_DIM)
		hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		hint.custom_minimum_size = Vector2(820, 0)
		v.add_child(hint)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		v.add_child(row)
		var retry := UiKit.small_button("RETRY", 240)
		retry.name = "FlowErrorRetry"
		retry.pressed.connect(retry_last_flow)
		row.add_child(retry)
		var menu := UiKit.small_button("MAIN MENU", 260)
		menu.name = "FlowErrorMenu"
		menu.pressed.connect(return_to_menu_from_error)
		row.add_child(menu)
	if _flow_error_body != null:
		_flow_error_body.text = "%s\n\nstate=%s   scene=%s\nlast ok=%s   time=%s\nGodot %s   %s   %s" % [flow_last_error, flow_state_name(), scene_name(), flow_last_ok, flow_error_at, Engine.get_version_info().get("string", "?"), render_info(), OS.get_name()]
	_flow_error_layer.visible = true


func _hide_flow_error() -> void:
	if _flow_error_layer != null:
		_flow_error_layer.visible = false


func _show_flow_notice(title_text: String, lines: Array, buttons: Array) -> void:
	_ensure_overlay()
	if _flow_notice_layer == null:
		_flow_notice_layer = CanvasLayer.new()
		_flow_notice_layer.name = "FlowNoticeLayer"
		_flow_notice_layer.layer = 96
		_flow_notice_layer.process_mode = Node.PROCESS_MODE_ALWAYS
		add_child(_flow_notice_layer)
		var dim := ColorRect.new()
		dim.color = Color(0.01, 0.014, 0.018, 0.94)
		UiKit.full_rect(dim)
		_flow_notice_layer.add_child(dim)
		var center := CenterContainer.new()
		UiKit.full_rect(center)
		_flow_notice_layer.add_child(center)
		var panel := PanelContainer.new()
		panel.custom_minimum_size = Vector2(940, 0)
		panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.045, 0.063, 0.075, 0.985), Color(0.5, 0.38, 0.28, 0.6), 0, 1, 3, 36, 28))
		center.add_child(panel)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 12)
		panel.add_child(v)
		_flow_notice_title = UiKit.title("TEST RESULT", 38, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700)
		v.add_child(_flow_notice_title)
		v.add_child(UiKit.hsep(Color(0.55, 0.38, 0.26, 0.6), 1))
		_flow_notice_body = UiKit.label("", 23, Color(0.9, 0.88, 0.82))
		_flow_notice_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_flow_notice_body.custom_minimum_size = Vector2(860, 0)
		v.add_child(_flow_notice_body)
		var row := HBoxContainer.new()
		row.name = "NoticeButtons"
		row.add_theme_constant_override("separation", 14)
		v.add_child(row)
	_flow_notice_title.text = title_text
	_flow_notice_body.text = "\n".join(PackedStringArray(lines))
	var row2 := _flow_notice_layer.find_child("NoticeButtons", true, false)
	if row2 != null:
		for c in row2.get_children():
			c.queue_free()
		for b in buttons:
			var btn := UiKit.small_button(String(b["label"]), 300)
			var act := String(b["action"])
			btn.pressed.connect(func() -> void: _on_notice_action(act))
			row2.add_child(btn)
	_flow_notice_layer.visible = true


func _hide_flow_notice() -> void:
	if _flow_notice_layer != null:
		_flow_notice_layer.visible = false


func _on_notice_action(action: String) -> void:
	_hide_flow_notice()
	flow_log("TEST_B_ACTION", action)
	match action:
		"test_b_continue":
			diag_test = "full_flow_after_b"
			diag_fresh_spawn = true
			diag_test_result = ""
			current_chapter = 1
			current_room = "A01"
			_last_flow_request = {"kind": "new_game"}
			flow_state = FlowState.IDLE
			await change_scene(GAME_WORLD, "ENTERING THE FACILITY...", "Chapter I — The Arrival  //  Forgotten Forest Road", 0.35, FlowState.LOADING_WORLD)
		_:
			await return_to_menu_from_error()


func return_to_menu_from_error() -> void:
	_hide_flow_error()
	_hide_flow_notice()
	flow_state = FlowState.IDLE
	flow_state_since_ms = Time.get_ticks_msec()
	flow_state_elapsed = 0.0
	diag_test = ""
	diag_test_result = ""
	diag_fresh_spawn = false
	diag_world = {}
	flow_log("RETURN_TO_MENU", "from error/result card")
	await change_scene(MAIN_MENU, "RETURNING TO THE SURFACE...", "", 0.2, FlowState.IDLE)


func retry_last_flow() -> void:
	_hide_flow_error()
	_hide_flow_notice()
	flow_state = FlowState.IDLE
	flow_last_error = ""
	var kind := String(_last_flow_request.get("kind", ""))
	flow_log("RETRY", "kind=" + kind)
	if _transitioning:
		return
	match kind:
		"new_game", "full_flow":
			await start_new_game()
		"test_a01":
			await test_direct_a01()
		"test_opening":
			await test_opening_only()
		"continue":
			await resume_from_checkpoint(int(_last_flow_request.get("chapter", 0)), String(_last_flow_request.get("room", "")))
		_:
			await return_to_menu_from_error()


# ----------------------------------------------------------------------------- diagnostics panel
func diag_available() -> bool:
	return OS.is_debug_build() or has_arg("--diag") or int(settings.get("diag_panel", 0)) != 0


func diag_panel_enabled() -> bool:
	var mode := int(settings.get("diag_panel", 0))
	if mode == 1:
		return true
	if mode == 2:
		return false
	return OS.is_debug_build() or has_arg("--diag")


func set_diag_panel(enabled: bool) -> void:
	settings["diag_panel"] = 1 if enabled else 2
	save_settings()
	_ensure_diag_overlay()
	if _diag_overlay != null:
		_diag_overlay.visible = enabled
		if _diag_overlay.has_method("refresh"):
			_diag_overlay.call("refresh")
	flow_log("DIAG_PANEL", "enabled=" + str(enabled))


func _ensure_diag_overlay() -> void:
	if _diag_overlay == null and diag_panel_enabled():
		_diag_overlay = DIAG_OVERLAY_SCRIPT.new()
		_diag_overlay.name = "FlowDiagOverlay"
		add_child(_diag_overlay)
	elif _diag_overlay != null:
		_diag_overlay.visible = diag_panel_enabled()


func diag_text() -> String:
	var now := Time.get_ticks_msec()
	var tree := get_tree()
	var scene_txt := scene_name()
	var vp := get_viewport()
	var vp_size := Vector2.ZERO
	var cam_txt := "none"
	if vp != null:
		vp_size = vp.get_visible_rect().size
		var c := vp.get_camera_3d()
		if c != null:
			cam_txt = "%s current=%s" % [String(c.name), str(c.current)]
	var lines: Array[String] = []
	lines.append("FLOW DIAG  //  [%s]  %.1fs in state  //  test=%s" % [flow_state_name(), flow_state_elapsed, diag_test if diag_test != "" else "-"])
	lines.append("scene=%s  chapter=%d room=%s" % [scene_txt, current_chapter, current_room])
	lines.append("lastOK=%s (%.1fs ago)" % [flow_last_ok, (now - flow_last_ok_ms) / 1000.0])
	lines.append("load=%s (%d ms)" % [flow_scene_load if flow_scene_load != "" else "-", flow_scene_load_ms])
	if diag_world.is_empty():
		lines.append("world=-  player=-  camera3d=%s" % cam_txt)
	else:
		lines.append("world=%s  player_init=%s  pos=%s  meshes=%s" % [String(diag_world.get("room", "-")), str(diag_world.get("player_init", false)), str(diag_world.get("player_pos", "-")), str(diag_world.get("meshes", "-"))])
		lines.append("camera3d=%s  cam_ok=%s" % [cam_txt, str(diag_world.get("camera_current", false))])
	lines.append("viewport=%s  window=%s  renderer=%s  paused=%s  trans=%s" % [str(vp_size), str(DisplayServer.window_get_size()), render_info(), str(tree.paused) if tree != null else "?", str(_transitioning)])
	lines.append("error=%s" % (flow_last_error if flow_last_error != "" else "-"))
	if diag_test_result != "":
		lines.append("result=" + diag_test_result)
	return "\n".join(lines)
