# Sarissa-class Autonomous Combat Spacecraft (ACS) — design plan

An uncrewed, fusion-powered warship built from hardware that exists or has flown as a prototype.
The only invented technology is the fusion reactor and its magnetic-nozzle rocket. Everything else
is sized from published figures and first-order physics.

## 1. Ground rules

| Rule | Consequence in the design |
|---|---|
| Fusion is the only conceit | One linear D–He3 fusion engine gives both thrust and electrical power. No reactionless drives, shields, artificial gravity or exotic materials. |
| No crew | No pressurised volume, windows, airlocks, life support or spin section. The "brain" is a small armoured computer vault; the ship is flown by remote link or on its own. |
| Launchable today | Every module fits an 8.4 m fairing (SLS / Starship class) and is assembled in orbit, like the ISS truss. |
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
| 64 – 67 | Thrust cone | Strut cone from spine to tank ring, pressurant bottles |
| 67 – 98 | Propellant | Two 8.4 m liquid-hydrogen tanks in tandem, intertank ring, raceways, downcomer, comms dishes |
| 98 – 111 | Weapons and service module | Octagonal, 7 m across flats. Four 16-cell missile batteries on the diagonals, forward point-defence pair, service radiators, water heat sink, forward thruster pods |
| 111 – 119 | Forward bus | Tapered, faceted armour. Laser generator bank, computer vault, four radar faces, infrared search sensors, star trackers |
| 119 – 126 | Main laser turret | Roll ring, fork, 4.3 m ball with a 3 m aperture |

Overall: about 126 m long, 8.4 m tanks (8.7 m over the armour panels), 28 m across the open radiators, under 9 m wide with everything retracted.

Layout logic:
- **Everything lies in one plane.** Both radiator sets extend along ±Y only. Seen edge-on or nose-on the ship is 8.4 m wide, so it can keep its smallest face toward a threat.
- **The engine is as far from the electronics as possible**, with the tanks in between as extra shielding.
- **Weapons sit forward** where they can all bear on a target ahead while the ship presents its nose.
- **Radiators step outward toward the bow** because the shield's shadow widens with distance; a rectangular wing would poke out into the neutron flux and scatter it into the ship.

## 4. Subsystems and first-order numbers

These are design targets, not performance claims. Fusion figures are the conceit.

**Propulsion.** 750 MW D–He3 linear fusion engine; about 450 MW ends up in the exhaust.
- Cruise: Isp 10,000 s, 9 kN, 0.09 kg/s of hydrogen. About 1.6 milli-g fully loaded.
- Combat: extra hydrogen injected into the nozzle, Isp 2,500 s, 37 kN, 1.5 kg/s. About 7 milli-g.
- Propellant: 108 t LH2 in 1,530 m³. Loaded mass about 580 t, dry (armed) about 470 t, Δv about 20 km/s in cruise mode.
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
3. One builder per section, parented under a single root, with radiator deploy fraction and turret angles as parameters.
4. Lighting and cameras; Cycles on the GPU.
5. Review renders per section, fix, then final stills in cruise (deployed) and combat (retracted) configurations.

## 7. As built

Everything is generated by code; nothing is hand-modelled and there are no image textures.

| File | What it is |
|---|---|
| `sarissa_acs.blend` | The model, with lighting, 14 cameras, a procedural Earth and a 120-frame radiator animation (frame 1 stowed, frame 120 deployed and glowing) |
| `renders/` | Final stills: `cruise_*` (radiators out), `combat_*` (radiators in), `deploying_spine` (mid-fold) |
| `scripts/build.py` | Entry point. Builds the ship, optionally animates, saves and renders |
| `scripts/shipgen/geo.py` | Mesh toolkit (lathe, prism, pipes, trusses, plate grids, lettering) |
| `scripts/shipgen/mats.py` | Procedural materials |
| `scripts/shipgen/aft.py` | Nozzle, engine, shield, power module, spine, folding radiators, exhaust |
| `scripts/shipgen/fwd.py` | Tanks, weapons module, forward bus, laser turret, point defence, thrusters, dishes, markings |
| `scripts/shipgen/scene.py` | Sun, Earth, cameras, render and bloom settings |
| `scripts/render_all.sh` | Regenerates every final render and the `.blend` |

Useful `build.py` options (after `--`): `--deploy 0..1`, `--roll` / `--nod` (main turret aim, degrees),
`--cams a,b,c`, `--res WxH`, `--samples N`, `--earth 0|1`, `--plume 0..1`, `--glow`, `--animate FRAMES`, `--save PATH`.

Counts: 740 objects, about 177,000 faces. 70 hot radiator panels in 14 bays, 32 service radiator panels
in 4 bays, 64 missile cells, 4 gun mounts, 4 laser directors, 8 thruster pods, 2 dishes.

Known simplifications:
- The radiator glow is brighter than strict photometry would give in full sunlight (roughly 3×), so that it reads in a still image.
- The exhaust plume is drawn faintly visible; a real hydrogen plasma plume in vacuum would be dimmer still.
- Mass, thrust and heat figures are first-order estimates and have not been checked by simulation.

## Sources

- Direct Fusion Drive: [NASA NTRS 20170003126](https://ntrs.nasa.gov/citations/20170003126), [OSTI 1182281](https://www.osti.gov/servlets/purl/1182281), [arXiv 2009.12633](https://arxiv.org/pdf/2009.12633), [Wikipedia](https://en.wikipedia.org/wiki/Direct_Fusion_Drive)
- Pulsar Fusion Sunbird: [The Debrief](https://thedebrief.org/defense/sunbird-nuclear-rocket-revealed-in-new-video-offers-a-look-at-the-radical-future-of-space-exploration), [New Atlas](https://newatlas.com/space/pulsar-fusion-rocket-design-slash-space-travel-times)
- Carbon–carbon heat-pipe radiators: [NASA NTRS 20020082957](https://ntrs.nasa.gov/api/citations/20020082957/downloads/20020082957.pdf), [NASA NTRS 19980236936](https://ntrs.nasa.gov/api/citations/19980236936/downloads/19980236936.pdf), [OSTI 20630599](https://www.osti.gov/biblio/20630599-radiator-heat-pipes-carbon-carbon-fins-armor-space-nuclear-reactor-power-systems)
- ISS radiators: [NASA ATCS overview](https://www.nasa.gov/wp-content/uploads/2021/02/473486main_iss_atcs_overview.pdf), [SAE 951651](https://saemobilus.sae.org/papers/space-station-heat-rejection-subsystem-radiator-assembly-design-development-951651)
- Lithium-hydride heat storage: [OSTI 869365](https://www.osti.gov/servlets/purl/869365), [DTIC ADA190689](https://apps.dtic.mil/sti/pdfs/ADA190689.pdf)
- Airborne Laser turret: [Laser Focus World](https://www.laserfocusworld.com/test-measurement/research/article/16550016/the-airborne-laser-shoots-for-ballistic-missile-defense), [Wikipedia](https://en.wikipedia.org/wiki/Boeing_YAL-1)
- Space-Based Laser: [GlobalSecurity](https://www.globalsecurity.org/space/systems/sbl.htm), [NASA NTRS 19950007681](https://ntrs.nasa.gov/api/citations/19950007681/downloads/19950007681.pdf)
- Whipple shields: [NASA NTRS 20230014548](https://ntrs.nasa.gov/api/citations/20230014548/downloads/NextGenerationKevlar_DuPontNASA_IOC2_6013_Full.pdf), [Wikipedia](https://www.wikipedia.org/wiki/Whipple_Shield)
