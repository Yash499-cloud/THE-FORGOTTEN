class_name UiKit
extends RefCounted
## Shared visual language for THE FORGOTTEN UI: dark industrial palette, Cinzel
## display type, condensed body type, sharp panels and restrained rust accents.

const C_INK := Color("070a0c")
const C_PANEL := Color("0d1418")
const C_PANEL_SOFT := Color("121b20")
const C_BONE := Color("ece4d3")
const C_DIM := Color("9ba6a0")
const C_FAINT := Color("5f6c69")
const C_RUST := Color("c05a2d")
const C_RUST_DARK := Color("7c351c")
const C_AMBER := Color("e6aa55")
const C_RED := Color("b3372c")
const C_CYAN := Color("73b9b0")

static var _fonts: Dictionary = {}
static var _theme: Theme = null


static func title_font(weight: int = 700) -> Font:
	var key := "cinzel_%d" % weight
	if not _fonts.has(key):
		var fv := FontVariation.new()
		fv.base_font = load("res://Assets/UI/Fonts/Cinzel.ttf")
		fv.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
		_fonts[key] = fv
	return _fonts[key]


static func body_font(weight: int = 500) -> Font:
	var key := "barlow_%d" % weight
	if not _fonts.has(key):
		var f: Font = load("res://Assets/UI/Fonts/BarlowCondensed-Regular.ttf")
		if weight >= 600:
			f = load("res://Assets/UI/Fonts/BarlowCondensed-SemiBold.ttf")
		elif weight >= 500:
			f = load("res://Assets/UI/Fonts/BarlowCondensed-Medium.ttf")
		_fonts[key] = f
	return _fonts[key]


