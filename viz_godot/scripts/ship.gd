extends Node3D
## One ship, as built by tools/build_ships.gd.
##
## The Blender model is about 700 mesh objects, many of them copies of the same part, and about 550
## that move when the radiators fold. Drawn as-is that is nearly 3,000 draw calls, so the build step
## regroups it:
##   * parts that never move and exist once are merged into one mesh per material (Static_*);
##   * parts that share a mesh become one MultiMesh, fixed (Inst_*) or re-posed here (Dyn_*);
##   * the few one-off moving parts (bay doors, the turret) stay as MeshInstance3D nodes.
## "Skeleton" is what is left of the original node tree: the nodes the radiator animation and the
## turret controls drive. The Dyn_* instances copy their transforms from it.
##
## Instance transforms live in node metadata and are loaded into the MultiMeshes in _ready().

const ROLL_NODE := "LaserTurret_Roll"
const NOD_NODE := "LaserTurret_Nod"

## Bounding box with the radiators deployed, in ship space.
var box := AABB()

var _player: AnimationPlayer
var _t_min := 0.0
var _t_max := 0.0
var _dynamic: Array = []      # [MultiMesh, Array[Node3D], Transform3D] per Dyn_* group
var _roll: Node3D
var _nod: Node3D
var _roll_rest := Quaternion.IDENTITY
var _nod_rest := Quaternion.IDENTITY

# picking
var _pick_static: Array = []  # [Mesh, PackedInt32Array first face of each part, PackedStringArray part names]
var _pick_fixed: Array = []   # [Mesh, AABB, names, Array[Transform3D], Array[Transform3D] inverses]
var _pick_moving: Array = []  # [Mesh, AABB, names, Array[Node3D], Transform3D]
var _pick_single: Array = []  # MeshInstance3D
var _ray_meshes := {}         # Mesh -> TriangleMesh, made the first time a ray gets near


func _ready() -> void:
	box = get_meta("box", AABB())
	_t_min = get_meta("t_min", 0.0)
	_t_max = get_meta("t_max", 0.0)
	var skeleton := get_node_or_null("Skeleton")
	for c in get_children():
		if c is MultiMeshInstance3D:
			_setup_group(c)
		elif c is MeshInstance3D:
			var mi := c as MeshInstance3D
			_pick_static.append([mi.mesh, mi.get_meta("starts"), mi.get_meta("names")])
	if skeleton != null:
		_collect_singles(skeleton)
		_roll = skeleton.find_child(ROLL_NODE, true, false) as Node3D
		_nod = skeleton.find_child(NOD_NODE, true, false) as Node3D
		if _roll != null:
			_roll_rest = _roll.quaternion
		if _nod != null:
			_nod_rest = _nod.quaternion
		var players := skeleton.find_children("*", "AnimationPlayer", true, false)
		if not players.is_empty():
			_player = players[0]
			var anims := _player.get_animation_list()
			if anims.is_empty():
				_player = null
			else:
				_player.play(anims[0])
				_player.pause()
	set_deploy(1.0)


func _setup_group(mmi: MultiMeshInstance3D) -> void:
	var mm := mmi.multimesh
	var names: PackedStringArray = mmi.get_meta("names")
	var group_seed: int = mmi.get_meta("seed", 0)
	var n := names.size()
	mm.instance_count = n
	for i in n:
		# one random number per instance, so copies of a part do not all weather the same way
		var r := absf(fmod(sin((i + 1) * 12.9898 + group_seed * 78.233) * 43758.5453, 1.0))
		mm.set_instance_custom_data(i, Color(r, 0.0, 0.0, 0.0))
	var aabb := mm.mesh.get_aabb()
	if mmi.has_meta("nodes"):
		var nodes: Array[Node3D] = []
		for p: NodePath in mmi.get_meta("nodes"):
			nodes.append(get_node(p) as Node3D)
		var pre := mmi.transform.affine_inverse()
		_dynamic.append([mm, nodes, pre])
		_pick_moving.append([mm.mesh, aabb, names, nodes])
	else:
		var xforms: Array = mmi.get_meta("xforms")
		var world: Array[Transform3D] = []
		var inverse: Array[Transform3D] = []
		for i in n:
			var t: Transform3D = xforms[i]
			mm.set_instance_transform(i, t)
			var w := mmi.transform * t
			world.append(w)
			inverse.append(w.affine_inverse())
		_pick_fixed.append([mm.mesh, aabb, names, world, inverse])


