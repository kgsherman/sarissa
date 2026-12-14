"""Aft half: magnetic nozzle, fusion engine, shadow shield, power/heat-sink module, spine, radiators."""
import bpy
from math import pi, sin, cos, radians, sqrt, atan2
from mathutils import Vector, Matrix

from .geo import MB, T, RX, RY, RZ, polar, radial_frame, empty, instance, text_decal, X, Y, Z
from . import mats

# ---- stations (metres from aft end of nozzle) --------------------------------
X_THROAT = 7.0
X_ENG_FWD = 19.0
X_SHIELD_FWD = 21.0
X_PWR_FWD = 30.5
X_SPINE_FWD = 64.1
SPINE_HALF = 1.3
CAGE_R = 2.75
SRC_X = 9.0            # aft end of the plasma column: apex of the shadow cone
CONE_SLOPE = 3.5 / (X_SHIELD_FWD - SRC_X)

HOOPS = [(5.3, 2.20, 0.23), (3.1, 3.05, 0.26), (0.75, 3.90, 0.29)]   # x, major R, tube r
ANIM = []              # (objects, pose(deploy)) for everything that moves when the radiators fold


def capsule(x0, x1, r, n=7):
    """(x, r) profile of a cylinder with hemispherical ends."""
    prof = []
    for k in range(n + 1):
        a = (pi / 2) * k / n
        prof.append((x0 + r - r * cos(a), r * sin(a)))
    for k in range(n, -1, -1):
        a = (pi / 2) * k / n
        prof.append((x1 - r + r * cos(a), r * sin(a)))
    return prof


def shadow_radius(x):
    return (x - SRC_X) * CONE_SLOPE


