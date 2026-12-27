extends Control
## On-device flow diagnostics menu (opened from the main menu DIAG button).
## Runs Test A (direct A01), Test B (opening cinematic only), Test C (full flow),
## toggles the flow panel and shows the persistent log written to user://flow_log.txt.

signal closed

var _main_box: VBoxContainer = null
var _log_box: VBoxContainer = null
var _status: Label = null
var _log_label: Label = null
var _log_scroll: ScrollContainer = null
var _panel_toggle: Button = null
var _tick: float = 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	theme = UiKit.make_theme()
	UiKit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.color = Color(0.008, 0.012, 0.016, 0.95)
	UiKit.full_rect(dim)
	add_child(dim)
	var center := CenterContainer.new()
	UiKit.full_rect(center)
	add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(1000, 0)
	panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.045, 0.063, 0.075, 0.985), Color(0.5, 0.38, 0.28, 0.55), 0, 1, 3, 36, 26))
	center.add_child(panel)
	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 8)
	panel.add_child(root)

	# --- main page
	_main_box = VBoxContainer.new()
	_main_box.add_theme_constant_override("separation", 8)
	root.add_child(_main_box)
	_main_box.add_child(UiKit.label("THE FORGOTTEN  //  FLOW DIAGNOSTICS", 18, UiKit.C_RUST, UiKit.body_font(600)))
	_main_box.add_child(UiKit.title("FLOW TESTS", 42, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700))
	_main_box.add_child(UiKit.hsep(Color(0.55, 0.38, 0.26, 0.55), 1))
	var sub := UiKit.label("Run these tests on the device. The flow panel (top-left) and user://flow_log.txt record every stage. A failed or stalled flow shows a red 2D card with the exact stage.", 19, UiKit.C_DIM)
	sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sub.custom_minimum_size = Vector2(920, 0)
	_main_box.add_child(sub)
	_status = UiKit.label("", 18, Color(0.9, 0.86, 0.76))
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size = Vector2(920, 0)
	_main_box.add_child(_status)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 14)
	_main_box.add_child(cols)
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 6)
	left.custom_minimum_size = Vector2(470, 0)
	cols.add_child(left)
	var right := VBoxContainer.new()
	right.add_theme_constant_override("separation", 6)
	right.custom_minimum_size = Vector2(470, 0)
	cols.add_child(right)

	var b_a := UiKit.menu_button("TEST A  //  DIRECT A01 START", 470)
	b_a.name = "BtnTestA"
	b_a.pressed.connect(_run_test.bind("a01"))
	left.add_child(b_a)
	var b_b := UiKit.menu_button("TEST B  //  OPENING CINEMATIC ONLY", 470)
	b_b.name = "BtnTestB"
	b_b.pressed.connect(_run_test.bind("opening_only"))
	left.add_child(b_b)
	var b_c := UiKit.menu_button("TEST C  //  FULL NEW GAME FLOW", 470)
	b_c.name = "BtnTestC"
	b_c.pressed.connect(_run_test.bind("full_flow"))
	left.add_child(b_c)
	_panel_toggle = UiKit.menu_button("FLOW PANEL  //  ON", 470)
	_panel_toggle.name = "BtnPanelToggle"
	_panel_toggle.pressed.connect(_toggle_panel)
	right.add_child(_panel_toggle)
	var b_log := UiKit.menu_button("VIEW FLOW LOG", 470)
	b_log.name = "BtnViewLog"
	b_log.pressed.connect(_open_log)
	right.add_child(b_log)
	var b_clear := UiKit.menu_button("CLEAR FLOW LOG", 470)
	b_clear.name = "BtnClearLog"
	b_clear.pressed.connect(_clear_log)
	right.add_child(b_clear)
	var b_back := UiKit.menu_button("BACK TO MAIN MENU", 470)
	b_back.name = "BtnDiagBack"
	b_back.pressed.connect(_close)
	right.add_child(b_back)
	var note := UiKit.label("Test A  =  original A01, no menu / save / cinematic.\nTest B  =  original opening cinematic only.\nTest C  =  Main Menu > New Game > cinematic > A01 > player.", 17, UiKit.C_FAINT)
	right.add_child(note)

	# --- log page
	_log_box = VBoxContainer.new()
	_log_box.add_theme_constant_override("separation", 8)
	_log_box.visible = false
	root.add_child(_log_box)
	_log_box.add_child(UiKit.label("THE FORGOTTEN  //  FLOW LOG", 18, UiKit.C_RUST, UiKit.body_font(600)))
	_log_box.add_child(UiKit.title("FLOW LOG", 38, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700))
	var path_label := UiKit.label(ProjectSettings.globalize_path("user://flow_log.txt"), 16, UiKit.C_FAINT)
	_log_box.add_child(path_label)
	_log_scroll = ScrollContainer.new()
	_log_scroll.custom_minimum_size = Vector2(920, 440)
	_log_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	_log_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	_log_box.add_child(_log_scroll)
	_log_label = UiKit.label("", 15, Color(0.9, 0.89, 0.82))
	_log_label.autowrap_mode = TextServer.AUTOWRAP_OFF
	_log_scroll.add_child(_log_label)
	var log_row := HBoxContainer.new()
	log_row.add_theme_constant_override("separation", 12)
	_log_box.add_child(log_row)
	var log_refresh := UiKit.small_button("REFRESH", 240)
	log_refresh.pressed.connect(_refresh_log)
	log_row.add_child(log_refresh)
	var log_back := UiKit.small_button("BACK", 240)
	log_back.pressed.connect(_close_log)
	log_row.add_child(log_back)
	_refresh_status()


func _process(delta: float) -> void:
	_tick -= delta
	if _tick <= 0.0:
		_tick = 0.25
		_refresh_status()


func _refresh_status() -> void:
	if _status == null:
		return
	_status.text = "state=%s   scene=%s   last ok=%s   error=%s" % [Game.flow_state_name(), Game.scene_name(), Game.flow_last_ok, Game.flow_last_error if Game.flow_last_error != "" else "-"]
	if _panel_toggle != null:
		_panel_toggle.text = "FLOW PANEL  //  %s" % ("ON" if Game.diag_panel_enabled() else "OFF")


func _run_test(which: String) -> void:
	Game.flow_log("DIAG_MENU_TEST", "button=" + which)
	closed.emit()
	queue_free()
	match which:
		"a01":
			Game.test_direct_a01()
		"opening_only":
			Game.test_opening_only()
		_:
			Game.start_new_game()


func _toggle_panel() -> void:
	Game.set_diag_panel(not Game.diag_panel_enabled())
	_refresh_status()


func _open_log() -> void:
	_main_box.visible = false
	_log_box.visible = true
	_refresh_log()


func _close_log() -> void:
	_log_box.visible = false
	_main_box.visible = true


func _refresh_log() -> void:
	if _log_label == null:
		return
	_log_label.text = Game.read_flow_log(140)
	await get_tree().process_frame
	if _log_scroll != null:
		var bar := _log_scroll.get_v_scroll_bar()
		if bar != null:
			_log_scroll.scroll_vertical = int(bar.max_value)


func _clear_log() -> void:
	Game.clear_flow_log()
	_refresh_log()


func _close() -> void:
	closed.emit()
	queue_free()
