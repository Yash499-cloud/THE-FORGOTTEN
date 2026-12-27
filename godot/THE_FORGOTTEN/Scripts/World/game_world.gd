extends Node3D
## THE FORGOTTEN - playable world controller.
## Loads the existing chapter scenes (54 rooms are never edited), places the
## first-person player, builds interaction targets from existing nodes, saves
## checkpoints, and moves between chapters through three physical access doors.

const WORLD_JSON := "res://Settings/world_build.json"
const PLAYER_SCRIPT := preload("res://Scripts/World/player.gd")
const HUD_SCRIPT := preload("res://Scripts/UI/hud.gd")
const TOUCH_SCRIPT := preload("res://Scripts/UI/touch_controls.gd")
const PAUSE_SCRIPT := preload("res://Scripts/UI/pause_menu.gd")

const SPAWNS := {
	1: {"pos": Vector3(0.0, 0.08, 54.0), "yaw": 0.0, "room": "A01"},
	2: {"pos": Vector3(-49.4, 0.08, -108.0), "yaw": deg_to_rad(90.0), "room": "A07"},
	3: {"pos": Vector3(-223.2, 0.08, -117.0), "yaw": deg_to_rad(90.0), "room": "C12"},
	4: {"pos": Vector3(-459.4, -20.92, -120.0), "yaw": deg_to_rad(90.0), "room": "A19"},
}

const GATES := [
	{"id": "GATE_1_2", "chapter": 1, "to_chapter": 2, "pos": Vector3(-44.7, 1.0, -108.0), "door_pos": Vector3(-46.82, 0.0, -108.0),
	 "prompt": "OPEN DOOR  //  CHAPTER II — THE PLAYGROUND", "title": "SHOWROOM SERVICE DOOR",
	 "body": "A cold steel door closes off the showroom wing. A faded notice reads: NOVA TOYS // STAFF ACCESS // AUTHORISED PERSONNEL ONLY. Something on the far side keeps a slow, patient rhythm."},
	{"id": "GATE_2_3", "chapter": 2, "to_chapter": 3, "pos": Vector3(-219.4, 1.0, -117.0), "door_pos": Vector3(-220.82, 0.0, -117.0),
	 "prompt": "OPEN DOOR  //  CHAPTER III — THE DESCENT", "title": "LOWER LEVEL ACCESS",
	 "body": "The stairwell door is heavier than the others. Cold air rises from below, carrying the smell of wet concrete and old machinery."},
	{"id": "GATE_3_4", "chapter": 3, "to_chapter": 4, "pos": Vector3(-455.4, -20.0, -120.0), "door_pos": Vector3(-456.82, -21.0, -120.0),
	 "prompt": "OPEN DOOR  //  CHAPTER IV — THE FORGOTTEN TRUTH", "title": "RESEARCH WING SEAL",
	 "body": "A yellowed biohazard strip crosses the frame. Beyond it the lights are colder, and a single red lamp pulses behind frosted glass."},
]

const DOCUMENTS := {
	"S01": {"title": "INCIDENT REPORT — SHIFT B", "body": "02:03. The line did not stop. It was stopped.\n\nAt the end of the night shift every toy on the showroom floor was found turned toward the east wall. No worker admitted giving the order. The cameras for that hour show only static.\n\nManagement instruction: keep the floor closed until the display is reset. Do not let the night crew back in."},
	"S02": {"title": "SHIPPING MANIFEST — LOT 07", "body": "Forty crates left the dock after midnight. The receiving slips were never signed.\n\nEach crate held the same model. Each model carried the same small voice box. The line supervisor wrote one note in the margin before the shipment left:\n\n\"They all say the same name. We never programmed a name.\""},
	"S03": {"title": "MAINTENANCE LOG — TUNNEL 3", "body": "Water came up faster than the pumps could take it. The lower doors were sealed from the inside.\n\nThe crew was told the experiment was almost finished. They were told someone would come back for them. The last entry is only a time: 03:11.\n\nThe shrine lamp was still burning when the tunnel was closed."},
	"S04": {"title": "SUBJECT FILE — BLUE", "body": "Blue responded to the tone before the light. It remembered the room. It remembered the people.\n\nThe file ends with a handwritten line in the margin:\n\n\"It is still asking for them.\"\n\nDo not attempt to answer it."},
	"S05": {"title": "ARCHIVE INDEX — MEMORY 09", "body": "Item 09 was removed from the public report before release.\n\nOriginal line: \"Do not sell the toys to homes with children.\"\n\nThe archive kept the true copy. Someone has circled two words in red ink: WITH CHILDREN."},
	"S06": {"title": "LAST MEMO — DR. VOSS", "body": "If you are reading this, the core is still listening.\n\nTurn back, or turn it off. Do not let it finish the sentence.\n\nIf the hum stops, do not look at the door. It has already learned your footsteps.\n\n— E. Voss"},
}

