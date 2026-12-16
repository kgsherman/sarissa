# shipkit

The shared code for building ships in this project's design language: a mesh toolkit, a material
library, scene setup, a small framework for assembling a ship from parts, and the parts themselves.
`DESIGN_LANGUAGE.md` at the repository root says what a ship should look like and why; this file says
how the code is used.

Everything runs inside headless Blender 5.3, through the scripts in `tools/`.

## Conventions

- Metres. **+X toward the nose**, x = 0 at the aft end of the ship. **+Z dorsal.** Radiators lie in the
  XY plane; +Y is port.
- A **frame** is a 4x4 matrix. Mounting frames have +Z pointing out of the hull and +X toward the nose.
  `geo.radial_frame(phi, x, r)` makes one at clock angle `phi` (0 on the +Y side, 90° dorsal), station
  `x`, radius `r`.
- Object names matter: viewers describe a part by matching its name (`NOTES`), and animation and pose
  controls find nodes by name. Keep the prefixes the library uses (`MainRad_`, `PD_`, `PDLaser_`,
  `ThrusterPod_`, `CommDish_`, `RM_Tank_`).
- Every primitive added to a mesh is its own island. The materials give each island its own shade
  and wear, so build a plate, a bolt or a fitting as separate primitives, not as one merged shape.

## Defining a ship

A ship is one file, `ships/<key>/ship.py`. `ships/example_tender/ship.py` is a short one to copy;
`ships/sarissa/ship.py` is the full one; `ships/peltast/ship.py` is a shorter ship made of library parts
and two parts of its own. It must define:

| Name | What |
|---|---|
| `NAME`, `TAGLINE` | Shown in the viewers |
| `VARIANTS` | `{key: {"label": ..., "specs": [[name, value], ...], ...}}`. The first is the default. Extra keys are yours to use in `build` (Sarissa keeps `banks` there) |
| `COMMON_SPECS` | Specification rows shared by all variants |
| `build(variant, deploy, plume, **options)` | Returns a `Ship`. `deploy` is 0 (radiators stowed) to 1; `plume` asks for the exhaust |
| `OPTIONS` (optional) | Other build options and their defaults, settable with `--set` |
| `cameras(ship)` (optional) | `({name: (location, target, focal length)}, {name: fit margin})` for stills |
| `views(ship)` (optional) | Close-up views for the interactive viewers, `[{"name", "pos", "tgt"}]`, after the four whole-ship views every ship gets |
| `STILLS` (optional) | The sets of stills `tools/render_all.sh` makes |

```python
ship = Ship("Tender (example)", class_word="TENDER", hull_number="AOT-11", root_name="Tender")
ship.add(FusionEngine(plume=plume))
ship.add(ShadowShield())
ship.add(PowerModule())
ship.add(Spine(bays=4, panels=[2, 3, 4, 5], deploy=deploy))
ship.add(TankCluster(banks=3))
ship.add(ForwardBus(), gap=0.1)
units.pd_gun(ship, "PD_aft_dorsal", ship.mounts["PD_aft_dorsal"], az=radians(150), el=radians(35))
```

`ship.add(part, gap=0.0, x=None)` mounts a part with its aft face where the last one ended (plus
`gap`), or at station `x`. Parts publish mounting frames in `ship.mounts`; `units.*` put a unit on a
frame. Every `Part` also takes `scale` (a larger or smaller unit of the same family) and `tag` (a
suffix for its object names, needed for the second copy of a part in one ship).

**Scaling is geometric only.** A part at `scale=1/3` is the same drawing a third of the size: its
stencils still state the full-size figures (the tank section is the exception: it stencils its real
volume), its `NOTES` describe the full-size unit (subclass the part and replace `NOTES`), and things that do not shrink in reality do (bolt heads, grapple fixtures, shield
thickness). Units put on a mount that a scaled part publishes come out at that scale; give
`units.*` a frame of your own for a full-size one.

## The parts

These are the fusion line ships' hardware (`DESIGN_LANGUAGE.md` section 2). A ship of another family,
a chemical stage for example, uses the same framework, toolkit and materials and writes its own
parts; the units and `single_tank` go on any frame.

Lengths are along the axis. "Expects" is what the part assumes about its neighbours.

