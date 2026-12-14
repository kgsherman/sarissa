extends CanvasLayer
## The viewer's panels, built in code: variant and specifications on the left, controls on the right,
## camera views along the bottom. It only reports what the user did; scripts/main.gd acts on it.

signal ship_selected(key: String)
signal variant_selected(key: String)
signal deploy_dragged(value: float)
signal deploy_pressed
signal control_changed(node_name: String, degrees: float)
signal option_toggled(key: String, on: bool)
signal view_selected(index: int)

const TEXT := Color("e9edf2")
const DIM := Color("98a2b0")
const ACCENT := Color("ff9a3d")
const ON_ACCENT := Color("17110a")
const PANEL := Color(0.047, 0.059, 0.078, 0.78)
const LINE := Color(1.0, 1.0, 1.0, 0.10)

const PART_WIDTH := 340.0

const OPTIONS := [["plume", "Engine burning", true], ["earth", "Earth", true], ["ao", "Contact shading", true], ["spin", "Slow orbit", false]]

var _root: Control
var _bold: Font
var _left: Control
var _right: Control
var _help: Label
var _views_panel: PanelContainer
var _views_scroll: ScrollContainer
var _views_row: HBoxContainer
var _view_buttons: Array[Button] = []
var _title: Label
var _tagline: Label
var _ship_frame: Control
var _ship_seg: HBoxContainer
var _variant_frame: Control
var _variant_seg: HBoxContainer
var _variant_buttons := {}
var _radiators: Control
var _controls_box: VBoxContainer
var _control_sliders := {}        # node name -> [HSlider, Label]
var _loading_title: Label
var _specs_diff: GridContainer
var _specs_common: GridContainer
var _deploy: HSlider
var _deploy_val: Label
var _deploy_state: Label
var _deploy_button: Button
var _checks := {}
var _part: PanelContainer
var _part_title: Label
var _part_text: Label
var _toggle: Button
var _loading: Control
var _loading_shade: ColorRect
var _loading_msg: Label
var _loading_bar: ProgressBar
var _loading_tween: Tween
var _bare := false


func _ready() -> void:
	layer = 10
	_bold = FontVariation.new()
	(_bold as FontVariation).base_font = ThemeDB.fallback_font
	(_bold as FontVariation).variation_embolden = 0.55

	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.theme = _make_theme()
	add_child(_root)

	_build_left()
	_build_right()
	_build_views()
	_build_misc()
	_build_loading()
	get_viewport().size_changed.connect(_layout)
	_layout.call_deferred()


# ---- theme -------------------------------------------------------------------------------------------

func _box(bg: Color, border: Color, radius: int, pad_x: float, pad_y: float) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(1 if border.a > 0.0 else 0)
	s.set_corner_radius_all(radius)
	s.content_margin_left = pad_x
	s.content_margin_right = pad_x
	s.content_margin_top = pad_y
	s.content_margin_bottom = pad_y
	s.anti_aliasing = true
	return s


func _svg(svg: String) -> Texture2D:
	var img := Image.new()
	if img.load_svg_from_string(svg, 1.0) != OK:
		return null
	return ImageTexture.create_from_image(img)