const INSPECTABLES := {
	"A03": {"id": "PZ01", "short": "COLOUR ACCESS BOARD", "pattern": "clue_board_sequence", "title": "PUZZLE 01 — COLOUR-CODED SECURITY ACCESS",
		"body": "Clue board: four colour tiles in order — blue, red, yellow, green. Paper pips count 1 to 4.\n\nA matching access panel sits beside the board with four colour buttons.\n\nFIELD NOTE: The station is still armed. The clue is recorded for reference."},
	"A05": {"id": "PZ02", "short": "FUSE PANEL", "pattern": "fuse_panel", "title": "PUZZLE 02 — MISSING FUSE / RECEPTION BUS",
		"body": "A six-socket fuse panel hangs open. Two sockets are empty. A single spare fuse lies on the floor in front of it.\n\nClue board: fit the fuse into the empty socket that matches the unlit bus indicator.\n\nFIELD NOTE: The panel has no power. The clue is recorded for reference."},
	"A07": {"id": "PZ03", "short": "TOY DISPLAY BOARD", "pattern": "clue_board_sequence", "title": "PUZZLE 03 — TOY DISPLAY SEQUENCE",
		"body": "Clue board: four numbered colour tiles — blue, red, yellow, green.\n\nThe central toy display repeats the same four colours, but out of order.\n\nFIELD NOTE: The display is untouched. The clue is recorded for reference."},
	"A08": {"id": "PZ04", "short": "ASSEMBLY CONTROL BOARD", "pattern": "clue_board_sequence", "title": "PUZZLE 04 — ASSEMBLY MACHINE SEQUENCE",
		"body": "Clue board: start the line in order — blue, red, yellow, green.\n\nThe console beside it has four matching buttons and a lever. The conveyor is stopped.\n\nFIELD NOTE: The machine has no power. The clue is recorded for reference."},
	"A09": {"id": "PZ05", "short": "SYMBOL MATCHING BOARD", "pattern": "clue_board_symbols", "title": "PUZZLE 05 — SYMBOL AND BOX MATCHING",
		"body": "Clue board: red square, blue circle, yellow triangle, green cross. Order pips mark 1 to 4.\n\nFour packing boxes carry the same emblems.\n\nFIELD NOTE: Packing is halted. The clue is recorded for reference."},
	"A12": {"id": "PZ06", "short": "PRESSURE GAUGE BOARD", "pattern": "clue_board_gauges", "title": "PUZZLE 06 — VALVE AND PRESSURE GAUGE",
		"body": "Clue board: three coloured dials and needle angles — orange 30 degrees, teal 0 degrees, red 60 degrees.\n\nThe manifold wheels use the same three colours.\n\nFIELD NOTE: The pressure is dead. The clue is recorded for reference."},
	"A13": {"id": "PZ07", "short": "SWITCHBOARD CLUE", "pattern": "clue_board_switches", "title": "PUZZLE 07 — POWER SWITCH ARRANGEMENT",
		"body": "Clue board: four coloured tiles with alternating lever direction, in order — blue, orange, red, green.\n\nFour large levers sit on the switchboard, left to right in the same colours.\n\nFIELD NOTE: The switchboard is live but jammed. The clue is recorded for reference."},
	"A19": {"id": "PZ08", "short": "EXPERIMENT CLUE BOARD", "pattern": "clue_board_experiment", "title": "PUZZLE 08 — EXPERIMENT IDENTIFICATION",
		"body": "Clue board: three specimen tubes — green, blue, red. Blue is highlighted.\n\nThe research console and specimen containers stand beside it.\n\nFIELD NOTE: Identify blue here, then confirm blue at the memory archive terminal in A22. Recorded for reference."},
	"A22": {"id": "PZ08_A22", "short": "MEMORY ARCHIVE TERMINAL", "pattern": "memory_archive", "title": "PUZZLE 08 — MEMORY ARCHIVE ACCESS",
		"body": "The memory archive terminal waits for an answer: blue, green, or red.\n\nClue board beside it repeats the specimen comparison from the research wing.\n\nFIELD NOTE: The terminal is in standby. The clue is recorded for reference."},
}

var _world: Dictionary = {}
var _rooms: Dictionary = {}
var _chapter_rooms: Dictionary = {}
var _name_to_id: Dictionary = {}
var _world_root: Node3D = null
var _chapter_root: Node3D = null
var _gate_root: Node3D = null
var _player: CharacterBody3D = null
var _hud: CanvasLayer = null
var _touch: CanvasLayer = null
var _pause: CanvasLayer = null
var _interactables: Array = []
var _interact_lights: Array = []
var _current_target: Dictionary = {}
var _current_room: String = ""
var _chapter: int = 1
var _amb_players: Array = []
var _aim_tick: float = 0.0
var _room_tick: float = 0.0
var _floor_min: float = -5.0
var _floor_root: Node3D = null
var _reader_blocked: bool = false
var _game_over_blocked: bool = false
var _intro_blocked: bool = false
var _using_gate: bool = false
var _loading_chapter: bool = false
var _intro_on_start: bool = false
var _pending_spawn: Dictionary = {}
var _player_started: bool = false
var _debug_force_anim: String = ""
var _diag_tick: float = 0.0
var _first_frame_reported: bool = false
var _world_ready_ms: int = 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	get_tree().paused = false
	_world_ready_ms = Time.get_ticks_msec()
	Game.diag_world = {}
	Game.flow_log("WORLD_READY", "test=%s chapter=%d room=%s fresh_spawn=%s paused=%s" % [Game.diag_test if Game.diag_test != "" else "-", Game.current_chapter, Game.current_room, str(Game.diag_fresh_spawn), str(get_tree().paused)])
	_parse_world()
	_build_base_nodes()
	_build_ui()
	_start_initial()
	Game.flow_check("WORLD_NODES", _player != null and _hud != null and _touch != null and _pause != null and _chapter_root != null, "player=%s hud=%s touch=%s pause=%s chapter_root=%s rooms=%d" % [str(_player != null), str(_hud != null), str(_touch != null), str(_pause != null), str(_chapter_root != null), _chapter_rooms.size()])


func _exit_tree() -> void:
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Game.input_enabled_control = true


func _parse_world() -> void:
	var f := FileAccess.open(WORLD_JSON, FileAccess.READ)
	if f == null:
		push_error("[WORLD] cannot open " + WORLD_JSON)
		return
	var parsed = JSON.parse_string(f.get_as_text())
	if parsed is Dictionary:
		_world = parsed
	else:
		push_error("[WORLD] invalid " + WORLD_JSON)
		return
	for r in _world.get("rooms", []):
		_rooms[String(r["id"])] = r
		_name_to_id[String(r["scene_name"])] = String(r["id"])


