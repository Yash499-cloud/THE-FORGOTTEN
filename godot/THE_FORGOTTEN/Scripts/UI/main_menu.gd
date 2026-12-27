extends Control
## THE FORGOTTEN - main menu. Fully functional: New Game (opening cinematic),
## Continue (latest checkpoint), Settings, Credits, Exit, with animated logo,
## slow cinematic backdrop, drifting fog, dust motes and confirmation dialogs.

const BACKDROP := "res://Assets/UI/menu_backdrop.png"
const FALLBACK_BACKDROP := "res://Documentation/Screenshots/ch01_a05_main_reception.png"
const DIAG_MENU := preload("res://Scripts/UI/diag_menu.gd")

var _bg: TextureRect = null
var _atmos: MenuAtmosphere = null
var _logo: VBoxContainer = null
var _title_label: Label = null
var _tagline: Label = null
var _line: ColorRect = null
var _new_btn: Button = null
var _continue_btn: Button = null
var _save_info: Label = null
var _settings: Control = null
var _confirm: Control = null
var _credits: Control = null
var _credits_scroll: ScrollContainer = null
var _credits_back: Button = null
var _amb1: AudioStreamPlayer = null
var _amb2: AudioStreamPlayer = null
var _busy: bool = false
var _t: float = 0.0
var _pending_action: String = ""
var _diag_menu: Control = null


func _ready() -> void:
	theme = UiKit.make_theme()
	UiKit.full_rect(self)
	Game.input_enabled_control = false
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Game.load_save()
	_build()
	_refresh_continue()
	Game.settings_changed.connect(_refresh_continue)
	_amb1 = Game.make_ambience_player("amb_wind_outdoor", -7.0)
	_amb2 = Game.make_ambience_player("amb_cinematic", -17.0)
	add_child(_amb1)
	add_child(_amb2)
	if _amb1.stream != null:
		_amb1.play()
	if _amb2.stream != null:
		_amb2.play()
	_play_intro()
	if Game.has_arg("--menu-credits"):
		_open_credits()
	elif Game.has_arg("--menu-settings"):
		_settings.call("open")
	else:
		_new_btn.grab_focus.call_deferred()
	if Game.has_arg("--qa-auto-new"):
		_on_new_game.call_deferred()
	Game.flow_log("MAIN_MENU_READY", "save=%s continue_enabled=%s args=%s" % [str(Game.has_save()), str(not _continue_btn.disabled), str(Game.args)])


