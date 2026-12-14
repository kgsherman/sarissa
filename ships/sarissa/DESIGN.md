# Sarissa-class Autonomous Combat Spacecraft (ACS) — design plan (detailed model)

This is the detailed model. The base design below is as first planned (the original, simpler model is in
`../../warship/`); section 8 lists what the detail pass added and why. The ship is built from the shared kit
in `../../shipkit/`, and `ship.py` beside this file is its whole definition.

An uncrewed, fusion-powered warship built from hardware that exists or has flown as a prototype.
The only invented technology is the fusion reactor and its magnetic-nozzle rocket. Everything else
is sized from published figures and first-order physics.

## 1. Ground rules

| Rule | Consequence in the design |
|---|---|
| Fusion is the only conceit | One linear D–He3 fusion engine gives both thrust and electrical power. No reactionless drives, shields, artificial gravity or exotic materials. |
| No crew | No pressurised volume, windows, airlocks, life support or spin section. The "brain" is a small armoured computer vault; the ship is flown by remote link or on its own. |
| Launchable today | Every module fits an 8.4 m fairing (SLS / Starship class) and is assembled in orbit, like the ISS truss. The 10.7 m tank ring frames go up in segments. |
| Heat is the real enemy | A warship's size is set by radiator area. Radiators are fragile, so they retract into armoured bays and the ship lives off heat sinks while it is being shot at. |
| Mostly propellant | High exhaust velocity still needs reaction mass. Liquid hydrogen is 71 kg/m³, so the tanks are the biggest thing on the ship. |

## 2. Reference hardware

| Subsystem | Real-world basis | What I take from it |
|---|---|---|
| Fusion engine | Princeton PFRC / Direct Fusion Drive studies: linear field-reversed configuration, RF heated, 2 m × 10 m reactor, ~10,000 s Isp, 5–10 N per MW; Pulsar Fusion's linear "Sunbird" concept | Long, thin solenoid machine: vacuum vessel, ring magnets in cryostats, RF antennas, open magnetic nozzle made of coil hoops instead of a bell |
| Radiation shield | SP-100 / Prometheus (JIMO) shadow shields | A tungsten + lithium-hydride disc between engine and ship. Everything forward must sit inside its shadow cone, which is why the radiators taper |
| Hot radiators | NASA Glenn carbon–carbon heat-pipe radiator prototypes (700–800 K, ~1.5 kg/m², emissivity 0.85–0.9); potassium/sodium/lithium heat pipes above 800 K | Dark carbon–carbon panels with visible heat-pipe ribs, run hot enough to glow |
| Folding mechanism | ISS Heat Rejection System: six radiators, eight hinged panels each, scissor-arm deploy and retract, 70 kW total | Accordion panel stacks on scissor arms that pull back into a box |
| Heat sinks | 1980s DOE/SDI lithium-hydride thermal storage work (2.9 MJ/kg latent heat) for pulsed space weapons; Shuttle flash evaporators | Insulated lithium drums beside the reactor loop; a water/ice store beside the laser |
| Main laser | YAL-1 Airborne Laser nose turret (1.5 m, roll + nod ball turret that rolls its optics inboard for protection); Space-Based Laser programme (megawatt Alpha laser + 4 m LAMP mirror on a 20 m × 4.6 m, 17.5 t satellite) | A 3 m telescope in a ball turret on a fork, fed through the gimbal axes |
| Armour | ISS stuffed Whipple shield (aluminium bumper, Nextel/Kevlar blanket, stand-off, rear wall; stops a 13 mm sphere at 7 km/s) | Spaced panel armour with visible fastener grids and gaps, not a smooth hull |
| Missiles | Naval vertical launch cells, cold (gas) ejection | Grids of armoured hatches over sealed canisters |
| Point defence | Naval close-in guns firing programmable air-burst rounds; ship-borne fibre-laser beam directors | Small gun mounts with their own tracking radar, plus small laser "eyeballs" |
| Tanks | Centaur / SLS cryogenic stages, multilayer insulation, external feed lines and cable raceways | Blanketed cylinders with straps, raceways and a downcomer pipe |

## 3. General arrangement

Long axis is the thrust axis. Stations are metres from the aft end of the nozzle.