# ------------------------------------------------------------------------------
def build_engine(root):
    mb = MB("Engine")
    # vacuum vessel with open, tile-lined exhaust throat
    mb.lathe([(7.9, 0.74), (7.9, 1.0), (18.0, 1.0), (18.5, 0.8), (18.5, 0.0)], mat='steel_satin', segs=48)
    mb.lathe([(6.88, 1.0), (7.9, 0.72), (9.5, 0.72)], mat='tile', segs=48, flip=True)
    mb.ring(8.15, 17.3, 1.0, 1.2, mat='paint_white', segs=48)          # boron-carbide jacket

    # solenoid coils in stainless cryostats
    coil_x = [8.5 + 1.26 * i for i in range(8)]
    for i, x in enumerate(coil_x):
        mb.ring(x - 0.31, x + 0.31, 1.26, 1.80, mat='steel', chamfer=0.07, segs=64)
        mb.ring(x - 0.17, x + 0.17, 1.80, 1.825, mat='mli_fine', segs=64)
        for sgn in (-1, 1):
            mb.bolt_circle(1.69, 28, x + sgn * 0.32, r=0.024, h=0.03, phase=0.1 * i)
            mb.ring(x + sgn * 0.31, x + sgn * 0.345, 1.26, 1.36, mat='steel_satin', segs=48)
        # terminal box: current leads + cryogen feed
        mb.push(radial_frame(radians(135.0), x, 1.80))
        mb.box((0.36, 0.34, 0.26), loc=(0, 0, 0.11), mat='steel_satin')
        mb.cyl(0.05, 0.16, loc=(0, 0.09, 0.3), axis=Z, mat='copper', segs=10)
        mb.cyl(0.05, 0.16, loc=(0, -0.09, 0.3), axis=Z, mat='copper', segs=10)
        mb.pop()
    # cryo transfer line and bus duct along the terminal boxes
    for dphi, r, m in ((6.0, 0.055, 'mli_silver_fine'), (-6.0, 0.045, 'copper')):
        ph = radians(135.0 + dphi)
        mb.tube([polar(2.16, ph, coil_x[0] - 0.2), polar(2.16, ph, 18.9)], r, mat=m, segs=10)
    # mirror (end) coils
    mb.ring(7.0, 7.85, 1.02, 2.05, mat='steel', chamfer=0.1, segs=72)
    mb.ring(6.88, 7.0, 1.0, 2.05, mat='tile', segs=72)
    mb.ring(17.72, 18.52, 1.02, 2.05, mat='steel', chamfer=0.1, segs=72)
    for x in (7.86, 17.71, 18.53):
        mb.bolt_circle(1.9, 36, x, r=0.03, h=0.04)

    # gaps between coils: RF antennas with coax feeds, diagnostic ports
    for i in range(7):
        xg = coil_x[i] + 0.63
        if i % 2 == 0:
            for k in range(4):
                ph = radians(90 * k)
                mb.push(radial_frame(ph, xg, 1.2))
                mb.box((0.5, 0.75, 0.07), loc=(0, 0, 0.06), mat='copper')
                mb.box((0.16, 0.2, 0.2), loc=(0, 0, 0.18), mat='steel_satin')
                mb.pop()
                pf = radians(90 * k + 9 + 3.2 * i)
                mb.tube([polar(1.3, ph, xg), polar(2.2, pf, xg), polar(2.2, pf, 18.85)], 0.045,
                        mat='rubber', segs=8, fillet=0.2)
        else:
            for k in range(4):
                ph = radians(45 + 90 * k)
                mb.push(radial_frame(ph, xg, 1.2))
                mb.cyl(0.15, 0.62, loc=(0, 0, 0.3), axis=Z, mat='steel_satin', segs=16)
                mb.cyl(0.22, 0.05, loc=(0, 0, 0.62), axis=Z, mat='steel', segs=20)
                mb.cyl(0.2, 0.03, loc=(0, 0, 0.655), axis=Z, mat='steel_satin', segs=20)
                if k % 2 == 0:   # turbo pump on alternate ports
                    mb.cyl(0.17, 0.42, loc=(0, 0, 0.88), axis=Z, mat='paint_dark', segs=18)
                    for j in range(5):
                        mb.cyl(0.2, 0.02, loc=(0, 0, 0.74 + j * 0.07), axis=Z, mat='alu', segs=18)
                mb.pop()
    # fuel beam injectors (two, angled into the mid-plane)
    for ph_deg in (22.5, 202.5):
        ph = radians(ph_deg)
        f = radial_frame(ph, 13.2, 1.2) @ RY(radians(52))
        mb.push(f)
        mb.cyl(0.27, 1.9, loc=(0, 0, 0.95), axis=Z, mat='steel_satin', segs=24)
        mb.cyl(0.33, 0.06, loc=(0, 0, 0.5), axis=Z, mat='steel', segs=24)
        mb.cyl(0.33, 0.06, loc=(0, 0, 1.4), axis=Z, mat='steel', segs=24)
        mb.box((0.62, 0.62, 0.55), loc=(0, 0, 2.05), mat='paint_grey')
        mb.cyl(0.1, 0.4, loc=(0.2, 0, 2.45), axis=Z, mat='copper', segs=12)
        mb.pop()

    # hot coolant ducts: four insulated pipes from the jacket forward to the shield
    for k in range(4):
        ph = radians(67.5 + 90 * k)
        mb.tube([polar(2.32, ph, 8.4), polar(2.32, ph, 19.02)], 0.2, mat='mli_silver', segs=14)
        for xb in (10.39, 12.91, 15.43):
            mb.tube([polar(1.2, ph, xb), polar(2.3, ph, xb)], 0.1, mat='mli_silver_fine', segs=10)
        for j in range(7):   # bellows
            mb.torus(0.22, 0.035, loc=polar(2.32, ph, 17.9 + j * 0.09), axis=X, mat='steel', seg_major=16, seg_minor=6)
        mb.ring(8.3, 8.42, 0.0, 0.24, mat='steel', segs=14, matrix=T(polar(2.32, ph)))

    # propellant gas box
    mb.torus(1.5, 0.11, loc=(18.76, 0, 0), axis=X, mat='mli_silver_fine', seg_major=48, seg_minor=10)
    for k in range(8):
        ph = radians(22.5 + 45 * k)
        mb.tube([polar(1.5, ph, 18.76), polar(0.92, ph, 18.62), polar(0.82, ph, 18.3)], 0.045, mat='steel', segs=8)
    for ph_deg in (90, 270):
        mb.tube([polar(1.5, radians(ph_deg), 18.76), polar(1.5, radians(ph_deg), 19.02)], 0.1, mat='mli_silver_fine')

    # thrust cage: 8 longerons, ring frames, diagonals
    frames = [7.2, 10.15, 13.1, 16.05, 19.0]
    for k in range(8):
        ph = radians(45 * k)
        mb.rod(polar(CAGE_R, ph, frames[0]), polar(CAGE_R, ph, frames[-1]), 0.085, mat='carbon', segs=12)
    for fi, x in enumerate(frames):
        for k in range(8):
            a, b = radians(45 * k), radians(45 * (k + 1))
            mb.rod(polar(CAGE_R, a, x), polar(CAGE_R, b, x), 0.06, mat='carbon', segs=8)
            mb.box((0.2, 0.17, 0.17), loc=polar(CAGE_R, a, x), mat='titanium', rot=RX(a))
            if fi < len(frames) - 1:
                x2 = frames[fi + 1]
                if (fi + k) % 2 == 0:
                    mb.rod(polar(CAGE_R, a, x), polar(CAGE_R, b, x2), 0.04, mat='carbon', segs=8)
                else:
                    mb.rod(polar(CAGE_R, b, x), polar(CAGE_R, a, x2), 0.04, mat='carbon', segs=8)
    for x_ring, x_coil in ((7.2, 7.42), (19.0, 18.2)):
        for k in range(8):
            ph = radians(45 * k)
            mb.rod(polar(CAGE_R, ph, x_ring), polar(2.03, ph, x_coil), 0.05, mat='titanium', segs=8)
    for x in coil_x[1::2]:
        for k in range(4):
            ph = radians(45 + 90 * k)
            mb.rod(polar(CAGE_R, ph, x), polar(1.8, ph, x), 0.028, mat='titanium', segs=6)
    mb.build(parent=root)

    # ---- magnetic nozzle -----------------------------------------------------
    nz = MB("MagneticNozzle")
    for (x, R, r) in HOOPS:
        nz.torus(R, r, loc=(x, 0, 0), axis=X, mat='steel', seg_major=96, seg_minor=16)
        nz.torus(R, r + 0.035, loc=(x, 0, 0), axis=X, mat='tile', seg_major=96, seg_minor=10,
                 minor_range=(0.52 * pi, 1.48 * pi))
        nz.torus(R, r + 0.02, loc=(x, 0, 0), axis=X, mat='mli_fine', seg_major=96, seg_minor=8,
                 minor_range=(-0.36 * pi, 0.36 * pi))
    spar_pts = [(7.2, CAGE_R)] + [(x, R + r + 0.12) for (x, R, r) in HOOPS]
    for k in range(8):
        ph = radians(45 * k)
        for (xa, ra), (xb, rb) in zip(spar_pts, spar_pts[1:]):
            nz.rod(polar(ra, ph, xa), polar(rb, ph, xb), 0.085, mat='carbon', segs=12)
        for (x, R, r) in HOOPS:
            nz.push(radial_frame(ph, x, R))
            nz.box((0.3, 0.22, 0.14), loc=(0, 0, r + 0.1), mat='titanium')
            nz.box((0.22, 0.16, r + 0.1), loc=(0, 0, (r + 0.1) / 2), mat='titanium')
            nz.pop()
        ph2 = radians(45 * (k + 1))
        for (xa, ra), (xb, rb) in list(zip(spar_pts, spar_pts[1:]))[1:]:
            if k % 2 == 0:
                nz.rod(polar(ra, ph, xa), polar(rb, ph2, xb), 0.03, mat='carbon', segs=6)
            else:
                nz.rod(polar(ra, ph2, xa), polar(rb, ph, xb), 0.03, mat='carbon', segs=6)
    for k in (1, 5):   # cryogen + current leads out to the hoops
        ph = radians(45 * k + 4)
        pts = [polar(ra + 0.17, ph, xa) for (xa, ra) in spar_pts]
        nz.tube(pts, 0.05, mat='mli_silver_fine', segs=8, fillet=0.3)
        ph = radians(45 * k - 4)
        pts = [polar(ra + 0.17, ph, xa) for (xa, ra) in spar_pts]
        nz.tube(pts, 0.035, mat='copper', segs=8, fillet=0.3)
    nz.build(parent=root)


