"""Weapons module: missile batteries, water thermal store, service radiators, gun mounts."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS
from .octhull import oct_frame, bus_frame
from . import radiators


def build_weapons_module(root, open_cells=None):
    mb = MB("WeaponsModule")
    x0, x1 = X_WPN
    L = x1 - x0
    mb.lathe([(x0, 0.0), (x0, OCT_IN / C8), (x1, OCT_IN / C8), (x1, 0.0)], mat='paint_dark', segs=8, phase=pi / 8)
    w = 2 * OCT * tan(pi / 8)
    for k in range(8):
        f = oct_frame(k, x0)
        o = f @ Vector((0.06, -w / 2 + 0.035, 0.0))
        u = f.to_3x3() @ Vector((L - 0.12, 0, 0))
        v = f.to_3x3() @ Vector((0, w - 0.07, 0))
        excl = [(1 / 6 + 0.01, 4 / 6 - 0.01, 0.0, 1.0)] if k % 2 == 1 else None
        mb.plates_on_quad(o, u, v, 6, 2, gap=0.04, thick=0.04, mat='panel_alu', exclude=excl, bolts=0.09)
        ph = radians(45 * k + 22.5)
        mb.rod(polar(OCT / C8 + 0.01, ph, x0), polar(OCT / C8 + 0.01, ph, x1), 0.075, mat='alu', segs=10)
    for x in (x0, x1):
        mb.ring(x - 0.1, x + 0.1, 3.3, OCT / C8 + 0.07, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)

    # ---- missile batteries on the four diagonal faces ------------------------------
    bat_len = 3 * (L - 0.12) / 6
    bat_xc = x0 + 0.06 + (L - 0.12) * (1 / 6 + 4 / 6) / 2
    P = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # prism xy -> frame yz, extrude along x
    open_cells = open_cells or {1: [(2, 1), (5, 0)], 3: [(6, 1)], 5: [(1, 0), (4, 1)], 7: [(3, 0)]}
    px, py = 0.76, 0.86
    for k in (1, 3, 5, 7):
        mb.push(oct_frame(k, bat_xc))
        mb.prism([(-1.4, -0.02), (1.4, -0.02), (1.13, 0.66), (-1.13, 0.66)], bat_len - 0.02, matrix=P, mat='paint_grey')
        mb.box((bat_len - 0.02, 2.14, 0.012), loc=(0, 0, 0.667), mat='black_matte')
        # cell grid
        for sy in (-1, 1):
            mb.box((bat_len - 0.02, 0.17, 0.3), loc=(0, sy * 0.985, 0.81), mat='paint_grey')
        mb.box((bat_len - 0.02, 0.12, 0.3), loc=(0, 0, 0.81), mat='paint_grey')
        for i in range(9):
            wdt = 0.24 if i in (0, 8) else 0.1
            xo = (i - 4) * px + (0.07 if i == 8 else (-0.07 if i == 0 else 0))
            mb.box((wdt, 2.1, 0.3), loc=(xo, 0, 0.81), mat='paint_grey')
        for sy in (-1, 1):
            mb.box((bat_len - 0.3, 0.09, 0.012), loc=(0, sy * 1.02, 0.962), mat='hazard')
        for i in range(8):
            for j in (0, 1):
                cx = (i - 3.5) * px
                sy = -1 if j == 0 else 1
                cy = sy * py / 2
                is_open = (i, j) in open_cells.get(k, [])
                hinge = T((cx, sy * (py / 2 + 0.36), 0.965))
                if is_open:
                    hinge = hinge @ RX(sy * radians(-104))
                    mb.cyl(0.25, 0.5, loc=(cx, cy, 0.5), axis=Z, mat='paint_white', segs=24)
                    mb.sphere(0.25, loc=(cx, cy, 0.75), mat='glass_dark', segs=24, rings=12, scale=(1, 1, 0.62))
                    mb.cyl(0.262, 0.05, loc=(cx, cy, 0.74), axis=Z, mat='steel', segs=24)
                    mb.ring(0.0, 0.06, 0.275, 0.31, mat='alu', segs=24, matrix=T((cx, cy, 0.9)) @ RY(-pi / 2))
                mb.push(hinge)
                mb.box((0.68, 0.72, 0.05), loc=(0, -sy * 0.36, 0.025), mat='paint_white')
                mb.box((0.5, 0.06, 0.02), loc=(0, -sy * 0.36, 0.06), mat='paint_white')
                mb.box((0.06, 0.5, 0.02), loc=(0, -sy * 0.36, 0.06), mat='paint_white')
                for hx in (-0.2, 0.2):
                    mb.cyl(0.035, 0.14, loc=(hx, 0, 0.02), axis=X, mat='steel', segs=8)
                mb.box((0.1, 0.05, 0.035), loc=(0, -sy * 0.69, 0.06), mat='steel')
                mb.pop()
        # side detail: vents, conduit, lifting lugs
        for sy in (-1, 1):
            slope = atan2(0.27, 0.68)
            for i in range(6):
                mb.box((0.5, 0.03, 0.22), loc=(-2.2 + i * 0.88, sy * 1.275, 0.32), mat='paint_dark',
                       rot=RX(-sy * slope))
            mb.tube([(-bat_len / 2 + 0.2, sy * 1.47, 0.07), (bat_len / 2 - 0.2, sy * 1.47, 0.07)], 0.05, mat='steel', segs=8)
            for xl in (-2.6, 2.6):
                mb.box((0.2, 0.05, 0.14), loc=(xl, sy * 1.2, 0.56), mat='steel', rot=RX(-sy * slope))
        mb.pop()

    # ---- water / ice heat-sink tanks, dorsal and ventral --------------------------
    for k in (2, 6):
        mb.push(oct_frame(k, x0, OCT + 0.04))
        for sy in (-1, 1):
            c = T((0, sy * 0.71, 0.82))
            mb.lathe(capsule(0.55, 7.3, 0.62), mat='beta_cloth', segs=32, matrix=c)
            for xs_ in (1.4, 3.2, 4.65, 6.45):
                mb.ring(xs_ - 0.04, xs_ + 0.04, 0.6, 0.65, mat='steel', segs=32, matrix=c)
            for xs_ in (1.4, 4.65, 6.45):
                mb.box((0.16, 0.9, 0.3), loc=(xs_, sy * 0.71, 0.15), mat='alu')
        mb.tube([(7.25, -0.71, 0.82), (7.6, -0.71, 0.82), (7.6, 0.71, 0.82), (7.25, 0.71, 0.82)], 0.07,
                mat='steel', segs=10, fillet=0.12)
        mb.box((0.34, 0.34, 0.3), loc=(7.6, 0, 0.82), mat='paint_grey')
        # flash-evaporator steam vents
        for xv in (2.3, 5.55):
            mb.cyl(0.11, 0.9, loc=(xv, 0, 1.3), axis=Z, mat='steel_satin', segs=16)
            mb.cyl(0.11, 0.34, loc=(xv, 0, 1.9), axis=Z, mat='niobium', segs=20, r2=0.24)
            for j in range(3):
                mb.cyl(0.13, 0.04, loc=(xv, 0, 1.05 + j * 0.18), axis=Z, mat='copper', segs=16)
            mb.box((0.3, 0.9, 0.08), loc=(xv, 0, 0.9), mat='alu')
        mb.pop()

    # ---- servicing port (starboard) and access hatch (port) ------------------------
    mb.push(oct_frame(0, 108.7, OCT + 0.04))
    mb.cyl(0.62, 0.22, loc=(0, 0, 0.11), axis=Z, mat='alu', segs=40)
    mb.ring(0.0, 0.1, 0.42, 0.56, mat='steel', segs=40, matrix=T((0, 0, 0.2)) @ RY(-pi / 2))
    mb.cyl(0.42, 0.02, loc=(0, 0, 0.2), axis=Z, mat='paint_dark', segs=32)
    for j in range(3):
        a = radians(120 * j + 30)
        mb.box((0.14, 0.1, 0.16), loc=(0.5 * cos(a), 0.5 * sin(a), 0.33), mat='steel', rot=RZ(a))
    mb.pop()
    mb.push(oct_frame(4, 108.7, OCT + 0.04))
    mb.box((1.5, 1.2, 0.05), loc=(0, 0, 0.025), mat='paint_white')
    mb.box((1.6, 0.06, 0.07), loc=(0, 0.63, 0.035), mat='alu')
    mb.box((1.6, 0.06, 0.07), loc=(0, -0.63, 0.035), mat='alu')
    for sx in (-0.6, 0.6):
        mb.cyl(0.05, 0.16, loc=(sx, 0.63, 0.08), axis=X, mat='steel', segs=8)
    mb.pop()
    body = mb.build(parent=root)

    mounts = {
        "PD_fwd_dorsal": oct_frame(2, 109.2, OCT + 0.04),
        "PD_fwd_ventral": oct_frame(6, 109.2, OCT + 0.04),
    }
    return body, mounts


def build_service_radiators(root, deploy, anim):
    panel = radiators.make_white_panel()
    arm = radiators.make_arm(sqrt(1.4 ** 2 + 0.3 ** 2))
    for side in (1, -1):
        for i, xc in enumerate((100.4, 104.45)):
            frame = T((xc, side * (OCT + 0.05), 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
            radiators.build_array(root, f"ServiceRad_{'P' if side > 0 else 'S'}{i + 1}", frame, 8, panel, arm,
                                  3.2, 1.4, 0.86, deploy, skin='paint_white', door_mat='panel_alu', anim=anim, hot=False,
                                  label=f"SERVICE RADIATOR {i + 1}{'P' if side > 0 else 'S'}   450 K LOOP")


def detail_weapons(root):
    mb = MB("WeaponsModule_Detail")
    x0, x1 = X_WPN
    L = x1 - x0
    w = 2 * OCT * tan(pi / 8)
    bat_len = 3 * (L - 0.12) / 6
    bat_xc = x0 + 0.06 + (L - 0.12) * (1 / 6 + 4 / 6) / 2
    px, py = 0.76, 0.86
    ny_, nz_ = 0.68 / 0.7316, 0.27 / 0.7316
    for bi, k in enumerate((1, 3, 5, 7)):
        mb.push(oct_frame(k, bat_xc))
        for i in range(8):
            for j in (0, 1):
                cx = (i - 3.5) * px
                sy = -1 if j == 0 else 1
                cy = sy * py / 2
                is_open = (i, j) in OPEN_CELLS.get(k, [])
                hinge = T((cx, sy * (py / 2 + 0.36), 0.965))
                if is_open:
                    hinge = hinge @ RX(sy * radians(-104))
                    for (bx, by, sx_, sy_) in ((0, 0.33, 0.7, 0.03), (0, -0.33, 0.7, 0.03), (0.33, 0, 0.03, 0.7), (-0.33, 0, 0.03, 0.7)):
                        mb.box((sx_, sy_, 0.022), loc=(cx + bx, cy + by, 0.972), mat='steel_satin')
                    for sx_ in (-0.3, 0.3):                                     # lid stays
                        mb.rod((cx + sx_, sy * (py / 2 + 0.05), 0.95), hinge @ Vector((sx_, -sy * 0.34, 0.0)), 0.012,
                               mat='steel', segs=6)
                mb.push(hinge)
                lab = T((-0.2, -sy * 0.56, 0.052)) @ (RZ(pi) if sy > 0 else Matrix.Identity(4))
                mb.text(f"{'ABCDEFGH'[i]}{j + 1}", 0.1, matrix=lab, mat='stencil_black')
                mb.box((0.05, 0.03, 0.014), loc=(0.22, -sy * 0.66, 0.057), mat='anod_red')
                mb.pop()
        for sy in (-1, 1):                                                      # flank fasteners
            for t in (0.07, 0.93):
                yb, zb = sy * (1.4 - 0.27 * t), -0.02 + 0.68 * t
                for q in range(25):
                    xq = -bat_len / 2 + 0.2 + q * (bat_len - 0.4) / 24
                    mb.cyl(0.016, 0.014, loc=(xq, yb + sy * ny_ * 0.005, zb + nz_ * 0.005), axis=(0, sy * ny_, nz_),
                           mat='steel', segs=6)
        mb.hatch(1.3, 0.38, matrix=T((-bat_len / 2 + 0.01, 0, 0.28)) @ FACE_AFT, mat='paint_grey', hinge=False)
        mb.text(f"BATTERY {bi + 1}", 0.07, matrix=T((-bat_len / 2 - 0.004, 0, 0.56)) @ FACE_AFT, mat='stencil_white')
        # cable trunk and cold-ejection gas bottles forward of each battery
        mb.box((0.35, 0.8, 0.3), loc=(bat_len / 2 + 0.18, 0, 0.15), mat='paint_grey')
        for jb in range(4):
            xb_ = bat_len / 2 + 0.68 + 0.3 * jb
            mb.lathe(capsule(-0.85, 0.85, 0.13), mat='carbon', segs=16, matrix=T((xb_, 0, 0.18)) @ RZ(pi / 2))
            mb.cyl(0.03, 0.08, loc=(xb_, 0.9, 0.18), axis=Y, mat='anod_blue', segs=8)
        for sy in (-0.5, 0.5):
            mb.box((1.2, 0.06, 0.08), loc=(bat_len / 2 + 1.13, sy, 0.04), mat='alu')
            mb.box((1.2, 0.05, 0.02), loc=(bat_len / 2 + 1.13, sy, 0.315), mat='steel')
        mb.tube([(bat_len / 2 + 1.6, 0.95, 0.18), (bat_len / 2 + 0.36, 0.95, 0.18), (bat_len / 2 + 0.36, 0.45, 0.18)], 0.02,
                mat='steel', segs=6, fillet=0.06)
        lab = T((bat_len / 2 + 1.13, -1.16, 0.045))
        mb.text("N2 EJECT GAS  300 BAR", 0.06, matrix=lab @ (RZ(pi) if cos(radians(45 * k)) > 0 else Matrix.Identity(4)),
                mat='stencil_black')
        mb.pop()

    # hull plate identification
    for k in range(8):
        ph = radians(45 * k)
        for i in range(6):
            if k % 2 == 1 and i in (1, 2, 3):
                continue
            for j in (0, 1):
                yj = -w / 2 + 0.035 + (j + 0.5) * (w - 0.07) / 2
                f = oct_frame(k, x0 + 0.06 + (i + 0.2) * (L - 0.12) / 6, OCT + 0.042) @ T((0, yj - 0.5, 0))
                mb.text(f"W{k + 1}-{i + 1}{'AB'[j]}", 0.055, matrix=_upright(f, ph), mat='stencil_black')
    # harness conduits along four of the corner longerons
    for kc in (0, 3, 4, 7):
        ph = radians(45 * kc + 22.5)
        for dph, r_ in ((-2.2, 0.03), (2.2, 0.025)):
            pa = ph + radians(dph)
            mb.tube([polar(OCT / C8 + 0.05, pa, x0 + 0.25), polar(OCT / C8 + 0.05, pa, x1 - 0.25)], r_, mat='steel_satin', segs=6)
        for q in range(10):
            mb.push(radial_frame(ph, x0 + 0.6 + q * 1.3, OCT / C8 + 0.03))
            mb.box((0.06, 0.36, 0.06), mat='alu')
            mb.pop()

    # thermal store, magazine and coolant runs on the dorsal and ventral faces
    for mi, k in enumerate((2, 6)):
        mb.push(oct_frame(k, x0, OCT + 0.04))
        for sy in (-1, 1):
            for xs_ in (2.3, 5.55):                                             # heater blankets keep the store liquid
                mb.cyl(0.632, 0.5, loc=(xs_, sy * 0.71, 0.82), axis=X, mat='kapton', segs=32)
            mb.cyl(0.07, 0.16, loc=(6.9, sy * 0.71, 1.5), axis=Z, mat='steel_satin', segs=12)
            mb.cyl(0.085, 0.04, loc=(6.9, sy * 0.71, 1.6), axis=Z, mat='anod_blue', segs=12)
            mb.cyl(0.04, 0.2, loc=(6.55, sy * 0.71, 1.52), axis=Z, mat='steel', segs=8)
            mb.tube([(1.0, sy * 1.36, 0.5), (6.9, sy * 1.36, 0.5)], 0.018, mat='steel', segs=6)      # level gauge
            for xe in (1.0, 6.9):
                mb.box((0.08, 0.08, 0.1), loc=(xe, sy * 1.36, 0.5), mat='steel_satin')
        mb.equip((0.5, 0.6, 0.3), loc=(8.05, 0, 0.19), mat='paint_grey')                           # circulation pump
        mb.cyl(0.13, 0.42, loc=(8.05, 0, 0.47), axis=Y, mat='steel_satin', segs=16)
        mb.tube([(7.6, 0, 0.67), (7.6, 0, 0.5), (7.85, 0, 0.47)], 0.05, mat='steel', segs=8, fillet=0.06)
        for sy in (-1, 1):                                                      # coolant to the laser bank
            pts = [(8.3, sy * 0.2, 0.19), (8.55, sy * 0.2, 0.1), (8.55, sy * 1.15, 0.1), (12.92, sy * 1.15, 0.1)]
            mb.tube(pts, 0.05, mat='mli_silver_fine', segs=10, fillet=0.12)
            for xq in (9.3, 10.5, 11.7, 12.7):
                mb.box((0.1, 0.16, 0.06), loc=(xq, sy * 1.15, 0.03), mat='alu')
        mb.box((1.3, 1.5, 0.5), loc=(9.4, 0, 0.25), mat='paint_grey')                               # ready-use magazine
        mb.hatch(1.0, 1.1, matrix=T((9.4, 0, 0.5)), mat='paint_grey', hinge=True)
        mb.text(f"MAGAZINE {mi + 1}   30 MM   1200 RDS", 0.06, matrix=T((9.4, -0.754, 0.25)) @ SIDE_NEG, mat='stencil_white')
        mb.text(f"MAGAZINE {mi + 1}   30 MM   1200 RDS", 0.06, matrix=T((9.4, 0.754, 0.25)) @ SIDE_POS, mat='stencil_white')
        mb.box((0.36, 0.28, 0.16), loc=(10.2, 0, 0.09), mat='steel_satin')                          # feed duct to the mount
        mb.light(T((12.7, 1.25, 0.0)), mat='light_white')
        mb.pop()

    # servicing port furniture and navigation lights
    mb.push(oct_frame(0, 108.7, OCT + 0.04))
    for j in range(3):
        a = radians(120 * j + 90)
        mb.box((0.22, 0.06, 0.2), loc=(0.72 * cos(a), 0.72 * sin(a), 0.1), mat='alu', rot=RZ(a) @ RY(radians(-20)))
    mb.box((0.3, 0.3, 0.01), loc=(-1.0, 0.9, 0.005), mat='stencil_white')
    mb.box((0.24, 0.03, 0.012), loc=(-1.0, 0.9, 0.006), mat='stencil_black')
    mb.box((0.03, 0.24, 0.012), loc=(-1.0, 0.9, 0.006), mat='stencil_black')
    for sy in (-0.95, 0.95):
        mb.cyl(0.06, 0.1, loc=(0.2, sy, 0.05), axis=Z, mat='connector', segs=12)
    mb.text("SERVICE PORT   PROPELLANT / DATA", 0.065, matrix=T((0, -1.05, 0.004)) @ RZ(pi), mat='stencil_black')
    mb.pop()
    mb.light(oct_frame(0, 110.6, OCT + 0.04) @ T((0, -1.2, 0)), mat='light_red')
    mb.light(oct_frame(4, 110.6, OCT + 0.04) @ T((0, -1.2, 0)), mat='light_green')
    return mb.build(parent=root)


def weapons_decals(root):
    # missile battery labels on the sloped outboard flanks
    slope = atan2(0.27, 0.68)
    for i, k in enumerate((1, 3, 5, 7)):
        for sy in (-1, 1):
            f = oct_frame(k, 103.44) @ T((0, sy * 1.285, 0.32)) @ RX(sy * (pi / 2 - slope))
            if sy > 0:
                f = f @ RZ(pi)
            text_decal(f"VLS {i + 1}   16 CELL   COLD EJECT", 0.15, root, f @ T((0, 0.17, 0.02)), mat='stencil_black')
    # thermal store labels
    for k in (2, 6):
        for sy in (-1, 1):
            f = oct_frame(k, X_WPN[0], OCT + 0.04) @ T((3.9, sy * 0.71, 0.82)) @ RX(-sy * radians(55)) @ T((0, 0, 0.625))
            if sy > 0:
                f = f @ RZ(pi)
            text_decal("H2O THERMAL STORE", 0.2, root, f, mat='stencil_black', bend=0.625)


OPEN_CELLS = {1: [(2, 1), (5, 0)], 3: [(6, 1)], 5: [(1, 0), (4, 1)], 7: [(3, 0)]}


class WeaponsModule(Part):
    """Octagonal weapons module, 13 m long: four 16-cell missile batteries on the diagonal faces, water
    thermal store dorsal and ventral, two folding service radiators per side.

    deploy: 0 = service radiators stowed, 1 = deployed.
    Publishes the mounts PD_fwd_dorsal and PD_fwd_ventral. Its skin lines up with the tank cage rails."""
    NAME = "WeaponsModule"
    X0 = X_WPN[0]
    LENGTH = X_WPN[1] - X_WPN[0]
    NOTES = [
        [r"^ServiceRad_[PS]\d+_Panel", "Service radiator panel", "White 450 K loop for the weapons and electronics"],
        [r"^ServiceRad", "Service radiator", "Low-temperature loop for the weapons module"],
        [r"^WeaponsModule", "Weapons module", "64 cold-ejected missiles in four batteries, water thermal store, gun magazines"],
    ]

    def __init__(self, deploy=1.0, **kw):
        super().__init__(**kw)
        self.deploy = deploy

    def build(self, ship, mount):
        _body, mounts = build_weapons_module(mount)
        for name, f in mounts.items():
            ship.mounts[name] = self.frame(f)
        build_service_radiators(mount, self.deploy, ship.anim)
        detail_weapons(mount)
        weapons_decals(mount)