func _build() -> void:
	# --- cinematic background
	_bg = TextureRect.new()
	_bg.name = "Backdrop"
	UiKit.full_rect(_bg)
	_bg.offset_left = -24
	_bg.offset_top = -24
	_bg.offset_right = 24
	_bg.offset_bottom = 24
	_bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_bg.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if ResourceLoader.exists(BACKDROP):
		_bg.texture = load(BACKDROP)
	elif ResourceLoader.exists(FALLBACK_BACKDROP):
		_bg.texture = load(FALLBACK_BACKDROP)
	add_child(_bg)

	# slow push-in
	_bg.resized.connect(func() -> void:
		_bg.pivot_offset = _bg.size * 0.5
	)
	var bg_tw := create_tween().set_loops()
	bg_tw.tween_property(_bg, "scale", Vector2(1.075, 1.075), 22.0).from(Vector2(1.0, 1.0)).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	bg_tw.tween_property(_bg, "scale", Vector2(1.0, 1.0), 22.0).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)

	_atmos = MenuAtmosphere.new()
	_atmos.name = "Atmosphere"
	UiKit.full_rect(_atmos)
	_atmos.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_atmos)

	# --- foreground layout
	var margins := MarginContainer.new()
	UiKit.full_rect(margins)
	margins.add_theme_constant_override("margin_left", 88)
	margins.add_theme_constant_override("margin_right", 72)
	margins.add_theme_constant_override("margin_top", 46)
	margins.add_theme_constant_override("margin_bottom", 34)
	margins.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(margins)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 0)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margins.add_child(col)

	# logo block
	_logo = VBoxContainer.new()
	_logo.add_theme_constant_override("separation", 0)
	_logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(_logo)
	var kicker_row := HBoxContainer.new()
	kicker_row.add_theme_constant_override("separation", 12)
	kicker_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_logo.add_child(kicker_row)
	var tick := ColorRect.new()
	tick.color = UiKit.C_RUST
	tick.custom_minimum_size = Vector2(34, 2)
	tick.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	kicker_row.add_child(tick)
	kicker_row.add_child(UiKit.label("NOVA TOYS ARCHIVE   //   FACILITY 07   //   1998", 19, Color(0.86, 0.59, 0.42), UiKit.body_font(600)))
	var the := UiKit.label("T H E", 36, Color(0.84, 0.8, 0.72), UiKit.title_font(600))
	the.add_theme_constant_override("outline_size", 0)
	_logo.add_child(the)
	_title_label = UiKit.title("FORGOTTEN", 106, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 800)
	_title_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_title_label.add_theme_constant_override("shadow_offset_x", 4)
	_title_label.add_theme_constant_override("shadow_offset_y", 6)
	_title_label.add_theme_constant_override("shadow_outline_size", 8)
	_logo.add_child(_title_label)
	_line = ColorRect.new()
	_line.color = UiKit.C_RUST
	_line.custom_minimum_size = Vector2(0, 2)
	_line.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_logo.add_child(_line)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 12)
	_logo.add_child(gap)
	_tagline = UiKit.label("WHAT WAS BUILT HERE WAS NEVER MEANT TO BE FOUND.", 25, Color(0.83, 0.84, 0.8), UiKit.body_font(500))
	_logo.add_child(_tagline)

	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(spacer)

	# menu buttons
	var buttons := VBoxContainer.new()
	buttons.name = "MenuButtons"
	buttons.add_theme_constant_override("separation", 8)
	buttons.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	col.add_child(buttons)
	_new_btn = UiKit.menu_button("NEW GAME", 430)
	_new_btn.name = "BtnNewGame"
	_new_btn.pressed.connect(_on_new_game)
	buttons.add_child(_new_btn)
	_continue_btn = UiKit.menu_button("CONTINUE", 430)
	_continue_btn.name = "BtnContinue"
	_continue_btn.pressed.connect(_on_continue)
	buttons.add_child(_continue_btn)
	var settings_btn := UiKit.menu_button("SETTINGS", 430)
	settings_btn.name = "BtnSettings"
	settings_btn.pressed.connect(func() -> void: _settings.call("open"))
	buttons.add_child(settings_btn)
	var credits_btn := UiKit.menu_button("CREDITS", 430)
	credits_btn.name = "BtnCredits"
	credits_btn.pressed.connect(_open_credits)
	buttons.add_child(credits_btn)
	var exit_btn := UiKit.menu_button("EXIT", 430)
	exit_btn.name = "BtnExit"
	exit_btn.pressed.connect(_on_exit)
	buttons.add_child(exit_btn)

	_save_info = UiKit.label("", 19, Color(0.72, 0.68, 0.6), UiKit.body_font(500))
	_save_info.custom_minimum_size = Vector2(0, 30)
	_save_info.size_flags_vertical = Control.SIZE_SHRINK_END
	col.add_child(_save_info)

	# footer
	var foot := HBoxContainer.new()
	foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(foot)
	var ver := UiKit.label("THE FORGOTTEN  //  v%s  //  A FIRST-PERSON HORROR ADVENTURE" % Game.VERSION, 18, UiKit.C_FAINT)
	ver.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_child(ver)
	foot.add_child(UiKit.label("WASD MOVE   ·   MOUSE LOOK   ·   E INTERACT   ·   F FLASHLIGHT   ·   ESC PAUSE", 17, UiKit.C_FAINT))
	if Game.diag_available():
		var diag_btn := UiKit.small_button("DIAG", 96)
		diag_btn.name = "BtnDiagnostics"
		diag_btn.tooltip_text = "Flow diagnostics and tests"
		diag_btn.add_theme_font_size_override("font_size", 20)
		diag_btn.pressed.connect(_open_diag)
		foot.add_child(diag_btn)

	# --- modal layers
	_settings = preload("res://Scripts/UI/settings_panel.gd").new()
	_settings.name = "SettingsPanel"
	add_child(_settings)
	_settings.connect("closed", _on_settings_closed)
	_confirm = preload("res://Scripts/UI/confirm_dialog.gd").new()
	_confirm.name = "ConfirmDialog"
	add_child(_confirm)
	_confirm.connect("confirmed", _on_confirmed)
	_confirm.connect("cancelled", _on_cancelled)
	_build_credits()


