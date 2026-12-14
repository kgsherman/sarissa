# The design language

The rules that make a ship look like it belongs with the Sarissa. They apply to any new ship built
with `shipkit`. `ships/sarissa/DESIGN.md` shows them worked through for one ship, with the numbers and
sources; `shipkit/README.md` is the reference for the code.

The one-line version: **these are machines built from hardware that exists or has flown as a
prototype, and you can see how they work.** Nothing is styled. Every shape is there because of
physics, manufacturing or servicing.

## 1. Ground rules

| Rule | What it means for a design |
|---|---|
| Fusion is the only conceit | A fusion engine gives thrust and electrical power. No reactionless drives, energy shields, artificial gravity, exotic materials or anything else invented. Every other subsystem is sized from published figures and first-order physics. |
| No crew | No pressurised volume, windows, airlocks, life support or spin sections. The ship's brain is a small armoured computer vault. Nothing is laid out for people to reach; it is laid out for a servicing arm. |
| Launchable today | Every module fits a heavy-lift fairing (8.4 m) and is assembled in orbit, like the ISS truss. Structures wider than that go up in pieces and say so in their joints. |
| Heat is the real enemy | Radiator area sets the size of the ship. Radiators are fragile, so they fold into armoured bays, and the ship lives off heat sinks while it is being shot at. |
| Mostly propellant | High exhaust velocity still needs reaction mass, and liquid hydrogen is 71 kg/m³. Tanks are the largest thing on any ship. |
| Everything has a job | No part is decoration. If you cannot say what an object does, how it is held on and what feeds it, it does not go on. Each ship's design document lists its parts with their reasons. |
| Stay slim | The hull stays inside the 8.7 m envelope. A ship that needs more of something gets longer, not fatter. |

Two physical rules shape the aft end of every ship:

- **The shadow cone.** The reactor is unshielded except for one disc, the shadow shield, between it
  and the rest of the ship. Everything forward of the shield must sit inside the cone that runs from
  the aft end of the plasma column past the shield's rim. This is why radiator wings taper toward
  the stern. Parts declare their widest points and the build reports anything outside the cone.
- **No semiconductors aft of the shield.** RF generators, power conditioning, cryo-compressors and
  computers sit forward of it and feed the engine through penetrations. Out by the reactor there is
  only structure, magnets, plumbing and radiation-hard sensors.

## 2. Anatomy

A ship is a stack along one axis. Thrust runs up the middle; anything that must stay cold or stay
alive goes as far forward as it can.

| From the stern | Why it is there |
|---|---|
| Magnetic nozzle and fusion engine | Open coil hoops instead of a bell: the plasma never touches metal. The engine is long and thin. |
| Shadow shield | Directly forward of the engine. |
| Power and heat-sink module | Turns reactor heat into electricity (Brayton machines) and stores heat for combat (lithium drums). It is the first thing in the shadow. |
| Spine with the main radiators | A truss, because nothing needs to be enclosed. It puts distance between the reactor and the payload and carries the radiator bays, the coolant mains and the servicing arm. |
| Tanks | The bulk of the ship. Clustered small tanks in a cage, not one big tank: a hit costs one tank, each fits a launcher, and thrust goes through the cage rails, not the tank walls. |
| Mission modules | Whatever the ship is for: weapons, cargo, sensors. Octagonal, so flat armour and equipment faces. |
| Forward bus | Sensors, computers and communications, in the cleanest thermal and radiation environment on the ship. |
| Nose | The best field of view: a turret on a warship, a berthing port on a tender. |

A new ship keeps this order. What changes is how long each section is, which mission modules it
carries and what is mounted on them.

## 3. Structure and shape

- **Trusses, cages and ring frames, not hulls.** Skin appears only where it does a job: armour over
  something vulnerable, a sun shade over something cold. Between the engine and the tanks you can
  see through the ship.
- **Load paths are visible.** Struts end in fittings, fittings sit on frames, frames line up with the
  next module's skin or rails. When two modules of different shape meet, an adapter with real struts
  joins them.
- **Armour is spaced plate.** Separate panels with gaps, fastener grids and slightly mismatched
  finishes, standing off the structure (a stuffed Whipple shield), never a smooth shell.
- **Plumbing and wiring are on the outside** where an arm can reach them: insulated lines on stand-off
  clamps, bellows where a hot line grows, valves with actuators, flanged joints, cable raceways with
  covers.
- **Things that move show how.** Hinges, scissor arms, drive housings, launch locks. Hazard stripes
  mark the edge of anything that swings.
- **Octagons and cylinders.** Modules are cylinders (pressure and tanks) or octagonal prisms (flat
  faces for equipment). No compound curves except tank domes and optics.
- **Sized for an arm, not a hand.** Grapple fixtures, colour-coded chips and clocking marks where a
  servicing robot needs to find things; no handrails, ladders or hatches sized for people.
- **Repetition is honest.** Identical units (guns, thruster pods, radiator panels, tanks) are the same
  part repeated, as they would be in production. Variety comes from wear and finish, not from
  redesigning each copy.

