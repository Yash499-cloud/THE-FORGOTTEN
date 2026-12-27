extends CanvasLayer
## In-game HUD: minimal torch/battery cluster, area + objective, crosshair,
## interaction prompt, document/clue reader, chapter intro, checkpoint toast,
## game-over recovery and brightness layer.

signal pause_pressed
signal reader_closed
signal intro_finished
signal retry_requested
signal menu_requested

var reader_open: bool = false
var intro_active: bool = false
var game_over_active: bool = false
var _root: Control = null
var _reader_overlay: Control = null
var _reader_panel: PanelContainer = null
var _reader_kicker: Label = null
var _reader_title: Label = null
var _reader_body: Label = null
var _reader_close: Button = null
var _reader_hint: Label = null
var _reader_scroll: ScrollContainer = null
var _reader_callback: Callable = Callable()
var _intro_overlay: Control = null
var _intro_chapter: Label = null
var _intro_title: Label = null
var _intro_sub: Label = null
var _intro_time: float = 0.0
var _intro_duration: float = 3.4
var _intro_done_called: bool = false
var _intro_callback: Callable = Callable()
var _gameover_overlay: Control = null
var _gameover_title: Label = null
var _gameover_sub: Label = null
var _gameover_retry: Button = null
var _gameover_menu: Button = null
var _prompt_panel: PanelContainer = null
var _prompt_key: PanelContainer = null
var _prompt_key_label: Label = null
var _prompt_label: Label = null
var _prompt_text_cache: String = ""
var _torch_on: bool = true
var _battery: float = 100.0
var _torch_state: Label = null
var _battery_label: Label = null
var _battery_fill: ColorRect = null
var _battery_bar: Control = null
var _torch_icon: Control = null
var _chapter_label: Label = null
var _area_label: Label = null
var _objective_label: Label = null
var _docs_label: Label = null
var _toast_label: Label = null
var _toast_time: float = 0.0
var _toast_tween: Tween = null
var _pause_btn: Button = null
var _brightness: ColorRect = null
var _crosshair: Control = null
var _reader_dark_panel: StyleBoxFlat = null
var _reader_paper_panel: StyleBoxFlat = null
var _reader_title_color_dark: Color = Color("e9e1d1")
var _touch_mode: bool = false
var _prompt_tween: Tween = null
var _t: float = 0.0


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build()
	Game.settings_changed.connect(_on_settings_changed)
	_on_settings_changed()


