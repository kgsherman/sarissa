extends Node3D
## Sarissa-class ACS viewer: scene, lighting, camera, and the wiring between the panels and the ship.
##
## Everything here is built in code so the whole setup reads top to bottom. The ships themselves are
## scenes in res://ships, made by tools/build_ships.gd from the Blender models, and everything said
## about them (names, variants, specifications, camera views, part descriptions, pose controls) comes
## from res://ships/ships.json, which the ship definitions write. Nothing here is specific to one ship.
##
## Start-up options, as `--name=value` after `--` on the command line or as `?name=value&...` in the
## page address of the web export:
##   ship=<key>   variant=<key>   view=<name of a view button>   deploy=0..1
##   pose=<control label>:<deg>,...   (for example pose=Roll:250,Nod:-60)
##   earth=0   plume=0   ao=0   spin=1   bare=1 (panels hidden)   cam=px,py,pz,tx,ty,tz
##   stats=1 (web: publish frame rate and state once a second as the JSON string window.sarissaStats)
## and, on the desktop only, for checking the picture from the command line:
##   size=WxH   shot=<file.png> or shots=<folder> (save pictures and quit)   noui=1   shadows=0   glow=0
##   jitter=N with shots=<folder>: N pictures a fraction of a pixel apart. Surfaces that differ between
##     them are the ones that shimmer when the camera moves.
##   fovzoom=N,ratio with shots=<folder>: N pictures of a steady zoom.

const Ui := preload("res://scripts/ui.gd")
const OrbitCamera := preload("res://scripts/orbit_camera.gd")
const Parts := preload("res://scripts/parts.gd")

# The models use glTF axes, which are also Godot's: +X toward the nose, +Y dorsal, radiators in the XZ plane.
const SUN := Vector3(0.45, 0.70, 0.55)      # toward the sun; same lighting as the stills
const SUN_IRRADIANCE := 5.5                 # Godot's light energy is this divided by pi
const EXPOSURE := 0.86
const GLOW := 1.25                          # radiator glow when fully deployed
const DEPLOY_SECONDS := 9.0
const VIEW_SECONDS := 1.1
const FIT_STEP := 1.4                       # the clip planes and shadow range move in steps of this ratio

const MANIFEST := "res://ships/ships.json"

var _manifest := {}               # ships.json
var _ship_def := {}               # the ship on show: an entry of _manifest.ships
var _variant_def := {}            # its variant on show
var _views: Array = []            # the views of the variant on show
var _ui: Ui
var _cam: OrbitCamera
var _sun: DirectionalLight3D
var _env: Environment
var _sky_material: ShaderMaterial
var _plume: Node3D

var _ships := {}                  # model name -> ship node
var _current: Node3D
var _busy := false
var _deploy := 1.0
var _deploy_goal := 1.0
var _deploy_anim := false
var _controls := {}               # node name -> degrees, for the pose controls of the variant on show
var _tween := {}                  # camera move in progress: t, p0, t0, p1, t1
var _view_index := -1             # the view button that is lit, or -1 once the user has moved the camera
var _idle_frames := 0
var _args := {}
var _part_name := ""
var _fit_near := 0.0                # the stepped values _fit_frustums() last settled on
var _fit_far := 0.0
var _fit_start := 0.0
var _fit_ao := 0.0
var _fit_key := Vector4.ZERO
var _stats_time := 0.0
var _stats_frames := 0


