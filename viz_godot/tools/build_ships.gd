extends SceneTree
## Turns the GLB exports in source/ into the scenes the viewer loads.
##
##   godot --headless --path <this project> --script res://tools/build_ships.gd
##
## Reads   source/ships.json (the manifest: which ships and variants), source/materials.json and one
##         source/<ship>_<variant>.glb per variant (all written by tools/build_all.sh)
## Writes  materials/<name>.tres        one material per Blender material
##         ships/<ship>_<variant>.scn   the regrouped ship; scripts/ship.gd explains the layout
##         ships/ships.json             the manifest, for the viewer to read at run time

const Materials := preload("res://scripts/materials.gd")
const ShipScript := preload("res://scripts/ship.gd")



func _init() -> void:
	var ok := _build_all()
	quit(0 if ok else 1)


func _build_all() -> bool:
	var src := ProjectSettings.globalize_path("res://source/")
	var text := FileAccess.get_file_as_string(src + "materials.json")
	if text.is_empty():
		push_error("source/materials.json is missing: run tools/build_all.sh, which exports it from Blender")
		return false
	var json: Variant = JSON.parse_string(text)
	if not (json is Dictionary) or not json.has("materials"):
		push_error("source/materials.json is not what the exporter writes")
		return false
	var lib := Materials.build_library(json["materials"], "res://materials")
	print("INFO materials: %d saved to res://materials" % lib.size())
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://ships"))
	var manifest_text := FileAccess.get_file_as_string(src + "ships.json")
	var manifest: Variant = JSON.parse_string(manifest_text)
	if not (manifest is Dictionary) or not manifest.has("ships"):
		push_error("source/ships.json is missing or not a manifest: run tools/build_all.sh")
		return false
	for ship: Dictionary in manifest.ships:
		for variant: Dictionary in ship.variants:
			var poseable := PackedStringArray()
			for c: Dictionary in variant.controls:
				poseable.append(c.node)
			if not _build_ship(variant.model, src + variant.model + ".glb", lib, poseable):
				return false
	var out := FileAccess.open("res://ships/ships.json", FileAccess.WRITE)
	out.store_string(manifest_text)
	out.close()
	return true