func _build() -> void:
	_root = Control.new()
	_root.name = "HUDRoot"
	_root.theme = UiKit.make_theme()
	UiKit.full_rect(_root)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	_brightness = ColorRect.new()
	_brightness.name = "BrightnessLayer"
	_brightness.color = Color(0, 0, 0, 0)
	UiKit.full_rect(_brightness)
	_brightness.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_brightness)

	# --- top-left: chapter, area, objective
	var top_left := VBoxContainer.new()
	top_left.name = "TopLeft"
	top_left.position = Vector2(30, 24)
	top_left.custom_minimum_size = Vector2(620, 0)
	top_left.add_theme_constant_override("separation", 0)
	top_left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(top_left)
	_chapter_label = UiKit.label("CHAPTER I  //  NOVA TOYS", 18, Color(0.86, 0.58, 0.4), UiKit.body_font(600))
	_chapter_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	_chapter_label.add_theme_constant_override("shadow_offset_y", 2)
	top_left.add_child(_chapter_label)
	_area_label = UiKit.title("FORGOTTEN FOREST ROAD", 30, Color(0.94, 0.9, 0.83), HORIZONTAL_ALIGNMENT_LEFT, 600)
	_area_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_area_label.add_theme_constant_override("shadow_offset_x", 2)
	_area_label.add_theme_constant_override("shadow_offset_y", 3)
	top_left.add_child(_area_label)
	var obj_row := HBoxContainer.new()
	obj_row.add_theme_constant_override("separation", 8)
	obj_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_left.add_child(obj_row)
	var obj_tag := ColorRect.new()
	obj_tag.color = Color(0.78, 0.38, 0.2, 0.95)
	obj_tag.custom_minimum_size = Vector2(3, 16)
	obj_tag.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	obj_row.add_child(obj_tag)
	_objective_label = UiKit.label("REACH THE NOVA TOYS GATE", 20, Color(0.8, 0.8, 0.76), UiKit.body_font(500))
	_objective_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	_objective_label.add_theme_constant_override("shadow_offset_y", 2)
	obj_row.add_child(_objective_label)

	# --- top-right: pause + document count
	_pause_btn = Button.new()
	_pause_btn.name = "PauseButton"
	_pause_btn.text = "II"
	_pause_btn.tooltip_text = "Pause"
	_pause_btn.focus_mode = Control.FOCUS_NONE
	_pause_btn.custom_minimum_size = Vector2(58, 50)
	_pause_btn.position = Vector2(1280 - 30 - 58, 22)
	_pause_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_pause_btn.position = Vector2(-30 - 58, 22)
	_pause_btn.add_theme_font_override("font", UiKit.body_font(600))
	_pause_btn.add_theme_font_size_override("font_size", 24)
	_pause_btn.add_theme_stylebox_override("normal", UiKit.flat_box(Color(0.04, 0.06, 0.075, 0.62), Color(0.75, 0.38, 0.2, 0.7), 0, 1, 2, 8, 4))
	_pause_btn.add_theme_stylebox_override("hover", UiKit.flat_box(Color(0.45, 0.2, 0.1, 0.9), UiKit.C_AMBER, 0, 1, 2, 8, 4))
	_pause_btn.add_theme_stylebox_override("pressed", UiKit.flat_box(Color(0.3, 0.13, 0.06, 0.95), UiKit.C_AMBER, 0, 1, 2, 8, 4))
	_pause_btn.pressed.connect(func() -> void:
		Game.play_ui("ui_click", -8.0)
		pause_pressed.emit()
	)
	_root.add_child(_pause_btn)
	_docs_label = UiKit.label("DOCUMENTS  0 / 6", 18, Color(0.78, 0.74, 0.67), UiKit.body_font(600), HORIZONTAL_ALIGNMENT_RIGHT)
	_docs_label.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_docs_label.position = Vector2(-30 - 190, 80)
	_docs_label.size = Vector2(190, 24)
	_docs_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	_docs_label.add_theme_constant_override("shadow_offset_y", 2)
	_root.add_child(_docs_label)

	# --- crosshair
	_crosshair = Control.new()
	_crosshair.name = "Crosshair"
	_crosshair.set_anchors_preset(Control.PRESET_CENTER)
	_crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_crosshair.draw.connect(func() -> void:
		_crosshair.draw_circle(Vector2.ZERO, 2.2, Color(0.95, 0.9, 0.82, 0.58))
		_crosshair.draw_arc(Vector2.ZERO, 7.0, 0.0, TAU, 20, Color(0.95, 0.9, 0.82, 0.14), 1.2)
	)
	_root.add_child(_crosshair)

	# --- bottom-left torch / battery
	var torch := HBoxContainer.new()
	torch.name = "TorchCluster"
	torch.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	torch.position = Vector2(30, -30 - 66)
	torch.custom_minimum_size = Vector2(360, 62)
	torch.add_theme_constant_override("separation", 12)
	torch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(torch)
	_torch_icon = Control.new()
	_torch_icon.custom_minimum_size = Vector2(54, 46)
	_torch_icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_torch_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_torch_icon.draw.connect(_draw_torch_icon)
	torch.add_child(_torch_icon)
	var tcol := VBoxContainer.new()
	tcol.add_theme_constant_override("separation", 1)
	tcol.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	tcol.mouse_filter = Control.MOUSE_FILTER_IGNORE
	torch.add_child(tcol)
	var trow := HBoxContainer.new()
	trow.add_theme_constant_override("separation", 10)
	trow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tcol.add_child(trow)
	_torch_state = UiKit.label("TORCH  //  ON", 20, Color(0.92, 0.87, 0.77), UiKit.body_font(600))
	_torch_state.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_torch_state.add_theme_constant_override("shadow_offset_y", 2)
	trow.add_child(_torch_state)
	_battery_label = UiKit.label("100%", 20, UiKit.C_AMBER, UiKit.body_font(600))
	_battery_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_battery_label.add_theme_constant_override("shadow_offset_y", 2)
	trow.add_child(_battery_label)
	var bar_wrap := Control.new()
	bar_wrap.custom_minimum_size = Vector2(190, 8)
	bar_wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tcol.add_child(bar_wrap)
	_battery_bar = bar_wrap
	var bar_bg := ColorRect.new()
	bar_bg.color = Color(0.12, 0.15, 0.16, 0.8)
	bar_bg.position = Vector2(0, 2)
	bar_bg.size = Vector2(190, 4)
	bar_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar_wrap.add_child(bar_bg)
	_battery_fill = ColorRect.new()
	_battery_fill.color = UiKit.C_AMBER
	_battery_fill.position = Vector2(0, 2)
	_battery_fill.size = Vector2(190, 4)
	_battery_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar_wrap.add_child(_battery_fill)

	# --- interaction prompt (just below centre)
	_prompt_panel = PanelContainer.new()
	_prompt_panel.name = "PromptPanel"
	_prompt_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_prompt_panel.position = Vector2(-260, 0)
	_prompt_panel.custom_minimum_size = Vector2(520, 52)
	_prompt_panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.025, 0.038, 0.047, 0.82), Color(0.75, 0.4, 0.22, 0.5), 0, 1, 2, 16, 9))
	_prompt_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_prompt_panel.visible = false
	# Position is set by anchors in _layout_prompt() using viewport-independent anchors.
	_prompt_panel.anchor_left = 0.5
	_prompt_panel.anchor_right = 0.5
	_prompt_panel.anchor_top = 0.5
	_prompt_panel.anchor_bottom = 0.5
	_prompt_panel.offset_left = -310
	_prompt_panel.offset_right = 310
	_prompt_panel.offset_top = 72
	_prompt_panel.offset_bottom = 124
	_root.add_child(_prompt_panel)
	var prow := HBoxContainer.new()
	prow.alignment = BoxContainer.ALIGNMENT_CENTER
	prow.add_theme_constant_override("separation", 12)
	prow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_prompt_panel.add_child(prow)
	_prompt_key = PanelContainer.new()
	_prompt_key.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.72, 0.34, 0.17, 0.95), Color(0, 0, 0, 0), 0, 0, 2, 9, 2))
	_prompt_key.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_prompt_key.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prow.add_child(_prompt_key)
	_prompt_key_label = UiKit.label("E", 22, Color("fff5e8"), UiKit.body_font(600), HORIZONTAL_ALIGNMENT_CENTER)
	_prompt_key.add_child(_prompt_key_label)
	_prompt_label = UiKit.label("", 25, Color(0.96, 0.92, 0.84), UiKit.body_font(500), HORIZONTAL_ALIGNMENT_CENTER)
	_prompt_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	prow.add_child(_prompt_label)

	# --- toast
	_toast_label = UiKit.label("", 21, Color(0.92, 0.86, 0.76), UiKit.body_font(600), HORIZONTAL_ALIGNMENT_CENTER)
	_toast_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_toast_label.offset_left = -420
	_toast_label.offset_right = 420
	_toast_label.offset_top = 92
	_toast_label.offset_bottom = 124
	_toast_label.modulate.a = 0.0
	_toast_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_toast_label.add_theme_constant_override("shadow_offset_y", 2)
	_root.add_child(_toast_label)

	_build_reader()
	_build_chapter_intro()
	_build_game_over()