static func label(text_value: String, size: int = 24, color: Color = C_BONE, font: Font = null, align: int = HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.text = text_value
	l.horizontal_alignment = align
	l.add_theme_font_override("font", font if font != null else body_font(500))
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


static func title(text_value: String, size: int = 64, color: Color = C_BONE, align: int = HORIZONTAL_ALIGNMENT_LEFT, weight: int = 700) -> Label:
	var l := label(text_value, size, color, title_font(weight), align)
	return l


static func spaced(text_value: String, size: int = 22, color: Color = C_DIM, align: int = HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := label(text_value, size, color, body_font(500), align)
	return l


static func flat_box(bg: Color, border: Color = Color(0, 0, 0, 0), left: int = 0, all_border: int = 0, radius: int = 0, margin_h: int = 22, margin_v: int = 12) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.border_width_left = left
	s.border_width_right = all_border
	s.border_width_top = all_border
	s.border_width_bottom = all_border
	s.corner_radius_top_left = radius
	s.corner_radius_top_right = radius
	s.corner_radius_bottom_left = radius
	s.corner_radius_bottom_right = radius
	s.content_margin_left = margin_h
	s.content_margin_right = margin_h
	s.content_margin_top = margin_v
	s.content_margin_bottom = margin_v
	s.anti_aliasing = true
	return s


static func make_theme() -> Theme:
	if _theme != null:
		return _theme
	var t := Theme.new()
	t.default_font = body_font(500)
	t.default_font_size = 24
	# Label
	t.set_color("font_color", "Label", C_BONE)
	# Buttons
	t.set_font("font", "Button", body_font(600))
	t.set_font_size("font_size", "Button", 28)
	t.set_color("font_color", "Button", C_BONE)
	t.set_color("font_hover_color", "Button", Color("fff8ea"))
	t.set_color("font_focus_color", "Button", Color("fff8ea"))
	t.set_color("font_pressed_color", "Button", Color("ffe0bf"))
	t.set_color("font_disabled_color", "Button", Color(0.48, 0.52, 0.51, 0.55))
	t.set_stylebox("normal", "Button", flat_box(Color(0.05, 0.075, 0.09, 0.78), C_RUST_DARK, 3, 0, 1, 22, 13))
	t.set_stylebox("hover", "Button", flat_box(Color(0.48, 0.21, 0.105, 0.95), C_RUST, 5, 0, 1, 22, 13))
	t.set_stylebox("pressed", "Button", flat_box(Color(0.35, 0.14, 0.07, 0.98), C_AMBER, 5, 0, 1, 22, 13))
	t.set_stylebox("focus", "Button", flat_box(Color(0.48, 0.21, 0.105, 0.95), C_AMBER, 5, 1, 1, 22, 13))
	t.set_stylebox("disabled", "Button", flat_box(Color(0.04, 0.055, 0.065, 0.55), Color(0.2, 0.23, 0.24, 0.5), 3, 0, 1, 22, 13))
	# Panels
	t.set_stylebox("panel", "PanelContainer", flat_box(Color(0.045, 0.065, 0.08, 0.94), Color(0.36, 0.31, 0.26, 0.45), 0, 1, 2, 34, 28))
	# OptionButton
	t.set_font("font", "OptionButton", body_font(500))
	t.set_font_size("font_size", "OptionButton", 24)
	t.set_color("font_color", "OptionButton", C_BONE)
	t.set_stylebox("normal", "OptionButton", flat_box(Color(0.07, 0.1, 0.115, 0.95), Color(0.32, 0.3, 0.27, 0.6), 0, 1, 1, 16, 8))
	t.set_stylebox("hover", "OptionButton", flat_box(Color(0.12, 0.16, 0.18, 0.98), C_RUST, 0, 1, 1, 16, 8))
	t.set_stylebox("pressed", "OptionButton", flat_box(Color(0.12, 0.16, 0.18, 0.98), C_AMBER, 0, 1, 1, 16, 8))
	t.set_stylebox("focus", "OptionButton", flat_box(Color(0.12, 0.16, 0.18, 0.98), C_AMBER, 0, 1, 1, 16, 8))
	# Popup menu (OptionButton list)
	t.set_stylebox("panel", "PopupMenu", flat_box(Color(0.045, 0.065, 0.08, 0.98), Color(0.36, 0.31, 0.26, 0.6), 0, 1, 2, 12, 10))
	t.set_font("font", "PopupMenu", body_font(500))
	t.set_font_size("font_size", "PopupMenu", 24)
	t.set_color("font_color", "PopupMenu", C_BONE)
	t.set_color("font_hover_color", "PopupMenu", Color("fff4e3"))
	t.set_stylebox("hover", "PopupMenu", flat_box(Color(0.45, 0.2, 0.1, 0.95), C_RUST, 0, 0, 0, 10, 6))
	# HSlider
	t.set_stylebox("slider", "HSlider", flat_box(Color(0.18, 0.21, 0.22, 0.95), Color(0, 0, 0, 0), 0, 0, 2, 0, 3))
	t.set_stylebox("grabber_area", "HSlider", flat_box(C_RUST, Color(0, 0, 0, 0), 0, 0, 2, 0, 3))
	t.set_stylebox("grabber_area_highlight", "HSlider", flat_box(C_AMBER, Color(0, 0, 0, 0), 0, 0, 2, 0, 3))
	# CheckButton
	t.set_font("font", "CheckButton", body_font(500))
	t.set_font_size("font_size", "CheckButton", 24)
	t.set_color("font_color", "CheckButton", C_BONE)
	t.set_color("font_pressed_color", "CheckButton", C_AMBER)
	t.set_color("font_hover_color", "CheckButton", Color("fff4e3"))
	_theme = t
	return _theme


static func menu_button(text_value: String, min_width: int = 420) -> Button:
	var b := Button.new()
	b.text = text_value
	b.custom_minimum_size = Vector2(min_width, 58)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.focus_mode = Control.FOCUS_ALL
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.add_theme_font_override("font", body_font(600))
	b.add_theme_font_size_override("font_size", 28)
	wire_button_sfx(b)
	return b


static func small_button(text_value: String, min_width: int = 220) -> Button:
	var b := menu_button(text_value, min_width)
	b.custom_minimum_size = Vector2(min_width, 48)
	b.alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_theme_font_size_override("font_size", 24)
	return b


static func wire_button_sfx(b: BaseButton) -> void:
	b.mouse_entered.connect(func() -> void:
		if not b.disabled:
			Game.play_ui("ui_hover", -14.0)
	)
	b.focus_entered.connect(func() -> void:
		if not b.disabled:
			Game.play_ui("ui_hover", -16.0)
	)
	b.pressed.connect(func() -> void:
		Game.play_ui("ui_click", -5.0)
	)


static func full_rect(c: Control) -> void:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


static func hsep(color: Color = Color(0.45, 0.4, 0.34, 0.35), height: int = 1) -> ColorRect:
	var r := ColorRect.new()
	r.color = color
	r.custom_minimum_size = Vector2(0, height)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


static func vsep(color: Color = Color(0.45, 0.4, 0.34, 0.35), width: int = 1) -> ColorRect:
	var r := ColorRect.new()
	r.color = color
	r.custom_minimum_size = Vector2(width, 0)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


static func panel(margin_h: int = 34, margin_v: int = 28) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", flat_box(Color(0.04, 0.06, 0.075, 0.95), Color(0.42, 0.36, 0.3, 0.5), 0, 1, 2, margin_h, margin_v))
	return p


static func margin_wrap(child: Control, left: int, top: int, right: int, bottom: int) -> MarginContainer:
	var m := MarginContainer.new()
	m.add_theme_constant_override("margin_left", left)
	m.add_theme_constant_override("margin_top", top)
	m.add_theme_constant_override("margin_right", right)
	m.add_theme_constant_override("margin_bottom", bottom)
	m.add_child(child)
	return m
