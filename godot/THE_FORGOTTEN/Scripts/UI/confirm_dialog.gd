extends Control
## Modal confirmation dialog used for New Game overwrite, Exit, Main Menu and Restart.

signal confirmed
signal cancelled

var _title: Label = null
var _body: Label = null
var _confirm: Button = null
var _cancel: Button = null
var _panel: PanelContainer = null


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	UiKit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_STOP
	theme = UiKit.make_theme()
	visible = false
	_build()


func _build() -> void:
	var dim := ColorRect.new()
	dim.color = Color(0.005, 0.008, 0.012, 0.84)
	UiKit.full_rect(dim)
	add_child(dim)
	var center := CenterContainer.new()
	UiKit.full_rect(center)
	add_child(center)
	_panel = PanelContainer.new()
	_panel.custom_minimum_size = Vector2(660, 0)
	_panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.05, 0.068, 0.08, 0.99), Color(0.62, 0.38, 0.22, 0.7), 0, 1, 3, 40, 34))
	center.add_child(_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 16)
	_panel.add_child(v)
	var kicker := UiKit.label("CONFIRM ACTION", 18, UiKit.C_RUST, UiKit.body_font(600))
	v.add_child(kicker)
	_title = UiKit.title("ARE YOU SURE?", 38, UiKit.C_BONE, HORIZONTAL_ALIGNMENT_LEFT, 700)
	v.add_child(_title)
	v.add_child(UiKit.hsep(Color(0.55, 0.35, 0.22, 0.6), 1))
	_body = UiKit.label("", 25, UiKit.C_DIM)
	_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_body.custom_minimum_size = Vector2(560, 0)
	v.add_child(_body)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 8)
	v.add_child(gap)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_END
	row.add_theme_constant_override("separation", 14)
	v.add_child(row)
	_cancel = UiKit.small_button("CANCEL", 210)
	_cancel.name = "DialogCancel"
	_cancel.pressed.connect(_on_cancel)
	row.add_child(_cancel)
	_confirm = UiKit.small_button("CONFIRM", 240)
	_confirm.name = "DialogConfirm"
	_confirm.pressed.connect(_on_confirm)
	row.add_child(_confirm)


func open(title_text: String, body_text: String, confirm_text: String = "CONFIRM", danger: bool = false, cancel_text: String = "CANCEL") -> void:
	_title.text = title_text
	_body.text = body_text
	_confirm.text = confirm_text
	_cancel.text = cancel_text
	if danger:
		_confirm.add_theme_color_override("font_color", Color("ffd7c2"))
	visible = true
	modulate.a = 0.0
	_panel.scale = Vector2(0.97, 0.97)
	_panel.pivot_offset = _panel.size * 0.5
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.16)
	tw.tween_property(_panel, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_cancel.grab_focus.call_deferred()


func _on_cancel() -> void:
	if not visible:
		return
	Game.play_ui("ui_back", -8.0)
	visible = false
	cancelled.emit()


func _on_confirm() -> void:
	if not visible:
		return
	visible = false
	confirmed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_on_cancel()