func _build_reader() -> void:
	_reader_overlay = Control.new()
	_reader_overlay.name = "ReaderOverlay"
	UiKit.full_rect(_reader_overlay)
	_reader_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	_reader_overlay.visible = false
	_root.add_child(_reader_overlay)
	var dim := ColorRect.new()
	dim.color = Color(0.005, 0.008, 0.012, 0.84)
	UiKit.full_rect(dim)
	_reader_overlay.add_child(dim)
	var center := CenterContainer.new()
	UiKit.full_rect(center)
	_reader_overlay.add_child(center)
	_reader_panel = PanelContainer.new()
	_reader_panel.custom_minimum_size = Vector2(900, 0)
	_reader_dark_panel = UiKit.flat_box(Color(0.048, 0.068, 0.08, 0.985), Color(0.72, 0.4, 0.22, 0.65), 0, 1, 3, 46, 34)
	_reader_paper_panel = UiKit.flat_box(Color(0.84, 0.8, 0.7, 0.985), Color(0.32, 0.21, 0.14, 0.8), 6, 0, 2, 50, 38)
	_reader_panel.add_theme_stylebox_override("panel", _reader_dark_panel)
	center.add_child(_reader_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	_reader_panel.add_child(v)
	_reader_kicker = UiKit.label("NOVA TOYS  //  INTERNAL DOCUMENT", 19, UiKit.C_RUST, UiKit.body_font(600))
	v.add_child(_reader_kicker)
	_reader_title = UiKit.title("DOCUMENT", 40, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700)
	_reader_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_reader_title.custom_minimum_size = Vector2(790, 0)
	v.add_child(_reader_title)
	v.add_child(UiKit.hsep(Color(0.5, 0.36, 0.26, 0.55), 1))
	_reader_scroll = ScrollContainer.new()
	_reader_scroll.custom_minimum_size = Vector2(790, 250)
	_reader_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_reader_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	v.add_child(_reader_scroll)
	_reader_body = UiKit.label("", 27, Color(0.86, 0.86, 0.82))
	_reader_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_reader_body.custom_minimum_size = Vector2(760, 0)
	_reader_body.add_theme_constant_override("line_spacing", 8)
	_reader_scroll.add_child(_reader_body)
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 12)
	v.add_child(foot)
	_reader_hint = UiKit.label("", 20, UiKit.C_FAINT)
	_reader_hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_reader_hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	foot.add_child(_reader_hint)
	_reader_close = UiKit.small_button("CLOSE", 230)
	_reader_close.name = "ReaderClose"
	_reader_close.pressed.connect(close_reader)
	foot.add_child(_reader_close)