func _build_base_nodes() -> void:
	_world_root = Node3D.new()
	_world_root.name = "WorldRoot"
	add_child(_world_root)
	_gate_root = Node3D.new()
	_gate_root.name = "GateDoors"
	_world_root.add_child(_gate_root)
	_floor_root = Node3D.new()
	_floor_root.name = "SafetyFloors"
	_world_root.add_child(_floor_root)

	_player = PLAYER_SCRIPT.new()
	_player.name = "Player"
	add_child(_player)
	_player.interact_requested.connect(_on_interact_requested)
	_player.flashlight_changed.connect(_on_flashlight_changed)
	_player.footstep.connect(_on_footstep)


func _build_ui() -> void:
	_hud = HUD_SCRIPT.new()
	_hud.name = "HUD"
	add_child(_hud)
	_hud.pause_pressed.connect(_on_pause_pressed)
	_hud.reader_closed.connect(_on_reader_closed)
	_hud.intro_finished.connect(_on_intro_finished)
	_hud.retry_requested.connect(_on_gameover_retry)
	_hud.menu_requested.connect(_on_gameover_menu)

	_touch = TOUCH_SCRIPT.new()
	_touch.name = "TouchControls"
	add_child(_touch)
	_touch.bind_player(_player)
	_touch.set_active(false)

	_pause = PAUSE_SCRIPT.new()
	_pause.name = "PauseMenu"
	add_child(_pause)
	_pause.setup(self)
	_pause.can_pause = false
	_pause.connect("opened", _on_pause_opened)
	_pause.connect("closed", _on_pause_closed)


# ----------------------------------------------------------------------------- diagnostics report (read by the Game flow panel)
func _visible_mesh_count() -> int:
	if _chapter_root == null:
		return 0
	var n := 0
	for m in _chapter_root.find_children("*", "MeshInstance3D", true, false):
		if (m as MeshInstance3D).is_visible_in_tree():
			n += 1
	return n


func _report_diag(delta: float) -> void:
	_diag_tick -= delta
	if _diag_tick > 0.0:
		return
	_diag_tick = 0.2
	var cam := _player.get_node_or_null("Head/PlayerCamera") as Camera3D if _player != null else null
	var vp := get_viewport()
	Game.diag_world = {
		"room": _current_room, "chapter": _chapter,
		"player_init": _player != null and _player_started,
		"player_pos": _player.global_position if _player != null else Vector3.ZERO,
		"camera_current": cam != null and cam.current and vp != null and vp.get_camera_3d() == cam,
		"camera_pos": cam.global_position if cam != null else Vector3.ZERO,
		"meshes": _visible_mesh_count() if Game.diag_panel_enabled() else -1,
		"loading": _loading_chapter or _using_gate, "blocked": _reader_blocked or _intro_blocked or _game_over_blocked,
	}


# ----------------------------------------------------------------------------- initial state
func _start_initial() -> void:
	var t0 := Time.get_ticks_msec()
	var chapter_num := clampi(Game.current_chapter, 1, 4)
	var spawn: Dictionary = SPAWNS[chapter_num].duplicate()
	Game.flow_log("A01_INIT_START", "chapter=%d spawn=%s test=%s fresh_spawn=%s save_chapter=%d" % [chapter_num, str(spawn["pos"]), Game.diag_test if Game.diag_test != "" else "-", str(Game.diag_fresh_spawn), int(Game.save_data.get("chapter", 0))])
	var use_save := Game.has_save() and int(Game.save_data.get("chapter", 0)) == chapter_num and not Game.has_arg("--fresh") and not Game.diag_fresh_spawn
	var restored := false
	if use_save:
		var sp = Game.save_data.get("position", [])
		if sp is Array and sp.size() == 3:
			var saved_pos := Vector3(float(sp[0]), float(sp[1]), float(sp[2]))
			if is_finite(saved_pos.x) and is_finite(saved_pos.y) and is_finite(saved_pos.z) and absf(saved_pos.x) < 5000.0:
				spawn["pos"] = saved_pos + Vector3(0, 0.06, 0)
				spawn["yaw"] = float(Game.save_data.get("yaw", 0.0))
				spawn["room"] = String(Game.save_data.get("room", spawn["room"]))
				spawn["battery"] = float(Game.save_data.get("battery", 100.0))
				restored = true
	if Game.has_arg("--start-chapter"):
		var sc := int(Game.arg_value("--start-chapter=", "1"))
		if sc >= 1 and sc <= 4:
			chapter_num = sc
			spawn = SPAWNS[chapter_num].duplicate()
			restored = false
			use_save = false
	if not spawn.has("battery"):
		spawn["battery"] = 100.0
	var fresh_new_game := not use_save
	_intro_on_start = (not restored) and chapter_num > 1
	_pending_spawn = spawn
	Game.flow_log("A01_CHAPTER_APPLY", "chapter=%d room_hint=%s restored=%s use_save=%s intro=%s" % [chapter_num, String(spawn["room"]), str(restored), str(use_save), str(_intro_on_start)])
	_apply_chapter(chapter_num, spawn["pos"], spawn["yaw"], float(spawn["battery"]), String(spawn["room"]), true)
	Game.flow_check("A01_INIT_DONE", _chapter_root != null and _player != null and _current_room != "" and _chapter_rooms.size() > 0, "chapter=%d room=%s rooms=%d meshes=%d player=%s hud=%s chapter_root=%s took_ms=%d" % [_chapter, _current_room, _chapter_rooms.size(), _visible_mesh_count(), str(_player != null), str(_hud != null), str(_chapter_root != null), Time.get_ticks_msec() - t0])
	_hud.update_documents(Game.collected_docs.size(), 6)
	if restored:
		_hud.toast("CHECKPOINT RESTORED  //  %s" % Game.area_label(String(spawn["room"])).to_upper(), 2.4)
	if _intro_on_start:
		call_deferred("_begin_chapter_intro_when_ready")
	else:
		call_deferred("_enable_controls")
	if Game.has_arg("--qa-boot-log"):
		print("[WORLD] initial chapter=%d room=%s restored=%s pos=%s" % [_chapter, _current_room, str(restored), str(spawn["pos"])])
	# a new game from the cinematic may have no save file yet: create the first A01 checkpoint
	if not restored and not use_save and chapter_num == 1:
		call_deferred("_autosave")


