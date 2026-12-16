# The design language

The rules that make a ship belong to this world. They apply to any ship built with `shipkit`.
`ships/sarissa/DESIGN.md` shows them worked through for one ship, with the numbers and sources;
`shipkit/README.md` is the reference for the code.

The one-line version: **these are machines built from hardware that exists or has flown as a
prototype, and you can see how they work.** Nothing is styled. Every shape is there because of
physics, manufacturing or servicing.

The rules come in three layers:

- **Ground rules** (section 1) hold for every ship in the world.
- **Rules that depend on the ship** (section 2) apply when a ship has the thing they are about: a
  reactor, a crew, a chemical engine. A ship's design document says which apply.
- **Families** (section 2) are ships that share an anatomy. The Sarissa and the ships built on its
  propulsion unit are one family; a ship of a different kind starts another.

Sections 3 to 8 hold for every ship unless they say otherwise.

## 1. Ground rules

| Rule | What it means for a design |
|---|---|
| Fusion is the only conceit | Fusion reactors and fusion rockets exist. Nothing else is invented: no reactionless drives, energy shields, exotic materials, or gravity without spin or thrust. **Not every ship has a fusion engine.** A ship uses the propulsion and power its job calls for, and anything that is not fusion is real: chemical rockets, electric thrusters, solar arrays, fuel cells, or any other system the design document can tie to hardware that exists or has flown as a prototype. |
| Real hardware, first-order physics | Every subsystem is sized from published figures and first-order physics, and the ship's design document names the hardware it is based on. |
| Crew only where the job needs people | Ships are uncrewed unless the design document says what the people aboard are there to do. An uncrewed ship has no pressurised volume, windows, airlocks or life support; its brain is a small armoured computer vault, and it is laid out for a servicing arm. A crewed ship follows the crew rules in section 2. |
| Launchable today | Every module fits a heavy-lift fairing (8.4 m) and is assembled in orbit, like the ISS truss. Structures wider than that go up in pieces and say so in their joints. |
| Mostly propellant | Any rocket needs reaction mass, and on most ships the tanks are the largest thing. Liquid hydrogen is 71 kg/m³, liquid methane 422, liquid oxygen 1,141: the propellant sets the shape of the ship. |
| Heat has to go somewhere | Every watt made aboard leaves through a radiator. Size the radiators from the heat load. On a ship with megawatts to reject they set its size (section 2). |
| Everything has a job | No part is decoration. If you cannot say what an object does, how it is held on and what feeds it, it does not go on. Each ship's design document lists its parts with their reasons. |

### What the fusion drive cannot do

The fusion engine is what the world is built round, and its limits are why the world needs other
ships. The figures are the Sarissa's (`ships/sarissa/DESIGN.md`), first-order:

- **It pushes gently.** 9 kN in cruise and 37 kN with extra hydrogen in the nozzle: 1.5 and 6.5
  thousandths of a g on a 590 t ship. It cannot land or lift off, and it leaves a low orbit in a
  spiral that takes days.
- **It is big.** The engine is 19 m long and makes 750 MW. Nothing small carries one.
- **It irradiates everything outside its shadow cone.** It cannot burn beside a station, a
  surface base or another ship's flank.

Those gaps are where the rest of the ecosystem lives: chemical stages for fast transfers and
landings, tugs and tenders that work close to things, small craft of every kind. A new ship's design
document says which gap it fills, or why its job is worth a fusion engine.

## 2. What depends on the ship

A ship's design document opens by saying which of these apply to it.

