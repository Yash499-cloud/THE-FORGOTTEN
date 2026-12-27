extends CanvasLayer
## On-device flow diagnostic panel (temporary diagnostic tool).
## 2D only, always on top (layer 110) and owned by the Game autoload, so it stays
## visible on Android even when the 3D view does not draw. Toggle it from the
## main menu DIAG panel, the --diag argument or the "diag_panel" setting
## (0 = auto/on in debug builds, 1 = on, 2 = off).

var _panel: PanelContainer = null
var _label: Label = null
var _tick: float = 0.0


func _ready() -> void:
	layer = 110
	process_mode = Node.PROCESS_MODE_ALWAYS
	_panel = PanelContainer.new()
	_panel.name = "DiagPanel"
	_panel.position = Vector2(6, 6)
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel.add_theme_stylebox_override("panel", UiKit.flat_box(Color(0.0, 0.0, 0.0, 0.78), Color(1.0, 0.36, 0.22, 0.95), 0, 1, 2, 10, 7))
	add_child(_panel)
	_label = Label.new()
	_label.name = "DiagText"
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label.add_theme_font_override("font", UiKit.body_font(500))
	_label.add_theme_font_size_override("font_size", 17)
	_label.add_theme_color_override("font_color", Color(0.96, 0.93, 0.84))
	_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	_label.add_theme_constant_override("shadow_offset_y", 1)
	_panel.add_child(_label)
	refresh()


func _process(delta: float) -> void:
	_tick -= delta
	if _tick <= 0.0:
		_tick = 0.1
		refresh()


func refresh() -> void:
	if _label != null:
		_label.text = Game.diag_text()
