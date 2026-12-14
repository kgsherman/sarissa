"""Peltast-class Autonomous Combat Drone: a small gun-and-missile picket that flies with the Sarissa.

The engine, shadow shield, power module and tank section are the library's, at one third of the
linear size. Heat falls with the cube of the size and surface with the square, so this ship needs
no spine truss: its radiators fold out of the flanks of a short octagonal fuselage (the Trunk).
It carries no lasers. DESIGN.md beside this file has the sizing.

    sh tools/run.sh build.py --ship peltast --earth 1 --plume 1 --cams hero_front
"""
from math import pi, sin, cos, tan, atan, radians, sqrt
from mathutils import Vector, Matrix

from shipkit.geo import MB, T, RX, RY, RZ, polar, radial_frame, text_decal, X, Y, Z
from shipkit.ship import Ship, Part
from shipkit.parts import units, radiators
from shipkit.parts.common import _upright, _bolts_z
from shipkit.parts.engine import FusionEngine
from shipkit.parts.shield import ShadowShield
from shipkit.parts.power import PowerModule
from shipkit.parts.tanks import TankCluster

NAME = "Peltast-class ACD"
TAGLINE = "Uncrewed gun and missile picket drone"

VARIANTS = {
    "standard": {
        "label": "Standard",
        "specs": [["Length", "34.9 m"], ["Tanks", "14 × 2.6 m³"], ["Hydrogen", "2.5 t"],
                  ["Loaded mass", "≈ 21 t"], ["Cruise Δv", "≈ 12.5 km/s"]],
    },
}
COMMON_SPECS = [["Diameter", "2.9 m"], ["Radiator span", "6.5 m"], ["Engine", "D–He3 fusion, 28 MW"],
                ["Guns", "2 × 30 mm"], ["Missiles", "8, cold-ejected"], ["Lasers", "none"], ["Crew", "none"]]

K = 1 / 3                     # scale of the library propulsion and tank parts
A = 3.5 * K                   # octagonal hull, half distance across flats (the tank section's bulkhead at this scale)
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


# ---- library parts at one third scale: the same hardware, described with this ship's figures ---------------
class DroneEngine(FusionEngine):
    NOTES = [
        [r"^MagneticNozzle", "Magnetic nozzle", "Three superconducting coil hoops instead of a bell; the plasma never touches metal"],
        [r"^Engine", "Fusion engine", "28 MW linear D–He3 field-reversed machine, one third the size of the Sarissa's"],
    ]


class DroneShield(ShadowShield):
    NOTES = [[r"^ShadowShield", "Shadow shield", "2.3 m disc, tungsten aft and lithium hydride forward; everything ahead of it sits in its shadow"]]


class DroneTanks(TankCluster):
    NOTES = [[r"^RM_Tank_(\d+)", "Reaction-mass tank RM / %s", "2.6 m³ of liquid hydrogen at 20 K, 0.87 m across"]] + TankCluster.NOTES[1:]


# ---- the trunk ---------------------------------------------------------------------------------------------
XB0 = 0.55                    # first frame: the aft adapter ends here
XE1 = 1.66                    # end of the equipment section
WX, LY = 2.6, 0.8             # radiator panel: along the hull, outward
BAY_H = 0.47                  # half height of a bay: it fills one flank face of the octagon
LIP = 0.22                    # how far the bay doors stand proud of the flank
BAYS = [(3.12, 2), (6.04, 3)]  # (centre station, panels) on each flank, aft to forward
XG = 4.58                     # frame between the two bays
XF0, XF1 = 7.50, 7.70         # forward bulkhead
FLANK_SIDE = {1: 1, 3: -1, 5: 1, 7: -1}     # which edge of each diagonal face meets a flank (sign of local y)


