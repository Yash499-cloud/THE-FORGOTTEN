extends Control
## Functional settings screen used by both the main menu and the pause menu.
## Every control applies immediately through Game.set_setting() and is saved to disk.

signal closed

var _rows: Array = []
var _back: Button = null


func _ready() -> void:
	UiKit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = UiKit.make_theme()
	visible = false
	_build()


func _build() -> void:
	var dim := ColorRect.new()
	dim.color = Color(0.01, 0.015, 0.02, 0.82)
	UiKit.full_rect(dim)
	add_child(dim)

	var center := CenterContainer.new()
	UiKit.full_rect(center)
	add_child(center)

	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(1140, 630)
	panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.045, 0.063, 0.075, 0.985), Color(0.5, 0.38, 0.28, 0.55), 0, 1, 3, 40, 30))
	center.add_child(panel)
	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 14)
	panel.add_child(root)

	# Header
	var head := HBoxContainer.new()
	root.add_child(head)
	var titles := VBoxContainer.new()
	titles.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	titles.add_theme_constant_override("separation", 0)
	head.add_child(titles)
	titles.add_child(UiKit.label("SYSTEM CONFIGURATION", 18, UiKit.C_RUST, UiKit.body_font(600)))
	titles.add_child(UiKit.title("SETTINGS", 44, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700))
	var hint := UiKit.label("Changes apply at once and are saved on this device.", 20, UiKit.C_FAINT, null, HORIZONTAL_ALIGNMENT_RIGHT)
	hint.size_flags_vertical = Control.SIZE_SHRINK_END
	head.add_child(hint)
	root.add_child(UiKit.hsep(Color(0.6, 0.34, 0.2, 0.6), 1))

	# Two columns
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 44)
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	root.add_child(cols)

	var left := VBoxContainer.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left.add_theme_constant_override("separation", 8)
	cols.add_child(left)
	left.add_child(_group("AUDIO"))
	left.add_child(_slider_row("MASTER VOLUME", "master", 0.0, 1.0, 0.01, "percent"))
	left.add_child(_slider_row("MUSIC VOLUME", "music", 0.0, 1.0, 0.01, "percent"))
	left.add_child(_slider_row("SOUND EFFECTS", "sfx", 0.0, 1.0, 0.01, "percent"))
	left.add_child(UiKit.hsep(Color(0.4, 0.36, 0.3, 0.3), 1))
	left.add_child(_group("READABILITY"))
	left.add_child(_slider_row("BRIGHTNESS", "brightness", 0.3, 1.0, 0.01, "percent"))
	left.add_child(_option_row("GRAPHICS QUALITY", "quality", ["LOW  //  BATTERY SAVER", "MEDIUM  //  BALANCED", "HIGH  //  FULL DETAIL"]))
	var note := UiKit.label("LOW lowers 3D resolution and turns off the flashlight shadow.\nHIGH restores native 3D resolution and full shadows.", 18, UiKit.C_FAINT)
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	left.add_child(note)

	var divider := UiKit.vsep(Color(0.4, 0.36, 0.3, 0.3), 1)
	cols.add_child(divider)

	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 8)
	cols.add_child(right)
	right.add_child(_group("CONTROLS"))
	right.add_child(_slider_row("CAMERA SENSITIVITY", "sensitivity", 0.3, 2.5, 0.05, "x"))
	right.add_child(_option_row("CAMERA MOTION", "motion", ["FULL  //  HEAD BOB + SWAY", "REDUCED  //  GENTLE", "OFF  //  STEADY VIEW"]))
	right.add_child(_option_row("TOUCH CONTROLS", "touch_ui", ["AUTO  //  DETECT DEVICE", "ON  //  ALWAYS SHOW", "OFF  //  HIDE (KEYBOARD)"]))
	var note2 := UiKit.label("Camera sensitivity also applies to touch look.\nHead bob, running sway and landing motion follow the camera motion setting.", 18, UiKit.C_FAINT)
	note2.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	right.add_child(note2)

	root.add_child(UiKit.hsep(Color(0.4, 0.36, 0.3, 0.3), 1))
	var foot := HBoxContainer.new()
	root.add_child(foot)
	var state := UiKit.label("ESC  //  BACK", 20, UiKit.C_FAINT)
	state.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_child(state)
	_back = UiKit.small_button("BACK", 260)
	_back.name = "SettingsBack"
	_back.pressed.connect(close_panel)
	foot.add_child(_back)


func _group(text_value: String) -> Label:
	var l := UiKit.label(text_value, 20, UiKit.C_AMBER, UiKit.body_font(600))
	return l


func _slider_row(title_text: String, key: String, minv: float, maxv: float, step: float, fmt: String) -> Control:
	var row := HBoxContainer.new()
	row.custom_minimum_size = Vector2(0, 62)
	row.add_theme_constant_override("separation", 16)
	var lab := UiKit.label(title_text, 22, UiKit.C_BONE, UiKit.body_font(500))
	lab.custom_minimum_size = Vector2(190, 0)
	lab.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(lab)
	var slider := HSlider.new()
	slider.name = "Slider_" + key
	slider.min_value = minv
	slider.max_value = maxv
	slider.step = step
	slider.value = float(Game.settings.get(key, minv))
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	slider.custom_minimum_size = Vector2(160, 34)
	slider.focus_mode = Control.FOCUS_ALL
	row.add_child(slider)
	var val := UiKit.label("", 22, UiKit.C_AMBER, UiKit.body_font(600), HORIZONTAL_ALIGNMENT_RIGHT)
	val.custom_minimum_size = Vector2(68, 0)
	val.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(val)
	var apply_value := func(v: float) -> void:
		val.text = ("%d%%" % int(round(v * 100.0))) if fmt == "percent" else ("%.2fx" % v)
	apply_value.call(slider.value)
	slider.value_changed.connect(func(v: float) -> void:
		apply_value.call(v)
		Game.set_setting(key, v)
	)
	_rows.append({"key": key, "control": slider})
	return row


func _option_row(title_text: String, key: String, items: Array) -> Control:
	var row := HBoxContainer.new()
	row.custom_minimum_size = Vector2(0, 62)
	row.add_theme_constant_override("separation", 16)
	var lab := UiKit.label(title_text, 22, UiKit.C_BONE, UiKit.body_font(500))
	lab.custom_minimum_size = Vector2(190, 0)
	lab.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(lab)
	var opt := OptionButton.new()
	opt.name = "Option_" + key
	opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	opt.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	opt.custom_minimum_size = Vector2(200, 44)
	for i in items.size():
		opt.add_item(String(items[i]), i)
	opt.selected = clampi(int(Game.settings.get(key, 0)), 0, items.size() - 1)
	opt.item_selected.connect(func(index: int) -> void:
		Game.set_setting(key, index)
	)
	row.add_child(opt)
	_rows.append({"key": key, "control": opt})
	return row


func open() -> void:
	visible = true
	_refresh()
	modulate.a = 0.0
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(self, "modulate:a", 1.0, 0.2)
	if _back != null:
		_back.grab_focus.call_deferred()


func _refresh() -> void:
	for r in _rows:
		var ctrl: Control = r["control"]
		if ctrl is HSlider:
			(ctrl as HSlider).set_value_no_signal(float(Game.settings.get(r["key"], 0.0)))
		elif ctrl is OptionButton:
			(ctrl as OptionButton).select(clampi(int(Game.settings.get(r["key"], 0)), 0, (ctrl as OptionButton).item_count - 1))


func close_panel() -> void:
	if not visible:
		return
	Game.play_ui("ui_back", -6.0)
	visible = false
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close_panel()