func _begin_chapter_intro_when_ready() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	_play_chapter_intro()


func _enable_controls() -> void:
	if _reader_blocked or _intro_blocked or _game_over_blocked or _using_gate or _loading_chapter:
		Game.flow_log("CONTROLS_DEFERRED", "reader=%s intro=%s game_over=%s gate=%s loading=%s" % [str(_reader_blocked), str(_intro_blocked), str(_game_over_blocked), str(_using_gate), str(_loading_chapter)])
		return
	_player_started = true
	_pause.can_pause = true
	_player.set_control_enabled(true)
	_touch.set_active(true)
	_recapture_mouse()
	Game.flow_log("CONTROLS_ENABLED", "player_started=true pause_can=%s touch_visible=%s mouse_mode=%d" % [str(_pause.can_pause), str(_touch.visible), int(Input.mouse_mode)])
	_announce_first_frame()


func _announce_first_frame() -> void:
	if _first_frame_reported:
		return
	_first_frame_reported = true
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
	await get_tree().process_frame
	var vp := get_viewport()
	var cam := vp.get_camera_3d() if vp != null else null
	var pcam := _player.get_node_or_null("Head/PlayerCamera") as Camera3D if _player != null else null
	var fwd := -pcam.global_transform.basis.z if pcam != null else Vector3.ZERO
	Game.flow_check("FIRST_PLAYABLE_FRAME", cam != null and cam == pcam and _player != null and _player.control_enabled, "viewport_cam=%s player_cam_current=%s pos=%s forward=%s viewport=%s visible_meshes=%d room=%s chapter=%d controls=%s paused=%s since_world_ready_ms=%d" % [String(cam.name) if cam != null else "null", str(pcam != null and pcam.current), str(pcam.global_position) if pcam != null else "?", str(fwd.snapped(Vector3(0.01, 0.01, 0.01))), str(vp.get_visible_rect().size) if vp != null else "?", _visible_mesh_count(), _current_room, _chapter, str(_player.control_enabled) if _player != null else "?", str(get_tree().paused), Time.get_ticks_msec() - _world_ready_ms])
	Game.note_gameplay_ready()