func _build_chapter_intro() -> void:
	_intro_overlay = Control.new()
	_intro_overlay.name = "ChapterIntro"
	UiKit.full_rect(_intro_overlay)
	_intro_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	_intro_overlay.visible = false
	_root.add_child(_intro_overlay)
	var bg := ColorRect.new()
	bg.name = "DarkBg"
	bg.color = Color(0.008, 0.012, 0.016, 0.94)
	UiKit.full_rect(bg)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_intro_overlay.add_child(bg)
	var v := VBoxContainer.new()
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.offset_left = -460
	v.offset_right = 460
	v.offset_top = -150
	v.offset_bottom = 150
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 10)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_intro_overlay.add_child(v)
	var top_line := ColorRect.new()
	top_line.color = UiKit.C_RUST
	top_line.custom_minimum_size = Vector2(80, 2)
	top_line.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	top_line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(top_line)
	_intro_chapter = UiKit.label("CHAPTER II", 30, Color(0.86, 0.57, 0.38), UiKit.title_font(600), HORIZONTAL_ALIGNMENT_CENTER)
	v.add_child(_intro_chapter)
	_intro_title = UiKit.title("THE PLAYGROUND", 74, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_CENTER, 700)
	v.add_child(_intro_title)
	_intro_sub = UiKit.label("NOVA TOYS  //  SHOWROOM FLOOR  //  02:41", 21, UiKit.C_DIM, UiKit.body_font(500), HORIZONTAL_ALIGNMENT_CENTER)
	v.add_child(_intro_sub)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 14)
	v.add_child(gap)
	var skip := UiKit.label("TAP OR PRESS SPACE TO CONTINUE", 17, Color(0.55, 0.58, 0.56, 0.8), UiKit.body_font(500), HORIZONTAL_ALIGNMENT_CENTER)
	skip.name = "IntroSkipHint"
	v.add_child(skip)
	_intro_overlay.gui_input.connect(func(event: InputEvent) -> void:
		if (event is InputEventScreenTouch and (event as InputEventScreenTouch).pressed) or (event is InputEventMouseButton and (event as InputEventMouseButton).pressed):
			skip_intro()
	)


