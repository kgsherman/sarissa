extends Camera3D
## Orbit camera: drag to orbit, right-drag (or Shift-drag, or two fingers) to pan, wheel or pinch to
## zoom toward the cursor. Movements ease out, as with three.js OrbitControls.
##
## The owner calls update() once per frame; nothing moves otherwise.

## The user began orbiting, panning or zooming.
signal user_moved
## The user clicked without dragging (to identify a part). `pos` is in viewport coordinates.
signal clicked(pos: Vector2)

const DAMPING := 0.09             # fraction of the pending movement applied per 1/60 s
const CLICK_PIXELS := 4.0
const CLICK_SECONDS := 0.5

var target := Vector3.ZERO
var min_distance := 1.5
var max_distance := 900.0
var auto_rotate := false
var auto_rotate_speed := 0.35     # 1.0 = one turn in 60 s

var _theta := 0.0                 # azimuth of the camera around the target, from +Z toward +X
var _phi := 1.2                   # angle down from +Y
var _radius := 100.0
var _d_theta := 0.0               # movement still to be applied
var _d_phi := 0.0
var _d_pan := Vector3.ZERO
var _d_zoom := 0.0                # natural log of the distance factor
var _zoom_ray := Vector3.ZERO     # direction under the cursor when the wheel last turned
var _drag := 0                    # 0 none, 1 orbit, 2 pan
var _press_pos := Vector2.ZERO
var _press_time := 0
var _press_moved := 0.0
var _touches := {}                # finger index -> position
var _dirty := true


func set_pose(pos: Vector3, tgt: Vector3) -> void:
	target = tgt
	var off := pos - tgt
	_radius = clampf(off.length(), min_distance, max_distance)
	_theta = atan2(off.x, off.z)
	_phi = acos(clampf(off.y / maxf(off.length(), 1e-6), -1.0, 1.0))
	_d_theta = 0.0
	_d_phi = 0.0
	_d_pan = Vector3.ZERO
	_d_zoom = 0.0
	_place()


func distance() -> float:
	return _radius


func is_dragging() -> bool:
	return _drag != 0 or _touches.size() > 1


func _place() -> void:
	_phi = clampf(_phi, 1e-4, PI - 1e-4)
	var sp := sin(_phi)
	var z := Vector3(sp * sin(_theta), cos(_phi), sp * cos(_theta))    # from the target toward the camera
	var x := Vector3(cos(_theta), 0.0, -sin(_theta))
	transform = Transform3D(Basis(x, z.cross(x), z), target + z * _radius)
	_dirty = true


## Applies pending movement. Returns true if the camera moved since the last call.
func update(dt: float) -> bool:
	var k := 1.0 - pow(1.0 - DAMPING, dt * 60.0)
	var moving := false
	if auto_rotate and not is_dragging():
		_theta -= TAU / 60.0 * auto_rotate_speed * dt
		moving = true
	if absf(_d_theta) > 1e-6 or absf(_d_phi) > 1e-6:
		_theta += _d_theta * k
		_phi += _d_phi * k
		_d_theta *= 1.0 - k
		_d_phi *= 1.0 - k
		moving = true
	else:
		_d_theta = 0.0
		_d_phi = 0.0
	if _d_pan.length_squared() > 1e-10 * _radius * _radius:
		target += _d_pan * k
		_d_pan *= 1.0 - k
		moving = true
	else:
		_d_pan = Vector3.ZERO
	if absf(_d_zoom) > 1e-5:
		var step := _d_zoom * k
		_d_zoom -= step
		var new_radius := clampf(_radius * exp(step), min_distance, max_distance)
		# Move along the ray under the cursor instead of the view axis, so that point stays put on screen.
		var z := transform.basis.z
		var cam := target + z * _radius + _zoom_ray * (_radius - new_radius)
		_radius = new_radius
		target = cam - z * _radius
		moving = true
	else:
		_d_zoom = 0.0
	if moving:
		_place()
	var was := _dirty
	_dirty = false
	return was