Proportions that recur: 8.7 m outside diameter; 4.8 m spine bays; 2.6 m tanks in rings of six round
one; radiator panels 4.4 m × 1.55 m (main) and 3.2 m × 1.4 m (service); plate armour panels about
1 to 2 m across; bolts 2 to 6 cm.

## 4. Surfaces

Nothing is painted unless the paint has a thermal job. The palette is small, and each finish means
something. Names are those in `shipkit/mats.py`.

| Finish | Materials | Used for |
|---|---|---|
| Bare aluminium plate | `panel_alu`, `alu` | Bumper armour, frames, brackets. Mill finish, plate-to-plate variation |
| White thermal paint | `paint_white`, `rad_white` | Surfaces that must stay cool in sunlight: tank shells, sensor housings, service radiators |
| Grey and dark paint | `paint_grey`, `paint_dark` | Equipment housings, structure in shadow, the inside of bays |
| Foil blankets | `mli_gold`, `mli_silver`, `mli_fine`, `mli_silver_fine`, `mli_gold_dome`, `kapton` | Cryogenic tanks and lines (gold), general insulation (silver), small boxes (fine crinkle) |
| White fabric | `beta_cloth` | Quilted blankets over large soft goods |
| Black composite | `carbon`, `black_matte` | Truss tubes, struts, light baffles |
| Polished and satin steel | `steel`, `steel_satin` | Cryostats, pipework, fasteners, mechanisms |
| Refractory metal | `niobium`, `tungsten`, `titanium`, `copper`, `gunmetal` | Hot-section hardware, the shield, node fittings, conductors, gun barrels |
| Radiator | `cc_fin`, `cc_pipe`, `cc_cold` | Carbon–carbon panels and heat pipes; they glow orange when deployed and working |
| Tiles | `tile`, `tile_white`, `radar_face` | Thermal protection facing the plasma; phased-array faces |
| Optics | `glass_dark`, `glass_coated`, `mirror`, `mirror_gold` | Windows, coated lenses, telescope mirrors |
| Markings | `stencil_black`, `stencil_white`, `stencil_red`, `hazard`, `paint_orange`, `paint_red`, `paint_yellow` | Lettering, hazard stripes, colour chips |
| Small fittings | `anod_blue`, `anod_red`, `anod_gold`, `connector`, `braid`, `g10`, `rubber` | Valve caps, connectors, flex hoses, insulating links, cable |
| Lights | `light_white`, `light_red`, `light_green` | Navigation and formation lights |

There are no image textures. Wear is restrained: these are maintained machines, not wrecks. Plates
differ slightly from their neighbours; there is edge wear, a little grime in corners, heat
discolouration near hot parts. No rust, no battle damage, no dirt streaks from weather that does
not exist.

## 5. Markings

- **Stencilled capitals**, black on light surfaces, white on dark, red for danger.
- **Hull number** on the forward bus: class letters, a hyphen and two digits (`ACS-04`).
- **Labels say what a thing is and what is in it**, in fields separated by three spaces:
  `RADIATOR BAY 3P   4 PANEL   1250 K`, `GHe  310 BAR`, `FRAME 2   MID`. Repeated items are numbered;
  `P` and `S` mark port and starboard.
- **Units and hazards are stated**: temperatures, pressures, `DANGER  CLASS 4 LASER`.
- **Hazard stripes** (yellow and black) on the edges of doors and anything that moves.
- **Colour chips**: small orange and red rectangles mark fill, vent and sensor stations and frame
  clocking for a servicing arm's cameras.
- No insignia, slogans, nose art or decorative stripes.

## 6. Pictures

Stills use one hard sun, a black sky, and blue earthshine from a procedural Earth below. Two
configurations are always shown: **cruise** (radiators deployed and glowing, engine burning) and
**combat** (radiators stowed behind their doors). Wide views frame the whole ship; close-ups each
show one assembly and how it works. The interactive viewers use the same sun direction and Earth.

## 7. Designing a new ship

1. **Start from the mission and the physics.** Work out what the ship does, then size it: power and
   waste heat, radiator area, propellant mass and Δv, what must be carried. Write this down as the
   ship's `DESIGN.md` before modelling, with sources for the hardware it is based on.
2. **Lay out the stack** in the order of section 2, and decide each section's length.
3. **Use library parts where the hardware would be the same** (engine, shield, power module, spine,
   radiators, tank cluster, bus, guns, pods, dishes) with their dimensions set for this ship.
4. **Write new parts for what is new**, with the toolkit, following sections 3 to 5. Give every
   object a job and a name that says what it is.
5. **Check it**: nothing outside the shadow cone, nothing outside the envelope unless it folds,
   radiators and doors fold without collisions, every module has a load path to its neighbours.
6. **Look at it from every side** in renders, close up, before calling it done. Then check the
   viewers in motion.

## 8. What does not belong

Aerodynamic shapes, wings or fins. Bridges, windows, crew decks. Smooth seamless hulls. Glowing
trim, coloured accent lighting. Greebles: detail with no function. Weapons or engines without
visible mounts, feeds and cooling. Symmetry for its own sake where the function is not symmetric.
Anything that could not be built, launched and bolted together with today's methods, apart from
the fusion engine itself.
