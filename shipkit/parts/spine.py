"""Spine truss: carries the main radiator bays, coolant headers, the propellant line and the servicing arm."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS
from . import radiators


def build_spine(root, n_bays=7):
    mb = MB("Spine")
    x0, x1 = X_PWR_FWD, X_PWR_FWD + BAY_PITCH * n_bays
    mb.truss_square(x0, x1, SPINE_HALF, 2 * n_bays)
    # propellant feed line
    mb.tube([(x0 - 0.2, 0, 0.5), (x1 + 0.3, 0, 0.5)], 0.24, mat='mli_silver', segs=16)
    for i in range(n_bays + 1):
        x = x0 + 0.3 + i * BAY_PITCH
        mb.ring(x - 0.04, x + 0.04, 0.0, 0.31, mat='steel', segs=16, matrix=T((0, 0, 0.5)))
        mb.box((0.08, 2.5, 0.08), loc=(x + 0.2, 0, 0.2), mat='titanium')
    # coolant headers (hot supply above, return below) on each side
    for sy in (-1, 1):
        # the headers start 5.6 m aft of the spine, at the ring manifolds of the power module behind it
        mb.tube([(x0 - 5.6, sy * 0.85, -0.4), (x1 - 2.4, sy * 0.85, -0.4)], 0.19, mat='mli_silver', segs=14)
        mb.tube([(x0 - 5.6, sy * 0.85, -0.86), (x1 - 2.4, sy * 0.85, -0.86)], 0.14, mat='mli_silver_fine', segs=12)
        for i in range(n_bays):
            xc = x0 + BAY_PITCH * (i + 0.5)
            mb.tube([(xc - 0.6, sy * 0.85, -0.4), (xc - 0.6, sy * 1.32, -0.4)], 0.1, mat='steel_satin', segs=10)
            mb.tube([(xc + 0.6, sy * 0.85, -0.86), (xc + 0.6, sy * 1.32, -0.86)], 0.08, mat='steel_satin', segs=10)
            mb.box((0.3, 0.2, 0.3), loc=(xc - 0.6, sy * 1.1, -0.4), mat='paint_grey')   # isolation valve
    # cable trays
    mb.box((x1 - x0 - 0.4, 0.5, 0.05), loc=((x0 + x1) / 2, 0, 1.17), mat='alu')
    for dy in (-0.16, -0.05, 0.06, 0.17):
        mb.tube([(x0 + 0.2, dy, 1.23), (x1 - 0.2, dy, 1.23)], 0.038, mat='rubber', segs=6)
    for dy in (-0.5, -0.38, 0.42):
        mb.tube([(x0, dy, -1.16), (x1, dy, -1.16)], 0.03, mat='steel', segs=6)
    for i in range(2 * n_bays + 1):
        x = x0 + i * 2.4
        mb.box((0.06, 0.7, 0.1), loc=(x, 0, 1.2), mat='titanium')
    mb.build(parent=root)


def detail_spine(root, n_bays=7, servicer=True):
    mb = MB("Spine_Detail")
    x0, x1 = X_PWR_FWD, X_PWR_FWD + BAY_PITCH * n_bays
    n_frames = 2 * n_bays + 1
    for sy in (-1, 1):
        for i in range(n_bays):
            xc = x0 + BAY_PITCH * (i + 0.5)
            # the hot headers grow by tens of centimetres between cold and 1250 K: bellows in every bay
            mb.bellows((xc + 1.35, sy * 0.85, -0.4), (xc + 1.85, sy * 0.85, -0.4), 0.19)
            mb.bellows((xc - 1.9, sy * 0.85, -0.86), (xc - 1.5, sy * 0.85, -0.86), 0.14)
            mb.cyl(0.07, 0.22, loc=(xc - 0.6, sy * 1.1, -0.15), axis=Z, mat='paint_grey', segs=12)
            mb.cyl(0.04, 0.05, loc=(xc - 0.6, sy * 1.1, -0.02), axis=Z, mat='anod_red', segs=8)
            mb.cyl(0.018, 0.16, loc=(xc + 0.9, sy * 0.85, -0.14), axis=Z, mat='steel', segs=6)     # thermowell
            mb.box((0.05, 0.05, 0.06), loc=(xc + 0.9, sy * 0.85, -0.04), mat='connector')
        for i in range(n_frames):                                               # pipe hangers at each frame
            x = x0 + i * 2.4 + 0.14
            mb.cyl(0.205, 0.06, loc=(x, sy * 0.85, -0.4), axis=X, mat='alu', segs=16)
            mb.cyl(0.155, 0.06, loc=(x, sy * 0.85, -0.86), axis=X, mat='alu', segs=16)
            mb.rod((x, sy * 0.85, -1.0), (x, sy * 1.24, -1.27), 0.02, mat='alu', segs=6)
            mb.rod((x, sy * 1.04, -0.4), (x, sy * 1.26, -1.2), 0.02, mat='alu', segs=6)
        # electromagnetic pumps on the supply headers
        mb.cylx(31.1, 32.0, 0.26, y=sy * 0.85, z=-0.4, mat='steel_satin', segs=20)
        for j in range(5):
            mb.cyl(0.28, 0.07, loc=(31.27 + j * 0.14, sy * 0.85, -0.4), axis=X, mat='copper', segs=20)
        mb.flange((31.05, sy * 0.85, -0.4), X, 0.19, n=10, t=0.04, lip=0.07)
        mb.flange((32.05, sy * 0.85, -0.4), X, 0.19, n=10, t=0.04, lip=0.07)
        mb.equip((0.3, 0.2, 0.14), loc=(31.55, sy * 0.85, -0.06), mat='paint_grey', feet=False)
    # propellant feed line: blanket straps, prevalve, vent line
    mb.bands((x0 + 0.5, 0, 0.5), (x1 - 0.3, 0, 0.5), 0.24, round(44 * n_bays / 7), mat='kapton', w=0.05, t=0.006)
    mb.valve((31.6, 0, 0.5), X, 0.2, act=-Y)
    mb.tube([(x0, 0.36, 0.66), (x1, 0.36, 0.66)], 0.035, mat='steel', segs=8)
    for i in range(n_frames):
        x = x0 + i * 2.4 + 0.3
        mb.cyl(0.26, 0.05, loc=(x, 0, 0.5), axis=X, mat='alu', segs=16)
        mb.rod((x, 0.2, 0.62), (x, 1.22, 1.24), 0.02, mat='alu', segs=6)
        mb.rod((x, -0.2, 0.62), (x, -1.22, 1.24), 0.02, mat='alu', segs=6)
    # cable tray: tie bands, junction box and harness drop for every radiator bay
    for i in range(4 * n_bays):
        mb.box((0.03, 0.47, 0.1), loc=(x0 + 0.8 + i * 1.2, 0, 1.235), mat='steel')
    for i in range(n_bays):
        xc = x0 + BAY_PITCH * (i + 0.5)
        for sy in (-1, 1):
            mb.equip((0.36, 0.22, 0.12), loc=(xc, sy * 0.4, 1.26), mat='paint_grey', feet=False, conn=3, conn_axis=1)
            mb.tube([(xc - 0.1, sy * 0.52, 1.26), (xc - 0.1, sy * 1.2, 1.26), (xc - 0.1, sy * 1.2, 0.8),
                     (xc - 0.1, sy * 1.32, 0.8)], 0.022, mat='rubber', segs=6, fillet=0.08)

    # ---- servicing robot: with no crew, the ship has to mend itself -----------------
    if servicer:
        yr = -0.85
        mb.box((x1 - x0 - 1.2, 0.1, 0.07), loc=((x0 + x1) / 2, yr, 1.39), mat='alu')
        mb.box((x1 - x0 - 1.2, 0.03, 0.014), loc=((x0 + x1) / 2, yr + 0.07, 1.4), mat='steel')
        for i in range(n_frames):
            mb.box((0.14, 0.2, 0.06), loc=(x0 + i * 2.4 + (0.3 if i == 0 else (-0.3 if i == n_frames - 1 else 0)), yr, 1.345), mat='titanium')
        mb.push(T((x0 + min(25.1, BAY_PITCH * n_bays - 8.5), yr, 1.425)))        # the servicer parks three quarters of the way forward
        mb.box((1.2, 0.66, 0.2), loc=(0, 0, 0.14), mat='paint_white')
        for sx in (-0.42, 0.42):
            for sy in (-0.2, 0.2):
                mb.cyl(0.07, 0.08, loc=(sx, sy, 0.05), axis=Y, mat='steel', segs=12)
        mb.equip((0.45, 0.5, 0.25), loc=(-0.3, 0, 0.37), mat='mli_fine', feet=False, conn=2)
        mb.text("SERVICER 1", 0.09, matrix=T((0, -0.332, 0.14)) @ RX(pi / 2), mat='stencil_black')
        mb.cyl(0.19, 0.05, loc=(0.32, 0, 0.26), axis=Z, mat='steel', segs=20)       # shoulder yaw
        mb.cyl(0.17, 0.26, loc=(0.32, 0, 0.4), axis=Z, mat='paint_white', segs=20)
        mb.cyl(0.15, 0.5, loc=(0.32, 0, 0.68), axis=Y, mat='mli_fine', segs=18)     # shoulder pitch
        mb.cyl(0.155, 0.04, loc=(0.32, 0.27, 0.68), axis=Y, mat='steel', segs=18)
        mb.rod((0.32, 0.2, 0.68), (-3.3, 0.2, 0.68), 0.085, mat='paint_white', segs=14)      # upper boom, folded aft
        mb.cyl(0.14, 0.76, loc=(-3.3, -0.1, 0.68), axis=Y, mat='mli_fine', segs=18)           # elbow
        mb.rod((-3.3, -0.4, 0.68), (-0.3, -0.4, 0.68), 0.08, mat='paint_white', segs=14)     # forearm, folded forward
        mb.cyl(0.115, 0.3, loc=(-0.2, -0.4, 0.68), axis=Y, mat='mli_fine', segs=16)           # wrist pitch
        mb.cyl(0.105, 0.26, loc=(0.02, -0.4, 0.68), axis=X, mat='paint_white', segs=16)       # wrist roll
        mb.cyl(0.13, 0.34, loc=(0.34, -0.4, 0.68), axis=X, mat='alu', segs=20)                # latching end effector
        mb.cyl(0.1, 0.02, loc=(0.52, -0.4, 0.68), axis=X, mat='paint_dark', segs=20)
        for j in range(3):
            a = 2 * pi * j / 3
            mb.box((0.1, 0.03, 0.05), loc=(0.5, -0.4 + 0.13 * cos(a), 0.68 + 0.13 * sin(a)), mat='steel')
        for (bx, by) in ((-1.6, 0.2), (-1.8, -0.4)):                                          # boom cameras + lamps
            mb.box((0.16, 0.12, 0.12), loc=(bx, by, 0.83), mat='paint_dark')
            mb.cyl(0.04, 0.03, loc=(bx + 0.09, by, 0.83), axis=X, mat='glass_coated', segs=12)
            mb.cyl(0.035, 0.03, loc=(bx + 0.09, by + 0.05, 0.88), axis=X, mat='light_white', segs=10)
        mb.tube([(0.2, 0.2, 0.78), (-3.2, 0.2, 0.78)], 0.016, mat='rubber', segs=5)
        mb.tube([(-3.2, -0.4, 0.77), (-0.4, -0.4, 0.77)], 0.016, mat='rubber', segs=5)
        for bx in (-1.1, -2.6):                                                               # stowage cradles
            mb.box((0.1, 0.16, 0.56), loc=(bx, 0.2, 0.3), mat='alu')
            mb.box((0.1, 0.16, 0.56), loc=(bx, -0.4, 0.3), mat='alu')
            mb.box((0.1, 0.8, 0.05), loc=(bx, -0.1, 0.05), mat='alu')
        mb.grapple(T((-0.3, 0.0, 0.5)))
        mb.pop()
    return mb.build(parent=root)


def build_main_radiators(root, panels, deploy, anim, standoff=0):
    """A radiator bay on each side of every spine bay. `panels` gives the number of panels in each
    bay, aft to forward; 0 leaves a bay empty. Returns (x, tip radius) of each array's aft outer
    corner, in the part's own coordinates, for the shadow-cone check."""
    panel = radiators.make_hot_panel()
    arm = radiators.make_arm(sqrt(1.55 ** 2 + 0.3 ** 2))
    link = radiators.make_standoff_link() if standoff else None
    tips = []
    for side in (1, -1):
        for k, n in enumerate(panels):
            if not n:
                continue
            xc = X_PWR_FWD + BAY_PITCH * (k + 0.5)
            frame = T((xc, side * SPINE_HALF, 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
            radiators.build_array(root, f"MainRad_{'P' if side > 0 else 'S'}{k + 1}", frame, n, panel, arm,
                                  4.4, 1.55, 0.95, deploy, anim=anim, hot=True,
                                  label=f"RADIATOR BAY {k + 1}{'P' if side > 0 else 'S'}   {n} PANEL   1250 K",
                                  standoff=standoff, standoff_me=link)
            tips.append((xc - 2.2, SPINE_HALF + 0.2 + (n + standoff) * 1.55))
    return tips


class Spine(Part):
    """Square truss spine with a folding radiator bay on each side of every 4.8 m bay.

    bays:   number of 4.8 m bays (the reference ship has 7).
    panels: panels in each bay's radiator, aft to forward (default 2, 3, 4 ... so the wing tapers with
            the shadow cone); 0 leaves a bay without a radiator.
    deploy: 0 = radiators stowed, 1 = deployed.
    standoff: open links between each bay and its first panel (1.55 m each), to hold the hot panels
            off something carried beside the truss; the wing is that much longer.
    servicer: the rail-mounted servicing arm along the dorsal face; leave it off when something else
            (a tank, say) is carried there.
    Publishes the mounts ThrusterPod_Aft1..4 at its aft end. Expects a power module directly aft: the
    coolant headers reach 5.6 m back to its ring manifolds."""
    NAME = "Spine"
    X0 = X_PWR_FWD
    NOTES = [
        [r"^Spine", "Spine truss", "2.6 m square truss carrying the radiator bays, the coolant mains and the servicing arm"],
        [r"^MainRad_[PS]\d+_Panel", "Main radiator panel", "Carbon–carbon heat-pipe panel running at about 1,250 K"],
        [r"^MainRad_[PS]\d+_Arm", "Radiator scissor arm", "Scissor arm that folds the panel stack, as on the ISS radiators"],
        [r"^MainRad_[PS]\d+_(Door|Hinge)", "Radiator bay door", "Armoured door that closes over the stowed panels"],
        [r"^MainRad", "Main radiator bay", "Housing for one folded stack of radiator panels"],
    ]

    def __init__(self, bays=7, panels=None, deploy=1.0, servicer=True, standoff=0, **kw):
        super().__init__(**kw)
        self.bays = bays
        self.panels = list(panels) if panels is not None else [k + 2 for k in range(bays)]
        if len(self.panels) != bays:
            raise ValueError("panels needs one entry per bay")
        self.deploy = deploy
        self.servicer = servicer
        self.standoff = standoff
        self.LENGTH = BAY_PITCH * bays

    def build(self, ship, mount):
        build_spine(mount, self.bays)
        detail_spine(mount, self.bays, self.servicer)
        for x, tip in build_main_radiators(mount, self.panels, self.deploy, ship.anim, self.standoff):
            ship.must_shadow("radiator tip", self.station(x), tip * self.scale)
        for i in range(4):
            f = radial_frame(radians(45 + 90 * i), X_PWR_FWD + 0.5, SPINE_HALF * sqrt(2) + 0.05)
            ship.mounts[f"ThrusterPod_Aft{i + 1}"] = self.frame(f)