func _make_theme() -> Theme:
	var t := Theme.new()
	t.default_font_size = 13
	t.set_color("font_color", "Label", TEXT)

	t.set_stylebox("panel", "PanelContainer", _box(PANEL, LINE, 10, 16.0, 12.0))

	for kind: String in ["Button", "SegButton", "ViewButton", "TopButton"]:
		if kind != "Button":
			t.set_type_variation(kind, "Button")
		t.set_stylebox("focus", kind, StyleBoxEmpty.new())
		for c: String in ["font_color", "font_hover_color", "font_focus_color"]:
			t.set_color(c, kind, TEXT)
		for c: String in ["font_pressed_color", "font_hover_pressed_color"]:
			t.set_color(c, kind, TEXT)
	t.set_stylebox("normal", "Button", _box(Color(1, 1, 1, 0.06), LINE, 7, 12.0, 5.0))
	t.set_stylebox("hover", "Button", _box(Color(1, 1, 1, 0.13), LINE, 7, 12.0, 5.0))
	t.set_stylebox("pressed", "Button", _box(Color(1, 1, 1, 0.18), LINE, 7, 12.0, 5.0))
	# segmented control: the chosen half is filled with the accent colour
	t.set_stylebox("normal", "SegButton", _box(Color(1, 1, 1, 0.0), Color(0, 0, 0, 0), 6, 12.0, 5.0))
	t.set_stylebox("hover", "SegButton", _box(Color(1, 1, 1, 0.10), Color(0, 0, 0, 0), 6, 12.0, 5.0))
	t.set_stylebox("pressed", "SegButton", _box(ACCENT, Color(0, 0, 0, 0), 6, 12.0, 5.0))
	t.set_stylebox("hover_pressed", "SegButton", _box(ACCENT, Color(0, 0, 0, 0), 6, 12.0, 5.0))
	t.set_color("font_pressed_color", "SegButton", ON_ACCENT)
	t.set_color("font_hover_pressed_color", "SegButton", ON_ACCENT)
	# camera views: quiet until hovered; the current one stays lit
	t.set_stylebox("normal", "ViewButton", _box(Color(1, 1, 1, 0.0), Color(0, 0, 0, 0), 7, 11.0, 5.0))
	t.set_stylebox("hover", "ViewButton", _box(Color(1, 1, 1, 0.12), Color(0, 0, 0, 0), 7, 11.0, 5.0))
	t.set_stylebox("pressed", "ViewButton", _box(Color(1, 1, 1, 0.16), Color(0, 0, 0, 0), 7, 11.0, 5.0))
	t.set_stylebox("hover_pressed", "ViewButton", _box(Color(1, 1, 1, 0.20), Color(0, 0, 0, 0), 7, 11.0, 5.0))
	# the small "Hide panels" button
	t.set_stylebox("normal", "TopButton", _box(PANEL, LINE, 7, 11.0, 3.0))
	t.set_stylebox("hover", "TopButton", _box(PANEL, LINE, 7, 11.0, 3.0))
	t.set_stylebox("pressed", "TopButton", _box(PANEL, LINE, 7, 11.0, 3.0))
	t.set_color("font_color", "TopButton", DIM)
	t.set_font_size("font_size", "TopButton", 12)

	var track := _box(Color(1, 1, 1, 0.14), Color(0, 0, 0, 0), 2, 0.0, 2.0)
	var fill := _box(ACCENT, Color(0, 0, 0, 0), 2, 0.0, 2.0)
	t.set_stylebox("slider", "HSlider", track)
	t.set_stylebox("grabber_area", "HSlider", fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", fill)
	var knob := _svg('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><circle cx="8" cy="8" r="6.5" fill="#ff9a3d" stroke="#17110a" stroke-opacity="0.35"/></svg>')
	var knob_hi := _svg('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><circle cx="8" cy="8" r="7.2" fill="#ffb469" stroke="#17110a" stroke-opacity="0.35"/></svg>')
	for n: String in ["grabber", "grabber_disabled"]:
		t.set_icon(n, "HSlider", knob)
	t.set_icon("grabber_highlight", "HSlider", knob_hi)

	var unchecked := _svg('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect x="1" y="1" width="14" height="14" rx="3.5" fill="#ffffff" fill-opacity="0.07" stroke="#ffffff" stroke-opacity="0.35"/></svg>')
	var checked := _svg('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><rect x="0.5" y="0.5" width="15" height="15" rx="3.5" fill="#ff9a3d"/><path d="M4 8.3 L7 11.2 L12.2 5" fill="none" stroke="#17110a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')
	for n: String in ["checked", "checked_disabled"]:
		t.set_icon(n, "CheckBox", checked)
	for n: String in ["unchecked", "unchecked_disabled"]:
		t.set_icon(n, "CheckBox", unchecked)
	for n: String in ["normal", "hover", "pressed", "hover_pressed", "focus", "disabled"]:
		t.set_stylebox(n, "CheckBox", StyleBoxEmpty.new())
	for c: String in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]:
		t.set_color(c, "CheckBox", TEXT)
	t.set_constant("h_separation", "CheckBox", 8)

	var bar_bg := _box(Color(1, 1, 1, 0.12), Color(0, 0, 0, 0), 2, 0.0, 0.0)
	var bar_fill := _box(ACCENT, Color(0, 0, 0, 0), 2, 0.0, 0.0)
	t.set_stylebox("background", "ProgressBar", bar_bg)
	t.set_stylebox("fill", "ProgressBar", bar_fill)

	var rule := StyleBoxLine.new()
	rule.color = LINE
	rule.thickness = 1
	t.set_stylebox("separator", "HSeparator", rule)
	t.set_constant("separation", "HSeparator", 9)
	return t