| Part | Module | Length | Parameters | Publishes | Expects |
|---|---|---|---|---|---|
| `FusionEngine` | `parts/engine.py` | 19 m | `plume` | the shadow cone's apex | first in the stack |
| `ShadowShield` | `parts/shield.py` | 2 m | | the shadow cone | an engine directly aft |
| `PowerModule` | `parts/power.py` | 9.5 m | | `PD_aft_dorsal`, `PD_aft_ventral` | a shield aft |
| `Spine` | `parts/spine.py` | 4.8 m × `bays` | `bays`, `panels` (per bay; 0 = none), `deploy`, `servicer` | `ThrusterPod_Aft1..4` | a power module aft (its coolant headers reach 5.6 m back) |
| `TankCluster` | `parts/tanks.py` | 33.8 m with 2 banks, ±15.45 m each | `banks` (1 or more) | `PDLaser_1..4`, `CommDish_Dorsal`, `CommDish_Ventral`, `ThrusterPod_Fwd1..4` | a spine truss aft (its adapter picks up the four corners). One per ship |
| `WeaponsModule` | `parts/weapons.py` | 13 m | `deploy` | `PD_fwd_dorsal`, `PD_fwd_ventral` | leave a 0.1 m gap after a tank cluster |
| `ForwardBus` | `parts/bus.py` | 8 m | | | an octagonal module or the tank bulkhead aft; a turret or cap forward |
| `LaserTurret` | `parts/turret.py` | 7.4 m | `roll`, `nod` (radians) | roll and nod as viewer controls | a forward bus aft |

One tank on its own (`parts/tanks.py`): `tanks.single_tank(root, clock_deg, radius, xa, xb, num, class_word)`
places the library's 69 m³ tank anywhere, outside a cluster (the Peltast carries two on its fuselage).

Units, mounted on any frame (`parts/units.py`): `units.pd_gun(ship, name, frame, az, el)`,
`units.pd_laser(ship, name, frame, az, el)`, `units.rcs_pod(ship, name, frame)`,
`units.dish(ship, name, frame, az, el)`.

Folding radiators on their own (`parts/radiators.py`): `make_hot_panel(wx, ly)`,
`make_white_panel(wx, ly)`, `make_arm(length)` and `build_array(root, name, frame, n, panel, arm, wx,
ly, bay_half_h, deploy, anim=ship.anim, hot=...)`, for a radiator bay anywhere. `door_swing` and
`roof_label` are for a bay let into a hull, where the doors cannot fold right back and the roof is
out of sight (`ships/peltast/archive/ship_scaled_one_bank.py` does this).

**What is and is not adjustable.** The spine, its radiators and the tank section take real
dimensions. The engine, shield, power module, weapons module, bus and turret are fixed units: each
is drawn at one size, with hundreds of dimensions, and can be placed anywhere, repeated or scaled
as a whole, but not, say, lengthened by two metres. A ship that needs a different version of one of
those needs a new part.

## Writing a part

A part is a subclass of `shipkit.ship.Part` (see `NoseCap` in `ships/example_tender/ship.py` for a
small one):

```python
class NoseCap(Part):
    NAME = "NoseCap"              # also the prefix of its object names
    X0 = X_BUS[1]                 # the station its aft face was drawn at
    LENGTH = 0.9
    NOTES = [[r"^NoseCap", "Nose cap", "Armoured cap with a berthing ring and a grapple fixture"]]

    def build(self, ship, mount):
        mb = MB("NoseCap")
        mb.lathe([...], mat='paint_grey', segs=72)
        ...
        mb.build(parent=mount)
```

- **Draw it at whatever station is convenient and say which** (`X0`). `Ship.add` hangs the part from
  `mount`, an empty that carries it to its real place, so the code never needs to know where that is.
  Parent everything you make to `mount` (or to something that is).
- **Convert to ship coordinates only when publishing**: `ship.mounts[name] = self.frame(local_frame)`,
  `self.station(x)`.
- **Declare what must stay in the reactor's shadow**: `ship.must_shadow(label, self.station(x), radius)`
  for the widest points. On a ship with no reactor (no `FusionEngine`) there is no cone and the build
  reports nothing.
- **Things that fold** append `(objects, pose)` to `ship.anim`, where `pose(d)` sets them for
  deployment `d` from 0 to 1. `radiators.build_array` does this for you.