func _build_credits() -> void:
	_credits = Control.new()
	_credits.name = "CreditsScreen"
	UiKit.full_rect(_credits)
	_credits.mouse_filter = Control.MOUSE_FILTER_STOP
	_credits.visible = false
	add_child(_credits)
	var dim := ColorRect.new()
	dim.color = Color(0.008, 0.012, 0.016, 0.9)
	UiKit.full_rect(dim)
	_credits.add_child(dim)
	var center := CenterContainer.new()
	UiKit.full_rect(center)
	_credits.add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(980, 620)
	panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.045, 0.063, 0.075, 0.985), Color(0.5, 0.38, 0.28, 0.55), 0, 1, 3, 42, 30))
	center.add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	panel.add_child(v)
	var head := HBoxContainer.new()
	v.add_child(head)
	var titles := VBoxContainer.new()
	titles.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	titles.add_theme_constant_override("separation", 0)
	head.add_child(titles)
	titles.add_child(UiKit.label("NOVA TOYS // FACILITY 07", 18, UiKit.C_RUST, UiKit.body_font(600)))
	titles.add_child(UiKit.title("CREDITS", 44, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700))
	head.add_child(UiKit.label("END OF SHIFT", 20, UiKit.C_FAINT))
	v.add_child(UiKit.hsep(Color(0.6, 0.34, 0.2, 0.6), 1))
	_credits_scroll = ScrollContainer.new()
	_credits_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_credits_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_credits_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	v.add_child(_credits_scroll)
	var content := VBoxContainer.new()
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	content.add_theme_constant_override("separation", 6)
	_credits_scroll.add_child(content)
	content.add_child(UiKit.title("THE FORGOTTEN", 52, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700))
	content.add_child(UiKit.label("A first-person industrial horror adventure set inside the abandoned NOVA TOYS factory.", 25, UiKit.C_DIM))
	var sections := [
		["WORLD & ENVIRONMENT", "24 areas, 24 connectors, 6 secret rooms and 4 chapters.\n54 rooms, 53 portals, 8 puzzle setups and 6 hidden documents.\nAll original environment models, materials and textures preserved."],
		["PROTAGONIST", "Original explorer design: layered field jacket, cargo trousers, boots,\nbackpack, headset and torch. 27,180-triangle rigged model with nine\nfull-body actions; 10,368-triangle first-person arms and torch."],
		["GAME SYSTEMS", "First-person movement, sprint, crouch, head motion, torch battery,\nworld inspection, hidden documents, chapter transitions, checkpoints,\ntouch controls, settings, pause and loading screens."],
		["OPENING CINEMATIC", "NOVA TOYS parking lot exterior, fog, practical lights, cinematic\ncamera move, protagonist approach and transition to the forest road."],
		["SOUND", "Original procedural audio: industrial rooms, tunnel drone, cinematic\nbed, footsteps, metal doors, electrical hum, torch and interface sounds.\nNo third-party recordings or copyrighted film/game audio are used."],
		["TYPEFACES", "Cinzel by Natanael Gama (SIL Open Font License 1.1).\nBarlow Condensed by Jeremy Tribby (SIL Open Font License 1.1).\nLicense texts are included in Assets/UI/Fonts."],
		["ENGINE", "Godot Engine 4.3 stable (MIT License), Mobile renderer.\nProject target: Godot 4.8. Built for Android ARM64.\nGodot is © Juan Linietsky, Ariel Manzur and contributors."],
	]
	for s in sections:
		var gap := Control.new()
		gap.custom_minimum_size = Vector2(0, 10)
		content.add_child(gap)
		content.add_child(UiKit.label(String(s[0]), 21, UiKit.C_AMBER, UiKit.body_font(600)))
		var body := UiKit.label(String(s[1]), 23, Color(0.8, 0.82, 0.79))
		body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		body.custom_minimum_size = Vector2(850, 0)
		content.add_child(body)
	var gap2 := Control.new()
	gap2.custom_minimum_size = Vector2(0, 24)
	content.add_child(gap2)
	content.add_child(UiKit.label("For those who kept the lights on.", 26, UiKit.C_BONE, UiKit.title_font(500)))
	content.add_child(UiKit.label("© 2026 THE FORGOTTEN PROJECT", 19, UiKit.C_FAINT))
	var gap3 := Control.new()
	gap3.custom_minimum_size = Vector2(0, 20)
	content.add_child(gap3)
	v.add_child(UiKit.hsep(Color(0.4, 0.36, 0.3, 0.3), 1))
	var foot := HBoxContainer.new()
	v.add_child(foot)
	var hint := UiKit.label("The list scrolls automatically. Use the mouse wheel or drag to read.", 19, UiKit.C_FAINT)
	hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_child(hint)
	_credits_back = UiKit.small_button("BACK", 240)
	_credits_back.name = "CreditsBack"
	_credits_back.pressed.connect(_close_credits)
	foot.add_child(_credits_back)