func _label(text: String, color: Color = TEXT, size: int = 0, bold: bool = false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_color_override("font_color", color)
	if size > 0:
		l.add_theme_font_size_override("font_size", size)
	if bold:
		l.add_theme_font_override("font", _bold)
	return l


func _heading(text: String) -> Label:
	var l := _label(text.to_upper(), DIM, 11, true)
	var f := FontVariation.new()
	f.base_font = ThemeDB.fallback_font
	f.variation_embolden = 0.5
	f.spacing_glyph = 1
	l.add_theme_font_override("font", f)
	return l


func _button(text: String, variation: String = "") -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	if variation != "":
		b.theme_type_variation = variation
	return b


func _slider(lo: float, hi: float, step: float, value: float) -> HSlider:
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = step
	s.value = value
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.focus_mode = Control.FOCUS_NONE
	s.scrollable = false
	return s


func _value_label(text: String) -> Label:
	var l := _label(text, DIM)
	l.custom_minimum_size.x = 40.0
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	return l


# ---- panels ------------------------------------------------------------------------------------------

func _build_left() -> void:
	var panel := PanelContainer.new()
	panel.position = Vector2(16, 16)
	panel.custom_minimum_size.x = 250.0
	_root.add_child(panel)
	_left = panel
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	panel.add_child(v)
	_title = _label("", TEXT, 17, true)
	_tagline = _label("", DIM)
	v.add_child(_title)
	v.add_child(_tagline)
	v.add_child(_gap(8))
	for which in 2:                                   # a switch for the ship, then one for its variant
		var frame := PanelContainer.new()
		frame.add_theme_stylebox_override("panel", _box(Color(0, 0, 0, 0), LINE, 8, 2.0, 2.0))
		var seg := HBoxContainer.new()
		seg.add_theme_constant_override("separation", 2)
		frame.add_child(seg)
		var holder := VBoxContainer.new()
		holder.add_theme_constant_override("separation", 0)
		holder.add_child(frame)
		holder.add_child(_gap(8))
		holder.visible = false
		v.add_child(holder)
		if which == 0:
			_ship_frame = holder
			_ship_seg = seg
		else:
			_variant_frame = holder
			_variant_seg = seg

	_specs_diff = _grid()
	v.add_child(_specs_diff)
	v.add_child(HSeparator.new())
	_specs_common = _grid()
	v.add_child(_specs_common)


## Fills a segmented switch with [key, label] items and returns its buttons by key.
func _fill_segment(seg: HBoxContainer, items: Array, selected: String, picked: Callable) -> Dictionary:
	for c in seg.get_children():
		seg.remove_child(c)
		c.queue_free()
	var buttons := {}
	var group := ButtonGroup.new()
	for item: Array in items:
		var b := _button(item[1], "SegButton")
		b.toggle_mode = true
		b.button_group = group
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.set_pressed_no_signal(item[0] == selected)
		b.pressed.connect(func() -> void: picked.call(item[0]))
		seg.add_child(b)
		buttons[item[0]] = b
	return buttons


func _grid() -> GridContainer:
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 12)
	g.add_theme_constant_override("v_separation", 1)
	return g


