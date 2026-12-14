# Peltast-class communications and electronic-warfare ship: design plan

An uncrewed, unarmed ship that listens, relays and jams for a Sarissa squadron, built on the
Sarissa's propulsion unit. It is the first ship built from `shipkit` after the Sarissa.
**Everything aft of the nose is the Sarissa's hardware at full size**; what is new is the fuselage
forward of the truss, the signals module, the 22 m dish, and the three things that mark it out from
a warship: a layered shade, four direction-finding booms and two jamming array wings.

This note covers the design pass, the first geometry pass and the detail pass on the dish. Section 7 records the earlier
layouts. `DESIGN_LANGUAGE.md` at the repository root gives the rules; `ships/sarissa/DESIGN.md`
has the sources for the shared hardware.

## 1. Mission

- **Relay.** Keep a high-rate link between a squadron and a distant base through one large,
  narrow beam, and cross-links to the ships around it through two small dishes and laser
  terminals.
- **Listen.** Collect signals over many bands with the big dish and a farm of small antennas, and
  find where they come from with four receivers on booms, 43 m apart.
- **Jam.** Put high-power noise or deception on a chosen bearing with two large two-sided array
  wings that cover both sides of the ship, two small arrays aft, or the big dish in a pencil beam.

It carries no weapons. It stays behind the ships it serves and depends on them for defence.

## 2. Reference hardware

| What | Real reference | Used here |
|---|---|---|
| Dish pointing | X-Y (cross-axis) antenna mounts, used on ground stations because they have no blind spot overhead; two-axis antenna pointing mechanisms with harmonic drives on communication satellites | Fork, cardan ring and hub on the nose: yaw and pitch, 20° either way |
| Main dish | Northrop Grumman AstroMesh perimeter-truss reflectors (6 m on SMAP, 9 m on Inmarsat-4, 22 m on SkyTerra-1); Harris radial-rib unfurlable reflectors (TDRS, 4.9 m; larger classified ones) | 22 m gold-plated knitted mesh on 24 folding truss ribs inside a perimeter truss ring, stayed to the hub and the feed as on NASA Langley's 15 m hoop-column antenna |
| Feed | Multi-beam phased-array feeds on mobile-communication satellites | Octagonal array at the prime focus on a mast, steering the beam a few degrees electronically |
| Jamming arrays | Active electronically scanned arrays; shipboard SLQ-32 / SEWIP transmit faces; the folding planar radar antennas of Sentinel-1 (12.3 × 0.8 m) and RADARSAT-2 (15 × 1.4 m) | Two wings of three folding panels, tiled on both faces, dorsal and ventral; small faces on the power module's pylons |
| Direction finding | Interferometer baselines on deployable masts: the 60 m ADAM mast of the Shuttle Radar Topography Mission, the 10 m mast of NuSTAR | Four 18.5 m lattice masts from canisters, a receiver cluster on each tip, a laser measuring where each tip is |
| Shade | The James Webb Space Telescope sunshield: five layers of aluminised Kapton E, 21 × 14 m, about 380 K on the hot side and 40 K on the cold | Five membranes on eight telescoping spreaders, 25.6 × 13.6 m, on the tank cage's forward frame |
| Antenna farm | Signals-intelligence aircraft and ships: horns, cavity-backed spirals, blades, whips | The same, on two diagonal faces of the signals module |
| Transmitter cooling | ISS heat-rejection radiators, as on the Sarissa's service loop | Two white folding arrays on a 450 K loop |

## 3. General arrangement

Stern to nose, 106 m long (the Sarissa is 126 m), 22 m across the dish, 28 m across the open
radiators:

| Station (m) | Section | Source |
|---|---|---|
| 0 – 19 | Magnetic nozzle and fusion engine | `FusionEngine` |
| 19 – 21 | Shadow shield | `ShadowShield` |
| 21 – 30.5 | Power and heat-sink module; a jamming array on each of its two pylons | `PowerModule`, new unit |
| 30.5 – 49.7 | Spine truss, 4 bays, a radiator bay each side of every bay, servicing arm on its rail | `Spine(bays=4)` |
| 49.7 – 65.2 | **Trunk**: octagonal fuselage, three more radiator bays each side, thrust fittings at its forward end | new part |
| 65.2 – 83.6 | Reaction mass: one bank of seven 3.2 m tanks in the Sarissa's cage | `TankCluster(banks=1, width=1.6/1.3, bulkhead=False)` |
| 83.6 – 86.6 | Forward adapter: strut cone from the six cage rails to the signals module | new, in the ship file |
| 83.6 – 85.2 | **Shade**: five membranes round the cage's forward frame, 25.6 m across the radiator plane and 13.6 m the other way | new, in the ship file |
| 86.6 – 94.2 | **Signals module**: array wings dorsal and ventral, four direction-finding booms, service radiators, antenna farm, cross-link dishes, computers | new part |
| 94.2 – 106.4 | **Nose dish**: gimbal, 22 m reflector, feed mast | new part |