| Station (m) | Section | Notes |
|---|---|---|
| 0 – 7 | Magnetic nozzle | Three superconducting coil hoops on struts, 4.4 → 7.8 m diameter. No solid bell: the plasma never touches metal |
| 7 – 19 | Fusion engine | 2.2 m vacuum vessel, eight solenoid cryostats plus two mirror coils, RF heating antennas, fuel injectors, propellant gas box, truss cage that carries thrust |
| 19 – 21 | Shadow shield | 7 m disc: tungsten gamma layer aft, canned lithium hydride forward |
| 21 – 30.5 | Power and heat-sink module | Four closed-Brayton turbo-alternators, six lithium heat-sink drums, aft point-defence pair, aft thruster pods |
| 30.5 – 64 | Spine and main radiators | 2.6 m square truss. Seven radiator bays per side, 2 → 8 panels each, stepped to follow the shadow cone |
| 64 – 67 | Aft adapter | Struts from the spine out to the six cage rails, pressurant bottles on the axis, main feed valve |
| 67 – 98 | Reaction mass | Fourteen 3.2 m liquid-hydrogen tanks in two banks of seven (six round one), caged by six rails between three ring frames; laser directors, dishes and cryocoolers on the mid frame |
| 98 – 111 | Weapons and service module | Octagonal, 7 m across flats. Four 16-cell missile batteries on the diagonals, forward point-defence pair, service radiators, water heat sink, forward thruster pods |
| 111 – 119 | Forward bus | Tapered, faceted armour. Laser generator bank, computer vault, four radar faces, infrared search sensors, star trackers |
| 119 – 126 | Main laser turret | Roll ring, fork, 4.3 m ball with a 3 m aperture |

Overall: about 126 m long (141 m for the long-range variant, section 10), 10.7 m across the tank cage (the hull ahead of it is 7 m across flats), 28 m across the open radiators, 10.7 m wide with everything retracted.

Layout logic:
- **Everything lies in one plane.** Both radiator sets extend along ±Y only. Seen edge-on or nose-on the ship is 10.7 m wide, so it can keep its smallest face toward a threat. The tank cage is the widest part and stands about 1.6 m proud of the armoured hull ahead of it all round.
- **The engine is as far from the electronics as possible**, with the tanks in between as extra shielding.
- **Weapons sit forward** where they can all bear on a target ahead while the ship presents its nose.
- **Radiators step outward toward the bow** because the shield's shadow widens with distance; a rectangular wing would poke out into the neutron flux and scatter it into the ship.

## 4. Subsystems and first-order numbers

These are design targets, not performance claims. Fusion figures are the conceit.

**Propulsion.** 750 MW D–He3 linear fusion engine; about 450 MW ends up in the exhaust.
- Cruise: Isp 10,000 s, 9 kN, 0.09 kg/s of hydrogen. About 1.5 milli-g fully loaded.
- Combat: extra hydrogen injected into the nozzle, Isp 2,500 s, 37 kN, 1.5 kg/s. About 6.5 milli-g.
- Propellant: 104 t LH2 in fourteen 105 m³ tanks (1,464 m³). Loaded mass about 590 t, dry (armed) about 485 t, Δv about 19 km/s in cruise mode. The long-range variant (section 10) carries 155 t in twenty-one tanks: loaded about 660 t, dry about 502 t, Δv about 27 km/s.
- The engine is assumed to reach ~5 kW/kg, several times better than the Princeton studies claim. That is the generous part of the conceit.

**Heat rejection, deployed.** About 110 MW lands in the engine walls, coils and shield.
- Main radiators: 70 panels of 4.4 × 1.55 m, 477 m², radiating from both faces at 1,250 K. That is 122 kW/m² and 116 MW in total. At that temperature the panels glow orange.
- Service radiators: four white ISS-style arrays, 143 m², on a heat-pumped 450 K loop, about 600 kW. They carry the electronics and the laser's average load only.

**Heat rejection, retracted.** Every panel folds into an armoured bay and the doors close.
- Lithium sink: six drums, 44 m³, about 20 t of lithium. Between 500 K and 1,500 K that stores about 84 GJ: 13 minutes of full reactor waste heat, or about 45 minutes throttled back to 30 MW.
- Water sink: four tanks, 31 m³, about 30 t of ice/water. That stores 21 GJ sealed (about 95 minutes of continuous main-laser fire) or about 90 GJ if the steam is vented to space.
- In combat thrust mode the extra hydrogen is run through the engine walls first, which carries off another ~25 MW.