func _ready() -> void:
	_args = _read_args()
	_apply_ui_scale()
	get_window().size_changed.connect(_on_resized)
	_build_world()
	_build_plume()

	_cam = OrbitCamera.new()
	_cam.name = "Camera"
	_cam.fov = 30.0
	_cam.near = 0.5
	_cam.far = 3000.0
	add_child(_cam)
	_cam.set_pose(Vector3(196, 48, 96), Vector3(63, -1, 0))
	_cam.make_current()
	_cam.user_moved.connect(_on_user_moved)
	_cam.clicked.connect(_on_click)

	_ui = Ui.new()
	_ui.name = "UI"
	add_child(_ui)
	_ui.ship_selected.connect(show_ship)
	_ui.variant_selected.connect(show_variant)
	_ui.deploy_dragged.connect(_on_deploy_dragged)
	_ui.deploy_pressed.connect(_on_deploy_pressed)
	_ui.control_changed.connect(_on_control_changed)
	_ui.option_toggled.connect(_set_option)
	_ui.view_selected.connect(func(i: int) -> void: go_to_view(i))

	if _args.has("size") and not OS.has_feature("web"):
		var wh: PackedStringArray = _args.size.split("x")
		if wh.size() == 2:
			get_window().size = Vector2i(int(wh[0]), int(wh[1]))
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	if not (parsed is Dictionary) or (parsed as Dictionary).get("ships", []).is_empty():
		_ui.show_loading("No ships to show. Run tools/build_all.sh to build them.", 0.0, false)
		return
	_manifest = parsed
	_ui.show_loading("Loading model", 0.0, false)
	await _frames(2)
	await show_ship(_args.get("ship", _manifest.ships[0].key), _args.get("variant", ""))
	_apply_args()


# ---- world ---------------------------------------------------------------------------------------------

func _build_world() -> void:
	var sun_dir := SUN.normalized()
	_sky_material = ShaderMaterial.new()
	_sky_material.shader = preload("res://shaders/sky.gdshader")
	_sky_material.set_shader_parameter("u_sun", sun_dir)
	_sky_material.set_shader_parameter("u_e", SUN_IRRADIANCE / PI)
	var sky := Sky.new()
	sky.sky_material = _sky_material
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	sky.process_mode = Sky.PROCESS_MODE_QUALITY

	_env = Environment.new()
	_env.background_mode = Environment.BG_SKY
	_env.sky = sky
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	_env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	_env.tonemap_mode = Environment.TONE_MAPPER_AGX
	_env.tonemap_exposure = EXPOSURE
	_env.glow_enabled = true
	_env.glow_intensity = 0.35
	_env.glow_bloom = 0.0
	_env.glow_hdr_threshold = 1.6
	_env.ssao_enabled = true
	_env.ssao_radius = 0.6
	_env.ssao_intensity = 1.4
	# Top quality and the most blur: at the defaults this renderer's contact shading is a visible
	# stipple that swims over the surfaces while zooming.
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_ULTRA, false, 0.5, 6, 50.0, 300.0)
	var we := WorldEnvironment.new()
	we.name = "Environment"
	we.environment = _env
	add_child(we)

	_sun = DirectionalLight3D.new()
	_sun.name = "Sun"
	_sun.transform = Transform3D(Basis.looking_at(-sun_dir, Vector3.UP), Vector3.ZERO)
	_sun.light_energy = SUN_IRRADIANCE / PI
	_sun.shadow_enabled = true
	_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	_sun.directional_shadow_blend_splits = true
	_sun.directional_shadow_fade_start = 1.0
	_sun.shadow_bias = 0.04
	_sun.shadow_normal_bias = 1.2
	add_child(_sun)