func _play_intro() -> void:
	_logo.modulate.a = 0.0
	_logo.position.y += 14
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(_logo, "modulate:a", 1.0, 1.4).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(_logo, "position:y", _logo.position.y - 14, 1.4).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(_line, "custom_minimum_size:x", 420.0, 1.2).set_delay(0.35).set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_OUT)


func _process(delta: float) -> void:
	_t += delta
	if _title_label != null:
		# subtle breathing glow plus rare, low-amplitude tube-light flicker
		var breath := 0.94 + 0.06 * sin(_t * 1.15)
		var flick := 1.0
		var phase := fmod(_t, 7.3)
		if phase < 0.09 or (phase > 0.17 and phase < 0.22):
			flick = 0.72
		_title_label.modulate = Color(breath * flick, breath * flick * 0.98, breath * flick * 0.94, 1.0)
	if _credits != null and _credits.visible and _credits_scroll != null:
		var bar := _credits_scroll.get_v_scroll_bar()
		if bar != null and bar.max_value > bar.page:
			var next := _credits_scroll.scroll_vertical + int(delta * 22.0)
			if next > int(bar.max_value - bar.page) + 26:
				next = 0
			_credits_scroll.scroll_vertical = mini(next, int(bar.max_value - bar.page))


func _refresh_continue() -> void:
	Game.load_save()
	if Game.has_save():
		_continue_btn.disabled = false
		var s: Dictionary = Game.save_data
		var ch: Dictionary = Game.chapter_info(int(s.get("chapter", 1)))
		_save_info.text = "CHECKPOINT   //   CHAPTER %s — %s   //   %s   //   %s" % [ch["roman"], ch["title"], Game.area_label(String(s.get("room", "A01"))), Game.format_time(int(s.get("timestamp", 0)))]
	else:
		_continue_btn.disabled = true
		_save_info.text = "NO CHECKPOINT YET   //   START A NEW GAME"


func _on_new_game() -> void:
	Game.flow_log("NEW_GAME_CLICK", "New Game button pressed; busy=%s has_save=%s" % [str(_busy), str(Game.has_save())])
	if _busy:
		return
	if Game.has_save():
		_pending_action = "new"
		Game.flow_log("NEW_GAME_CONFIRM_OPEN", "existing checkpoint found; asking to overwrite")
		_confirm.call("open", "START A NEW GAME?", "A checkpoint for %s already exists. Starting again erases that checkpoint and begins at the forest road after the opening cinematic." % Game.area_label(String(Game.save_data.get("room", "A01"))), "START NEW GAME", true, "KEEP CHECKPOINT")
	else:
		_start_new_game()