func _build_game_over() -> void:
	_gameover_overlay = Control.new()
	_gameover_overlay.name = "GameOverOverlay"
	UiKit.full_rect(_gameover_overlay)
	_gameover_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	_gameover_overlay.visible = false
	_root.add_child(_gameover_overlay)
	var bg := ColorRect.new()
	bg.color = Color(0.02, 0.008, 0.008, 0.93)
	UiKit.full_rect(bg)
	_gameover_overlay.add_child(bg)
	var center := CenterContainer.new()
	UiKit.full_rect(center)
	_gameover_overlay.add_child(center)
	var v := VBoxContainer.new()
	v.custom_minimum_size = Vector2(760, 0)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 14)
	center.add_child(v)
	v.add_child(UiKit.label("SIGNAL LOST  //  NOVA TOYS FACILITY 07", 20, Color(0.8, 0.38, 0.28), UiKit.body_font(600), HORIZONTAL_ALIGNMENT_CENTER))
	_gameover_title = UiKit.title("YOU ARE LOST", 78, Color(0.94, 0.87, 0.8), HORIZONTAL_ALIGNMENT_CENTER, 700)
	v.add_child(_gameover_title)
	v.add_child(UiKit.hsep(Color(0.62, 0.27, 0.2, 0.7), 1))
	_gameover_sub = UiKit.label("The dark took you. Return to the last checkpoint and try again.", 26, UiKit.C_DIM, null, HORIZONTAL_ALIGNMENT_CENTER)
	_gameover_sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(_gameover_sub)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 12)
	v.add_child(gap)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 16)
	v.add_child(row)
	_gameover_retry = UiKit.small_button("RETRY CHECKPOINT", 300)
	_gameover_retry.name = "GameOverRetry"
	_gameover_retry.pressed.connect(func() -> void:
		retry_requested.emit()
	)
	row.add_child(_gameover_retry)
	_gameover_menu = UiKit.small_button("MAIN MENU", 260)
	_gameover_menu.name = "GameOverMenu"
	_gameover_menu.pressed.connect(func() -> void:
		menu_requested.emit()
	)
	row.add_child(_gameover_menu)


# ----------------------------------------------------------------------------- public API
func set_touch_mode(touch: bool) -> void:
	_touch_mode = touch
	if _prompt_key_label != null:
		_prompt_key_label.text = "TAP" if _touch_mode else "E"
		_prompt_key.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.72, 0.34, 0.17, 0.95), Color(0, 0, 0, 0), 0, 0, 2, 12 if _touch_mode else 9, 2))


func set_area(room_id: String, chapter_num: int, is_secret: bool = false) -> void:
	var ch: Dictionary = Game.chapter_info(chapter_num)
	var prefix := "HIDDEN ROOM  //  " if is_secret else "CHAPTER %s  //  NOVA TOYS" % ch["roman"]
	_chapter_label.text = prefix
	_area_label.text = Game.area_label(room_id).to_upper()
	_objective_label.text = _objective_for(room_id, chapter_num)


func _objective_for(room_id: String, chapter_num: int) -> String:
	if room_id == "A01":
		return "REACH THE NOVA TOYS GATE"
	if room_id == "A24":
		return "ENTER THE CORE"
	if room_id.begins_with("S"):
		return "SEARCH THE HIDDEN ROOM"
	if room_id.begins_with("C") or room_id in ["ELEV", "PELEV"]:
		return "KEEP MOVING  //  %s" % Game.area_label(room_id).to_upper()
	if chapter_num >= 4:
		return "DESCEND TO THE CORE  //  %s" % Game.area_label(room_id).to_upper()
	return "SEARCH  %s  //  FIND A WAY DEEPER" % Game.area_label(room_id).to_upper()


func set_objective(text_value: String) -> void:
	_objective_label.text = text_value


