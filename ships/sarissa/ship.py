"""Sarissa-class ACS: an uncrewed fusion-drive warship, in two variants.

This file is the whole definition of the ship: which parts, in what order, with what dimensions, and
what is mounted where. The parts come from shipkit/parts; DESIGN.md beside this file explains the
reasoning. Build it with tools/build.py:

    blender --background --factory-startup --python tools/build.py -- --ship sarissa --variant long
"""
from math import radians

from shipkit.ship import Ship
from shipkit.parts import units
from shipkit.parts.engine import FusionEngine
from shipkit.parts.shield import ShadowShield
from shipkit.parts.power import PowerModule
from shipkit.parts.spine import Spine
from shipkit.parts.tanks import TankCluster
from shipkit.parts.weapons import WeaponsModule
from shipkit.parts.bus import ForwardBus
from shipkit.parts.turret import LaserTurret

NAME = "Sarissa-class ACS"
TAGLINE = "Uncrewed fusion-drive warship"

VARIANTS = {
    "standard": {
        "label": "Standard", "banks": 2,
        "specs": [["Length", "125.9 m"], ["Tanks", "14 × 105 m³"], ["Hydrogen", "104 t"], ["Loaded mass", "≈ 590 t"], ["Cruise Δv", "≈ 19 km/s"]],
    },
    "long": {
        "label": "Long-range", "banks": 3,
        "specs": [["Length", "141.4 m"], ["Tanks", "21 × 105 m³"], ["Hydrogen", "155 t"], ["Loaded mass", "≈ 660 t"], ["Cruise Δv", "≈ 27 km/s"]],
    },
}
COMMON_SPECS = [
    ["Diameter", "10.7 m"], ["Radiator span", "28 m"], ["Engine", "D–He3 fusion, 750 MW"], ["Main laser", "3 MW, 3 m aperture"],
    ["Missiles", "64, cold-ejected"], ["Point defence", "4 guns, 4 lasers"], ["Crew", "none"],
]

# Build options a caller may change (tools/build.py --set name=value).
# tank_width is the radial scale of the tank cluster: 1.6 / 1.3 gives 3.2 m tanks in a 10.7 m cage; 1.0 is
# the earlier slim ship (2.6 m tanks, 8.7 m cage). The specs above are for the wide cluster.
TANK_WIDTH = 1.6 / 1.3
OPTIONS = {"turret_roll": 104.0, "turret_nod": 43.0, "tank_width": TANK_WIDTH}

PD_GUN_AIM = {  # azimuth, elevation in degrees
    "PD_fwd_dorsal": (-35, 28), "PD_fwd_ventral": (20, 15), "PD_aft_dorsal": (150, 35), "PD_aft_ventral": (-160, 10),
}


def build(variant="standard", deploy=1.0, plume=False, turret_roll=104.0, turret_nod=43.0, tank_width=TANK_WIDTH):
    v = VARIANTS[variant]
    ship = Ship(NAME, class_word="SARISSA", hull_number="ACS-04", root_name="Sarissa_ACS")
    ship.add(FusionEngine(plume=plume))
    ship.add(ShadowShield())
    ship.add(PowerModule())
    ship.add(Spine(bays=7, deploy=deploy))
    ship.add(TankCluster(banks=v["banks"], width=tank_width))
    ship.add(WeaponsModule(deploy=deploy), gap=0.1)
    ship.add(ForwardBus())
    ship.add(LaserTurret(roll=radians(turret_roll), nod=radians(turret_nod)))

    for name, (az, el) in PD_GUN_AIM.items():
        units.pd_gun(ship, name, ship.mounts[name], az=radians(az), el=radians(el))
    for i in range(4):
        units.pd_laser(ship, f"PDLaser_{i + 1}", ship.mounts[f"PDLaser_{i + 1}"], az=radians(40 + 70 * i), el=radians(25 + 10 * i))
        units.rcs_pod(ship, f"ThrusterPod_Fwd{i + 1}", ship.mounts[f"ThrusterPod_Fwd{i + 1}"])
        units.rcs_pod(ship, f"ThrusterPod_Aft{i + 1}", ship.mounts[f"ThrusterPod_Aft{i + 1}"])
    units.dish(ship, "CommDish_Dorsal", ship.mounts["CommDish_Dorsal"], az=radians(30), el=radians(35))
    units.dish(ship, "CommDish_Ventral", ship.mounts["CommDish_Ventral"], az=radians(-50), el=radians(55))
    return ship