**Main laser.** 3 MW fibre-laser bank at 1.06 µm, 3 m beam director.
- Diffraction-limited spot: 9 cm at 100 km, 0.9 m at 1,000 km (about 500 W/cm² at that range).
- Roll + nod mount: continuous roll about the ship axis, nod from dead ahead to about 150° aft. Only a narrow cone behind the ship is masked.
- Waste heat while firing is about 3.7 MW, so sustained fire runs from the water sink, not the radiators.

**Missiles.** 64 cells in four radial batteries, cold-gas ejected sideways so exhaust never washes the hull. Missile about 3.3 m × 0.55 m, 900 kg, with a kinetic kill vehicle.

**Point defence.**
- Four 30 mm rotary-cannon mounts (two forward, two aft, above and below the radiator plane) firing air-burst rounds, each with its own tracking radar and optical sight.
- Four 0.6 m laser directors fed by fibre from the main laser bank.

**Sensors and control.** Four fixed radar faces, infrared search telescopes, star trackers, two 2.2 m high-gain dishes, laser comm terminals. Triple-redundant computing in an armoured vault in the forward bus.

**Attitude control.** Eight thruster pods (four forward, four aft) plus internal control-moment gyros.

**Structure and protection.** Aluminium-lithium tanks, carbon-composite truss with titanium fittings, stuffed-Whipple panel armour over the forward third, multilayer insulation everywhere else.

## 5. Look

Painted nothing unless it has a thermal job. Bare aluminium bumper panels with slightly mismatched
finishes, white ceramic thermal paint, crinkled silver and gold foil blankets, black carbon composite,
polished stainless cryostats, dark carbon–carbon radiators with an orange heat glow, stencilled
hazard markings. Hard single-source sunlight, black sky, a little blue earthshine fill.

## 6. Build plan (headless Blender 5.3, Python)

1. Mesh toolkit: lathe, prism, truss, pipe, panel-grid and array helpers on top of `bmesh`.
2. Procedural material library (no image textures).
3. One builder per section, parented under a single root, with radiator deploy fraction and turret angles as parameters. A separate detail layer per section adds the hardware in section 8.
4. Lighting and cameras; Cycles on the GPU.
5. Review renders per section, fix, then final stills in cruise (deployed) and combat (retracted) configurations.

## 7. As built

Everything is generated by code; nothing is hand-modelled and there are no image textures.

| File | What it is |
|---|---|
| `ship.py` | The ship's definition: which parts, in what order, what is mounted where, its cameras and viewer data |
| `sarissa_standard.blend` | The standard ship (two tank banks), with lighting, cameras, a procedural Earth and a 120-frame radiator animation (frame 1 stowed, frame 120 deployed and glowing) |
| `sarissa_long.blend` | The long-range ship (three tank banks, section 10), set up the same way |
| `sarissa_standard.json`, `sarissa_long.json` | Manifests written with each `.blend`: specifications, stations, views and part descriptions for the viewers |
| `renders/` | Final stills of the standard ship: `cruise_*` (wide views, radiators out), `detail_*` (18 close-ups), `combat_*` (radiators in), `deploying_spine` (mid-fold). Not in the repository |
| `renders/long/` | The same set for the long-range ship, with two more close-ups (`detail_d_inter2`, `detail_d_bank`) and `compare_side.png` / `compare_top.png`, which show both ships at one scale |
| `../../shipkit/geo.py` | Mesh toolkit: lathe, prism, truss, pipe and plate helpers, struts, flanges, bellows, valves, equipment boxes, hatches, merged lettering, grapple fixtures |
| `../../shipkit/mats.py` | Procedural materials: a layered surface model (section 9) plus blankets, fabric, composite, radiator, tile and marking shaders |
| `../../shipkit/parts/` | One module per part, each with its base geometry and its detail layer: `engine`, `shield`, `power`, `spine` and `radiators`, `tanks` (section 10), `weapons`, `bus`, `turret`, and the mounted `units` (gun mounts, laser directors, thruster pods, dishes) |
| `../../shipkit/scene.py` | Sun, Earth, cameras, render and bloom settings |
| `../../tools/build.py` | Entry point. Builds a ship from its definition, optionally animates, saves and renders |
| `../../tools/render_all.sh` | Regenerates every final render and the `.blend`: `sh tools/render_all.sh sarissa all` for the standard ship, `sh tools/render_all.sh sarissa all long` for the long-range ship |
| `../../viz/` | Browser viewer (three.js). After changing the ship, re-export with `sh viz/tools/export_all.sh`. See `viz/README.md` |
| `../../viz_godot/` | The same viewer as a Godot 4.7 project, with a web export. After changing the ship, rebuild with `sh viz_godot/tools/build_all.sh`. See `viz_godot/README.md` |