def build_shield(root):
    mb = MB("ShadowShield")
    mb.lathe([(19.0, 0.0), (19.0, 3.12), (19.05, 3.17), (19.3, 3.2), (19.3, 0.0)], mat='tungsten', segs=72)
    for k in range(16):
        ph = radians(22.5 * k + 11.25)
        mb.push(radial_frame(ph, 18.985, 0.0))
        mb.box((0.05, 0.07, 1.9), loc=(0, 0, 2.15), mat='steel_satin')
        mb.pop()
    mb.lathe([(19.3, 0.0), (19.3, 3.25), (19.42, 3.3), (20.8, 3.5), (20.95, 3.44), (20.95, 0.0)],
             mat='steel_satin', segs=72)
    mb.curved_plates(19.47, 20.76, 3.325, 16, 1, r1=3.505, mat='paint_white', thick=0.03, gap=0.04, arc_sub=6)
    for x, r in ((19.42, 3.31), (20.8, 3.51)):
        mb.ring(x - 0.04, x + 0.04, r - 0.03, r + 0.06, mat='steel', segs=72)
        mb.bolt_circle(r + 0.035, 48, x + 0.045, r=0.022, h=0.03)
    mb.ring(20.95, 21.02, 0.9, 1.45, mat='steel', segs=48)
    for k in range(12):
        ph = radians(30 * k)
        mb.push(radial_frame(ph, 20.97, 0.0))
        mb.box((0.06, 0.08, 1.9), loc=(0, 0, 2.45), mat='steel_satin')
        mb.pop()
    # lifting / handling lugs on the rim
    for k in range(4):
        mb.push(radial_frame(radians(90 * k + 22.5), 20.1, 3.43))
        mb.box((0.3, 0.12, 0.2), loc=(0, 0, 0.1), mat='steel', rot=RY(radians(-7.6)))
        mb.pop()
    mb.build(parent=root)