func _gap(h: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size.y = h
	return c


func _fill_grid(g: GridContainer, rows: Array, color: Color) -> void:
	for c in g.get_children():
		g.remove_child(c)
		c.queue_free()
	for row: Array in rows:
		g.add_child(_label(row[0], DIM))
		var val := _label(row[1], color)
		val.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		val.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		g.add_child(val)


func _build_right() -> void:
	var panel := PanelContainer.new()
	panel.custom_minimum_size.x = 270.0
	panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	panel.offset_right = -16.0
	panel.offset_top = 16.0
	_root.add_child(panel)
	_right = panel
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 5)
	panel.add_child(v)

	var rad := VBoxContainer.new()                    # shown only for ships whose radiators fold
	rad.add_theme_constant_override("separation", 5)
	v.add_child(rad)
	_radiators = rad
	rad.add_child(_heading("Radiators"))
	var r1 := HBoxContainer.new()
	r1.add_theme_constant_override("separation", 10)
	_deploy = _slider(0.0, 1.0, 0.001, 1.0)
	_deploy.value_changed.connect(func(x: float) -> void: deploy_dragged.emit(x))
	_deploy_val = _value_label("100%")
	r1.add_child(_deploy)
	r1.add_child(_deploy_val)
	rad.add_child(r1)
	var r2 := HBoxContainer.new()
	r2.add_theme_constant_override("separation", 10)
	_deploy_button = _button("Stow")
	_deploy_button.custom_minimum_size.x = 68.0
	_deploy_button.pressed.connect(func() -> void: deploy_pressed.emit())
	_deploy_state = _label("Cruise: deployed and hot", DIM)
	r2.add_child(_deploy_button)
	r2.add_child(_deploy_state)
	rad.add_child(r2)
	rad.add_child(HSeparator.new())

	_controls_box = VBoxContainer.new()               # one section per group of pose controls (set_controls)
	_controls_box.add_theme_constant_override("separation", 5)
	v.add_child(_controls_box)

	v.add_child(_heading("Display"))
	for opt: Array in OPTIONS:
		var c := CheckBox.new()
		c.text = opt[1]
		c.button_pressed = opt[2]
		c.focus_mode = Control.FOCUS_NONE
		c.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		c.toggled.connect(func(on: bool) -> void: option_toggled.emit(opt[0], on))
		v.add_child(c)
		_checks[opt[0]] = c


func _slider_row(text: String, slider: HSlider, value: Label) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	var l := _label(text, DIM)
	l.custom_minimum_size.x = 30.0
	h.add_child(l)
	h.add_child(slider)
	h.add_child(value)
	return h


func _build_views() -> void:
	_views_panel = PanelContainer.new()
	_views_panel.add_theme_stylebox_override("panel", _box(PANEL, LINE, 10, 5.0, 5.0))
	_root.add_child(_views_panel)
	_views_scroll = ScrollContainer.new()
	_views_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_views_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	_views_panel.add_child(_views_scroll)
	_views_row = HBoxContainer.new()
	_views_row.add_theme_constant_override("separation", 4)
	_views_scroll.add_child(_views_row)


## Fills the row of camera view buttons.
func set_views(names: PackedStringArray) -> void:
	for b in _view_buttons:
		_views_row.remove_child(b)
		b.queue_free()
	_view_buttons.clear()
	for i in names.size():
		var b := _button(names[i], "ViewButton")
		b.toggle_mode = true
		b.pressed.connect(func() -> void: view_selected.emit(i))
		_views_row.add_child(b)
		_view_buttons.append(b)
	_layout.call_deferred()