func _collect_singles(n: Node) -> void:
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
		_pick_single.append(n)
	for c in n.get_children():
		_collect_singles(c)


## Copies the skeleton's pose into the moving MultiMesh instances.
func _refresh() -> void:
	var to_ship := global_transform.affine_inverse()
	for d: Array in _dynamic:
		var mm: MultiMesh = d[0]
		var nodes: Array[Node3D] = d[1]
		var pre: Transform3D = d[2] * to_ship
		for i in nodes.size():
			mm.set_instance_transform(i, pre * nodes[i].global_transform)


## 0 = radiators stowed behind their doors, 1 = deployed.
func set_deploy(f: float) -> void:
	if _player != null:
		_player.seek(lerpf(_t_min, _t_max, clampf(f, 0.0, 1.0)), true)
	_refresh()


## Turns the main turret away from its exported pose, in radians.
func set_turret(roll_delta: float, nod_delta: float) -> void:
	if _roll != null:
		_roll.quaternion = _roll_rest * Quaternion(Vector3.RIGHT, roll_delta)
	if _nod != null:
		_nod.quaternion = _nod_rest * Quaternion(Vector3.BACK, nod_delta)
	_refresh()


func _ray_mesh(mesh: Mesh) -> TriangleMesh:
	var tm: TriangleMesh = _ray_meshes.get(mesh)
	if tm == null:
		tm = mesh.generate_triangle_mesh()
		_ray_meshes[mesh] = tm
	return tm


## Builds the ray-test structure of one more merged mesh. Call when idle so the first click on a part
## does not have to wait for all of them. Returns false when there is nothing left to do.
func warm_up_picking() -> bool:
	for s: Array in _pick_static:
		if not _ray_meshes.has(s[0]):
			_ray_mesh(s[0])
			return true
	return false


## Name of the Blender object the ray hits first, or "" if it misses the ship.
## `from` and `dir` are in world space; `dir` is a unit vector.
func pick(from: Vector3, dir: Vector3) -> String:
	var to_ship := global_transform.affine_inverse()
	var o := to_ship * from
	var d := (to_ship.basis * dir).normalized()
	var best := INF
	var best_name := ""

	for s: Array in _pick_static:
		var hit := _ray_mesh(s[0]).intersect_ray(o, d)
		if hit.is_empty():
			continue
		var t: float = (hit.position - o).dot(d)
		if t < best:
			best = t
			var starts: PackedInt32Array = s[1]
			var i := starts.bsearch(hit.face_index, false) - 1     # last part that starts at or before this face
			best_name = s[2][clampi(i, 0, starts.size() - 1)]

	for g: Array in _pick_fixed:
		var world: Array[Transform3D] = g[3]
		var inverse: Array[Transform3D] = g[4]
		for i in world.size():
			var t := _ray_instance(g[0], g[1], world[i], inverse[i], o, d)
			if t < best:
				best = t
				best_name = g[2][i]

	for g: Array in _pick_moving:
		var nodes: Array[Node3D] = g[3]
		for i in nodes.size():
			var w := to_ship * nodes[i].global_transform
			var t := _ray_instance(g[0], g[1], w, w.affine_inverse(), o, d)
			if t < best:
				best = t
				best_name = g[2][i]

	for mi: MeshInstance3D in _pick_single:
		if not mi.is_visible_in_tree():
			continue
		var w := to_ship * mi.global_transform
		var t := _ray_instance(mi.mesh, mi.mesh.get_aabb(), w, w.affine_inverse(), o, d)
		if t < best:
			best = t
			best_name = mi.name
	return best_name


## Distance along the ray to where it hits one placed copy of `mesh`, or INF.
func _ray_instance(mesh: Mesh, aabb: AABB, world: Transform3D, inverse: Transform3D, o: Vector3, d: Vector3) -> float:
	var lo := inverse * o
	var ld := (inverse.basis * d).normalized()
	if aabb.intersects_ray(lo, ld) == null:
		return INF
	var hit := _ray_mesh(mesh).intersect_ray(lo, ld)
	if hit.is_empty():
		return INF
	var t := (world * (hit.position as Vector3) - o).dot(d)
	return t if t >= 0.0 else INF
