# Working in this repository

This project designs realistic near-future spacecraft and builds them procedurally in Blender, with
interactive viewers. It holds one finished ship, the Sarissa-class ACS, a second in progress (the Peltast, a
communications and electronic-warfare ship in `ships/peltast/`), and the kit to design more in the
same language.

## Read first

1. `DESIGN_LANGUAGE.md`: the rules, in three layers: what holds for every ship, what depends on the
   ship (a reactor, a crew, a chemical engine), and what belongs to one family of ships. Read it
   before designing anything.
2. `shipkit/README.md`: how the code is used (ship definitions, parts, toolkit, tools).
3. `ships/sarissa/DESIGN.md`: one ship worked through, with numbers and sources.
4. `ships/example_tender/ship.py`: the shortest complete ship definition, to copy.

## Layout

| Path | What |
|---|---|
| `shipkit/` | Mesh toolkit (`geo.py`), materials (`mats.py`), scene setup (`scene.py`), the `Ship`/`Part` framework (`ship.py`), parts library (`parts/`) |
| `ships/<key>/` | One ship: `ship.py` (the definition), `DESIGN.md`, saved `.blend` and manifest per variant, `renders/` (not committed) |
| `tools/` | Build, render, export, fingerprint and manifest scripts |
| `viz_godot/` | Godot 4.7 viewer; its web export is the public site (GitHub Pages, `gh-pages` branch) |
| `viz/` | The same viewer in three.js |
| `warship/` | The first version of the Sarissa, frozen. Do not build on it |

## How the owner wants ships designed

- **Research and plan before modelling.** Work out the design from real hardware and first-order
  physics, write it down (the ship's `DESIGN.md`, with sources), then build.
- **Fusion power and fusion rockets are the only invented technology.** Everything else is current or
  near-future engineering.
- **The world is wider than the Sarissa.** Not every ship has a fusion engine: a ship uses the
  propulsion and power its job needs (a chemical stage for a fast cislunar transfer, for example),
  and its design document says which gap in the fusion drive's abilities it fills. Ships are
  uncrewed unless the job needs people; a crewed ship says what they are for.
- **Do not apply one family's rules to another.** The shadow cone, the stowing radiators and the
  engine-to-nose anatomy belong to ships with a reactor. `DESIGN_LANGUAGE.md` section 2 says which
  rules a ship takes on, and the design document states them.
- **The look is ultrarealistic and grounded:** it should look like it could be built today. Every
  added part needs a physical reason, stated in the design document.
- **No fixed hull width.** A section may be as wide as its job needs, as long as it stays inside the
  shadow cone (on a ship with a reactor) and the design document says why.
- **One pass at a time.** The Sarissa was done as design, then geometry detail, then materials, then
  section-by-section revisions, each reviewed before the next. Do the same.
- **When offering alternatives, expect to keep both.** Build them as variants of one definition, not
  as replacements.
- Ask before publishing anything new, adding a licence, or changing what the public site shows.

## Commands

Blender 5.3 and Godot 4.7.2 are needed. The scripts find Blender at its default Windows path or in
`BLENDER`; Godot comes from `GODOT` or `viz_godot/tools/local.env` (not committed; see the top of
`viz_godot/tools/build_all.sh`). Run from the repository root, in a POSIX shell (Git Bash).

```
sh tools/run.sh build.py --ship sarissa --variant long --cams hero_front      # build and render one view
sh tools/run.sh build.py --ship <key> --earth 1 --plume 1 --animate 120 --save auto   # save the .blend and manifest
sh tools/render_all.sh <key> all [variant]                                    # every final still, and the .blend
sh viz/tools/export_all.sh [ships]                                            # models for the three.js viewer
SHIPS="sarissa" sh viz_godot/tools/build_all.sh                               # models, scenes and web export for Godot
sh viz_godot/tools/deploy_pages.sh                                            # publish the web export
```

A build takes about 30 seconds; a still at final quality about 5 to 15 seconds on the GPU. Render at
low resolution and few samples while iterating (`--res 1280x720 --samples 32`), and **look at the
result** (Read the PNG) before going on.

## Rules that have bitten before

- **Prove kit changes did not move any saved ship.** Fingerprint before and after
  (`tools/fingerprint.py`, see `shipkit/README.md`): every ship with a saved `.blend`, every variant
  (today the Sarissa `standard` and `long`, and the Peltast).
- **Variants are kept.** Any change to a ship is built, checked and re-rendered for each of its
  variants (the Sarissa has `standard` and `long`).
- **After changing a ship, re-export to both viewers** or they go stale, and redeploy the site if the
  Godot viewer changed.
- **Check viewers in motion, not only in stills.** Speckle and shimmer do not show in a screenshot.
  The Godot viewer has a test for it: `--jitter=8 --shots=<folder>` (see `viz_godot/README.md`).
  Per-piece shader inputs must be `flat`; patterns must fade before they are finer than two pixels.
- **One Blender mesh, many primitives:** thousands of `bmesh` operations in one very large mesh get
  quadratically slow. Split big assemblies into several `MB` objects (one per tank, for example).
- **Blender 5.3 differs from older versions** in a few APIs used here (compositor node groups, noise
  output named `Factor`, no `use_auto_smooth`). Probe the API when something is missing; do not
  assume.
- **Godot's web export uses the Compatibility renderer only.** Develop and test with it on the
  desktop too. Its sky shader output is decoded as sRGB on screen (handled in `shaders/sky.gdshader`).
- **Nothing machine-specific gets committed:** no absolute local paths, user names or home folders,
  in text or inside `.blend` files (`tools/build.py` blanks the one Blender stores). Local tool paths
  go in `viz_godot/tools/local.env`.
- **Rendered stills are not committed** (hundreds of megabytes). A few JPEGs live in `images/`.
- Do not rewrite `gh-pages` by hand; `deploy_pages.sh` replaces it with one commit.

## Adding a ship

1. Write `ships/<key>/DESIGN.md`: mission, which rules of `DESIGN_LANGUAGE.md` section 2 apply and
   which family it belongs to, sizing, reference hardware, the stack.
2. Copy `ships/example_tender/ship.py` to `ships/<key>/ship.py`; set the stack, dimensions and mounts.
   The library parts are the fusion line ships' hardware; a ship of another kind keeps the file's
   shape and writes its own parts.
3. Write any new parts in that file with the toolkit. Move a part into `shipkit/parts/` once a second
   ship uses it.
4. Build, render wide and close views, fix, repeat. On a ship with a reactor, check the shadow-cone
   report in the build output.
5. Add `cameras`, `views` and `STILLS` when the design has settled, then `render_all.sh`.
6. To show it in the viewers, save it (`--save auto`) and add its key to the ship list
   (`sh viz/tools/export_all.sh sarissa <key>`, `SHIPS="sarissa <key>" sh viz_godot/tools/build_all.sh`).
   The viewers need no code changes: they read the manifest.