func _disable_controls() -> void:
	_player.set_control_enabled(false)
	_touch.set_active(false)
	_pause.can_pause = false
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _recapture_mouse() -> void:
	if Game.is_touch_ui() or Game.has_arg("--no-capture"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _play_chapter_intro() -> void:
	if not _intro_on_start:
		return
	_intro_blocked = true
	_disable_controls()
	_hud.show_chapter_intro(Game.chapter_info(_chapter), 3.6)


func _on_intro_finished() -> void:
	_intro_blocked = false
	_intro_on_start = false
	_enable_controls()


# ----------------------------------------------------------------------------- chapter / room switching
func _apply_chapter(chapter_num: int, spawn_pos: Vector3, yaw: float, battery: float, room_hint: String, initial: bool = false) -> void:
	_chapter = clampi(chapter_num, 1, 4)
	Game.current_chapter = _chapter
	_stop_ambience()
	if _chapter_root != null:
		_world_root.remove_child(_chapter_root)
		_chapter_root.queue_free()
		_chapter_root = null
	for c in _gate_root.get_children():
		_gate_root.remove_child(c)
		c.queue_free()
	for c in _floor_root.get_children():
		_floor_root.remove_child(c)
		c.queue_free()
	_interactables.clear()
	_interact_lights.clear()
	_current_target = {}
	_chapter_rooms.clear()

	var info: Dictionary = Game.chapter_info(_chapter)
	var ps: PackedScene = load(String(info["scene"]))
	_chapter_root = ps.instantiate()
	_chapter_root.name = "ChapterWorld"
	_world_root.add_child(_chapter_root)
	_world_root.move_child(_chapter_root, 0)
	for cam in _chapter_root.find_children("*", "Camera3D", true, false):
		(cam as Camera3D).current = false

	for child in _chapter_root.get_children():
		var rid := String(_name_to_id.get(String(child.name), ""))
		if rid != "":
			_chapter_rooms[rid] = child

	# Solid walk floor for each room in the chapter. The original room scenes keep
	# their own decorative collision; these neutral boxes only guarantee that the
	# first-person controller never falls through gaps in the legacy meshes.
	_add_safety_floors()

	# floor guard for fall recovery
	_floor_min = 1.0e9
	for rid in _chapter_rooms.keys():
		var bmin: Array = _rooms[rid]["bounds_min"]
		_floor_min = minf(_floor_min, float(bmin[1]))
	_floor_min -= 6.0

	_build_gates()
	_build_interactables()
	_start_ambience(info)

	# Player placement and camera.
	_current_room = ""
	_player_started = false
	_first_frame_reported = false
	_player.teleport(spawn_pos, yaw)
	_player.set_battery(battery)
	_player.set_flashlight(battery > 0.0, true)
	Game.flow_log("PLAYER_SPAWN", "pos=%s yaw=%.2f room_hint=%s battery=%.1f flashlight=%s player_in_tree=%s" % [str(_player.global_position), yaw, room_hint, battery, str(_player.flashlight_on), str(_player.is_inside_tree())])
	_set_player_camera_current()
	_room_tick = 0.0
	_aim_tick = 0.0
	_update_room(spawn_pos, true, room_hint)
	if initial:
		_hud.update_documents(Game.collected_docs.size(), 6)
	else:
		_hud.update_documents(Game.collected_docs.size(), 6)
	_hud.set_torch_state(_player.flashlight_on, _player.battery)
	_hud.set_prompt("")


func _add_safety_floors() -> void:
	if _floor_root == null:
		return
	for rid in _chapter_rooms.keys():
		var r: Dictionary = _rooms[rid]
		var bmin: Array = r["bounds_min"]
		var bmax: Array = r["bounds_max"]
		var w := float(bmax[0]) - float(bmin[0])
		var d := float(bmax[2]) - float(bmin[2])
		if w <= 0.0 or d <= 0.0:
			continue
		var body := StaticBody3D.new()
		body.name = "Floor_" + String(rid)
		body.collision_layer = 1
		body.collision_mask = 0
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(w + 0.8, 0.6, d + 0.8)
		cs.shape = box
		cs.position = Vector3((float(bmin[0]) + float(bmax[0])) * 0.5, float(bmin[1]) - 0.3, (float(bmin[2]) + float(bmax[2])) * 0.5)
		body.add_child(cs)
		_floor_root.add_child(body)


func _set_player_camera_current() -> void:
	var cam := _player.get_node_or_null("Head/PlayerCamera") as Camera3D
	if cam == null:
		Game.flow_log("CAMERA_ACTIVATE FAIL", "Player/Head/PlayerCamera node is missing")
		return
	cam.current = true
	var vp := get_viewport()
	var active := vp.get_camera_3d() if vp != null else null
	if active != cam and vp != null:
		cam.make_current()
		active = vp.get_camera_3d()
	var fwd := -cam.global_transform.basis.z
	var others: Array = []
	for other in _chapter_root.find_children("*", "Camera3D", true, false):
		others.append("%s(current=%s)" % [String(other.name), str((other as Camera3D).current)])
	Game.flow_check("CAMERA_ACTIVATE", active == cam and cam.current, "cam=%s current=%s viewport_cam=%s pos=%s forward=%s fov=%.1f near=%.3f far=%.1f cull_mask=%d viewport=%s in_tree=%s other_cameras=%s" % [cam.name, str(cam.current), String(active.name) if active != null else "null", str(cam.global_position), str(fwd.snapped(Vector3(0.01, 0.01, 0.01))), cam.fov, cam.near, cam.far, cam.cull_mask, str(vp.get_visible_rect().size) if vp != null else "?", str(cam.is_inside_tree()), str(others)])


func _start_ambience(info: Dictionary) -> void:
	var primary := Game.make_ambience_player(String(info.get("amb", "amb_factory_hum")), -8.0)
	add_child(primary)
	if primary.stream != null:
		primary.play()
	_amb_players.append(primary)
	if _chapter == 1:
		var wind := Game.make_ambience_player("amb_wind_outdoor", -15.0)
		add_child(wind)
		if wind.stream != null:
			wind.play()
		_amb_players.append(wind)
	elif _chapter >= 3:
		var cinematic := Game.make_ambience_player("amb_cinematic", -22.0)
		add_child(cinematic)
		if cinematic.stream != null:
			cinematic.play()
		_amb_players.append(cinematic)


func _stop_ambience() -> void:
	for a in _amb_players:
		if is_instance_valid(a):
			a.stop()
			remove_child(a)
			a.queue_free()
	_amb_players.clear()


func _build_gates() -> void:
	for g in GATES:
		if int(g["chapter"]) != _chapter:
			continue
		_add_gate_visual(g)
		_interactables.append({
			"id": String(g["id"]), "kind": "gate", "title": String(g["title"]), "prompt": String(g["prompt"]),
			"body": String(g["body"]), "pos": g["pos"], "room": _current_room, "node": null, "gate": g, "collected": false,
		})


func _add_gate_visual(g: Dictionary) -> void:
	var door_pos: Vector3 = g["door_pos"]
	var steel := StandardMaterial3D.new()
	steel.albedo_color = Color(0.075, 0.085, 0.095)
	steel.metallic = 0.72
	steel.roughness = 0.42
	var rust := StandardMaterial3D.new()
	rust.albedo_color = Color(0.23, 0.115, 0.07)
	rust.metallic = 0.35
	rust.roughness = 0.72
	var amber := StandardMaterial3D.new()
	amber.albedo_color = Color(0.95, 0.6, 0.24)
	amber.emission_enabled = true
	amber.emission = Color(1.0, 0.55, 0.2)
	amber.emission_energy_multiplier = 2.2

	var holder := Node3D.new()
	holder.name = String(g["id"]) + "_Door"
	_gate_root.add_child(holder)
	var door := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.12, 2.58, 2.25)
	door.mesh = bm
	door.material_override = steel
	door.position = door_pos + Vector3(0.0, 1.29, 0.0)
	holder.add_child(door)
	# reinforcing bands, frame posts and lintel
	for yy in [0.62, 1.78]:
		var band := MeshInstance3D.new()
		var bb := BoxMesh.new()
		bb.size = Vector3(0.145, 0.11, 2.28)
		band.mesh = bb
		band.material_override = rust
		band.position = door_pos + Vector3(0.0, yy, 0.0)
		holder.add_child(band)
	for zz in [-1.19, 1.19]:
		var post := MeshInstance3D.new()
		var pb := BoxMesh.new()
		pb.size = Vector3(0.24, 2.82, 0.18)
		post.mesh = pb
		post.material_override = rust
		post.position = door_pos + Vector3(0.02, 1.41, zz)
		holder.add_child(post)
	var lintel := MeshInstance3D.new()
	var lb := BoxMesh.new()
	lb.size = Vector3(0.24, 0.2, 2.58)
	lintel.mesh = lb
	lintel.material_override = rust
	lintel.position = door_pos + Vector3(0.02, 2.7, 0.0)
	holder.add_child(lintel)
	# access panel with amber status light
	var panel := MeshInstance3D.new()
	var pbm := BoxMesh.new()
	pbm.size = Vector3(0.06, 0.24, 0.16)
	panel.mesh = pbm
	panel.material_override = rust
	panel.position = door_pos + Vector3(0.09, 1.24, 0.72)
	holder.add_child(panel)
	var led := MeshInstance3D.new()
	var lbm := BoxMesh.new()
	lbm.size = Vector3(0.03, 0.035, 0.09)
	led.mesh = lbm
	led.material_override = amber
	led.position = door_pos + Vector3(0.125, 1.28, 0.72)
	holder.add_child(led)
	# stencilled company identity on the east face
	var lbl := Label3D.new()
	lbl.text = "NOVA TOYS\nSTAFF ACCESS"
	lbl.font = UiKit.body_font(600)
	lbl.font_size = 72
	lbl.pixel_size = 0.0032
	lbl.modulate = Color(0.85, 0.78, 0.66, 0.88)
	lbl.outline_size = 0
	lbl.shaded = false
	lbl.no_depth_test = false
	lbl.position = door_pos + Vector3(0.075, 2.08, 0.0)
	lbl.rotation_degrees = Vector3(0, 90, 0)
	holder.add_child(lbl)
	# positional electrical hum at the door
	var hum := AudioStreamPlayer3D.new()
	hum.name = "DoorHum"
	hum.stream = Game.load_audio("electric_hum_loop")
	hum.bus = "Ambience"
	hum.volume_db = -19.0
	hum.unit_size = 1.8
	hum.max_distance = 10.0
	hum.autoplay = true
	hum.position = door_pos + Vector3(0.25, 1.2, 0.0)
	holder.add_child(hum)
	# v1.4: small warm light so the door stays readable without the flashlight.
	var gate_light := OmniLight3D.new()
	gate_light.name = String(g["id"]) + "_Light"
	gate_light.position = door_pos + Vector3(0.45, 1.9, 0.0)
	gate_light.light_color = Color(1.0, 0.68, 0.36)
	gate_light.light_energy = 1.3
	gate_light.omni_range = 7.0
	gate_light.omni_attenuation = 1.2
	gate_light.light_specular = 0.35
	gate_light.shadow_enabled = false
	holder.add_child(gate_light)