Useful `tools/build.py` options (after `--`): `--ship sarissa`, `--variant standard|long`, `--deploy 0..1`,
`--set turret_roll=104,turret_nod=43` (main turret aim, degrees), `--cams a,b,c`, `--res WxH`, `--samples N`,
`--earth 0|1`, `--plume 0..1`, `--glow`, `--animate FRAMES`, `--save PATH|auto`.

Counts: about 780 objects and 508,000 faces for the standard ship (the original is 177,000); about 790 objects and
583,000 faces for the long-range ship. The build takes 30 to 35 seconds.

Known simplifications:
- The radiator glow is brighter than strict photometry would give in full sunlight (roughly 3×), so that it reads in a still image.
- The exhaust plume is drawn faintly visible; a real hydrogen plasma plume in vacuum would be dimmer still.
- Mass, thrust and heat figures are first-order estimates and have not been checked by simulation.
- Pipe and cable routing was checked for clearance by calculation and by eye in the close-ups, not by a collision test; small overlaps may remain where runs cross.

## 8. Detail pass

One rule governed the aft end: **nothing with semiconductors lives behind the shadow shield.** RF generators,
power conditioning and cryo-compressors sit forward of it and feed the engine through penetrations that enter
and leave at different clock angles, so radiation has no straight path through. Only structure, magnets,
plumbing and radiation-hard sensors are out by the reactor.

| Section | Added | Why it is there |
|---|---|---|
| Magnetic nozzle | Sixteen flanged segments per hoop, service chimneys, turnbuckles on the bracing, ball joints on the spars, limiter blocks at the throat, four trim coils | Hoops this size ship in pieces; the trim coils steer the exhaust a few degrees because a magnetic nozzle cannot gimbal |
| Fusion engine | Fibreglass compression posts between coils, tangential spoke supports to the cage, quench relief stacks on a common header with a T vent, instrument harness loops, jacket coolant headers, port cameras, gas-puff valves, fuel pallets, neutron flux monitors, mineral-insulated cable trays, strut end fittings | The coils attract each other with hundreds of tonnes; cold masses must shrink freely; a magnet quench has to vent without thrust; D–He3 burn-up is grams per day so a year of fuel is four small bottles |
| Shadow shield | Coolant rings on the forward face, clocked penetrations, dose-rate monitors, hazard band, stencils | The shield absorbs megawatts and must be cooled; the stencils warn that it is activated |
| Power module | Bolted casings, bellows, bypass valves and gas coolers on the turbo-alternators; RF generators and power conditioning with busbars; helium cryoplant with its own radiator; lithium loop with cover-gas bottle, surge tank and induction pump; trace heating, relief stacks, level probes and fill valves on the heat-sink drums; magazine doors on the gun pylons | Lithium freezes at 454 K, so every drum is heated; liquid metal is moved by induction pumps with no moving parts |
| Spine | Truss end fittings and gussets, bellows in every bay of the hot headers, pipe hangers, induction pumps, prevalve, thermowells, junction boxes with a harness drop to each bay, and a rail-mounted servicing arm | Headers grow by tens of centimetres between cold and 1,250 K; with no crew, the ship needs a manipulator to mend itself |
| Radiators | Hinge leaves, braided flex hoses across each hinge, stack cup-cones, cross stiffeners, I-section scissor arms; in each bay a blanket liner, hinge actuators, cable drums, and root fittings with pyrotechnic release | Folded stacks must carry thrust loads; a holed, leaking wing can be cut loose |
| Tanks | Superseded by the tank pass in section 10 | |
| Weapons module | Numbered cells, coamings and lid stays, flank fasteners, cold-ejection gas bottles, cable trunks; heater blankets, level gauges, pump and coolant runs on the thermal store; ready-use magazines; plate numbers; harness conduits; servicing-port guides; navigation lights | Missiles are thrown clear by gas before they light; the thermal store must be kept liquid to circulate |
| Forward bus | Radar faces built from replaceable tiles with coolant feeds, RF hazard stencils, laser-bank doors, purge vents, armoured vault doors, coolant inlets, antennas, warning receivers, grapple fixtures | The laser bank and the computers are the parts most worth opening up for service |
| Main laser turret | Slip-ring housing and thrust locks on the collar; sector-gear cover, pinion motor, brake and encoder on the elevation axis; arm ribs; purge line and mirror adjusters on the beam path; beacon illuminators, focus actuators, mirror clamps and sunshades on the ball; pivot straps, ribs, seals and latches on the eyelids | A megawatt beam path has to be kept dry and aligned |
| Point defence | Gun mounts rebuilt with box-section cheeks, elevation drive, slatted thermal shroud, recoil buffers, breech heat sink, linkless feed with spent-case return, tracking radar, optical head. Laser directors rebuilt with visor, tracker, rangefinder and fibre loop | There is no air to cool a gun and nothing may be thrown overboard near the radiators |
| Thrusters and dishes | Pods rebuilt with heat shields, bell stiffeners and propellant lines; dishes rebuilt with latched boom hinges, drives and backing structure | |
| Surfaces | Fasteners round every armour plate, sparse micrometeoroid pitting, slight oil-canning of thin sheet | |

