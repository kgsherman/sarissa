extends RefCounted
## Builds one Godot material per entry of source/materials.json.
##
## The ship's Cycles materials are procedural node trees, which glTF cannot carry. The Blender exporter
## writes each material's parameters to JSON instead, and this turns them into ShaderMaterials (see
## res://shaders) or StandardMaterial3Ds. Used by tools/build_ships.gd, which saves the results to
## res://materials so they can be opened and tuned in the editor.

const SHADER_DIR := "res://shaders/"

# JSON key -> shader uniform, per kind. Keys that are absent keep the shader's default.
const FLOATS := {
	"layered": {"metal": "u_metal", "rough": "u_rough", "var": "u_var", "blotch_stretch": "u_blotch_stretch",
		"mottle": "u_mottle", "smudge": "u_smudge", "rvar": "u_rvar", "grain": "u_grain",
		"grain_stretch": "u_grain_stretch", "bands": "u_bands"},
	"mli": {"metal": "u_metal", "rough": "u_rough", "crinkle": "u_crinkle", "scale": "u_scale", "dark": "u_dark"},
	"cloth": {"quilt": "u_quilt"},
	"carbon": {},
	"hot": {"rough": "u_rough", "t_root": "u_t_root", "t_tip": "u_t_tip", "strength": "u_strength"},
	"tile": {"metal": "u_metal", "rough": "u_rough", "period": "u_period", "width": "u_width", "tile_var": "u_tile_var"},
	"stripes": {"period": "u_period"},
	"glass": {"film": "u_film"},
}


## Colours in the JSON are scene-linear, as in Blender; Godot's colour properties are sRGB.
static func _col(v: Variant, fallback: Array = [0.5, 0.5, 0.5]) -> Color:
	var a: Array = v if v is Array else fallback
	return Color(a[0], a[1], a[2]).linear_to_srgb()


static func _shader_material(kind: String, p: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(SHADER_DIR + kind + ".gdshader")
	var floats: Dictionary = FLOATS[kind]
	for key: String in floats:
		if p.get(key) != null:
			m.set_shader_parameter(floats[key], float(p[key]))
	return m


static func build(p: Dictionary) -> Material:
	var kind: String = p.get("kind", "flat")
	match kind:
		"layered":
			var m := _shader_material(kind, p)
			m.set_shader_parameter("u_base", _col(p.get("base")))
			m.set_shader_parameter("u_tint", _col(p.get("tint"), p.get("base", [1, 1, 1])))
			m.set_shader_parameter("u_tint_amt", float(p.get("tint_amt", 0.0)) if p.get("tint") != null else 0.0)
			m.set_shader_parameter("u_blotch", _col(p.get("blotch"), p.get("base", [0.5, 0.5, 0.5])))
			m.set_shader_parameter("u_blotch_amt", float(p.get("blotch_amt", 0.0)) if p.get("blotch") != null else 0.0)
			return m
		"mli", "tile":
			var m := _shader_material(kind, p)
			m.set_shader_parameter("u_base", _col(p.get("base")))
			return m
		"hot":
			var m := _shader_material(kind, p)
			m.set_shader_parameter("u_base", _col(p.get("base")))
			m.set_shader_parameter("u_fins", bool(p.get("fins", false)))
			return m
		"cloth":
			var m := _shader_material(kind, p)
			if p.get("base") != null:
				m.set_shader_parameter("u_base", _col(p["base"]))
			m.set_shader_parameter("u_quilt_rot", Basis.from_euler(Vector3(0.62, 0.71, 0.55), EULER_ORDER_XYZ))
			return m
		"carbon":
			return _shader_material(kind, p)
		"stripes":
			var m := _shader_material(kind, p)
			m.set_shader_parameter("u_c1", _col(p.get("c1"), [1, 1, 1]))
			m.set_shader_parameter("u_c2", _col(p.get("c2"), [0, 0, 0]))
			return m
		"glass":
			var m := _shader_material(kind, p)
			m.set_shader_parameter("u_base", _col(p.get("base"), [0.004, 0.004, 0.006]))
			return m
	var s := StandardMaterial3D.new()
	match kind:
		"mirror":
			s.albedo_color = _col(p.get("base"), [0.95, 0.95, 0.96])
			s.metallic = 1.0
			s.roughness = 0.03
		"stencil":
			s.albedo_color = _col(p.get("base"))
			s.roughness = 0.6
		_:
			s.albedo_color = _col(p.get("base"))
			s.metallic = float(p.get("metal", 0.0))
			s.roughness = float(p.get("rough", 0.6))
			if p.get("emit") != null:
				s.emission_enabled = true
				s.emission = _col(p["emit"])
				s.emission_energy_multiplier = float(p.get("emit_strength", 1.0))
	return s


## Builds every material in `params` and saves each to `dir` as <name>.tres.
## Returns { name: Material }, each bound to its file so scenes refer to it instead of embedding a copy.
static func build_library(params: Dictionary, dir: String) -> Dictionary:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(dir))
	var lib := {}
	for name: String in params:
		var m := build(params[name])
		m.resource_name = name
		var path := dir.path_join(name + ".tres")
		var err := ResourceSaver.save(m, path, ResourceSaver.FLAG_CHANGE_PATH)
		if err != OK:
			push_error("Could not save %s (error %d)" % [path, err])
			continue
		lib[name] = m
	return lib
