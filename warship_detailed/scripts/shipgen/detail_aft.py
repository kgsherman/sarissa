"""Detail pass, aft half. Every item here has a job: load paths, plumbing, sensing, servicing.

Rule used throughout: nothing with semiconductors lives aft of the shadow shield. RF generators,
power conditioning and cryo-compressors sit forward of it and feed the engine through clocked
penetrations; only structure, magnets, plumbing and radiation-hard sensors are out by the reactor."""
import bpy
from math import pi, sin, cos, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from .geo import MB, T, RX, RY, RZ, polar, radial_frame, empty, X, Y, Z
from .aft import CAGE_R, HOOPS, X_PWR_FWD, X_SPINE_FWD, SPINE_HALF, capsule

COIL_X = [8.5 + 1.26 * i for i in range(8)]
FRAMES = [7.2, 10.15, 13.1, 16.05, 19.0]


def _collars(mb, p0, p1, r, off=0.3, mat='titanium'):
    """End fittings on an existing strut."""
    d = p1 - p0
    if d.length < 2.5 * off:
        return
    u = d.normalized()
    mb.cyl(r * 1.4, 0.16, loc=p0 + u * off, axis=u, mat=mat, segs=8)
    mb.cyl(r * 1.4, 0.16, loc=p1 - u * off, axis=u, mat=mat, segs=8)


def _upright(f, ph):
    return f @ RZ(pi) if -cos(ph) < 0 else f


# ------------------------------------------------------------------------------
def engine(root):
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


def nozzle(root):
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


def shield(root):
    mb = MB("ShadowShield_Detail")
    # the shield soaks up megawatts: coolant circuit on the forward face
    for R_ in (1.75, 2.25, 2.75, 3.2):
        mb.torus(R_, 0.03, loc=(21.035, 0, 0), axis=X, mat='steel_satin', seg_major=72, seg_minor=6)
    for k in range(4):
        ph = radians(15 + 90 * k)
        mb.tube([polar(3.25, ph, 21.07), polar(1.42, ph, 21.07), polar(1.42, ph, 21.4)], 0.04, mat='steel_satin',
                segs=8, fillet=0.06)
    # penetrations enter and leave at different clock angles so radiation has no straight path
    for k in range(4):
        mb.flange(polar(2.32, radians(67.5 + 90 * k), 18.97), X, 0.2, n=10, t=0.06, lip=0.09)
        mb.flange(polar(2.77, radians(45 + 90 * k), 21.03), X, 0.2, n=10, t=0.06, lip=0.09)
        for i in (0, 2, 4, 6):
            pf = radians(90 * k + 9 + 3.2 * i)
            mb.tube([polar(2.2, pf, 18.8), polar(2.2, pf, 19.0)], 0.045, mat='rubber', segs=8)
            mb.cyl(0.075, 0.07, loc=polar(2.2, pf, 18.97), axis=X, mat='steel', segs=10)
    for ph_deg in (90, 270):
        mb.flange(polar(1.5, radians(ph_deg), 18.98), X, 0.1, n=8, t=0.04, lip=0.06)
    # dose-rate monitors and their harness
    for k in range(4):
        mb.push(radial_frame(radians(75 + 90 * k), 21.07, 3.0))
        mb.box((0.12, 0.3, 0.22), mat='paint_grey')
        mb.cyl(0.028, 0.08, loc=(0.0, 0.18, 0.0), axis=Y, mat='connector', segs=8)
        mb.pop()
    mb.torus(3.36, 0.014, loc=(21.02, 0, 0), axis=X, mat='rubber', seg_major=72, seg_minor=5)
    # markings
    mb.lathe([(20.56, 3.511), (20.64, 3.522)], mat='hazard', segs=72)
    slope = atan(0.14)
    for ph_deg in (35, 145, 215, 325):
        ph = radians(ph_deg)
        f = radial_frame(ph, 20.02, 3.325 + 0.14 * (20.02 - 19.47) + 0.036) @ RY(-slope)
        mb.text("SHADOW SHIELD", 0.13, matrix=_upright(f, ph), mat='stencil_black', bend=3.44)
        f2 = radial_frame(ph + radians(22.5), 20.02, 3.325 + 0.14 * (20.02 - 19.47) + 0.036) @ RY(-slope)
        mb.text("ACTIVATED STRUCTURE", 0.085, matrix=_upright(f2, ph + radians(22.5)), mat='stencil_red', bend=3.44)
    return mb.build(parent=root)


