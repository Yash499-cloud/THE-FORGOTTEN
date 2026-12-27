extends CanvasLayer
## Pause menu with Resume, Settings, Restart Checkpoint and Main Menu.
## Restart and Main Menu use confirmation dialogs. The tree is paused while open.

signal opened
signal closed

var can_pause: bool = true
var world_ref: Node = null
var _root: Control = null
var _settings: Control = null
var _confirm: Control = null
var _resume_btn: Button = null
var _settings_btn: Button = null
var _restart_btn: Button = null
var _menu_btn: Button = null
var _area_label: Label = null
var _save_label: Label = null
var _pending: String = ""
var _is_open: bool = false


func _ready() -> void:
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build()
	visible = false


func setup(world: Node) -> void:
	world_ref = world


func _build() -> void:
	_root = Control.new()
	_root.name = "PauseRoot"
	_root.theme = UiKit.make_theme()
	UiKit.full_rect(_root)
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_root)
	var dim := ColorRect.new()
	dim.color = Color(0.005, 0.008, 0.012, 0.86)
	UiKit.full_rect(dim)
	_root.add_child(dim)

	# Left-side atmospheric gradient panel.
	var side := ColorRect.new()
	side.color = Color(0.035, 0.05, 0.06, 0.92)
	side.anchor_left = 0.0
	side.anchor_top = 0.0
	side.anchor_right = 0.0
	side.anchor_bottom = 1.0
	side.offset_left = 0
	side.offset_right = 610
	side.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(side)
	var accent := ColorRect.new()
	accent.color = UiKit.C_RUST
	accent.anchor_top = 0.0
	accent.anchor_bottom = 1.0
	accent.offset_left = 610
	accent.offset_right = 613
	accent.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(accent)

	var center := CenterContainer.new()
	center.anchor_left = 0.0
	center.anchor_right = 0.0
	center.anchor_top = 0.0
	center.anchor_bottom = 1.0
	center.offset_left = 60
	center.offset_right = 570
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(center)
	var col := VBoxContainer.new()
	col.custom_minimum_size = Vector2(440, 0)
	col.add_theme_constant_override("separation", 6)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.add_child(col)
	col.add_child(UiKit.label("NOVA TOYS  //  FACILITY 07", 18, Color(0.86, 0.57, 0.38), UiKit.body_font(600)))
	col.add_child(UiKit.title("PAUSED", 68, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700))
	var line := ColorRect.new()
	line.color = UiKit.C_RUST
	line.custom_minimum_size = Vector2(76, 2)
	line.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(line)
	var gap0 := Control.new()
	gap0.custom_minimum_size = Vector2(0, 8)
	col.add_child(gap0)
	_area_label = UiKit.label("", 22, Color(0.85, 0.82, 0.76), UiKit.body_font(500))
	col.add_child(_area_label)
	_save_label = UiKit.label("", 19, UiKit.C_FAINT, UiKit.body_font(500))
	col.add_child(_save_label)
	var gap1 := Control.new()
	gap1.custom_minimum_size = Vector2(0, 20)
	col.add_child(gap1)
	_resume_btn = UiKit.menu_button("RESUME", 440)
	_resume_btn.name = "BtnResume"
	_resume_btn.pressed.connect(close_pause)
	col.add_child(_resume_btn)
	_settings_btn = UiKit.menu_button("SETTINGS", 440)
	_settings_btn.name = "BtnPauseSettings"
	_settings_btn.pressed.connect(func() -> void: _settings.call("open"))
	col.add_child(_settings_btn)
	_restart_btn = UiKit.menu_button("RESTART CHECKPOINT", 440)
	_restart_btn.name = "BtnRestartCheckpoint"
	_restart_btn.pressed.connect(_on_restart)
	col.add_child(_restart_btn)
	_menu_btn = UiKit.menu_button("MAIN MENU", 440)
	_menu_btn.name = "BtnMainMenu"
	_menu_btn.pressed.connect(_on_main_menu)
	col.add_child(_menu_btn)
	var gap2 := Control.new()
	gap2.custom_minimum_size = Vector2(0, 16)
	col.add_child(gap2)
	col.add_child(UiKit.label("ESC  //  RESUME", 18, UiKit.C_FAINT))

	# Right-side note, only decorative.
	var note := VBoxContainer.new()
	note.anchor_left = 1.0
	note.anchor_right = 1.0
	note.anchor_top = 1.0
	note.anchor_bottom = 1.0
	note.offset_left = -500
	note.offset_right = -54
	note.offset_top = -150
	note.offset_bottom = -50
	note.alignment = BoxContainer.ALIGNMENT_END
	note.add_theme_constant_override("separation", 4)
	note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(note)
	var note_tag := UiKit.label("FIELD NOTE  //  07", 18, Color(0.8, 0.5, 0.34), UiKit.body_font(600), HORIZONTAL_ALIGNMENT_RIGHT)
	note.add_child(note_tag)
	var note_body := UiKit.label("\"If the lights go out, do not run.\nListen for the hum. It means the building is awake.\"", 25, Color(0.74, 0.75, 0.72), UiKit.title_font(500), HORIZONTAL_ALIGNMENT_RIGHT)
	note_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.add_child(note_body)

	_settings = preload("res://Scripts/UI/settings_panel.gd").new()
	_settings.name = "PauseSettings"
	_settings.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_settings)
	_settings.connect("closed", _on_settings_closed)
	_confirm = preload("res://Scripts/UI/confirm_dialog.gd").new()
	_confirm.name = "PauseConfirm"
	_confirm.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_confirm)
	_confirm.connect("confirmed", _on_confirmed)
	_confirm.connect("cancelled", _on_cancelled)