## 4. First-order numbers

**Main radiators.** 110 MW, as on the Sarissa: 477 m² at 1,250 K, 70 of the 4.4 × 1.55 m panels
(116 MW). Four truss bays and three trunk bays, each with as many panels as the shadow cone allows:

| Bay | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| On | spine | spine | spine | spine | trunk | trunk | trunk |
| Panels per side | 2 | 3 | 4 | 5 | 6 | 7 | 8 |

**Propellant.** One bank of seven of the Sarissa's 3.2 m tanks, 105 m³ each: 732 m³, 51.8 t of
liquid hydrogen, in the Sarissa's cage, forward of every radiator.
- **Why the tanks moved.** An earlier layout carried four tanks beside the radiators, above and
  below the truss and the trunk. A strip-to-cylinder estimate put about 170 kW per metre of tank
  from each wing on them, megawatts per tank. Standing the hot panels 3 m off the hull on open
  links cut that by about half and cost two truss bays; it was still megawatts. A 20 K tank does
  not belong beside a 1,250 K panel. Forward of the radiators the tanks see the wings edge-on, past
  their own aft frame, as on the Sarissa. Stills of the side-tank layout are in `renders/side_tanks/`
  and `renders/slim_tanks/`.
- **Joins.** The cage's aft adapter was made for the four corners of a truss; the trunk grows four
  titanium outriggers on its diagonal faces to meet it. Forward, the cage ends in an open frame and
  a cone of twelve struts takes the six rails in to the eight corners of the signals module, with
  the cable trunk and the power bus down the middle.
- The tanks also stand between the engine and the electronics, as on the Sarissa.
- With one bank there is no mid frame, so the cryocoolers and vent tees sit on the aft frame. The
  hardpoints the Sarissa uses there for laser directors are empty.
- The truss has its servicing arm back.
- The thruster pods moved from the trunk to the cage's forward frame, 5.4 m off the axis.

**Mass and performance (rough).** No mass breakdown of the Sarissa exists; its dry mass is about
475 t. This ship keeps the propulsion unit, the radiators and one of the tank banks and drops
the weapons module with its water sink and missiles, the forward bus, the laser
and its turret and the guns; the trunk stands in for three spine bays. Dry mass is put at **about 353 t**: 330 t without tanks, seven tanks at about 1.7 t, about 6 t of cage, frames and adapters, and about 5 t for the array wings, booms and shade (most of it the wings, at about 40 kg per square metre of panel).

- Loaded: about 405 t.
- Δv, cruise: 98 km/s × ln(405 / 353) ≈ **13.5 km/s** (Sarissa: 19). It can keep up with a
  squadron of standard ships over most of a cruise.
- Acceleration, cruise: 9 kN / 405 t ≈ 2.3 milli-g (Sarissa: 1.5).

**Main dish.** 22 m aperture, focal length 8.8 m (f/D 0.4), surface 3.4 m deep.
- At 8.4 GHz (3.6 cm) with 55% efficiency: gain about 63 dBi, beam about 0.11° wide. That beam is
  190 km across at 100,000 km.
- **It steers.** The whole antenna (reflector, mast and feed together) rides on a two-axis
  gimbal: 20° either way in yaw and in pitch, so the beam reaches anywhere within 20° of the
  nose on one axis and about 28° on the diagonal. The feed steers the last few degrees
  electronically.
  - Why it is needed: the beam is 0.11° wide, so it must be held to about 0.01°. A hull with
    28 m radiator wings and seven part-full hydrogen tanks cannot be held that still with
    thrusters. The hull points roughly; the gimbal points finely. It also lets the ship hold
    the beam on a target while thrusting up to 20° off the line to it.
  - Why a cross-axis mount: an azimuth-elevation mount has a blind spot along its azimuth axis,
    which here would be straight ahead, the direction used most. Yaw and pitch axes crossed
    at right angles put the blind spots out to the sides, beyond the travel.
  - Why 20°: at both stops the reflector's trailing edge swings 2.4 m aft and still clears the
    service radiators by nearly 2 m; the rib trusses clear the fork by about 0.2 m. More travel
    needs a longer neck.
  - Loads are small. The antenna is put at about 1 t with its centre of mass 3 m ahead of the
    pivot: under 10 milli-g in combat mode that is about 300 N·m on the drives. A pin locks
    each axis for a burn.
  - Cables cross each axis through the hollow trunnion. No waveguide or coolant crosses: the
    amplifiers and their radiator are at the feed.
