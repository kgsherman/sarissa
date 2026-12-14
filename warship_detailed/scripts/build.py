"""Builds the Sarissa-class ACS and renders it.

blender --background --factory-startup --python build.py -- [options]
  --deploy F        radiator deployment 0..1 (default 1)
  --cams a,b,c      camera names to render (default: none)
  --res WxH         resolution (default 1600x900)
  --samples N       Cycles samples (default 96)
  --out DIR         render output folder
  --tag NAME        suffix for render file names
  --save PATH       save a .blend
  --parts LIST      aft,fwd (default both)
  --exposure F
  --banks N         tank banks: 2 (default, fourteen tanks) or 3 (twenty-one tanks, ship 15.45 m longer)
"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from math import radians
from mathutils import Vector

from shipgen import geo, mats, scene as sc


def arg(name, default=None, cast=str):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if name in argv:
        return cast(argv[argv.index(name) + 1])
    return default


deploy = arg("--deploy", 1.0, float)
cams = [c for c in arg("--cams", "").split(",") if c]
res = tuple(int(v) for v in arg("--res", "1600x900").split("x"))
samples = arg("--samples", 96, int)
out_dir = arg("--out", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "renders", "wip"))
tag = arg("--tag", "")
save = arg("--save", None)
parts = arg("--parts", "aft,fwd").split(",")
exposure = arg("--exposure", 0.0, float)
glow = arg("--glow", 1.25, float)
turret_roll = arg("--roll", 104.0, float)
turret_nod = arg("--nod", 43.0, float)

plume = arg("--plume", 0.0, float)
earth = arg("--earth", 0, int)
bloom = arg("--bloom", 0.22, float)
look = arg("--look", "AgX - Medium High Contrast")
detail = arg("--detail", 1, int)
animate = arg("--animate", 0, int)      # number of frames for a stowed -> deployed animation (0 = static)
banks = arg("--banks", 2, int)          # tank banks of seven; 3 lengthens the ship by 15.45 m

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

root = geo.empty("Sarissa_ACS", size=2.0)
mounts = {}

if "aft" in parts:
    from shipgen import aft
    aft.build_engine(root)
    aft.build_shield(root)
    mounts.update(aft.build_power_module(root))
    aft.build_spine(root)
    info = aft.build_main_radiators(root, deploy=deploy)
    bad = [i for i in info if i[1] > i[2]]
    print(f"INFO radiator shadow-cone check: {len(info) - len(bad)}/{len(info)} bays inside" + (f", OUTSIDE: {bad}" if bad else ""))
    if plume > 0:
        aft.build_plume(root)

if "fwd" in parts:
    from shipgen import fwd, tanks2
    tanks2.configure(banks)
    if detail:
        from shipgen import detail_fwd
        detail_fwd.install(fwd)
    fwd.build_all(root, mounts, deploy=deploy, turret_roll=radians(turret_roll), turret_nod=radians(turret_nod))

# ---- detail pass ------------------------------------------------------------------
if detail:
    t_d = time.time()
    if "aft" in parts:
        from shipgen import detail_aft
        detail_aft.engine(root)
        detail_aft.nozzle(root)
        detail_aft.shield(root)
        detail_aft.power(root)
        detail_aft.spine(root)
    if "fwd" in parts:
        detail_fwd.all(fwd.FWD_ROOT)
    if "aft" in parts:
        detail_aft.bays(root)
    print(f"INFO detail pass {time.time() - t_d:.1f}s")

print(f"INFO built in {time.time() - t0:.1f}s, objects={len(bpy.data.objects)}, "
      f"faces={sum(len(m.polygons) for m in bpy.data.meshes)}")

# ---- lighting -------------------------------------------------------------------
sc.add_sun("Sun", SUN_DIR, SUN_E)
if not earth:
    sc.add_sun("Earthshine", (0.25, -0.35, 0.9), 0.42, color=(0.55, 0.72, 1.0), angle_deg=130)

# ---- cameras ----------------------------------------------------------------------
CAMS = {
    # name: (location, target, focal length)
    "hero_front": ((196, -96, 48), (67, 0, -3), 78),
    "hero_rear":  ((-66, -84, 40), (54, 0, -2), 64),
    "side":       ((63, -330, 0), (63, 0, 0), 92),
    "top":        ((63, 0, 330), (63, 0, 0), 92),
    "engine":     ((-16, -22, 10), (9, 0, 0), 50),
    "power":      ((14, -24, 13), (27, 0, 0), 50),
    "spine":      ((30, -42, 26), (47, 0, 0), 50),
    "radiators":  ((33, -34, 9), (46, -4, 0), 40),
    "weapons":    ((126, -24, 15), (104, 0, 0), 50),
    "turret":     ((138, -14, 7), (122.5, 0, 0), 50),
    "turret2":    ((134, -8, 12), (123, 0, 0), 45),
    "tanks":      ((70, -40, 14), (83, 0, 0), 50),
    "nose_on":    ((250, -18, 14), (63, 0, 0), 150),
    "combat":     ((178, -70, -34), (70, 0, 0), 85),
    # detail-pass close-ups
    "d_coils":    ((9.5, -7.5, 4.5), (13.0, 0, 0.6), 35),
    "d_nozzle":   ((-3.5, -8.5, 5.5), (5.0, 0, 0.5), 35),
    "d_shield":   ((25.5, -9.0, 6.0), (21.5, 0, 0.5), 35),
    "d_drums":    ((33.0, -9.5, 7.5), (27.0, 0, 0.8), 35),
    "d_spine":    ((49.5, -6.5, 6.0), (55.0, 0, 1.2), 35),
    "d_bay":      ((38.0, -9.0, 4.0), (40.5, -2.0, 0.3), 35),
    "d_dome":     ((60.5, -13.5, 7.5), (70.0, -1.8, 0.8), 35),
    "d_inter":    ((75.5, -13.5, 8.5), (82.3, -2.2, 1.8), 35),
    "d_battery":  ((108.5, -9.5, 9.0), (103.5, -2.0, 2.5), 35),
    "d_dorsal":   ((112.0, -7.0, 10.5), (105.5, 0, 4.2), 35),
    "d_bus":      ((122.0, -10.0, 7.5), (114.5, -1.5, 1.5), 35),
    "d_turret":   ((130.5, -8.5, 6.5), (123.0, 0, 0.5), 35),
    "d_gun":      ((112.8, -4.2, 7.6), (109.4, 0, 4.9), 35),
    "d_pod":      ((101.5, -9.5, 8.2), (97.6, -3.8, 3.8), 35),
    "d_dish":     ((77.0, -6.5, 11.5), (82.3, 1.2, 6.8), 35),
    "d_tanks":    ((62.0, -16.5, 8.5), (73.5, -1.8, 0.4), 35),
    "d_tank2":    ((101.0, -15.0, 7.0), (90.5, -2.6, 0.4), 35),
    "d_gun2":     ((106.0, 5.5, 7.2), (109.3, 0, 4.9), 35),
    # fixed-scale views for comparing the two-bank and three-bank ships (not auto-framed)
    "side_cmp":   ((71, -330, 0), (71, 0, 0), 78),
    "top_cmp":    ((71, 0, 330), (71, 0, 0), 78),
}
FIT = {"hero_front": 0.05, "hero_rear": 0.05, "side": 0.04, "top": 0.04, "nose_on": 0.08, "combat": 0.05}
# A longer tank section (--banks 3) moves everything ahead of it by DX. Cameras that look at the forward
# end move with it; the ones that frame the whole ship move half as far or with the nose.
DX = 0.0
if "fwd" in parts:
    DX = tanks2.DX
    f2, fl = tanks2._mid(tanks2.MID_FRAMES[0]), tanks2._mid(tanks2.MID_FRAMES[-1])
    CAMS["d_inter2"] = tuple(tuple(v + (fl - 82.275 if i == 0 else 0.0) for i, v in enumerate(p)) for p in CAMS["d_inter"][:2]) + (35,)
    CAMS["d_bank"] = ((f2 + 9.0, -17.0, 9.5), (f2 + 0.5, -2.0, 0.6), 30)       # along the section, over a mid frame
CAM_SHIFT = {n: 1.0 for n in ("weapons", "turret", "turret2", "d_battery", "d_dorsal", "d_bus", "d_turret", "d_gun",
                              "d_gun2", "d_pod", "d_tank2", "hero_front", "nose_on", "combat")}
CAM_SHIFT.update({"side": 0.5, "top": 0.5, "tanks": 0.5})
for name, f in CAM_SHIFT.items():
    loc, tgt, lens = CAMS[name]
    CAMS[name] = ((loc[0] + f * DX, loc[1], loc[2]), (tgt[0] + f * DX, tgt[1], tgt[2]), lens)
os.makedirs(out_dir, exist_ok=True)
bpy.context.view_layer.update()
ship_pts = []
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in ("ExhaustPlume", "PlasmaCore"):
        ship_pts.extend(o.matrix_world @ Vector(c) for c in o.bound_box)
if ship_pts:
    bx = [p.x for p in ship_pts]
    print(f"INFO ship bounds x {min(bx):.2f} .. {max(bx):.2f} m (length {max(bx) - min(bx):.2f} m), banks={banks}, DX={DX:.2f}")
cam_objs = {}
for name, (loc, tgt, lens) in CAMS.items():
    cam_objs[name] = sc.add_camera("Cam_" + name, loc, tgt, lens=lens)
    if name in FIT:
        sc.frame_camera(cam_objs[name], ship_pts, res[0] / res[1], margin=FIT[name])
s.camera = cam_objs["hero_front"]

if animate and "aft" in parts:
    from shipgen import aft as _aft
    s.frame_start, s.frame_end = 1, animate
    keys = sorted(set([1, animate] + list(range(1, animate + 1, max(1, animate // 24)))))
    for fr in keys:
        d = (fr - 1) / (animate - 1)
        for objs, pose in _aft.ANIM:
            pose(d)
            for o in objs:
                o.keyframe_insert("location", frame=fr)
                o.keyframe_insert("rotation_euler", frame=fr)
        g = max(0.0, min(1.0, (d - 0.7) / 0.3)) * glow
        for nt, node in mats.GLOW_NODES:
            node.outputs[0].default_value = g
            node.outputs[0].keyframe_insert("default_value", frame=fr)
    s.frame_set(animate if deploy > 0.5 else 1)
    print(f"INFO animated {sum(len(o) for o, _ in _aft.ANIM)} objects over {animate} frames ({len(keys)} keys)")

if save:
    # A .blend remembers the folder its file browser last showed, which is the home folder of whoever
    # built it. Point it at the file's own folder instead, so the saved file carries no local paths.
    for _screen in bpy.data.screens:
        for _area in _screen.areas:
            for _space in _area.spaces:
                if _space.type == 'FILE_BROWSER' and getattr(_space, "params", None) is not None:
                    _space.params.directory = b"x" * 1000      # overwrite the whole buffer, then
                    _space.params.directory = b"//"            # leave it pointing beside the file
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save))
    print("SAVED", save)

for name in cams:
    path = os.path.abspath(os.path.join(out_dir, f"{(tag + '_') if tag else ''}{name}.png"))
    t1 = time.time()
    sc.render(s, cam_objs[name], path)
    print(f"INFO {name} rendered in {time.time() - t1:.1f}s")