func _start_new_game() -> void:
	if _busy:
		Game.flow_log("NEW_GAME_IGNORED", "menu already busy")
		return
	_busy = true
	Game.flow_log("NEW_GAME_START", "menu _start_new_game: awaiting Game.start_new_game")
	var ok: bool = await Game.start_new_game()
	if not ok and is_inside_tree() and Game.is_transitioning():
		# The menu reveal fade was still finishing. Wait for it, then start once.
		Game.flow_log("NEW_GAME_WAIT", "menu reveal transition still finishing; waiting before one retry")
		for i in 240:
			await get_tree().process_frame
			if not Game.is_transitioning():
				break
		if is_inside_tree():
			ok = await Game.start_new_game()
	if not ok:
		Game.flow_log("NEW_GAME_NOT_STARTED", "Game.start_new_game returned false")
		if is_inside_tree():
			_busy = false


func _on_continue() -> void:
	Game.flow_log("CONTINUE_CLICK", "Continue button pressed; busy=%s has_save=%s" % [str(_busy), str(Game.has_save())])
	if _busy or not Game.has_save():
		return
	_busy = true
	var ok: bool = await Game.resume_from_checkpoint()
	if not ok and is_inside_tree() and Game.is_transitioning():
		Game.flow_log("CONTINUE_WAIT", "menu reveal transition still finishing; waiting before one retry")
		for i in 240:
			await get_tree().process_frame
			if not Game.is_transitioning():
				break
		if is_inside_tree():
			ok = await Game.resume_from_checkpoint()
	if not ok:
		Game.flow_log("CONTINUE_NOT_STARTED", "Game.resume_from_checkpoint returned false")
		if is_inside_tree():
			_busy = false


func _open_diag() -> void:
	if _diag_menu != null and is_instance_valid(_diag_menu):
		return
	Game.flow_log("DIAG_MENU_OPEN", "from main menu")
	_diag_menu = DIAG_MENU.new()
	_diag_menu.name = "DiagMenu"
	add_child(_diag_menu)
	_diag_menu.connect("closed", _on_diag_closed)


func _on_diag_closed() -> void:
	_diag_menu = null
	if _new_btn != null and is_inside_tree():
		_new_btn.grab_focus.call_deferred()


func _on_exit() -> void:
	_pending_action = "exit"
	_confirm.call("open", "LEAVE THE FACILITY?", "Close THE FORGOTTEN and return to your device. Your latest checkpoint stays saved.", "EXIT GAME", false, "STAY")


func _on_confirmed() -> void:
	var action := _pending_action
	_pending_action = ""
	Game.flow_log("CONFIRM_DIALOG_CONFIRMED", "action=" + action)
	if action == "new":
		_start_new_game()
	elif action == "exit":
		get_tree().quit()
	else:
		_settings.call("open")


func _on_cancelled() -> void:
	Game.flow_log("CONFIRM_DIALOG_CANCELLED", "action=" + _pending_action)
	_pending_action = ""


func _on_settings_closed() -> void:
	Game.load_settings()
	_refresh_continue()
	if _new_btn != null:
		_new_btn.grab_focus.call_deferred()


func _open_credits() -> void:
	_credits.visible = true
	_credits.modulate.a = 0.0
	_credits_scroll.scroll_vertical = 0
	var tw := create_tween()
	tw.tween_property(_credits, "modulate:a", 1.0, 0.25)
	_credits_back.grab_focus.call_deferred()


func _close_credits() -> void:
	Game.play_ui("ui_back", -8.0)
	_credits.visible = false
	_new_btn.grab_focus.call_deferred()