- Beyond the gimbal's travel the ship turns. The two small dishes and the arrays cover
  everything else.
- The mesh is pulled to shape by a net of cords over 24 truss ribs, three hoops and a perimeter
  ring. Back stays from the hub to every rib tip, and front stays from the feed to the rim,
  carry thrust loads: 2.6 milli-g in cruise, about 10 in combat mode.
- Two laser heads at the feed range on twelve retro-reflectors on the rim, to measure the figure as
  it warms and moves.

**Transmitters and their heat.** 150 kW of radio-frequency power on average, at about 40%
efficiency, leaves 225 kW of heat. Two white six-panel arrays on the signals module's flanks,
54 m² on the 450 K loop, reject about 225 kW at the Sarissa's service-radiator figure
(4.2 kW/m²). Bursts above that run from the thermal mass of the loop.

**Things that are in each other's way.**
- The open main wings, 14 m either side, sit 8 to 25 m behind the dish. The dish's back sees
  panels at 1,250 K; the mesh and ribs will run warm and the figure will move with it.
- Stowed for combat, the main radiators are out of the arrays' view; deployed, the wings block
  the diagonal arrays aft along the wing plane. The pylon arrays on the power module cover aft.
- The signals module is 56 m from the plasma behind the same shield as the Sarissa, whose
  forward equipment starts at 89 m: about two and a half times the dose rate.

## 5. New parts

**Shade.** The receivers work best cold and quiet, and the main radiators are neither.
- *Noise.* A dish feed spills a few percent of its pattern past the rim. Without a shade that
  spill looks back at 477 m² of panel at 1,250 K, where it should see a 3 K sky. Two percent of
  1,250 K is 25 K, about as much as a good receiver's whole noise budget.
- *Heat.* The panels face up and down, and the antennas sit ahead of them, so the view is oblique.
  My estimate is about 2 kW/m² of heat radiation at the shade's station, a little more than
  sunlight at Earth.
- *Why layers.* Each film is aluminised and radiates little. The gaps open toward the edge, so
  what does get through one layer is reflected out sideways between that layer and the next.
  JWST's five layers cut 200 kW to a fraction of a watt.
- *Shape.* It has to cover every line from a radiator panel to the dish rim. The radiators are
  28 m wide and flat, so the shade is wide across their plane (25.6 m) and narrow the other way
  (13.6 m). Eight spreaders; the edges sag inward between them as a tensioned film does.
- *Where.* On the forward frame of the tank cage, which fills the middle. The aft layer is bare
  polyimide (amber); the rest show their aluminised faces.
- The forward thruster pods went back to the trunk: on the cage's forward frame they would fire
  into the membranes.
- Not modelled: stowing. It would fold onto two pallets beside the cage, as JWST's does.

**Direction-finding booms.** Bearing on an emitter comes from the phase difference between two
receivers, and the fringe spacing is wavelength over baseline.
- At 1 GHz (0.3 m) across 43 m a fringe is 0.4°. Measuring phase to a fiftieth of a cycle gives
  about 0.008°, or 14 km at 100,000 km. The dish cannot do this: it sees one narrow beam at a time.
- Four booms on the diagonal faces give two crossed baselines, so bearings come in both axes.
- **Length is set by the shadow cone**: 18.5 m masts put the whip tips 22.6 m from the axis where
  the cone allows 23.0 m. SRTM flew a 60 m mast, so structure is not the limit.
- Each mast stows in a canister on the hull. A laser head beside the canister ranges on a
  retro-reflector under the tip, because a baseline is only useful if its length is known and
  a lattice mast bends when the ship thrusts.
- Tip: four spiral antennas looking fore, aft and across, a horn, a whip, the receiver electronics
  under a blanket and their small radiator.

**Jamming array wings.** Jamming power on a target grows with array area, and the old faces were
4.5 × 0.9 m.
- Two wings, dorsal and ventral, each 7.5 × 6 m in three folding panels, tiled on both faces:
  180 m² of radiating face against 16 m² before.
- They stand in the plane through the ship's axis, so their faces look to port and to starboard
  and each steers about 60° off its normal. Ahead is the dish's sector; astern is covered by the
  two pylon arrays on the power module.
- Looking sideways they see the service radiators edge-on, and they are behind the shade.
- Length is set by what is either side of them: the shade aft, and the back of the dish at full
  pitch forward. A collision test at eight slewed poses puts nothing closer than 0.65 m to the dish.
- Power is set by cooling, not area: the service radiators reject about 225 kW, so average
  radiated power is about 200 kW at 50% amplifier efficiency. Coolant manifolds run along each
  wing's root beam.
- The antenna farm moved from the dorsal and ventral faces to two diagonal faces to make room;
  the cross-link dishes moved to the other two.


