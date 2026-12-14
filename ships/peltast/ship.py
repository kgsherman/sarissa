"""Peltast-class communications and electronic-warfare ship, built on the Sarissa's propulsion unit.

Everything aft of the nose is the Sarissa's hardware at full size: the engine, shadow shield and
power module, four bays of its spine truss, its radiator bays and panels, and one bank of its
hydrogen tanks forward of them. What is new is the fuselage forward of the truss (the Trunk), the
strut cone ahead of the tanks, the signals module, and the
22 m unfurlable dish on the nose, on a two-axis gimbal. It carries no weapons. DESIGN.md beside this file has the sizing;
archive/ has the earlier layouts.

    sh tools/run.sh build.py --ship peltast --earth 1 --plume 1 --cams hero_front
    sh tools/run.sh build.py --ship peltast --earth 1 --cams dish_back --set dish_yaw=16,dish_pitch=-12
"""
from math import pi, sin, cos, tan, atan, radians, sqrt
from mathutils import Vector, Matrix

from shipkit.geo import MB, T, S, RX, RY, RZ, polar, radial_frame, text_decal, empty, tagged, X, Y, Z
from shipkit.ship import Ship, Part
from shipkit.parts import units, radiators
from shipkit.parts.common import _upright, _bolts_z, _mesh_of, _obj
from shipkit.parts.engine import FusionEngine
from shipkit.parts.shield import ShadowShield
from shipkit.parts.power import PowerModule
from shipkit.parts.spine import Spine
from shipkit.parts import tanks as tanklib
from shipkit.parts.tanks import TankCluster
from shipkit.parts.ref import SPINE_HALF

NAME = "Peltast-class ACS"
TAGLINE = "Uncrewed communications and electronic-warfare ship"

VARIANTS = {
    "standard": {
        "label": "Standard",
        "specs": [["Length", "106.0 m"], ["Tanks", "7 × 105 m³"], ["Hydrogen", "51.8 t"],
                  ["Loaded mass", "≈ 400 t"], ["Cruise Δv", "≈ 14 km/s"]],
    },
}
COMMON_SPECS = [["Main dish", "22 m unfurlable mesh reflector on a two-axis gimbal, ±20°"], ["Jamming arrays", "8 phased-array faces"],
                ["Radiator span", "28 m"], ["Engine", "D–He3 fusion, 750 MW"], ["Weapons", "none"], ["Crew", "none"]]

OPTIONS = {"dish_yaw": 0.0, "dish_pitch": 0.0}      # degrees; --set dish_yaw=15,dish_pitch=-10
SPINE_BAYS = 4                # enough truss for the radiators the engine needs (see DESIGN.md)
STANDOFF = 0                  # open links between each bay and its first hot panel; none needed with the tanks forward
TANK_WIDTH = 1.6 / 1.3        # the Sarissa's 3.2 m tanks in a 10.7 m cage
ADAPTER = 3.0                 # length of the strut cone from the tank cage to the signals module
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
MAX_PANELS = 8                # hot panels in the longest wing the Sarissa flies