def build_power_module(root):
    """Returns mount frames (4x4, ship coords) for the aft point-defence turrets and thruster pods."""
    mb = MB("PowerModule")
    x0, x1 = X_SHIELD_FWD, X_PWR_FWD
    mb.lathe([(x0, 1.12), (x1, 1.12)], mat='mli_gold', segs=40)
    mb.curved_plates(x0 + 0.1, x1 - 0.1, 1.15, 10, 4, mat='panel_alu', thick=0.025, gap=0.035)
    for x in (x0 + 0.05, 24.8, x1 - 0.05):
        mb.ring(x - 0.06, x + 0.06, 1.1, 1.42, mat='alu', segs=48, chamfer=0.02)
        mb.bolt_circle(1.33, 32, x + 0.065, r=0.02, h=0.03)

    # closed-Brayton turbo-alternators
    for k in range(4):
        ph = radians(45 + 90 * k)
        mb.push(radial_frame(ph, 23.0, 2.15))
        # turbine (aft), compressor, alternator (forward)
        mb.torus(0.46, 0.19, loc=(-0.85, 0, 0), axis=X, mat='niobium', seg_major=32, seg_minor=10)
        mb.cylx(-1.12, -0.58, 0.40, mat='niobium', segs=28)
        mb.cyl(0.34, 0.4, loc=(-1.32, 0, 0), axis=X, mat='niobium', segs=24, r2=0.2)   # exhaust diffuser
        mb.cylx(-0.58, -0.15, 0.24, mat='steel_satin', segs=20)
        mb.torus(0.4, 0.15, loc=(0.02, 0, 0), axis=X, mat='steel_satin', seg_major=32, seg_minor=10)
        mb.cylx(-0.15, 0.2, 0.34, mat='steel_satin', segs=24)
        mb.cylx(0.2, 0.42, 0.22, mat='steel', segs=20)
        mb.cylx(0.42, 1.4, 0.37, mat='paint_grey', segs=28)
        for j in range(9):
            mb.ring(0.5 + j * 0.1, 0.53 + j * 0.1, 0.36, 0.43, mat='alu', segs=28)
        mb.cylx(1.4, 1.5, 0.3, mat='steel', segs=24)
        mb.box((0.3, 0.26, 0.2), loc=(0.9, 0, 0.5), mat='steel_satin')
        # hot inlet from the shield, cold leg forward to the manifold
        mb.tube([(-2.0, 0, 0.62), (-0.85, 0, 0.62), (-0.85, 0, 0.5)], 0.2, mat='mli_silver', segs=14, fillet=0.2)
        mb.tube([(0.02, 0.0, 0.45), (0.02, 0, 0.75), (1.72, 0, 0.75), (1.72, 0, 0.1)], 0.15,
                mat='mli_silver_fine', segs=12, fillet=0.18)
        # recuperator
        mb.box((1.2, 0.62, 0.7), loc=(-0.1, 0.78, -0.05), mat='steel_satin')
        for j in range(8):
            mb.box((0.04, 0.66, 0.74), loc=(-0.62 + j * 0.15, 0.78, -0.05), mat='steel')
        mb.tube([(-1.5, 0, 0.0), (-1.75, 0, 0), (-1.75, 0.78, 0), (-0.7, 0.78, 0)], 0.13, mat='niobium',
                segs=10, fillet=0.15)
        # mounts to the thrust tube
        for xm in (-0.9, 0.9):
            mb.box((0.1, 0.5, 0.75), loc=(xm, 0, -0.62), mat='titanium')
        mb.pop()

    # ring manifolds feeding radiators and heat sink
    mb.torus(2.2, 0.15, loc=(24.78, 0, 0), axis=X, mat='mli_silver', seg_major=64, seg_minor=12)
    mb.torus(1.72, 0.11, loc=(24.98, 0, 0), axis=X, mat='mli_silver_fine', seg_major=56, seg_minor=10)

    # lithium heat-sink drums
    dr, dR = 0.72, 2.18
    dx0, dx1 = 25.25, 30.2
    for k in range(6):
        ph = radians(60 * k)
        c = polar(dR, ph)
        mb.lathe(capsule(dx0, dx1, dr), mat='mli_gold', segs=28, matrix=T(c))
        for xs in (26.1, 27.72, 29.35):
            mb.ring(xs - 0.05, xs + 0.05, dr - 0.01, dr + 0.03, mat='steel', segs=28, matrix=T(c))
        # armoured outer shell
        mb.push(T(c))
        mb.curved_plates(dx0 + 0.55, dx1 - 0.55, dr + 0.07, 3, 3, mat='paint_grey', thick=0.04, gap=0.035,
                         phi_range=(ph - radians(75), ph + radians(75)), arc_sub=5)
        mb.pop()
        # saddles and plumbing
        for xs in (26.1, 29.35):
            mb.push(radial_frame(ph, xs, 1.15))
            mb.box((0.12, 0.8, 0.5), loc=(0, 0, 0.2), mat='titanium')
            mb.pop()
        mb.tube([polar(dR, ph, dx0 + 0.02), polar(dR, ph, 24.78)], 0.075, mat='mli_silver_fine', segs=10)
        mb.tube([polar(dR - 0.3, ph, dx0 + 0.1), polar(1.72, ph, 24.98)], 0.05, mat='steel', segs=8)
        mb.cyl(0.09, 0.16, loc=polar(dR, ph, dx1 + 0.06), axis=X, mat='steel', segs=12)

    # pylons for the aft point-defence mounts (dorsal / ventral)
    mounts = {}
    for name, ph_deg in (("PD_aft_dorsal", 90), ("PD_aft_ventral", 270)):
        ph = radians(ph_deg)
        mb.push(radial_frame(ph, 27.7, 0.0))
        mb.box((1.3, 0.5, 1.9), loc=(0, 0, 2.08), mat='paint_grey')
        mb.box((1.9, 1.5, 0.12), loc=(0, 0, 3.05), mat='paint_grey')
        for sx in (-0.8, 0.8):
            mb.rod((sx, 0.6, 3.0), (sx * 0.6, 0.25, 1.6), 0.04, mat='titanium', segs=8)
            mb.rod((sx, -0.6, 3.0), (sx * 0.6, -0.25, 1.6), 0.04, mat='titanium', segs=8)
        mb.pop()
        mounts[name] = radial_frame(ph, 27.7, 3.11)
    mb.build(parent=root)
    return mounts