func _build_misc() -> void:
	_toggle = _button("Hide panels", "TopButton")
	_toggle.tooltip_text = "Hide or show the panels (H)"
	_toggle.pressed.connect(toggle_panels)
	_root.add_child(_toggle)

	_part = PanelContainer.new()
	_part.add_theme_stylebox_override("panel", _box(PANEL, LINE, 10, 13.0, 9.0))
	_part.custom_minimum_size.x = PART_WIDTH
	_part.visible = false
	_part.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_part)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	_part.add_child(v)
	_part_title = _label("", TEXT, 0, true)
	_part_text = _label("", DIM)
	_part_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(_part_title)
	v.add_child(_part_text)

	_help = _label("Drag to orbit · right-drag to pan · scroll to zoom · click a part to identify it", Color(1, 1, 1, 0.42), 12)
	_help.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_help)


func _build_loading() -> void:
	_loading = Control.new()
	_loading.set_anchors_preset(Control.PRESET_FULL_RECT)
	_loading.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.add_child(_loading)
	_loading_shade = ColorRect.new()
	_loading_shade.color = Color.BLACK
	_loading_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_loading_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_loading.add_child(_loading_shade)
	var centre := CenterContainer.new()
	centre.set_anchors_preset(Control.PRESET_FULL_RECT)
	centre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_loading.add_child(centre)
	var v := VBoxContainer.new()
	v.custom_minimum_size.x = 280.0
	v.add_theme_constant_override("separation", 4)
	centre.add_child(v)
	_loading_title = _label("", TEXT, 19, true)
	_loading_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_loading_title)
	_loading_msg = _label("Loading model", DIM)
	_loading_msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_loading_msg.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(_loading_msg)
	v.add_child(_gap(8))
	_loading_bar = ProgressBar.new()
	_loading_bar.custom_minimum_size.y = 3.0
	_loading_bar.show_percentage = false
	_loading_bar.max_value = 1.0
	v.add_child(_loading_bar)


func _layout() -> void:
	var size := _root.size
	# bottom row of view buttons, centred; it scrolls sideways when the window is too narrow for it
	var row := _views_row.get_combined_minimum_size()
	_views_scroll.custom_minimum_size = Vector2(maxf(minf(row.x, size.x - 32.0 - 12.0), 60.0), row.y)
	var vs := _views_scroll.custom_minimum_size + Vector2(12.0, 12.0)
	_views_panel.size = vs
	_views_panel.position = Vector2((size.x - vs.x) * 0.5, size.y - 16.0 - vs.y).round()
	var ts := _toggle.get_combined_minimum_size()
	_toggle.size = ts
	_toggle.position = Vector2((size.x - ts.x) * 0.5, 16.0).round()
	var hs := _help.get_combined_minimum_size()
	var help_y := size.y - 22.0 - hs.y
	if size.x - 18.0 - hs.x < _views_panel.position.x + vs.x + 12.0:
		help_y = _views_panel.position.y - 8.0 - hs.y           # no room beside the view buttons: sit above them
	_help.position = Vector2(size.x - 18.0 - hs.x, help_y).round()
	_help.visible = not _bare and size.x >= 900.0
	_place_part()


func _place_part() -> void:
	var size := _root.size
	var ps := _part.get_combined_minimum_size()
	_part.size = ps
	var y := size.y - 16.0 - ps.y
	if _views_panel.position.x < 16.0 + ps.x + 12.0:
		y = _views_panel.position.y - 10.0 - ps.y        # no room beside the view buttons: sit above them
	_part.position = Vector2(16.0, y).round()


# ---- state the main script pushes in --------------------------------------------------------------------

## The ship on show, and the switch between ships (items are [key, name]; hidden when there is only one).
func set_ship(key: String, ship_name: String, tagline: String, ships: Array) -> void:
	_title.text = ship_name
	_tagline.text = tagline
	_loading_title.text = ship_name
	_fill_segment(_ship_seg, ships, key, func(k: String) -> void: ship_selected.emit(k))
	_ship_frame.visible = ships.size() > 1


## The variants of the ship on show (items are [key, label]; hidden when there is only one).
func set_variants(items: Array) -> void:
	_variant_buttons = _fill_segment(_variant_seg, items, "", func(k: String) -> void: variant_selected.emit(k))
	_variant_frame.visible = items.size() > 1


