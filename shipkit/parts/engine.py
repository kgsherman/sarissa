"""Fusion engine with its magnetic nozzle: a 750 MW linear D-He3 field-reversed machine."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS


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


def detail_engine(root):
    mb = MB("Engine_Detail")
    # the coils pull on each other with hundreds of tonnes: fibreglass compression posts between cryostats
    for i in range(7):
        xa, xb = COIL_X[i] + 0.345, COIL_X[i + 1] - 0.345
        for k in range(8):
            ph = radians(13 + 45 * k)
            mb.rod(polar(1.62, ph, xa), polar(1.62, ph, xb), 0.045, mat='g10', segs=10)
            for xe in (xa + 0.02, xb - 0.02):
                mb.cyl(0.075, 0.04, loc=polar(1.62, ph, xe), axis=X, mat='steel', segs=12)
    # cold-mass supports: tangential spokes to the cage so the coils can shrink when cooled
    for x in COIL_X:
        for k in range(8):
            pl = radians(45 * k)
            for off in (-14, 14):
                pa = pl + radians(off)
                mb.rod(polar(1.86, pa, x), polar(CAGE_R - 0.08, pl, x), 0.02, mat='titanium', segs=6)
                mb.push(radial_frame(pa, x, 1.80))
                mb.box((0.16, 0.08, 0.1), loc=(0, 0, 0.04), mat='steel')
                mb.pop()
    # quench relief: burst-disc stack on every coil, common header, non-propulsive T vent
    pq = radians(292)
    for x in COIL_X:
        mb.push(radial_frame(pq, x, 1.80))
        mb.cyl(0.055, 0.2, loc=(0, 0, 0.1), axis=Z, mat='steel_satin', segs=12)
        mb.cyl(0.085, 0.035, loc=(0, 0, 0.17), axis=Z, mat='steel', segs=12)
        mb.pop()
        mb.rod(polar(1.98, pq, x), polar(2.07, pq, x), 0.03, mat='steel_satin', segs=8)
    mb.tube([polar(2.07, pq, COIL_X[0] - 0.1), polar(2.07, pq, COIL_X[-1] + 0.1)], 0.04, mat='steel_satin', segs=10)
    xv = COIL_X[3] + 0.63
    mb.tube([polar(2.07, pq, xv), polar(3.05, pq, xv)], 0.05, mat='steel_satin', segs=10)
    mb.tube([polar(3.05, pq, xv - 0.45), polar(3.05, pq, xv + 0.45)], 0.05, mat='steel_satin', segs=10)
    mb.cyl(0.05, 0.16, loc=polar(3.05, pq, xv + 0.52), axis=X, mat='steel', segs=12, r2=0.095)
    mb.cyl(0.05, 0.16, loc=polar(3.05, pq, xv - 0.52), axis=-X, mat='steel', segs=12, r2=0.095)
    # instrumentation harness and breakout boxes on each coil
    for x in COIL_X:
        mb.torus(1.50, 0.013, loc=(x - 0.325, 0, 0), axis=X, mat='rubber', seg_major=48, seg_minor=5)
        for k in range(4):
            mb.push(radial_frame(radians(90 * k + 34), x - 0.33, 1.50))
            mb.box((0.035, 0.11, 0.07), mat='connector')
            mb.pop()
    # jacket coolant ring headers at the duct branch stations
    for xb_ in (10.39, 12.91, 15.43):
        mb.torus(1.30, 0.045, loc=(xb_ + 0.23, 0, 0), axis=X, mat='mli_silver_fine', seg_major=48, seg_minor=8)
        for k in range(8):
            ph = radians(45 * k + 22.5)
            mb.rod(polar(1.2, ph, xb_ + 0.23), polar(1.27, ph, xb_ + 0.23), 0.03, mat='steel', segs=8)
    # diagnostic windows and camera heads on the unpumped ports
    for i in (1, 3, 5):
        xg = COIL_X[i] + 0.63
        for k in (1, 3):
            mb.push(radial_frame(radians(45 + 90 * k), xg, 1.2))
            mb.cyl(0.13, 0.012, loc=(0, 0, 0.676), axis=Z, mat='glass_dark', segs=20)
            mb.box((0.14, 0.14, 0.2), loc=(0, 0, 0.79), mat='paint_dark')
            mb.cyl(0.03, 0.12, loc=(0, 0.1, 0.8), axis=Y, mat='connector', segs=8)
            mb.pop()
    # gas-puff valves on the propellant gas box
    for k in range(8):
        mb.push(radial_frame(radians(22.5 + 45 * k), 18.69, 1.2))
        mb.box((0.09, 0.09, 0.12), mat='anod_blue')
        mb.pop()
    # fuel pallets outside the cage beside each injector. D-He3 burn-up is grams per day,
    # so a year of fuel fits in four small bottles.
    for ph_deg in (22.5, 202.5):
        mb.push(radial_frame(radians(ph_deg), 11.6, 2.8))
        mb.box((2.0, 1.2, 0.04), loc=(0, 0, 0.02), mat='alu')
        for sx in (-0.9, 0.9):
            for sy in (-0.5, 0.5):
                mb.rod((sx, sy, 0.0), (sx, sy * 1.5, -0.24), 0.025, mat='titanium', segs=6)
        for yy in (-0.42, -0.14, 0.14, 0.42):
            mb.lathe(capsule(-0.8, 0.3, 0.115), mat='carbon', segs=16, matrix=T((0, yy, 0.17)))
            mb.cyl(0.03, 0.1, loc=(0.35, yy, 0.17), axis=X, mat='anod_blue', segs=8)
            for xs in (-0.55, 0.05):
                mb.cyl(0.122, 0.03, loc=(xs, yy, 0.17), axis=X, mat='steel', segs=16)
                mb.box((0.05, 0.26, 0.06), loc=(xs, yy, 0.06), mat='alu')
            mb.tube([(0.4, yy, 0.17), (0.5, yy, 0.17), (0.56, yy, 0.14)], 0.012, mat='steel', segs=5)
        mb.equip((0.36, 0.95, 0.2), loc=(0.74, 0, 0.14), mat='paint_grey', feet=False)
        mb.text("He-3", 0.1, matrix=T((-0.25, -0.28, 0.288)), mat='stencil_white')
        mb.text("D2", 0.1, matrix=T((-0.25, 0.28, 0.288)), mat='stencil_white')
        mb.text("FUEL GAS PANEL", 0.07, matrix=T((0.74, 0, 0.25)) @ RZ(pi / 2), mat='stencil_white')
        mb.tube([(0.92, 0.2, 0.14), (1.6, 0.2, 0.14), (2.5, 0.0, -0.1)], 0.018, mat='steel', segs=6, fillet=0.2)
        mb.pop()
    # neutron flux monitors (fission chambers in moderator sleeves) on four longerons
    for k in (1, 3, 5, 7):
        mb.push(radial_frame(radians(45 * k), 12.3, CAGE_R + 0.12))
        mb.cyl(0.1, 0.7, loc=(0, 0, 0.1), axis=X, mat='paint_white', segs=16)
        mb.cyl(0.05, 0.9, loc=(0, 0, 0.1), axis=X, mat='steel', segs=10)
        for xs in (-0.25, 0.25):
            mb.box((0.06, 0.26, 0.12), loc=(xs, 0, 0.02), mat='alu')
        mb.pop()
    # mineral-insulated instrument cable in trays on two longerons
    for k in (0, 4):
        mb.push(radial_frame(radians(45 * k), 0.0, CAGE_R + 0.1))
        mb.box((11.3, 0.24, 0.02), loc=(13.1, 0, 0.01), mat='alu')
        for dy in (-0.07, 0.0, 0.07):
            mb.tube([(7.5, dy, 0.045), (18.95, dy, 0.045)], 0.02, mat='steel', segs=6)
        for i in range(9):
            mb.box((0.03, 0.26, 0.06), loc=(7.6 + i * 1.4, 0, 0.04), mat='steel')
        mb.pop()
    # end fittings and splice sleeves on the thrust cage
    for fi, x in enumerate(FRAMES):
        for k in range(8):
            a, b = radians(45 * k), radians(45 * (k + 1))
            pa, pb = polar(CAGE_R, a, x), polar(CAGE_R, b, x)
            _collars(mb, pa, pb, 0.06)
            if fi < len(FRAMES) - 1:
                x2 = FRAMES[fi + 1]
                if (fi + k) % 2 == 0:
                    _collars(mb, pa, polar(CAGE_R, b, x2), 0.04)
                else:
                    _collars(mb, pb, polar(CAGE_R, a, x2), 0.04)
    for k in range(8):
        for x in FRAMES[1:-1]:
            mb.cyl(0.105, 0.36, loc=polar(CAGE_R, radians(45 * k), x), axis=X, mat='titanium', segs=12)
    return mb.build(parent=root)


def detail_nozzle(root):
    mb = MB("MagneticNozzle_Detail")
    for (x, R, r) in HOOPS:
        # the hoop cryostats are built in sixteen flanged segments
        for j in range(16):
            a = 2 * pi * (j + 0.5) / 16
            mb.torus(r + 0.014, 0.022, loc=polar(R, a, x), axis=(0, -sin(a), cos(a)), mat='steel', seg_major=20, seg_minor=6)
        # service chimneys where current leads and cryogen come aboard
        for ph_deg in (53, 233):
            mb.push(radial_frame(radians(ph_deg), x, R))
            mb.box((0.3, 0.24, 0.2), loc=(0, 0, r + 0.1), mat='steel_satin')
            mb.cyl(0.05, 0.16, loc=(0.06, 0, r + 0.26), axis=Z, mat='steel', segs=10)
            mb.cyl(0.03, 0.2, loc=(-0.08, 0, r + 0.28), axis=Z, mat='anod_blue', segs=8)
            mb.pop()
    spar_pts = [(7.2, CAGE_R)] + [(x, R + r + 0.12) for (x, R, r) in HOOPS]
    for k in range(8):
        ph, ph2 = radians(45 * k), radians(45 * (k + 1))
        for (xa, ra) in spar_pts[1:]:
            mb.sphere(0.125, loc=polar(ra, ph, xa), mat='titanium', segs=12, rings=8)
        for (xa, ra), (xb, rb) in list(zip(spar_pts, spar_pts[1:]))[1:]:
            if k % 2 == 0:
                p, q = polar(ra, ph, xa), polar(rb, ph2, xb)
            else:
                p, q = polar(ra, ph2, xa), polar(rb, ph, xb)
            mb.cyl(0.05, 0.3, loc=(p + q) / 2, axis=q - p, mat='steel', segs=8)      # turnbuckle
    # replaceable limiter blocks round the throat exit
    for j in range(16):
        mb.push(radial_frame(2 * pi * j / 16, 6.86, 1.16))
        mb.box((0.07, 0.34, 0.3), mat='tile')
        mb.pop()
    # four trim coils between throat and first hoop steer the exhaust a few degrees (no gimbal)
    for k in range(4):
        mb.push(radial_frame(radians(22.5 + 90 * k), 6.2, 1.9))
        mb.tube([(0, -0.55, 0), (0.34, -0.55, 0), (0.34, 0.55, 0), (-0.34, 0.55, 0), (-0.34, -0.55, 0), (0, -0.55, 0)],
                0.07, mat='steel_satin', segs=10, fillet=0.16)
        for sy in (-0.4, 0.4):
            mb.rod((0.34, sy, 0.0), (0.72, sy, 0.06), 0.03, mat='titanium', segs=6)
        mb.box((0.16, 0.2, 0.14), loc=(0.34, 0, 0.1), mat='steel')
        mb.tube([(0.34, 0, 0.17), (0.7, 0.1, 0.3), (0.95, 0.1, 0.55)], 0.022, mat='copper', segs=6, fillet=0.1)
        mb.pop()
    return mb.build(parent=root)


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


class FusionEngine(Part):
    """Magnetic nozzle and fusion engine, 19 m long. A fixed unit: use `scale` for a larger or smaller
    engine of the same family. It sets the apex of the shadow cone, so add it before the shield."""
    NAME = "Engine"
    X0 = 0.0
    LENGTH = X_ENG_FWD
    NOTES = [
        [r"^MagneticNozzle", "Magnetic nozzle", "Three superconducting coil hoops instead of a bell; the plasma never touches metal"],
        [r"^Engine", "Fusion engine", "750 MW linear D–He3 field-reversed machine: vacuum vessel, solenoid cryostats, RF heating antennas"],
    ]

    def __init__(self, plume=False, **kw):
        super().__init__(**kw)
        self.plume = plume            # draw the exhaust (a volume, for stills only)

    def build(self, ship, mount):
        build_engine(mount)
        detail_engine(mount)
        detail_nozzle(mount)
        if self.plume:
            build_plume(mount)
        ship.plasma_x = self.station(SRC_X)
