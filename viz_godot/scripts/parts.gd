extends RefCounted
## Plain-language names for the objects in the model, looked up from the Blender object name.

# [pattern, title (%s = first capture), description]
const TABLE := [
	["^RM_Tank_(\\d+)", "Reaction-mass tank RM / %s", "69 m³ of liquid hydrogen at 20 K, 2.6 m across"],
	["^TankCage_Frames", "Tank cage ring frame", "Carries the rails and tank cradles; mid frames mount the laser directors and dishes"],
	["^TankCage_Rails", "Tank cage rail", "Six rails carry the thrust past the tanks, with propellant lines and cable raceways"],
	["^TankCage_Plumbing", "Tank plumbing", "Feed and vent ring manifolds, cryocoolers, vent tees and the fill umbilical"],
	["^TankCage_Adapter", "Tank section adapter", "Spine-to-cage struts, helium pressurant bottles and the main feed valve"],
	["^MagneticNozzle", "Magnetic nozzle", "Three superconducting coil hoops instead of a bell; the plasma never touches metal"],
	["^Engine", "Fusion engine", "750 MW linear D–He3 field-reversed machine: vacuum vessel, solenoid cryostats, RF heating antennas"],
	["^ShadowShield", "Shadow shield", "7 m disc, tungsten aft and lithium hydride forward; everything ahead of it sits in its shadow"],
	["^PowerModule", "Power and heat-sink module", "Four closed-Brayton turbo-alternators and six lithium heat-sink drums"],
	["^Spine", "Spine truss", "2.6 m square truss carrying seven radiator bays per side, the coolant mains and the servicing arm"],
	["^MainRad_[PS]\\d+_Panel", "Main radiator panel", "Carbon–carbon heat-pipe panel running at about 1,250 K"],
	["^MainRad_[PS]\\d+_Arm", "Radiator scissor arm", "Scissor arm that folds the panel stack, as on the ISS radiators"],
	["^MainRad_[PS]\\d+_(Door|Hinge)", "Radiator bay door", "Armoured door that closes over the stowed panels"],
	["^MainRad", "Main radiator bay", "Housing for one folded stack of radiator panels"],
	["^ServiceRad_[PS]\\d+_Panel", "Service radiator panel", "White 450 K loop for the weapons and electronics"],
	["^ServiceRad", "Service radiator", "Low-temperature loop for the weapons module"],
	["^WeaponsModule", "Weapons module", "64 cold-ejected missiles in four batteries, water thermal store, gun magazines"],
	["^ForwardBus", "Forward bus", "Laser generator bank, computer vault, radar faces, infrared sensors and star trackers"],
	["^LaserTurret", "Main laser turret", "3 MW fibre laser, 3 m beam director, full-sphere coverage by roll and nod"],
	["^PDLaser", "Point-defence laser director", "One of four on the tank cage"],
	["^PD_", "Point-defence gun mount", "One of four gun mounts, each with its own tracking radar"],
	["^CommDish", "High-gain antenna", "Steerable dish for the command link"],
	["^ThrusterPod", "Thruster pod", "Attitude-control thrusters"],
	["^Decal|^txt_", "Hull marking", "Stencilled lettering"],
]

static var _compiled: Array[RegEx] = []


## Returns [title, description] for a Blender object name.
static func describe(part_name: String) -> PackedStringArray:
	if _compiled.is_empty():
		for row: Array in TABLE:
			_compiled.append(RegEx.create_from_string(row[0]))
	for i in TABLE.size():
		var m := _compiled[i].search(part_name)
		if m != null:
			var title: String = TABLE[i][1]
			if title.contains("%s"):
				title = title % m.get_string(1)
			return PackedStringArray([title, TABLE[i][2]])
	return PackedStringArray([part_name.replace("_", " "), ""])