## 9. Texture pass

The first materials were single colours with a little noise, so large surfaces read as plastic. Every
material was rebuilt from the same physical layers, applied at three scales. All of it is still procedural
(no image files); the old library is kept in `archive/` and the old renders in
`renders/before_texture_pass/`.

| Scale | What varies |
|---|---|
| Ship (metres) | Each plate has its own tone, tint and gloss; large discolouration; contamination streaks along the hull; each radiator panel runs slightly hotter or cooler than its neighbour |
| Hand (centimetres) | Mottling, smudged gloss, grime in corners and along plate edges, worn edges, clustered handling scratches, rectangular touch-up patches, blanket quilting, tape, wrinkles |
| Close-up (millimetres) | Rolling and brushing grain, orange peel, pitting, weave, tows, stitches |

| Material | Before | Now |
|---|---|---|
| Aluminium armour panels | Even grey metal | Mill-finish sheet: bright and dull bands along the rolling direction, conversion-coat tint that differs by panel, stretched highlights, scratches, edge grime |
| White and grey paint | Flat colour | Chalky thermal paint yellowed unevenly, streaked, grimy along plate edges and in corners, worn to metal on edges, with fresher touch-up patches |
| Polished and satin steel, aluminium, titanium, copper | Uniform metal | Turned or brushed finish with stretched highlights, smudges, straw-to-violet heat tint, brown oxide on copper |
| Gun steel | Flat black | Phosphate finish worn bright on edges |
| Carbon struts and bottles | Black plastic | Twill tows under a resin surface |
| Insulation blankets | Crinkled foil | Crinkled foil stitched into quilted panels of slightly different shades, taped at the seams |
| Beta cloth (thermal store, turret fork) | Smooth white | Diamond-quilted fabric with stitches, puckers, creases and yellowing |
| Main radiators | Even orange glow | Carbon-carbon weave; hottest along each heat pipe and cooler between them, panel-to-panel differences |
| Service radiators | Flat white | Chalky coating, pitted and browned, each panel different |
| Ceramic tiles, radar faces | Uniform grid | Each tile a different shade and height; plasma-facing tiles eroded pale with chipped joints |
| Hazard stripes, stencils | Perfect paint | Chipped stripes, thin uneven stencil coverage |
| Optics | Perfect | Faint dust that slightly spreads highlights |

How the geometry-aware effects work: corner grime uses an ambient-occlusion lookup limited to the same object;
edge wear and plate-edge grime compare a rounded-edge normal with the surface normal. Both cost extra rays,
so renders take about twice as long as before.

Judgement calls: the wear is deliberately moderate. This is a maintained vehicle a few years old, not a wreck,
and real spacecraft stay far cleaner than ground vehicles.