# ---- cameras for the stills ---------------------------------------------------------------------------
# name: (location, target, focal length), drawn for the standard ship. Cameras that look at the
# forward end move with it when the tank section is longer.
CAMS = {
    "hero_front": ((196, -96, 48), (67, 0, -3), 78),
    "hero_rear":  ((-66, -84, 40), (54, 0, -2), 64),
    "side":       ((63, -330, 0), (63, 0, 0), 92),
    "top":        ((63, 0, 330), (63, 0, 0), 92),
    "engine":     ((-16, -22, 10), (9, 0, 0), 50),
    "power":      ((14, -24, 13), (27, 0, 0), 50),
    "spine":      ((30, -42, 26), (47, 0, 0), 50),
    "radiators":  ((33, -34, 9), (46, -4, 0), 40),
    "weapons":    ((126, -24, 15), (104, 0, 0), 50),
    "turret":     ((138, -14, 7), (122.5, 0, 0), 50),
    "turret2":    ((134, -8, 12), (123, 0, 0), 45),
    "tanks":      ((70, -40, 14), (83, 0, 0), 50),
    "nose_on":    ((250, -18, 14), (63, 0, 0), 150),
    "combat":     ((178, -70, -34), (70, 0, 0), 85),
    # detail close-ups
    "d_coils":    ((9.5, -7.5, 4.5), (13.0, 0, 0.6), 35),
    "d_nozzle":   ((-3.5, -8.5, 5.5), (5.0, 0, 0.5), 35),
    "d_shield":   ((25.5, -9.0, 6.0), (21.5, 0, 0.5), 35),
    "d_drums":    ((33.0, -9.5, 7.5), (27.0, 0, 0.8), 35),
    "d_spine":    ((49.5, -6.5, 6.0), (55.0, 0, 1.2), 35),
    "d_bay":      ((38.0, -9.0, 4.0), (40.5, -2.0, 0.3), 35),
    "d_dome":     ((60.5, -13.5, 7.5), (70.0, -1.8, 0.8), 35),
    "d_inter":    ((75.5, -13.5, 8.5), (82.3, -2.2, 1.8), 35),
    "d_battery":  ((108.5, -9.5, 9.0), (103.5, -2.0, 2.5), 35),
    "d_dorsal":   ((112.0, -7.0, 10.5), (105.5, 0, 4.2), 35),
    "d_bus":      ((122.0, -10.0, 7.5), (114.5, -1.5, 1.5), 35),
    "d_turret":   ((130.5, -8.5, 6.5), (123.0, 0, 0.5), 35),
    "d_gun":      ((112.8, -4.2, 7.6), (109.4, 0, 4.9), 35),
    "d_pod":      ((101.5, -9.5, 8.2), (97.6, -3.8, 3.8), 35),
    "d_dish":     ((77.0, -6.5, 11.5), (82.3, 1.2, 6.8), 35),
    "d_tanks":    ((62.0, -16.5, 8.5), (73.5, -1.8, 0.4), 35),
    "d_tank2":    ((101.0, -15.0, 7.0), (90.5, -2.6, 0.4), 35),
    "d_gun2":     ((106.0, 5.5, 7.2), (109.3, 0, 4.9), 35),
    # fixed-scale views for comparing the two variants (not auto-framed)
    "side_cmp":   ((71, -330, 0), (71, 0, 0), 78),
    "top_cmp":    ((71, 0, 330), (71, 0, 0), 78),
}
# cameras that frame the whole ship: name -> margin
FIT = {"hero_front": 0.05, "hero_rear": 0.05, "side": 0.04, "top": 0.04, "nose_on": 0.08, "combat": 0.05}
HERO = "hero_front"
# how far each camera moves with the nose of a longer ship (1 = all the way)
CAM_SHIFT = {n: 1.0 for n in ("weapons", "turret", "turret2", "d_battery", "d_dorsal", "d_bus", "d_turret", "d_gun",
                              "d_gun2", "d_pod", "d_tank2", "hero_front", "nose_on", "combat")}
CAM_SHIFT.update({"side": 0.5, "top": 0.5, "tanks": 0.5})


def cameras(ship):
    """(cameras, fit margins) for the ship as built."""
    tanks = ship.part("Tanks")
    dx = tanks.extra_length
    cams = dict(CAMS)
    aft_mid, fwd_mid = tanks.mid_frames[0], tanks.mid_frames[-1]
    cams["d_inter2"] = tuple(tuple(c + (fwd_mid - 82.275 if i == 0 else 0.0) for i, c in enumerate(p)) for p in CAMS["d_inter"][:2]) + (35,)
    cams["d_bank"] = ((aft_mid + 9.0, -17.0, 9.5), (aft_mid + 0.5, -2.0, 0.6), 30)     # along the section, over a mid frame
    for name, f in CAM_SHIFT.items():
        loc, tgt, lens = cams[name]
        cams[name] = ((loc[0] + f * dx, loc[1], loc[2]), (tgt[0] + f * dx, tgt[1], tgt[2]), lens)
    return cams, FIT


# ---- views offered in the interactive viewers, after the whole-ship ones --------------------------------
def views(ship):
    """[{"name", "pos", "tgt"}] in ship axes, placed for the ship as built."""
    cams, _fit = cameras(ship)
    dx = ship.part("Tanks").extra_length
    out = [{"name": "Bow", "pos": [162 + dx, -9, 6], "tgt": [112 + dx, 0, 0]}]
    for label, cam in (("Engine", "engine"), ("Radiators", "radiators"), ("Tanks", "tanks"), ("Weapons", "weapons"), ("Turret", "turret")):
        pos, tgt, _lens = cams[cam]
        if cam == "tanks":                    # a longer tank section needs more room
            k = 1 + 0.45 * dx / 15.45
            pos = tuple(t + (p - t) * k for p, t in zip(pos, tgt))
        out.append({"name": label, "pos": list(pos), "tgt": list(tgt)})
    return out


# ---- the sets of stills tools/render_all.sh makes: set -> [(file prefix, deploy, cameras)] ---------------
# A camera listed as "name@variant" is only rendered for that variant.
STILLS = {
    "wide": [
        ("cruise", 1.0, ["hero_front", "hero_rear", "side", "top", "turret", "weapons", "engine", "power", "radiators"]),
        ("combat", 0.0, ["combat", "nose_on", "hero_front", "spine", "d_spine"]),
        ("deploying", 0.45, ["spine"]),
    ],
    "close": [
        ("detail", 1.0, ["d_tanks", "d_tank2", "d_coils", "d_nozzle", "d_shield", "d_drums", "d_spine", "d_bay", "d_dome",
                         "d_inter", "d_battery", "d_dorsal", "d_bus", "d_turret", "d_gun", "d_gun2", "d_pod", "d_dish",
                         "d_inter2@long", "d_bank@long"]),
    ],
}
