"""Detail pass, forward half: tanks, weapons module, forward bus, main laser turret, and the rebuilt
instanced parts (point-defence mounts, thruster pods, dishes)."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from .geo import MB, T, RX, RY, RZ, polar, radial_frame, empty, fillet_path, X, Y, Z
from .aft import X_SPINE_FWD, SPINE_HALF, capsule, _mesh_of, _obj
from .fwd import (TANK_R, DOME_H, X_YRING, X_T1, X_INTER, X_T2, X_SKIRT, X_WPN, X_BUS, OCT, C8, BUS_R1,
                  oct_frame, bus_frame, dome, align_x, _upright)
from .detail_aft import _collars

OPEN_CELLS = {1: [(2, 1), (5, 0)], 3: [(6, 1)], 5: [(1, 0), (4, 1)], 7: [(3, 0)]}
FACE_AFT = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # local XY plane -> faces -X
FACE_FWD = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))     # local XY plane -> faces +X
SIDE_NEG = RX(pi / 2)                    # local XY plane -> faces -Y, glyph up = +Z
SIDE_POS = RZ(pi) @ RX(pi / 2)           # local XY plane -> faces +Y, glyph up = +Z


def _bolts_z(mb, R, n, z, r=0.014, h=0.016, mat='steel', phase=0.0):
    for k in range(n):
        a = phase + 2 * pi * k / n
        mb.cyl(r, h, loc=(R * cos(a), R * sin(a), z + h / 2), axis=Z, mat=mat, segs=6)


def _bolts_y(mb, R, n, c, y, r=0.014, h=0.02, mat='steel'):
    for k in range(n):
        a = 2 * pi * k / n
        mb.cyl(r, h, loc=(c[0] + R * cos(a), y, c[1] + R * sin(a)), axis=Y, mat=mat, segs=6)


# ------------------------------------------------------------------------------
def weapons(root):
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


# ------------------------------------------------------------------------------
def bus(root):
    mb = MB("ForwardBus_Detail")
    for k in range(8):
        ph = radians(45 * k)
        if k % 2 == 1:
            # radar faces are built from replaceable transmit/receive tiles
            mb.push(bus_frame(k, 0.40))
            for i in range(-2, 3):
                for j in range(-2, 3):
                    if abs(i) == 2 and abs(j) == 2:
                        continue
                    mb.box((0.275, 0.275, 0.014), loc=(i * 0.3, j * 0.3, 0.157), mat='radar_face')
            for sy in (-1, 1):                                                  # array coolant
                mb.tube([(-1.5, sy * 0.3, 0.06), (-3.05, sy * 0.3, 0.06)], 0.03, mat='steel', segs=6)
                for xq in (-1.9, -2.6):
                    mb.box((0.06, 0.12, 0.05), loc=(xq, sy * 0.3, 0.03), mat='alu')
            mb.pop()
            f = bus_frame(k, 0.215, lift=0.05) @ T((0, -0.8, 0))
            mb.text("DANGER   HIGH POWER RF", 0.065, matrix=_upright(f, ph), mat='stencil_red')
        elif k in (0, 4):
            mb.hatch(1.5, 1.05, matrix=bus_frame(k, 0.455, lift=0.05), mat='paint_white', pitch=0.18)
            f = bus_frame(k, 0.455, lift=0.075)
            mb.text(f"LASER BANK {'A' if k == 0 else 'B'}   1.5 MW", 0.08, matrix=_upright(f, ph), mat='stencil_black')
            mb.push(bus_frame(k, 0.72))
            for sy in (-1, 1):                                                  # dry-nitrogen purge vents
                mb.box((0.3, 0.22, 0.04), loc=(0, sy * 0.62, 0.02), mat='paint_dark')
                for q in range(4):
                    mb.box((0.26, 0.01, 0.02), loc=(0, sy * 0.62 - 0.075 + q * 0.05, 0.05), mat='alu')
            mb.pop()
            mb.grapple(bus_frame(k, 0.745))
        else:
            f = bus_frame(k, 0.45, lift=0.05) @ T((0, -0.47, 0))
            mb.hatch(0.9, 0.9, matrix=f, mat='paint_grey', t=0.05, pitch=0.12, hinge=False)
            nm = 'A' if k == 2 else 'B'
            mb.text(f"AUTONOMY CORE {nm}", 0.07, matrix=_upright(f @ T((0, 0, 0.053)), ph) @ T((0, 0.1, 0)), mat='stencil_white')
            mb.text("ARMOURED VAULT", 0.055, matrix=_upright(f @ T((0, 0, 0.053)), ph) @ T((0, -0.1, 0)), mat='stencil_white')
            mb.push(bus_frame(k, 0.0))
            for sy in (-1, 1):                                                  # thermal-store coolant arrives here
                mb.tube([(-0.1, sy * 1.15, 0.1), (0.7, sy * 1.15, 0.1)], 0.05, mat='mli_silver_fine', segs=10)
                mb.box((0.3, 0.3, 0.2), loc=(0.85, sy * 1.15, 0.1), mat='paint_grey')
                mb.flange((0.69, sy * 1.15, 0.1), X, 0.05, n=6, t=0.03, lip=0.04)
            mb.pop()
            mb.push(bus_frame(k, 0.74))
            mb.cyl(0.09, 0.03, loc=(0, 0.55, 0.015), axis=Z, mat='alu', segs=14)
            mb.cyl(0.06, 0.4, loc=(0, 0.55, 0.22), axis=Z, mat='paint_white', segs=14)          # helix antenna radome
            mb.sphere(0.11, loc=(0, -0.55, 0.02), mat='paint_white', segs=16, rings=8, scale=(1, 1, 0.55))
            mb.pop()
    # warning receivers on every corner near the nose
    for kc in range(8):
        pc = radians(45 * kc + 22.5)
        mb.push(radial_frame(pc, X_BUS[0] + 8 * 0.93, (OCT - (OCT - BUS_R1) * 0.93) / C8 + 0.02))
        mb.box((0.16, 0.16, 0.08), loc=(0, 0, 0.03), mat='paint_grey')
        mb.sphere(0.06, loc=(0, 0, 0.09), mat='glass_dark', segs=12, rings=8)
        mb.pop()
    return mb.build(parent=root)


# ------------------------------------------------------------------------------
def turret(root):
    xb = X_BUS[1]
    roll_e = bpy.data.objects["LaserTurret_Roll"]
    nod_e = bpy.data.objects["LaserTurret_Nod"]

    fx = MB("LaserTurret_CollarDetail")
    # slip-ring / fibre rotary joint service housing on the fixed collar, plus axis locks for thrust
    fx.lathe([(xb + 0.04, 2.33), (xb + 0.04, 2.5), (xb + 0.3, 2.5), (xb + 0.3, 2.33)], mat='paint_grey', segs=18,
             arc=(radians(228), radians(282)), close=True)
    for a_deg in (228, 282):
        fx.push(radial_frame(radians(a_deg), xb + 0.17, 2.415))
        fx.box((0.26, 0.03, 0.17), mat='paint_grey')
        fx.pop()
    for a_deg in (240, 255, 270):
        fx.push(radial_frame(radians(a_deg), xb + 0.17, 2.5))
        fx.cyl(0.03, 0.08, loc=(0, 0, 0.03), axis=Z, mat='connector', segs=8)
        fx.pop()
    for a_deg in (60, 150, 330):
        fx.push(radial_frame(radians(a_deg), xb + 0.48, 2.12))
        fx.cyl(0.09, 0.3, loc=(0, 0, 0.12), axis=Z, mat='steel_satin', segs=12)
        fx.cyl(0.05, 0.08, loc=(0, 0, 0.3), axis=Z, mat='anod_red', segs=8)
        fx.pop()
    fx.build(parent=root)

    mb = MB("LaserTurret_ForkDetail")
    # elevation drive on the -Y arm: sector gear under a cover, pinion motor, brake, encoder
    mb.cyl(0.98, 0.07, loc=(4.0, -2.875, 0), axis=Y, mat='paint_grey', segs=48)
    _bolts_y(mb, 0.9, 24, (4.0, 0.0), -2.92)
    mb.cyl(0.15, 0.5, loc=(3.12, -3.16, 0.6), axis=Y, mat='paint_dark', segs=16)
    mb.box((0.36, 0.16, 0.36), loc=(3.12, -2.96, 0.6), mat='steel_satin')
    mb.cyl(0.03, 0.08, loc=(3.12, -3.44, 0.6), axis=Y, mat='connector', segs=8)
    mb.box((0.3, 0.14, 0.2), loc=(4.0, -2.96, -0.92), mat='steel_satin')
    mb.cyl(0.2, 0.1, loc=(4.0, 3.32, 0), axis=Y, mat='paint_dark', segs=20)
    mb.tube([(4.0, 3.3, -0.2), (3.6, 3.3, -0.5), (3.3, 2.9, -0.7)], 0.02, mat='rubber', segs=6, fillet=0.1)
    # stiffening ribs along the arms
    for sy in (-1, 1):
        for xr_ in (1.75, 2.25, 2.8, 3.35, 3.9):
            zt = 1.12 if xr_ <= 2.3 else 1.12 - (xr_ - 2.3) / 1.95 * 0.46
            for sz in (-1, 1):
                rot = RY(sz * radians(13.3)) if xr_ > 2.3 else None
                mb.box((0.05, 0.66, 0.07), loc=(xr_, sy * 2.51, sz * (zt + 0.02)), mat='alu', rot=rot)
    # coude beam path: purge line, fold-mirror adjusters, marking
    mb.tube([(1.3, 3.05, 0.27), (3.4, 3.05, 0.27)], 0.018, mat='steel', segs=6)
    for (ay, az_) in ((0.18, 0.2), (-0.18, 0.2), (0.0, -0.2)):
        mb.cyl(0.035, 0.08, loc=(0.66, 3.05 + ay, az_), axis=X, mat='anod_gold', segs=8)
    mb.text("HEL BEAM PATH", 0.09, matrix=T((2.35, 3.293, 0)) @ SIDE_POS, mat='stencil_red', bend=0.243)
    # gimbal electronics harness and handling lugs on the cross beam
    for sy in (-1, 1):
        for sz in (-1, 1):
            mb.tube([(0.98, sy * 1.55, sz * 1.33), (0.98, sy * 2.0, sz * 1.3), (1.6, sy * 2.3, sz * 1.2)], 0.03,
                    mat='rubber', segs=6, fillet=0.1)
            mb.cyl(0.04, 0.08, loc=(0.98, sy * 1.57, sz * 1.33), axis=Y, mat='connector', segs=8)
        mb.box((0.2, 0.06, 0.18), loc=(0.98, sy * 2.6, 1.0), mat='steel')
    mb.build(parent=roll_e)

    R = 2.07
    th0 = radians(49.5)
    bd = MB("LaserTurret_BallDetail")
    for k in range(4):                           # beacon illuminators / wavefront sensors round the aperture
        bd.push(radial_frame(radians(45 + 90 * k), 1.18, 1.84))
        bd.cylx(-0.2, 0.2, 0.08, mat='paint_dark', segs=16)
        bd.cyl(0.065, 0.02, loc=(0.2, 0, 0), axis=X, mat='glass_coated', segs=16)
        bd.box((0.2, 0.18, 0.12), loc=(-0.1, 0, -0.1), mat='paint_grey')
        bd.pop()
    for j in range(3):                           # secondary-mirror focus actuators
        a = radians(30 + 120 * j)
        bd.cyl(0.05, 0.24, loc=(0.6, 0.27 * cos(a), 0.27 * sin(a)), axis=X, mat='steel_satin', segs=10)
    bd.tube([(0.9, 0, 0.35), (0.9, 0, 1.48)], 0.012, mat='rubber', segs=5)
    for j in range(12):                          # primary-mirror edge clamps
        bd.push(radial_frame(radians(30 * j + 15), -1.13, 1.45))
        bd.box((0.06, 0.12, 0.05), mat='steel')
        bd.pop()
    bd.bolt_circle(0.44, 16, -R - 0.065, r=0.014, h=0.02)
    for (ph_deg, rr, ln) in ((90, 0.2, 1.2), (270, 0.14, 0.9)):       # sunshades on the tracker telescopes
        bd.push(radial_frame(radians(ph_deg), 0.85, 1.97))
        bd.cyl(rr + 0.02, 0.24, loc=(ln / 2 + 0.17, 0, 0), axis=X, mat='paint_dark', segs=24, r2=rr + 0.07, caps=False)
        for j in range(3):
            a = radians(120 * j + 60)
            bd.cyl(0.02, 0.1, loc=(-0.3, (rr + 0.03) * cos(a), (rr + 0.03) * sin(a)), axis=X, mat='anod_gold', segs=6)
        bd.pop()
    bd.build(parent=nod_e)

    Rl = R + 0.075 + 0.035
    thl = radians(54)
    for sgn, nm in ((1, "Upper"), (-1, "Lower")):
        lid = bpy.data.objects.get("LaserTurret_Eyelid" + nm)
        if lid is None:
            continue
        ld = MB("LaserTurret_Eyelid" + nm + "Detail")
        p0 = 0.0 if sgn > 0 else pi
        strap = [(Rl * cos(t), Rl * sin(t)) for t in [thl + (radians(87) - thl) * i / 8 for i in range(9)]]
        ld.lathe(strap, mat='paint_grey', segs=3, arc=(p0, p0 + 0.15), flip=True)            # pivot straps
        ld.lathe(strap, mat='paint_grey', segs=3, arc=(p0 + pi - 0.15, p0 + pi), flip=True)
        for dph in (pi / 4, pi / 2, 3 * pi / 4):                                             # stiffening ribs
            ph = p0 + dph
            ld.tube([Vector((Rl * cos(t), Rl * sin(t) * cos(ph), Rl * sin(t) * sin(ph)))
                     for t in [radians(5) + (thl - radians(7)) * i / 8 for i in range(9)]], 0.03, mat='alu', segs=6)
        ld.tube([Vector((Rl * cos(thl), Rl * sin(thl) * cos(p0 + pi * i / 24), Rl * sin(thl) * sin(p0 + pi * i / 24)))
                 for i in range(25)], 0.022, mat='rubber', segs=6)                           # rim seal
        for t_deg in (-40, -15, 15, 40):                                                     # meeting-edge latches
            t = radians(t_deg)
            ld.box((0.12, 0.1, 0.08), loc=(Rl * cos(t), Rl * sin(t), sgn * 0.05), mat='steel')
        ld.build(parent=lid)


# ------------------------------------------------------------------------------
# rebuilt instanced parts
# ------------------------------------------------------------------------------
def make_pd_gun_meshes():
    base = MB("PDGun_Base")
    base.cyl(0.78, 0.4, loc=(0, 0, 0.2), axis=Z, mat='paint_grey', segs=40)
    base.cyl(0.9, 0.07, loc=(0, 0, 0.035), axis=Z, mat='alu', segs=40)
    _bolts_z(base, 0.84, 28, 0.07, r=0.02, h=0.02)
    base.cyl(0.82, 0.05, loc=(0, 0, 0.405), axis=Z, mat='steel_satin', segs=40)            # azimuth ring-gear cover
    for sy in (-0.25, 0.25):
        base.tube([(-0.78, sy, 0.12), (-1.15, sy, 0.12), (-1.15, sy, 0.0)], 0.05, mat='steel_satin', segs=8, fillet=0.1)
        base.cyl(0.07, 0.08, loc=(-0.8, sy, 0.12), axis=X, mat='connector', segs=10)
    base_me = _mesh_of(base)

    az = MB("PDGun_Mount")
    az.cyl(0.74, 0.12, loc=(0, 0, 0.46), axis=Z, mat='steel_satin', segs=40)
    _bolts_z(az, 0.66, 20, 0.52)
    cheek = [(-0.85, 0.0), (0.7, 0.0), (0.95, 0.35), (0.62, 1.05), (0.25, 1.42), (-0.25, 1.42), (-0.85, 1.0)]
    for sy in (-1, 1):
        az.prism(cheek, 0.12, matrix=T((0, sy * 0.52, 0.52)) @ RX(pi / 2), mat='paint_grey')
        az.box((1.0, 0.02, 0.5), loc=(-0.1, sy * 0.585, 0.85), mat='paint_dark')           # lightening pocket
        for (p_, q_) in zip(cheek, cheek[1:] + cheek[:1]):                                 # edge flange round the plate
            az.rod((p_[0], sy * 0.52, 0.52 + p_[1]), (q_[0], sy * 0.52, 0.52 + q_[1]), 0.045, mat='paint_grey', segs=8)
        for xr_ in (-0.62, 0.42):                                                          # outer stiffeners
            az.box((0.06, 0.05, 0.9), loc=(xr_, sy * 0.6, 1.02), mat='paint_grey')
        az.bolts_rect(0.9, 0.4, 5, 3, z=0.0, r=0.012, h=0.012,
                      matrix=T((-0.1, sy * 0.596, 0.85)) @ (SIDE_NEG if sy < 0 else SIDE_POS))
        az.cyl(0.22, 0.1, loc=(0, sy * 0.62, 1.7), axis=Y, mat='steel_satin', segs=24)     # trunnion bearing cap
        _bolts_y(az, 0.17, 10, (0.0, 1.7), sy * 0.675)
        az.text("30 MM  PD", 0.085, matrix=T((-0.12, sy * 0.597, 0.85)) @ (SIDE_NEG if sy < 0 else SIDE_POS),
                mat='stencil_white')
    az.box((0.16, 1.0, 0.5), loc=(0.62, 0, 0.8), mat='paint_grey')                         # front cross tie
    az.box((1.4, 1.0, 0.06), loc=(-0.08, 0, 0.55), mat='paint_grey')                       # deck between the cheeks
    # elevation drive (starboard)
    az.cyl(0.36, 0.03, loc=(0, 0.69, 1.7), axis=Y, mat='steel', segs=32)
    az.cyl(0.11, 0.42, loc=(-0.48, 0.74, 1.45), axis=X, mat='paint_dark', segs=14)
    az.box((0.3, 0.16, 0.34), loc=(-0.12, 0.74, 1.5), mat='steel_satin')
    # drive electronics with radiator plate and harness service loops
    az.equip((0.55, 0.92, 0.8), loc=(-0.6, 0, 0.95), mat='paint_grey', feet=False, conn=4)
    az.box((0.5, 0.8, 0.04), loc=(-0.6, 0, 1.385), mat='rad_white')
    for sy in (-0.15, 0.15):
        az.tube([(-0.93, sy, 0.95), (-1.08, sy, 0.75), (-0.98, sy, 0.56)], 0.028, mat='rubber', segs=6, fillet=0.08)
    # ammunition drum (port), linkless feed up and spent-case return down: nothing is thrown overboard
    az.cyl(0.42, 0.62, loc=(-0.2, -0.96, 0.98), axis=Y, mat='paint_dark', segs=32)
    for yy in (-0.68, -1.25):
        az.cyl(0.44, 0.05, loc=(-0.2, yy, 0.98), axis=Y, mat='steel_satin', segs=32)
    _bolts_y(az, 0.36, 12, (-0.2, 0.98), -1.285)
    az.box((0.5, 0.12, 0.2), loc=(-0.2, -0.63, 0.62), mat='alu')
    feed = fillet_path([(-0.2, -0.96, 1.4), (-0.2, -0.96, 1.66), (-0.12, -0.5, 1.72), (-0.12, -0.22, 1.72)], 0.14, 5)
    az.tube(feed, 0.085, mat='steel_satin', segs=8)
    for p, q in zip(feed, feed[1:]):
        az.cyl(0.097, 0.03, loc=(p + q) / 2, axis=q - p, mat='gunmetal', segs=10)
    az.tube([(-0.38, -0.22, 1.55), (-0.52, -0.6, 1.35), (-0.45, -0.96, 1.33)], 0.055, mat='steel_satin', segs=8, fillet=0.12)
    # tracking radar (starboard) and electro-optical head (port)
    az.box((0.1, 0.1, 0.24), loc=(-0.25, 0.6, 2.05), mat='paint_grey')
    az.box((0.09, 0.62, 0.62), loc=(-0.14, 0.6, 2.45), mat='paint_grey', rot=RY(radians(-8)))
    az.box((0.02, 0.56, 0.56), loc=(-0.085, 0.6, 2.443), mat='radar_face', rot=RY(radians(-8)))
    az.box((0.12, 0.4, 0.4), loc=(-0.26, 0.6, 2.46), mat='paint_dark', rot=RY(radians(-8)))
    az.tube([(-0.32, 0.6, 2.3), (-0.36, 0.6, 2.0), (-0.3, 0.6, 1.9)], 0.02, mat='copper', segs=6, fillet=0.05)
    az.cyl(0.08, 0.22, loc=(0.3, -0.6, 2.03), axis=Z, mat='paint_grey', segs=12)
    for sy in (-0.2, 0.2):
        az.box((0.12, 0.03, 0.3), loc=(0.3, -0.6 + sy, 2.25), mat='paint_grey')
    az.sphere(0.17, loc=(0.3, -0.6, 2.3), mat='paint_dark', segs=20, rings=10)
    az.cyl(0.07, 0.02, loc=(0.465, -0.6, 2.33), axis=X, mat='glass_coated', segs=16)
    az.cyl(0.035, 0.02, loc=(0.455, -0.53, 2.22), axis=X, mat='glass_dark', segs=12)
    az.cyl(0.03, 0.02, loc=(0.455, -0.67, 2.22), axis=X, mat='glass_dark', segs=12)
    az_me = _mesh_of(az)

    el = MB("PDGun_Cradle")
    el.cyl(0.12, 1.06, loc=(0, 0, 0), axis=Y, mat='steel', segs=16)
    el.box((1.05, 0.5, 0.5), loc=(-0.1, 0, 0), mat='paint_dark')
    el.box((0.9, 0.4, 0.05), loc=(-0.1, 0, 0.275), mat='paint_grey')
    el.bolts_rect(0.82, 0.34, 5, 3, z=0.3, r=0.01, h=0.01, matrix=T((-0.1, 0, 0)))
    for j in range(7):                                    # breech heat sink: there is no air to carry heat away
        el.box((0.6, 0.006, 0.05), loc=(-0.1, -0.12 + j * 0.04, 0.325), mat='alu')
    el.box((0.3, 0.12, 0.26), loc=(-0.15, -0.31, 0.05), mat='steel_satin')
    el.cyl(0.13, 0.36, loc=(-0.8, 0, 0), axis=X, mat='steel_satin', segs=14)
    el.cyl(0.14, 0.03, loc=(-0.63, 0, 0), axis=X, mat='steel', segs=14)
    el.cylx(0.42, 0.66, 0.2, mat='gunmetal', segs=24)
    el.bolt_circle(0.17, 10, 0.665, r=0.012, h=0.015)
    for j in range(5):
        a = 2 * pi * j / 5
        el.cyl(0.03, 2.4, loc=(1.75, 0.085 * cos(a), 0.085 * sin(a)), axis=X, mat='gunmetal', segs=10)
        el.cyl(0.04, 0.12, loc=(2.99, 0.085 * cos(a), 0.085 * sin(a)), axis=X, mat='steel_satin', segs=10)
    for xr_ in (0.75, 1.3, 1.9):                          # open thermal shroud: rings and slats
        el.ring(xr_ - 0.03, xr_ + 0.03, 0.15, 0.178, mat='gunmetal', segs=24)
    for j in range(10):
        el.push(RX(2 * pi * j / 10))
        el.box((1.2, 0.045, 0.012), loc=(1.32, 0, 0.166), mat='gunmetal')
        el.pop()
    el.cylx(2.3, 2.36, 0.13, mat='steel_satin', segs=20)
    el.cylx(2.84, 2.9, 0.13, mat='steel_satin', segs=20)
    for sy in (-1, 1):                                    # recoil buffers
        el.cyl(0.05, 0.8, loc=(0.75, sy * 0.24, -0.17), axis=X, mat='steel', segs=10)
        el.cyl(0.025, 0.5, loc=(1.38, sy * 0.24, -0.17), axis=X, mat='steel_satin', segs=8)
        el.box((0.06, 0.1, 0.12), loc=(1.62, sy * 0.2, -0.13), mat='steel')
    el.tube([(-0.3, 0.26, 0.2), (-0.1, 0.4, 0.1), (0.0, 0.5, 0.0)], 0.018, mat='braid', segs=6, fillet=0.06)
    el.cyl(0.045, 0.42, loc=(0.1, 0.19, 0.38), axis=X, mat='paint_dark', segs=12)             # boresight scope
    el.cyl(0.04, 0.012, loc=(0.315, 0.19, 0.38), axis=X, mat='glass_coated', segs=12)
    el_me = _mesh_of(el)
    return base_me, az_me, el_me


def make_pd_laser_meshes():
    base = MB("PDLaser_Base")
    base.cyl(0.42, 0.3, loc=(0, 0, 0.15), axis=Z, mat='paint_grey', segs=32)
    base.cyl(0.5, 0.05, loc=(0, 0, 0.025), axis=Z, mat='alu', segs=32)
    _bolts_z(base, 0.46, 16, 0.05, r=0.015, h=0.02)
    base.cyl(0.44, 0.04, loc=(0, 0, 0.31), axis=Z, mat='steel_satin', segs=32)
    base.tube([(-0.42, 0, 0.12), (-0.8, 0, 0.12), (-0.8, 0, 0.0)], 0.045, mat='steel_satin', segs=8, fillet=0.1)
    base.cyl(0.07, 0.1, loc=(-0.47, 0, 0.12), axis=X, mat='connector', segs=10)
    base_me = _mesh_of(base)

    yk = MB("PDLaser_Yoke")
    yk.cyl(0.4, 0.1, loc=(0, 0, 0.37), axis=Z, mat='steel_satin', segs=32)
    arm = [(-0.26, 0.0), (0.26, 0.0), (0.2, 1.0), (0.09, 1.32), (-0.09, 1.32), (-0.2, 1.0)]
    for sy in (-1, 1):
        yk.prism(arm, 0.1, matrix=T((0, sy * 0.52, 0.4)) @ RX(pi / 2), mat='paint_grey')
        yk.cyl(0.17, 0.07, loc=(0, sy * 0.6, 1.55), axis=Y, mat='steel_satin', segs=20)
        _bolts_y(yk, 0.13, 8, (0.0, 1.55), sy * 0.64, r=0.011, h=0.015)
        yk.box((0.3, 0.02, 0.6), loc=(0, sy * 0.575, 0.85), mat='paint_dark')
    yk.box((0.5, 1.14, 0.1), loc=(0, 0, 0.45), mat='paint_grey')
    yk.cyl(0.09, 0.28, loc=(-0.05, 0.69, 1.22), axis=X, mat='paint_dark', segs=12)             # elevation motor
    yk.box((0.2, 0.1, 0.2), loc=(0.12, 0.66, 1.27), mat='steel_satin')
    yk.equip((0.22, 0.5, 0.2), loc=(-0.22, 0, 0.6), mat='paint_grey', feet=False, conn=2)
    yk.tube([(-0.22, 0.3, 0.55), (-0.5, 0.3, 0.9), (-0.5, 0.2, 1.4), (-0.46, 0.0, 1.55)], 0.03, mat='rubber',
            segs=6, fillet=0.15)                                                               # fibre service loop
    yk_me = _mesh_of(yk)

    bl = MB("PDLaser_Head")
    R = 0.44
    th0 = radians(43)
    prof = [(R * cos(th0 + (pi - th0) * i / 16), R * sin(th0 + (pi - th0) * i / 16)) for i in range(17)]
    bl.lathe(prof, mat='paint_white', segs=40, flip=True)
    xr = R * cos(th0)
    bl.ring(xr - 0.03, xr + 0.03, 0.27, 0.315, mat='paint_dark', segs=40)
    bl.bolt_circle(0.293, 12, xr + 0.032, r=0.009, h=0.012)
    bl.lathe([(xr - 0.02, 0.0), (xr - 0.02, 0.28), (xr, 0.28), (xr, 0.0)], mat='glass_coated', segs=40)
    bl.lathe([(xr + 0.03, 0.325), (xr + 0.26, 0.36)], mat='paint_dark', segs=16, arc=(radians(20), radians(160)))   # sun visor
    bl.cyl(0.07, 0.3, loc=(0.2, 0.0, 0.43), axis=X, mat='paint_dark', segs=14)                 # tracker
    bl.cyl(0.055, 0.02, loc=(0.36, 0, 0.43), axis=X, mat='glass_dark', segs=14)
    bl.cyl(0.04, 0.2, loc=(0.27, 0.0, -0.4), axis=X, mat='paint_dark', segs=12)                # rangefinder
    bl.cyl(0.03, 0.02, loc=(0.375, 0, -0.4), axis=X, mat='glass_dark', segs=12)
    for sy in (-1, 1):
        bl.cyl(0.14, 0.12, loc=(0, sy * 0.44, 0), axis=Y, mat='steel_satin', segs=16)
    bl.cyl(0.26, 0.03, loc=(-0.435, 0, 0), axis=X, mat='rad_white', segs=24)                   # optics-bench radiator
    bl.cyl(0.09, 0.26, loc=(-0.56, 0, 0), axis=X, mat='paint_dark', segs=14)                   # fibre collimator
    bl.cyl(0.03, 0.08, loc=(-0.72, 0, 0), axis=X, mat='connector', segs=8)
    bl_me = _mesh_of(bl)
    return base_me, yk_me, bl_me


def make_rcs_pod():
    mb = MB("ThrusterPod")
    mb.box((0.5, 0.34, 0.8), loc=(0, 0, 0.4), mat='paint_grey')
    for sx in (-1, 1):
        mb.box((0.14, 0.46, 0.03), loc=(sx * 0.29, 0, 0.015), mat='alu')
        for sy in (-0.17, 0.17):
            mb.cyl(0.014, 0.02, loc=(sx * 0.31, sy, 0.04), axis=Z, mat='steel', segs=6)
    mb.box((1.05, 0.86, 0.5), loc=(0, 0, 1.0), mat='mli_fine')
    mb.box((1.09, 0.9, 0.04), loc=(0, 0, 1.27), mat='paint_white')
    mb.bolts_rect(1.0, 0.8, 5, 4, z=1.29, r=0.012, h=0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.rod((sx * 0.53, sy * 0.435, 0.75), (sx * 0.53, sy * 0.435, 1.25), 0.02, mat='alu', segs=6)
    bell = [(0.0, 0.05), (0.1, 0.06), (0.15, 0.036), (0.21, 0.07), (0.31, 0.115), (0.42, 0.15)]
    for d, off in ((X, (0.52, 0, 1.0)), (-X, (-0.52, 0, 1.0)), (Y, (0, 0.43, 1.0)), (-Y, (0, -0.43, 1.0)),
                   (Z, (0.25, 0, 1.28)), (Z, (-0.25, 0, 1.28))):
        m = T(off) @ align_x(d)
        mb.lathe(bell, mat='niobium', segs=20, matrix=m)
        mb.lathe([(0.0, 0.0), (0.0, 0.05)], mat='niobium', segs=20, matrix=m)
        mb.ring(0.08, 0.1, 0.06, 0.085, mat='steel', segs=16, matrix=m)
        mb.ring(0.3, 0.315, 0.112, 0.13, mat='niobium', segs=20, matrix=m)                    # bell stiffener
        mb.lathe([(0.02, 0.0), (0.02, 0.21), (0.034, 0.21), (0.034, 0.0)], mat='steel_satin', segs=20, matrix=m)   # heat shield
        mb.push(m)
        for q in range(3):                                                                    # stand-offs
            a = radians(120 * q)
            mb.cyl(0.01, 0.03, loc=(0.008, 0.17 * cos(a), 0.17 * sin(a)), axis=X, mat='steel', segs=6)
        mb.pop()
    for (dx_, m_) in ((0.2, 'steel'), (0.1, 'steel'), (-0.15, 'rubber')):                      # propellant lines and harness
        mb.tube([(dx_, 0.19, 0.0), (dx_, 0.19, 0.75)], 0.022, mat=m_, segs=6)
    for zc in (0.25, 0.55):
        mb.box((0.5, 0.04, 0.05), loc=(0.02, 0.19, zc), mat='alu')
    mb.box((0.2, 0.16, 0.1), loc=(-0.25, -0.2, 0.7), mat='steel_satin')                       # isolation valve block
    mb.cyl(0.03, 0.08, loc=(-0.25, -0.3, 0.7), axis=Y, mat='anod_blue', segs=8)
    return _mesh_of(mb)


def build_dish(root, name, frame, az=0.0, el=radians(40)):
    mb = MB(name + "_Boom")
    mb.cyl(0.28, 0.04, loc=(0, 0, 0.02), axis=Z, mat='alu', segs=20)
    _bolts_z(mb, 0.24, 8, 0.04)
    mb.cyl(0.2, 0.2, loc=(0, 0, 0.12), axis=Z, mat='paint_grey', segs=20)
    mb.strut((0, 0, 0.2), (0, 0, 1.18), 0.075, mat='carbon')
    mb.box((0.2, 0.26, 0.2), loc=(0, 0, 1.25), mat='titanium')                                # deployment hinge, latched
    mb.cyl(0.05, 0.32, loc=(0, 0, 1.25), axis=Y, mat='steel', segs=10)
    mb.box((0.06, 0.1, 0.12), loc=(0.12, 0, 1.25), mat='steel')
    mb.strut((0, 0, 1.32), (0, 0, 2.3), 0.075, mat='carbon')
    mb.strut((0.7, 0, 0.0), (0.02, 0, 1.15), 0.035, mat='carbon', segs=8)
    mb.strut((-0.7, 0, 0.0), (-0.02, 0, 1.15), 0.035, mat='carbon', segs=8)
    mb.cyl(0.17, 0.3, loc=(0, 0, 2.4), axis=Z, mat='paint_dark', segs=20)                     # azimuth drive
    _bolts_z(mb, 0.14, 10, 2.55, r=0.012)
    mb.tube([(0.1, 0.05, 0.2), (0.1, 0.05, 1.1), (0.14, 0.05, 1.25), (0.1, 0.05, 1.4), (0.1, 0.05, 2.25)], 0.016,
            mat='rubber', segs=5, fillet=0.05)
    b = mb.build(parent=root, matrix=frame)
    a = empty(name + "_Az", parent=b, matrix=T((0, 0, 2.55)) @ RZ(az), size=0.3)
    yk = MB(name + "_Yoke")
    for sy in (-1, 1):
        yk.box((0.12, 0.04, 0.4), loc=(0, sy * 0.19, 0.17), mat='paint_grey')
    yk.cyl(0.08, 0.16, loc=(0, 0.28, 0.25), axis=Y, mat='paint_dark', segs=12)                # elevation drive
    yk.tube([(0.1, -0.1, 0.02), (0.22, -0.1, 0.15), (0.14, -0.1, 0.3)], 0.016, mat='rubber', segs=5, fillet=0.06)
    yk.build(parent=a)
    e = empty(name + "_El", parent=a, matrix=T((0, 0, 0.25)) @ RY(-el), size=0.3)
    d = MB(name + "_Reflector")
    foc = 0.78
    rs = [0.1 + (1.1 - 0.1) * i / 12 for i in range(13)]
    d.lathe([(0.35 + r * r / (4 * foc), r) for r in rs], mat='paint_white', segs=64)
    d.lathe([(0.33 + r * r / (4 * foc), r) for r in rs], mat='carbon', segs=64, flip=True)
    d.torus(1.1, 0.02, loc=(0.34 + 1.1 * 1.1 / (4 * foc), 0, 0), axis=X, mat='alu', seg_major=64, seg_minor=6)
    d.torus(0.62, 0.022, loc=(0.31 + 0.62 * 0.62 / (4 * foc), 0, 0), axis=X, mat='carbon', seg_major=48, seg_minor=6)   # backing ring
    d.cylx(0.0, 0.36, 0.14, mat='paint_dark', segs=16)
    d.cyl(0.12, 0.34, loc=(0, 0, 0), axis=Y, mat='steel_satin', segs=14)
    d.equip((0.2, 0.3, 0.26), loc=(0.14, 0, -0.28), mat='mli_fine', feet=False, conn=2)       # transceiver
    for j in range(8):
        a_ = 2 * pi * j / 8
        d.rod((0.2, 0.12 * cos(a_), 0.12 * sin(a_)), (0.3 + 0.95 ** 2 / (4 * foc), 0.95 * cos(a_), 0.95 * sin(a_)), 0.02,
              mat='carbon', segs=6)
    d.cyl(0.05, 0.25, loc=(0.47, 0, 0), axis=X, mat='alu', segs=12, r2=0.09)                  # feed horn
    d.cyl(0.13, 0.03, loc=(0.35 + foc, 0, 0), axis=X, mat='paint_white', segs=20)             # sub-reflector
    for j in range(3):
        a_ = 2 * pi * j / 3 + 0.5
        d.rod((0.35 + 1.0 / (4 * foc), 1.0 * cos(a_), 1.0 * sin(a_)), (0.35 + foc, 0.12 * cos(a_), 0.12 * sin(a_)), 0.014,
              mat='alu', segs=6)
        d.cyl(0.04, 0.06, loc=(0.36 + 1.1 * 1.1 / (4 * foc), 1.1 * cos(a_ + 1.0), 1.1 * sin(a_ + 1.0)), axis=X,
              mat='steel_satin', segs=10)                                                     # launch-lock cups
    d.build(parent=e)
    return b


def install(fwd_module):
    """Swap the simple instanced parts for the detailed ones before the forward half is built."""
    fwd_module.make_pd_gun_meshes = make_pd_gun_meshes
    fwd_module.make_pd_laser_meshes = make_pd_laser_meshes
    fwd_module.make_rcs_pod = make_rcs_pod
    fwd_module.build_dish = build_dish


def all(root):
    weapons(root)
    bus(root)
    turret(root)