class Trunk(Part):
    """Octagonal fuselage between the power module and the tanks, with the radiators in its flanks.

    Two folding radiator bays on each side replace the flank armour; their doors stand 0.22 m proud and
    fold back onto the diagonal faces. Aft, eight struts pick up the power module's forward ring;
    forward, four hard points take the tank section's adapter. Expects a power module at this ship's
    scale (K) directly aft and a TankCluster at the same scale forward."""
    NAME = "Trunk"
    X0 = 0.0
    LENGTH = 8.0
    NOTES = [
        [r"^MainRad_[PS]\d+_Panel", "Radiator panel", "Carbon–carbon heat-pipe panel, 2.6 × 0.8 m, running at about 1,250 K"],
        [r"^MainRad_[PS]\d+_Arm", "Radiator scissor arm", "Scissor arm that folds the panel stack, as on the ISS radiators"],
        [r"^MainRad_[PS]\d+_(Door|Hinge)", "Radiator bay door", "Armoured door; open, it lies back on the diagonal face of the fuselage"],
        [r"^MainRad", "Radiator bay", "Housing let into the fuselage flank for one folded stack of radiator panels"],
        [r"^Trunk", "Trunk", "Octagonal fuselage carrying the four radiator bays, coolant pumps and mains. It replaces a spine truss"],
    ]

    def __init__(self, deploy=1.0, **kw):
        super().__init__(**kw)
        self.deploy = deploy

    def build(self, ship, mount):
        L = self.LENGTH
        rci = AI / C8
        mb = MB("Trunk")
        # ---- aft adapter: the power module's forward ring fans out to the eight corners of the first frame
        mb.ring(0.0, 0.08, 0.36, 0.49, mat='alu', segs=48, chamfer=0.015)
        mb.bolt_circle(0.44, 24, 0.085, r=0.012, h=0.02)
        for k in range(8):
            pc = radians(22.5 + 45 * k)
            mb.strut(polar(0.43, pc, 0.07), polar(RC - 0.06, pc, XB0), 0.04, mat='carbon', segs=10)
            mb.sphere(0.075, loc=polar(RC - 0.06, pc, XB0 - 0.02), mat='titanium', segs=12, rings=8)
        for sy in (-1, 1):                                 # coolant mains: hot supply above, return below
            mb.tube([(-0.3, sy * 0.2, -0.1), (XB0 + 0.03, sy * 0.2, -0.1)], 0.06, mat='mli_silver', segs=14)
            mb.tube([(-0.3, sy * 0.17, -0.24), (XB0 + 0.03, sy * 0.17, -0.24)], 0.045, mat='mli_silver_fine', segs=12)
            mb.bellows((0.2, sy * 0.2, -0.1), (0.4, sy * 0.2, -0.1), 0.06, pitch=0.05)
            mb.flange((XB0 - 0.02, sy * 0.2, -0.1), X, 0.06, n=8, t=0.03, lip=0.04)
            mb.flange((XB0 - 0.02, sy * 0.17, -0.24), X, 0.045, n=6, t=0.03, lip=0.035)
        mb.tube([(-0.2, 0, 0.167), (XB0 + 0.03, 0, 0.167)], 0.075, mat='mli_silver', segs=14)      # propellant feed
        mb.flange((XB0 - 0.02, 0, 0.167), X, 0.075, n=8, t=0.03, lip=0.04)
        mb.bands((0.0, 0, 0.167), (XB0 - 0.05, 0, 0.167), 0.075, 4, mat='kapton', w=0.03, t=0.005)

        # ---- pressure walls: closed octagons fore and aft, a dorsal and a ventral half where the bays are
        for xa, xb in ((XB0, XE1), (XF0, XF1)):
            mb.lathe([(xa, 0.0), (xa, rci), (xb, rci), (xb, 0.0)], mat='paint_dark', segs=8, phase=pi / 8)
        zb = BAY_H + 0.09                                  # top of a bay housing
        t8 = AI * tan(pi / 8)
        half = [(AI - (zb - t8), zb), (t8, AI), (-t8, AI), (-(AI - (zb - t8)), zb)]
        for sgn in (1, -1):
            mb.prism([(sgn * y, sgn * z) for y, z in half], XF0 - XE1, matrix=T(((XE1 + XF0) / 2, 0, 0)) @ P_YZ, mat='paint_dark')
        mb.box((0.08, 2 * (A + LIP), 2 * zb), loc=(XG, 0, 0), mat='alu')        # frame post between the bays
        for x in (XB0, XE1 - 0.05, XF0 + 0.05):
            mb.ring(x - 0.05, x + 0.05, RC - 0.22, RC + 0.05, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)
        for k in (1, 2, 3, 5, 6, 7):
            mb.push(oct_frame(k, XG))
            mb.box((0.1, W + 0.05, 0.1), loc=(0, 0, 0.0), mat='alu')
            mb.pop()

        # ---- armour: every face of the equipment section; dorsal, ventral and the inner strip of the
        # diagonals over the bays. The outer strip of each diagonal is the landing for an open door.
        for k in range(8):
            face_plates(mb, k, XB0 + 0.08, XE1 - 0.12, 1, 2)
        for xa, xb in ((XE1 + 0.02, XG - 0.07), (XG + 0.07, XF0 - 0.02)):
            for k in (2, 6):
                face_plates(mb, k, xa, xb, 3, 2)
            for k, s in FLANK_SIDE.items():
                inner = (-W / 2 + 0.03, W / 2 - 0.37) if s > 0 else (-W / 2 + 0.37, W / 2 - 0.03)
                land = (W / 2 - 0.34, W / 2 - 0.1) if s > 0 else (-W / 2 + 0.1, -W / 2 + 0.34)
                face_plates(mb, k, xa, xb, 3, 1, ya=inner[0], yb=inner[1])
                face_plates(mb, k, xa, xb, 1, 1, ya=land[0], yb=land[1], thick=0.012, mat='paint_grey', bolts=None)
        for k in range(8):                                 # corner longerons; the flank corners stop at the bays
            pc = radians(22.5 + 45 * k)
            runs = [(XB0, XF1)] if k in (1, 2, 5, 6) else [(XB0, XE1), (XF0, XF1)]
            for xa, xb in runs:
                mb.rod(polar(RC + 0.01, pc, xa), polar(RC + 0.01, pc, xb), 0.045, mat='alu', segs=10)

        # ---- forward bulkhead: four hard points for the tank section's adapter struts
        cr = 1.3 * sqrt(2) * K
        for k in range(4):
            pc = radians(45 + 90 * k)
            mb.cyl(0.06, L - XF1, loc=polar(cr, pc, (XF1 + L) / 2), axis=X, mat='titanium', segs=12)
            mb.rod(polar(cr + 0.38, pc, XF1), polar(cr + 0.02, pc, L - 0.05), 0.03, mat='titanium', segs=8)
            mb.strut(polar(cr, pc, L - 0.06), polar(cr, pc + pi / 2, L - 0.06), 0.028, mat='carbon', segs=8)
        mb.tube([(XF1 - 0.03, 0, 0.167), (L + 0.08, 0, 0.167)], 0.045, mat='mli_silver', segs=12)
        mb.flange((XF1 + 0.03, 0, 0.167), X, 0.045, n=6, t=0.03, lip=0.035)
        mb.build(parent=mount)

        # ---- radiator bays --------------------------------------------------------------------------
        panel = radiators.make_hot_panel(WX, LY)
        arm = radiators.make_arm(sqrt(LY ** 2 + 0.3 ** 2))
        for side in (1, -1):
            for i, (xc, n) in enumerate(BAYS):
                depth = 0.38 + 0.11 * 1.14 * n             # as radiators.build_array makes the housing
                y0 = A + LIP - depth                       # so every door closes in the same plane
                frame = T((xc, side * y0, 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
                tag = f"{i + 1}{'P' if side > 0 else 'S'}"
                radiators.build_array(mount, f"MainRad_{'P' if side > 0 else 'S'}{i + 1}", frame, n, panel, arm,
                                      WX, LY, BAY_H, self.deploy, anim=ship.anim, hot=True, door_swing=222.0, roof_label=False,
                                      label=f"RAD {tag}   1250 K")
                ship.must_shadow(f"radiator {tag} tip", self.station(xc - WX / 2), y0 + 0.2 + n * (LY + 0.01))
        self.detail(mount)

    def detail(self, mount):
        mb = MB("Trunk_Detail")
        # electromagnetic pumps on the flanks of the equipment section, where an arm can reach them
        xp = (XB0 + XE1) / 2 - 0.02
        for k in (0, 4):
            ph = radians(45 * k)
            up = _upright(oct_frame(k, xp, A + 0.04), ph)          # +y toward dorsal on both flanks
            mb.push(up @ T((0, -0.14, 0)))
            mb.cylx(-0.3, 0.3, 0.115, z=0.19, mat='steel_satin', segs=20)
            for j in range(4):
                mb.cyl(0.13, 0.055, loc=(-0.18 + j * 0.12, 0, 0.19), axis=X, mat='copper', segs=20)
            for sx in (-1, 1):
                mb.flange((sx * 0.32, 0, 0.19), X, 0.06, n=8, t=0.03, lip=0.05)
                mb.tube([(sx * 0.3, 0, 0.19), (sx * 0.42, 0, 0.19), (sx * 0.42, 0, 0.0)], 0.05, mat='mli_silver_fine',
                        segs=10, fillet=0.08)
                mb.box((0.06, 0.3, 0.1), loc=(sx * 0.2, 0, 0.05), mat='alu')
            mb.pop()
            mb.text("Li LOOP  EM PUMP", 0.055, matrix=up @ T((0, 0.33, 0.006)), mat='stencil_black')
        for k in (1, 3, 5, 7):                             # isolation valves behind bolted panels
            ph = radians(45 * k)
            mb.hatch(0.66, 0.56, matrix=oct_frame(k, xp, A + 0.04), mat='paint_white', pitch=0.14, hinge=False)
            mb.text("ISOLATION VALVES", 0.045, matrix=_upright(oct_frame(k, xp, A + 0.062), ph), mat='stencil_black')
        # dorsal: junction box, and the cable raceway that runs the length of the trunk
        mb.push(oct_frame(2, 0.0, A + 0.04))
        mb.equip((0.5, 0.42, 0.16), loc=(xp, 0, 0.08), mat='paint_grey', feet=True, conn=4, conn_axis=1)
        x0r, x1r = xp + 0.3, XF1
        mb.box((x1r - x0r, 0.24, 0.025), loc=((x0r + x1r) / 2, 0, 0.0125), mat='alu')
        for dy in (-0.07, 0.0, 0.07):
            mb.tube([(x0r, dy, 0.05), (x1r, dy, 0.05)], 0.022, mat='rubber', segs=6)
        for j in range(int((x1r - x0r) / 0.6)):
            mb.box((0.03, 0.22, 0.06), loc=(x0r + 0.3 + j * 0.6, 0, 0.045), mat='steel')
        mb.pop()
        # ventral: grapple fixtures for berthing, fill and drain caps for the coolant loop
        mb.grapple(oct_frame(6, xp, A + 0.04))
        mb.grapple(oct_frame(6, BAYS[1][0], A + 0.04))
        mb.push(oct_frame(6, BAYS[0][0], A + 0.04))
        mb.box((0.4, 0.5, 0.08), loc=(0, 0, 0.04), mat='paint_grey')
        for sy in (-0.12, 0.12):
            mb.cyl(0.06, 0.08, loc=(0, sy, 0.12), axis=Z, mat='steel_satin', segs=14)
            mb.cyl(0.05, 0.03, loc=(0, sy, 0.17), axis=Z, mat='anod_red', segs=14)
        mb.pop()
        mb.text("Li FILL / DRAIN", 0.05, matrix=oct_frame(6, BAYS[0][0] + 0.5, A + 0.045), mat='stencil_black')
        mb.light(oct_frame(2, XF1 - 0.1, A + 0.06), mat='light_white')
        mb.light(oct_frame(6, XF1 - 0.1, A + 0.06), mat='light_white')
        mb.build(parent=mount)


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
    sensors, and a sensor head on the nose. No lasers. Its aft face matches the forward bulkhead of a
    TankCluster at this ship's scale. Publishes the mounts PD_fwd_dorsal and PD_fwd_ventral."""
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
    ship = Ship(NAME, class_word="PELTAST", hull_number="ACD-31", root_name="Peltast")
    ship.add(DroneEngine(plume=plume, scale=K))
    ship.add(DroneShield(scale=K))
    ship.add(PowerModule(scale=K))
    ship.add(Trunk(deploy=deploy))
    ship.add(DroneTanks(banks=2, scale=K))
    ship.add(MissionModule(), gap=0.04)

    # full-size guns on the mission module's pylons; everything else rides at the scale of its mount
    units.pd_gun(ship, "PD_fwd_dorsal", ship.mounts["PD_fwd_dorsal"], az=radians(18), el=radians(16))
    units.pd_gun(ship, "PD_fwd_ventral", ship.mounts["PD_fwd_ventral"], az=radians(-150), el=radians(30))
    units.rcs_pod(ship, "ThrusterPod_Aft1", ship.mounts["PD_aft_dorsal"])       # the power module's two pylons
    units.rcs_pod(ship, "ThrusterPod_Aft2", ship.mounts["PD_aft_ventral"])
    for i in range(4):
        units.rcs_pod(ship, f"ThrusterPod_Fwd{i + 1}", ship.mounts[f"ThrusterPod_Fwd{i + 1}"])
    units.dish(ship, "CommDish_Dorsal", ship.mounts["CommDish_Dorsal"], az=radians(30), el=radians(35))
    return ship


# ---- cameras for the stills --------------------------------------------------------------------------------
CAMS = {
    "hero_front": ((147, -96, 48), (17, 0, -1), 78),
    "hero_rear":  ((-103, -84, 40), (17, 0, -1), 64),
    "side":       ((17, -330, 0), (17, 0, 0), 92),
    "top":        ((17, 0, 330), (17, 0, 0), 92),
    "combat":     ((120, -70, -34), (17, 0, 0), 85),
    "trunk":      ((7.0, -10.5, 5.0), (14.0, 0.0, 0.0), 40),
    "wing":       ((20.5, -9.0, 5.5), (14.4, -1.0, 0.2), 40),
    "nose":       ((41.5, -8.5, 4.5), (32.0, 0, 0), 45),
    "guns":       ((26.8, -6.5, 5.0), (31.6, 0, 0.6), 38),
    "engine":     ((-5.5, -7.0, 3.5), (4.5, 0, 0), 45),
    "d_bay":      ((11.6, -5.4, 2.6), (13.4, -1.3, 0.2), 35),
    "d_adapter":  ((8.4, -3.8, 2.4), (10.7, 0, 0), 35),
    "d_cells":    ((33.6, -5.2, 2.4), (31.4, -1.5, 0.1), 35),
    "d_head":     ((37.6, -2.6, 1.8), (34.6, 0, 0), 40),
}
FIT = {"hero_front": 0.05, "hero_rear": 0.05, "side": 0.04, "top": 0.04, "combat": 0.05}
HERO = "hero_front"


def cameras(ship):
    return CAMS, FIT


def views(ship):
    """Close-up views for the interactive viewers, after the four whole-ship ones."""
    return [
        {"name": "Radiators", "pos": [7.0, -10.5, 5.0], "tgt": [14.0, 0, 0]},
        {"name": "Guns", "pos": [26.8, -6.5, 5.0], "tgt": [31.6, 0, 0.6]},
        {"name": "Nose", "pos": [41.5, -8.5, 4.5], "tgt": [32.0, 0, 0]},
        {"name": "Engine", "pos": [-5.5, -7.0, 3.5], "tgt": [4.5, 0, 0]},
    ]


# the sets of stills tools/render_all.sh makes: set -> [(file prefix, deploy, cameras)]
STILLS = {
    "wide": [
        ("cruise", 1.0, ["hero_front", "hero_rear", "side", "top", "trunk", "wing", "nose", "guns", "engine"]),
        ("combat", 0.0, ["combat", "trunk"]),
    ],
    "close": [("detail", 1.0, ["d_bay", "d_adapter", "d_cells", "d_head"])],
}