func _find_room_node(room_id: String, pattern: String) -> Node3D:
	if not _chapter_rooms.has(room_id):
		return null
	var room: Node = _chapter_rooms[room_id]
	var pat := pattern.to_lower()
	var pref_a := "upg_" + room_id.to_lower() + "_" + pat
	var pref_b := room_id.to_lower() + "_p_"
	var loose: Node3D = null
	for n in room.find_children("*", "Node3D", true, false):
		var nm := String(n.name).to_lower()
		if not nm.contains(pat):
			continue
		if nm.begins_with(pref_a):
			return n as Node3D
		if nm.begins_with(pref_b) and loose == null:
			loose = n as Node3D
		if loose == null and nm.contains("smu_" + pat):
			loose = n as Node3D
	return loose


func _build_interactables() -> void:
	# Hidden documents (one inside each secret room of this chapter).
	for rid in _chapter_rooms.keys():
		if not String(rid).begins_with("S"):
			continue
		var doc_node := _find_room_node(String(rid), "hidden_document")
		if doc_node == null:
			continue
		var doc_id := "DOC_" + String(rid)
		var info: Dictionary = DOCUMENTS.get(String(rid), {"title": "RECOVERED DOCUMENT", "body": "The page is too damaged to read."})
		var already := Game.collected_docs.has(doc_id)
		if already and is_instance_valid(doc_node):
			doc_node.visible = false
		var doc_light := OmniLight3D.new()
		doc_light.name = String(rid) + "_DocLight"
		doc_light.position = doc_node.global_position + Vector3(0.0, 0.7, 0.0)
		doc_light.light_color = Color(1.0, 0.86, 0.62)
		doc_light.light_energy = 1.0
		doc_light.omni_range = 4.0
		doc_light.omni_attenuation = 1.3
		doc_light.shadow_enabled = false
		if _chapter_rooms.has(rid):
			(_chapter_rooms[rid] as Node3D).add_child(doc_light)
		_interact_lights.append(doc_light)
		_interactables.append({
			"id": doc_id, "kind": "document", "title": String(info["title"]), "prompt": "READ DOCUMENT  //  %s" % String(info["title"]),
			"body": String(info["body"]), "pos": doc_node.global_position + Vector3(0.0, 0.95, 0.0), "room": String(rid), "node": doc_node, "collected": already,
		})
	# Puzzle clue stations and the memory archive terminal (inspection only; setups stay intact).
	for rid in _chapter_rooms.keys():
		if not INSPECTABLES.has(rid):
			continue
		var spec: Dictionary = INSPECTABLES[rid]
		var node := _find_room_node(String(rid), String(spec["pattern"]))
		if node == null:
			continue
		var insp_light := OmniLight3D.new()
		insp_light.name = String(rid) + "_InspectLight"
		insp_light.position = node.global_position + Vector3(0.0, 0.9, 0.0)
		insp_light.light_color = Color(0.82, 0.9, 1.0)
		insp_light.light_energy = 1.1
		insp_light.omni_range = 4.2
		insp_light.omni_attenuation = 1.3
		insp_light.shadow_enabled = false
		if _chapter_rooms.has(rid):
			(_chapter_rooms[rid] as Node3D).add_child(insp_light)
		_interact_lights.append(insp_light)
		_interactables.append({
			"id": String(spec["id"]), "kind": "inspect", "title": String(spec["title"]), "prompt": "INSPECT  //  %s" % String(spec["short"]),
			"body": String(spec["body"]), "pos": node.global_position + Vector3(0.0, 1.05, 0.0), "room": String(rid), "node": node, "collected": false,
		})


