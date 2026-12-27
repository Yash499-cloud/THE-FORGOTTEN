extends CanvasLayer
## THE FORGOTTEN - dynamic mobile touch controls (v1.4).
## Left half of the screen is the movement touch zone: a joystick appears at
## the exact touch position, drags in any direction, and disappears on release.
## Right half is the camera look pad with larger, circularly hit-tested buttons
## stacked on top so the touch area is always larger than the visible icon.

const DEADZONE := 0.08
const JOY_RADIUS := 90.0
const JOY_KNOB := 34.0

var _player: CharacterBody3D = null
var _active: bool = false
var _screen_size := Vector2.ZERO

# Movement zone (left half)
var _move_zone: Control
var _joystick_root: Control
var _joy_base: Control
var _joy_knob: Control
var _move_touch: int = -1
var _move_origin := Vector2.ZERO
var _move_vec := Vector2.ZERO

# Look zone (right half)
var _look_zone: Control
var _look_touch: int = -1
var _look_last := Vector2.ZERO
var _look_accum := Vector2.ZERO

# Buttons: visible icon + larger hit pad
class TouchButton:
	var name: String
	var icon: String
	var hit: Control
	var icon_ctrl: Control
	var rect: Rect2
	var pressed: bool = false
	var active: bool = false
	var touch_index: int = -1

var _buttons: Array = []
var _btn_state: Dictionary = {}

func _ready() -> void:
	layer = 10
	visible = false
	_screen_size = get_viewport().get_visible_rect().size
	get_viewport().size_changed.connect(_on_size_changed)
	_build_ui()

func bind_player(p: CharacterBody3D) -> void:
	_player = p

func set_active(v: bool) -> void:
	_active = v
	visible = v
	if not v:
		_reset_all()

func _on_size_changed() -> void:
	_screen_size = get_viewport().get_visible_rect().size
	_layout()

func _build_ui() -> void:
	# Movement zone: left half, full height, invisible.
	_move_zone = Control.new()
	_move_zone.name = "MoveZone"
	_move_zone.mouse_filter = Control.MOUSE_FILTER_STOP
	_move_zone.anchor_left = 0.0
	_move_zone.anchor_right = 0.5
	_move_zone.anchor_top = 0.0
	_move_zone.anchor_bottom = 1.0
	add_child(_move_zone)

	# Joystick visuals (hidden until touch).
	_joystick_root = Control.new()
	_joystick_root.name = "Joystick"
	_joystick_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_joystick_root.visible = false
	add_child(_joystick_root)
	_joy_base = _make_circle(90.0, Color(1, 1, 1, 0.18), Color(1, 1, 1, 0.35))
	_joy_base.name = "JoyBase"
	_joystick_root.add_child(_joy_base)
	_joy_knob = _make_circle(34.0, Color(1, 1, 1, 0.55), Color(1, 1, 1, 0.75))
	_joy_knob.name = "JoyKnob"
	_joystick_root.add_child(_joy_knob)

	# Look zone: right half.
	_look_zone = Control.new()
	_look_zone.name = "LookZone"
	_look_zone.mouse_filter = Control.MOUSE_FILTER_STOP
	_look_zone.anchor_left = 0.5
	_look_zone.anchor_right = 1.0
	_look_zone.anchor_top = 0.0
	_look_zone.anchor_bottom = 1.0
	add_child(_look_zone)

	# Buttons: name, icon, base center from right/bottom, visible diameter, hit pad radius.
	var defs := [
		{"name": "flash", "icon": "F", "cx": 90, "cy": 92, "vis": 50, "pad": 60},
		{"name": "use", "icon": "E", "cx": 228, "cy": 92, "vis": 46, "pad": 56},
		{"name": "run", "icon": "R", "cx": 90, "cy": 238, "vis": 45, "pad": 62},
		{"name": "crouch", "icon": "C", "cx": 222, "cy": 238, "vis": 40, "pad": 58},
	]
	for d in defs:
		var b := TouchButton.new()
		b.name = String(d["name"])
		b.icon = String(d["icon"])
		# hit pad (larger, invisible)
		b.hit = Control.new()
		b.hit.name = String(d["name"]) + "_Hit"
		b.hit.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.hit.custom_minimum_size = Vector2(float(d["pad"]) * 2.0, float(d["pad"]) * 2.0)
		add_child(b.hit)
		# visible icon
		b.icon_ctrl = _make_circle(float(d["vis"]), Color(0.12, 0.14, 0.18, 0.72), Color(1, 1, 1, 0.45))
		b.icon_ctrl.name = String(d["name"]) + "_Icon"
		var lbl := Label.new()
		lbl.text = String(d["icon"])
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		lbl.add_theme_font_size_override("font_size", 26)
		lbl.add_theme_color_override("font_color", Color(1, 1, 1, 0.95))
		lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
		b.icon_ctrl.add_child(lbl)
		add_child(b.icon_ctrl)
		_buttons.append(b)
		_btn_state[String(d["name"])] = false
	_layout()