def power(root):
    mb = MB("PowerModule_Detail")
    for k in range(4):
        mb.push(radial_frame(radians(45 + 90 * k), 23.0, 2.15))
        for (xb_, rb, n) in ((-1.125, 0.36, 16), (-0.575, 0.36, 16), (-0.155, 0.3, 12), (0.205, 0.3, 12),
                             (0.415, 0.33, 14), (1.405, 0.33, 14)):
            mb.bolt_circle(rb, n, xb_, r=0.014, h=0.02)
        mb.bellows((-1.95, 0, 0.62), (-1.6, 0, 0.62), 0.2)
        mb.bands((-1.5, 0, 0.62), (-0.95, 0, 0.62), 0.2, 3)
        # gas cooler: where the Brayton loop hands its waste heat to the radiator loop
        mb.lathe(capsule(-0.8, 0.8, 0.26), mat='steel_satin', segs=20, matrix=T((0, -0.8, -0.05)))
        for xs in (-0.5, 0.5):
            mb.flange((xs, -0.8, -0.05), X, 0.26, n=12, t=0.04, lip=0.05)
            mb.box((0.1, 0.4, 0.3), loc=(xs, -0.8, -0.38), mat='titanium')
        mb.tube([(0.02, -0.4, 0.2), (0.02, -0.8, 0.35), (0.02, -0.8, 0.2)], 0.1, mat='mli_silver_fine', segs=10, fillet=0.1)
        mb.tube([(0.78, -0.8, -0.05), (1.4, -0.8, -0.05), (1.78, -0.3, 0.05)], 0.09, mat='mli_silver_fine', segs=10, fillet=0.2)
        mb.tube([(-0.3, -0.8, 0.2), (-0.3, -0.8, 0.5), (-0.3, -1.25, 0.5)], 0.05, mat='steel', segs=8, fillet=0.08)
        mb.valve((0.5, 0, 0.75), X, 0.15)                                        # turbine bypass
        mb.tube([(0.9, 0.13, 0.5), (0.9, 0.3, 0.5), (-0.6, 0.3, 0.42), (-0.85, 0.25, 0.42)], 0.014, mat='rubber',
                segs=5, fillet=0.06)
        mb.tube([(0.9, -0.13, 0.5), (1.2, -0.2, 0.45), (1.2, -0.2, 0.4)], 0.014, mat='rubber', segs=5, fillet=0.05)
        for dy in (-0.08, 0, 0.08):                                             # three-phase output
            mb.tube([(1.5, dy, 0.0), (1.57, dy, 0.0), (1.57, dy, -0.93)], 0.03, mat='rubber', segs=6, fillet=0.05)
        mb.pop()

    # electronics forward of the shield: RF generators (port/starboard) and power conditioning (dorsal/ventral)
    for k in range(4):
        rf = (k % 2 == 0)
        mb.push(radial_frame(radians(90 * k), 22.95, 1.2))
        mb.equip((2.3, 0.9, 0.34), loc=(0, 0, 0.19), mat='paint_grey', fins=9)
        label = f"RF GENERATOR {k // 2 + 1}   2 MHz" if rf else f"POWER CONDITIONING {k // 2 + 1}"
        mb.text(label, 0.09, matrix=T((0, -0.456, 0.19)) @ RX(pi / 2), mat='stencil_white')
        mb.text(label, 0.09, matrix=T((0, 0.456, 0.19)) @ RZ(pi) @ RX(pi / 2), mat='stencil_white')
        if rf:
            for dy in (-0.3, -0.1, 0.1, 0.3):
                mb.tube([(-1.15, dy, 0.19), (-1.93, dy, 0.19)], 0.04, mat='rubber', segs=8)
                mb.cyl(0.065, 0.06, loc=(-1.9, dy, 0.19), axis=X, mat='steel', segs=10)
                mb.cyl(0.055, 0.05, loc=(-1.17, dy, 0.19), axis=X, mat='connector', segs=10)
        else:
            for sy in (-0.42, 0.42):                                            # busbar ducts forward
                mb.box((6.25, 0.1, 0.05), loc=(4.28, sy, 0.06), mat='alu')
                for j in range(7):
                    mb.box((0.06, 0.14, 0.07), loc=(1.5 + j * 0.95, sy, 0.065), mat='g10')
        for sy in (-0.2, 0.2):                                                  # cold-plate coolant
            mb.tube([(1.15, sy, 0.19), (1.6, sy, 0.19), (2.03, sy, 0.46)], 0.03, mat='steel', segs=6, fillet=0.1)
        mb.pop()

    # helium cryoplant for the magnets (in the gaps between heat-sink drums)
    for ph_deg in (30, 210):
        mb.push(radial_frame(radians(ph_deg), 0.0, 2.78))
        mb.lathe(capsule(25.55, 27.75, 0.28), mat='steel', segs=24)             # vacuum-jacketed cold box
        for xs in (25.95, 27.35):
            mb.flange((xs, 0, 0), X, 0.28, n=14, t=0.04, lip=0.05)
            mb.box((0.1, 0.34, 0.42), loc=(xs, 0, -0.44), mat='titanium')
        mb.cyl(0.07, 0.25, loc=(26.65, 0, 0.36), axis=Z, mat='steel_satin', segs=10)
        mb.cyl(0.1, 0.03, loc=(26.65, 0, 0.49), axis=Z, mat='steel', segs=12)
        for xs in (28.3, 29.25):                                                # compressors
            mb.cylx(xs - 0.35, xs + 0.35, 0.2, mat='paint_dark', segs=20)
            mb.bolt_circle(0.17, 10, xs + 0.355, r=0.012, h=0.02)
            mb.bolt_circle(0.17, 10, xs - 0.355, r=0.012, h=0.02)
            mb.box((0.5, 0.3, 0.12), loc=(xs, 0, -0.26), mat='alu')
            mb.box((0.1, 0.3, 0.4), loc=(xs, 0, -0.5), mat='titanium')
        mb.tube([(27.75, 0, 0), (27.95, 0, 0)], 0.05, mat='steel', segs=8)
        mb.tube([(28.65, 0.1, 0), (28.9, 0.1, 0)], 0.04, mat='steel', segs=8)
        mb.box((1.7, 1.0, 0.03), loc=(28.78, 0, 0.5), mat='rad_white')          # compressor heat rejection
        for sx in (-0.7, 0.7):
            for sy in (-0.4, 0.4):
                mb.cyl(0.02, 0.3, loc=(28.78 + sx, sy, 0.35), axis=Z, mat='alu', segs=6)
        mb.text("He CRYOPLANT  4.5 K", 0.1, matrix=T((28.78, 0, 0.517)), mat='stencil_black')
        mb.tube([(25.55, 0, 0), (25.3, 0, 0), (24.9, 0, 0.2), (21.04, 0, 0.2)], 0.06, mat='mli_silver_fine', segs=10, fillet=0.2)
        mb.flange((21.05, 0, 0.2), X, 0.06, n=6, t=0.03, lip=0.04)
        for xs in (22.2, 23.4, 24.6):
            mb.clamp((xs, 0, 0.2), X, 0.06, -Z, 0.25)
        mb.pop()
    # lithium loop: cover-gas bottle, surge tank, electromagnetic pump
    for ph_deg in (150, 330):
        mb.push(radial_frame(radians(ph_deg), 0.0, 2.78))
        mb.sphere(0.3, loc=(26.0, 0, 0.02), mat='carbon', segs=24, rings=14)
        mb.cyl(0.305, 0.06, loc=(26.0, 0, 0.02), axis=Y, mat='steel', segs=24)
        mb.cyl(0.05, 0.12, loc=(26.34, 0, 0.02), axis=X, mat='anod_blue', segs=8)
        mb.box((0.12, 0.3, 0.4), loc=(26.0, 0, -0.46), mat='titanium')
        mb.lathe(capsule(26.7, 28.2, 0.27), mat='mli_gold', segs=20)
        for xs in (27.0, 27.9):
            mb.cyl(0.285, 0.05, loc=(xs, 0, 0), axis=X, mat='steel', segs=20)
            mb.box((0.1, 0.3, 0.4), loc=(xs, 0, -0.44), mat='titanium')
        mb.cylx(28.55, 29.75, 0.24, mat='steel_satin', segs=20)                 # induction pump, no moving parts
        for j in range(6):
            mb.cyl(0.262, 0.07, loc=(28.72 + j * 0.17, 0, 0), axis=X, mat='copper', segs=20)
        mb.flange((28.5, 0, 0), X, 0.13, n=8, t=0.04, lip=0.06)
        mb.flange((29.8, 0, 0), X, 0.13, n=8, t=0.04, lip=0.06)
        mb.box((0.1, 0.3, 0.4), loc=(29.15, 0, -0.42), mat='titanium')
        mb.tube([(28.2, 0, 0), (28.5, 0, 0)], 0.1, mat='mli_silver_fine', segs=10)
        mb.tube([(29.8, 0, 0), (30.0, 0, 0), (30.0, 0, -0.5)], 0.1, mat='mli_silver_fine', segs=10, fillet=0.1)
        mb.tube([(26.7, 0, 0), (26.5, 0, -0.3), (25.2, 0, -0.45), (24.8, 0, -0.5)], 0.08, mat='mli_silver_fine', segs=10, fillet=0.2)
        mb.equip((0.3, 0.22, 0.14), loc=(29.15, 0, 0.33), mat='paint_grey', feet=False, conn=2)
        mb.text("Li LOOP  EM PUMP", 0.07, matrix=T((27.45, 0, 0.275)), mat='stencil_black', bend=0.275)
        mb.text("Ar COVER GAS", 0.06, matrix=T((26.0, 0.0, 0.32)), mat='stencil_white')
        mb.pop()

    # lithium heat-sink drums: trace heating (lithium freezes at 454 K), relief, fill valves, cover gas
    dr, dR = 0.72, 2.18
    for k in range(6):
        ph = radians(60 * k)
        mb.helix_x(25.7, 29.75, dr + 0.012, 10, 0.012, mat='copper', matrix=T(polar(dR, ph)), phase=ph)
        mb.valve(polar(dR, ph, 30.42), X, 0.055, act=polar(1.0, ph))
        mb.push(radial_frame(ph, 29.9, dR))
        mb.cyl(0.045, 0.36, loc=(0, 0, 0.72), axis=Z, mat='steel_satin', segs=10)
        mb.cyl(0.07, 0.03, loc=(0, 0, 0.9), axis=Z, mat='steel', segs=12)
        mb.pop()
        mb.push(radial_frame(ph, 25.5, dR))
        mb.cyl(0.02, 0.3, loc=(0, 0, 0.6), axis=Z, mat='steel', segs=6)             # level probe
        mb.box((0.08, 0.08, 0.1), loc=(0, 0, 0.78), mat='connector')
        mb.pop()
        mb.rod(polar(2.47, ph, 30.14), polar(2.72, ph, 30.14), 0.015, mat='steel', segs=6)
        f = radial_frame(ph, 27.72, dR + dr + 0.115)
        mb.text(f"Li HEAT SINK {k + 1}   3.3 t   454-1500 K", 0.085, matrix=_upright(f, ph), mat='stencil_white', bend=dr + 0.115)
    mb.torus(2.72, 0.018, loc=(30.14, 0, 0), axis=X, mat='steel', seg_major=64, seg_minor=5)

    # point-defence pylons: magazine door, conduit, stencils
    for i, ph_deg in enumerate((90, 270)):
        mb.push(radial_frame(radians(ph_deg), 27.7, 0.0))
        mb.hatch(0.8, 0.9, matrix=T((0, -0.25, 2.1)) @ RX(pi / 2), mat='paint_grey')
        mb.text(f"MAGAZINE {i + 3}   30 MM   1200 RDS", 0.06, matrix=T((0, -0.256, 2.72)) @ RX(pi / 2), mat='stencil_white')
        mb.tube([(0.5, 0.29, 1.25), (0.5, 0.29, 2.98)], 0.04, mat='steel_satin', segs=8)
        for zc in (1.5, 2.1, 2.7):
            mb.box((0.14, 0.05, 0.06), loc=(0.5, 0.27, zc), mat='alu')
        mb.pop()
    return mb.build(parent=root)


