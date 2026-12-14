# Sarissa-class ACS viewer, Godot edition

A Godot 4.7 project that shows both variants of the ship (standard and long-range) and exports to the
browser. It is a port of the three.js viewer in `../viz`: same models, same controls, same look.

## Run it

**Live:** https://kgsherman.github.io/sarissa/ (about 66 MB to load: 39.5 MB engine, 26.5 MB models and
code).

**Locally in the browser:** build the web export, then serve it:

```
sh viz_godot/tools/build_all.sh web
node viz_godot/tools/serve.mjs
```

and open http://localhost:8060/. It is a single-threaded build, so any static web server can host the
`build/web` folder as it is.

**On the desktop:** open `project.godot` in Godot 4.7.2 and press F5, or run
`godot --path viz_godot`.

## Controls

- Drag to orbit, right-drag (or Shift-drag, or two fingers) to pan, scroll or pinch to zoom toward the cursor.
- **Variant** switches between the two ships; the camera stays on the same part.
- **Radiators** folds and deploys them, by slider or by button (nine seconds). They glow only when deployed.
- **Main laser turret** rolls and nods the turret (any ship's pose controls appear here).
- The row of **views** at the bottom moves the camera to set positions.
- Click a part to see what it is.
- **Display** turns the exhaust, the Earth, contact shading and a slow orbit on or off.
- **Hide panels**, or the H key, clears the screen for a clean view.

The page address accepts start-up options, for example
`http://localhost:8060/?variant=long&view=Tanks&deploy=0&pose=Roll:250&bare=1`. The same options work on the desktop
after `--`. The list is at the top of `scripts/main.gd`.

## How it is put together

The renderer is Godot's Compatibility renderer (OpenGL 3 / WebGL 2), because that is the only one Godot
can use in a browser. The desktop build uses it too, so both look the same.

| Path | What it is |
|---|---|
| `main.tscn`, `scripts/main.gd` | The scene: sky, sun, camera, exhaust, and the wiring between panels and ship |
| `scripts/ship.gd` | One loaded ship: radiator animation, pose controls, part picking |
| `scripts/orbit_camera.gd` | Camera controls |
| `scripts/ui.gd` | The panels, built in code with a theme |
| `scripts/parts.gd` | Looks up the name and description shown when a part is clicked |
| `scripts/materials.gd` | Turns the Blender material parameters into Godot materials (used by the build) |
| `shaders/` | Surface shaders (paint and metal, foil, cloth, carbon, radiators, tiles, stripes, glass), the Earth sky, the exhaust |
| `materials/*.tres` | One material per Blender material. Generated, but they open in the editor for tuning |
| `ships/*.scn`, `ships/ships.json` | The ships and the manifest that describes them. Generated |
| `source/` | Blender's exports that the ships are built from (about 110 MB; safe to delete, the build recreates them) |
| `tools/` | Build script, ship builder, local web server, and the web export template |
| `build/web/` | The web export (not committed; `tools/build_all.sh web` makes it) |
| `THIRD_PARTY_LICENSES.txt` | Licence notices for Godot Engine and what it bundles; published with the site as `licenses.txt` |

The ship has no textures. Every connected piece of geometry carries one random number (in `UV.x`), and
the shaders compute per-plate variation, discolouration, foil crinkle, quilting, tile joints and the
radiator heat glow from the position on the surface.

Drawn as Blender exports it, the ship would be nearly 3,000 draw calls. `tools/build_ships.gd` regroups
it: parts that never move are merged into one mesh per material, parts that share a mesh become
MultiMeshes, and the nodes that the radiator animation drives are kept as a hidden skeleton. The comment
at the top of `scripts/ship.gd` describes the result. If you open a ship scene in the editor the
MultiMeshes look empty: their instances are filled in when the scene starts.

## Rebuilding

After a change to a ship (the saved `.blend` files in `../ships/<ship>/`), or to scripts and shaders:

```
sh viz_godot/tools/build_all.sh          # everything: Blender export, ship scenes, web export (about 20 s)
sh viz_godot/tools/build_all.sh ships    # Blender export and ship scenes only
sh viz_godot/tools/build_all.sh web      # web export only, after editing scripts or shaders
```

`sh viz_godot/tools/deploy_pages.sh` then publishes `build/web` to the `gh-pages` branch, which is what
GitHub Pages serves.

The scripts run `godot` and `blender` from the PATH; to point them at particular installs, set `GODOT`
and `BLENDER` or put the two assignments in `tools/local.env` (see the top of `tools/build_all.sh`).

`SHIPS="sarissa example_tender" sh viz_godot/tools/build_all.sh` shows more than one ship; the default is
the Sarissa alone. The viewer has no ship-specific code: names, variants, specifications, views, part
descriptions and pose controls come from `ships/ships.json`, the manifest gathered from the ship
definitions.

The Blender step uses `../tools/export_glb.py` with its `--godot` switch, which writes uncompressed
GLBs with the random number in the UVs (Godot's importer cannot read meshopt compression or custom
vertex attributes). Edits to `materials/*.tres` are overwritten by the `ships` step; lasting changes
belong in the ship's material definitions or in `scripts/materials.gd`.

### Web export template

Godot needs a template to export for the web. This project carries its own copy at
`tools/templates/web_nothreads_release.zip` (10 MB, from the official Godot 4.7.2 export templates), and
`export_presets.cfg` points at it, so nothing has to be installed. To export from the editor with other
settings, such as a debug build, install the full templates there with Editor > Manage Export Templates.

## Keeping the picture steady in motion

Procedural surfaces shimmer when the camera moves unless they are written with care. Three rules are
built in; keep to them when editing shaders (the same rules are in `../viz/src/materials.js`):

- The per-piece random number is a `flat` varying (`shaders/common.gdshaderinc`). Interpolated, it picks
  up rounding differences from pixel to pixel, and the hash turns those into speckle that changes on
  every frame.
- Every pattern is told how much surface a pixel covers and fades to its average before its detail gets
  finer than about two pixels (`keep()`, `fbm3()` and the comments in each shader).
- The clip planes and shadow range follow the camera in steps, not continuously
  (`_fit_frustums()` in `scripts/main.gd`), so the shadow maps are not redrawn at a new scale on every
  frame of a zoom.

To check after a change, capture frames a fraction of a pixel apart and compare them:
`--path viz_godot -- --view=Weapons --noui --jitter=8 --shots=<folder>`. Surfaces that differ between
the frames are the ones that shimmer; only outlines should.

## What is different from the three.js viewer

- Contact shading is Godot's own ambient occlusion, set to its top quality because this renderer's
  version is grainy below that. It still has a faint grain in dark corners that three.js's does not.
- The bloom is Godot's glow, so it differs a little in strength and radius.
- Coated glass uses a simple thin-film tint instead of three.js's iridescence model.
- Shadows use four cascades fitted to the view instead of one map fitted to the ship.
- When nothing moves, no frames are drawn (low-processor mode).

As in the three.js viewer, the surface finish is a real-time approximation of the Blender materials:
edge wear, scratches and corner grime from the stills are not reproduced.
