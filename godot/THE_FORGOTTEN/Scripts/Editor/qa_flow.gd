extends SceneTree
## Automated QA driver for the real game scenes under xvfb + software Vulkan.
## Usage:
##   godot ... -s res://Scripts/Editor/qa_flow.gd -- --qa-mode=menu --skip-cine --no-capture
##   godot ... -s res://Scripts/Editor/qa_flow.gd -- --qa-mode=world --no-capture
## Prints [QA] lines and saves screenshots to the output directory (default /content/shots).

var out_dir: String = "/content/shots"
var game: Node = null
var _pass: int = 0
var _fail: int = 0


func _initialize() -> void:
	_run()


func _ok(test_name: String, cond: bool, detail: String = "") -> void:
	if cond:
		_pass += 1
		print("[QA] PASS ", test_name, " | ", detail)
	else:
		_fail += 1
		print("[QA] FAIL ", test_name, " | ", detail)


func _shot(shot_name: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	var img := get_root().get_texture().get_image()
	var path := out_dir.path_join(shot_name + ".png")
	img.save_png(path)
	print("[QA_SHOT] ", path)


func _frames(n: int) -> void:
	for i in n:
		await process_frame


func _secs(t: float) -> void:
	await create_timer(t).timeout


func _wait_scene(scene_name: String, max_frames: int = 900) -> bool:
	for i in max_frames:
		await process_frame
		if current_scene != null and current_scene.name == scene_name:
			return true
	return false


func _run() -> void:
	var mode := "menu"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--qa-mode="):
			mode = a.substr(10)
		elif a.begins_with("--qa-out="):
			out_dir = a.substr(9)
	DirAccess.make_dir_recursive_absolute(out_dir)
	game = get_root().get_node_or_null("Game")
	print("[QA] mode=", mode, " out=", out_dir, " args=", OS.get_cmdline_user_args(), " game=", str(game != null))
	if game == null:
		_ok("autoload.game", false, "Game autoload not found")
		quit(1)
		return
	# Let the autoloads enter the tree and run _ready before any flow call.
	await process_frame
	await process_frame
	if mode == "menu":
		await _run_menu_flow()
	elif mode == "world":
		await _run_world()
	elif mode == "opening_auto":
		await _run_opening_auto()
	elif mode == "direct_a01":
		await _run_direct_a01()
	elif mode == "cinematic_only":
		await _run_cinematic_only()
	elif mode == "full_flow":
		await _run_full_flow()
	elif mode == "lighting":
		await _run_lighting()
	elif mode == "touch":
		await _run_touch()
	else:
		_ok("mode.known", false, mode)
	print("[QA_SUMMARY] mode=", mode, " pass=", _pass, " fail=", _fail)
	quit(0 if _fail == 0 else 1)


# ----------------------------------------------------------------------------- menu -> opening -> A01
func _run_menu_flow() -> void:
	if not game.args.has("--no-capture"):
		game.args.append("--no-capture")
	game.args.append("--fresh-settings")
	game.clear_save()
	game.load_save()
	game.load_settings()
	change_scene_to_file("res://Scenes/UI/MainMenu.tscn")
	var ok := await _wait_scene("MainMenu", 120)
	_ok("menu.loaded", ok)
	if not ok:
		return
	var menu := current_scene
	await _secs(1.4)
	await _shot("ui_01_main_menu")
	_ok("menu.continue_disabled_no_save", menu.get("_continue_btn").disabled == true)
	_ok("menu.backdrop_is_real", menu.get("_bg").texture != null, str(menu.get("_bg").texture.resource_path if menu.get("_bg").texture != null else ""))
	menu.get("_settings").call("open")
	await _secs(0.45)
	_ok("menu.settings_opens", menu.get("_settings").visible == true)
	await _shot("ui_02_settings")
	menu.get("_settings").call("close_panel")
	await _frames(3)
	menu.call("_open_credits")
	await _secs(0.5)
	await _shot("ui_03_credits")
	_ok("menu.credits_opens", menu.get("_credits") != null and menu.get("_credits").visible == true)
	menu.call("_close_credits")
	await _frames(4)

	# New Game -> Opening -> (skip-cine accelerates the ending) -> GameWorld / A01
	menu.call("_on_new_game")
	var reached_opening := await _wait_scene("OpeningCinematic", 500)
	_ok("flow.new_game_opens_cinematic", reached_opening)
	if not reached_opening:
		return
	# The opening now runs its real timeline. The transition Opening -> GameWorld is
	# covered by the opening_auto mode (same _finish_and_go_to_world path, accelerated ending).
	for i in 20:
		await process_frame
		if not game.is_transitioning():
			break
	await _shot("ui_04_opening")
	_ok("flow.opening_is_playing", current_scene != null and current_scene.name == "OpeningCinematic")


# ----------------------------------------------------------------------------- world systems
func _run_opening_auto() -> void:
	for flag in ["--skip-cine", "--no-capture"]:
		if not game.args.has(flag):
			game.args.append(flag)
	game.args.append("--fresh-settings")
	game.args.append("--fresh")
	game.clear_save()
	game.load_save()
	game.load_settings()
	game.current_chapter = 1
	change_scene_to_file("res://Scenes/Cinematic/OpeningCinematic.tscn")
	var loaded := await _wait_scene("OpeningCinematic", 30)
	_ok("opening.loaded", loaded)
	if not loaded:
		return
	await _frames(2)
	await _shot("flow_04_opening_end_fade")
	var reached := false
	for i in 160:
		await process_frame
		if current_scene != null and current_scene.name == "GameWorld":
			reached = true
			break
	_ok("opening.auto_enters_gameworld", reached, "scene=" + (current_scene.name if current_scene != null else "null"))
	if not reached:
		print("[QA] transitioning=", game.is_transitioning(), " opening_done=", current_scene.get("_done") if current_scene != null and current_scene.has_method("qa_freeze_at") else "n/a")
		return
	var world := current_scene
	await _frames(12)
	await _secs(0.8)
	var st: Dictionary = world.call("qa_snapshot_state")
	_ok("flow.a01_state", int(st["chapter"]) == 1 and String(st["room"]) != "", str(st["chapter"]) + " " + String(st["room"]))
	_ok("flow.a01_not_game_over", not bool(st["game_over"]), "pos=" + str(st["player_pos"]))
	_ok("flow.a01_player_on_floor", (st["player_pos"] as Vector3).y > -3.0, "pos=" + str(st["player_pos"]))
	await _shot("flow_05_a01_first_person")
	await _frames(20)
	var st2: Dictionary = world.call("qa_snapshot_state")
	_ok("flow.a01_stays_alive", not bool(st2["game_over"]) and (st2["player_pos"] as Vector3).y > -3.0, "pos=" + str(st2["player_pos"]))
	_ok("flow.autosave_created", bool(st2["has_save"]) and int(st2["saved_chapter"]) == 1, "saved_room=" + str(st2["saved_room"]))
	_ok("flow.hud_present", world.get("_hud") != null and world.get("_player") != null)


func _run_world() -> void:
	for flag in ["--fresh", "--no-capture", "--start-chapter=1"]:
		if not game.args.has(flag):
			game.args.append(flag)
	game.args.append("--fresh-settings")
	game.clear_save()
	game.load_save()
	game.load_settings()
	game.current_chapter = 1
	change_scene_to_file("res://Scenes/Game/GameWorld.tscn")
	var ok := await _wait_scene("GameWorld", 180)
	_ok("world.loaded", ok)
	if not ok:
		return
	var world := current_scene
	await _frames(12)
	await _secs(1.0)
	var st: Dictionary = world.call("qa_snapshot_state")
	_ok("world.chapter1_state", int(st["chapter"]) == 1 and int(st["interactables"]) > 0, "room=" + String(st["room"]) + " interactables=" + str(st["interactables"]))
	_ok("world.player_on_floor", not bool(st["game_over"]) and (st["player_pos"] as Vector3).y > -3.0, "pos=" + str(st["player_pos"]))
	await _shot("world_01_a01_start")
	var player: Node = world.get("_player")
	var hud: Node = world.get("_hud")

	# Movement, sprint, crouch
	var p0: Vector3 = (world.call("qa_snapshot_state")["player_pos"] as Vector3)
	Input.action_press("move_forward")
	await _frames(20)
	Input.action_release("move_forward")
	await _frames(6)
	var p1: Vector3 = (world.call("qa_snapshot_state")["player_pos"] as Vector3)
	_ok("player.walk_moves", p0.distance_to(p1) > 0.15, "moved=" + str(snappedf(p0.distance_to(p1), 0.01)))
	var crouch_ev := InputEventAction.new()
	crouch_ev.action = "crouch"
	crouch_ev.pressed = true
	Input.parse_input_event(crouch_ev)
	await _frames(4)
	var crouched: bool = bool(world.call("qa_snapshot_state")["crouched"])
	var crouch_up := InputEventAction.new()
	crouch_up.action = "crouch"
	crouch_up.pressed = false
	Input.parse_input_event(crouch_up)
	await _frames(3)
	_ok("player.crouch_toggles", crouched == true, str(crouched))

	# Flashlight toggle and battery
	var flash0: bool = bool(world.call("qa_snapshot_state")["flashlight_on"])
	player.call("toggle_flashlight")
	await _frames(3)
	var flash1: bool = bool(world.call("qa_snapshot_state")["flashlight_on"])
	_ok("player.flashlight_toggles", flash0 != flash1, "%s -> %s" % [str(flash0), str(flash1)])
	player.call("toggle_flashlight")
	await _frames(2)

	# Documents and puzzle clue boards
	var interacted := ""
	var reader_seen := false
	var tried := 0
	for it in world.get("_interactables"):
		if String(it.get("kind", "")) not in ["document", "inspect"]:
			continue
		if bool(it.get("collected", false)) and String(it.get("kind", "")) == "document":
			continue
		tried += 1
		var tpos: Vector3 = it["pos"]
		for off in [Vector3(0.0, 0.1, 1.3), Vector3(0.0, 0.1, -1.3), Vector3(1.3, 0.1, 0.0), Vector3(-1.3, 0.1, 0.0)]:
			world.call("qa_teleport", tpos + off, 0.0)
			await _frames(2)
			world.call("qa_face_point", tpos + Vector3(0.0, 0.3, 0.0))
			await _frames(2)
			if String(world.call("qa_snapshot_state")["target"]) == String(it["id"]):
				interacted = String(it["kind"]) + ":" + String(it["id"])
				world.call("qa_force_interact")
				await _frames(4)
				reader_seen = bool(world.call("qa_snapshot_state")["reader_open"])
				await _shot("world_02_reader_" + String(it["kind"]))
				if reader_seen and hud != null and hud.get("reader_open"):
					hud.call("close_reader")
					await _frames(4)
				break
		if interacted != "":
			break
		if tried >= 8:
			break
	_ok("world.reader_interaction", reader_seen, "interacted=" + interacted + " tried=" + str(tried))
	await _frames(4)

	# Chapter gate (C06 -> A07) using the real transition code
	var gate_found := false
	var gate_id := ""
	var gate_last_target := ""
	for g in world.get("_interactables"):
		if String(g.get("kind", "")) != "gate":
			continue
		var gpos: Vector3 = g["pos"]
		for off in [Vector3(1.8, 0.0, 0.0), Vector3(-1.8, 0.0, 0.0), Vector3(0.0, 0.0, 1.8), Vector3(0.0, 0.0, -1.8), Vector3(1.8, 0.0, 1.2), Vector3(1.8, 0.0, -1.2), Vector3(1.2, 0.0, 0.0)]:
			world.call("qa_teleport", Vector3(gpos.x + off.x, 0.1, gpos.z + off.z), 0.0)
			await _frames(3)
			world.call("qa_face_point", gpos)
			await _frames(2)
			gate_last_target = String(world.call("qa_snapshot_state")["target"])
			if gate_last_target == String(g["id"]):
				gate_found = true
				gate_id = String(g["id"])
				break
		if gate_found:
			break
	_ok("gate.aimed", gate_found, gate_id + " last_target=" + gate_last_target + " pos=" + str(world.call("qa_snapshot_state")["player_pos"]))
	if gate_found:
		await _shot("world_03_gate_ch1")
		world.call("qa_force_interact")
		var changed := false
		for i in 240:
			await process_frame
			if int(world.call("qa_snapshot_state")["chapter"]) != 1 and not game.is_transitioning():
				changed = true
				break
		_ok("gate.cross_chapter", changed, "state=" + str(world.call("qa_snapshot_state")))
		await _frames(8)
		await _shot("world_04_chapter_after_gate")

	# Pause menu. The gate fade and the chapter intro block pause by design; skip the
	# intro like a player would and wait until the world accepts a pause request.
	for i in 300:
		await process_frame
		if bool(world.call("qa_snapshot_state")["intro"]) and hud != null:
			hud.call("skip_intro")
		if not bool(world.get("_using_gate")) and not bool(world.call("is_blocked_for_pause")) and world.get("_player").control_enabled == true:
			break
	await _frames(6)
	var pause: Node = world.get("_pause")
	pause.call("open")
	await _frames(4)
	_ok("pause.opens", bool(world.call("qa_snapshot_state")["paused"]) == true and pause.visible == true)
	await _shot("world_05_pause")
	await _frames(2)
	# settings inside pause
	pause.get("_settings").call("open")
	await _secs(0.3)
	await _shot("world_06_pause_settings")
	_ok("pause.settings_opens", pause.get("_settings").visible == true)
	pause.call("close_pause")
	await _frames(4)
	_ok("pause.closes", bool(world.call("qa_snapshot_state")["paused"]) == false)

	# Game over + retry
	world.call("qa_trigger_game_over")
	await _frames(4)
	_ok("gameover.opens", bool(world.call("qa_snapshot_state")["game_over"]) == true)
	await _shot("world_07_game_over")
	world.call("_on_gameover_retry")
	var recovered := false
	for i in 240:
		await process_frame
		if not bool(world.call("qa_snapshot_state")["game_over"]) and not game.is_transitioning() and world.get("_player") != null and world.get("_player").control_enabled == true and not bool(world.get("_loading_chapter")):
			recovered = true
			break
	_ok("gameover.retry_recovers", recovered, "state=" + str(world.call("qa_snapshot_state")))
	await _frames(6)

	# Touch overlay visibility
	game.set_setting("touch_ui", 1)
	await _frames(4)
	var touch: Node = world.get("_touch")
	_ok("touch.controls_visible", touch != null and touch.visible == true, "visible=" + str(touch.visible if touch != null else false))
	await _shot("world_08_touch_controls")
	game.set_setting("touch_ui", 0)
	await _frames(2)


# ----------------------------------------------------------------------------- v1.3 flow tests (Test A / B / C)
func _base_setup() -> void:
	for flag in ["--fresh-settings", "--no-capture", "--qa-boot-log"]:
		if not game.args.has(flag):
			game.args.append(flag)
	game.clear_save()
	game.load_save()
	game.load_settings()
	game.set_diag_panel(true)


func _wait_flow(state: int, max_frames: int) -> bool:
	for i in max_frames:
		await process_frame
		if int(game.flow_state) == state:
			return true
	return false


func _wait_world(max_frames: int) -> bool:
	for i in max_frames:
		await process_frame
		if current_scene != null and current_scene.name == "GameWorld" and not game.is_transitioning() and int(game.flow_state) == game.FlowState.GAMEPLAY:
			return true
	return false


func _wait_menu() -> bool:
	for i in 600:
		await process_frame
		if current_scene != null and current_scene.name == "MainMenu" and not game.is_transitioning() and int(game.flow_state) == game.FlowState.IDLE:
			return true
	return false


func _player_cam(world: Node) -> Camera3D:
	if world == null:
		return null
	var player: Node = world.get("_player")
	if player == null:
		return null
	return player.get_node_or_null("Head/PlayerCamera") as Camera3D


func _check_world_live(world: Node, tag: String) -> void:
	var cam := _player_cam(world)
	var vp_cam: Camera3D = get_root().get_camera_3d()
	var player: Node = world.get("_player") if world != null else null
	_ok(tag + ".scene_is_gameworld", world != null and world.name == "GameWorld", "scene=" + (String(current_scene.name) if current_scene != null else "null"))
	_ok(tag + ".flow_state_gameplay", int(game.flow_state) == game.FlowState.GAMEPLAY, game.flow_state_name())
	_ok(tag + ".player_initialized_in_tree", player != null and player.is_inside_tree(), "player=" + str(player != null))
	_ok(tag + ".camera_current_and_viewport_cam", cam != null and cam.current and vp_cam == cam, "cam=%s viewport_cam=%s" % [String(cam.name) if cam != null else "null", String(vp_cam.name) if vp_cam != null else "null"])
	_ok(tag + ".camera_visible_clip_planes", cam != null and cam.is_visible_in_tree() and cam.near > 0.0 and cam.far > cam.near, "near=%.3f far=%.1f" % [cam.near if cam != null else -1.0, cam.far if cam != null else -1.0])
	_ok(tag + ".camera_transform_finite", cam != null and cam.global_transform.is_finite() and cam.global_position.length() < 5000.0, "pos=" + (str(cam.global_position) if cam != null else "null"))
	_ok(tag + ".camera_cull_mask", cam != null and cam.cull_mask != 0, "mask=" + (str(cam.cull_mask) if cam != null else "null"))
	_ok(tag + ".tree_not_paused", not paused, "paused=" + str(paused))
	_ok(tag + ".controls_enabled", player != null and player.control_enabled == true)
	var dw: Dictionary = game.diag_world
	_ok(tag + ".diag_world_visible_meshes", String(dw.get("room", "")) != "" and int(dw.get("meshes", 0)) > 500 and bool(dw.get("camera_current", false)), "room=%s meshes=%s cam_ok=%s player_init=%s" % [String(dw.get("room", "-")), str(dw.get("meshes", "-")), str(dw.get("camera_current", "-")), str(dw.get("player_init", "-"))])
	var txt: String = game.diag_text()
	_ok(tag + ".diag_text_complete", txt.find("FLOW DIAG") >= 0 and txt.find("error=") >= 0 and txt.find("viewport=") >= 0 and txt.find("lastOK=") >= 0, "lines=" + str(txt.split("\n").size()))
	var overlay: Node = game.get("_diag_overlay")
	_ok(tag + ".diag_overlay_visible", overlay != null and (overlay as CanvasLayer).visible == true)


func _run_direct_a01() -> void:
	_base_setup()
	var save_path := "user://save_game.json"
	var had_save := FileAccess.file_exists(save_path)
	var save_md5 := FileAccess.get_md5(save_path) if had_save else ""
	for attempt in range(1, 3):
		var tag := "testA.run%d" % attempt
		var ok: bool = await game.test_direct_a01()
		_ok(tag + ".test_call", ok)
		var reached := await _wait_world(900)
		_ok(tag + ".gameplay_reached", reached, "state=%s scene=%s" % [game.flow_state_name(), String(current_scene.name) if current_scene != null else "null"])
		if not reached:
			return
		await _frames(30)
		var world := current_scene
		_check_world_live(world, tag)
		var ppos: Vector3 = world.get("_player").global_position
		_ok(tag + ".player_valid_spawn", ppos.y > -3.0 and ppos.length() < 5000.0, "pos=" + str(ppos))
		_ok(tag + ".opening_not_played", int(game.opening_complete_count) == 0, "opening_complete_count=" + str(int(game.opening_complete_count)))
		await _shot("flow_testA_run%d_a01" % attempt)
		if attempt == 1:
			var pause: Node = world.get("_pause")
			pause.call("open")
			await _frames(4)
			_ok(tag + ".pause_opens", paused == true and pause.visible == true)
			pause.call("close_pause")
			await _frames(6)
			_ok(tag + ".pause_resume_ok", paused == false and int(game.flow_state) == game.FlowState.GAMEPLAY and _player_cam(world).current == true, "paused=%s state=%s" % [str(paused), game.flow_state_name()])
	await _frames(20)
	var now_has_save := FileAccess.file_exists(save_path)
	var now_md5 := FileAccess.get_md5(save_path) if now_has_save else ""
	_ok("testA.save_untouched", had_save == now_has_save and save_md5 == now_md5, "exists %s->%s" % [str(had_save), str(now_has_save)])


func _run_cinematic_only() -> void:
	_base_setup()
	var ok: bool = await game.test_opening_only()
	_ok("testB.test_call", ok)
	var reached_scene := false
	for i in 300:
		await process_frame
		if current_scene != null and current_scene.name == "OpeningCinematic" and not game.is_transitioning():
			reached_scene = true
			break
	_ok("testB.opening_scene_loaded", reached_scene, "scene=" + (String(current_scene.name) if current_scene != null else "null"))
	if not reached_scene:
		return
	var cine := current_scene
	await _frames(3)
	var cam: Camera3D = cine.get("_cam")
	var vp_cam: Camera3D = get_root().get_camera_3d()
	_ok("testB.camera_current", cam != null and cam.current and vp_cam == cam, "cam=%s viewport_cam=%s" % [String(cam.name) if cam != null else "null", String(vp_cam.name) if vp_cam != null else "null"])
	_ok("testB.state_opening", int(game.flow_state) == game.FlowState.OPENING, game.flow_state_name())
	var revealed := false
	for i in 600:
		await process_frame
		if float(cine.get("_t")) >= 4.6:
			revealed = true
			break
	var fade_rect: ColorRect = cine.get("_fade_rect")
	_ok("testB.timeline_running", revealed, "t=%.2f" % float(cine.get("_t")))
	_ok("testB.fade_revealed", revealed and fade_rect != null and fade_rect.color.a < 0.05, "t=%.2f fade_a=%.2f" % [float(cine.get("_t")), fade_rect.color.a if fade_rect != null else -1.0])
	_ok("testB.camera_still_current_mid_timeline", cam != null and cam.current and get_root().get_camera_3d() == cam and cam.is_visible_in_tree())
	_ok("testB.protagonist_present", cine.get("_protag") != null and (cine.get("_protag") as Node).is_inside_tree())
	await _shot("flow_testB_cinematic_reveal")
	var title_seen := false
	for i in 1200:
		await process_frame
		if float(cine.get("_t")) >= 17.4:
			title_seen = true
		if int(game.flow_state) == game.FlowState.TEST_DONE:
			break
	_ok("testB.title_overlay_seen", title_seen)
	_ok("testB.completion_once", int(game.opening_complete_count) == 1, "count=" + str(int(game.opening_complete_count)))
	_ok("testB.state_test_done", int(game.flow_state) == game.FlowState.TEST_DONE, game.flow_state_name())
	_ok("testB.result_card_visible", game.get("_flow_notice_layer") != null and (game.get("_flow_notice_layer") as CanvasLayer).visible == true)
	_ok("testB.finished_at_end", absf(float(cine.get("_t")) - 21.75) < 0.2, "t=%.2f" % float(cine.get("_t")))
	await _shot("flow_testB_result_card")
	await _frames(30)
	_ok("testB.completion_stays_once", int(game.opening_complete_count) == 1, "count=" + str(int(game.opening_complete_count)))
	game.call("_on_notice_action", "test_b_continue")
	var world_ok := await _wait_world(900)
	_ok("testB.continue_to_a01", world_ok, "state=%s scene=%s" % [game.flow_state_name(), String(current_scene.name) if current_scene != null else "null"])
	if world_ok:
		await _frames(30)
		_check_world_live(current_scene, "testB.after_continue")
		await _shot("flow_testB_a01_after_continue")
	# second run: skip button path must complete exactly once and reach the world
	var ok2: bool = await game.test_opening_only()
	_ok("testB.skip_run_start", ok2)
	var reached2 := false
	for i in 300:
		await process_frame
		if current_scene != null and current_scene.name == "OpeningCinematic" and not game.is_transitioning():
			reached2 = true
			break
	_ok("testB.skip_run_scene", reached2)
	if reached2:
		await _frames(20)
		(current_scene as Node).call("_on_skip_pressed")
		var done2 := await _wait_flow(game.FlowState.TEST_DONE, 900)
		_ok("testB.skip_completes_once", done2 and int(game.opening_complete_count) == 1, "count=%d state=%s" % [int(game.opening_complete_count), game.flow_state_name()])
		game.call("_on_notice_action", "test_b_continue")
		var world2 := await _wait_world(900)
		_ok("testB.skip_continue_to_a01", world2)
		if world2:
			await _frames(30)
			_check_world_live(current_scene, "testB.after_skip_continue")


func _new_game_round(round_idx: int, extra_checks: bool) -> bool:
	var tag := "testC.round%d" % round_idx
	var menu := current_scene
	_ok(tag + ".menu_ready", menu != null and menu.name == "MainMenu")
	var had_save: bool = game.has_save()
	menu.call("_on_new_game")
	await _frames(3)
	var cf: Node = menu.get("_confirm")
	if cf != null and (cf as Control).visible:
		# A save exists now: the menu asks before overwriting it. Confirm like a player would.
		_ok(tag + ".overwrite_confirm_shown", had_save, "has_save=" + str(had_save))
		menu.call("_on_confirmed")
		await _frames(2)
	else:
		_ok(tag + ".overwrite_confirm_shown", not had_save, "has_save=" + str(had_save))
	var reached_opening := false
	for i in 400:
		await process_frame
		if current_scene != null and current_scene.name == "OpeningCinematic" and not game.is_transitioning():
			reached_opening = true
			break
	_ok(tag + ".new_game_opens_cinematic", reached_opening, "state=%s scene=%s" % [game.flow_state_name(), String(current_scene.name) if current_scene != null else "null"])
	if not reached_opening:
		return false
	var cine := current_scene
	await _frames(10)
	var cam: Camera3D = cine.get("_cam")
	_ok(tag + ".cinematic_camera_visible", cam != null and cam.current and get_root().get_camera_3d() == cam and cam.is_visible_in_tree())
	var revealed := false
	for i in 600:
		await process_frame
		if float(cine.get("_t")) >= 4.6:
			revealed = true
			break
	var fade_rect: ColorRect = cine.get("_fade_rect")
	_ok(tag + ".cinematic_plays_and_reveals", revealed and fade_rect != null and fade_rect.color.a < 0.05, "t=%.2f fade_a=%.2f" % [float(cine.get("_t")), fade_rect.color.a if fade_rect != null else -1.0])
	_ok(tag + ".cinematic_camera_mid", cam != null and cam.current and get_root().get_camera_3d() == cam)
	if round_idx == 1:
		await _shot("flow_testC_round1_cinematic")
	var world_ok := await _wait_world(2600)
	_ok(tag + ".a01_gameplay_reached", world_ok, "state=%s scene=%s" % [game.flow_state_name(), String(current_scene.name) if current_scene != null else "null"])
	if not world_ok:
		return false
	await _frames(30)
	var world := current_scene
	_ok(tag + ".single_completion", int(game.opening_complete_count) == 1, "count=" + str(int(game.opening_complete_count)))
	_check_world_live(world, tag)
	await _shot("flow_testC_round%d_a01" % round_idx)
	if extra_checks:
		await _testc_systems(world)
	return true


func _testc_systems(world: Node) -> void:
	var tag := "testC.systems"
	var pause: Node = world.get("_pause")
	if bool(world.call("qa_snapshot_state")["intro"]) and world.get("_hud") != null:
		world.get("_hud").call("skip_intro")
		await _frames(6)
	pause.call("open")
	await _frames(4)
	_ok(tag + ".pause_opens", paused == true and pause.visible == true)
	pause.call("close_pause")
	await _frames(6)
	_ok(tag + ".pause_resumes", paused == false and int(game.flow_state) == game.FlowState.GAMEPLAY and _player_cam(world).current == true)
	# room transition: move to the centre of another A-room of chapter 1
	var cur: String = String(world.call("qa_snapshot_state")["room"])
	var rooms: Dictionary = world.get("_chapter_rooms")
	var target_room := ""
	for rid in rooms.keys():
		if String(rid) != cur and String(rid).begins_with("A"):
			target_room = String(rid)
			break
	if target_room != "":
		var r: Dictionary = (world.get("_rooms") as Dictionary)[target_room]
		var mn: Array = r["bounds_min"]
		var mx: Array = r["bounds_max"]
		var center := Vector3((float(mn[0]) + float(mx[0])) * 0.5, float(mn[1]) + 0.12, (float(mn[2]) + float(mx[2])) * 0.5)
		world.call("qa_teleport", center, 0.0)
		await _frames(20)
		var st: Dictionary = world.call("qa_snapshot_state")
		_ok(tag + ".room_transition", String(st["room"]) != cur, "%s -> %s" % [cur, String(st["room"])])
		_ok(tag + ".room_transition_target", String(st["room"]) == target_room, "expected=%s got=%s pos=%s" % [target_room, String(st["room"]), str(st["player_pos"])])
		_ok(tag + ".room_transition_camera_ok", _player_cam(world).current and get_root().get_camera_3d() == _player_cam(world) and not paused)
	else:
		_ok(tag + ".room_found", false, "no second A room")
	# chapter transition through the real gate code
	var gate_found := false
	for g in world.get("_interactables"):
		if String(g.get("kind", "")) != "gate":
			continue
		var gpos: Vector3 = g["pos"]
		for off in [Vector3(1.8, 0.0, 0.0), Vector3(-1.8, 0.0, 0.0), Vector3(0.0, 0.0, 1.8), Vector3(0.0, 0.0, -1.8), Vector3(1.8, 0.0, 1.2), Vector3(1.8, 0.0, -1.2), Vector3(1.2, 0.0, 0.0)]:
			world.call("qa_teleport", Vector3(gpos.x + off.x, 0.1, gpos.z + off.z), 0.0)
			await _frames(3)
			world.call("qa_face_point", gpos)
			await _frames(2)
			if String(world.call("qa_snapshot_state")["target"]) == String(g["id"]):
				gate_found = true
				break
		if gate_found:
			world.call("qa_force_interact")
			break
	_ok(tag + ".gate_aimed", gate_found)
	if gate_found:
		var changed := false
		for i in 300:
			await process_frame
			if int(world.call("qa_snapshot_state")["chapter"]) != 1 and not game.is_transitioning():
				changed = true
				break
		_ok(tag + ".chapter_transition", changed, "chapter=" + str(int(world.call("qa_snapshot_state")["chapter"])))
		await _frames(10)
		if bool(world.call("qa_snapshot_state")["intro"]) and world.get("_hud") != null:
			world.get("_hud").call("skip_intro")
			await _frames(8)
		_ok(tag + ".chapter_camera_ok", _player_cam(world).current and get_root().get_camera_3d() == _player_cam(world) and not paused)
	# game over -> retry
	world.call("qa_trigger_game_over")
	await _frames(6)
	_ok(tag + ".game_over_opens", bool(world.call("qa_snapshot_state")["game_over"]) == true)
	world.call("_on_gameover_retry")
	var recovered := false
	for i in 300:
		await process_frame
		if not bool(world.call("qa_snapshot_state")["game_over"]) and not game.is_transitioning() and world.get("_player") != null and world.get("_player").control_enabled == true and not bool(world.get("_loading_chapter")):
			recovered = true
			break
	_ok(tag + ".game_over_retry_recovers", recovered, "state=" + str(world.call("qa_snapshot_state")))
	_ok(tag + ".game_over_retry_camera_ok", _player_cam(world).current and get_root().get_camera_3d() == _player_cam(world) and not paused)
	# leave and return to the application (simulated focus / app pause notifications)
	get_root().propagate_notification(Node.NOTIFICATION_WM_WINDOW_FOCUS_OUT)
	get_root().propagate_notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	await _frames(5)
	get_root().propagate_notification(Node.NOTIFICATION_APPLICATION_RESUMED)
	get_root().propagate_notification(Node.NOTIFICATION_WM_WINDOW_FOCUS_IN)
	await _frames(8)
	_ok(tag + ".app_focus_cycle_ok", paused == false and int(game.flow_state) == game.FlowState.GAMEPLAY and _player_cam(world).current and world.get("_player").control_enabled == true, "paused=%s state=%s" % [str(paused), game.flow_state_name()])


func _run_full_flow() -> void:
	_base_setup()
	game.diag_test = ""
	var rounds_ok := 0
	for round_idx in range(1, 4):
		if round_idx == 1:
			game.set_flow_state(game.FlowState.IDLE)
			game.current_chapter = 1
			game.current_room = "A01"
			await game.change_scene(game.MAIN_MENU, "", "", 0.0, game.FlowState.IDLE, false)
		else:
			await game.goto_main_menu()
		var menu_ok := await _wait_menu()
		_ok("testC.round%d.menu_reached" % round_idx, menu_ok, "state=%s scene=%s save=%s" % [game.flow_state_name(), String(current_scene.name) if current_scene != null else "null", str(game.has_save())])
		if not menu_ok:
			break
		var ok_round := await _new_game_round(round_idx, round_idx == 1)
		if ok_round:
			rounds_ok += 1
	_ok("testC.three_new_game_rounds_reached_gameplay", rounds_ok == 3, "rounds_ok=" + str(rounds_ok))
	_ok("testC.save_written_after_new_game", game.has_save() and int(game.save_data.get("chapter", 0)) >= 1, "save_chapter=" + str(int(game.save_data.get("chapter", 0))))
	_ok("testC.final_state_gameplay", int(game.flow_state) == game.FlowState.GAMEPLAY and not paused, game.flow_state_name())

# ----------------------------------------------------------------------------- v1.4 lighting QA
func _run_lighting() -> void:
	for flag in ["--fresh", "--no-capture", "--start-chapter=1"]:
		if not game.args.has(flag):
			game.args.append(flag)
	game.args.append("--fresh-settings")
	game.clear_save()
	game.load_save()
	game.load_settings()
	game.current_chapter = 1
	change_scene_to_file("res://Scenes/Game/GameWorld.tscn")
	var ok := await _wait_scene("GameWorld", 180)
	_ok("lighting.world_loaded", ok)
	if not ok:
		return
	var world := current_scene
	await _frames(12)
	await _secs(0.8)
	# Room lights boosted: at least one OmniLight3D in a room with energy > 1.5
	var room_lights := 0
	var max_energy := 0.0
	for rid in world.get("_chapter_rooms").keys():
		var r: Node = world.get("_chapter_rooms")[rid]
		for l in r.find_children("*", "OmniLight3D", true, false):
			room_lights += 1
			max_energy = maxf(max_energy, float((l as OmniLight3D).light_energy))
	_ok("lighting.room_omni_lights_present", room_lights > 0, "count=" + str(room_lights))
	_ok("lighting.boosted_energy", max_energy >= 1.5, "max_energy=" + str(snappedf(max_energy, 0.01)))
	# Gate light present
	var gate_lights := 0
	var gate_root: Node = world.get("_gate_root")
	if gate_root != null:
		for l in gate_root.find_children("*_Light", "OmniLight3D", true, false):
			gate_lights += 1
	_ok("lighting.gate_light_present", gate_lights > 0, "count=" + str(gate_lights))
	# Environment exposure boosted
	var env_path := "res://Assets/Lighting/A01_Environment.tres"
	var env_res := load(env_path)
	_ok("lighting.env_loads", env_res != null, env_path)
	if env_res != null:
		_ok("lighting.env_exposure_boosted", float(env_res.tonemap_exposure) >= 1.4, "exposure=" + str(env_res.tonemap_exposure))
		_ok("lighting.env_brightness_set", float(env_res.adjustment_brightness) >= 1.04, "brightness=" + str(env_res.adjustment_brightness))
	# Interactable lights
	var interact_lights: Array = world.get("_interact_lights")
	_ok("lighting.interact_lights_tracked", interact_lights is Array, "count=" + str((interact_lights as Array).size() if interact_lights is Array else -1))
	await _shot("lighting_01_a01")


# ----------------------------------------------------------------------------- v1.4 touch controls QA
func _run_touch() -> void:
	for flag in ["--fresh", "--no-capture", "--start-chapter=1"]:
		if not game.args.has(flag):
			game.args.append(flag)
	game.args.append("--fresh-settings")
	game.clear_save()
	game.load_save()
	game.load_settings()
	game.set_setting("touch_ui", 1)
	game.current_chapter = 1
	change_scene_to_file("res://Scenes/Game/GameWorld.tscn")
	var ok := await _wait_scene("GameWorld", 180)
	_ok("touch.world_loaded", ok)
	if not ok:
		return
	var world := current_scene
	await _frames(12)
	await _secs(0.5)
	var touch: Node = world.get("_touch")
	_ok("touch.controls_visible", touch != null and touch.visible == true)
	# Button hit radii larger than visible (>= 40)
	var centers: Dictionary = touch.call("qa_button_centers")
	_ok("touch.four_buttons", centers.size() == 4, "count=" + str(centers.size()))
	for nm in ["flash", "use", "run", "crouch"]:
		var r: float = float(touch.call("qa_hit_radius", nm))
		_ok("touch.hit_radius_" + nm, r >= 40.0, "r=" + str(snappedf(r, 0.1)))
	# Simulate a drag on the left half to make the joystick appear.
	var vp := get_root().get_visible_rect().size
	var down_pos := Vector2(vp.x * 0.25, vp.y * 0.5)
	var touch_idx := 7
	touch.call("_on_touch_down", touch_idx, down_pos)
	await _frames(2)
	_ok("touch.joystick_appears", bool(touch.call("qa_joystick_visible")), "visible=" + str(touch.call("qa_joystick_visible")))
	touch.call("_on_touch_drag", touch_idx, down_pos + Vector2(40, -20), Vector2(40, -20))
	await _frames(2)
	var mv: Vector2 = touch.call("qa_move_vector")
	_ok("touch.joystick_moves", mv.length() > 0.1, "len=" + str(snappedf(mv.length(), 0.01)))
	touch.call("_on_touch_up", touch_idx)
	await _frames(2)
	_ok("touch.joystick_disappears", not bool(touch.call("qa_joystick_visible")), "visible=" + str(touch.call("qa_joystick_visible")))
	await _shot("touch_01_dynamic_joystick")