def build_spine(root):
    mb = MB("Spine")
    x0, x1 = X_PWR_FWD, X_SPINE_FWD
    mb.truss_square(x0, x1, SPINE_HALF, 14)
    # propellant feed line
    mb.tube([(x0 - 0.2, 0, 0.5), (x1 + 0.3, 0, 0.5)], 0.24, mat='mli_silver', segs=16)
    for i in range(8):
        x = x0 + 0.3 + i * 4.8
        mb.ring(x - 0.04, x + 0.04, 0.0, 0.31, mat='steel', segs=16, matrix=T((0, 0, 0.5)))
        mb.box((0.08, 2.5, 0.08), loc=(x + 0.2, 0, 0.2), mat='titanium')
    # coolant headers (hot supply above, return below) on each side
    for sy in (-1, 1):
        mb.tube([(24.9, sy * 0.85, -0.4), (x1 - 2.4, sy * 0.85, -0.4)], 0.19, mat='mli_silver', segs=14)
        mb.tube([(24.9, sy * 0.85, -0.86), (x1 - 2.4, sy * 0.85, -0.86)], 0.14, mat='mli_silver_fine', segs=12)
        for i in range(7):
            xc = x0 + 4.8 * (i + 0.5)
            mb.tube([(xc - 0.6, sy * 0.85, -0.4), (xc - 0.6, sy * 1.32, -0.4)], 0.1, mat='steel_satin', segs=10)
            mb.tube([(xc + 0.6, sy * 0.85, -0.86), (xc + 0.6, sy * 1.32, -0.86)], 0.08, mat='steel_satin', segs=10)
            mb.box((0.3, 0.2, 0.3), loc=(xc - 0.6, sy * 1.1, -0.4), mat='paint_grey')   # isolation valve
    # cable trays
    mb.box((x1 - x0 - 0.4, 0.5, 0.05), loc=((x0 + x1) / 2, 0, 1.17), mat='alu')
    for dy in (-0.16, -0.05, 0.06, 0.17):
        mb.tube([(x0 + 0.2, dy, 1.23), (x1 - 0.2, dy, 1.23)], 0.038, mat='rubber', segs=6)
    for dy in (-0.5, -0.38, 0.42):
        mb.tube([(x0, dy, -1.16), (x1, dy, -1.16)], 0.03, mat='steel', segs=6)
    for i in range(15):
        x = x0 + i * 2.4
        mb.box((0.06, 0.7, 0.1), loc=(x, 0, 1.2), mat='titanium')
    mb.build(parent=root)