func _make_circle(diameter: float, fill: Color, border: Color) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(diameter, diameter)
	c.size = Vector2(diameter, diameter)
	# draw via a TextureRect? Use a simple Panel with stylebox circle via code in _draw? Use ColorRect + shader? Simpler: use a Panel with stylebox.
	var sb := StyleBoxFlat.new()
	sb.bg_color = fill
	sb.border_color = border
	sb.border_width_left = 2
	sb.border_width_top = 2
	sb.border_width_right = 2
	sb.border_width_bottom = 2
	sb.corner_radius_top_left = int(diameter * 0.5)
	sb.corner_radius_top_right = int(diameter * 0.5)
	sb.corner_radius_bottom_left = int(diameter * 0.5)
	sb.corner_radius_bottom_right = int(diameter * 0.5)
	var p := Panel.new()
	p.add_theme_stylebox_override("panel", sb)
	p.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.add_child(p)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c

func _layout() -> void:
	var vp := get_viewport().get_visible_rect().size
	if vp == Vector2.ZERO:
		vp = _screen_size
	_screen_size = vp
	# button centers from right/bottom edges per plan
	var defs := [
		{"name": "flash", "cx": 90, "cy": 92, "vis": 50, "pad": 60},
		{"name": "use", "icon": "E", "cx": 228, "cy": 92, "vis": 46, "pad": 56},
		{"name": "run", "icon": "R", "cx": 90, "cy": 238, "vis": 45, "pad": 62},
		{"name": "crouch", "icon": "C", "cx": 222, "cy": 238, "vis": 40, "pad": 58},
	]
	for i in range(_buttons.size()):
		var b: TouchButton = _buttons[i]
		var d: Dictionary = defs[i]
		var cx := vp.x - float(d["cx"])
		var cy := vp.y - float(d["cy"])
		var vis := float(d["vis"])
		var pad := float(d["pad"])
		b.icon_ctrl.position = Vector2(cx - vis * 0.5, cy - vis * 0.5)
		b.icon_ctrl.size = Vector2(vis, vis)
		b.hit.position = Vector2(cx - pad, cy - pad)
		b.hit.size = Vector2(pad * 2.0, pad * 2.0)
		b.rect = Rect2(Vector2(cx - pad, cy - pad), Vector2(pad * 2.0, pad * 2.0))

func _reset_all() -> void:
	_move_touch = -1
	_move_vec = Vector2.ZERO
	_joystick_root.visible = false
	_look_touch = -1
	_look_last = Vector2.ZERO
	_look_accum = Vector2.ZERO
	for b in _buttons:
		var tb: TouchButton = b
		tb.pressed = false
		tb.active = false
		tb.touch_index = -1
		_btn_state[tb.name] = false
	if _player != null:
		_player.touch_move = Vector2.ZERO
		_player.touch_sprint = false

func _input(event: InputEvent) -> void:
	if not _active:
		return
	if event is InputEventScreenTouch:
		var et := event as InputEventScreenTouch
		if et.pressed:
			_on_touch_down(et.index, et.position)
		else:
			_on_touch_up(et.index)
	elif event is InputEventScreenDrag:
		var ed := event as InputEventScreenDrag
		_on_touch_drag(ed.index, ed.position, ed.relative)