- **Things a viewer can turn** append a control to `ship.controls` (see `parts/turret.py`).
- **Describe it**: `NOTES` rows are `[name pattern, title, description]`; the first match wins, so
  put specific patterns before general ones.
- A part used by one ship can live in that ship's file. Move it to `shipkit/parts/` when a second
  ship wants it.

`parts/ref.py` holds the stations and radii the library parts were drawn against.

## The toolkit (`geo.py`)

`MB(name)` collects primitives into one mesh object; `mb.build(parent=...)` creates it. `mb.push(frame)`
and `mb.pop()` set the frame the next primitives are placed in. Every primitive takes `mat=`, a name
from the material library.

| Kind | Methods |
|---|---|
| Solids | `box`, `cyl`, `cylx` (along X between two stations), `rod` (between two points), `sphere`, `torus`, `prism` (extruded polygon), `quad` |
| Revolved | `lathe` (an (x, r) profile round X), `ring` (rectangular-section ring) |
| Pipes | `tube` (along a polyline, with filleted corners), `ring_arc` (round the hull), `helix_x` |
| Armour | `plates_on_quad` (grid of plates on a flat face), `curved_plates` (on a cylinder or cone), `sphere_patches` |
| Structure | `truss_square`, `strut` (tube with end fittings) |
| Pipework | `flange`, `bellows`, `bands`, `valve`, `clamp` |
| Fasteners | `bolt_circle`, `bolts_rect` |
| Equipment | `equip` (avionics box with feet, lid and connectors), `hatch`, `grapple`, `light` |
| Lettering | `text` (stencilled text merged into the mesh, optionally bent round a cylinder) |

Module functions: `T`, `RX`, `RY`, `RZ`, `S` (transforms), `polar(r, phi, x)`, `radial_frame(phi, x, r)`,
`align_z`, `fillet_path`, `empty`, `instance` (a copy sharing mesh data), `text_decal` (lettering as its
own object).

## Materials (`mats.py`)

`mats.M(name)` returns a material from the registry `mats.REG`; the toolkit calls it for you.
`DESIGN_LANGUAGE.md` section 4 lists the finishes and what each is for. To add one, add an entry to
`REG` using one of the factories (`L` for layered paint and metal, `_mli`, `_cloth`, `_carbon`, `_hot`,
`_tile`, `_stripes`, `_stencil`, `_flat`, `_glass`, `_mirror`). The viewers rebuild each material from
the factory's parameters, so a new entry appears there without further work; a new *kind* of
material would need a shader in both viewers.

## Tools

| Command | Does |
|---|---|
| `sh tools/run.sh build.py --ship <key> [--variant v] [--deploy f] [--cams a,b] [--save auto]` | Builds a ship; optionally renders stills and saves `ships/<key>/<key>_<variant>.blend` with its manifest (`.json`). All options are listed at the top of `tools/build.py` |
| `sh tools/render_all.sh <key> [set\|all] [variant]` | Final stills and the saved `.blend` |
| `blender ... <file.blend> --python tools/fingerprint.py -- out.json`, then `python tools/fingerprint.py --compare a.json b.json` | Proves two builds are the same, object by object. Run it before and after changing the kit |
| `blender ... <file.blend> --python tools/check_blend.py -- <folder>` | Renders three frames of the fold animation from a saved file |
| `sh viz/tools/export_all.sh [ships]`, `SHIPS="..." sh viz_godot/tools/build_all.sh` | Export saved ships to the viewers. The manifests tell the viewers everything else |

## After changing the kit

Every saved ship must still come out the same unless you meant to change it. For the Sarissa:

```
blender --background --factory-startup ships/sarissa/sarissa_standard.blend --python tools/fingerprint.py -- before.json
sh tools/run.sh build.py --ship sarissa --variant standard --earth 1 --plume 1 --animate 120 --save auto
blender --background --factory-startup ships/sarissa/sarissa_standard.blend --python tools/fingerprint.py -- after.json
python tools/fingerprint.py --compare before.json after.json
```

and the same for `--variant long` and for `--ship peltast`. To check without touching the committed
files, give `--save` a path outside the repository and fingerprint that. Then rebuild the example
tender, which exercises the parts in a different arrangement.