func _begin_user_move() -> void:
	user_moved.emit()


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		var mb := e as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			if mb.pressed:
				var f := mb.factor if mb.factor > 0.0 else 1.0
				_zoom(clampf(f, 0.25, 4.0) * (1.0 if mb.button_index == MOUSE_BUTTON_WHEEL_DOWN else -1.0), mb.position)
		elif mb.pressed and _drag == 0 and _touches.size() < 2:
			if mb.button_index == MOUSE_BUTTON_LEFT:
				_drag = 2 if (mb.shift_pressed or mb.ctrl_pressed or mb.meta_pressed) else 1
			elif mb.button_index == MOUSE_BUTTON_RIGHT or mb.button_index == MOUSE_BUTTON_MIDDLE:
				_drag = 2
			_press_pos = mb.position
			_press_time = Time.get_ticks_msec()
			_press_moved = 0.0
	elif e is InputEventMagnifyGesture:
		_zoom(-log((e as InputEventMagnifyGesture).factor) / log(1.0 / 0.95), (e as InputEventMagnifyGesture).position)
	elif e is InputEventPanGesture:
		var pg := e as InputEventPanGesture
		_zoom(pg.delta.y * 0.5, pg.position)


func _input(e: InputEvent) -> void:
	# Once a drag has started it keeps going over the panels, so these are read before the GUI.
	if e is InputEventScreenTouch:
		var st := e as InputEventScreenTouch
		if st.pressed:
			_touches[st.index] = st.position
		else:
			_touches.erase(st.index)
		if _touches.size() > 1:
			_drag = 0
			_press_moved = 1e9
	elif e is InputEventScreenDrag:
		var sd := e as InputEventScreenDrag
		if _touches.size() == 2 and _touches.has(sd.index):
			# Movement is measured from the positions kept here: on the web, the `relative` of a finger's
			# first drag event can be its whole distance from the corner of the page.
			var prev: Vector2 = _touches[sd.index]
			var other := sd.position
			for key: int in _touches:
				if key != sd.index:
					other = _touches[key]
			var before := prev.distance_to(other)
			var after := sd.position.distance_to(other)
			_touches[sd.index] = sd.position
			_begin_user_move()
			if before > 1.0 and after > 1.0:
				_zoom_ray = project_ray_normal((sd.position + other) * 0.5)
				_d_zoom += log(before / after)
			_pan((sd.position - prev) * 0.5)
		elif _touches.has(sd.index):
			_touches[sd.index] = sd.position
	elif e is InputEventMouseMotion and _drag != 0:
		var mm := e as InputEventMouseMotion
		_press_moved += mm.relative.length()
		if _press_moved <= CLICK_PIXELS:
			return
		_begin_user_move()
		if _drag == 1:
			var h := maxf(get_viewport().get_visible_rect().size.y, 1.0)
			_d_theta -= TAU * mm.relative.x / h
			_d_phi -= TAU * mm.relative.y / h
		else:
			_pan(mm.relative)
	elif e is InputEventMouseButton and not (e as InputEventMouseButton).pressed and _drag != 0:
		var mb := e as InputEventMouseButton
		if mb.button_index > MOUSE_BUTTON_MIDDLE:
			return
		var was_orbit := _drag == 1 and mb.button_index == MOUSE_BUTTON_LEFT
		_drag = 0
		if was_orbit and _press_moved <= CLICK_PIXELS and Time.get_ticks_msec() - _press_time < CLICK_SECONDS * 1000.0:
			clicked.emit(mb.position)


func _zoom(notches: float, at: Vector2) -> void:
	_begin_user_move()
	_zoom_ray = project_ray_normal(at)
	_d_zoom += notches * log(1.0 / 0.95)


func _pan(pixels: Vector2) -> void:
	var h := maxf(get_viewport().get_visible_rect().size.y, 1.0)
	var per_pixel := 2.0 * _radius * tan(deg_to_rad(fov) * 0.5) / h
	_d_pan += (-transform.basis.x * pixels.x + transform.basis.y * pixels.y) * per_pixel