# ----------------------------------------------------------------------------- room tracking / checkpoints
func _room_at(pos: Vector3, room_hint: String = "") -> String:
	if room_hint != "" and _chapter_rooms.has(room_hint):
		return room_hint
	var best := ""
	var best_score := 1.0e12
	for rid in _chapter_rooms.keys():
		var r: Dictionary = _rooms[rid]
		var mn: Array = r["bounds_min"]
		var mx: Array = r["bounds_max"]
		if pos.x < float(mn[0]) - 0.8 or pos.x > float(mx[0]) + 0.8 or pos.z < float(mn[2]) - 0.8 or pos.z > float(mx[2]) + 0.8:
			continue
		if pos.y < float(mn[1]) - 1.4 or pos.y > float(mx[1]) + 1.8:
			continue
		var score := absf(pos.y - float(mn[1]))
		if score < best_score:
			best_score = score
			best = String(rid)
	return best


func _update_room(pos: Vector3, force: bool = false, room_hint: String = "") -> void:
	var found := _room_at(pos, room_hint if force else "")
	if found == "":
		if force and room_hint != "":
			found = room_hint
		else:
			return
	if found == _current_room and not force:
		return
	var changed := found != _current_room
	_current_room = found
	_player.current_room = found
	_hud.set_area(found, _chapter, found.begins_with("S"))
	if changed and _player_started and not force:
		if found.begins_with("A") or found.begins_with("S"):
			_hud.toast("CHECKPOINT  //  %s" % Game.area_label(found).to_upper(), 1.8)
		_autosave()


func _autosave() -> void:
	if _player == null or _current_room == "":
		return
	if _using_gate or _loading_chapter:
		return
	if Game.diag_test == "a01":
		return  # Test A must not change the player's checkpoint file
	Game.current_room = _current_room
	Game.write_save(_chapter, _current_room, _player.global_position, _player.get_yaw(), _player.battery)


func _process(delta: float) -> void:
	_report_diag(delta)
	if _player == null or _loading_chapter or _using_gate:
		return
	if _reader_blocked or _intro_blocked or _game_over_blocked or get_tree().paused:
		return
	_aim_tick -= delta
	if _aim_tick <= 0.0:
		_aim_tick = 0.05
		_update_look_target()
	_room_tick -= delta
	if _room_tick <= 0.0:
		_room_tick = 0.25
		_update_room(_player.global_position, false)
		if _player.global_position.y < _floor_min:
			_trigger_game_over()


func _update_look_target() -> void:
	var cam := _player.get_node_or_null("Head/PlayerCamera") as Camera3D
	if cam == null or not _player.control_enabled:
		_current_target = {}
		_hud.set_prompt("")
		return
	var cam_pos := cam.global_position
	var forward := -cam.global_transform.basis.z
	var candidates: Array = []
	for it in _interactables:
		if bool(it.get("collected", false)):
			continue
		var tp: Vector3 = it["pos"]
		var to := tp - cam_pos
		var dist := to.length()
		var max_dist := 4.2 if it["kind"] == "gate" else 3.4
		if dist > max_dist or dist < 0.05:
			continue
		var dot := forward.dot(to / dist)
		var min_dot := 0.28 if it["kind"] == "gate" else 0.42
		if dot < min_dot:
			continue
		candidates.append({"item": it, "score": dot - dist * 0.035, "dist": dist})
	candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["score"]) > float(b["score"]))
	var chosen: Dictionary = {}
	var space := get_world_3d().direct_space_state
	for c in candidates:
		var it: Dictionary = c["item"]
		var tp: Vector3 = it["pos"]
		var query := PhysicsRayQueryParameters3D.create(cam_pos, tp, 1)
		query.collide_with_areas = false
		query.collide_with_bodies = true
		var hit := space.intersect_ray(query)
		if not hit.is_empty():
			var hp: Vector3 = hit["position"]
			# A wall or floor close to the target (board surface, document on the floor) is fine;
			# a blocker far in front of the target hides it.
			if hp.distance_to(tp) > 1.15:
				continue
		chosen = it
		break
	_current_target = chosen
	if chosen.is_empty():
		_hud.set_prompt("")
	else:
		_hud.set_prompt(String(chosen["prompt"]))


func _on_interact_requested() -> void:
	if not _player.control_enabled or _reader_blocked or _intro_blocked or _game_over_blocked or _using_gate or _loading_chapter:
		return
	_update_look_target()
	if _current_target.is_empty():
		return
	_player.play_interact_animation()
	var it := _current_target
	match String(it["kind"]):
		"document":
			_collect_document(it)
		"inspect":
			_inspect(it)
		"gate":
			_use_gate(it)


func _collect_document(it: Dictionary) -> void:
	var id := String(it["id"])
	it["collected"] = true
	if not Game.collected_docs.has(id):
		Game.collected_docs.append(id)
	var node = it.get("node", null)
	if node != null and is_instance_valid(node):
		(node as Node3D).visible = false
	Game.update_progress_arrays()
	Game.play_sfx("document_pickup", -3.0)
	_hud.update_documents(Game.collected_docs.size(), 6)
	_autosave()
	_reader_blocked = true
	_disable_controls()
	_hud.set_prompt("")
	var idx := Game.collected_docs.size()
	_hud.show_reader("document", "NOVA TOYS  //  RECOVERED DOCUMENT %d OF 6" % idx, String(it["title"]), String(it["body"]))


func _inspect(it: Dictionary) -> void:
	var id := String(it["id"])
	var first_time := not Game.inspected.has(id)
	if first_time:
		Game.inspected.append(id)
		Game.play_sfx("switch_click", -8.0)
	Game.update_progress_arrays()
	_autosave()
	_reader_blocked = true
	_disable_controls()
	_hud.set_prompt("")
	_hud.show_reader("clue", "FIELD INSPECTION  //  PUZZLE SETUP  //  %s" % id, String(it["title"]), String(it["body"]))


