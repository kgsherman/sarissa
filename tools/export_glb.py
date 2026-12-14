"""Exports a saved Sarissa .blend to a GLB the three.js viewer (or, with --godot, the Godot viewer) can load.

  blender --background --factory-startup <ship.blend> --python tools/export_glb.py -- <out.glb> [materials.json] [--godot]

What it does, in a throw-away session (the .blend is not saved):
  * removes the exhaust plume volume (the viewer draws its own);
  * gives every mesh a per-vertex `_ISLAND` attribute: one random number per connected piece, so the viewer
    can vary each plate, bolt and fitting the way the Cycles materials do;
  * replaces each procedural material with a plain Principled BSDF holding its base colour, metalness and
    roughness, so the GLB is also usable on its own (Godot, other viewers);
  * exports geometry, the object hierarchy and the 120-frame radiator animation as one clip;
  * optionally writes the full parameter set of every material to JSON for the viewer's own shaders.

--godot writes the variant Godot's glTF importer can read: no meshopt compression (Godot has no decoder) and the
island number in the U of TEXCOORD_0 (Godot drops custom attributes) instead of in `_ISLAND`.
"""
import bpy, sys, os, json, time, zlib
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
GODOT = "--godot" in argv
argv = [a for a in argv if not a.startswith("--")]
out_glb = os.path.abspath(argv[0])
mat_json = os.path.abspath(argv[1]) if len(argv) > 1 else None
t0 = time.time()

# ---- 1. things the viewer draws itself -------------------------------------------------------------
for name in ("ExhaustPlume", "PlasmaCore"):
    ob = bpy.data.objects.get(name)
    if ob is not None:
        bpy.data.objects.remove(ob, do_unlink=True)


# ---- 2. one random number per connected piece of each mesh --------------------------------------
def island_attribute(me):
    nv = len(me.vertices)
    if nv == 0:
        return 0
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    a, b = e[0::2], e[1::2]
    lab = np.arange(nv, dtype=np.int64)
    while True:                                   # label propagation with pointer jumping
        m = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, m)
        np.minimum.at(new, b, m)
        new = new[new]
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    x = (lab + (zlib.crc32(me.name.encode()) & 0xFFFF)).astype(np.uint64)
    x = (x * np.uint64(0x9E3779B1)) & np.uint64(0xFFFFFFFF)
    x ^= x >> np.uint64(15)
    x = (x * np.uint64(0x85EBCA6B)) & np.uint64(0xFFFFFFFF)
    x ^= x >> np.uint64(13)
    val = (x.astype(np.float64) / 4294967296.0).astype(np.float32)
    if GODOT:
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        uv = me.uv_layers.new(name="island")
        li = np.empty(len(me.loops), dtype=np.int64)
        me.loops.foreach_get("vertex_index", li)
        buf = np.zeros(len(li) * 2, dtype=np.float32)
        buf[0::2] = val[li]
        uv.data.foreach_set("uv", buf)
    else:
        attr = me.attributes.get("_ISLAND") or me.attributes.new("_ISLAND", 'FLOAT', 'POINT')
        attr.data.foreach_set("value", val)
    return len(np.unique(lab))


n_isl = 0
used = {o.data.name for o in bpy.data.objects if o.type == 'MESH'}
for me in bpy.data.meshes:
    if me.name in used:
        n_isl += island_attribute(me)
print(f"INFO islands: {n_isl} pieces in {len(used)} meshes, {time.time() - t0:.1f}s")

# ---- 3. material parameters, read from the generator's registry without building anything ----------
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
from shipkit import mats as M                      # noqa: E402

params = {}


def _capture(kind, names):
    def f(name, *args, **kw):
        d = {"kind": kind}
        for k, v in zip(names, args):
            d[k] = list(v) if isinstance(v, tuple) else v
        for k, v in kw.items():
            d[k] = list(v) if isinstance(v, tuple) else v
        params[name] = d
    return f


M.L = M._layered = _capture("layered", ["base"])
M._mli = _capture("mli", ["base"])
M._cloth = _capture("cloth", [])
M._carbon = _capture("carbon", [])
M._hot = _capture("hot", ["base", "t_root", "t_tip", "strength"])
M._tile = _capture("tile", ["base", "rough", "period"])
M._stripes = _capture("stripes", ["c1", "c2"])
M._stencil = _capture("stencil", ["base"])
M._flat = _capture("flat", ["base"])
M._glass = _capture("glass", [])
M._mirror = _capture("mirror", ["base"])
M._plume = _capture("plume", [])
for name, fn in M.REG.items():
    fn(name)

DEFAULTS = {"cloth": ((0.74, 0.74, 0.71), 0.0, 0.8), "carbon": ((0.02, 0.02, 0.022), 0.0, 0.4),
            "glass": ((0.004, 0.004, 0.006), 0.0, 0.05), "stencil": (None, 0.0, 0.6),
            "stripes": (None, 0.0, 0.55), "mirror": (None, 1.0, 0.03), "mli": (None, 1.0, 0.22),
            "hot": (None, 0.0, 0.72), "layered": (None, 0.0, 0.5), "tile": (None, 0.0, 0.6), "flat": (None, 0.0, 0.6)}


