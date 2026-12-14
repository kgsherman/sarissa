"""Example: a small uncrewed propellant tender, built from the same parts as the Sarissa.

This file is here to show how a second ship is put together, and as a starting point to copy. It
uses library parts in a different arrangement (a shorter spine, three tank banks, no weapons module
or main turret) and defines one part of its own, the nose cap, to show how a new part is written
with the toolkit. DESIGN_LANGUAGE.md at the repository root explains the rules it follows.

    sh tools/run.sh build.py --ship example_tender --save auto --cams hero_front
"""
from math import pi, radians

from shipkit.geo import MB, T, RY, RX, radial_frame, X
from shipkit.ship import Ship, Part
from shipkit.parts import units
from shipkit.parts.ref import X_BUS
from shipkit.parts.engine import FusionEngine
from shipkit.parts.shield import ShadowShield
from shipkit.parts.power import PowerModule
from shipkit.parts.spine import Spine
from shipkit.parts.tanks import TankCluster
from shipkit.parts.bus import ForwardBus

NAME = "Tender (example)"
TAGLINE = "Uncrewed propellant tender"

VARIANTS = {
    "standard": {
        "label": "Standard",
        "specs": [["Tanks", "21 × 69 m³"], ["Hydrogen", "103 t"], ["Radiator bays", "4 per side"]],
    },
}
COMMON_SPECS = [["Engine", "D–He3 fusion, 750 MW"], ["Point defence", "2 guns, 2 lasers"], ["Crew", "none"]]


class NoseCap(Part):
    """Closes the forward bus where a warship would carry its turret: an armoured collar, a berthing
    ring for another ship's servicing arm, and a grapple fixture. Drawn at the forward face of the
    reference bus, so it goes straight after a ForwardBus."""
    NAME = "NoseCap"
    X0 = X_BUS[1]
    LENGTH = 0.9
    NOTES = [[r"^NoseCap", "Nose cap", "Armoured cap with a berthing ring and a grapple fixture"]]

    def build(self, ship, mount):
        x = self.X0
        mb = MB("NoseCap")
        # the same collar a turret would bolt to, closed by a flat armoured face
        mb.lathe([(x, 1.7), (x, 2.3), (x + 0.35, 2.3), (x + 0.58, 2.08), (x + 0.58, 0.0)], mat='paint_grey', segs=72)
        mb.bolt_circle(2.18, 48, x + 0.36, r=0.028, h=0.035)
        mb.curved_plates(x + 0.02, x + 0.33, 2.3, 16, 1, mat='paint_white', thick=0.025, gap=0.035, arc_sub=4)
        # berthing ring with three guide petals, and the hatch behind it
        mb.ring(x + 0.58, x + 0.84, 0.62, 0.86, mat='alu', segs=48, chamfer=0.02)
        mb.bolt_circle(0.74, 24, x + 0.845, r=0.02, h=0.025)
        mb.cyl(0.62, 0.04, loc=(x + 0.6, 0, 0), axis=X, mat='paint_dark', segs=40)
        for j in range(3):
            mb.push(radial_frame(radians(90 + 120 * j), x + 0.84, 0.74))
            mb.box((0.3, 0.26, 0.03), loc=(0.14, 0, -0.1), mat='alu', rot=RY(radians(20)))
            mb.pop()
        mb.box((0.012, 0.5, 0.07), loc=(x + 0.59, 0, 1.25), mat='hazard')
        to_fwd = RY(pi / 2)                               # frames whose +Z points out of the nose
        mb.grapple(T((x + 0.58, 1.35, 0)) @ to_fwd)
        mb.light(T((x + 0.58, -1.35, 0.5)) @ to_fwd, mat='light_white')
        mb.light(T((x + 0.58, -1.35, -0.5)) @ to_fwd, mat='light_red')
        mb.text(ship.hull_number, 0.3, matrix=T((x + 0.585, 0, -1.3)) @ to_fwd @ RX(0) @ T((0, 0, 0)), mat='stencil_black')
        mb.build(parent=mount)


def build(variant="standard", deploy=1.0, plume=False):
    ship = Ship(NAME, class_word="TENDER", hull_number="AOT-11", root_name="Tender")
    ship.add(FusionEngine(plume=plume))
    ship.add(ShadowShield())
    ship.add(PowerModule())
    ship.add(Spine(bays=4, panels=[2, 3, 4, 5], deploy=deploy))
    ship.add(TankCluster(banks=3))
    ship.add(ForwardBus(), gap=0.1)
    ship.add(NoseCap())

    units.pd_gun(ship, "PD_aft_dorsal", ship.mounts["PD_aft_dorsal"], az=radians(150), el=radians(35))
    units.pd_gun(ship, "PD_aft_ventral", ship.mounts["PD_aft_ventral"], az=radians(-160), el=radians(10))
    for i in (0, 2):                                      # two of the four laser pads on the tank cage
        units.pd_laser(ship, f"PDLaser_{i + 1}", ship.mounts[f"PDLaser_{i + 1}"], az=radians(40 + 70 * i), el=radians(25))
    for i in range(4):
        units.rcs_pod(ship, f"ThrusterPod_Fwd{i + 1}", ship.mounts[f"ThrusterPod_Fwd{i + 1}"])
        units.rcs_pod(ship, f"ThrusterPod_Aft{i + 1}", ship.mounts[f"ThrusterPod_Aft{i + 1}"])
    units.dish(ship, "CommDish_Dorsal", ship.mounts["CommDish_Dorsal"], az=radians(30), el=radians(35))
    return ship