def spine(root):
    mb = MB("Spine_Detail")
    x0, x1 = X_PWR_FWD, X_SPINE_FWD
    for sy in (-1, 1):
        for i in range(7):
            xc = x0 + 4.8 * (i + 0.5)
            # the hot headers grow by tens of centimetres between cold and 1250 K: bellows in every bay
            mb.bellows((xc + 1.35, sy * 0.85, -0.4), (xc + 1.85, sy * 0.85, -0.4), 0.19)
            mb.bellows((xc - 1.9, sy * 0.85, -0.86), (xc - 1.5, sy * 0.85, -0.86), 0.14)
            mb.cyl(0.07, 0.22, loc=(xc - 0.6, sy * 1.1, -0.15), axis=Z, mat='paint_grey', segs=12)
            mb.cyl(0.04, 0.05, loc=(xc - 0.6, sy * 1.1, -0.02), axis=Z, mat='anod_red', segs=8)
            mb.cyl(0.018, 0.16, loc=(xc + 0.9, sy * 0.85, -0.14), axis=Z, mat='steel', segs=6)     # thermowell
            mb.box((0.05, 0.05, 0.06), loc=(xc + 0.9, sy * 0.85, -0.04), mat='connector')
        for i in range(15):                                                     # pipe hangers at each frame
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
    mb.bands((x0 + 0.5, 0, 0.5), (x1 - 0.3, 0, 0.5), 0.24, 44, mat='kapton', w=0.05, t=0.006)
    mb.valve((31.6, 0, 0.5), X, 0.2, act=-Y)
    mb.tube([(x0, 0.36, 0.66), (x1, 0.36, 0.66)], 0.035, mat='steel', segs=8)
    for i in range(15):
        x = x0 + i * 2.4 + 0.3
        mb.cyl(0.26, 0.05, loc=(x, 0, 0.5), axis=X, mat='alu', segs=16)
        mb.rod((x, 0.2, 0.62), (x, 1.22, 1.24), 0.02, mat='alu', segs=6)
        mb.rod((x, -0.2, 0.62), (x, -1.22, 1.24), 0.02, mat='alu', segs=6)
    # cable tray: tie bands, junction box and harness drop for every radiator bay
    for i in range(28):
        mb.box((0.03, 0.47, 0.1), loc=(x0 + 0.8 + i * 1.2, 0, 1.235), mat='steel')
    for i in range(7):
        xc = x0 + 4.8 * (i + 0.5)
        for sy in (-1, 1):
            mb.equip((0.36, 0.22, 0.12), loc=(xc, sy * 0.4, 1.26), mat='paint_grey', feet=False, conn=3, conn_axis=1)
            mb.tube([(xc - 0.1, sy * 0.52, 1.26), (xc - 0.1, sy * 1.2, 1.26), (xc - 0.1, sy * 1.2, 0.8),
                     (xc - 0.1, sy * 1.32, 0.8)], 0.022, mat='rubber', segs=6, fillet=0.08)

    # ---- servicing robot: with no crew, the ship has to mend itself -----------------
    yr = -0.85
    mb.box((x1 - x0 - 1.2, 0.1, 0.07), loc=((x0 + x1) / 2, yr, 1.39), mat='alu')
    mb.box((x1 - x0 - 1.2, 0.03, 0.014), loc=((x0 + x1) / 2, yr + 0.07, 1.4), mat='steel')
    for i in range(15):
        mb.box((0.14, 0.2, 0.06), loc=(x0 + i * 2.4 + (0.3 if i == 0 else (-0.3 if i == 14 else 0)), yr, 1.345), mat='titanium')
    mb.push(T((55.6, yr, 1.425)))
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