## The engine exhaust. In the stills it is a volume, which a real-time mesh cannot carry, so it is a
## cone with a shader that fakes the glow of a jet seen through its side.
func _build_plume() -> void:
	_plume = Node3D.new()
	_plume.name = "Exhaust"
	add_child(_plume)
	const SEG := 48
	var rings: Array[Vector2] = [Vector2(7.6, 0.0)]                     # (x along the ship, radius)
	for x: float in [7.6, 5.0, 2.0, -2.0, -10.0, -25.0, -42.0]:
		rings.append(Vector2(x, 0.7 + (7.6 - x) * 0.27))
	var verts := PackedVector3Array()
	var idx := PackedInt32Array()
	for r in rings:
		for s in SEG:
			var a := TAU * s / SEG
			verts.append(Vector3(r.x, r.y * sin(a), r.y * cos(a)))
	for i in rings.size() - 1:
		for s in SEG:
			var a := i * SEG + s
			var b := i * SEG + (s + 1) % SEG
			idx.append_array(PackedInt32Array([a, a + SEG, b, b, a + SEG, b + SEG]))
	var cone := MeshInstance3D.new()
	cone.name = "Jet"
	cone.mesh = _mesh_from(verts, idx)
	var cone_mat := ShaderMaterial.new()
	cone_mat.shader = preload("res://shaders/plume.gdshader")
	cone.material_override = cone_mat
	cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_plume.add_child(cone)

	# the plasma itself, seen up the nozzle from astern
	verts = PackedVector3Array([Vector3(9.45, 0, 0)])
	idx = PackedInt32Array()
	const N := 40
	for s in N:
		var a := TAU * s / N
		verts.append(Vector3(9.45, 0.7 * sin(a), 0.7 * cos(a)))
	for s in N:
		idx.append_array(PackedInt32Array([0, 1 + (s + 1) % N, 1 + s]))
	var core := MeshInstance3D.new()
	core.name = "Plasma"
	core.mesh = _mesh_from(verts, idx)
	var core_mat := ShaderMaterial.new()
	core_mat.shader = preload("res://shaders/glow.gdshader")
	core.material_override = core_mat
	core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_plume.add_child(core)