func set_variant(key: String, diff_rows: Array, common_rows: Array, folds: bool) -> void:
	for k: String in _variant_buttons:
		(_variant_buttons[k] as Button).set_pressed_no_signal(k == key)
	_fill_grid(_specs_diff, diff_rows, ACCENT)
	_fill_grid(_specs_common, common_rows, TEXT)
	_radiators.visible = folds


## The pose controls of the variant on show: one section per group, one slider per control.
## `controls` are the manifest's entries; `values` maps node name to degrees.
func set_controls(controls: Array, values: Dictionary) -> void:
	for c in _controls_box.get_children():
		_controls_box.remove_child(c)
		c.queue_free()
	_control_sliders.clear()
	var group := ""
	for c: Dictionary in controls:
		if c.group != group:
			group = c.group
			_controls_box.add_child(_heading(group))
		var slider := _slider(float(c.min), float(c.max), 1.0, float(values.get(c.node, c.rest)))
		var value := _value_label("")
		var node_name: String = c.node
		slider.value_changed.connect(func(x: float) -> void: control_changed.emit(node_name, x))
		_controls_box.add_child(_slider_row(c.label, slider, value))
		_control_sliders[node_name] = [slider, value]
	if not controls.is_empty():
		_controls_box.add_child(HSeparator.new())
	_controls_box.visible = not controls.is_empty()


func set_control(node_name: String, degrees: float) -> void:
	if _control_sliders.has(node_name):
		(_control_sliders[node_name][0] as HSlider).set_value_no_signal(degrees)
		(_control_sliders[node_name][1] as Label).text = "%d°" % roundi(degrees)


func set_deploy(value: float, goal: float) -> void:
	_deploy.set_value_no_signal(value)
	_deploy_val.text = "%d%%" % roundi(value * 100.0)
	_deploy_state.text = "Cruise: deployed and hot" if value > 0.985 else ("Combat: stowed behind armour" if value < 0.015 else "Folding")
	_deploy_button.text = "Stow" if goal > 0.5 else "Deploy"


func set_option(key: String, on: bool) -> void:
	if _checks.has(key):
		(_checks[key] as CheckBox).set_pressed_no_signal(on)


## Removes an option the renderer cannot provide.
func remove_option(key: String) -> void:
	if _checks.has(key):
		(_checks[key] as CheckBox).queue_free()
		_checks.erase(key)


## Highlights one camera view button, or none with -1.
func set_view(index: int) -> void:
	for i in _view_buttons.size():
		_view_buttons[i].set_pressed_no_signal(i == index)


func show_part(title: String, text: String) -> void:
	_part_title.text = title
	_part_text.text = text
	_part_text.visible = text != ""
	# A wrapping label only learns its height once it has been laid out, so measure the text here.
	var width := PART_WIDTH - 26.0
	var font := _part_text.get_theme_font("font")
	var font_size := _part_text.get_theme_font_size("font_size")
	var measured := font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, width, font_size)
	_part_text.custom_minimum_size = Vector2(width, measured.y)
	_part.visible = true
	_place_part()
	_place_part.call_deferred()


func hide_part() -> void:
	_part.visible = false


func toggle_panels() -> void:
	_bare = not _bare
	_left.visible = not _bare
	_right.visible = not _bare
	_toggle.text = "Show panels" if _bare else "Hide panels"
	_layout.call_deferred()


func show_loading(message: String, progress: float, over_scene: bool) -> void:
	if _loading_tween != null:
		_loading_tween.kill()
	_loading_shade.color = Color(0, 0, 0, 0.55) if over_scene else Color.BLACK
	_loading_msg.text = message
	_loading_bar.value = progress
	_loading.modulate.a = 1.0
	_loading.visible = true


func hide_loading() -> void:
	if not _loading.visible:
		return
	_loading_tween = create_tween()
	_loading_tween.tween_property(_loading, "modulate:a", 0.0, 0.45)
	_loading_tween.tween_callback(func() -> void: _loading.visible = false)


func is_loading() -> bool:
	return _loading.visible and _loading.modulate.a >= 1.0
