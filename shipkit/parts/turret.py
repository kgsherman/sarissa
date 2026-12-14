"""Main laser turret: roll collar, fork and nodding beam director with eyelid shutters."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from math import degrees
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS
from .octhull import oct_frame, bus_frame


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


def detail_turret(root):
    xb = X_BUS[1]
    roll_e = bpy.data.objects[tagged("LaserTurret_Roll")]
    nod_e = bpy.data.objects[tagged("LaserTurret_Nod")]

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
        lid = bpy.data.objects.get(tagged("LaserTurret_Eyelid" + nm))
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


def turret_decals(roll_e):
    text_decal("DANGER  CLASS 4 LASER", 0.17, roll_e, T((2.3, -2.856, -0.2)) @ RX(pi / 2), mat='stencil_red')
    text_decal("DANGER  CLASS 4 LASER", 0.17, roll_e, T((2.3, 2.856, -0.2)) @ RZ(pi) @ RX(pi / 2), mat='stencil_red')


class LaserTurret(Part):
    """Main laser turret on the nose of a forward bus: full-sphere coverage by roll and nod.

    roll, nod: pose in radians. Registers both as controls so a viewer can aim it."""
    NAME = "LaserTurret"
    X0 = X_BUS[1]
    LENGTH = 7.4
    NOTES = [
        [r"^LaserTurret", "Main laser turret", "3 MW fibre laser, 3 m beam director, full-sphere coverage by roll and nod"],
    ]

    def __init__(self, roll=0.0, nod=0.0, **kw):
        super().__init__(**kw)
        self.roll, self.nod = roll, nod

    def build(self, ship, mount):
        roll_e = build_laser_turret(mount, roll=self.roll, nod=self.nod)
        detail_turret(mount)
        turret_decals(roll_e)
        # axis: the empty's own axis the control turns about, in ship axes (+X nose, +Z dorsal)
        ship.controls.append({"group": "Main laser turret", "label": "Roll", "node": tagged("LaserTurret_Roll"),
                              "axis": [1, 0, 0], "min": 0, "max": 360, "rest": round(degrees(self.roll), 3)})
        ship.controls.append({"group": "Main laser turret", "label": "Nod", "node": tagged("LaserTurret_Nod"),
                              "axis": [0, -1, 0], "min": -95, "max": 95, "rest": round(degrees(self.nod), 3)})