func _mesh_from(verts: PackedVector3Array, idx: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _on_resized() -> void:
	_apply_ui_scale()
	# a whole-ship view is framed for the window's shape, so frame it again
	if _current != null and _view_index >= 0 and _view_index < _views.size() and _tween.is_empty() and _views[_view_index].has("fit"):
		go_to_view(_view_index, true)


## Text and controls keep their physical size on high-density screens.
func _apply_ui_scale() -> void:
	var s := DisplayServer.screen_get_scale()
	if _args.has("scale"):
		s = float(_args.scale)
	elif s <= 1.0 and OS.get_name() == "Windows":
		s = DisplayServer.screen_get_dpi() / 96.0
	s = clampf(snappedf(s, 0.05), 1.0, 3.0)
	var w := get_window()
	if not is_equal_approx(w.content_scale_factor, s):
		w.content_scale_factor = s


# ---- ships and variants --------------------------------------------------------------------------------------

func show_ship(key: String, variant_key: String = "") -> void:
	if _busy:
		return
	var def: Dictionary = _manifest.ships[0]
	for s: Dictionary in _manifest.ships:
		if s.key == key:
			def = s
	_ship_def = def
	var names: Array = []
	for s: Dictionary in _manifest.ships:
		names.append([s.key, s.name])
	_ui.set_ship(def.key, def.name, def.tagline, names)
	var variants: Array = []
	for v: Dictionary in def.variants:
		variants.append([v.key, v.label])
	_ui.set_variants(variants)
	get_window().title = "%s viewer" % def.name
	if OS.has_feature("web"):
		JavaScriptBridge.eval("document.title = %s;" % JSON.stringify("%s viewer" % def.name), true)
	_variant_def = {}
	_controls = {}
	var first_key: String = def.variants[0].key
	for v: Dictionary in def.variants:
		if v.key == variant_key:
			first_key = variant_key
	await show_variant(first_key, true)


func show_variant(key: String, new_ship: bool = false) -> void:
	var def := {}
	for v: Dictionary in _ship_def.variants:
		if v.key == key:
			def = v
	if def.is_empty() or (def == _variant_def and not new_ship) or _busy:
		return
	_busy = true
	var first := _ships.is_empty()
	var model: String = def.model
	if not _ships.has(model):
		var message := "Loading model" if first else "Loading the other variant"
		_ui.show_loading(message, 0.0, not first)
		await _frames(2)
		var packed := await _load_scene("res://ships/%s.scn" % model, message, not first)
		if packed == null:
			_ui.show_loading("Could not load the model. Run tools/build_all.sh to build it.", 0.0, not first)
			_busy = false
			return
		_ui.show_loading("Preparing", 0.95, not first)
		await _frames(2)
		var ship: Node3D = packed.instantiate()
		add_child(ship)
		_ships[model] = ship
		print("[viewer] %s: %s" % [model, ship.get_meta("stats", {})])
	for k: String in _ships:
		(_ships[k] as Node3D).visible = k == model
	var prev_def := _variant_def
	var lit_name: String = _views[_view_index].name if _view_index >= 0 and _view_index < _views.size() else ""
	_current = _ships[model]
	_variant_def = def
	_views = def.views
	var names := PackedStringArray()
	for v: Dictionary in _views:
		names.append(v.name)
	_ui.set_views(names)
	_ui.set_variant(key, def.specs, _ship_def.common_specs, def.folds)
	var kept := {}
	for c: Dictionary in def.controls:
		kept[c.node] = _controls.get(c.node, c.rest)
	_controls = kept
	_ui.set_controls(def.controls, _controls)
	_apply_deploy()
	_apply_controls()
	if new_ship or first or prev_def.is_empty():
		go_to_view(0, true)
	else:
		# keep looking at the same part of the ship
		var shift := _map_station(_cam.target.x, prev_def.stations, def.stations) - _cam.target.x
		var move := Vector3(shift, 0.0, 0.0)
		_tween = {}
		_cam.set_pose(_cam.position + move, _cam.target + move)
		_view_index = -1
		for i in _views.size():
			if _views[i].name == lit_name:
				_view_index = i
		_ui.set_view(_view_index)
	_ui.hide_part()
	_fit_key = Vector4.ZERO
	_fit_frustums()
	await _frames(3)
	_ui.hide_loading()
	_busy = false


## Where a point at x in one variant belongs in another. Parts keep their names, so a point 30% of the
## way along the tank section stays 30% of the way along it. Stations are [part, aft x, forward x].
func _map_station(x: float, from: Array, to: Array) -> float:
	for a: Array in from:
		if x >= a[1] and x <= a[2]:
			for b: Array in to:
				if b[0] == a[0]:
					return b[1] + (b[2] - b[1]) * ((x - a[1]) / (a[2] - a[1]) if a[2] > a[1] else 0.0)
	var f0: float = from[0][1]
	var f1: float = from[-1][2]
	var t0: float = to[0][1]
	var t1: float = to[-1][2]
	if x < f0:
		return t0 + (x - f0)
	if x > f1:
		return t1 + (x - f1)
	return t0 + (t1 - t0) * (x - f0) / (f1 - f0)


func _load_scene(path: String, message: String, over_scene: bool) -> PackedScene:
	if ResourceLoader.load_threaded_request(path, "PackedScene") != OK:
		return load(path) as PackedScene
	var progress := []
	while true:
		var status := ResourceLoader.load_threaded_get_status(path, progress)
		if status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_ui.show_loading(message, 0.9 * float(progress[0]), over_scene)
			await get_tree().process_frame
		elif status == ResourceLoader.THREAD_LOAD_LOADED:
			return ResourceLoader.load_threaded_get(path) as PackedScene
		else:
			return null
	return null


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


# ---- radiators and poses -----------------------------------------------------------------------------------

func _apply_deploy() -> void:
	if _current == null:
		return
	_current.set_deploy(_deploy)
	RenderingServer.global_shader_parameter_set("radiator_glow", clampf((_deploy - 0.7) / 0.3, 0.0, 1.0) * GLOW)
	_ui.set_deploy(_deploy, _deploy_goal)


func _apply_controls() -> void:
	for c: Dictionary in _variant_def.get("controls", []):
		var degrees: float = _controls.get(c.node, c.rest)
		if _current != null:
			_current.set_control(c.node, Vector3(c.axis[0], c.axis[1], c.axis[2]), deg_to_rad(degrees - float(c.rest)))
		_ui.set_control(c.node, degrees)


func _on_deploy_dragged(value: float) -> void:
	_deploy = value
	_deploy_goal = 1.0 if value > 0.5 else 0.0
	_deploy_anim = false
	_apply_deploy()


func _on_deploy_pressed() -> void:
	_deploy_goal = 0.0 if _deploy_goal > 0.5 else 1.0
	_deploy_anim = true
	_ui.set_deploy(_deploy, _deploy_goal)


func _on_control_changed(node_name: String, degrees: float) -> void:
	_controls[node_name] = degrees
	_apply_controls()


func _set_option(key: String, on: bool) -> void:
	match key:
		"plume":
			_plume.visible = on
		"earth":
			_sky_material.set_shader_parameter("u_earth", on)
			_sky_material.set_shader_parameter("u_fill", 0.16 if on else 0.2)
		"ao":
			_env.ssao_enabled = on
		"spin":
			_cam.auto_rotate = on
	_ui.set_option(key, on)


# ---- views -----------------------------------------------------------------------------------------------

## Camera position and aim point for a view from the manifest: a direction to frame the whole ship
## from ("fit"), or a fixed camera placed for this variant.
func view_pose(view: Dictionary) -> Array[Vector3]:
	var box: AABB = _current.box
	if view.has("fit"):
		# Fit the ship's bounding box in the frame from this direction, then slide the aim point until the
		# box is centred on screen, and repeat (the two depend on each other under perspective).
		var tgt := Vector3(box.get_center().x, -1.0, 0.0)
		var v := Vector3(view.fit[0], view.fit[1], view.fit[2]).normalized()
		var right := Vector3.UP.cross(v).normalized()
		var up := v.cross(right)
		var m := 1.0 - float(view.get("margin", 0.1))
		var size := get_viewport().get_visible_rect().size
		var tan_v := tan(deg_to_rad(_cam.fov) * 0.5)
		var tan_h := tan_v * size.x / maxf(size.y, 1.0)
		var d := 0.0
		for pass_i in 6:
			d = 0.0
			for i in 8:
				var c := box.get_endpoint(i) - tgt
				var along := c.dot(v)
				d = maxf(d, maxf(along + absf(c.dot(right)) / (tan_h * m), along + absf(c.dot(up)) / (tan_v * m)))
			var x0 := INF
			var x1 := -INF
			var y0 := INF
			var y1 := -INF
			for i in 8:
				var c := box.get_endpoint(i) - tgt
				var z := d - c.dot(v)
				x0 = minf(x0, c.dot(right) / z)
				x1 = maxf(x1, c.dot(right) / z)
				y0 = minf(y0, c.dot(up) / z)
				y1 = maxf(y1, c.dot(up) / z)
			tgt += right * ((x0 + x1) * 0.5 * d) + up * ((y0 + y1) * 0.5 * d)
		return [tgt + v * d, tgt]
	return [Vector3(view.pos[0], view.pos[1], view.pos[2]), Vector3(view.tgt[0], view.tgt[1], view.tgt[2])]


func go_to_view(index: int, instant: bool = false) -> void:
	if _current == null or index < 0 or index >= _views.size():
		return
	var pose := view_pose(_views[index])
	_view_index = index
	_ui.set_view(index)
	if instant:
		_tween = {}
		_cam.set_pose(pose[0], pose[1])
	else:
		_tween = {"t": 0.0, "p0": _cam.position, "t0": _cam.target, "p1": pose[0], "t1": pose[1]}


func _on_user_moved() -> void:
	_tween = {}
	_view_index = -1
	_ui.set_view(-1)


func _on_click(pos: Vector2) -> void:
	if _current == null:
		return
	var part: String = _current.pick(_cam.project_ray_origin(pos), _cam.project_ray_normal(pos))
	_part_name = part
	if part == "":
		_ui.hide_part()
		return
	var info := Parts.describe(part, _ship_def.notes)
	_ui.show_part(info[0], info[1])


func _unhandled_key_input(e: InputEvent) -> void:
	var k := e as InputEventKey
	if k != null and k.pressed and not k.echo and k.keycode == KEY_H and not (k.ctrl_pressed or k.alt_pressed or k.meta_pressed):
		_ui.toggle_panels()


# ---- per frame -----------------------------------------------------------------------------------------------

func _process(delta: float) -> void:
	var dt := minf(delta, 0.1)                                  # camera moves ease in steps; the fold keeps real time
	_idle_frames += 1
	if not _tween.is_empty():
		_tween.t = minf(1.0, _tween.t + dt / VIEW_SECONDS)
		var t: float = _tween.t
		var k := 4.0 * t * t * t if t < 0.5 else 1.0 - pow(-2.0 * t + 2.0, 3.0) / 2.0
		_cam.set_pose((_tween.p0 as Vector3).lerp(_tween.p1, k), (_tween.t0 as Vector3).lerp(_tween.t1, k))
		if t >= 1.0:
			_tween = {}
		_idle_frames = 0
	if _deploy_anim and _current != null:
		var step := minf(delta, 1.0) / DEPLOY_SECONDS
		_deploy = move_toward(_deploy, _deploy_goal, step)
		if is_equal_approx(_deploy, _deploy_goal):
			_deploy = _deploy_goal
			_deploy_anim = false
		_apply_deploy()
		_idle_frames = 0
	if _cam.update(dt):
		_idle_frames = 0
		if _current != null:
			_fit_frustums()
	# After a quiet moment, get ready for clicks: a little each frame, so nothing stalls.
	if _idle_frames > 20 and _current != null and not _busy and not _cam.is_dragging():
		_current.warm_up_picking()
	if _args.has("stats"):
		_publish_stats(delta)


## For checking the web export from the browser's console: window.sarissaStats, refreshed once a second.
func _publish_stats(delta: float) -> void:
	_stats_time += delta
	_stats_frames += 1
	if _stats_time < 1.0 or not OS.has_feature("web"):
		return
	var info := {
		"ms_per_frame": snappedf(_stats_time * 1000.0 / _stats_frames, 0.01),
		"draw_calls": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		"primitives": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"video_mb": snappedf(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"static_mb": snappedf(OS.get_static_memory_usage() / 1048576.0, 0.1),
		"size": [get_viewport().get_visible_rect().size.x, get_viewport().get_visible_rect().size.y],
		"ui_scale": get_window().content_scale_factor,
		"ship": _ship_def.get("key", ""), "variant": _variant_def.get("key", ""), "view": _view_index, "deploy": snappedf(_deploy, 0.001), "controls": _controls,
		"part": _part_name, "busy": _busy, "loading": _ui.is_loading(),
		"cam": [snappedf(_cam.position.x, 0.01), snappedf(_cam.position.y, 0.01), snappedf(_cam.position.z, 0.01)],
		"target": [snappedf(_cam.target.x, 0.01), snappedf(_cam.target.y, 0.01), snappedf(_cam.target.z, 0.01)],
		"earth": _sky_material.get_shader_parameter("u_earth") != false, "plume": _plume.visible,
		"ao": _env.ssao_enabled, "spin": _cam.auto_rotate, "frames_drawn": Engine.get_frames_drawn(),
		"fit": [_fit_near, _fit_far, _fit_start, _fit_ao],
	}
	JavaScriptBridge.eval("window.sarissaStats = %s;" % JSON.stringify(JSON.stringify(info)), true)
	_stats_time = 0.0
	_stats_frames = 0


## Clip planes that hug the ship (which keeps depth precise enough for lettering standing 2 mm off a
## plate) and shadow cascades spread over the part of the ship in view.
##
## All of it moves in steps, with some slack before each step. If it followed the camera
## continuously, every shadow map would be redrawn at a slightly different scale on every frame of a
## zoom, and all the shadow edges would crawl.
func _fit_frustums() -> void:
	var box: AABB = _current.box
	var cam_pos := _cam.position
	var d := _cam.distance()
	var nearest := Vector3(clampf(cam_pos.x, box.position.x, box.end.x), clampf(cam_pos.y, box.position.y, box.end.y), clampf(cam_pos.z, box.position.z, box.end.z))
	var d_box := cam_pos.distance_to(nearest)
	var d_far := 0.0
	for i in 8:
		d_far = maxf(d_far, cam_pos.distance_to(box.get_endpoint(i)))
	_fit_near = _rung_below(clampf(maxf(d_box * 0.6, d * 0.01), 0.05, 40.0), _fit_near, 2.0)
	_fit_far = _rung_above(d_far + 2.0, _fit_far, FIT_STEP)
	_fit_start = _rung_below(clampf(d_box * 0.9, _fit_near, _fit_far * 0.5), _fit_start, FIT_STEP)
	_fit_ao = _rung_below(maxf(d, 1.0), _fit_ao, FIT_STEP)
	var key := Vector4(_fit_near, _fit_far, _fit_start, _fit_ao)
	if key == _fit_key:
		return
	_fit_key = key
	var near := _fit_near
	var s_far := _fit_far
	var s_near := clampf(_fit_start, near, s_far * 0.5)
	_cam.near = near
	_cam.far = s_far * 1.1 + 60.0
	# Cascade boundaries between the nearest and farthest parts of the ship, partway between even and
	# logarithmic spacing; Godot wants them as fractions of the distance from the near plane.
	_sun.directional_shadow_max_distance = s_far
	var splits := [0.0, 0.0, 0.0]
	for i in 3:
		var u := (i + 1) / 4.0
		var c := lerpf(s_near + (s_far - s_near) * u, s_near * pow(s_far / s_near, u), 0.7)
		splits[i] = clampf((c - near) / (s_far - near), 0.01, 0.99)
	_sun.directional_shadow_split_1 = splits[0]
	_sun.directional_shadow_split_2 = splits[1]
	_sun.directional_shadow_split_3 = splits[2]
	_env.ssao_radius = clampf(_fit_ao * 1.2 * 0.012, 0.3, 2.5)


## The power of `step` at or below `value`. Keeps `current` while the value stays within one and a
## half steps above it, so hovering near a boundary does not flip back and forth.
static func _rung_below(value: float, current: float, step: float) -> float:
	if current > 0.0 and current <= value and value < current * step * sqrt(step):
		return current
	return pow(step, floorf(log(value) / log(step)))


## The power of `step` at or above `value`, with the same slack below.
static func _rung_above(value: float, current: float, step: float) -> float:
	if current > 0.0 and current >= value and value > current / (step * sqrt(step)):
		return current
	return pow(step, ceilf(log(value) / log(step)))


# ---- start-up options ---------------------------------------------------------------------------------------

func _read_args() -> Dictionary:
	var out := {}
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			var kv := a.substr(2).split("=", true, 1)
			out[kv[0]] = kv[1] if kv.size() > 1 else "1"
	if OS.has_feature("web"):
		var query: Variant = JavaScriptBridge.eval("window.location.search", true)
		if query is String and (query as String).length() > 1:
			for part in (query as String).substr(1).split("&", false):
				var kv := part.split("=", true, 1)
				out[kv[0].uri_decode()] = kv[1].uri_decode() if kv.size() > 1 else "1"
	return out


func _apply_args() -> void:
	if _current == null:
		return
	if _args.has("deploy"):
		_on_deploy_dragged(clampf(float(_args.deploy), 0.0, 1.0))
	if _args.has("pose"):
		for pair in (_args.pose as String).split(",", false):
			var kv := pair.split(":")
			for c: Dictionary in _variant_def.controls:
				if kv.size() == 2 and (c.label as String).to_lower() == kv[0].to_lower():
					_on_control_changed(c.node, clampf(float(kv[1]), float(c.min), float(c.max)))
	for key: String in ["earth", "plume", "ao", "spin"]:
		if _args.has(key):
			_set_option(key, _args[key] != "0")
	if _args.get("shadows", "1") == "0":
		_sun.shadow_enabled = false
	if _args.get("glow", "1") == "0":
		_env.glow_enabled = false
	if _args.has("noui"):
		_ui.visible = false
	if _args.has("bare") and _args.bare != "0":
		_ui.toggle_panels()
	if _args.has("view"):
		for i in _views.size():
			if (_views[i].name as String).to_lower() == (_args.view as String).to_lower():
				go_to_view(i, true)
	if _args.has("cam"):
		var n: PackedStringArray = _args.cam.split(",")
		if n.size() == 6:
			_view_index = -1
			_ui.set_view(-1)
			_cam.set_pose(Vector3(float(n[0]), float(n[1]), float(n[2])), Vector3(float(n[3]), float(n[4]), float(n[5])))
	if (_args.has("shot") or _args.has("shots")) and not OS.has_feature("web"):
		_save_shots()


## Saves pictures of the window and quits; used to check the viewer from the command line.
## `shot` is one file for the current state; `shots` is a folder that gets one picture per view.
func _save_shots() -> void:
	OS.low_processor_usage_mode = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await get_tree().create_timer(1.0).timeout
	if _args.has("pick"):                                         # pick=x,y clicks there first
		var xy: PackedStringArray = _args.pick.split(",")
		while _current.warm_up_picking() and not _args.has("cold"):
			pass
		var t0 := Time.get_ticks_usec()
		_on_click(Vector2(float(xy[0]), float(xy[1])))
		print("[sarissa] pick took %.1f ms: %s" % [(Time.get_ticks_usec() - t0) / 1000.0, _current.pick(_cam.project_ray_origin(Vector2(float(xy[0]), float(xy[1]))), _cam.project_ray_normal(Vector2(float(xy[0]), float(xy[1]))))])
	if _args.has("shot"):
		await _shot(_args.shot)
	if _args.has("fovzoom"):                                      # fovzoom=N,ratio with shots=<folder>: a pure zoom, no parallax
		var zr: PackedStringArray = _args.fovzoom.split(",")
		var t0 := tan(deg_to_rad(_cam.fov) * 0.5)
		for k in int(zr[0]):
			_cam.fov = rad_to_deg(2.0 * atan(t0 * pow(float(zr[1]), k)))
			await _shot((_args.shots as String).path_join("zoom_%02d.png" % k), 3)
		get_tree().quit()
		return
	if _args.has("jitter"):                                       # jitter=N with shots=<folder>: N frames, each shifted by part of a pixel
		var p0j := _cam.position
		var tgj := _cam.target
		var px := 2.0 * _cam.distance() * tan(deg_to_rad(_cam.fov) * 0.5) / get_viewport().get_visible_rect().size.y
		for k in int(_args.jitter):
			var a := fposmod(k * 0.754877666, 1.0) - 0.5              # a low-discrepancy pattern within one pixel
			var b := fposmod(k * 0.569840291, 1.0) - 0.5
			var off := (_cam.transform.basis.x * a + _cam.transform.basis.y * b) * px
			_cam.set_pose(p0j + off, tgj + off)
			await _shot((_args.shots as String).path_join("jit_%02d.png" % k), 3)
		get_tree().quit()
		return
	if _args.has("shots"):
		for i in _views.size():
			go_to_view(i, true)
			await _shot((_args.shots as String).path_join((_views[i].name as String).to_lower() + ".png"))
	get_tree().quit()


func _shot(path: String, settle_frames: int = 40) -> void:
	await _frames(6)
	var t0 := Time.get_ticks_usec()
	var N := settle_frames
	await _frames(N)
	var ms := (Time.get_ticks_usec() - t0) / 1000.0 / N
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(path)
	print("[sarissa] shot %s %dx%d (error %d), %.2f ms/frame, %d draw calls, %d primitives" % [
		path.get_file(), img.get_width(), img.get_height(), err, ms,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
