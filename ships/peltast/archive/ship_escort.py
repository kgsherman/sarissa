"""Peltast-class Autonomous Combat Ship: a short gun-and-missile escort built on the Sarissa's propulsion unit.

Everything is the Sarissa's hardware at full size: the engine, shadow shield and power module, four
bays of its spine truss, its radiator bays and panels, two of its hydrogen tanks, its guns. What is
new is the fuselage forward of the truss (the Trunk), which carries the two tanks above and below and
three more radiator bays on its flanks, and the mission module on the nose. No lasers. DESIGN.md
beside this file has the sizing; archive/ has the two earlier, scaled-down layouts.

    sh tools/run.sh build.py --ship peltast --earth 1 --plume 1 --cams hero_front
"""
from math import pi, sin, cos, tan, atan, radians, sqrt
from mathutils import Vector, Matrix

from shipkit.geo import MB, T, S, RX, RY, RZ, polar, radial_frame, text_decal, X, Y, Z
from shipkit.ship import Ship, Part
from shipkit.parts import units, radiators
from shipkit.parts.common import _upright, _bolts_z
from shipkit.parts.engine import FusionEngine
from shipkit.parts.shield import ShadowShield
from shipkit.parts.power import PowerModule
from shipkit.parts.spine import Spine
from shipkit.parts import tanks as tanklib
from shipkit.parts.ref import SPINE_HALF

NAME = "Peltast-class ACS"
TAGLINE = "Uncrewed gun and missile escort"

VARIANTS = {
    "standard": {
        "label": "Standard",
        "specs": [["Length", "70.4 m"], ["Tanks", "2 × 69 m³"], ["Hydrogen", "9.8 t"],
                  ["Loaded mass", "≈ 350 t"], ["Cruise Δv", "≈ 2.8 km/s"]],
    },
}
COMMON_SPECS = [["Diameter", "8.4 m"], ["Radiator span", "28 m"], ["Engine", "D–He3 fusion, 750 MW"],
                ["Guns", "4 × 30 mm"], ["Missiles", "8, cold-ejected"], ["Lasers", "none"], ["Crew", "none"]]

SPINE_BAYS = 4                # enough truss for the radiators the engine needs (see DESIGN.md)
A = 1.3                       # octagonal hull, half distance across flats: 2.6 m, the width of a Sarissa tank
C8 = cos(pi / 8)
RC = A / C8                   # corner radius
W = 2 * A * tan(pi / 8)       # width of one face
AI = A - 0.07                 # inner wall; the armour plates stand off it
P_YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # prism xy -> hull yz, extruded along x
TO_Z = RY(-pi / 2)            # lathe axis (x) -> a frame's outward z


def oct_frame(k, x, r=A):
    """Frame on face k (0 = port, 2 = dorsal, 4 = starboard, 6 = ventral) at station x."""
    return radial_frame(radians(45 * k), x, r)


def face_plates(mb, k, xa, xb, nu, nv, ya=None, yb=None, **kw):
    """Spaced armour plates on face k from station xa to xb; ya..yb limit them across the face."""
    f = oct_frame(k, xa)
    ya = -W / 2 + 0.03 if ya is None else ya
    yb = W / 2 - 0.03 if yb is None else yb
    opts = dict(gap=0.035, thick=0.04, mat='panel_alu', bolts=0.08)
    opts.update(kw)
    mb.plates_on_quad(f @ Vector((0, ya, 0)), f.to_3x3() @ Vector((xb - xa, 0, 0)), f.to_3x3() @ Vector((0, yb - ya, 0)),
                      nu, nv, **opts)


# ---- the trunk ---------------------------------------------------------------------------------------------
XA = 0.7                      # aft adapter: the spine's four corners fan out to the first frame
BAY_PITCH = 4.8               # the Sarissa's radiator bay, with its 4.4 x 1.55 m panels
N_BAYS = 3
TANK_LEN = tanklib.BANK_LEN   # one Sarissa tank, pole to pole
TANK_R = tanklib.TR
MAX_PANELS = 8                # the longest wing the Sarissa flies


