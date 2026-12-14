"""Forward half: thrust cone, propellant tanks, weapons module, forward bus, main laser turret,
point defence, thrusters, antennas."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from .geo import MB, T, RX, RY, RZ, polar, radial_frame, empty, instance, text_decal, X, Y, Z
from . import mats
from . import aft
from .aft import capsule, _mesh_of, _obj

TANK_R = 4.2
DOME_H = 2.3
X_YRING = 69.6
X_T1 = (69.6, 80.4)
X_INTER = (80.4, 85.4)
X_T2 = (85.4, 95.7)
X_SKIRT = (95.7, 98.0)
X_WPN = (98.0, 111.0)
X_BUS = (111.0, 119.0)
OCT = 3.5                     # weapons module, half distance across flats
OCT_IN = 3.38
BUS_R1 = 2.2
C8 = cos(pi / 8)
BUS_BETA = atan((OCT - BUS_R1) / (X_BUS[1] - X_BUS[0]))


def align_x(d):
    return X.rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()


def dome(x_base, h, r, sign, n=14):
    """(x, r) profile of an elliptical tank dome. sign=-1: apex aft of base; +1: apex forward."""
    pts = []
    for k in range(n + 1):
        a = (pi / 2) * k / n
        pts.append((x_base + sign * h * cos(a), r * sin(a)))
    return pts if sign < 0 else list(reversed(pts))


# ------------------------------------------------------------------------------
def build_tanks(root):
    mb = MB("PropellantTanks")
    # thrust cone: spine corners -> Y-ring
    xs = aft.X_SPINE_FWD
    cr = aft.SPINE_HALF * sqrt(2)
    for k in range(4):
        pc = radians(45 + 90 * k)
        for off in (-67.5, -22.5, 22.5, 67.5):
            a = polar(cr, pc, xs)
            b = polar(TANK_R - 0.05, pc + radians(off), X_YRING - 0.1)
            mb.rod(a, b, 0.11 if abs(off) < 30 else 0.08, mat='carbon', segs=12)
            mb.sphere(0.17, loc=b, mat='titanium', segs=12, rings=8)
        mb.sphere(0.24, loc=polar(cr, pc, xs), mat='titanium', segs=14, rings=8)
    mb.ring(X_YRING - 0.22, X_YRING + 0.12, 4.0, 4.34, mat='alu', segs=96, chamfer=0.03)
    mb.bolt_circle(4.27, 72, X_YRING - 0.23, r=0.025, h=0.03)

    # aft dome, sump and feed
    mb.lathe(dome(X_YRING, DOME_H, TANK_R, -1), mat='mli_silver', segs=72)
    mb.cylx(66.75, 67.4, 0.34, mat='steel_satin', segs=24)
    mb.ring(66.7, 66.78, 0.0, 0.42, mat='steel', segs=24)
    mb.box((0.5, 0.5, 0.5), loc=(66.35, 0, 0), mat='paint_grey')
    mb.tube([(66.7, 0, 0), (65.5, 0, 0), (64.9, 0, 0.5), (64.0, 0, 0.5)], 0.24, mat='mli_silver', segs=16, fillet=0.35)

    # barrels: gold blanket under spaced aluminium bumper panels
    for (xa, xb) in (X_T1, X_T2):
        mb.lathe([(xa, TANK_R), (xb, TANK_R)], mat='mli_gold', segs=96)
        mb.curved_plates(xa + 0.16, xb - 0.1, TANK_R + 0.1, 24, 4, mat='panel_alu', thick=0.035, gap=0.05, arc_sub=3)
        for i in range(5):
            x = xa + 0.16 + i * (xb - 0.1 - xa - 0.16) / 4
            mb.ring(x - 0.025, x + 0.025, TANK_R, TANK_R + 0.09, mat='alu', segs=96)

    # intertank: stringer-stiffened skin
    xa, xb = X_INTER
    mb.lathe([(xa, TANK_R), (xb, TANK_R)], mat='paint_white', segs=96)
    for k in range(72):
        ph = radians(5 * k)
        mb.push(radial_frame(ph, (xa + xb) / 2, TANK_R))
        mb.box((xb - xa - 0.3, 0.07, 0.06), loc=(0, 0, 0.03), mat='paint_white')
        mb.pop()
    for x in (xa, (xa + xb) / 2, xb):
        mb.ring(x - 0.09, x + 0.09, TANK_R - 0.02, TANK_R + 0.15, mat='alu', segs=96, chamfer=0.02)
        mb.bolt_circle(TANK_R + 0.1, 96, x + 0.095, r=0.02, h=0.02)

    # forward skirt down to the weapons module
    xa, xb = X_SKIRT
    r_fwd = OCT / C8 + 0.02
    mb.lathe([(xa, TANK_R), (xb, r_fwd - 0.1)], mat='mli_gold', segs=96)
    mb.curved_plates(xa + 0.14, xb - 0.1, TANK_R + 0.08, 16, 1, r1=r_fwd - 0.02, mat='panel_alu', thick=0.035,
                     gap=0.05, arc_sub=4)
    mb.ring(xa - 0.09, xa + 0.09, TANK_R - 0.02, TANK_R + 0.15, mat='alu', segs=96, chamfer=0.02)

    # cable raceways, dorsal and ventral
    for ph_deg in (90, 270):
        ph = radians(ph_deg)
        seg = 2.7
        x = 69.1
        while x < 97.6:
            L = min(seg, 97.8 - x)
            mb.push(radial_frame(ph, x + L / 2, TANK_R + 0.135))
            mb.box((L - 0.04, 0.56, 0.2), loc=(0, 0, 0.1), mat='paint_white')
            mb.box((0.12, 0.66, 0.06), loc=(-L / 2 + 0.2, 0, 0.0), mat='alu')
            mb.box((0.12, 0.66, 0.06), loc=(L / 2 - 0.2, 0, 0.0), mat='alu')
            mb.pop()
            x += seg
        ph2 = ph + radians(7)
        mb.tube([polar(TANK_R + 0.2, ph2, 69.2), polar(TANK_R + 0.2, ph2, 97.6)], 0.04, mat='steel', segs=8)
        ph3 = ph - radians(7)
        mb.tube([polar(TANK_R + 0.2, ph3, 69.2), polar(TANK_R + 0.2, ph3, 97.6)], 0.03, mat='copper', segs=8)

    # forward-tank downcomer running outside the aft tank
    ph = radians(292.5)
    rp = TANK_R + 0.52
    mb.tube([polar(3.9, ph, 84.9), polar(rp, ph, 84.3), polar(rp, ph, 69.0), polar(3.2, ph, 67.4),
             polar(0.9, ph, 66.3), (66.3, 0, 0)], 0.27, mat='mli_silver', segs=16, fillet=0.7, fillet_n=7)
    for x in (70.5, 73.2, 75.9, 78.6, 81.3, 83.4):
        mb.push(radial_frame(ph, x, TANK_R + 0.13))
        mb.box((0.14, 0.7, 0.2), loc=(0, 0, 0.06), mat='titanium')
        mb.ring(-0.07, 0.07, 0.27, 0.32, mat='steel', segs=16, matrix=T((0, 0, 0.39)))
        mb.pop()
    for xb in (72.0, 77.2):
        for j in range(8):
            mb.torus(0.29, 0.035, loc=polar(rp, ph, xb + j * 0.085), axis=X, mat='steel', seg_major=18, seg_minor=6)

    # pressurant bottles (composite overwrapped) around the thrust cone
    for k in range(6):
        ph = radians(60 * k + 30)
        c = polar(3.35, ph, 66.3)
        mb.sphere(0.52, loc=c, mat='carbon', segs=24, rings=14)
        mb.cyl(0.12, 0.2, loc=c + Vector((0.55, 0, 0)), axis=X, mat='steel', segs=12)
        mb.cyl(0.12, 0.2, loc=c - Vector((0.55, 0, 0)), axis=X, mat='steel', segs=12)
        for off in (-12, 12):
            mb.rod(c + Vector((0.3, 0, 0)), polar(TANK_R - 0.05, ph + radians(off), X_YRING - 0.15), 0.035,
                   mat='titanium', segs=6)
        mb.tube([c - Vector((0.65, 0, 0)), polar(3.0, ph, 65.3), polar(2.2, ph, 64.9)], 0.03, mat='steel', segs=6,
                fillet=0.2)
    mb.torus(2.2, 0.04, loc=(64.9, 0, 0), axis=X, mat='steel', seg_major=48, seg_minor=6)

    # zero-boil-off cryocoolers with their own small radiators, on the intertank
    for ph_deg in (0, 180):
        ph = radians(ph_deg)
        mb.push(radial_frame(ph, 82.9, TANK_R + 0.06))
        mb.box((2.2, 1.3, 0.3), loc=(0.6, 0, 0.21), mat='mli_fine')
        mb.box((2.6, 1.9, 0.04), loc=(0.6, 0, 0.52), mat='rad_white')
        for sx in (-0.55, 0.6, 1.75):
            for sy in (-0.8, 0.8):
                mb.cyl(0.03, 0.3, loc=(sx, sy, 0.36), axis=Z, mat='alu', segs=6)
        mb.cyl(0.22, 0.9, loc=(-1.35, 0.4, 0.28), axis=X, mat='steel_satin', segs=16)
        mb.cyl(0.22, 0.9, loc=(-1.35, -0.4, 0.28), axis=X, mat='steel_satin', segs=16)
        mb.pop()
    # servicing / umbilical plate with a grapple fixture
    mb.push(radial_frame(radians(112.5), 82.9, TANK_R + 0.06))
    mb.box((1.6, 1.1, 0.14), loc=(0, 0, 0.07), mat='paint_grey')
    for i in range(4):
        mb.cyl(0.1, 0.12, loc=(-0.5 + i * 0.33, 0.25, 0.2), axis=Z, mat='steel', segs=14)
    mb.cyl(0.24, 0.1, loc=(0.2, -0.22, 0.19), axis=Z, mat='alu', segs=24)
    mb.cyl(0.03, 0.4, loc=(0.2, -0.22, 0.4), axis=Z, mat='steel', segs=8)
    mb.pop()
    return mb.build(parent=root)


# ------------------------------------------------------------------------------
def oct_frame(k, x, r=OCT):
    return radial_frame(radians(45 * k), x, r)


def bus_frame(k, s, lift=0.04):
    """Frame on face k of the tapered forward bus; s = 0..1 from aft to forward edge."""
    x = X_BUS[0] + (X_BUS[1] - X_BUS[0]) * s
    r = OCT - (OCT - BUS_R1) * s
    return radial_frame(radians(45 * k), x, r) @ RY(BUS_BETA) @ T((0, 0, lift))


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


def build_service_radiators(root, deploy):
    panel = aft.make_white_panel()
    arm = aft.make_arm(sqrt(1.4 ** 2 + 0.3 ** 2))
    for side in (1, -1):
        for i, xc in enumerate((100.4, 104.45)):
            frame = T((xc, side * (OCT + 0.05), 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
            aft.build_array(root, f"ServiceRad_{'P' if side > 0 else 'S'}{i + 1}", frame, 8, panel, arm,
                            3.2, 1.4, 0.86, deploy, skin='paint_white', door_mat='panel_alu',
                            label=f"SERVICE RADIATOR {i + 1}{'P' if side > 0 else 'S'}   450 K LOOP")


# ------------------------------------------------------------------------------
def build_forward_bus(root):
    mb = MB("ForwardBus")
    x0, x1 = X_BUS
    mb.lathe([(x0, 0.0), (x0, OCT_IN / C8), (x1, (BUS_R1 - 0.12) / C8), (x1, 0.0)], mat='paint_dark', segs=8, phase=pi / 8)
    w0 = 2 * OCT * tan(pi / 8)
    for k in range(8):
        ph = radians(45 * k)
        tang = Vector((0, sin(ph), -cos(ph)))
        o = polar(OCT, ph, x0 + 0.05) - tang * (w0 / 2 - 0.03)
        u = polar(BUS_R1, ph, x1 - 0.05) - polar(OCT, ph, x0 + 0.05)
        v = tang * (w0 - 0.06)
        mb.plates_on_quad(o, u, v, 4, 2, gap=0.04, thick=0.045, mat='paint_white', taper=(1.0, BUS_R1 / OCT), bolts=0.08)
        pc = radians(45 * k + 22.5)
        mb.rod(polar(OCT / C8 + 0.01, pc, x0), polar(BUS_R1 / C8 + 0.01, pc, x1), 0.07, mat='alu', segs=10)
    mb.ring(x1 - 0.12, x1 + 0.02, 1.7, BUS_R1 / C8 + 0.06, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)

    to_z = RY(-pi / 2)     # lathe axis (x) -> local z
    for k in range(8):
        if k % 2 == 1:
            # phased-array radar face
            mb.push(bus_frame(k, 0.40))
            mb.ring(0.0, 0.2, 0.96, 1.1, mat='paint_grey', segs=8, phase=pi / 8, matrix=to_z, chamfer=0.03)
            mb.lathe([(0.0, 0.0), (0.0, 0.97), (0.15, 0.97), (0.15, 0.0)], mat='radar_face', segs=8, phase=pi / 8, matrix=to_z)
            mb.bolt_circle(1.03, 16, 0.2, r=0.02, h=0.02, axis=Z, phase=pi / 16)
            for sy in (-1, 1):
                mb.box((0.5, 0.12, 0.1), loc=(-1.25, sy * 0.3, 0.05), mat='steel_satin')
            mb.pop()
            # conformal comm patch array further forward
            mb.push(bus_frame(k, 0.90))
            mb.box((0.56, 0.56, 0.05), loc=(0, 0, 0.025), mat='paint_grey')
            mb.box((0.48, 0.48, 0.02), loc=(0, 0, 0.055), mat='radar_face')
            mb.pop()
        else:
            # infrared search-and-track blister
            mb.push(bus_frame(k, 0.30))
            mb.cyl(0.42, 0.16, loc=(0, 0, 0.08), axis=Z, mat='paint_grey', segs=28)
            mb.sphere(0.3, loc=(0, 0, 0.36), mat='paint_dark', segs=28, rings=14)
            mb.sphere(0.2, loc=(0.13, 0, 0.45), mat='glass_coated', segs=24, rings=12)
            mb.box((0.1, 0.72, 0.3), loc=(-0.05, 0, 0.3), mat='paint_grey')
            mb.pop()
            # star tracker cluster (three baffled heads)
            mb.push(bus_frame(k, 0.60))
            mb.box((0.5, 0.6, 0.12), loc=(0, 0, 0.06), mat='mli_fine')
            for j, (tx, ty) in enumerate(((35, 0), (-20, 32), (-20, -32))):
                d = RY(radians(tx)) @ RX(radians(ty))
                mb.push(T((0.1 * (1 - j % 2), 0.17 * (j - 1), 0.12)) @ d)
                mb.cyl(0.075, 0.3, loc=(0, 0, 0.15), axis=Z, mat='black_matte', segs=14, r2=0.105)
                mb.cyl(0.07, 0.01, loc=(0, 0, 0.05), axis=Z, mat='glass_dark', segs=14)
                mb.pop()
            mb.pop()
            # blade + whip antennas
            mb.push(bus_frame(k, 0.86))
            mb.prism([(-0.16, 0.0), (0.16, 0.0), (0.05, 0.34), (-0.1, 0.34)], 0.03, matrix=RX(pi / 2), mat='paint_white')
            mb.cyl(0.012, 0.9, loc=(-0.35, 0.25, 0.45), axis=Z, mat='steel', segs=6)
            mb.cyl(0.03, 0.08, loc=(-0.35, 0.25, 0.04), axis=Z, mat='paint_dark', segs=8)
            mb.pop()
    # laser-comm terminals, dorsal + ventral
    for k in (2, 6):
        mb.push(bus_frame(k, 0.47, lift=0.04) @ T((0, 0.75, 0)))
        mb.cyl(0.14, 0.2, loc=(0, 0, 0.1), axis=Z, mat='paint_grey', segs=16)
        mb.box((0.08, 0.36, 0.3), loc=(0, 0, 0.3), mat='paint_grey')
        mb.sphere(0.16, loc=(0, 0, 0.42), mat='paint_white', segs=20, rings=10)
        mb.cyl(0.09, 0.02, loc=(0.15, 0, 0.42), axis=X, mat='glass_coated', segs=16)
        mb.pop()
    return mb.build(parent=root)


# ------------------------------------------------------------------------------
def build_laser_turret(root, roll=0.0, nod=0.0, lid_open=1.0):
    xb = X_BUS[1]
    fx = MB("LaserTurret_Collar")
    fx.lathe([(xb, 1.7), (xb, 2.3), (xb + 0.35, 2.3), (xb + 0.58, 2.08), (xb + 0.58, 1.7)], mat='paint_grey', segs=72)
    fx.bolt_circle(2.18, 48, xb + 0.36, r=0.028, h=0.035)
    fx.curved_plates(xb + 0.02, xb + 0.33, 2.3, 16, 1, mat='paint_white', thick=0.025, gap=0.035, arc_sub=4)
    for a_deg in (0, 90, 180, 270):          # roll drive units on the fixed collar
        fx.push(radial_frame(radians(a_deg + 22.5), xb + 0.2, 2.33))
        fx.box((0.34, 0.6, 0.3), loc=(0, 0, 0.15), mat='paint_dark')
        fx.cyl(0.13, 0.5, loc=(0, 0.5, 0.17), axis=Y, mat='steel_satin', segs=14)
        fx.pop()
    fx.build(parent=root)

    roll_e = empty("LaserTurret_Roll", parent=root, matrix=T((xb + 0.6, 0, 0)) @ RX(roll), size=1.0)
    mb = MB("LaserTurret_Fork")
    mb.ring(0.0, 0.12, 1.75, 2.05, mat='steel', segs=72)
    mb.bolt_circle(1.9, 40, 0.125, r=0.025, h=0.03)
    mb.lathe([(0.12, 0.0), (0.12, 2.0), (0.5, 2.0), (0.5, 0.0)], mat='paint_white', segs=72)
    # cross beam
    P = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    mb.prism([(-2.82, -0.8), (-2.3, -1.15), (2.3, -1.15), (2.82, -0.8), (2.82, 0.8), (2.3, 1.15), (-2.3, 1.15), (-2.82, 0.8)],
             0.95, matrix=T((0.975, 0, 0)) @ P, mat='beta_cloth')
    mb.plates_on_quad((1.45, -2.15, -1.08), (0, 4.3, 0), (0, 0, 2.16), 4, 2, gap=0.035, thick=0.03,
                      mat='paint_white', bolts=0.07)
    for sy in (-1, 1):
        mb.box((0.5, 0.7, 0.4), loc=(0.98, sy * 1.2, 1.33), mat='mli_fine')
        mb.box((0.5, 0.7, 0.4), loc=(0.98, sy * 1.2, -1.33), mat='mli_fine')
    arm_prof = [(1.45, -1.12), (2.3, -1.12), (4.25, -0.66), (4.8, -0.3), (4.8, 0.3), (4.25, 0.66), (2.3, 1.12), (1.45, 1.12)]
    for sy in (-1, 1):
        mb.prism(arm_prof, 0.62, matrix=T((0, sy * 2.51, 0)) @ RX(pi / 2), mat='beta_cloth')
        # plate cladding on the outer face
        zs = -sy * 1.06
        mb.plates_on_quad((1.5, sy * 2.82, -zs), (0.8, 0, 0), (0, 0, 2 * zs), 1, 2, gap=0.035, thick=0.03,
                          mat='panel_alu', bolts=0.07)
        mb.plates_on_quad((2.34, sy * 2.82, -zs), (0.95, 0, 0), (0, 0, 2 * zs), 2, 2, gap=0.035, thick=0.03,
                          mat='panel_alu', bolts=0.07, taper=(1.0, 0.80))
        for sz in (-1, 1):      # edge caps along the arm
            mb.rod((1.45, sy * 2.82, sz * 1.12), (2.3, sy * 2.82, sz * 1.12), 0.05, mat='alu', segs=8)
            mb.rod((2.3, sy * 2.82, sz * 1.12), (4.25, sy * 2.82, sz * 0.66), 0.05, mat='alu', segs=8)
            mb.rod((1.45, sy * 2.2, sz * 1.12), (2.3, sy * 2.2, sz * 1.12), 0.05, mat='alu', segs=8)
            mb.rod((2.3, sy * 2.2, sz * 1.12), (4.25, sy * 2.2, sz * 0.66), 0.05, mat='alu', segs=8)
        # trunnion bearing and drive
        mb.cyl(0.74, 0.34, loc=(4.0, sy * 2.96, 0), axis=Y, mat='paint_grey', segs=40)
        mb.cyl(0.52, 0.16, loc=(4.0, sy * 3.2, 0), axis=Y, mat='steel_satin', segs=32)
        for j in range(16):
            a = 2 * pi * j / 16
            mb.cyl(0.028, 0.03, loc=(4.0 + 0.64 * cos(a), sy * 3.14, 0.64 * sin(a)), axis=Y, mat='steel', segs=6)
        mb.box((0.5, 0.32, 0.45), loc=(3.15, sy * 2.96, -0.62), mat='mli_fine')
        mb.cyl(0.17, 0.5, loc=(3.15, sy * 2.96, -0.95), axis=X, mat='steel_satin', segs=14)
    # coude beam path up the +Y arm
    mb.box((0.62, 0.5, 0.62), loc=(1.0, 3.05, 0), mat='paint_grey')
    mb.tube([(1.3, 3.05, 0), (3.4, 3.05, 0)], 0.24, mat='paint_white', segs=20)
    for xf in (1.45, 3.3):
        mb.ring(xf - 0.04, xf + 0.04, 0.0, 0.3, mat='steel', segs=20, matrix=T((0, 3.05, 0)))
    mb.tube([(0.3, 2.2, 0.9), (0.7, 3.05, 0.5), (0.9, 3.05, 0.2)], 0.14, mat='paint_white', segs=12, fillet=0.2)
    # cable harness up the -Y arm
    for dz in (-0.12, 0.0, 0.12):
        mb.tube([(0.5, -2.2, 0.6 + dz), (1.2, -2.86, 0.5 + dz), (3.2, -2.86, 0.25 + dz * 0.5)], 0.04, mat='rubber',
                segs=6, fillet=0.25)
    mb.box((0.5, 0.2, 0.5), loc=(1.25, -2.9, 0.5), mat='paint_grey')
    mb.build(parent=roll_e)

    nod_e = empty("LaserTurret_Nod", parent=roll_e, matrix=T((4.0, 0, 0)) @ RY(-nod), size=1.0)
    R = 2.07
    th0 = radians(49.5)
    ball = MB("LaserTurret_Ball")
    prof = [(R * cos(th0 + (pi - th0) * i / 28), R * sin(th0 + (pi - th0) * i / 28)) for i in range(29)]
    ball.lathe(prof, mat='paint_dark', segs=72, flip=True)
    bands = [(th0 + 0.01, radians(76)), (radians(76), radians(104)), (radians(104), radians(138)), (radians(138), radians(168))]
    ball.sphere_patches(R + 0.005, 12, bands, gap=0.035, thick=0.04, mat='paint_white', sub=5)
    ball.cyl(0.52, 0.1, loc=(-R - 0.01, 0, 0), axis=X, mat='alu', segs=32)
    for sy in (-1, 1):
        ball.cyl(0.6, 0.2, loc=(0, sy * 2.1, 0), axis=Y, mat='steel_satin', segs=36)
    xr = R * cos(th0)
    ball.ring(xr - 0.06, xr + 0.12, 1.5, 1.64, mat='paint_dark', segs=72, chamfer=0.02)
    ball.ring(xr + 0.12, xr + 0.128, 1.53, 1.62, mat='hazard', segs=72)
    ball.lathe([(xr + 0.12, 1.5), (-1.35, 1.5)], mat='black_matte', segs=72, flip=True)
    for xv in (0.9, 0.45, 0.0, -0.45, -0.9):
        ball.ring(xv, xv + 0.02, 1.4, 1.5, mat='black_matte', segs=72)
    # primary mirror (f = 3.2 m paraboloid) and its cell
    foc = 3.2
    ball.lathe([(-1.3 + r * r / (4 * foc), r) for r in [0.24 + (1.44 - 0.24) * i / 14 for i in range(15)]],
               mat='mirror_gold', segs=96)
    ball.ring(-1.52, -1.31, 0.2, 1.5, mat='paint_dark', segs=72)
    ball.cylx(-1.4, -1.2, 0.24, mat='black_matte', segs=24)
    # secondary and spider
    ball.cylx(0.72, 1.2, 0.33, mat='black_matte', segs=28)
    ball.lathe([(0.66, 0.0), (0.675, 0.16), (0.72, 0.31)], mat='mirror', segs=32)
    for j in range(3):
        ball.push(radial_frame(radians(90 + 120 * j), 0.98, 0.33))
        ball.box((0.16, 0.018, 1.17), loc=(0, 0, 0.585), mat='black_matte')
        ball.pop()
    # piggyback tracker telescope and illuminator
    for (ph_deg, rr, ln) in ((90, 0.2, 1.2), (270, 0.14, 0.9)):
        ball.push(radial_frame(radians(ph_deg), 0.85, 1.97))
        ball.cylx(-ln / 2, ln / 2, rr, mat='paint_white', segs=24)
        ball.cylx(ln / 2 - 0.02, ln / 2 + 0.06, rr + 0.02, mat='paint_dark', segs=24)
        ball.cyl(rr - 0.02, 0.02, loc=(ln / 2 + 0.03, 0, 0), axis=X, mat='glass_coated', segs=24)
        ball.box((0.5, 0.3, 0.3), loc=(-0.1, 0, -rr - 0.08), mat='paint_grey')
        ball.pop()
    ball.build(parent=nod_e)

    # eyelid shutters (armoured covers for the optics)
    Rl = R + 0.075
    thl = radians(54)
    for sgn, nm in ((1, "Upper"), (-1, "Lower")):
        lid = MB("LaserTurret_Eyelid" + nm)
        for (ra, flip) in ((Rl, True), (Rl + 0.035, True)):
            lprof = [(ra * cos(thl * i / 10), ra * sin(thl * i / 10)) for i in range(11)]
            lid.lathe(lprof, mat='paint_grey', segs=24, arc=(0.0, pi) if sgn > 0 else (pi, 2 * pi), flip=flip)
        lid.build(parent=nod_e, matrix=RY(-sgn * radians(80) * lid_open))
    return roll_e


# ------------------------------------------------------------------------------
def make_pd_gun_meshes():
    base = MB("PDGun_Base")
    base.cyl(0.78, 0.4, loc=(0, 0, 0.2), axis=Z, mat='paint_grey', segs=36)
    base.cyl(0.9, 0.07, loc=(0, 0, 0.035), axis=Z, mat='alu', segs=36)
    base.bolt_circle(0.84, 24, 0.075, r=0.02, h=0.02, axis=Z)
    base.box((0.5, 0.3, 0.3), loc=(-0.9, 0, 0.15), mat='paint_dark')
    base_me = _mesh_of(base)

    az = MB("PDGun_Mount")
    az.cyl(0.74, 0.12, loc=(0, 0, 0.46), axis=Z, mat='steel_satin', segs=36)
    cheek = [(-0.85, 0.0), (0.7, 0.0), (0.95, 0.35), (0.6, 1.0), (-0.2, 1.25), (-0.85, 1.0)]
    for sy in (-1, 1):
        az.prism(cheek, 0.12, matrix=T((0, sy * 0.52, 0.52)) @ RX(pi / 2), mat='paint_grey')
        az.cyl(0.24, 0.1, loc=(0, sy * 0.62, 1.18), axis=Y, mat='steel_satin', segs=20)
    az.box((0.55, 0.92, 0.8), loc=(-0.6, 0, 0.95), mat='paint_grey')
    az.box((0.5, 0.8, 0.04), loc=(-0.6, 0, 1.37), mat='rad_white')
    # ammunition drum + feed chute (port side)
    az.cyl(0.42, 0.62, loc=(-0.2, -0.96, 0.98), axis=Y, mat='paint_dark', segs=28)
    az.cyl(0.44, 0.05, loc=(-0.2, -0.68, 0.98), axis=Y, mat='steel_satin', segs=28)
    az.cyl(0.44, 0.05, loc=(-0.2, -1.25, 0.98), axis=Y, mat='steel_satin', segs=28)
    az.tube([(-0.2, -0.96, 1.4), (-0.2, -0.96, 1.62), (-0.1, -0.5, 1.62), (-0.1, -0.2, 1.4)], 0.09, mat='steel_satin',
            segs=8, fillet=0.12)
    # tracking radar (starboard) and electro-optical head
    az.box((0.1, 0.1, 0.7), loc=(-0.25, 0.66, 1.75), mat='paint_grey')
    az.box((0.09, 0.62, 0.62), loc=(-0.14, 0.66, 2.15), mat='paint_grey', rot=RY(radians(-8)))
    az.box((0.02, 0.56, 0.56), loc=(-0.085, 0.66, 2.143), mat='radar_face', rot=RY(radians(-8)))
    az.cyl(0.08, 0.26, loc=(0.35, 0.66, 1.5), axis=Z, mat='paint_grey', segs=12)
    az.sphere(0.17, loc=(0.35, 0.66, 1.75), mat='paint_dark', segs=20, rings=10)
    az.cyl(0.09, 0.02, loc=(0.51, 0.66, 1.75), axis=X, mat='glass_coated', segs=16)
    az_me = _mesh_of(az)

    el = MB("PDGun_Cradle")
    el.cyl(0.13, 1.1, loc=(0, 0, 0), axis=Y, mat='steel', segs=16)
    el.box((1.25, 0.6, 0.56), loc=(-0.05, 0, 0), mat='paint_dark')
    el.box((0.5, 0.66, 0.3), loc=(-0.5, 0, 0.22), mat='paint_grey')
    el.cyl(0.14, 0.4, loc=(-0.85, 0, 0), axis=X, mat='steel_satin', segs=14)
    el.cylx(0.55, 1.95, 0.16, mat='gunmetal', segs=24)                # thermal shroud
    for j in range(9):
        el.ring(0.66 + j * 0.15, 0.71 + j * 0.15, 0.158, 0.175, mat='gunmetal', segs=24)
    for j in range(5):
        a = 2 * pi * j / 5
        el.cyl(0.03, 2.35, loc=(1.72, 0.085 * cos(a), 0.085 * sin(a)), axis=X, mat='gunmetal', segs=10)
    el.cylx(2.3, 2.36, 0.135, mat='steel_satin', segs=20)
    el.cylx(2.82, 2.9, 0.135, mat='steel_satin', segs=20)
    for sy in (-1, 1):
        el.cyl(0.05, 0.9, loc=(0.75, sy * 0.24, -0.16), axis=X, mat='steel', segs=10)
    el_me = _mesh_of(el)
    return base_me, az_me, el_me


def place_pd_gun(root, name, frame, meshes, az=0.0, el=0.0):
    base_me, az_me, el_me = meshes
    b = _obj(base_me, name + "_Base", root, frame)
    a = empty(name + "_Az", parent=b, matrix=RZ(az), size=0.4)
    _obj(az_me, name + "_Mount", a, Matrix.Identity(4))
    e = empty(name + "_El", parent=a, matrix=T((0, 0, 1.7)) @ RY(-el), size=0.3)
    _obj(el_me, name + "_Gun", e, Matrix.Identity(4))
    return b


def make_pd_laser_meshes():
    base = MB("PDLaser_Base")
    base.cyl(0.42, 0.3, loc=(0, 0, 0.15), axis=Z, mat='paint_grey', segs=28)
    base.cyl(0.5, 0.05, loc=(0, 0, 0.025), axis=Z, mat='alu', segs=28)
    base.bolt_circle(0.46, 16, 0.055, r=0.015, h=0.02, axis=Z)
    base.tube([(-0.42, 0, 0.12), (-0.8, 0, 0.12), (-0.8, 0, 0.0)], 0.06, mat='rubber', segs=8, fillet=0.1)
    base_me = _mesh_of(base)

    yk = MB("PDLaser_Yoke")
    yk.cyl(0.4, 0.1, loc=(0, 0, 0.35), axis=Z, mat='steel_satin', segs=28)
    arm = [(-0.26, 0.0), (0.26, 0.0), (0.2, 0.85), (0.0, 1.0), (-0.2, 0.85)]
    for sy in (-1, 1):
        yk.prism(arm, 0.1, matrix=T((0, sy * 0.52, 0.4)) @ RX(pi / 2), mat='paint_grey')
        yk.cyl(0.16, 0.08, loc=(0, sy * 0.6, 1.15), axis=Y, mat='steel_satin', segs=16)
    yk.box((0.5, 1.14, 0.1), loc=(0, 0, 0.44), mat='paint_grey')
    yk_me = _mesh_of(yk)

    bl = MB("PDLaser_Head")
    R = 0.44
    th0 = radians(43)
    prof = [(R * cos(th0 + (pi - th0) * i / 16), R * sin(th0 + (pi - th0) * i / 16)) for i in range(17)]
    bl.lathe(prof, mat='paint_white', segs=40, flip=True)
    xr = R * cos(th0)
    bl.ring(xr - 0.03, xr + 0.03, 0.27, 0.315, mat='paint_dark', segs=40)
    bl.lathe([(xr - 0.02, 0.0), (xr - 0.02, 0.28), (xr, 0.28), (xr, 0.0)], mat='glass_coated', segs=40)
    bl.cyl(0.07, 0.3, loc=(0.2, 0.0, 0.4), axis=X, mat='paint_dark', segs=14)
    bl.cyl(0.055, 0.02, loc=(0.36, 0, 0.4), axis=X, mat='glass_dark', segs=14)
    for sy in (-1, 1):
        bl.cyl(0.14, 0.12, loc=(0, sy * 0.44, 0), axis=Y, mat='steel_satin', segs=16)
    bl_me = _mesh_of(bl)
    return base_me, yk_me, bl_me


def place_pd_laser(root, name, frame, meshes, az=0.0, el=0.0):
    base_me, yk_me, bl_me = meshes
    b = _obj(base_me, name + "_Base", root, frame)
    a = empty(name + "_Az", parent=b, matrix=RZ(az), size=0.3)
    _obj(yk_me, name + "_Yoke", a, Matrix.Identity(4))
    e = empty(name + "_El", parent=a, matrix=T((0, 0, 1.55)) @ RY(-el), size=0.2)
    _obj(bl_me, name + "_Head", e, Matrix.Identity(4))
    return b


def make_rcs_pod():
    mb = MB("ThrusterPod")
    mb.box((0.5, 0.34, 0.8), loc=(0, 0, 0.4), mat='paint_grey')
    mb.box((1.05, 0.86, 0.5), loc=(0, 0, 1.0), mat='mli_fine')
    mb.box((1.09, 0.9, 0.04), loc=(0, 0, 1.27), mat='paint_white')
    bell = [(0.0, 0.05), (0.1, 0.06), (0.15, 0.036), (0.21, 0.07), (0.31, 0.115), (0.42, 0.15)]
    for d, off in ((X, (0.52, 0, 1.0)), (-X, (-0.52, 0, 1.0)), (Y, (0, 0.43, 1.0)), (-Y, (0, -0.43, 1.0)),
                   (Z, (0.25, 0, 1.28)), (Z, (-0.25, 0, 1.28))):
        m = T(off) @ align_x(d)
        mb.lathe(bell, mat='niobium', segs=20, matrix=m)
        mb.lathe([(0.0, 0.0), (0.0, 0.05)], mat='niobium', segs=20, matrix=m)
        mb.ring(0.08, 0.1, 0.06, 0.085, mat='steel', segs=16, matrix=m)
    mb.tube([(0.2, 0.19, 0.0), (0.2, 0.19, 0.75)], 0.025, mat='steel', segs=6)
    mb.tube([(0.1, 0.19, 0.0), (0.1, 0.19, 0.75)], 0.025, mat='steel', segs=6)
    return _mesh_of(mb)


def build_dish(root, name, frame, az=0.0, el=radians(40)):
    mb = MB(name + "_Boom")
    mb.cyl(0.2, 0.2, loc=(0, 0, 0.1), axis=Z, mat='paint_grey', segs=18)
    mb.rod((0, 0, 0.2), (0, 0, 2.3), 0.075, mat='carbon', segs=12)
    mb.rod((0.7, 0, 0.0), (0, 0, 1.5), 0.035, mat='carbon', segs=8)
    mb.rod((-0.7, 0, 0.0), (0, 0, 1.5), 0.035, mat='carbon', segs=8)
    mb.cyl(0.17, 0.3, loc=(0, 0, 2.4), axis=Z, mat='paint_dark', segs=16)
    b = mb.build(parent=root, matrix=frame)
    a = empty(name + "_Az", parent=b, matrix=T((0, 0, 2.55)) @ RZ(az), size=0.3)
    e = empty(name + "_El", parent=a, matrix=T((0, 0, 0.25)) @ RY(-el), size=0.3)
    d = MB(name + "_Reflector")
    foc = 0.78
    to_x = Matrix.Identity(4)
    rs = [0.1 + (1.1 - 0.1) * i / 12 for i in range(13)]
    d.lathe([(0.35 + r * r / (4 * foc), r) for r in rs], mat='paint_white', segs=64)
    d.lathe([(0.33 + r * r / (4 * foc), r) for r in rs], mat='carbon', segs=64, flip=True)
    d.torus(1.1, 0.02, loc=(0.34 + 1.1 * 1.1 / (4 * foc), 0, 0), axis=X, mat='alu', seg_major=64, seg_minor=6)
    d.cylx(0.0, 0.36, 0.14, mat='paint_dark', segs=16)
    d.cyl(0.12, 0.34, loc=(0, 0, 0), axis=Y, mat='steel_satin', segs=14)
    for j in range(8):
        a_ = 2 * pi * j / 8
        d.rod((0.2, 0.12 * cos(a_), 0.12 * sin(a_)), (0.3 + 0.95 ** 2 / (4 * foc), 0.95 * cos(a_), 0.95 * sin(a_)), 0.02,
              mat='carbon', segs=6)
    d.cyl(0.05, 0.25, loc=(0.47, 0, 0), axis=X, mat='alu', segs=12, r2=0.09)
    d.cyl(0.13, 0.03, loc=(0.35 + foc, 0, 0), axis=X, mat='paint_white', segs=20)
    for j in range(3):
        a_ = 2 * pi * j / 3 + 0.5
        d.rod((0.35 + 1.0 / (4 * foc), 1.0 * cos(a_), 1.0 * sin(a_)), (0.35 + foc, 0.12 * cos(a_), 0.12 * sin(a_)), 0.014,
              mat='alu', segs=6)
    d.build(parent=e)
    return b


# ------------------------------------------------------------------------------
def _upright(f, ph):
    """Turn a radial frame round when its glyph-up direction would point toward ventral."""
    return f @ RZ(pi) if -cos(ph) < 0 else f


def build_decals(root, turret_roll_empty=None):
    # hull number on the diagonal faces of the forward bus
    for k in (1, 3, 5, 7):
        ph = radians(45 * k)
        text_decal("ACS-04", 0.44, root, _upright(bus_frame(k, 0.685, lift=0.05), ph), mat='stencil_black')
    rt = TANK_R + 0.1 + 0.035 + 0.004
    for ph_deg in (25, 155, 205, 335):
        ph = radians(ph_deg)
        text_decal("ACS-04", 1.5, root, _upright(radial_frame(ph, 90.5, rt), ph), mat='stencil_black', bend=rt)
    for ph_deg in (45, 135, 225, 315):
        ph = radians(ph_deg)
        text_decal("LH2   764 m3   20 K", 0.36, root, _upright(radial_frame(ph, 75.0, rt), ph), mat='stencil_black', bend=rt)
        text_decal("NO HANDLING - WHIPPLE PANEL", 0.2, root, _upright(radial_frame(ph, 88.0, rt), ph), mat='stencil_red', bend=rt)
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
    if turret_roll_empty is not None:
        text_decal("DANGER  CLASS 4 LASER", 0.17, turret_roll_empty, T((2.3, -2.856, -0.2)) @ RX(pi / 2), mat='stencil_red')
        text_decal("DANGER  CLASS 4 LASER", 0.17, turret_roll_empty, T((2.3, 2.856, -0.2)) @ RZ(pi) @ RX(pi / 2), mat='stencil_red')


def build_all(root, mounts, deploy=1.0, turret_roll=0.0, turret_nod=0.0):
    tank_obj = build_tanks(root)
    wpn_obj, m2 = build_weapons_module(root)
    mounts.update(m2)
    build_service_radiators(root, deploy)
    bus_obj = build_forward_bus(root)
    roll_e = build_laser_turret(root, roll=turret_roll, nod=turret_nod)

    gun = make_pd_gun_meshes()
    aims = {"PD_fwd_dorsal": (radians(-35), radians(28)), "PD_fwd_ventral": (radians(20), radians(15)),
            "PD_aft_dorsal": (radians(150), radians(35)), "PD_aft_ventral": (radians(-160), radians(10))}
    for name, frame in mounts.items():
        az, el = aims.get(name, (0.0, 0.0))
        place_pd_gun(root, name, frame, gun, az=az, el=el)

    las = make_pd_laser_meshes()
    for i, ph_deg in enumerate((45, 135, 225, 315)):
        frame = radial_frame(radians(ph_deg), 82.9, TANK_R + 0.06)
        place_pd_laser(root, f"PDLaser_{i + 1}", frame, las, az=radians(40 + 70 * i), el=radians(25 + 10 * i))

    pod = make_rcs_pod()
    for i in range(4):
        ph = radians(45 + 90 * i)
        _obj(pod, f"ThrusterPod_Fwd{i + 1}", root, radial_frame(ph, 96.9, 3.95))
        _obj(pod, f"ThrusterPod_Aft{i + 1}", root, radial_frame(ph, 31.0, aft.SPINE_HALF * sqrt(2) + 0.05))

    build_dish(root, "CommDish_Dorsal", radial_frame(radians(67.5), 81.5, TANK_R + 0.06), az=radians(30), el=radians(35))
    build_dish(root, "CommDish_Ventral", radial_frame(radians(247.5), 81.5, TANK_R + 0.06), az=radians(-50), el=radians(55))
    build_decals(root, roll_e)