| If the ship | Then |
|---|---|
| has a reactor | It has a shadow shield, everything forward of it stays inside the shadow cone, and no semiconductors sit aft of the shield (below). |
| rejects megawatts of heat | Radiator area sets the size of the ship. The radiators run hot and are the widest thing on it. |
| fights | Radiators are fragile, so they fold into armoured bays and the ship lives off heat sinks while it is being shot at. Armour is spaced plate over what is vulnerable. It can turn its smallest face to a threat. |
| carries cryogenic propellant | Tanks wear foil blankets and stay out of the sun: shades, low-conductance struts, cryocoolers or a stated boil-off rate. |
| burns chemical propellant | Bell nozzles, gimbals, turbopumps and feed lines are on show, with the thrust structure that carries them. A tank wall may carry thrust, as on a real upper stage. |
| has no reactor | It shows where its power comes from: solar arrays, fuel cells, batteries, each sized for the load. |
| meets an atmosphere | An aeroshell or heat shield is allowed, shaped by the entry and nothing else. |
| lands | Legs, footpads and engine clearance for the surface it lands on. |
| carries crew | The crew rules below. |

### Ships with a reactor

- **The shadow cone.** The reactor is unshielded except for one disc, the shadow shield, between it
  and the rest of the ship. Everything forward of the shield must sit inside the cone that runs from
  the aft end of the plasma column past the shield's rim. This is why radiator wings taper toward
  the stern. Parts declare their widest points and the build reports anything outside the cone.
- **No semiconductors aft of the shield.** RF generators, power conditioning, cryo-compressors and
  computers sit forward of it and feed the engine through penetrations. Out by the reactor there is
  only structure, magnets, plumbing and radiation-hard sensors.

### Ships with crew

- **People are a payload with a job.** The design document says what they do that a machine would
  not, how many there are and for how long. That sets the pressurised volume.
- **The pressure hull is a real one.** Cylinders with domed ends, at diameters that have flown (ISS
  modules are 4.2 to 4.5 m) and that fit the fairing. It is the one place where skin is the
  structure, and it still wears debris shielding and blankets on stand-offs.
- **Radiation decides where they live.** As far from a reactor as the ship allows and deep inside
  its cone; behind propellant, water or stores on the sunward side; with a storm shelter for solar
  events. The design document states the dose.
- **Life support is visible hardware.** Its own white radiators, gas and water tanks, vents, and an
  airlock or docking port at a standard size (the international docking standard passes 0.8 m).
- **Windows are few, small and shuttered**, and each has a job: docking, watching an arm work,
  looking at the ground. Ships are flown from screens.
- **Handrails and foot restraints follow the paths people take outside**, and nowhere else. The
  rest of the ship is still laid out for an arm.
- **Weight comes only from thrust or spin.** Decks are laid out for whichever the ship has, or for
  free fall. A spin section states its radius and rate.

### Families

A ship is a stack along its thrust axis. Thrust runs up the middle; anything that must stay cold or
stay alive goes as far from the engine as it can. Within that, ships that share an anatomy form a
family, and a new ship of the family keeps the family's order.

A ship that fits no family starts one: its design document lays out its own anatomy, stern to nose,
with the reason for each section. The anatomy moves into this file when a second ship uses it.

#### The fusion line ships

The Sarissa, the Peltast and the example tender. All three have a reactor and megawatts to reject,
and carry cryogenic hydrogen; none has crew. The Sarissa fights.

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

What changes from ship to ship is how long each section is, which mission modules it carries and
what is mounted on them. Between the engine and the tanks you can see through the ship.

Proportions that recur in this family: 4.8 m spine bays; tanks in rings of six round one (3.2 m
across on the Sarissa, 2.6 m as the kit default); radiator panels 4.4 m × 1.55 m (main) and
3.2 m × 1.4 m (service).

## 3. Structure and shape

- **Trusses, cages and ring frames, not hulls.** Skin appears only where it does a job: armour over
  something vulnerable, a sun shade over something cold, the wall of a tank or a pressure hull, an
  aeroshell.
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
  faces for equipment). Compound curves appear only where physics makes them: tank and pressure-hull
  domes, nozzles, reflectors, optics, aeroshells.