class Trunk(Part):
    """Octagonal fuselage, 2.6 m across, forward of a spine truss. It carries one library tank on its
    dorsal face and one on its ventral face, and three of the library's radiator bays on each flank,
    each with as many panels as the shadow cone allows at its station (up to MAX_PANELS).

    Expects a Spine directly aft (its adapter picks up the truss corners, and the coolant headers and
    the propellant line come in from the truss) and an octagonal module of the same section forward.
    Publishes ThrusterPod_Fwd1..4 and CommDish_Dorsal on its diagonal faces. `panels` lists the panels
    it gave each bay."""
    NAME = "Trunk"
    X0 = 0.0
    LENGTH = XA + 14.8
    NOTES = [
        [r"^MainRad_[PS]\d+_Panel", "Main radiator panel", "Carbon–carbon heat-pipe panel running at about 1,250 K"],
        [r"^MainRad_[PS]\d+_Arm", "Radiator scissor arm", "Scissor arm that folds the panel stack, as on the ISS radiators"],
        [r"^MainRad_[PS]\d+_(Door|Hinge)", "Radiator bay door", "Armoured door that closes over the stowed panels"],
        [r"^MainRad", "Main radiator bay", "Housing for one folded stack of radiator panels"],
        [r"^RM_Tank_(\d+)", "Reaction-mass tank RM / %s", "69 m³ of liquid hydrogen at 20 K, 2.6 m across"],
        [r"^Trunk", "Trunk", "Octagonal fuselage carrying three radiator bays on each flank and a hydrogen tank above and below"],
    ]

    def __init__(self, deploy=1.0, first_bay=1, **kw):
        super().__init__(**kw)
        self.deploy = deploy
        self.first_bay = first_bay        # number of this part's first radiator bay (they follow the spine's)
        self.panels = []

    def build(self, ship, mount):
        L = self.LENGTH
        rci = AI / C8
        mb = MB("Trunk")
        # ---- aft adapter: each truss corner goes to the two nearest corners of the first frame
        ct = SPINE_HALF * sqrt(2)
        for k in range(4):
            pc = radians(45 + 90 * k)
            mb.sphere(0.2, loc=polar(ct, pc, 0.0), mat='titanium', segs=14, rings=8)
            for da in (-pi / 8, pi / 8):
                mb.strut(polar(ct, pc, 0.0), polar(RC - 0.05, pc + da, XA), 0.085, mat='carbon', segs=12, fit_len=0.22)
        for sy in (-1, 1):                                 # coolant headers and the propellant line come in from the truss
            mb.tube([(-2.4, sy * 0.85, -0.4), (XA + 0.05, sy * 0.85, -0.4)], 0.19, mat='mli_silver', segs=14)
            mb.tube([(-2.4, sy * 0.85, -0.86), (XA + 0.05, sy * 0.85, -0.86)], 0.14, mat='mli_silver_fine', segs=12)
            mb.flange((XA - 0.03, sy * 0.85, -0.4), X, 0.19, n=10, t=0.04, lip=0.07)
            mb.flange((XA - 0.03, sy * 0.85, -0.86), X, 0.14, n=8, t=0.04, lip=0.06)
        mb.tube([(0.3, 0, 0.5), (XA + 0.05, 0, 0.5)], 0.24, mat='mli_silver', segs=16)
        mb.flange((XA - 0.03, 0, 0.5), X, 0.24, n=12, t=0.04, lip=0.07)

        # ---- hull: pressure wall, frames, armour on the four diagonal faces, longerons
        mb.lathe([(XA, 0.0), (XA, rci), (L, rci), (L, 0.0)], mat='paint_dark', segs=8, phase=pi / 8)
        frames = [XA + 0.06 + i * (L - XA - 0.12) / 3 for i in range(4)]
        for x in frames:
            mb.ring(x - 0.06, x + 0.06, RC - 0.3, RC + 0.06, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)
        for xa, xb in zip(frames, frames[1:]):
            for k in (1, 3, 5, 7):
                face_plates(mb, k, xa + 0.09, xb - 0.09, 4, 2)
        for k in range(8):
            pc = radians(22.5 + 45 * k)
            mb.rod(polar(RC + 0.01, pc, XA), polar(RC + 0.01, pc, L), 0.05, mat='alu', segs=10)

        # ---- tank cradles and feeds, dorsal and ventral
        x_t0 = XA + (L - XA - TANK_LEN) / 2
        zc = A + 0.14 + TANK_R
        b0, b1 = x_t0 + tanklib.DOME_H, x_t0 + TANK_LEN - tanklib.DOME_H
        for k in (2, 6):
            mb.push(oct_frame(k, 0.0))
            for xs in (b0 + 0.17, b0 + (b1 - b0) / 3, b0 + 2 * (b1 - b0) / 3, b1 - 0.17):
                mb.box((0.32, 1.9, 0.42), loc=(xs, 0, 0.17), mat='titanium')
                for sy in (-1, 1):
                    mb.rod((xs, sy * 0.9, 0.3), (xs, sy * (TANK_R + 0.05), zc - A - 0.3), 0.045, mat='titanium', segs=8)
            # feed from the aft pole down into the hull, with its isolation valve; vent at the forward pole
            mb.tube([(x_t0 - 0.12, 0, zc - A), (x_t0 - 0.5, 0, zc - A), (x_t0 - 0.5, 0, 0.0)], 0.1, mat='kapton', segs=12, fillet=0.3)
            mb.valve((x_t0 - 0.5, 0, 0.55), Z, 0.1, act=X)
            mb.tube([(x_t0 + TANK_LEN + 0.12, 0, zc - A), (x_t0 + TANK_LEN + 0.4, 0, zc - A), (x_t0 + TANK_LEN + 0.4, 0.5, zc - A + 0.5)],
                    0.05, mat='steel_satin', segs=10, fillet=0.2)
            mb.pop()
        mb.build(parent=mount)
        tanklib.single_tank(mount, 90, zc, x_t0, x_t0 + TANK_LEN, 1, ship.class_word, label_deg=138)
        tanklib.single_tank(mount, 270, zc, x_t0, x_t0 + TANK_LEN, 2, ship.class_word, label_deg=222)

        # ---- radiator bays: the library's, standing on the flanks; panels to the edge of the shadow
        panel = radiators.make_hot_panel()
        arm = radiators.make_arm(sqrt(1.55 ** 2 + 0.3 ** 2))
        reach = A + 0.05 + 0.2                             # where the first panel starts
        for i in range(N_BAYS):
            xc = XA + 0.2 + BAY_PITCH * (i + 0.5)
            allow = ship.shadow_radius(self.station(xc - 2.2))
            n = max(1, min(MAX_PANELS, int((allow - reach - 0.05) / 1.56)))
            self.panels.append(n)
            for side in (1, -1):
                frame = T((xc, side * (A + 0.05), 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
                tag = f"{self.first_bay + i}{'P' if side > 0 else 'S'}"
                radiators.build_array(mount, f"MainRad_{'P' if side > 0 else 'S'}{self.first_bay + i}", frame, n, panel, arm,
                                      4.4, 1.55, 0.95, self.deploy, anim=ship.anim, hot=True,
                                      label=f"RADIATOR BAY {tag}   {n} PANEL   1250 K")
                ship.must_shadow(f"radiator {tag} tip", self.station(xc - 2.2), reach + n * 1.56)

        # ---- small things on the diagonal faces
        db = MB("Trunk_Detail")
        for i, k in enumerate((1, 3, 5, 7)):
            ph = radians(45 * k)
            ship.mounts[f"ThrusterPod_Fwd{i + 1}"] = self.frame(oct_frame(k, L - 0.8, A + 0.04))
            db.grapple(oct_frame(k, frames[1] + 1.2, A + 0.045))
            db.hatch(0.9, 0.6, matrix=oct_frame(k, frames[0] + 2.6, A + 0.04), mat='paint_white', pitch=0.15, hinge=False)
            db.text("COOLANT ISOLATION" if k in (1, 7) else "FEED VALVES   LH2", 0.06,
                    matrix=_upright(oct_frame(k, frames[0] + 2.6, A + 0.062), ph), mat='stencil_black')
        db.push(oct_frame(3, 0.0, A + 0.04))               # cable raceway along the upper starboard diagonal
        db.box((L - XA - 2.2, 0.24, 0.025), loc=((XA + L) / 2 - 0.6, 0.3, 0.0125), mat='alu')
        for dy in (-0.07, 0.0, 0.07):
            db.tube([(XA + 0.5, 0.3 + dy, 0.05), (L - 1.7, 0.3 + dy, 0.05)], 0.022, mat='rubber', segs=6)
        db.pop()
        db.build(parent=mount)
        ship.mounts["CommDish_Dorsal"] = self.frame(oct_frame(1, frames[2] + 1.6, A + 0.04))


# ---- the mission module ------------------------------------------------------------------------------------
XM = 3.9                      # end of the octagonal section
XT = 5.1                      # end of the taper
A1 = 0.72                     # half distance across flats at the sensor head
BETA = atan((A - A1) / (XT - XM))
X_GUN = 1.9
X_RADAR = 0.72
X_BOX = 1.95


def taper_frame(k, s, lift=0.04):
    """Frame on face k of the taper; s = 0..1 from its aft to its forward edge."""
    return radial_frame(radians(45 * k), XM + (XT - XM) * s, A - (A - A1) * s) @ RY(BETA) @ T((0, 0, lift))


class MissionModule(Part):
    """Octagonal forward module: two gun pylons, two boxes of four missile cells, radar faces, infrared
    sensors, and a sensor head on the nose. No lasers. Its aft face matches the forward frame of the
    Trunk. Publishes the mounts PD_fwd_dorsal and PD_fwd_ventral."""
    NAME = "MissionModule"
    X0 = 0.0
    LENGTH = 5.62
    NOTES = [
        [r"^MissionModule_Missiles", "Missile cells", "Box of four cold-ejected missiles; one on each flank"],
        [r"^MissionModule_Sensors", "Sensors", "Radar faces, infrared search blisters, star trackers and the forward telescope"],
        [r"^MissionModule", "Mission module", "Armoured octagonal hull with the gun pylons, the missile cells and the computer vault"],
    ]

    def build(self, ship, mount):
        rci = AI / C8
        mb = MB("MissionModule")
        mb.lathe([(0.0, 0.0), (0.0, rci), (XM, rci), (XT, (A1 - 0.07) / C8), (XT, 0.0)], mat='paint_dark', segs=8, phase=pi / 8)
        bx0, bx1 = X_BOX - 1.72, X_BOX + 1.72
        for k in range(8):
            excl = [((bx0 - 0.1) / (XM - 0.2), (bx1 + 0.0) / (XM - 0.2), 0.0, 1.0)] if k in (0, 4) else None
            f = oct_frame(k, 0.1)
            mb.plates_on_quad(f @ Vector((0, -W / 2 + 0.03, 0)), f.to_3x3() @ Vector((XM - 0.2, 0, 0)),
                              f.to_3x3() @ Vector((0, W - 0.06, 0)), 4, 2, gap=0.035, thick=0.04, mat='panel_alu',
                              exclude=excl, bolts=0.08)
            ph = radians(45 * k)
            tang = Vector((0, sin(ph), -cos(ph)))
            o = polar(A, ph, XM + 0.04) - tang * (W / 2 - 0.03)
            u = polar(A1, ph, XT - 0.04) - polar(A, ph, XM + 0.04)
            mb.plates_on_quad(o, u, tang * (W - 0.06), 2, 2, gap=0.035, thick=0.04, mat='paint_white',
                              taper=(1.0, A1 / A), bolts=0.07)
            pc = radians(45 * k + 22.5)
            mb.rod(polar(RC + 0.01, pc, 0.0), polar(RC + 0.01, pc, XM), 0.045, mat='alu', segs=10)
            mb.rod(polar(RC + 0.01, pc, XM), polar(A1 / C8 + 0.01, pc, XT), 0.04, mat='alu', segs=10)
        mb.ring(0.0, 0.1, RC - 0.25, RC + 0.05, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)
        mb.ring(XM - 0.05, XM + 0.05, RC - 0.2, RC + 0.04, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)
        mb.ring(XT - 0.06, XT + 0.04, 0.3, A1 / C8 + 0.05, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)

        # ---- gun pylons, dorsal and ventral: the deck stands clear so the barrels sweep the hemisphere
        for name, k in (("PD_fwd_dorsal", 2), ("PD_fwd_ventral", 6)):
            mb.push(oct_frame(k, X_GUN, 0.0))
            mb.box((1.3, 0.5, 0.46), loc=(-0.1, 0, A + 0.25), mat='paint_grey')
            mb.box((2.45, 1.95, 0.1), loc=(-0.15, 0, A + 0.5), mat='paint_grey')
            mb.bolts_rect(2.3, 1.8, 9, 7, z=A + 0.55, r=0.016, h=0.014)
            for sx in (-1.15, 0.85):
                for sy in (-1, 1):
                    mb.rod((sx, sy * 0.85, A + 0.46), (sx * 0.62 - 0.05, sy * 0.3, A + 0.06), 0.035, mat='titanium', segs=8)
            for sy in (-0.25, 0.25):                       # power and data for the mount go down through the deck
                mb.tube([(-1.15, sy, A + 0.5), (-1.15, sy, A + 0.3), (-0.75, sy, A + 0.3)], 0.045, mat='steel_satin',
                        segs=8, fillet=0.08)
            mb.pop()
            ship.mounts[name] = self.frame(oct_frame(k, X_GUN, A + 0.55))

        # ---- computer vault hatches on the upper diagonals, service hatches on the lower
        for k in (1, 3, 5, 7):
            ph = radians(45 * k)
            f = oct_frame(k, 2.0, A + 0.045)
            mb.hatch(0.8, 0.6, matrix=f, mat='paint_grey' if k in (1, 3) else 'paint_white', t=0.04, pitch=0.13, hinge=False)
            label = f"AUTONOMY CORE {'A' if k == 1 else 'B'}" if k in (1, 3) else "MAGAZINE FEED   30 MM"
            mb.text(label, 0.055, matrix=_upright(f @ T((0, 0, 0.042)), ph),
                    mat='stencil_white' if k in (1, 3) else 'stencil_black')
        mb.build(parent=mount)

        # ---- missile cells: a box of four on each flank ------------------------------------------------
        pitch = 0.76
        for k, side, open_cell in ((0, "P", 1), (4, "S", 2)):
            ph = radians(45 * k)
            mm = MB("MissionModule_Missiles_" + side)
            mm.push(oct_frame(k, X_BOX))
            lb = 2 * 1.72 - 0.1
            mm.prism([(-0.45, -0.02), (0.45, -0.02), (0.4, 0.6), (-0.4, 0.6)], lb, matrix=P_YZ, mat='paint_grey')
            mm.box((lb, 0.78, 0.012), loc=(0, 0, 0.606), mat='black_matte')
            for sy in (-1, 1):
                mm.box((lb, 0.07, 0.26), loc=(0, sy * 0.385, 0.73), mat='paint_grey')
                mm.box((lb - 0.3, 0.05, 0.012), loc=(0, sy * 0.385, 0.866), mat='hazard')
                mm.tube([(-lb / 2 + 0.15, sy * 0.5, 0.06), (lb / 2 - 0.15, sy * 0.5, 0.06)], 0.035, mat='steel', segs=8)
                for xl in (-1.2, 1.2):
                    mm.box((0.16, 0.05, 0.12), loc=(xl, sy * 0.44, 0.5), mat='steel')
            for i in range(5):
                wdt = 0.2 if i in (0, 4) else 0.08
                xo = (i - 2) * pitch + (0.06 if i == 4 else (-0.06 if i == 0 else 0))
                mm.box((wdt, 0.74, 0.26), loc=(xo, 0, 0.73), mat='paint_grey')
            for i in range(4):
                cx = (i - 1.5) * pitch
                hinge = T((cx, 0.345, 0.865))
                if i == open_cell:
                    hinge = hinge @ RX(radians(-104))
                    mm.cyl(0.25, 0.5, loc=(cx, 0, 0.45), axis=Z, mat='paint_white', segs=24)
                    mm.sphere(0.25, loc=(cx, 0, 0.7), mat='glass_dark', segs=24, rings=12, scale=(1, 1, 0.62))
                    mm.cyl(0.262, 0.05, loc=(cx, 0, 0.69), axis=Z, mat='steel', segs=24)
                    mm.ring(0.0, 0.05, 0.275, 0.31, mat='alu', segs=24, matrix=T((cx, 0, 0.82)) @ TO_Z)
                mm.push(hinge)
                mm.box((0.66, 0.68, 0.05), loc=(0, -0.34, 0.025), mat='paint_white')
                mm.box((0.5, 0.06, 0.02), loc=(0, -0.34, 0.06), mat='paint_white')
                mm.box((0.06, 0.5, 0.02), loc=(0, -0.34, 0.06), mat='paint_white')
                for hx in (-0.2, 0.2):
                    mm.cyl(0.035, 0.14, loc=(hx, 0, 0.02), axis=X, mat='steel', segs=8)
                mm.box((0.1, 0.05, 0.035), loc=(0, -0.65, 0.06), mat='steel')
                mm.pop()
            mm.pop()
            # lettering on the box's upper sloping side
            slope = atan((0.45 - 0.4) / 0.62)
            f = oct_frame(k, X_BOX) @ T((0, -0.425 if k == 0 else 0.425, 0.3)) @ RX((pi / 2 + slope) * (1 if k == 0 else -1))
            mm.text(f"MISSILE CELLS {side}1-{side}4   COLD EJECT", 0.07, matrix=f @ T((0, 0, 0.004)), mat='stencil_white')
            mm.build(parent=mount)

        # ---- sensors ------------------------------------------------------------------------------------
        sb = MB("MissionModule_Sensors")
        for k in (1, 3, 5, 7):                             # radar faces: four give all-round cover
            sb.push(oct_frame(k, X_RADAR, A + 0.04))
            sb.ring(0.0, 0.13, 0.33, 0.41, mat='paint_grey', segs=8, phase=pi / 8, matrix=TO_Z, chamfer=0.02)
            sb.lathe([(0.0, 0.0), (0.0, 0.335), (0.1, 0.335), (0.1, 0.0)], mat='radar_face', segs=8, phase=pi / 8, matrix=TO_Z)
            _bolts_z(sb, 0.375, 8, 0.13, r=0.012, h=0.014, phase=pi / 8)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    sb.box((0.17, 0.17, 0.012), loc=(i * 0.185, j * 0.185, 0.103), mat='radar_face')
            sb.pop()
        for k in (0, 4):                                   # infrared search-and-track blisters
            sb.push(taper_frame(k, 0.45))
            sb.cyl(0.27, 0.1, loc=(0, 0, 0.05), axis=Z, mat='paint_grey', segs=28)
            sb.sphere(0.19, loc=(0, 0, 0.23), mat='paint_dark', segs=28, rings=14)
            sb.sphere(0.125, loc=(0.085, 0, 0.29), mat='glass_coated', segs=24, rings=12)
            sb.box((0.07, 0.46, 0.2), loc=(-0.04, 0, 0.2), mat='paint_grey')
            sb.pop()
        sb.push(taper_frame(2, 0.5))                       # star trackers: three baffled heads
        sb.box((0.42, 0.5, 0.1), loc=(0, 0, 0.05), mat='mli_fine')
        for j, (tx, ty) in enumerate(((35, 0), (-20, 32), (-20, -32))):
            sb.push(T((0.08 * (1 - j % 2), 0.14 * (j - 1), 0.1)) @ RY(radians(tx)) @ RX(radians(ty)))
            sb.cyl(0.06, 0.25, loc=(0, 0, 0.125), axis=Z, mat='black_matte', segs=14, r2=0.085)
            sb.cyl(0.055, 0.01, loc=(0, 0, 0.04), axis=Z, mat='glass_dark', segs=14)
            sb.pop()
        sb.pop()
        sb.grapple(taper_frame(6, 0.5))
        for k in (1, 3, 5, 7):                             # conformal communication patches
            sb.push(taper_frame(k, 0.5))
            sb.box((0.4, 0.4, 0.04), loc=(0, 0, 0.02), mat='paint_grey')
            sb.box((0.34, 0.34, 0.016), loc=(0, 0, 0.048), mat='radar_face')
            sb.pop()
        # sensor head: forward infrared telescope behind a baffle, two wide-field cameras, lights
        r1 = A1 / C8
        sb.lathe([(XT, 0.0), (XT, r1 - 0.03), (XT + 0.14, r1 - 0.03), (XT + 0.2, r1 - 0.1), (XT + 0.2, 0.0)],
                 mat='paint_grey', segs=8, phase=pi / 8)
        sb.ring(XT + 0.1, XT + 0.52, 0.27, 0.31, mat='black_matte', segs=48)
        sb.ring(XT + 0.2, XT + 0.26, 0.31, 0.37, mat='paint_dark', segs=48, chamfer=0.01)
        sb.bolt_circle(0.34, 16, XT + 0.262, r=0.01, h=0.012)
        sb.cyl(0.27, 0.02, loc=(XT + 0.24, 0, 0), axis=X, mat='glass_coated', segs=48)
        for i in range(4):
            sb.ring(XT + 0.3 + i * 0.055, XT + 0.31 + i * 0.055, 0.235, 0.27, mat='black_matte', segs=48)
        to_fwd = RY(pi / 2)
        for sz in (-1, 1):
            sb.cyl(0.075, 0.16, loc=(XT + 0.27, 0, sz * 0.52), axis=X, mat='paint_dark', segs=20)
            sb.cyl(0.06, 0.012, loc=(XT + 0.352, 0, sz * 0.52), axis=X, mat='glass_dark', segs=20)
        sb.light(T((XT + 0.2, 0.52, 0.0)) @ to_fwd, mat='light_red')
        sb.light(T((XT + 0.2, -0.52, 0.0)) @ to_fwd, mat='light_green')
        sb.build(parent=mount)

        for k in (1, 3, 5, 7):                             # hull number on the diagonal faces
            ph = radians(45 * k)
            text_decal(ship.hull_number, 0.26, mount, _upright(oct_frame(k, 3.28, A + 0.045), ph), mat='stencil_black')


# ---- the ship ----------------------------------------------------------------------------------------------
def build(variant="standard", deploy=1.0, plume=False):
    ship = Ship(NAME, class_word="PELTAST", hull_number="ACS-31", root_name="Peltast")
    ship.add(FusionEngine(plume=plume))
    ship.add(ShadowShield())
    ship.add(PowerModule())
    ship.add(Spine(bays=SPINE_BAYS, deploy=deploy))
    trunk = ship.add(Trunk(deploy=deploy, first_bay=SPINE_BAYS + 1))
    ship.add(MissionModule(), gap=0.04)
    n_panels = 2 * (sum(ship.part("Spine").panels) + sum(trunk.panels))
    print(f"INFO radiators: spine {ship.part('Spine').panels} + trunk {trunk.panels} per side = {n_panels} panels, "
          f"{n_panels * 4.4 * 1.55:.0f} m2, {n_panels * 4.4 * 1.55 * 2 * 0.122:.0f} MW at 1,250 K")

    for name, (az, el) in {"PD_aft_dorsal": (150, 35), "PD_aft_ventral": (-160, 10),
                           "PD_fwd_dorsal": (18, 16), "PD_fwd_ventral": (-150, 30)}.items():
        units.pd_gun(ship, name, ship.mounts[name], az=radians(az), el=radians(el))
    for i in range(4):
        units.rcs_pod(ship, f"ThrusterPod_Aft{i + 1}", ship.mounts[f"ThrusterPod_Aft{i + 1}"])
        units.rcs_pod(ship, f"ThrusterPod_Fwd{i + 1}", ship.mounts[f"ThrusterPod_Fwd{i + 1}"])
    units.dish(ship, "CommDish_Dorsal", ship.mounts["CommDish_Dorsal"], az=radians(30), el=radians(35))
    return ship


# ---- cameras for the stills --------------------------------------------------------------------------------
CAMS = {
    "hero_front": ((165, -96, 48), (35, 0, -1), 78),
    "hero_rear":  ((-85, -84, 40), (35, 0, -1), 64),
    "side":       ((35, -330, 0), (35, 0, 0), 92),
    "top":        ((35, 0, 330), (35, 0, 0), 92),
    "combat":     ((138, -70, -34), (35, 0, 0), 85),
    "trunk":      ((40, -30, 15), (58, 0, 0), 40),
    "tanks":      ((76, -20, 10), (58, 0, 0.5), 45),
    "nose":       ((82, -15, 8), (67, 0, 0), 45),
    "spine":      ((26, -26, 14), (41, 0, 0), 45),
    "d_adapter":  ((45.0, -8.5, 5.5), (50.5, 0, 0.6), 35),
    "d_cradle":   ((60.5, -8.0, 6.5), (56.5, 0, 2.4), 35),
}
FIT = {"hero_front": 0.05, "hero_rear": 0.05, "side": 0.04, "top": 0.04, "combat": 0.05}
HERO = "hero_front"


def cameras(ship):
    return CAMS, FIT


def views(ship):
    """Close-up views for the interactive viewers, after the four whole-ship ones."""
    return [
        {"name": "Tanks", "pos": [76, -20, 10], "tgt": [58, 0, 0.5]},
        {"name": "Radiators", "pos": [40, -30, 15], "tgt": [58, 0, 0]},
        {"name": "Nose", "pos": [82, -15, 8], "tgt": [67, 0, 0]},
        {"name": "Engine", "pos": [-16, -22, 10], "tgt": [9, 0, 0]},
    ]


# the sets of stills tools/render_all.sh makes: set -> [(file prefix, deploy, cameras)]
STILLS = {
    "wide": [
        ("cruise", 1.0, ["hero_front", "hero_rear", "side", "top", "trunk", "tanks", "nose", "spine"]),
        ("combat", 0.0, ["combat", "trunk"]),
    ],
    "close": [("detail", 1.0, ["d_adapter", "d_cradle"])],
}
