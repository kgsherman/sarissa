# Sarissa-class ACS

A realistic near-future uncrewed warship, modelled procedurally in Blender and shown in an interactive
viewer.

**[Open the viewer](https://kgsherman.github.io/sarissa/)** (needs WebGL 2; about 66 MB to load)

![The Sarissa-class in cruise configuration, radiators deployed](images/cruise_front.jpg)

The design allows itself one piece of future technology: fusion power and a fusion rocket. Everything
else follows from physics and from current or near-future engineering. The ship carries no crew. It has
a full-sphere laser turret on the nose, point-defence guns and lasers, missile batteries, and radiators
that fold away behind armour, with heat sinks to run on, when it expects to be shot at.

| | |
|---|---|
| ![Seen from astern](images/cruise_rear.jpg) | ![Combat configuration, radiators stowed](images/combat_stowed.jpg) |
| ![Weapons module and forward bus](images/weapons.jpg) | ![Reaction-mass tanks](images/tanks.jpg) |

## Two variants

The same generator builds both; the long-range ship has a third bank of hydrogen tanks.

| | Standard | Long-range |
|---|---|---|
| Length | 125.9 m | 141.4 m |
| Hydrogen tanks | 14 × 69 m³ | 21 × 69 m³ |
| Hydrogen | 68 t | 103 t |
| Loaded mass | about 545 t | about 590 t |
| Cruise Δv | about 13 km/s | about 19 km/s |

Both: 8.7 m diameter, 28 m radiator span, 750 MW D–He3 fusion engine, 3 MW main laser with a 3 m
aperture, 64 cold-ejected missiles, four point-defence guns and four point-defence lasers. The mass and
Δv figures are first-order estimates; the reasoning is in the design documents.

![The two variants at the same scale](images/variants_side.jpg)

## What is here

| Folder | What it is |
|---|---|
| `warship_detailed/` | The ship: Python scripts that build it in Blender 5.3, the design document (`DESIGN.md`: rationale, numbers, sources), and the two saved `.blend` files |
| `warship/` | The first, simpler version of the ship, kept for reference |
| `viz_godot/` | The viewer as a Godot 4.7 project. Its web export is the live site |
| `viz/` | The same viewer in three.js |
| `images/` | A few stills |

The full sets of rendered stills (about 680 MB) are not in the repository. The render scripts
regenerate them.

## Rebuilding

- **The ship and its stills:** `warship_detailed/DESIGN.md`, section 7, lists the scripts.
  `sh warship_detailed/scripts/render_all.sh all 2` builds and renders the standard ship, `all 3` the
  long-range one. Needs Blender 5.3.
- **The Godot viewer and the site:** `sh viz_godot/tools/build_all.sh` re-exports the models and rebuilds
  the web export; `sh viz_godot/tools/deploy_pages.sh` publishes it. See `viz_godot/README.md`.
- **The three.js viewer:** `npm install` and `npm run dev` in `viz/`. See `viz/README.md`.

## Third-party software

The live site is built with [Godot Engine](https://godotengine.org) (MIT licence) and includes the
engine; its notices are in `viz_godot/THIRD_PARTY_LICENSES.txt` and are published with the site as
[`licenses.txt`](https://kgsherman.github.io/sarissa/licenses.txt). `viz_godot/tools/templates` holds
Godot's official web export template, unmodified. The three.js viewer uses
[three.js](https://threejs.org) (MIT licence), installed through npm.