func _on_touch_down(idx: int, pos: Vector2) -> void:
	var vp := get_viewport().get_visible_rect().size
	# Buttons take priority (circular hit test).
	for b in _buttons:
		var tb: TouchButton = b
		var center := tb.hit.position + tb.hit.size * 0.5
		if pos.distance_to(center) <= tb.hit.size.x * 0.5:
			tb.pressed = true
			tb.active = true
			tb.touch_index = idx
			_btn_state[tb.name] = true
			_apply_button(tb.name, true)
			return
	# Movement zone (left half).
	if pos.x < vp.x * 0.5 and _move_touch == -1:
		_move_touch = idx
		_move_origin = pos
		_joystick_root.visible = true
		_joystick_root.position = pos - Vector2(JOY_RADIUS, JOY_RADIUS)
		_joy_base.position = Vector2(JOY_RADIUS - 90, JOY_RADIUS - 90)
		_joy_knob.position = Vector2(JOY_RADIUS - JOY_KNOB, JOY_RADIUS - JOY_KNOB)
		_move_vec = Vector2.ZERO
		return
	# Look zone (right half).
	if pos.x >= vp.x * 0.5 and _look_touch == -1:
		_look_touch = idx
		_look_last = pos
		_look_accum = Vector2.ZERO
		return

func _on_touch_up(idx: int) -> void:
	if idx == _move_touch:
		_move_touch = -1
		_move_vec = Vector2.ZERO
		_joystick_root.visible = false
		if _player != null:
			_player.touch_move = Vector2.ZERO
		return
	if idx == _look_touch:
		_look_touch = -1
		_look_last = Vector2.ZERO
		_look_accum = Vector2.ZERO
		return
	for b in _buttons:
		var tb: TouchButton = b
		if tb.touch_index == idx:
			tb.pressed = false
			tb.active = false
			tb.touch_index = -1
			_btn_state[tb.name] = false
			_apply_button(tb.name, false)

func _on_touch_drag(idx: int, pos: Vector2, rel: Vector2) -> void:
	if idx == _move_touch:
		var delta := pos - _move_origin
		var len := delta.length()
		var clamped := delta
		if len > JOY_RADIUS:
			clamped = delta.normalized() * JOY_RADIUS
		_joy_knob.position = Vector2(JOY_RADIUS - JOY_KNOB, JOY_RADIUS - JOY_KNOB) + clamped
		var v := clamped / JOY_RADIUS
		if v.length() < DEADZONE:
			v = Vector2.ZERO
		else:
			var l := v.length()
			v = v.normalized() * clampf((l - DEADZONE) / (1.0 - DEADZONE), 0.0, 1.0)
		_move_vec = v
		if _player != null:
			_player.touch_move = _move_vec
		return
	if idx == _look_touch:
		if _player != null:
			_player.add_look(rel)
		_look_last = pos
		return

func _process(_delta: float) -> void:
	if not _active:
		return
	pass

func _apply_button(name: String, pressed: bool) -> void:
	match name:
		"flash":
			if pressed and _player != null:
				_player.toggle_flashlight()
		"use":
			if pressed and _player != null:
				_player.interact_requested.emit()
		"run":
			_btn_state["run"] = pressed
			if _player != null:
				_player.touch_sprint = pressed
		"crouch":
			_btn_state["crouch"] = pressed
			if _player != null:
				if pressed and not _player.crouched:
					_player.toggle_crouch()
				elif (not pressed) and _player.crouched:
					_player.toggle_crouch()

# Public helpers for QA / external callers.
func qa_button_centers() -> Dictionary:
	var out := {}
	for b in _buttons:
		var tb: TouchButton = b
		out[tb.name] = tb.hit.position + tb.hit.size * 0.5
	return out

func qa_hit_radius(name: String) -> float:
	for b in _buttons:
		var tb: TouchButton = b
		if tb.name == name:
			return tb.hit.size.x * 0.5
	return 0.0

func qa_move_vector() -> Vector2:
	return _move_vec

func qa_joystick_visible() -> bool:
	return _joystick_root.visible