- **Sized for an arm, not a hand.** Grapple fixtures, colour-coded chips and clocking marks where a
  servicing robot needs to find things. No handrails, ladders or hatches sized for people, except
  along the crew paths of a crewed ship.
- **Repetition is honest.** Identical units (guns, thruster pods, radiator panels, tanks) are the same
  part repeated, as they would be in production. Variety comes from wear and finish, not from
  redesigning each copy.

Proportions that recur everywhere: plate armour panels about 1 to 2 m across; bolts 2 to 6 cm.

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

A ship that needs a finish the table lacks (solar cells, an ablator) adds it here with its job.

There are no image textures. Wear is restrained: these are maintained machines, not wrecks. Plates
differ slightly from their neighbours; there is edge wear, a little grime in corners, heat
discolouration near hot parts. No rust, no battle damage, no dirt streaks from weather that does
not exist.

## 5. Markings

- **Stencilled capitals**, black on light surfaces, white on dark, red for danger.
- **Hull number** near the nose (on the forward bus of a fusion line ship): class letters, a hyphen
  and two digits (`ACS-04`).
- **Labels say what a thing is and what is in it**, in fields separated by three spaces:
  `RADIATOR BAY 3P   4 PANEL   1250 K`, `GHe  310 BAR`, `FRAME 2   MID`. Repeated items are numbered;
  `P` and `S` mark port and starboard.
- **Units and hazards are stated**: temperatures, pressures, `DANGER  CLASS 4 LASER`.
- **Hazard stripes** (yellow and black) on the edges of doors and anything that moves.
- **Colour chips**: small orange and red rectangles mark fill, vent and sensor stations and frame
  clocking for a servicing arm's cameras.
- No insignia, slogans, nose art or decorative stripes.

## 6. Pictures

Stills use one hard sun, a black sky, and blue earthshine from a procedural Earth below. Every ship
is shown in the states it works in, at least two when anything on it moves or burns. The fusion line
ships show **cruise** (radiators deployed and glowing, engine burning) and **combat** or stowed
(radiators behind their doors); another ship names its own in its design document (burning and
coasting, stowed and deployed, docked). Wide views frame the whole ship; close-ups each show one
assembly and how it works. The interactive viewers use the same sun direction and Earth.

## 7. Designing a new ship

1. **Start from the mission and the physics.** Work out what the ship does and which gap it fills
   (section 1). Choose its propulsion and power for that job, and decide whether it needs people.
   Then size it: thrust and Δv, propellant mass, power and waste heat, radiator area, what must be
   carried. Write this down as the ship's `DESIGN.md` before modelling, with sources for the
   hardware it is based on.
2. **Say which rules apply** (the table in section 2) and which family it belongs to. Lay out the
   stack in the family's order, or, for the first ship of a new kind, in an order of its own with a
   reason for each section. Decide each section's length.
3. **Use library parts where the hardware would be the same** (engine, shield, power module, spine,
   radiators, tank cluster, bus, guns, pods, dishes) with their dimensions set for this ship. The
   library so far is the fusion line ships' hardware.
4. **Write new parts for what is new**, with the toolkit, following sections 3 to 5. Give every
   object a job and a name that says what it is.
5. **Check it**: nothing outside the shadow cone if there is a reactor, everything that folds does
   so without collisions, every module has a load path to its neighbours.
6. **Look at it from every side** in renders, close up, before calling it done. Then check the
   viewers in motion.

## 8. What does not belong

Aerodynamic shapes, wings or fins on a ship that never meets an atmosphere. Windows, hatches or
handholds on an uncrewed ship; picture windows or a glass bridge on a crewed one. Weight without
thrust or spin. Smooth seamless hulls. Glowing trim, coloured accent lighting. Greebles: detail
with no function. Weapons or engines without visible mounts, feeds and cooling. Symmetry for its
own sake where the function is not symmetric. Anything that could not be built, launched and bolted
together with today's methods, apart from the fusion engine itself.