func _build_ship(key: String, glb: String, lib: Dictionary, poseable: PackedStringArray) -> bool:
	var t0 := Time.get_ticks_msec()
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(glb, state, 0)      # flags 0: no tangents, they are not used
	if err != OK:
		push_error("Could not read %s (error %d)" % [glb, err])
		return false
	var skeleton := doc.generate_scene(state, 24.0, false, true) as Node3D
	if skeleton == null:
		push_error("Could not build a scene from %s" % glb)
		return false
	skeleton.name = "Skeleton"
	var ship := Node3D.new()
	ship.name = key.to_pascal_case()
	ship.add_child(skeleton)

	# ---- animation: one clip; its first key is stowed, its last is deployed ---------------------
	var moving := {}
	var t_min := 0.0
	var t_max := 0.0
	var players := skeleton.find_children("*", "AnimationPlayer", true, false)
	var n_tracks := 0
	if not players.is_empty():
		var player: AnimationPlayer = players[0]
		var anim := player.get_animation(player.get_animation_list()[0])
		anim.loop_mode = Animation.LOOP_NONE
		var anim_root := player.get_node(player.root_node)
		n_tracks = anim.get_track_count()
		t_min = INF
		for i in n_tracks:
			var node := anim_root.get_node_or_null(NodePath(anim.track_get_path(i).get_concatenated_names()))
			if node != null:
				moving[node] = true
			if anim.track_get_key_count(i) > 0:
				t_min = minf(t_min, anim.track_get_key_time(i, 0))
				t_max = maxf(t_max, anim.track_get_key_time(i, anim.track_get_key_count(i) - 1))
		if t_min == INF:
			t_min = 0.0
	for n: String in poseable:
		var node := skeleton.find_child(n, true, false)
		if node != null:
			moving[node] = true
		else:
			push_warning("%s: no node called %s; that pose control will do nothing" % [key, n])

	# ---- collect the meshes ---------------------------------------------------------------------------
	var meshes: Array[MeshInstance3D] = []
	_collect(skeleton, meshes)
	var mat_names := {}                 # Mesh -> PackedStringArray, one per surface
	var box := AABB()
	var first := true
	var triangles := 0
	var groups := {}                    # key -> {dyn, mirror, mesh, items, xforms}
	var dynamic_nodes := {}
	for mi in meshes:
		var mesh := mi.mesh
		if not mat_names.has(mesh):
			var names := PackedStringArray()
			for s in mesh.get_surface_count():
				var m := mesh.surface_get_material(s)
				var mat_name := m.resource_name if m != null else ""
				names.append(mat_name)
				if lib.has(mat_name):
					mesh.surface_set_material(s, lib[mat_name])
				else:
					push_warning("%s: material '%s' is not in materials.json" % [key, mat_name])
			mat_names[mesh] = names
		var xf := _relative(mi, ship)
		var b := xf * mesh.get_aabb()
		box = b if first else box.merge(b)
		first = false
		var dyn := _is_dynamic(mi, moving, skeleton)
		if dyn:
			dynamic_nodes[mi] = true
		var mirror := xf.basis.determinant() < 0.0
		for s in mesh.get_surface_count():
			triangles += mesh.surface_get_array_index_len(s) / 3
		var gk := "%d|%s|%s" % [mesh.get_instance_id(), dyn, mirror]
		if not groups.has(gk):
			groups[gk] = {"dyn": dyn, "mirror": mirror, "mesh": mesh, "items": [], "xforms": []}
		groups[gk].items.append(mi)
		groups[gk].xforms.append(xf)

	# ---- regroup ----------------------------------------------------------------------------------------
	var merge := {}                     # material name -> {st, starts, names, faces}
	var n_inst := 0
	var n_inst_copies := 0
	var n_singles := 0
	var n_mirrored := 0
	for g: Dictionary in groups.values():
		var mesh: ArrayMesh = g.mesh
		var items: Array = g.items
		var xforms: Array = g.xforms
		if g.mirror:
			n_mirrored += items.size()
		if items.size() >= 2:
			var mmi := MultiMeshInstance3D.new()
			mmi.name = ("Dyn_%03d" if g.dyn else "Inst_%03d") % n_inst
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_custom_data = true
			mm.mesh = mesh
			mmi.multimesh = mm
			# A MultiMesh cannot flip the winding per instance, so mirrored copies get a mirrored
			# node above them and un-mirrored instance transforms below it.
			if g.mirror:
				mmi.transform = Transform3D(Basis.from_scale(Vector3(-1.0, 1.0, 1.0)), Vector3.ZERO)
			var pre := mmi.transform.affine_inverse()
			var names := PackedStringArray()
			var paths: Array[NodePath] = []
			var local: Array[Transform3D] = []
			for i in items.size():
				var node: MeshInstance3D = items[i]
				names.append(node.name)
				local.append(pre * (xforms[i] as Transform3D))
			mmi.set_meta("names", names)
			mmi.set_meta("seed", n_inst)
			ship.add_child(mmi)
			if g.dyn:
				for node: MeshInstance3D in items:
					paths.append(ship.get_path_to(node))
				mmi.set_meta("nodes", paths)
			else:
				mmi.set_meta("xforms", local)
			for node: MeshInstance3D in items:
				node.mesh = null
			n_inst += 1
			n_inst_copies += items.size()
		elif not g.dyn:
			var node: MeshInstance3D = items[0]
			var names: PackedStringArray = mat_names[mesh]
			for s in mesh.get_surface_count():
				if not merge.has(names[s]):
					var st := SurfaceTool.new()
					st.begin(Mesh.PRIMITIVE_TRIANGLES)
					merge[names[s]] = {"st": st, "starts": PackedInt32Array(), "names": PackedStringArray(), "faces": 0}
				var e: Dictionary = merge[names[s]]
				var src_mesh: Mesh = mesh
				var src_surface := s
				if g.mirror:
					src_mesh = _flipped(mesh, s)
					src_surface = 0
				(e.st as SurfaceTool).append_from(src_mesh, src_surface, xforms[0])
				var starts: PackedInt32Array = e.starts
				var part_names: PackedStringArray = e.names
				starts.append(e.faces)
				part_names.append(node.name)
				e.starts = starts
				e.names = part_names
				e.faces += mesh.surface_get_array_index_len(s) / 3
			node.mesh = null
		else:
			n_singles += 1

	var static_tris := 0
	var mat_keys := merge.keys()
	mat_keys.sort()
	for mat_name: String in mat_keys:
		var e: Dictionary = merge[mat_name]
		var am: ArrayMesh = (e.st as SurfaceTool).commit()
		if lib.has(mat_name):
			am.surface_set_material(0, lib[mat_name])
		var mi := MeshInstance3D.new()
		mi.name = "Static_" + mat_name
		mi.mesh = am
		mi.set_meta("starts", e.starts)
		mi.set_meta("names", e.names)
		ship.add_child(mi)
		static_tris += e.faces

	# ---- drop what is no longer needed from the original tree ---------------------------------------
	var keep := {}
	for mi in meshes:
		if dynamic_nodes.has(mi):
			keep[mi] = true
	for node: Node in moving:
		keep[node] = true
	var n_before := _count(skeleton)
	for c in skeleton.get_children():
		_prune(c, keep)
	_own(ship, ship)

	ship.set_script(ShipScript)
	ship.set_meta("box", box)
	ship.set_meta("t_min", t_min)
	ship.set_meta("t_max", t_max)
	ship.set_meta("poseable", poseable)
	var stats := {
		"objects": meshes.size(), "instanced_groups": n_inst, "instanced_copies": n_inst_copies,
		"merged_meshes": merge.size(), "moving_singles": n_singles, "triangles": triangles,
		"merged_triangles": static_tris, "mirrored": n_mirrored, "animated_nodes": moving.size(),
	}
	ship.set_meta("stats", stats)

	var packed := PackedScene.new()
	err = packed.pack(ship)
	if err != OK:
		push_error("Could not pack %s (error %d)" % [key, err])
		return false
	var out := "res://ships/%s.scn" % key
	err = ResourceSaver.save(packed, out, ResourceSaver.FLAG_COMPRESS)
	if err != OK:
		push_error("Could not save %s (error %d)" % [out, err])
		return false
	var size := FileAccess.get_file_as_bytes(out).size()
	print("INFO %s: %s" % [key, stats])
	print("INFO %s: box %s to %s, clip %.3f to %.3f s in %d tracks, tree %d -> %d nodes" % [
		key, box.position, box.end, t_min, t_max, n_tracks, n_before, _count(skeleton)])
	print("INFO %s: wrote %s, %.1f MB, in %.1f s" % [key, out, size / 1e6, (Time.get_ticks_msec() - t0) / 1000.0])
	ship.free()
	return true