class Trunk(Part):
    """Octagonal fuselage, 2.6 m across, forward of a spine truss. It carries three of the library's
    radiator bays on each flank, each with as many panels as the shadow cone allows at its station
    (up to MAX_PANELS), and four thrust fittings at its forward end that a tank cluster's adapter picks up.

    Expects a Spine directly aft (its adapter picks up the truss corners, and the coolant headers and
    the propellant line come in from the truss) and an octagonal module of the same section forward.
    Publishes ThrusterPod_Fwd1..4 on its diagonal faces. `panels` lists the panels
    it gave each bay."""
    NAME = "Trunk"
    X0 = 0.0
    LENGTH = XA + 14.8
    NOTES = [
        [r"^MainRad_[PS]\d+_Panel", "Main radiator panel", "Carbon–carbon heat-pipe panel running at about 1,250 K"],
        [r"^MainRad_[PS]\d+_Arm", "Radiator scissor arm", "Scissor arm that folds the panel stack, as on the ISS radiators"],
        [r"^MainRad_[PS]\d+_(Door|Hinge)", "Radiator bay door", "Armoured door that closes over the stowed panels"],
        [r"^MainRad", "Main radiator bay", "Housing for one folded stack of radiator panels"],
        [r"^Trunk", "Trunk", "Octagonal fuselage carrying three radiator bays on each flank; the propellant line and coolant mains run through it"],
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
            for k in (1, 2, 3, 5, 6, 7):
                face_plates(mb, k, xa + 0.09, xb - 0.09, 4, 2)
        for k in range(8):
            pc = radians(22.5 + 45 * k)
            mb.rod(polar(RC + 0.01, pc, XA), polar(RC + 0.01, pc, L), 0.05, mat='alu', segs=10)

        # ---- thrust fittings: outriggers on the diagonal faces at the forward end, out to where a tank
        # cluster's adapter expects the four corners of a truss
        ct = SPINE_HALF * sqrt(2)
        for k in (1, 3, 5, 7):
            mb.push(oct_frame(k, L - 0.02, A))
            mb.box((0.5, 0.42, ct - A + 0.1), loc=(-0.25, 0, (ct - A) / 2 - 0.05), mat='titanium')
            mb.prism([(-1.5, 0.0), (-0.5, 0.0), (-0.5, ct - A - 0.08)], 0.12, matrix=RX(pi / 2), mat='titanium')
            mb.bolts_rect(0.36, 0.3, 3, 2, z=ct - A + 0.0, matrix=T((-0.25, 0, 0)))
            mb.pop()
        mb.build(parent=mount)

        # ---- radiator bays: the library's, standing on the flanks; panels to the edge of the shadow
        panel = radiators.make_hot_panel()
        arm = radiators.make_arm(sqrt(1.55 ** 2 + 0.3 ** 2))
        link = radiators.make_standoff_link() if STANDOFF else None
        reach = A + 0.05 + 0.2                             # where the first link starts
        for i in range(N_BAYS):
            xc = XA + 0.2 + BAY_PITCH * (i + 0.5)
            allow = ship.shadow_radius(self.station(xc - 2.2))
            n = max(1, min(MAX_PANELS, int((allow - reach - 0.05) / 1.56) - STANDOFF))
            self.panels.append(n)
            for side in (1, -1):
                frame = T((xc, side * (A + 0.05), 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
                tag = f"{self.first_bay + i}{'P' if side > 0 else 'S'}"
                radiators.build_array(mount, f"MainRad_{'P' if side > 0 else 'S'}{self.first_bay + i}", frame, n, panel, arm,
                                      4.4, 1.55, 0.95, self.deploy, anim=ship.anim, hot=True,
                                      label=f"RADIATOR BAY {tag}   {n} PANEL   1250 K",
                                      standoff=STANDOFF, standoff_me=link)
                ship.must_shadow(f"radiator {tag} tip", self.station(xc - 2.2), reach + (n + STANDOFF) * 1.56)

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


# ---- strut cone from the tank cage to the signals module ------------------------------------------------------
def forward_adapter(ship, tanks, x1):
    """Six rails end at the tank cage's forward frame, 4.6 m off the axis; the signals module is 2.6 m
    across. Each rail end goes to the two nearest corners of the module's aft frame, and the cable
    trunk and the dish's coolant lines run down the middle."""
    x0 = tanks.x + tanks.length
    mb = MB("TankAdapter_Fwd")
    for pg in tanklib.GAP_PHI:
        root = polar(tanklib.RAIL_R, pg, x0)
        mb.sphere(0.2, loc=root, mat='titanium', segs=14, rings=8)
        mb.box((0.3, 0.5, 0.5), loc=root - Vector((0.12, 0, 0)), mat='titanium')
        corners = sorted(range(8), key=lambda c: abs((radians(22.5 + 45 * c) - pg + pi) % (2 * pi) - pi))[:2]
        for c in corners:
            mb.strut(root, polar(RC - 0.05, radians(22.5 + 45 * c), x1), 0.09, mat='carbon', segs=12, fit_len=0.25)
    mb.ring(x1 - 0.1, x1 + 0.02, RC - 0.3, RC + 0.08, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)     # the module's aft frame
    for c in range(8):
        mb.sphere(0.13, loc=polar(RC - 0.05, radians(22.5 + 45 * c), x1 - 0.04), mat='titanium', segs=12, rings=6)
    hub = tanklib.HUB_R
    mb.tube([(x0 - 0.2, 0, 0.0), (x1, 0, 0.0)], 0.2, mat='mli_silver', segs=16)                        # cable trunk
    mb.flange((x1 - 0.04, 0, 0.0), X, 0.2, n=12, t=0.04, lip=0.07)
    mb.flange((x0 + 0.04, 0, 0.0), X, 0.2, n=12, t=0.04, lip=0.07)
    for sy in (-1, 1):                                                                                 # power bus on stand-offs
        mb.tube([(x0, sy * 0.45, -0.35), (x1, sy * 0.45, -0.35)], 0.06, mat='copper', segs=8)
        for q in range(4):
            xq = x0 + (q + 0.5) * (x1 - x0) / 4
            mb.rod((xq, sy * 0.45, -0.35), (xq, sy * 0.15, -0.1), 0.02, mat='g10', segs=6)
    mb.build(parent=ship.root)
    ship.extra_notes.append([r"^TankAdapter", "Forward adapter", "Strut cone carrying the signals module and dish on the six rails of the tank cage"])


# ---- jamming array on a pylon --------------------------------------------------------------------------------
def jammer(ship, name, frame):
    """Two phased-array transmit faces back to back on an A-frame, with their amplifiers between them.
    Goes on any mounting frame; here, on the power module's two pylons."""
    if "jammer" not in ship.cache:
        mb = MB("JammerArray")
        mb.cyl(0.7, 0.08, loc=(0, 0, 0.04), axis=Z, mat='alu', segs=32)
        _bolts_z(mb, 0.62, 16, 0.08)
        mb.cyl(0.32, 0.5, loc=(0, 0, 0.33), axis=Z, mat='paint_grey', segs=24)
        mb.box((2.3, 0.5, 1.5), loc=(0, 0, 1.35), mat='paint_grey')                  # amplifier and power-supply housing
        for j in range(9):
            mb.box((2.2, 0.58, 0.012), loc=(0, 0, 0.75 + j * 0.15), mat='alu')       # cooling fins
        for sy in (-1, 1):
            tilt = T((0, sy * 0.42, 1.35)) @ RX(-sy * radians(72))                    # face looks out and a little up
            mb.push(tilt)
            mb.box((2.5, 1.7, 0.1), loc=(0, 0, 0.05), mat='paint_grey')
            for i in range(8):
                for k in range(5):
                    mb.box((0.27, 0.29, 0.016), loc=((i - 3.5) * 0.3, (k - 2) * 0.32, 0.108), mat='radar_face')
            mb.bolts_rect(2.42, 1.62, 9, 6, z=0.1, r=0.012, h=0.012)
            mb.pop()
            for sx in (-1, 1):
                mb.tube([(sx * 0.9, sy * 0.25, 0.7), (sx * 0.9, sy * 0.3, 0.3), (sx * 0.4, sy * 0.1, 0.12)], 0.03, mat='rubber',
                        segs=6, fillet=0.1)
        mb.text("DANGER   HIGH POWER RF", 0.08, matrix=T((1.156, 0, 1.35)) @ RY(pi / 2) @ RZ(pi / 2), mat='stencil_red')
        ship.cache["jammer"] = _mesh_of(mb)
        ship.extra_notes.append([r"^Jammer", "Jamming array", "Two phased-array transmit faces back to back, with their amplifiers and cooling fins"])
    return _obj(ship.cache["jammer"], name, ship.root, frame)


# ---- the signals module --------------------------------------------------------------------------------------
XM = 6.4                      # end of the octagonal section
XT = 7.6                      # end of the taper
A1 = 0.95                     # half distance across flats at the dish hub
BETA = atan((A - A1) / (XT - XM))
X_SRAD = 3.3                  # centre of the service radiator bays
N_SRAD = 6


def taper_frame(k, s, lift=0.04):
    """Frame on face k of the taper; s = 0..1 from its aft to its forward edge."""
    return radial_frame(radians(45 * k), XM + (XT - XM) * s, A - (A - A1) * s) @ RY(BETA) @ T((0, 0, lift))


class SignalsModule(Part):
    """Octagonal module for the receivers, transmitters and computers of a communications and
    electronic-warfare ship. Four jamming arrays on its diagonal faces, a white service radiator bay on
    each flank for their waste heat, cross-link dishes and an antenna farm dorsal and ventral. Its aft
    face matches the Trunk; its forward end is the hub a NoseDish bolts to. Publishes CommDish_Dorsal
    and CommDish_Ventral."""
    NAME = "SignalsModule"
    X0 = 0.0
    LENGTH = XT
    NOTES = [
        [r"^ServiceRad_[PS]\d+_Panel", "Service radiator panel", "White radiator panel on the 450 K loop that cools the transmitters"],
        [r"^ServiceRad_[PS]\d+_Arm", "Radiator scissor arm", "Scissor arm that folds the panel stack"],
        [r"^ServiceRad_[PS]\d+_(Door|Hinge)", "Radiator bay door", "Armoured door that closes over the stowed panels"],
        [r"^ServiceRad", "Service radiator bay", "Housing for one folded stack of white radiator panels"],
        [r"^SignalsModule_Arrays", "Jamming array", "Phased-array transmit face, 4.5 × 0.9 m; four give all-round cover"],
        [r"^SignalsModule_Antennas", "Antenna farm", "Receiving antennas for signals intelligence: horns, spirals, blades and whips over many bands"],
        [r"^SignalsModule", "Signals module", "Armoured hull with the receivers, transmitters, signal processors and the computer vault"],
    ]

    def __init__(self, deploy=1.0, **kw):
        super().__init__(**kw)
        self.deploy = deploy

    def build(self, ship, mount):
        rci = AI / C8
        mb = MB("SignalsModule")
        mb.lathe([(0.0, 0.0), (0.0, rci), (XM, rci), (XT, (A1 - 0.07) / C8), (XT, 0.0)], mat='paint_dark', segs=8, phase=pi / 8)
        for k in range(8):
            if k not in (0, 4):                            # the flanks are behind the radiator bays
                f = oct_frame(k, 0.12)
                mb.plates_on_quad(f @ Vector((0, -W / 2 + 0.03, 0)), f.to_3x3() @ Vector((XM - 0.24, 0, 0)),
                                  f.to_3x3() @ Vector((0, W - 0.06, 0)), 6, 2, gap=0.035, thick=0.04, mat='panel_alu', bolts=0.08)
            else:
                for xa, xb in ((0.12, X_SRAD - 1.78), (X_SRAD + 1.78, XM - 0.12)):
                    face_plates(mb, k, xa, xb, 1, 2)
            ph = radians(45 * k)
            tang = Vector((0, sin(ph), -cos(ph)))
            o = polar(A, ph, XM + 0.04) - tang * (W / 2 - 0.03)
            u = polar(A1, ph, XT - 0.04) - polar(A, ph, XM + 0.04)
            mb.plates_on_quad(o, u, tang * (W - 0.06), 2, 2, gap=0.035, thick=0.04, mat='paint_white', taper=(1.0, A1 / A), bolts=0.07)
            pc = radians(45 * k + 22.5)
            mb.rod(polar(RC + 0.01, pc, 0.0), polar(RC + 0.01, pc, XM), 0.05, mat='alu', segs=10)
            mb.rod(polar(RC + 0.01, pc, XM), polar(A1 / C8 + 0.01, pc, XT), 0.045, mat='alu', segs=10)
        mb.ring(0.0, 0.12, RC - 0.3, RC + 0.06, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)
        mb.ring(XM - 0.06, XM + 0.06, RC - 0.25, RC + 0.05, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)
        mb.ring(XT - 0.1, XT, 0.5, A1 / C8 + 0.06, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)
        # computer vault and processor access, dorsal and ventral
        for k, label in ((2, "AUTONOMY CORE A"), (6, "AUTONOMY CORE B")):
            f = oct_frame(k, 5.5, A + 0.045)
            mb.hatch(0.9, 0.7, matrix=f, mat='paint_grey', t=0.04, pitch=0.13, hinge=False)
            mb.text(label, 0.06, matrix=f @ T((0, 0, 0.042)), mat='stencil_white')
            mb.grapple(oct_frame(k, 4.45, A + 0.045))
        mb.build(parent=mount)

        # ---- jamming arrays on the four diagonal faces
        ab = MB("SignalsModule_Arrays")
        for k in (1, 3, 5, 7):
            ph = radians(45 * k)
            ab.push(oct_frame(k, 2.9, A + 0.04))
            for sx in (-1.8, -0.6, 0.6, 1.8):
                ab.box((0.12, 0.7, 0.14), loc=(sx, 0, 0.07), mat='alu')
            ab.box((4.7, 1.0, 0.12), loc=(0, 0, 0.2), mat='paint_grey')
            for i in range(15):
                for j in range(3):
                    ab.box((0.27, 0.27, 0.016), loc=((i - 7) * 0.3, (j - 1) * 0.3, 0.268), mat='radar_face')
            ab.bolts_rect(4.62, 0.94, 16, 4, z=0.26, r=0.012, h=0.012)
            for sx in (-1, 1):                             # array coolant, to the service loop
                ab.tube([(sx * 2.2, 0.0, 0.14), (sx * 2.55, 0.0, 0.14), (sx * 2.55, 0.0, 0.0)], 0.035, mat='steel', segs=8, fillet=0.08)
            ab.pop()
            ab.text("DANGER   HIGH POWER RF", 0.07, matrix=_upright(oct_frame(k, 5.75, A + 0.045), ph), mat='stencil_red')
        ab.build(parent=mount)

        # ---- service radiators on the flanks: the transmitters' waste heat, on the 450 K loop
        panel = radiators.make_white_panel()
        arm = radiators.make_arm(sqrt(1.4 ** 2 + 0.3 ** 2))
        for side in (1, -1):
            frame = T((X_SRAD, side * (A + 0.05), 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
            tag = "P" if side > 0 else "S"
            radiators.build_array(mount, f"ServiceRad_{tag}1", frame, N_SRAD, panel, arm, 3.2, 1.4, 0.86, self.deploy,
                                  skin='paint_white', door_mat='panel_alu', anim=ship.anim, hot=False,
                                  label=f"SERVICE RADIATOR {tag}   450 K LOOP")
            ship.must_shadow(f"service radiator {tag} tip", self.station(X_SRAD - 1.6), A + 0.25 + N_SRAD * 1.41)

        # ---- antenna farm, dorsal and ventral
        fb = MB("SignalsModule_Antennas")
        for k in (2, 6):
            fb.push(oct_frame(k, 0.0, A + 0.04))
            for i, xh in enumerate((2.6, 3.3)):            # horn antennas, two bands
                r2 = 0.26 - 0.07 * i
                fb.cyl(0.07, 0.16, loc=(xh, 0.25, 0.08), axis=Z, mat='paint_grey', segs=14)
                fb.cyl(0.05, 0.42, loc=(xh, 0.25, 0.37), axis=Z, mat='alu', segs=20, r2=r2)
                fb.cyl(r2, 0.012, loc=(xh, 0.25, 0.585), axis=Z, mat='paint_white', segs=20)
            for xs in (2.5, 2.95, 3.4, 3.85):              # cavity-backed spiral antennas under radomes
                fb.cyl(0.15, 0.1, loc=(xs, -0.28, 0.05), axis=Z, mat='paint_grey', segs=20)
                fb.sphere(0.14, loc=(xs, -0.28, 0.1), mat='paint_white', segs=18, rings=9, scale=(1, 1, 0.6))
            for xw, hw in ((4.0, 1.6), (4.25, 1.1), (4.9, 2.2)):          # whips
                fb.cyl(0.035, 0.1, loc=(xw, 0.3, 0.05), axis=Z, mat='paint_dark', segs=10)
                fb.cyl(0.012, hw, loc=(xw, 0.3, 0.1 + hw / 2), axis=Z, mat='steel', segs=6)
            for xb in (3.9, 4.9):                          # blades
                fb.prism([(-0.2, 0.0), (0.2, 0.0), (0.06, 0.42), (-0.12, 0.42)], 0.03, matrix=T((xb, -0.3, 0)) @ RX(pi / 2), mat='paint_white')
            fb.cyl(0.14, 0.2, loc=(6.0, 0.0, 0.1), axis=Z, mat='paint_grey', segs=16)          # laser-comm terminal
            fb.box((0.08, 0.36, 0.3), loc=(6.0, 0, 0.3), mat='paint_grey')
            fb.sphere(0.16, loc=(6.0, 0, 0.42), mat='paint_white', segs=20, rings=10)
            fb.cyl(0.09, 0.02, loc=(6.15, 0, 0.42), axis=X, mat='glass_coated', segs=16)
            fb.pop()
            ship.mounts["CommDish_Dorsal" if k == 2 else "CommDish_Ventral"] = self.frame(oct_frame(k, 1.2, A + 0.04))
        for k in (0, 4):                                   # infrared search-and-track blisters
            fb.push(taper_frame(k, 0.5))
            fb.cyl(0.27, 0.1, loc=(0, 0, 0.05), axis=Z, mat='paint_grey', segs=28)
            fb.sphere(0.19, loc=(0, 0, 0.23), mat='paint_dark', segs=28, rings=14)
            fb.sphere(0.125, loc=(0.085, 0, 0.29), mat='glass_coated', segs=24, rings=12)
            fb.box((0.07, 0.46, 0.2), loc=(-0.04, 0, 0.2), mat='paint_grey')
            fb.pop()
        fb.push(taper_frame(2, 0.5))                       # star trackers: three baffled heads
        fb.box((0.42, 0.5, 0.1), loc=(0, 0, 0.05), mat='mli_fine')
        for j, (tx, ty) in enumerate(((35, 0), (-20, 32), (-20, -32))):
            fb.push(T((0.08 * (1 - j % 2), 0.14 * (j - 1), 0.1)) @ RY(radians(tx)) @ RX(radians(ty)))
            fb.cyl(0.06, 0.25, loc=(0, 0, 0.125), axis=Z, mat='black_matte', segs=14, r2=0.085)
            fb.cyl(0.055, 0.01, loc=(0, 0, 0.04), axis=Z, mat='glass_dark', segs=14)
            fb.pop()
        fb.pop()
        for k in (1, 3, 5, 7):                             # conformal communication patches
            fb.push(taper_frame(k, 0.5))
            fb.box((0.5, 0.5, 0.04), loc=(0, 0, 0.02), mat='paint_grey')
            fb.box((0.44, 0.44, 0.016), loc=(0, 0, 0.048), mat='radar_face')
            fb.pop()
        fb.build(parent=mount)
        for k in (1, 3, 5, 7):                             # hull number on the diagonal faces
            ph = radians(45 * k)
            text_decal(ship.hull_number, 0.26, mount, _upright(oct_frame(k, 0.85, A + 0.045), ph), mat='stencil_black')


# ---- the nose dish -------------------------------------------------------------------------------------------
DISH_R = 11.0                 # 22 m aperture
DISH_F = 8.8                  # focal length (f/D 0.4)
XP = 1.5                      # the gimbal's pivot, forward of the module's front face
VX = 1.2                      # the reflector's vertex, forward of the pivot
DISH_LIMIT = 20.0             # degrees of travel either way on each gimbal axis
RING_IN, RING_OUT, RING_T = 0.95, 1.15, 0.24
HUB_R = 0.72
N_RIB = 24
N_RIM = 48
TXT_PORT = RZ(pi) @ RX(pi / 2)                # lettering on a face that looks to port, reading aft
TXT_STBD = RX(pi / 2)                         # and on one that looks to starboard, reading forward


def _dish_x(r, back=0.0):
    """Station of the reflector surface at radius r, measured from the pivot; `back` is behind it."""
    return VX + r * r / (4 * DISH_F) - back


def _rib_depth(r):
    return 0.1 + 0.5 * (1 - r / DISH_R)


class NoseDish(Part):
    """22 m unfurlable mesh reflector on the nose: gold-plated knitted mesh on 24 folding truss ribs
    inside a perimeter truss ring, with a phased-array feed at the focus on a mast. The whole antenna
    rides on a two-axis gimbal (a fork, a cardan ring, the hub) that slews it 20 degrees either way
    in yaw and in pitch; the feed steers the last few degrees electronically. Bolts to the hub ring
    of a SignalsModule. yaw, pitch: pose in degrees (positive to port and to dorsal). Registers both
    axes as controls so a viewer can slew it."""
    NAME = "NoseDish"
    X0 = 0.0
    LENGTH = XP + VX + DISH_F + 0.75
    NOTES = [
        [r"^NoseDish_Feed", "Dish feed", "Phased-array feed at the focus, on a mast, with its own radiator; steers the beam a few degrees electronically"],
        [r"^NoseDish_Mesh", "Reflector mesh", "Gold-plated molybdenum knitted mesh, 22 m across, tensioned to a paraboloid by a net of cords"],
        [r"^NoseDish_Mount", "Dish gimbal fork", "Fixed fork that carries the yaw axis: drive on the dorsal arm, resolver on the ventral"],
        [r"^NoseDish_Gimbal", "Dish gimbal ring", "Cardan ring between the yaw and pitch axes; each axis turns 20° either way"],
        [r"^NoseDish", "Main dish", "22 m unfurlable reflector: 24 folding truss ribs, a perimeter truss ring, stays to the hub and the feed"],
    ]

    def __init__(self, yaw=0.0, pitch=0.0, **kw):
        super().__init__(**kw)
        lim = DISH_LIMIT
        self.yaw, self.pitch = max(-lim, min(lim, yaw)), max(-lim, min(lim, pitch))

    # -- the fixed half: adapter, pedestal and fork ---------------------------------------------------
    def _mount(self, mount):
        mb = MB("NoseDish_Mount")
        mb.lathe([(0.0, 0.0), (0.0, 0.94), (0.12, 0.94), (0.12, 0.78), (0.46, 0.78), (0.5, 0.74), (0.5, 0.0)], mat='paint_grey', segs=48)
        mb.bolt_circle(0.86, 32, 0.12, r=0.02, h=0.03)
        mb.ring(0.44, 0.5, 0.3, 0.6, mat='alu', segs=32, chamfer=0.01)                 # cable-wrap cover
        mb.bolt_circle(0.52, 12, 0.5, r=0.012, h=0.014)
        arm = [(0.12, 0.6), (0.5, 0.6), (0.74, 1.27), (XP + 0.24, 1.27), (XP + 0.24, 1.62), (0.55, 1.62), (0.12, 1.0)]
        for sz in (1, -1):
            mb.prism(arm, 0.46, matrix=RX(sz * pi / 2), mat='paint_grey')
            for sy in (1, -1):                             # stiffener up each cheek
                mb.rod((0.2, sy * 0.238, sz * 0.72), (0.62, sy * 0.238, sz * 1.5), 0.02, mat='alu', segs=6)
            # yaw bearing housing in the arm's tip; the drive sits outboard of the dorsal one, the resolver of the ventral
            mb.cyl(0.3, 0.37, loc=(XP, 0, sz * 1.445), axis=Z, mat='alu', segs=32)
            mb.cyl(0.27, 0.03, loc=(XP, 0, sz * 1.255), axis=Z, mat='steel', segs=32)
            for k in range(12):
                a = 2 * pi * k / 12
                mb.cyl(0.012, 0.014, loc=(XP + 0.27 * cos(a), 0.27 * sin(a), sz * 1.637), axis=Z, mat='steel', segs=6)
            if sz > 0:
                mb.cyl(0.19, 0.2, loc=(XP, 0, 1.72), axis=Z, mat='paint_grey', segs=24)              # harmonic drive, two motors
                mb.cyl(0.21, 0.03, loc=(XP, 0, 1.635), axis=Z, mat='steel', segs=24)
                for sx in (-1, 1):
                    mb.cyl(0.07, 0.24, loc=(XP + sx * 0.3, 0, 1.74), axis=Z, mat='paint_dark', segs=14)
                    mb.box((0.14, 0.12, 0.06), loc=(XP + sx * 0.22, 0, 1.66), mat='alu')
                mb.cyl(0.03, 0.06, loc=(XP, 0.21, 1.74), axis=Y, mat='connector', segs=10)
            else:
                mb.cyl(0.13, 0.1, loc=(XP, 0, -1.67), axis=Z, mat='paint_dark', segs=20)             # resolver cap
                mb.cyl(0.028, 0.06, loc=(XP, 0.15, -1.67), axis=Y, mat='connector', segs=10)
            # harness up the arm to the hollow trunnion, where it crosses the axis
            for j, sy in enumerate((0.262, -0.262)):
                run = [(0.3, sy * 0.6, sz * 0.8), (0.3, sy, sz * 0.86), (0.62, sy, sz * 1.56), (XP - 0.1, sy, sz * 1.56)]
                if sz > 0:
                    run.append((XP, sy * 0.5, 1.66))
                mb.tube(run, 0.018, mat='braid' if j == 0 else 'steel', segs=8, fillet=0.06)
                for xc, zc in ((0.46, 1.21), (0.9, 1.56), (1.25, 1.56)):
                    mb.box((0.05, 0.03, 0.06), loc=(xc, sy, sz * zc), mat='alu')
            # end stops for the ring, and the pin that locks it for a burn
            for sy in (1, -1):
                mb.box((0.1, 0.08, 0.1), loc=(XP + 0.19, sy * 0.19, sz * 1.22), mat='rubber')
            mb.cyl(0.05, 0.2, loc=(XP - 0.33, 0, sz * 1.2), axis=Z, mat='steel_satin', segs=12)
            mb.box((0.16, 0.16, 0.1), loc=(XP - 0.33, 0, sz * 1.3), mat='paint_grey')
            mb.text("DISH GIMBAL  YAW 20 DEG", 0.045, matrix=T((0.9, 0.232, sz * 1.445)) @ TXT_PORT, mat='stencil_white')
            mb.text("KEEP CLEAR  DISH SLEWS", 0.045, matrix=T((0.9, -0.232, sz * 1.445)) @ TXT_STBD, mat='stencil_white')
        mb.build(parent=mount)

    # -- the cardan ring: turns in yaw on the fork, carries the pitch axis ------------------------------
    def _ring(self, yaw_e):
        mb = MB("NoseDish_Gimbal")
        h = RING_T / 2
        mb.ring(-h, h, RING_IN, RING_OUT, mat='paint_grey', segs=72, chamfer=0.025)
        for sx in (-1, 1):
            mb.bolt_circle((RING_IN + RING_OUT) / 2, 36, sx * h, r=0.012, h=0.014, axis=sx * X, phase=pi / 36)
        for sz in (1, -1):                                 # yaw trunnions, into the fork
            mb.cyl(0.2, 0.1, loc=(0, 0, sz * (RING_OUT + 0.02)), axis=Z, mat='alu', segs=24)
            mb.cyl(0.12, 0.16, loc=(0, 0, sz * (RING_OUT + 0.1)), axis=Z, mat='steel', segs=20)
        for sy in (1, -1):                                 # pitch bearings, drive to port and resolver to starboard
            mb.cyl(0.26, 0.3, loc=(0, sy * (RING_IN + 0.11), 0), axis=Y, mat='alu', segs=28)
            for k in range(10):
                a = 2 * pi * k / 10
                mb.cyl(0.012, 0.014, loc=(0.22 * cos(a), sy * (RING_OUT + 0.115), 0.22 * sin(a)), axis=Y, mat='steel', segs=6)
        mb.cyl(0.19, 0.22, loc=(0, RING_OUT + 0.22, 0), axis=Y, mat='paint_grey', segs=24)
        for sx in (-1, 1):
            mb.cyl(0.07, 0.24, loc=(sx * 0.29, RING_OUT + 0.2, 0), axis=Y, mat='paint_dark', segs=14)
            mb.box((0.12, 0.06, 0.12), loc=(sx * 0.21, RING_OUT + 0.14, 0), mat='alu')
        mb.cyl(0.13, 0.1, loc=(0, -RING_OUT - 0.16, 0), axis=Y, mat='paint_dark', segs=20)
        # harness round the ring from the yaw trunnion to the pitch one, both ways for redundancy
        for (p0, p1) in ((80, 14), (100, 166), (-80, -14), (-100, -166)):
            mb.ring_arc(h + 0.03, RING_OUT - 0.05, radians(p0), radians(p1), 0.018, mat='braid', n=16, segs=8)
            for q in range(5):
                a = radians(p0 + (p1 - p0) * (q + 0.5) / 5)
                mb.box((0.03, 0.05, 0.05), loc=polar(RING_OUT - 0.05, a, h + 0.02), rot=RX(a), mat='alu')
        for k in (1, 3, 5, 7):                             # lock-pin sockets and pitch end stops
            a = radians(45 * k)
            mb.box((0.26, 0.1, 0.06), loc=polar(RING_IN - 0.02, a, 0), rot=RX(a - pi / 2), mat='alu')
        mb.build(parent=yaw_e)

    # -- the moving half: hub, ribs, rim, stays, mast ---------------------------------------------------
    def _reflector(self, dish_e):
        rs = [0.9 + (DISH_R - 0.9) * i / 22 for i in range(23)]
        mesh = MB("NoseDish_Mesh")
        mesh.lathe([(_dish_x(r), r) for r in rs], mat='mesh_gold', segs=96)
        # a second skin facing forward: real-time viewers draw one side of a surface only
        mesh.lathe([(_dish_x(r) + 0.004, r) for r in rs], mat='mesh_gold', segs=96, flip=True)
        # the cord net that pulls the mesh to shape shows as seams: one along every rib, hoops between
        for k in range(N_RIB):
            a = 2 * pi * k / N_RIB
            tang = Vector((0, -sin(a), cos(a))) * 0.03
            for r0, r1 in zip(rs, rs[1:]):
                p0, p1 = polar(r0, a, _dish_x(r0) + 0.008), polar(r1, a, _dish_x(r1) + 0.008)
                mesh.quad(p0 - tang, p0 + tang, p1 + tang, p1 - tang, mat='braid')
                mesh.quad(p1 - tang, p1 + tang, p0 + tang, p0 - tang, mat='braid')
        for r in (2.6, 4.3, 6.0, 7.7, 9.4):
            mesh.torus(r, 0.014, loc=(_dish_x(r) + 0.008, 0, 0), axis=X, mat='braid', seg_major=96, seg_minor=4)
        mesh.build(parent=dish_e, recalc=False)       # keep the two skins facing opposite ways

        mb = MB("NoseDish")
        # hub: a drum through the gimbal ring; rib-deployment drive on its aft end, rib roots on its forward flange
        mb.lathe([(-0.55, 0.0), (-0.55, 0.64), (-0.47, HUB_R), (0.62, HUB_R), (0.8, 0.98), (VX + 0.1, 1.04), (VX + 0.1, 0.0)], mat='paint_grey', segs=48)
        mb.cyl(0.32, 0.2, loc=(-0.65, 0, 0), axis=X, mat='paint_dark', segs=24)
        mb.cyl(0.36, 0.03, loc=(-0.555, 0, 0), axis=X, mat='steel', segs=24)
        mb.bolt_circle(0.5, 16, -0.55, r=0.014, h=0.016, axis=-X)
        for k in range(3):
            a = 2 * pi * k / 3 + 0.4
            mb.cyl(0.03, 0.07, loc=polar(0.22, a, -0.78), axis=X, mat='connector', segs=10)
        for x0 in (-0.4, 0.5):
            mb.ring(x0, x0 + 0.06, HUB_R - 0.02, HUB_R + 0.035, mat='alu', segs=48, chamfer=0.01)
        for sy in (1, -1):                                 # pitch trunnions, into the ring
            mb.cyl(0.24, 0.08, loc=(0, sy * (HUB_R + 0.03), 0), axis=Y, mat='alu', segs=24)
            mb.cyl(0.12, 0.3, loc=(0, sy * (HUB_R + 0.12), 0), axis=Y, mat='steel', segs=20)
        for sz in (1, -1):                                 # access to the deployment drive
            f = radial_frame(sz * pi / 2, 0.05, HUB_R)
            mb.hatch(0.5, 0.42, matrix=f, mat='paint_grey', t=0.02, pitch=0.11, hinge=False)
            mb.text("RIB DEPLOY DRIVE", 0.045, matrix=_upright(f, sz * pi / 2) @ T((0, 0, 0.022)), mat='stencil_white')
        mb.ring(0.86, 0.94, 0.96, 1.08, mat='titanium', segs=48, chamfer=0.015)         # anchor ring for the back stays
        mb.ring(VX + 0.1, VX + 0.125, 0.5, 0.86, mat='alu', segs=48, chamfer=0.006)            # front cover over the rib latches
        mb.bolt_circle(0.82, 24, VX + 0.125, r=0.014, h=0.014)
        mb.bolt_circle(0.54, 12, VX + 0.125, r=0.014, h=0.014)
        mb.bolt_circle(0.95, 24, VX + 0.1, r=0.018, h=0.02, phase=pi / 24)
        mb.ring(VX - 0.12, VX + 0.12, 0.98, 1.14, mat='titanium', segs=48, chamfer=0.02)    # rib root ring
        xr = _dish_x(DISH_R, 1.5)
        xf = _dish_x(DISH_R, 0.0)
        for k in range(N_RIB):
            a = 2 * pi * k / N_RIB
            front = [polar(r, a, _dish_x(r, 0.07)) for r in rs]
            back = [polar(r, a, _dish_x(r, 0.07 + _rib_depth(r))) for r in rs]
            mb.tube(front, 0.04, mat='carbon', segs=8)
            mb.tube(back, 0.028, mat='carbon', segs=6)
            for i in range(len(rs)):                       # battens, and a diagonal in every other bay
                if i % 2 == 0:
                    mb.rod(front[i], back[i], 0.016, mat='carbon', segs=5)
                if i % 2 == 0 and i + 2 < len(rs):
                    mb.rod(back[i], front[i + 2], 0.012, mat='carbon', segs=5)
            mb.push(RX(a))
            mb.box((0.26, 0.14, 0.2), loc=(VX - 0.1, 1.16, 0), mat='titanium')                 # root hinge and its latch
            mb.cyl(0.035, 0.2, loc=(VX - 0.1, 1.22, 0), axis=Z, mat='steel', segs=10)
            mb.pop()
            mb.sphere(0.075, loc=front[11], mat='titanium', segs=10, rings=6)                  # the rib folds once more, at half span
            mb.sphere(0.06, loc=back[11], mat='titanium', segs=10, rings=6)
            mb.sphere(0.07, loc=front[-1], mat='titanium', segs=10, rings=6)
            # back stay from the hub to the rib tip holds the figure against thrust
            mb.rod(polar(1.02, a, 0.9), polar(DISH_R - 0.03, a, xr), 0.012, mat='steel', segs=5)
            mb.cyl(0.03, 0.22, loc=polar(1.02, a, 0.9) + (polar(DISH_R, a, xr) - polar(1.02, a, 0.9)).normalized() * 0.3,
                   axis=polar(DISH_R, a, xr) - polar(1.02, a, 0.9), mat='steel_satin', segs=8)   # turnbuckle
        for r in (3.65, 5.95, 8.25):                       # hoops tie the ribs together, front and back chords
            mb.torus(r, 0.022, loc=(_dish_x(r, 0.07), 0, 0), axis=X, mat='carbon', seg_major=96, seg_minor=6)
            mb.torus(r, 0.016, loc=(_dish_x(r, 0.07 + _rib_depth(r)), 0, 0), axis=X, mat='carbon', seg_major=96, seg_minor=5)
        # perimeter truss ring: two hoops with battens and diagonals, as on an AstroMesh reflector
        for xh in (xf, xr):
            mb.torus(DISH_R, 0.04, loc=(xh, 0, 0), axis=X, mat='carbon', seg_major=N_RIM, seg_minor=6)
        for k in range(N_RIM):
            a, a2 = 2 * pi * k / N_RIM, 2 * pi * (k + 1) / N_RIM
            mb.rod(polar(DISH_R, a, xf), polar(DISH_R, a, xr), 0.03, mat='carbon', segs=6)
            p, q = (polar(DISH_R, a, xf), polar(DISH_R, a2, xr)) if k % 2 == 0 else (polar(DISH_R, a, xr), polar(DISH_R, a2, xf))
            mb.rod(p, q, 0.018, mat='carbon', segs=5)
            for xh in (xf, xr):
                mb.cyl(0.06, 0.14, loc=polar(DISH_R, a, xh), axis=X, mat='titanium', segs=8)
            if k % 4 == 2:                                 # retro-reflector targets the feed's metrology lasers range on
                mb.push(T(polar(DISH_R, a, xf)) @ RX(a))
                mb.box((0.02, 0.05, 0.12), loc=(0.1, -0.05, 0), mat='alu')
                mb.cyl(0.05, 0.03, loc=(0.16, -0.07, 0), axis=X, mat='paint_dark', segs=12)
                mb.cyl(0.04, 0.008, loc=(0.178, -0.07, 0), axis=X, mat='mirror', segs=12)
                mb.pop()
            if k % 12 == 6:                                # the four motors that reeled the ring open
                mb.push(T(polar(DISH_R, a, xr)) @ RX(a))
                mb.equip((0.3, 0.22, 0.2), loc=(0.2, 0.17, 0), rot=RX(-pi / 2), mat='paint_grey', conn=2)
                mb.cyl(0.07, 0.2, loc=(0.2, 0.12, 0.2), axis=Z, mat='paint_dark', segs=12)
                mb.pop()
        for a, col in ((0.0, 'light_red'), (pi, 'light_green'), (pi / 2, 'light_white'), (-pi / 2, 'light_white')):
            mb.light(T(polar(DISH_R + 0.02, a, xf + 0.08)) @ RY(pi / 2), mat=col)
        # feed mast along the axis, its harness, and stays from the feed to the rim
        xfoc = VX + DISH_F
        mb.box((0.12, 0.84, 0.84), loc=(VX + 0.16, 0, 0), mat='titanium')
        mb.truss_square(VX + 0.22, xfoc - 0.55, 0.3, 9, r_long=0.04, r_batten=0.025, r_diag=0.018)
        for j, (sy, mat) in enumerate(((0.12, 'braid'), (0.0, 'steel'), (-0.12, 'braid'))):
            mb.rod((VX + 0.22, sy, 0.3), (xfoc - 0.55, sy, 0.3), 0.018, mat=mat, segs=6)
        for i in range(18):
            x = VX + 0.5 + (xfoc - 1.2 - VX) * i / 17
            mb.box((0.05, 0.36, 0.02), loc=(x, 0, 0.3), mat='alu')
        for k in range(12):
            a = 2 * pi * k / 12 + pi / 12
            mb.rod(polar(0.84, a, xfoc - 0.2), polar(DISH_R, a, xf), 0.012, mat='steel', segs=5)
        mb.build(parent=dish_e)

    def _feed(self, dish_e):
        xfoc = VX + DISH_F
        c8 = cos(pi / 8)
        fd = MB("NoseDish_Feed")
        fd.lathe([(xfoc - 0.46, 0.0), (xfoc - 0.46, 0.78), (xfoc + 0.22, 0.78), (xfoc + 0.22, 0.0)], mat='paint_grey', segs=8, phase=pi / 8)
        fd.ring(xfoc - 0.52, xfoc - 0.46, 0.66, 0.8, mat='alu', segs=8, phase=pi / 8, chamfer=0.012)
        fd.ring(xfoc - 0.24, xfoc - 0.16, 0.76, 0.87, mat='titanium', segs=24, chamfer=0.01)      # the stays' ring
        for k in range(12):
            a = 2 * pi * k / 12 + pi / 12
            fd.cyl(0.03, 0.14, loc=polar(0.86, a, xfoc - 0.2), axis=polar(1.0, a, -0.75), mat='steel_satin', segs=8)
        # the array: tiles that look back at the reflector, round the mast's foot
        for i in range(-2, 3):
            for j in range(-2, 3):
                y, z = i * 0.25, j * 0.25
                if abs(i) + abs(j) > 3 or (abs(i) <= 1 and abs(j) <= 1):
                    continue
                fd.box((0.03, 0.235, 0.235), loc=(xfoc - 0.475, y, z), mat='radar_face')
        fd.box((0.06, 0.74, 0.74), loc=(xfoc - 0.49, 0, 0), mat='titanium')                     # mast head fitting
        for k in range(8):
            f = radial_frame(radians(45 * k), xfoc - 0.12, 0.78 * c8)
            if k % 2 == 1:                                 # finned amplifier trays on the diagonals
                fd.push(f)
                fd.box((0.56, 0.46, 0.03), loc=(0, 0, 0.015), mat='alu')
                for q in range(7):
                    fd.box((0.52, 0.012, 0.08), loc=(0, (q - 3) * 0.065, 0.07), mat='alu')
                fd.bolts_rect(0.5, 0.4, 5, 2, z=0.03, r=0.01, h=0.01)
                fd.pop()
            elif k in (2, 6):
                fd.hatch(0.46, 0.38, matrix=f, mat='paint_grey', t=0.02, pitch=0.11, hinge=False)
            else:
                fd.text("MAIN FEED", 0.085, matrix=_upright(f, radians(45 * k)) @ T((0, 0.09, 0.003)), mat='stencil_white')
                fd.text("DANGER   RF", 0.06, matrix=_upright(f, radians(45 * k)) @ T((0, -0.1, 0.003)), mat='stencil_red')
        for k in (1, 5):                                   # metrology laser heads: they range on the rim targets
            a = radians(45 * k)
            fd.push(radial_frame(a, xfoc - 0.4, 0.78 * c8))
            fd.box((0.14, 0.14, 0.12), loc=(-0.2, 0, 0.06), mat='paint_dark')
            fd.cyl(0.045, 0.02, loc=(-0.275, 0, 0.06), axis=X, mat='glass_coated', segs=12)
            fd.pop()
        # the feed's own radiator faces forward, away from the reflector, on heat pipes
        fd.cyl(1.02, 0.035, loc=(xfoc + 0.36, 0, 0), axis=X, mat='rad_white', segs=8)
        fd.cyl(1.04, 0.02, loc=(xfoc + 0.335, 0, 0), axis=X, mat='alu', segs=8)
        for k in range(8):                                 # eight radiator segments, a heat pipe under each seam
            a = radians(45 * k + 22.5)
            fd.rod(polar(0.2, a, xfoc + 0.379), polar(0.98, a, xfoc + 0.379), 0.012, mat='alu', segs=4)
        fd.bolt_circle(0.92, 24, xfoc + 0.3775, r=0.012, h=0.01)
        for k in range(8):
            a = radians(45 * k + 22.5)
            fd.tube([polar(0.6, a, xfoc + 0.22), polar(0.6, a, xfoc + 0.29), polar(0.92, a, xfoc + 0.31)], 0.02, mat='copper', segs=6, fillet=0.04)
        fd.cyl(0.14, 0.1, loc=(xfoc + 0.43, 0, 0), axis=X, mat='alu', segs=16)                  # wide-beam acquisition horn
        fd.cyl(0.07, 0.26, loc=(xfoc + 0.6, 0, 0), axis=X, mat='alu', segs=20, r2=0.19)
        fd.cyl(0.19, 0.01, loc=(xfoc + 0.732, 0, 0), axis=X, mat='paint_white', segs=20)
        fd.light(T((xfoc + 0.38, 0.0, 0.8)) @ RY(pi / 2), mat='light_white')
        fd.light(T((xfoc + 0.38, 0.8, 0.0)) @ RY(pi / 2), mat='light_red')
        fd.light(T((xfoc + 0.38, -0.8, 0.0)) @ RY(pi / 2), mat='light_green')
        fd.build(parent=dish_e)

    def build(self, ship, mount):
        self._mount(mount)
        yaw_e = empty("NoseDish_Yaw", parent=mount, matrix=T((XP, 0, 0)) @ RZ(radians(self.yaw)), size=0.6)
        self._ring(yaw_e)
        dish_e = empty("NoseDish_Pitch", parent=yaw_e, matrix=RY(-radians(self.pitch)), size=0.6)
        self._reflector(dish_e)
        self._feed(dish_e)
        # axis: the empty's own axis the control turns about, in ship axes (+X nose, +Z dorsal)
        lim = DISH_LIMIT
        ship.controls.append({"group": "Main dish", "label": "Yaw", "node": tagged("NoseDish_Yaw"),
                              "axis": [0, 0, 1], "min": -lim, "max": lim, "rest": round(self.yaw, 3)})
        ship.controls.append({"group": "Main dish", "label": "Pitch", "node": tagged("NoseDish_Pitch"),
                              "axis": [0, -1, 0], "min": -lim, "max": lim, "rest": round(self.pitch, 3)})
        # the rim's worst case: both axes hard over, the trailing edge swung aft and the leading edge out
        ship.must_shadow("dish rim, slewed", self.station(XP - 2.4), 12.0)


# ---- the ship ----------------------------------------------------------------------------------------------
def build(variant="standard", deploy=1.0, plume=False, dish_yaw=0.0, dish_pitch=0.0):
    ship = Ship(NAME, class_word="PELTAST", hull_number="ACS-31", root_name="Peltast")
    ship.add(FusionEngine(plume=plume))
    ship.add(ShadowShield())
    ship.add(PowerModule())
    spine = ship.add(Spine(bays=SPINE_BAYS, panels=[k + 2 - STANDOFF for k in range(SPINE_BAYS)], deploy=deploy,
                           standoff=STANDOFF))
    trunk = ship.add(Trunk(deploy=deploy, first_bay=SPINE_BAYS + 1))
    tanks = ship.add(TankCluster(banks=1, width=TANK_WIDTH, bulkhead=False))
    signals = ship.add(SignalsModule(deploy=deploy), gap=ADAPTER)
    forward_adapter(ship, tanks, signals.x)
    ship.add(NoseDish(yaw=dish_yaw, pitch=dish_pitch))
    n_panels = 2 * (sum(spine.panels) + sum(trunk.panels))
    print(f"INFO radiators: spine {spine.panels} + trunk {trunk.panels} per side = {n_panels} panels, "
          f"{n_panels * 4.4 * 1.55:.0f} m2, {n_panels * 4.4 * 1.55 * 2 * 0.122:.0f} MW at 1,250 K")

    jammer(ship, "Jammer_Dorsal", ship.mounts["PD_aft_dorsal"])            # the power module's two pylons
    jammer(ship, "Jammer_Ventral", ship.mounts["PD_aft_ventral"])
    for i in range(4):
        units.rcs_pod(ship, f"ThrusterPod_Aft{i + 1}", ship.mounts[f"ThrusterPod_Aft{i + 1}"])
        units.rcs_pod(ship, f"ThrusterPod_Fwd{i + 1}", ship.mounts[f"ThrusterPod_Fwd{i + 1}"])
    units.dish(ship, "CommDish_Dorsal", ship.mounts["CommDish_Dorsal"], az=radians(140), el=radians(40))
    units.dish(ship, "CommDish_Ventral", ship.mounts["CommDish_Ventral"], az=radians(-60), el=radians(55))
    return ship


# ---- cameras for the stills --------------------------------------------------------------------------------
CAMS = {
    "hero_front": ((170, -96, 48), (42, 0, -1), 78),
    "hero_rear":  ((-80, -84, 40), (42, 0, -1), 64),
    "side":       ((42, -330, 0), (42, 0, 0), 92),
    "top":        ((42, 0, 330), (42, 0, 0), 92),
    "combat":     ((145, -70, -34), (42, 0, 0), 85),
    "dish":       ((108, -34, 18), (76, 0, 0), 40),
    "dish_back":  ((52, -26, 13), (74, 0, 0), 40),
    "module":     ((76.5, -13.5, 8.5), (68.5, 0, 0), 40),
    "trunk":      ((40, -30, 15), (58, 0, 0), 40),
    "truss":      ((27, -24, 13), (41, 0, 0), 45),
    "d_feed":     ((91.5, -5.5, 3.5), (84.3, 0, 0), 40),
    "d_gimbal":   ((70.5, -6.5, 3.6), (74.6, 0, 0), 40),
    "d_hub":      ((79.5, -5.5, 4.5), (75.0, 0, 0), 35),
    "d_rim":      ((72.5, -17.0, 4.0), (77.5, -10.5, 1.5), 35),
    "d_jammer":   ((33.5, -8.0, 7.0), (27.7, 0, 3.8), 35),
    "d_farm":     ((73.5, -6.0, 6.0), (69.0, 0, 1.4), 35),
}
FIT = {"hero_front": 0.05, "hero_rear": 0.05, "side": 0.04, "top": 0.04, "combat": 0.05}
HERO = "hero_front"


# The forward cameras were placed when the signals module began at 65.24 m; they move with it.
FWD_CAMS = ("dish", "dish_back", "module", "d_feed", "d_gimbal", "d_hub", "d_rim", "d_farm")


def _cam_dx(ship):
    return ship.part("SignalsModule").x - 65.24


def cameras(ship):
    d = _cam_dx(ship)
    cams = dict(CAMS)
    for name in FWD_CAMS:
        loc, tgt, lens = cams[name]
        cams[name] = ((loc[0] + d, loc[1], loc[2]), (tgt[0] + d, tgt[1], tgt[2]), lens)
    t = ship.part("Tanks")
    xm = t.x + t.length / 2 + 1.4
    cams["tanks"] = ((xm - 21, -30, 15), (xm, 0, 0), 40)
    return cams, FIT


def views(ship):
    """Close-up views for the interactive viewers, after the four whole-ship ones."""
    d = _cam_dx(ship)
    t = ship.part("Tanks")
    xm = t.x + t.length / 2 + 1.4
    return [
        {"name": "Dish", "pos": [108 + d, -34, 18], "tgt": [76 + d, 0, 0]},
        {"name": "Dish gimbal", "pos": [70.5 + d, -6.5, 3.6], "tgt": [74.6 + d, 0, 0]},
        {"name": "Signals module", "pos": [76.5 + d, -13.5, 8.5], "tgt": [68.5 + d, 0, 0]},
        {"name": "Tanks", "pos": [xm - 21, -30, 15], "tgt": [xm, 0, 0]},
        {"name": "Radiators", "pos": [40, -30, 15], "tgt": [58, 0, 0]},
        {"name": "Truss", "pos": [27, -24, 13], "tgt": [41, 0, 0]},
        {"name": "Engine", "pos": [-16, -22, 10], "tgt": [9, 0, 0]},
    ]


# the sets of stills tools/render_all.sh makes: set -> [(file prefix, deploy, cameras)]
STILLS = {
    "wide": [
        ("cruise", 1.0, ["hero_front", "hero_rear", "side", "top", "dish", "dish_back", "module", "tanks", "trunk", "truss"]),
        ("combat", 0.0, ["combat", "module"]),
    ],
    "close": [("detail", 1.0, ["d_feed", "d_gimbal", "d_hub", "d_rim", "d_jammer", "d_farm"])],
}