## 10. Tank pass

The two 8.4 m tanks in tandem were replaced by a caged cluster, following a reference image of
clustered reaction-mass tanks: white barrels, gold gored dome blankets, grey cradle rings, rails carrying
orange lines, a ring bulkhead with a ring manifold, stencilled `RM / nn` labels and colour chips.
The cluster was first built 10.7 m across, then resized to fit the original 8.7 m envelope, and later
put back to 10.7 m (see "Back to the wide cluster" below). The table gives the ship as it is now.
The renders and `.blend` from before this pass are in `renders/before_tank_pass/`.

| Item | As built |
|---|---|
| Tanks | Fourteen, 3.2 m diameter, 13.6 m pole to pole, 105 m³ each. Two banks of seven: six on a 3.53 m radius round one on the axis. Forward bank is RM 01–07, aft bank RM 08–14; 07 and 14 are the hidden centre tanks |
| Barrel | Gold blanket under a white-painted stand-off shell in three courses of eight plates, with a level-sensor slot, an access door and colour chips marking service stations |
| Domes | Gold blanket in twelve gores, pulled in along each seam, with a pole fitting |
| Cradle | A machined band at each end of every barrel with latch blocks on the outward face; fibreglass links from the bands to the rails, bumper pads to the centre tank |
| Cage | Six box rails in the gaps between outer tanks, three ring frames with spokes to a hub. The rails carry the thrust. The forward frame is a deep bulkhead that steps the load in from the rails (4.6 m radius) to the skin of the weapons module (3.5 to 3.8 m). The dorsal and ventral rails double as cable raceways |
| Plumbing | A feed ring manifold at the aft end of each bank and a vent ring at the forward end, with an isolation valve per tank; the main feed runs along the ventral rail, vents along the dorsal rail; orange lines are Kapton-wrapped |
| Relocated | Laser directors, dishes and cryocoolers to the mid frame; forward thruster pods to the forward frame; pressurant bottles on the axis inside the aft adapter |

Why a cluster is defensible and not only a style choice:
- **Damage tolerance.** A hit costs one fourteenth of the reaction mass, and that tank can be valved off.
- **Launch.** A 3.2 m tank fits most launchers.
- **Structure.** Thrust goes through the rails, so the cryogenic tanks hang from low-conductivity links and the outer ones can be swapped by the servicing arm.

What it costs:
- **Width.** Circles packed in a circle waste space, so the cluster has to be 10.7 m across to hold what two 8.4 m tanks held (104 t against 107 t).
- More tank surface per tonne of hydrogen than two big tanks, so more boil-off to remove. Two cryocoolers on the mid frame stand in for that; they were not resized.

### Back to the wide cluster

The slim cluster (2.6 m tanks, 8.7 m cage) held 68 t, 36% less than the two big tanks, and the only
reason for it was a rule that the hull stay inside 8.7 m. That rule has been dropped from the design
language: it was a look, and the physical limits that matter here are the shadow cone and the launch fairing.

- The radii grew by 1.6 / 1.3: tanks 3.2 m, tank ring 3.53 m, rails 4.58 m, frame rim 5.35 m. Lengths did not change, so the ship is no longer.
- Each tank holds 105 m³ against 69 m³. Standard: 104 t against 68 t. Long-range: 155 t against 103 t.
- The shadow cone allows about 17 m radius at the aft frame, so the wider cage is well inside it.
- Dry mass is taken as about 10 t more (standard) and 15 t more (long-range) for the larger tanks, frames and rails. First-order, like the other mass figures.
- Costs: the cage stands about 1.6 m proud of the armoured hull all round, so nose-on the outer tanks are exposed past the forward bulkhead; nose-on area grows by about half; the ring frames go up in more segments; acceleration is about 8% lower fully loaded.
- The forward frame became a bulkhead with the old 3.5 m inner radius, so it still closes on the weapons module. No struts were added forward of it.
- The slim ship is still buildable: `--set tank_width=1.0`. Its stills are in `renders/slim_tanks/`. The kit default for a tank cluster is still the slim size; the Sarissa asks for the wide one.

### Two variants: standard (two banks) and long-range (three banks)