func set_prompt(text_value: String) -> void:
	if text_value == _prompt_text_cache:
		return
	_prompt_text_cache = text_value
	if text_value == "":
		_prompt_panel.visible = false
		return
	_prompt_panel.visible = true
	_prompt_label.text = text_value
	if _prompt_tween != null:
		_prompt_tween.kill()
	_prompt_panel.modulate.a = 0.0
	_prompt_tween = create_tween()
	_prompt_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_prompt_tween.tween_property(_prompt_panel, "modulate:a", 1.0, 0.12)


func set_torch_state(is_on: bool, battery: float) -> void:
	_torch_on = is_on
	_battery = clampf(battery, 0.0, 100.0)
	if _torch_state != null:
		_torch_state.text = "TORCH  //  ON" if is_on else "TORCH  //  OFF"
		_torch_state.add_theme_color_override("font_color", Color(0.95, 0.86, 0.72) if is_on else Color(0.64, 0.68, 0.67))
		_battery_label.text = "%d%%" % int(round(battery))
		var col := UiKit.C_AMBER if battery > 25.0 else UiKit.C_RED
		_battery_label.add_theme_color_override("font_color", col if is_on else Color(0.6, 0.62, 0.6))
		_battery_fill.color = col if is_on else Color(0.45, 0.48, 0.47)
		_battery_fill.size.x = 190.0 * (_battery / 100.0)
	if _torch_icon != null:
		_torch_icon.queue_redraw()


func update_documents(collected_count: int, total: int = 6) -> void:
	_docs_label.text = "DOCUMENTS  %d / %d" % [collected_count, total]


func toast(text_value: String, duration: float = 2.2) -> void:
	_toast_label.text = text_value
	_toast_time = duration
	_toast_label.modulate.a = 0.0
	if _toast_tween != null:
		_toast_tween.kill()
	_toast_tween = create_tween()
	_toast_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_toast_tween.tween_property(_toast_label, "modulate:a", 1.0, 0.2)
	_toast_tween.tween_interval(duration)
	_toast_tween.tween_property(_toast_label, "modulate:a", 0.0, 0.5)


func show_reader(kind: String, kicker: String, title_text: String, body_text: String, callback: Callable = Callable()) -> void:
	reader_open = true
	_reader_callback = callback
	_reader_overlay.visible = true
	_reader_overlay.modulate.a = 0.0
	_reader_kicker.text = kicker
	_reader_title.text = title_text
	_reader_body.text = body_text
	_reader_scroll.scroll_vertical = 0
	var paper := kind == "document"
	_reader_panel.add_theme_stylebox_override("panel", _reader_paper_panel if paper else _reader_dark_panel)
	var ink := Color(0.13, 0.105, 0.085) if paper else Color(0.86, 0.86, 0.82)
	var strong := Color(0.13, 0.09, 0.07) if paper else Color(0.93, 0.89, 0.81)
	var hint_col := Color(0.35, 0.29, 0.23, 0.85) if paper else UiKit.C_FAINT
	_reader_kicker.add_theme_color_override("font_color", Color(0.55, 0.2, 0.08) if paper else UiKit.C_RUST)
	_reader_title.add_theme_color_override("font_color", strong)
	_reader_body.add_theme_color_override("font_color", ink)
	_reader_hint.add_theme_color_override("font_color", hint_col)
	_reader_hint.text = "PRESS %s OR TAP CLOSE TO PUT IT AWAY" % ("TAP" if _touch_mode else "E / ESC")
	_reader_close.text = "CLOSE"
	set_prompt("")
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_reader_overlay, "modulate:a", 1.0, 0.2)
	_reader_close.grab_focus.call_deferred()


func close_reader() -> void:
	if not reader_open:
		return
	Game.play_ui("ui_back", -6.0)
	reader_open = false
	_reader_overlay.visible = false
	var cb := _reader_callback
	_reader_callback = Callable()
	reader_closed.emit()
	if cb.is_valid():
		cb.call()