# ------------------------------------------------------------------------------
# folding radiator arrays
# ------------------------------------------------------------------------------
def _mesh_of(mb):
    ob = mb.build()
    me = ob.data
    bpy.data.objects.remove(ob)
    return me


def _obj(me, name, parent, matrix):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.matrix_local = matrix
    return o


def _panel_fittings(mb, wx, ly, frame_mat, hose_mat='braid'):
    """Hardware common to both radiator types: hinge leaves, stack cup-cones, flex-hose pigtails."""
    for sy in (-1, 1):
        for xk in (-wx / 2 + 0.5, 0, wx / 2 - 0.5):
            mb.cyl(0.038, 0.26, loc=(xk, sy * ly / 2, 0), axis=X, mat=frame_mat, segs=8)
            mb.box((0.3, 0.1, 0.016), loc=(xk, sy * (ly / 2 - 0.06), 0.022), mat=frame_mat)
            mb.box((0.3, 0.1, 0.016), loc=(xk, sy * (ly / 2 - 0.06), -0.022), mat=frame_mat)
        # braided flex hoses carry coolant across each hinge line
        for sx in (-1, 1):
            xh = sx * (wx / 2 - 0.22)
            mb.tube([(xh, sy * (ly / 2 - 0.16), 0.03), (xh, sy * (ly / 2 - 0.06), 0.085), (xh, sy * (ly / 2 + 0.015), 0.085)],
                    0.02, mat=hose_mat, segs=6, fillet=0.04)
            mb.cyl(0.028, 0.05, loc=(xh, sy * (ly / 2 - 0.16), 0.03), axis=Y, mat='steel', segs=8)
    # cup-and-cone fittings: when folded, the stack is preloaded through these for launch and thrust loads
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.cyl(0.045, 0.075, loc=(sx * wx * 0.3, sy * ly * 0.23, 0), axis=Z, mat=frame_mat, segs=10)


def make_hot_panel(wx=4.4, ly=1.55):
    mb = MB("HotRadiatorPanel")
    mb.box((wx, ly, 0.03), mat='cc_fin')
    n = 20
    for i in range(n):
        xi = -wx / 2 + 0.11 + i * (wx - 0.22) / (n - 1)
        mb.cyl(0.032, ly - 0.06, loc=(xi, 0, 0), axis=Y, mat='cc_pipe', segs=8)
    mb.cyl(0.048, wx - 0.1, loc=(0, -ly / 2 + 0.06, 0), axis=X, mat='cc_pipe', segs=10)
    for i in range(5):                                           # evaporator saddle clamps
        mb.box((0.07, 0.13, 0.115), loc=(-wx / 2 + 0.33 + i * (wx - 0.66) / 4, -ly / 2 + 0.06, 0), mat='niobium')
    for sx in (-1, 1):
        mb.box((0.05, ly, 0.065), loc=(sx * (wx / 2 - 0.025), 0, 0), mat='niobium')
    for yy in (-ly * 0.17, ly * 0.3):                            # cross stiffeners
        mb.box((wx - 0.1, 0.028, 0.078), loc=(0, yy, 0), mat='niobium')
    _panel_fittings(mb, wx, ly, 'niobium')
    return _mesh_of(mb)