**Trunk.** Octagonal fuselage, 2.6 m across the flats (the width of the truss),
15.5 m long. Aft adapter from the truss's four corners; three library radiator bays on each
flank; armour on the other six faces; grapple fixtures and valve panels on the diagonal faces;
four titanium outriggers at the forward end for the tank cage's adapter.

**Forward adapter.** Twelve carbon struts from the six rail ends of the tank cage to the eight
corners of the signals module's aft frame, 3 m long, with the cable trunk on the axis and the
power bus beside it.

**Jamming array (unit).** Two tiled transmit faces back to back on an A-frame over a finned
amplifier housing. Mounts on any frame.

**Signals module.** Octagonal, 6.4 m, then a 1.2 m taper to the dish hub.
- Diagonal faces: a direction-finding boom canister on each; the antenna farm on two, a cross-link dish on each of the other two.
- Dorsal and ventral faces: the pylons of the array wings, and the computer vault hatches.
- Flanks: a service radiator bay each.
- The farm: horns, spirals under radomes, blades and whips, a laser-communication terminal.
- Taper: infrared search blisters, star trackers, communication patches.

**Nose dish.** Three assemblies, fixed to moving:
- *Fork.* Adapter ring and pedestal bolted to the module; dorsal and ventral arms carry the yaw
  bearings. Yaw drive (a harmonic drive with two motors) on the dorsal arm, resolver on the
  ventral. Harness up each arm, end stops, a lock pin on each arm.
- *Cardan ring.* Turns in yaw on the fork and carries the pitch bearings: drive to port,
  resolver to starboard, harness round the ring both ways.
- *Antenna.* Hub drum through the ring with the rib-deployment drive on its aft end; 24 ribs,
  each a two-chord truss with a root hinge and a fold joint at half span; three hoops on both
  chords; perimeter truss ring of 48 bays with four reeling motors, twelve retro-reflectors and
  four navigation lights; 24 back stays with turnbuckles; feed mast (a square truss) with its
  harness; 12 front stays. The feed is an octagonal housing with the array tiles round the
  mast head, finned amplifier trays, two metrology heads, a forward radiator on heat pipes and
  a wide-beam acquisition horn.

Drawn deployed only: it does not fold in the model. Both gimbal axes are published as viewer
controls, like the Sarissa's laser turret, and as build options (`--set dish_yaw=16,dish_pitch=-12`).

## 6. As built (first geometry pass)

`ships/peltast/ship.py`: 105.96 m overall, 45 m across the boom tips, all 25 declared points inside the shadow cone,
including the dish rim with both gimbal axes at their stops.

| Part | From |
|---|---|
| `FusionEngine`, `ShadowShield`, `PowerModule`, `Spine(bays=4)` | library |
| Tanks | `TankCluster(banks=1, width=1.6/1.3, bulkhead=False)`, library |
| Radiator bays on the trunk and signals module | `radiators.build_array` with the library's panels |
| Thruster pods, cross-link dishes | `units.rcs_pod`, `units.dish` |
| `Trunk`, `forward_adapter`, `SignalsModule`, `NoseDish`, `jammer` | new, in the ship file |

Kit changes for this version: `Spine` takes `servicer`; the material library gains `mesh_gold`.
Both Sarissa variants still fingerprint identical. The detail pass on the dish changed no kit file.

## 7. Earlier layouts

Kept in `archive/`, with their stills under `renders/`:

| Definition | What it was | Why it was dropped |
|---|---|---|
| `ship_radiators_aft.py` | Picket drone, propulsion at 1/3 scale, radiators aft of two tank banks, 34.9 m | Read as a model, not a small ship: nothing on a shrunken part says it has been shrunk |
| `ship_scaled_one_bank.py` | The same with one tank bank aft and longer wings forward, 29.8 m | The same |
| `ship_escort.py` | Full-size hardware, four guns and eight missiles, two tanks, 70.4 m | Changed role: weapons off, dish on |

## 8. Not done in this pass

- Detail pass on the other new parts (trunk, signals module, jamming arrays) to the Sarissa's density.
- The gimbal's travel was checked by eye in renders at the stops, not by a collision test.
- The mesh is drawn opaque; real knitted mesh is see-through.
- A stowed dish and an unfurling animation; the shade, booms and wings do not fold either, so the stowed pose still shows them deployed.
- The shade's size was set by sight lines to the dish rim at rest; the boom tips and the slewed rim are partly outside its cover.
- A mass breakdown; the Δv figure rests on one rough number.
- The forward adapter and the trunk's outriggers are first-pass geometry; the empty hardpoints on the tank cage's aft frame want a use or removal.
- The class name still means "skirmisher", which no longer fits the role.
