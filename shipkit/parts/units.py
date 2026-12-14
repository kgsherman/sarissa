"""Small units that are mounted by frame anywhere on a hull: point-defence gun and laser, thruster pod, dish."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS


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


# ---- mounting ------------------------------------------------------------------------------------------
# Each function puts one unit on a frame (4x4 in ship coordinates, +Z out of the hull): a frame a part
# published in ship.mounts, or one of your own (geo.radial_frame). The meshes are made once per ship
# and shared between copies.
NOTES = {
    "pd_laser": [r"^PDLaser", "Point-defence laser director", "Fibre-fed beam director for close-in defence"],
    "pd_gun": [r"^PD_", "Point-defence gun mount", "Gun mount with its own tracking radar"],
    "dish": [r"^CommDish", "High-gain antenna", "Steerable dish for the command link"],
    "rcs_pod": [r"^ThrusterPod", "Thruster pod", "Attitude-control thrusters"],
}


def _meshes(ship, kind, make):
    if kind not in ship.cache:
        ship.cache[kind] = make()
        ship.extra_notes.append(NOTES[kind])
    return ship.cache[kind]


def pd_gun(ship, name, frame, az=0.0, el=0.0):
    """Point-defence gun. Name it PD_<where> so viewers recognise it."""
    return place_pd_gun(ship.root, name, frame, _meshes(ship, "pd_gun", make_pd_gun_meshes), az=az, el=el)


def pd_laser(ship, name, frame, az=0.0, el=0.0):
    """Point-defence laser director. Name it PDLaser_<n>."""
    return place_pd_laser(ship.root, name, frame, _meshes(ship, "pd_laser", make_pd_laser_meshes), az=az, el=el)


def rcs_pod(ship, name, frame):
    """Attitude-control thruster pod. Name it ThrusterPod_<where>."""
    return _obj(_meshes(ship, "rcs_pod", make_rcs_pod), name, ship.root, frame)


def dish(ship, name, frame, az=0.0, el=radians(40)):
    """Steerable high-gain dish on a boom. Name it CommDish_<where>."""
    if "dish" not in ship.cache:
        ship.cache["dish"] = True
        ship.extra_notes.append(NOTES["dish"])
    return build_dish(ship.root, name, frame, az=az, el=el)