def make_white_panel(wx=3.2, ly=1.4):
    mb = MB("ServiceRadiatorPanel")
    mb.box((wx, ly, 0.024), mat='rad_white')
    n = 11
    for i in range(n):
        xi = -wx / 2 + 0.14 + i * (wx - 0.28) / (n - 1)
        mb.box((0.03, ly - 0.08, 0.034), loc=(xi, 0, 0), mat='rad_white')
    for sx in (-1, 1):
        mb.box((0.04, ly, 0.05), loc=(sx * (wx / 2 - 0.02), 0, 0), mat='alu')
    for sy in (-1, 1):
        mb.box((wx - 0.08, 0.035, 0.044), loc=(0, sy * (ly / 2 - 0.018), 0), mat='alu')
    mb.cyl(0.03, wx - 0.06, loc=(0, -ly / 2 + 0.07, 0), axis=X, mat='alu', segs=8)
    _panel_fittings(mb, wx, ly, 'alu')
    return _mesh_of(mb)


def make_arm(length):
    mb = MB("ScissorArm")
    mb.box((0.012, length, 0.07), mat='alu')                     # I-section web and flanges
    for sz in (-1, 1):
        mb.box((0.045, length, 0.008), loc=(0, 0, sz * 0.035), mat='alu')
    for yy in (-length / 2, length / 2, 0):
        mb.cyl(0.045 if yy else 0.035, 0.06, loc=(0, yy, 0), axis=X, mat='steel', segs=10)
        mb.cyl(0.02, 0.09, loc=(0, yy, 0), axis=X, mat='steel_satin', segs=8)
    return _mesh_of(mb)


def build_array(root, name, frame, n, panel_me, arm_me, wx, ly, bay_half_h, deploy,
                skin='paint_white', door_mat='paint_grey', pitch_stow=0.11, label=None):
    """One accordion radiator in an armoured bay. frame: 4x4 whose +Y points outward from the hull.
    deploy 0 = stowed with doors shut, 1 = fully extended."""
    base = empty(name, parent=root, matrix=frame, size=0.3)
    D = 0.38 + pitch_stow * 1.14 * n
    bw = wx + 0.24
    mb = MB(name + "_Bay")
    mb.box((bw, 0.06, 2 * bay_half_h), loc=(0, 0.03, 0), mat=skin)
    for sz in (-1, 1):
        mb.box((bw, D, 0.05), loc=(0, D / 2, sz * bay_half_h), mat=skin)
        for xr in (-bw / 2 + 0.3, -bw / 6, bw / 6, bw / 2 - 0.3):
            mb.box((0.06, D, 0.07), loc=(xr, D / 2, sz * (bay_half_h + 0.05)), mat='alu')
    for sx in (-1, 1):
        mb.box((0.05, D, 2 * bay_half_h), loc=(sx * bw / 2, D / 2, 0), mat=skin)
        mb.box((0.09, D, 0.09), loc=(sx * bw / 2, D / 2, 0), mat='alu')
    mb.cyl(0.07, bw - 0.3, loc=(0, 0.13, -bay_half_h + 0.3), axis=X, mat='steel_satin', segs=10)
    mb.cyl(0.055, bw - 0.3, loc=(0, 0.13, -bay_half_h + 0.5), axis=X, mat='steel_satin', segs=10)
    for sx in (-1, 1):   # deployment drive housings
        mb.box((0.3, 0.3, 0.4), loc=(sx * (bw / 2 - 0.2), 0.22, bay_half_h - 0.3), mat='paint_dark')
    mb.build(parent=base)

    # doors (hinge empties carry the motion)
    hinges = []
    for sz in (-1, 1):
        hinge = empty(f"{name}_Hinge{'T' if sz > 0 else 'B'}", parent=base, size=0.2)
        hinge.location = (0, D, sz * bay_half_h)
        hinges.append((hinge, sz))
        dm = MB(f"{name}_Door{'T' if sz > 0 else 'B'}")
        h = bay_half_h - 0.004
        dm.box((bw, 0.05, h), loc=(0, 0.025, -sz * h / 2), mat='paint_dark')
        z_top = -0.03 if sz > 0 else h - 0.03
        dm.plates_on_quad((-bw / 2 + 0.03, 0.05, z_top), (bw - 0.06, 0, 0), (0, 0, -(h - 0.06)), 3, 1,
                          gap=0.035, thick=0.028, mat=door_mat, bolts=0.07)
        dm.box((bw - 0.3, 0.012, 0.07), loc=(0, 0.084, -sz * (h - 0.075)), mat='hazard')
        for xr in (-bw / 2 + 0.25, 0, bw / 2 - 0.25):
            dm.cyl(0.04, 0.34, loc=(xr, 0.03, 0), axis=X, mat='steel', segs=8)
            dm.box((0.14, 0.03, 0.12), loc=(xr, 0.09, -sz * (h - 0.2)), mat='steel_satin')
        dm.build(parent=hinge)
        if label and sz > 0:
            text_decal(label, 0.17, hinge, T((0, 0.08, -h * 0.45)) @ RZ(pi) @ RX(pi / 2), mat='stencil_black')

    # panels + scissor arms
    y0 = 0.2
    arm_len = sqrt(ly * ly + 0.3 * 0.3)
    panels, arms = [], []
    for i in range(n):
        panels.append(_obj(panel_me, f"{name}_Panel{i}", base, Matrix.Identity(4)))
        for sx in (-1, 1):
            xa = sx * (wx / 2 + 0.06)
            arms.append((_obj(arm_me, f"{name}_ArmA{i}{'L' if sx < 0 else 'R'}", base, Matrix.Identity(4)), i, xa, 1))
            arms.append((_obj(arm_me, f"{name}_ArmB{i}{'L' if sx < 0 else 'R'}", base, Matrix.Identity(4)), i, xa + sx * 0.04, -1))

    def pose(d):
        f_door = max(0.0, min(1.0, d * 5.0))
        f_door = f_door * f_door * (3 - 2 * f_door)
        for hinge, sz in hinges:
            hinge.rotation_euler = (sz * radians(264.0) * f_door, 0, 0)
        f = max(0.0, min(1.0, (d - 0.12) / 0.88))
        f = f * f * (3 - 2 * f)
        theta = radians(89.0) * (1 - f) + radians(3.5) * f
        pitch = ly * cos(theta) + pitch_stow * sin(theta)
        a = 0.5 * sqrt(max(arm_len ** 2 - pitch ** 2, 0.0))
        ang = atan2(2 * a, pitch)
        for i, pn in enumerate(panels):
            pn.location = (0, y0 + (i + 0.5) * pitch, 0)
            pn.rotation_euler = ((1 if i % 2 == 0 else -1) * theta, 0, 0)
        for (ob, i, xa, sg) in arms:
            ob.location = (xa, y0 + (i + 0.5) * pitch, 0)
            ob.rotation_euler = (sg * ang, 0, 0)

    pose(deploy)
    ANIM.append(([h for h, _ in hinges] + panels + [a_[0] for a_ in arms], pose))
    return base