func show_chapter_intro(info: Dictionary, duration: float = 3.6, callback: Callable = Callable()) -> void:
	intro_active = true
	_intro_done_called = false
	_intro_callback = callback
	_intro_time = duration
	_intro_duration = duration
	_intro_chapter.text = "CHAPTER %s" % info["roman"]
	_intro_title.text = String(info["title"])
	_intro_sub.text = String(info["subtitle"])
	_intro_overlay.visible = true
	_intro_overlay.modulate.a = 0.0
	set_prompt("")
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_intro_overlay, "modulate:a", 1.0, 0.7)


func skip_intro() -> void:
	if intro_active:
		_intro_time = minf(_intro_time, 0.05)


func _finish_intro() -> void:
	if not intro_active:
		return
	intro_active = false
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_intro_overlay, "modulate:a", 0.0, 0.55)
	await tw.finished
	_intro_overlay.visible = false
	var cb := _intro_callback
	_intro_callback = Callable()
	intro_finished.emit()
	if cb.is_valid():
		cb.call()


func show_game_over(title_text: String = "YOU ARE LOST", sub_text: String = "The dark took you. Return to the last checkpoint and try again.") -> void:
	game_over_active = true
	_gameover_title.text = title_text
	_gameover_sub.text = sub_text
	_gameover_overlay.visible = true
	_gameover_overlay.modulate.a = 0.0
	set_prompt("")
	Game.play_sfx("game_over_sting", -2.0)
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_gameover_overlay, "modulate:a", 1.0, 0.8)
	_gameover_retry.grab_focus.call_deferred()


func hide_game_over() -> void:
	game_over_active = false
	_gameover_overlay.visible = false


func set_hud_visible(v: bool) -> void:
	_top_elements_visible(v)


func _top_elements_visible(v: bool) -> void:
	_pause_btn.visible = v
	_docs_label.visible = v
	_crosshair.visible = v


func _on_settings_changed() -> void:
	if _brightness != null:
		_brightness.color = Color(0, 0, 0, Game.brightness_overlay_alpha())
	set_touch_mode(Game.is_touch_ui())


func _draw_torch_icon() -> void:
	var on := _torch_on and _battery > 0.0
	var lens := Color(1.0, 0.82, 0.5, 0.95) if on else Color(0.35, 0.38, 0.38, 0.85)
	var body := Color(0.86, 0.82, 0.74, 0.95) if on else Color(0.45, 0.48, 0.48, 0.85)
	# lens glow and cone
	if on:
		for i in 3:
			_torch_icon.draw_circle(Vector2(8, 23), 13.0 + i * 5.0, Color(1.0, 0.76, 0.42, 0.055 - i * 0.014))
	_torch_icon.draw_circle(Vector2(9, 23), 8.0, lens)
	_torch_icon.draw_arc(Vector2(9, 23), 8.0, 0.0, TAU, 24, Color(0.16, 0.13, 0.1, 0.9), 2.0)
	_torch_icon.draw_rect(Rect2(16, 18, 26, 10), body)
	_torch_icon.draw_rect(Rect2(40, 21, 5, 4), Color(0.08, 0.08, 0.09, 0.9))
	_torch_icon.draw_rect(Rect2(25, 15, 8, 3), Color(0.78, 0.38, 0.2, 0.95) if on else Color(0.4, 0.3, 0.26, 0.8))
	_torch_icon.draw_rect(Rect2(21, 18, 2, 10), Color(0.18, 0.2, 0.21, 0.75))
	_torch_icon.draw_rect(Rect2(31, 18, 2, 10), Color(0.18, 0.2, 0.21, 0.75))


func _process(delta: float) -> void:
	_t += delta
	if intro_active:
		_intro_time -= delta
		if _intro_time <= 0.0 and not _intro_done_called:
			_intro_done_called = true
			_finish_intro()


func _unhandled_input(event: InputEvent) -> void:
	if reader_open and (event.is_action_pressed("interact") or event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel")):
		get_viewport().set_input_as_handled()
		close_reader()
	elif intro_active and (event.is_action_pressed("ui_skip") or event.is_action_pressed("pause") or event.is_action_pressed("ui_accept")):
		get_viewport().set_input_as_handled()
		skip_intro()