func open() -> void:
	if _is_open or not can_pause or Game.is_transitioning():
		return
	# A reader or game-over overlay sits above the pause layer: do not open under it.
	if world_ref != null and world_ref.has_method("is_blocked_for_pause") and world_ref.call("is_blocked_for_pause"):
		return
	_is_open = true
	visible = true
	_root.visible = true
	_root.modulate.a = 0.0
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_refresh()
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_root, "modulate:a", 1.0, 0.18)
	_resume_btn.grab_focus.call_deferred()
	Game.play_ui("ui_click", -8.0)
	opened.emit()


func close_pause() -> void:
	if not _is_open:
		return
	_is_open = false
	if _settings.visible:
		_settings.call("close_panel")
	if _confirm.visible:
		_confirm.visible = false
	_root.visible = false
	visible = false
	get_tree().paused = false
	Game.play_ui("ui_back", -8.0)
	closed.emit()


func _refresh() -> void:
	var room_id := String(Game.save_data.get("room", Game.current_room))
	var chapter_num := int(Game.save_data.get("chapter", Game.current_chapter))
	var ch: Dictionary = Game.chapter_info(chapter_num)
	_area_label.text = "CHAPTER %s — %s  //  %s" % [ch["roman"], ch["title"], Game.area_label(room_id)]
	if Game.has_save():
		_save_label.text = "CHECKPOINT SAVED  //  %s" % String(Game.save_data.get("saved_at", "just now"))
	else:
		_save_label.text = "NO CHECKPOINT SAVED YET"


func _on_restart() -> void:
	_pending = "restart"
	var room_id := String(Game.save_data.get("room", Game.current_room))
	_confirm.call("open", "RESTART CHECKPOINT?", "Return to the last saved checkpoint in %s. Progress made after that checkpoint is lost." % Game.area_label(room_id), "RESTART", true, "STAY")


func _on_main_menu() -> void:
	_pending = "menu"
	_confirm.call("open", "RETURN TO MAIN MENU?", "Your latest checkpoint is saved on this device. The current session ends and the main menu opens.", "MAIN MENU", true, "STAY")


func _on_confirmed() -> void:
	var action := _pending
	_pending = ""
	if action == "restart":
		close_pause()
		if world_ref != null and world_ref.has_method("restart_checkpoint"):
			world_ref.call("restart_checkpoint")
	elif action == "menu":
		close_pause()
		Game.goto_main_menu()


func _on_cancelled() -> void:
	_pending = ""
	if _resume_btn != null and not _confirm.visible and not _settings.visible:
		_restart_btn.grab_focus.call_deferred()


func _on_settings_closed() -> void:
	if _is_open:
		_settings_btn.grab_focus.call_deferred()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and not _settings.visible and not _confirm.visible:
		if _is_open:
			get_viewport().set_input_as_handled()
			close_pause()
		elif can_pause and visible == false:
			get_viewport().set_input_as_handled()
			open()