def build_main_radiators(root, deploy=1.0):
    panel = make_hot_panel()
    arm = make_arm(sqrt(1.55 ** 2 + 0.3 ** 2))
    info = []
    for side in (1, -1):
        for k in range(7):
            n = k + 2
            xc = X_PWR_FWD + 4.8 * (k + 0.5)
            frame = T((xc, side * SPINE_HALF, 0)) @ (RZ(pi) if side < 0 else Matrix.Identity(4))
            build_array(root, f"MainRad_{'P' if side > 0 else 'S'}{k + 1}", frame, n, panel, arm,
                        4.4, 1.55, 0.95, deploy, label=f"RADIATOR BAY {k + 1}{'P' if side > 0 else 'S'}   {n} PANEL   1250 K")
            tip = SPINE_HALF + 0.2 + n * 1.55
            info.append((xc - 2.2, tip, shadow_radius(xc - 2.2)))
    return info


def build_plume(root):
    """Hydrogen plasma exhaust: thin emissive volume plus the glowing core seen up the throat."""
    mb = MB("ExhaustPlume")
    x_end = -42.0
    prof = [(7.6, 0.0)] + [(x, 0.7 + (7.6 - x) * 0.27) for x in (7.6, 5.0, 2.0, -2.0, -10.0, -25.0, x_end)] + [(x_end, 0.0)]
    mb.lathe(list(reversed(prof)), mat='plume', segs=48)
    ob = mb.build(parent=root)
    ob.visible_shadow = False
    core = MB("PlasmaCore")
    core.lathe([(9.45, 0.0), (9.45, 0.7)], mat='plasma_core', segs=32)
    c = core.build(parent=root)
    c.visible_shadow = False
    return ob