def bays(root):
    """Hardware inside and around every folding-radiator bay."""
    specs = []
    for side in (1, -1):
        s = 'P' if side > 0 else 'S'
        specs += [(f"MainRad_{s}{k + 1}", k + 2, 4.4, 0.95, True) for k in range(7)]
        specs += [(f"ServiceRad_{s}{i + 1}", 8, 3.2, 0.86, False) for i in range(2)]
    for (name, n, wx, h, hot) in specs:
        base = bpy.data.objects.get(name)
        if base is None:
            continue
        D = 0.38 + 0.11 * 1.14 * n
        bw = wx + 0.24
        mb = MB(name + "_BayDetail")
        mb.box((bw - 0.25, 0.012, 2 * h - 0.2), loc=(0, 0.068, 0), mat='mli_fine' if hot else 'mli_silver_fine')
        for sz in (-1, 1):
            for sx in (-1, 1):
                mb.cyl(0.075, 0.3, loc=(sx * (bw / 2 - 0.75), D - 0.03, sz * (h + 0.075)), axis=X, mat='paint_dark', segs=14)
                mb.box((0.14, 0.12, 0.1), loc=(sx * (bw / 2 - 0.98), D - 0.03, sz * (h + 0.07)), mat='steel_satin')
                # root fittings with pyrotechnic release: a wing that is holed and leaking can be cut loose
                mb.box((0.24, 0.12, 0.22), loc=(sx * (bw / 2 - 0.45), -0.03, sz * (h - 0.3)), mat='titanium')
                mb.cyl(0.04, 0.2, loc=(sx * (bw / 2 - 0.45), -0.03, sz * (h - 0.3)), axis=Y, mat='paint_red', segs=8)
        for sx in (-1, 1):
            mb.box((0.07, 0.12, 0.14), loc=(sx * (bw / 2 + 0.035), D - 0.1, 0), mat='steel')
            mb.cyl(0.1, 0.24, loc=(sx * (bw / 2 - 0.55), 0.2, h - 0.16), axis=X, mat='steel_satin', segs=14)
        mb.text(name.split('_')[1], 0.42, matrix=T((0, D / 2, h + 0.03)), mat='stencil_black')
        mb.build(parent=base)
