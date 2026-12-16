"""Builds a ship from its definition in ships/<ship>/ship.py, and optionally renders and saves it.

blender --background --factory-startup --python tools/build.py -- --ship NAME [options]
  --variant NAME    one of the ship's VARIANTS (default: the first)
  --deploy F        radiator deployment 0..1 (default 1)
  --set k=v,k=v     other build options the ship defines (its OPTIONS), e.g. turret_roll=250
  --animate N       key a stowed-to-deployed animation over N frames
  --save PATH       save a .blend; "auto" saves ships/<ship>/<ship>_<variant>.blend. A manifest
                    (<same name>.json: specs, stations, views, part descriptions) is written beside it
                    for the viewers.
  --cams a,b,c      cameras to render (default: none); --res WxH, --samples N, --out DIR, --tag NAME
  --earth 1         Earth backdrop instead of black;  --plume F  exhaust brightness (0 = engine off)
  --exposure F, --glow F, --bloom F, --look NAME
"""
import sys, os, time, json, importlib.util

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector

from shipkit import geo, mats, scene as sc
from shipkit.ship import DEFAULT_VIEWS


def arg(name, default=None, cast=str):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if name in argv:
        return cast(argv[argv.index(name) + 1])
    return default


def load_ship(key):
    path = os.path.join(ROOT, "ships", key, "ship.py")
    spec = importlib.util.spec_from_file_location(f"ships.{key}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship_key = arg("--ship")
if not ship_key:
    raise SystemExit("--ship NAME is required (a folder under ships/)")
definition = load_ship(ship_key)
variant = arg("--variant", next(iter(definition.VARIANTS)))
deploy = arg("--deploy", 1.0, float)
cams = [c for c in arg("--cams", "").split(",") if c]
res = tuple(int(v) for v in arg("--res", "1600x900").split("x"))
samples = arg("--samples", 96, int)
out_dir = arg("--out", os.path.join(ROOT, "ships", ship_key, "renders", "wip"))
tag = arg("--tag", "")
save = arg("--save", None)
if save == "auto":
    save = os.path.join(ROOT, "ships", ship_key, f"{ship_key}_{variant}.blend")
exposure = arg("--exposure", 0.0, float)
glow = arg("--glow", 1.25, float)
plume = arg("--plume", 0.0, float)
earth = arg("--earth", 0, int)
bloom = arg("--bloom", 0.22, float)
look = arg("--look", "AgX - Medium High Contrast")
animate = arg("--animate", 0, int)
options = dict(getattr(definition, "OPTIONS", {}))
for pair in [p for p in arg("--set", "").split(",") if p]:
    k, v = pair.split("=", 1)
    if k not in options:
        raise SystemExit(f"{ship_key} has no build option '{k}' (it has: {', '.join(options) or 'none'})")
    options[k] = type(options[k])(v)

t0 = time.time()
s = sc.reset()
mats.GLOW = glow if deploy > 0.7 else 0.0
mats.PLUME = plume
sc.setup_render(s, samples=samples, res=res, exposure=exposure, look=look)
SUN_DIR = Vector((-0.45, 0.55, -0.70))            # direction the sunlight travels
SUN_E = 5.5
if earth:
    sc.setup_world_earth(s, SUN_DIR, SUN_E)
else:
    sc.setup_world(s, stars=0.0)
if bloom > 0:
    sc.setup_compositor(s, bloom=bloom)

ship = definition.build(variant=variant, deploy=deploy, plume=plume > 0, **options)

bad = ship.shadow_report()
if ship.plasma_x is None:
    print("INFO shadow-cone check: no reactor aboard, nothing to check")
else:
    print(f"INFO shadow-cone check: {len(ship._in_shadow) - len(bad)}/{len(ship._in_shadow)} points inside"
          + ("".join(f"\n  OUTSIDE: {l} at x={x:.1f} m reaches r={r:.2f} m, cone allows {a:.2f} m" for l, x, r, a in bad)))
print(f"INFO built in {time.time() - t0:.1f}s, objects={len(bpy.data.objects)}, "
      f"faces={sum(len(m.polygons) for m in bpy.data.meshes)}")
pts = ship.points()
if pts:
    bx = [p.x for p in pts]
    print(f"INFO ship bounds x {min(bx):.2f} .. {max(bx):.2f} m (length {max(bx) - min(bx):.2f} m), variant={variant}")
print("INFO stations: " + ", ".join(f"{n} {a:g}-{b:g}" for n, a, b in ship.stations()))

# ---- lighting and cameras -------------------------------------------------------------------------------
sc.add_sun("Sun", SUN_DIR, SUN_E)
if not earth:
    sc.add_sun("Earthshine", (0.25, -0.35, 0.9), 0.42, color=(0.55, 0.72, 1.0), angle_deg=130)
os.makedirs(out_dir, exist_ok=True)
cam_table, fit = definition.cameras(ship) if hasattr(definition, "cameras") else ({}, {})
if not cam_table and pts:
    # a ship that defines no cameras gets four that frame it whole
    cx = (min(bx) + max(bx)) / 2
    cam_table = {"hero_front": ((cx + 130, -96, 48), (cx, 0, -3), 78), "hero_rear": ((cx - 120, -84, 40), (cx, 0, -2), 64),
                 "side": ((cx, -330, 0), (cx, 0, 0), 92), "top": ((cx, 0, 330), (cx, 0, 0), 92)}
    fit = {"hero_front": 0.05, "hero_rear": 0.05, "side": 0.04, "top": 0.04}
unknown = [c for c in cams if c not in cam_table]
if unknown:
    raise SystemExit(f"no camera called {', '.join(unknown)}; this ship has: {', '.join(cam_table)}")
cam_objs = {}
for name, (loc, tgt, lens) in cam_table.items():
    cam_objs[name] = sc.add_camera("Cam_" + name, loc, tgt, lens=lens)
    if name in fit:
        sc.frame_camera(cam_objs[name], pts, res[0] / res[1], margin=fit[name])
hero = getattr(definition, "HERO", None)
s.camera = cam_objs.get(hero) or next(iter(cam_objs.values()), None)

if animate and ship.anim:
    n_objs, n_keys = ship.keyframe(s, animate, deploy, glow)
    print(f"INFO animated {n_objs} objects over {animate} frames ({n_keys} keys)")

if save:
    # A .blend remembers the folder its file browser last showed, which is the home folder of whoever
    # built it. Point it at the file's own folder instead, so the saved file carries no local paths.
    for _screen in bpy.data.screens:
        for _area in _screen.areas:
            for _space in _area.spaces:
                if _space.type == 'FILE_BROWSER' and getattr(_space, "params", None) is not None:
                    _space.params.directory = b"x" * 1000      # overwrite the whole buffer, then
                    _space.params.directory = b"//"            # leave it pointing beside the file
    os.makedirs(os.path.dirname(os.path.abspath(save)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
    print("SAVED", save)
    v = definition.VARIANTS[variant]
    manifest = {
        "ship": ship_key, "name": ship.name, "tagline": getattr(definition, "TAGLINE", ""),
        "variant": variant, "label": v.get("label", variant),
        "specs": v.get("specs", []), "common_specs": getattr(definition, "COMMON_SPECS", []),
        "length": round(max(bx) - min(bx), 2) if pts else 0.0,
        "bounds": [[round(min(p[i] for p in pts), 3) for i in range(3)], [round(max(p[i] for p in pts), 3) for i in range(3)]] if pts else None,
        "stations": ship.stations(),
        "views": DEFAULT_VIEWS + (definition.views(ship) if hasattr(definition, "views") else []),
        "notes": ship.notes(), "controls": ship.controls, "folds": bool(ship.anim),
    }
    with open(os.path.splitext(os.path.abspath(save))[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)

for name in cams:
    path = os.path.abspath(os.path.join(out_dir, f"{(tag + '_') if tag else ''}{name}.png"))
    t1 = time.time()
    sc.render(s, cam_objs[name], path)
    print(f"INFO {name} rendered in {time.time() - t1:.1f}s")