# ----------------------------------------------------------------------------- background atmosphere
class MenuAtmosphere extends Control:
	var t: float = 0.0
	var fog_tex: GradientTexture2D = null
	var left_tex: GradientTexture2D = null
	var bottom_tex: GradientTexture2D = null
	var top_tex: GradientTexture2D = null
	var motes: Array = []

	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		set_process(true)
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
		g.colors = PackedColorArray([Color(1, 1, 1, 0.95), Color(1, 1, 1, 0.45), Color(1, 1, 1, 0.0)])
		fog_tex = GradientTexture2D.new()
		fog_tex.gradient = g
		fog_tex.fill = GradientTexture2D.FILL_RADIAL
		fog_tex.fill_from = Vector2(0.5, 0.5)
		fog_tex.fill_to = Vector2(1.0, 0.5)
		fog_tex.width = 256
		fog_tex.height = 256

		var gl := Gradient.new()
		gl.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
		gl.colors = PackedColorArray([Color(1, 1, 1, 1.0), Color(1, 1, 1, 0.82), Color(1, 1, 1, 0.0)])
		left_tex = GradientTexture2D.new()
		left_tex.gradient = gl
		left_tex.fill_from = Vector2(0, 0.5)
		left_tex.fill_to = Vector2(1, 0.5)
		left_tex.width = 128
		left_tex.height = 8

		var gb := Gradient.new()
		gb.offsets = PackedFloat32Array([0.0, 1.0])
		gb.colors = PackedColorArray([Color(1, 1, 1, 0.0), Color(1, 1, 1, 1.0)])
		bottom_tex = GradientTexture2D.new()
		bottom_tex.gradient = gb
		bottom_tex.fill_from = Vector2(0.5, 0)
		bottom_tex.fill_to = Vector2(0.5, 1)
		bottom_tex.width = 8
		bottom_tex.height = 128
		top_tex = GradientTexture2D.new()
		top_tex.gradient = gb
		top_tex.fill_from = Vector2(0.5, 1)
		top_tex.fill_to = Vector2(0.5, 0)
		top_tex.width = 8
		top_tex.height = 128

		var rng := RandomNumberGenerator.new()
		rng.seed = 19980707
		for i in 38:
			motes.append([rng.randf(), rng.randf(), rng.randf_range(0.7, 2.3), rng.randf_range(0.004, 0.016), rng.randf_range(0.008, 0.028), rng.randf_range(0.0, 6.0)])

	func _process(delta: float) -> void:
		t += delta
		queue_redraw()

	func _draw() -> void:
		var s := size
		# cinematic vignette and legibility gradients
		draw_texture_rect(left_tex, Rect2(0, 0, s.x * 0.72, s.y), false, Color(0.008, 0.012, 0.017, 0.94))
		draw_texture_rect(bottom_tex, Rect2(0, s.y * 0.52, s.x, s.y * 0.48), false, Color(0.0, 0.0, 0.0, 0.72))
		draw_texture_rect(top_tex, Rect2(0, 0, s.x, s.y * 0.25), false, Color(0.0, 0.0, 0.0, 0.6))
		# drifting ground fog
		for i in 5:
			var fx := fposmod(i * 0.24 + t * (0.008 + 0.003 * i), 1.25) - 0.12
			var fy := 0.62 + 0.1 * sin(t * 0.06 + i * 2.1)
			var fw := s.x * (0.6 + 0.08 * i)
			draw_texture_rect(fog_tex, Rect2(s.x * fx - fw * 0.3, s.y * fy - fw * 0.25, fw, fw * 0.55), false, Color(0.62, 0.69, 0.72, 0.085 + 0.025 * sin(t * 0.33 + i)))
		# slow dust motes in the light
		for m in motes:
			var mx := fposmod(m[0] + t * m[3] * (1.0 + 0.4 * sin(t * 0.3 + m[5])), 1.0) * s.x
			var my := fposmod(m[1] - t * m[4] + 0.02 * sin(t * 0.5 + m[5]), 1.0) * s.y
			var a := 0.07 + 0.08 * (0.5 + 0.5 * sin(t * 1.1 + m[5]))
			draw_circle(Vector2(mx, my), m[2], Color(0.92, 0.82, 0.65, clampf(a, 0.0, 1.0)))
		# thin frame lines
		draw_rect(Rect2(34, 34, s.x - 68, 1), Color(0.71, 0.4, 0.24, 0.28))
		draw_rect(Rect2(34, s.y - 35, s.x - 68, 1), Color(0.71, 0.4, 0.24, 0.2))
