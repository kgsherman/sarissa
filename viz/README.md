# Sarissa-class ACS viewer

A three.js app for looking at the two detailed ship models in a browser: the standard ship (two tank
banks, 125.9 m) and the long-range ship (three banks, 141.4 m).

## Run it

```
cd viz
npm install        # first time only
npm run dev        # then open http://localhost:5173
```

`npm run build` writes a static site to `dist/` that can be served from any folder or host.
It needs a browser with WebGL 2; any current desktop browser will do.

## What you can do

- **Orbit, pan, zoom**: drag, right-drag, scroll (zoom goes toward the cursor).
- **Variant**: switch between Standard and Long-range; the camera stays on the same part of the ship.
- **Radiators**: fold or deploy them with the button (nine seconds) or the slider. The heat glow comes on
  over the last 30% of deployment, as in the Blender animation.
- **Main laser turret**: roll and nod sliders.
- **Views**: ten camera presets along the bottom.
- **Identify**: click any part for its name and a one-line description.
- **Display**: engine exhaust, Earth, contact shading, slow orbit.
- **Hide panels**: the button at the top, or press H, for an unobstructed view.

## How it relates to the Blender model

The geometry, object hierarchy and radiator animation are exported straight from the saved `.blend`
files, so the shapes are exact. The look is an approximation. The Cycles materials are procedural node
trees, which glTF cannot carry, so `src/materials.js` rebuilds a real-time version of each one from the
same parameters (`public/models/materials.json`): per-plate variation and tinting, discoloured patches,
rolled-sheet banding, crinkled foil, quilted fabric, tile joints, hazard stripes and the radiator's
heat-pipe glow. Edge wear, pitting, scratches and corner grime from the stills are not reproduced.
Lighting is the same sun direction and strength as the stills, with earthshine from the same procedural
Earth (ported to GLSL in `src/sky.js`), shadow mapping and screen-space contact shading in place of path
tracing.

## Updating the models

After changing a ship and re-saving its `.blend` (`sh tools/render_all.sh <ship>`, or `tools/build.py --save auto`):

```
sh viz/tools/export_all.sh              # the Sarissa
sh viz/tools/export_all.sh sarissa example_tender   # or any list of ships
```

This needs Blender 5.3 at its default Windows path (or `BLENDER`). For every saved variant of each ship
it writes a GLB to `public/models/`, plus `materials.json` and `ships.json`. `ships.json` is the
manifest: names, variants, specifications, camera views, part descriptions and pose controls, gathered
from the ship definitions by `tools/viewer_manifest.py`. The viewer has no ship-specific code; a new
ship appears by being exported. Each material in the GLB files carries a
plain base colour, metalness and roughness, so they also open in other glTF viewers that can read
meshopt compression. Godot 4.7 cannot: the Godot viewer in `../viz_godot` gets its own uncompressed
export from the same script (`tools/export_glb.py`), with the `--godot` switch.

Two details of the export that matter:
- every mesh gets an `_ISLAND` vertex attribute, one random number per connected piece, which is what lets
  each plate and bolt differ without textures or UVs;
- Blender's meshopt compression keeps only 12 bits of each coordinate by default, which moves vertices by
  centimetres on a ship this long and makes stand-off lettering sink into the hull. The export script
  raises that to 24 bits.

## Keeping the picture steady in motion

Procedural surfaces shimmer when the camera moves unless they are written with care. Three rules are
built in; keep to them when editing `src/materials.js` or `fitFrustums()` in `src/main.js`:

- The per-piece random number (`vRnd`) is a `flat` varying. Interpolated, it picks up rounding
  differences from pixel to pixel, and the hash turns those into speckle that changes on every frame.
- Every pattern is told how much surface a pixel covers (`sFoot`) and fades to its average before its
  detail gets finer than about two pixels (`sKeep`, `sFbm`).
- The shadow map changes size in steps and its centre moves by whole texels, so shadow edges do not
  crawl while the camera moves.

## Files

| File | What it is |
|---|---|
| `index.html`, `src/style.css` | Page and control panels |
| `src/main.js` | Scene, sun, camera, views, post-processing, controls |
| `src/ship.js` | Loads a GLB and regroups about 2,800 mesh primitives into about 350 draw calls (merged static parts, instanced repeats), drives the animation and the turret, resolves clicks to part names |
| `src/materials.js` | Real-time versions of the ship's materials |
| `src/sky.js` | Procedural Earth backdrop and the environment light baked from it |
| `src/parts.js` | Looks up a part's name and description in the manifest |
| `src/panels.js` | Builds the ship-dependent parts of the panels from the manifest |
| `tools/export_all.sh` | Exports ships with `../tools/export_glb.py` and writes the manifest |
| `vite.config.js` | Dev server, plus a dev-only `/__shot` endpoint: `await sarissa.shot('name')` in the console saves the current frame to `shots/name.png` |