def simple_pbr(name):
    p = params.get(name)
    if p is None:
        return (0.5, 0.5, 0.5), 0.0, 0.6, None
    dbase, dmetal, drough = DEFAULTS.get(p["kind"], (None, 0.0, 0.6))
    base = p.get("base") or p.get("c1") or dbase or (0.5, 0.5, 0.5)
    emit = None
    if p.get("emit") is not None:
        emit = (p["emit"], p.get("emit_strength", 1.0))
    return tuple(base), p.get("metal", dmetal), p.get("rough", drough), emit


# ---- 4. plain Principled materials -------------------------------------------------------------------
n_mat = 0
for mat in bpy.data.materials:
    if mat.users == 0 or mat.node_tree is None:
        continue
    base, metal, rough, emit = simple_pbr(mat.name)
    nt = mat.node_tree
    if nt.animation_data is not None:
        nt.animation_data_clear()
    nt.nodes.clear()
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs['Base Color'].default_value = (base[0], base[1], base[2], 1.0)
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Roughness'].default_value = rough
    if emit is not None:
        bsdf.inputs['Emission Color'].default_value = (emit[0][0], emit[0][1], emit[0][2], 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit[1]
    n_mat += 1
print(f"INFO materials simplified: {n_mat}")

# ---- 5. export -------------------------------------------------------------------------------------------
s = bpy.context.scene
s.frame_set(s.frame_end)                      # rest pose = radiators deployed
os.makedirs(os.path.dirname(out_glb), exist_ok=True)
want = dict(
    filepath=out_glb, export_format='GLB', export_yup=True, export_apply=False,
    export_texcoords=False, export_normals=True, export_tangents=False, export_attributes=True,
    export_materials='EXPORT', export_cameras=False, export_lights=False, export_extras=False,
    export_skins=False, export_morph=False, use_selection=False,
    export_animations=True, export_animation_mode='SCENE', export_anim_scene_split_object=False,   # one clip for everything
    export_force_sampling=True, export_frame_range=True,
    export_meshopt_compression_enable=True, export_meshopt_extension='EXT_meshopt_compression',
    export_optimize_animation_size=True, export_optimize_animation_keep_anim_object=False,
    export_bake_animation=False, export_anim_single_armature=False,
)
# Blender's exporter stores meshopt-compressed floats with a 12-bit mantissa. On a ship over 100 m long that
# moves vertices by centimetres: lettering that stands 2 mm off a plate sinks into it. 24 bits is 0.02 mm.
if GODOT:
    want.update(export_texcoords=True, export_attributes=False, export_meshopt_compression_enable=False)
    want.pop('export_meshopt_extension')
try:
    if GODOT:
        raise ImportError
    from io_scene_gltf2.io.exp import meshopt as _meshopt
    _meshopt.EXP_FILTER_BITS = 24
    if hasattr(_meshopt, 'QUAT_FILTER_BITS'):
        _meshopt.QUAT_FILTER_BITS = 16
    print("INFO meshopt precision raised to 24 bits")
except ImportError:
    if not GODOT:
        print("WARN meshopt module not found, exporting uncompressed")
        want['export_meshopt_compression_enable'] = False
except Exception as err:                       # noqa: BLE001
    print("WARN could not raise meshopt precision, exporting uncompressed:", err)
    want['export_meshopt_compression_enable'] = False
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = {k: v for k, v in want.items() if k in props}
skipped = sorted(set(want) - set(kw))
if skipped:
    print("INFO exporter has no option(s):", ", ".join(skipped))
t1 = time.time()
bpy.ops.export_scene.gltf(**kw)
print(f"INFO exported {out_glb} ({os.path.getsize(out_glb) / 1e6:.1f} MB) in {time.time() - t1:.1f}s")

if mat_json:
    used_mats = sorted({sl.material.name for o in bpy.data.objects if o.type == 'MESH' for sl in o.material_slots if sl.material})
    names = {o.name for o in bpy.data.objects if o.type in ('MESH', 'EMPTY')}
    mat_out = {k: v for k, v in params.items() if k in used_mats}
    if os.path.exists(mat_json):
        # one file serves every ship: add this ship's materials to what the earlier exports wrote
        # (the export scripts delete the file before the first ship)
        with open(mat_json, encoding="utf-8") as f:
            old = json.load(f)
        mat_out = {**old.get("materials", {}), **mat_out}
        names |= set(old.get("objects", []))
    with open(mat_json, "w", encoding="utf-8") as f:
        json.dump({"materials": dict(sorted(mat_out.items())), "objects": sorted(names)}, f, indent=1)
    print(f"INFO wrote {mat_json}: {len(mat_out)} materials, {len(names)} objects")
print(f"INFO total {time.time() - t0:.1f}s")