Both are kept. They come from the same code and differ only in `--banks`: the standard ship is the
default (`renders/`, `sarissa_standard.blend`), the long-range ship is `--variant long` (`renders/long/`,
`sarissa_long.blend`). Any later change to the parts applies to both; re-render each with
`tools/render_all.sh`.

| | Standard: two banks | Long-range: three banks |
|---|---|---|
| Tanks | 14 (RM 01–14) | 21 (RM 01–21, numbered from the forward bank aft) |
| Hydrogen | 1,464 m³, 104 t | 2,196 m³, 155 t (the original two big tanks held 107 t) |
| Tank section | 30.9 m | 46.4 m (one more bank and ring frame, +15.45 m) |
| Ship length | 125.9 m | 141.4 m |
| Diameter | 10.7 m | 10.7 m, unchanged |
| Δv, cruise mode | about 19 km/s | about 27 km/s |

- The third bank is identical to the other two, so it adds no new part types: seven tanks, 15.45 m of
  rail, one ring frame, one feed and one vent manifold.
- Everything ahead of the tank section (weapons module, service radiators, forward bus, main turret,
  forward gun mounts) moves forward 15.45 m unchanged.
- The long-range ship has two mid frames. The four laser directors sit on the forward one, which shortens their
  fibre run from the weapons module; the dishes and the fill umbilical stay on the aft one. Each mid
  frame carries a pair of cryocoolers and vent tees, so cooling grows with the tank count.
- The Δv figure assumes about 17 t of extra dry mass (seven tanks at about 1.7 t, rails, frame,
  plumbing, two cryocoolers). It is a first-order estimate like the other mass figures.
- Costs: about 70 t more loaded mass, so about 11% lower acceleration at the same thrust; a longer
  cage to keep stiff; and a longer target side-on. Nose-on, the ship is no larger.

## Sources

- Direct Fusion Drive: [NASA NTRS 20170003126](https://ntrs.nasa.gov/citations/20170003126), [OSTI 1182281](https://www.osti.gov/servlets/purl/1182281), [arXiv 2009.12633](https://arxiv.org/pdf/2009.12633), [Wikipedia](https://en.wikipedia.org/wiki/Direct_Fusion_Drive)
- Pulsar Fusion Sunbird: [The Debrief](https://thedebrief.org/defense/sunbird-nuclear-rocket-revealed-in-new-video-offers-a-look-at-the-radical-future-of-space-exploration), [New Atlas](https://newatlas.com/space/pulsar-fusion-rocket-design-slash-space-travel-times)
- Carbon–carbon heat-pipe radiators: [NASA NTRS 20020082957](https://ntrs.nasa.gov/api/citations/20020082957/downloads/20020082957.pdf), [NASA NTRS 19980236936](https://ntrs.nasa.gov/api/citations/19980236936/downloads/19980236936.pdf), [OSTI 20630599](https://www.osti.gov/biblio/20630599-radiator-heat-pipes-carbon-carbon-fins-armor-space-nuclear-reactor-power-systems)
- ISS radiators: [NASA ATCS overview](https://www.nasa.gov/wp-content/uploads/2021/02/473486main_iss_atcs_overview.pdf), [SAE 951651](https://saemobilus.sae.org/papers/space-station-heat-rejection-subsystem-radiator-assembly-design-development-951651)
- Lithium-hydride heat storage: [OSTI 869365](https://www.osti.gov/servlets/purl/869365), [DTIC ADA190689](https://apps.dtic.mil/sti/pdfs/ADA190689.pdf)
- Airborne Laser turret: [Laser Focus World](https://www.laserfocusworld.com/test-measurement/research/article/16550016/the-airborne-laser-shoots-for-ballistic-missile-defense), [Wikipedia](https://en.wikipedia.org/wiki/Boeing_YAL-1)
- Space-Based Laser: [GlobalSecurity](https://www.globalsecurity.org/space/systems/sbl.htm), [NASA NTRS 19950007681](https://ntrs.nasa.gov/api/citations/19950007681/downloads/19950007681.pdf)
- Whipple shields: [NASA NTRS 20230014548](https://ntrs.nasa.gov/api/citations/20230014548/downloads/NextGenerationKevlar_DuPontNASA_IOC2_6013_Full.pdf), [Wikipedia](https://www.wikipedia.org/wiki/Whipple_Shield)