func _collect(n: Node, out: Array[MeshInstance3D]) -> void:
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null and (n as MeshInstance3D).mesh.get_surface_count() > 0:
		out.append(n)
	for c in n.get_children():
		_collect(c, out)


## Transform of `n` in the space of `top`, without needing the nodes to be in the scene tree.
func _relative(n: Node3D, top: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	var p: Node = n
	while p != top and p != null:
		if p is Node3D:
			t = (p as Node3D).transform * t
		p = p.get_parent()
	return t


func _is_dynamic(n: Node, moving: Dictionary, top: Node) -> bool:
	var p := n
	while p != null:
		if moving.has(p):
			return true
		if p == top:
			break
		p = p.get_parent()
	return false


## The same surface with its triangles wound the other way, for parts placed with a mirroring transform.
func _flipped(mesh: Mesh, surface: int) -> ArrayMesh:
	var arrays := mesh.surface_get_arrays(surface)
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for i in range(0, idx.size(), 3):
		var a := idx[i + 1]
		idx[i + 1] = idx[i + 2]
		idx[i + 2] = a
	arrays[Mesh.ARRAY_INDEX] = idx
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return am


## Removes nodes that neither move nor lead to something that does. Returns whether `n` was kept.
func _prune(n: Node, keep: Dictionary) -> bool:
	var needed := keep.has(n) or n is AnimationPlayer
	for c in n.get_children():
		if _prune(c, keep):
			needed = true
	if not needed:
		n.get_parent().remove_child(n)
		n.free()
	return needed


func _own(n: Node, owner_node: Node) -> void:
	for c in n.get_children():
		c.owner = owner_node
		_own(c, owner_node)


func _count(n: Node) -> int:
	var total := 1
	for c in n.get_children():
		total += _count(c)
	return total