func _use_gate(it: Dictionary) -> void:
	if _using_gate:
		return
	_using_gate = true
	_pause.can_pause = false
	_player.set_control_enabled(false)
	_touch.set_active(false)
	_hud.set_prompt("")
	_current_target = {}
	_reader_blocked = false
	Game.play_sfx("door_metal_open", -2.0)
	await get_tree().create_timer(0.55).timeout
	await Game.fade_to_black(0.7)
	var g: Dictionary = it["gate"]
	var to_num := int(g["to_chapter"])
	var info: Dictionary = Game.chapter_info(to_num)
	Game.loading_show("DESCENDING INTO THE DARK...", "Chapter %s — %s" % [info["roman"], info["title"]], 0.1)
	await get_tree().process_frame
	await get_tree().process_frame
	var sp: Dictionary = SPAWNS[to_num]
	_intro_on_start = true
	_pending_spawn = sp
	_apply_chapter(to_num, sp["pos"], sp["yaw"], _player.battery, String(sp["room"]), false)
	await get_tree().process_frame
	await get_tree().process_frame
	Game.loading_progress(1.0)
	Game.loading_hide()
	_using_gate = false
	_loading_chapter = false
	_autosave()
	await Game.fade_from_black(0.8)
	_play_chapter_intro()


func restart_checkpoint() -> void:
	if _using_gate or _loading_chapter:
		return
	_loading_chapter = true
	_pause.can_pause = false
	_disable_controls()
	Game.load_save()
	var chapter_num := clampi(Game.current_chapter, 1, 4)
	var sp: Dictionary = SPAWNS[chapter_num].duplicate()
	var restored := false
	if Game.has_save():
		chapter_num = clampi(int(Game.save_data.get("chapter", chapter_num)), 1, 4)
		sp = SPAWNS[chapter_num].duplicate()
		var pos_arr = Game.save_data.get("position", [])
		if pos_arr is Array and pos_arr.size() == 3:
			sp["pos"] = Vector3(float(pos_arr[0]), float(pos_arr[1]), float(pos_arr[2])) + Vector3(0, 0.06, 0)
		sp["yaw"] = float(Game.save_data.get("yaw", sp["yaw"]))
		sp["room"] = String(Game.save_data.get("room", sp["room"]))
		sp["battery"] = float(Game.save_data.get("battery", 100.0))
		restored = true
	await Game.fade_to_black(0.35)
	Game.loading_show("RESTORING CHECKPOINT...", Game.area_label(String(sp["room"])), 0.3)
	await get_tree().process_frame
	await get_tree().process_frame
	_intro_on_start = false
	_reader_blocked = false
	_game_over_blocked = false
	if _hud.reader_open:
		_hud.close_reader()
	_hud.hide_game_over()
	_apply_chapter(chapter_num, sp["pos"], sp["yaw"], float(sp.get("battery", 100.0)), String(sp["room"]), false)
	await get_tree().process_frame
	await get_tree().process_frame
	Game.loading_hide()
	_loading_chapter = false
	await Game.fade_from_black(0.55)
	_hud.toast("CHECKPOINT RESTORED  //  %s" % Game.area_label(_current_room).to_upper() if restored else "CHAPTER RESTARTED", 2.0)
	_enable_controls()


# ----------------------------------------------------------------------------- overlay / pause handling
func is_blocked_for_pause() -> bool:
	return _reader_blocked or _intro_blocked or _game_over_blocked or _using_gate or _loading_chapter or (_hud != null and (_hud.reader_open or _hud.intro_active or _hud.game_over_active))


func _on_pause_pressed() -> void:
	if _pause != null:
		_pause.open()


func _on_pause_opened() -> void:
	_disable_controls()


func _on_pause_closed() -> void:
	if is_blocked_for_pause():
		return
	_enable_controls()


func _on_reader_closed() -> void:
	if not _reader_blocked:
		return
	_reader_blocked = false
	_enable_controls()


func _on_flashlight_changed(is_on: bool, battery: float) -> void:
	if _hud != null:
		_hud.set_torch_state(is_on, battery)


func _on_footstep(_is_metal: bool, _intensity: float) -> void:
	pass


func _trigger_game_over() -> void:
	if _game_over_blocked or _using_gate or _loading_chapter:
		return
	_game_over_blocked = true
	_disable_controls()
	_hud.show_game_over("YOU ARE LOST", "The dark took you. Return to the last checkpoint and try again.")


func _on_gameover_retry() -> void:
	if not _game_over_blocked:
		return
	_game_over_blocked = false
	restart_checkpoint()


func _on_gameover_menu() -> void:
	Game.goto_main_menu()


# ----------------------------------------------------------------------------- QA helpers (called by qa scripts only)
func qa_snapshot_state() -> Dictionary:
	return {
		"chapter": _chapter, "room": _current_room, "player_pos": _player.global_position, "yaw": _player.get_yaw(),
		"battery": _player.battery, "flashlight_on": _player.flashlight_on, "crouched": _player.crouched,
		"interactables": _interactables.size(), "target": _current_target.get("id", ""), "docs": Game.collected_docs.duplicate(),
		"has_save": Game.has_save(), "saved_room": Game.save_data.get("room", ""), "saved_chapter": int(Game.save_data.get("chapter", 0)),
		"paused": get_tree().paused, "reader_open": _hud.reader_open, "intro": _hud.intro_active, "game_over": _game_over_blocked,
	}


func qa_teleport(pos: Vector3, yaw: float = 0.0, room_hint: String = "") -> void:
	_player.teleport(pos, yaw)
	_current_target = {}
	_update_room(pos, false, room_hint)


func qa_face_point(target: Vector3) -> void:
	var eye := _player.global_position + Vector3(0, 1.64, 0)
	var d := target - eye
	var yaw := atan2(-d.x, -d.z)
	var pitch := atan2(d.y, Vector2(d.x, d.z).length())
	_player.set_view(yaw, pitch)
	_aim_tick = 0.0
	_update_look_target()


func qa_force_interact() -> void:
	_on_interact_requested()


func qa_trigger_game_over() -> void:
	_trigger_game_over()
