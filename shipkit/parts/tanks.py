"""Reaction-mass section: liquid-hydrogen tanks in banks of seven (six round one), held in a cage
that fits the ship's original 8.7 m envelope. Two banks (fourteen tanks) is the default; call
configure(3) before build() for the lengthened ship with three banks (twenty-one tanks, 15.45 m longer).

Why a cluster instead of two big tanks: a hit costs one tank's worth of reaction mass instead of
half; each tank is a 2.6 m unit that any launcher can carry; and thrust goes through the six cage
rails, which line up with the skin of the weapons module, so the cryogenic tanks carry no primary
load and hang from low-conductivity links."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from .ref import *

BASE_R = {"TR": 1.30,         # tank radius
          "RING_R": 2.87,     # radius of the circle the six outer tank axes sit on
          "RAIL_R": 3.72,     # cage longerons, in the gaps between outer tanks
          "RIM_R": 4.35,      # outer radius of the ring frames = the old tank section's armour radius
          "FRAME_RIN": 3.50}  # inner radius of the ring frames
WIDTH = 1.0                   # radial scale of the cluster being built (configure): 1 is the 8.7 m cage
TR, RING_R, RAIL_R, RIM_R, FRAME_RIN = (BASE_R[k] for k in ("TR", "RING_R", "RAIL_R", "RIM_R", "FRAME_RIN"))
DOME_H = 0.90                 # dome height (elliptical, gored blanket)
BULKHEAD_RIN = 3.50           # inner radius of the forward frame: it closes on the module ahead whatever the width
BULKHEAD = True               # the forward frame is that bulkhead (configure); False leaves it open like the others
HUB_R = 0.55
BANK_LEN = 13.60              # one bank, pole to pole
X_FWD_REF = 97.90             # forward face of the section with two banks; the forward modules are modelled against it
OCT_RC = 3.5 / cos(pi / 8)    # corner radius of the weapons module behind the forward bulkhead
TANK_PHI = [radians(60 * k) for k in range(6)]
GAP_PHI = [radians(30 + 60 * k) for k in range(6)]
LABEL_PSI = {0: 18, 60: 42, 120: 138, 180: 162, 240: 222, 300: 318}
CLASS_WORD = "SARISSA"        # class name stencilled on every tank; TankCluster sets it from the ship
TANK_VOLUME = pi * TR * TR * (BANK_LEN - 2 * DOME_H) + 2 * (2 / 3) * pi * TR * TR * DOME_H
VOLUME_SCALE = 1.0            # scale ** 3 of the cluster being built: what one tank really holds


def _vol():
    """One tank's volume as stencilled on it, for the cluster being built."""
    v = TANK_VOLUME * VOLUME_SCALE
    return f"{v:.0f}" if v >= 10 else f"{v:.1f}"


def _layout(n):
    """Ring frames and banks along the axis, aft to forward: frame, bank, frame, bank, ... frame."""
    frames, banks = [(67.00, 67.45)], []
    x = frames[0][1]
    for i in range(n):
        last = i == n - 1
        a = x + (0.30 if i == 0 else 0.70)
        b = a + BANK_LEN
        f0 = b + (0.60 if last else 0.70)
        f1 = f0 + (0.50 if last else 0.45)
        banks.append((round(a, 3), round(b, 3)))
        frames.append((round(f0, 3), round(f1, 3)))
        x = f1
    return frames, banks


def tank_volume(width=1.0):
    """Volume of one tank, m3, in a cluster of the given radial scale."""
    r = BASE_R["TR"] * width
    return pi * r * r * (BANK_LEN - 2 * DOME_H) + 2 * (2 / 3) * pi * r * r * DOME_H


def configure(n_banks=2, width=1.0, bulkhead=True):
    """Set the number of tank banks and the radial scale of the cluster (tank, ring, rail and frame
    radii; lengths stay). Everything forward of the section moves by DX."""
    global N_BANKS, FRAMES, BANKS, MID_FRAMES, X_R1, X_RF, N_TANKS, DX
    global WIDTH, TR, RING_R, RAIL_R, RIM_R, FRAME_RIN, TANK_VOLUME, BULKHEAD
    WIDTH, BULKHEAD = width, bulkhead
    TR, RING_R, RAIL_R, RIM_R, FRAME_RIN = (BASE_R[k] * width for k in ("TR", "RING_R", "RAIL_R", "RIM_R", "FRAME_RIN"))
    TANK_VOLUME = tank_volume(width)
    N_BANKS = n_banks
    FRAMES, BANKS = _layout(n_banks)
    MID_FRAMES = FRAMES[1:-1]
    X_R1, X_RF = FRAMES[0], FRAMES[-1]        # aft ring frame; forward ring frame / bulkhead
    N_TANKS = 7 * n_banks
    DX = round(X_RF[1] - X_FWD_REF, 3)        # extra length compared with the two-bank ship


configure(2)


def _mid(fr):
    return (fr[0] + fr[1]) / 2


def _equip_frames():
    """Ring frames that carry equipment: the mid frames, or the aft frame of a single bank (its forward
    frame has the thruster pods)."""
    return MID_FRAMES if MID_FRAMES else [X_R1]


def _up(f, ph):
    """Turn a radial frame round when its glyph-up direction would point toward ventral."""
    return f @ RZ(pi) if cos(ph) > 0 else f


def pd_laser_frames():
    xm = _mid(_equip_frames()[-1])            # the forward-most mid frame: shortest fibre run from the weapons module
    return [radial_frame(radians(a), xm, RIM_R + 0.05) for a in (45, 135, 225, 315)]


def dish_frames():
    xm = _mid(_equip_frames()[0])
    return [radial_frame(radians(75), xm, RIM_R + 0.05), radial_frame(radians(255), xm, RIM_R + 0.05)]


def fwd_pod_frames():
    xm = _mid(X_RF)
    return [radial_frame(radians(45 + 90 * i), xm, RIM_R) for i in range(4)]


# ------------------------------------------------------------------------------
def gored_dome(mb, cy, cz, x_base, h, r, sign, mat='mli_gold_dome', n_gores=12, sub=6, rings=12, pinch=0.085):
    """Tank end under a gored insulation blanket: pulled in along each seam, puffed out between them."""
    idx = mb._slot(mat)
    nseg = n_gores * sub
    rows = []
    for i in range(rings):
        a = (pi / 2) * i / rings
        rr, xx = r * cos(a), h * sin(a)
        d = pinch * max(0.0, sin(pi * min(1.0, i / rings * 1.1))) ** 0.7
        row = []
        for j in range(nseg):
            th = 2 * pi * j / nseg
            g = abs(cos(n_gores * th / 2)) ** 0.5                  # 1 on a seam, 0 mid-gore
            rad = rr * (1.0 - d * g + 0.45 * d * (1 - g))
            row.append(mb.bm.verts.new(mb.M @ Vector((x_base + sign * xx, cy + rad * cos(th), cz + rad * sin(th)))))
        rows.append(row)
    pole = mb.bm.verts.new(mb.M @ Vector((x_base + sign * h * 0.985, cy, cz)))
    faces = []
    for A, B in zip(rows, rows[1:]):
        for j in range(nseg):
            j2 = (j + 1) % nseg
            faces.append(mb.bm.faces.new((A[j], A[j2], B[j2], B[j]) if sign > 0 else (A[j2], A[j], B[j], B[j2])))
    last = rows[-1]
    for j in range(nseg):
        j2 = (j + 1) % nseg
        faces.append(mb.bm.faces.new((last[j], last[j2], pole) if sign > 0 else (last[j2], last[j], pole)))
    for f in faces:
        f.material_index = idx
        f.smooth = True


def _tank(root, pt_deg, xa, xb, num):
    """One tank, pole to pole from xa to xb. pt_deg is its clock angle in the ring, or None for the
    centre tank of the bank."""
    mb = MB(f"RM_Tank_{num:02d}")
    centre = pt_deg is None
    pt = 0.0 if centre else radians(pt_deg)
    cy, cz = (0.0, 0.0) if centre else (RING_R * cos(pt), RING_R * sin(pt))
    c = Vector((0, cy, cz))
    b0, b1 = xa + DOME_H, xb - DOME_H                      # barrel
    rt = TR + 0.05 + 0.03 + 0.004                          # top of the shell plates
    mb.push(T(c))
    mb.lathe([(b0, TR), (b1, TR)], mat='mli_gold', segs=36)
    # white-painted stand-off shell in three courses (debris bumper and sun shade over the blanket)
    mb.curved_plates(b0 + 0.4, b1 - 0.4, TR + 0.05, 8, 3, mat='paint_white', thick=0.03, gap=0.03, arc_sub=5,
                     phase=pt + pi / 8)
    course = (b1 - b0 - 0.8) / 3
    for q in (1, 2):
        xj = b0 + 0.4 + q * course
        mb.ring(xj - 0.04, xj + 0.04, TR, TR + 0.095, mat='alu', segs=36)
    # end bands: the cradle rings that carry the tank, with a lip over the blanket edge
    for (xe, sg) in ((b0, 1), (b1, -1)):
        x0_, x1_ = sorted((xe - sg * 0.05, xe + sg * 0.4))
        mb.ring(x0_, x1_, TR - 0.02, TR + 0.09, mat='steel_satin', segs=36, chamfer=0.015)
        xl = xe - sg * 0.05
        mb.ring(xl - 0.025, xl + 0.025, TR - 0.04, TR + 0.12, mat='alu', segs=36)
        if not centre:
            for q in (-2, -1, 0, 1, 2):                    # latch blocks on the outward-facing arc only
                mb.push(radial_frame(pt + radians(27 * q), xe + sg * 0.17, TR + 0.09))
                mb.box((0.24, 0.15, 0.06), loc=(0, 0, 0.03), mat='alu')
                mb.cyl(0.02, 0.018, loc=(0.07, 0, 0.068), axis=Z, mat='steel', segs=6)
                mb.cyl(0.02, 0.018, loc=(-0.07, 0, 0.068), axis=Z, mat='steel', segs=6)
                mb.pop()
        for q in range(14):
            a = pt + 2 * pi * (q + 0.5) / 14
            mb.cyl(0.016, 0.014, loc=polar(TR + 0.095, a, xe + sg * 0.32), axis=polar(1.0, a), mat='steel', segs=6)
    if not centre:
        # markings on the face that looks outward
        xm = (b0 + b1) / 2
        psi = radians(LABEL_PSI[pt_deg])
        up = 1.0 if cos(psi) > 0 else -1.0                 # which way round the barrel is "up" for the lettering
        mb.text(f"RM / {num:02d}", 0.36, matrix=_up(radial_frame(psi + up * 0.11 / rt, xm, rt), psi),
                mat='stencil_black', bend=rt, bold=0.03)
        mb.text(f"{CLASS_WORD}   LH2   {_vol()} m3   20 K", 0.085,
                matrix=_up(radial_frame(psi - up * 0.2 / rt, xm, rt), psi), mat='stencil_black', bend=rt)
        # colour chips mark fill, vent and sensor stations for the servicing arm's cameras
        for (dx_, dpsi, sx_, sy_, m_) in ((-course - 0.9, 0.12, 0.3, 0.13, 'paint_orange'),
                                          (course + 0.7, 0.2, 0.14, 0.26, 'paint_red'),
                                          (course + 0.92, 0.2, 0.14, 0.26, 'paint_red'),
                                          (course * 0.5 + 1.0, -0.24, 0.26, 0.11, 'paint_orange')):
            mb.push(radial_frame(psi + up * dpsi, xm + dx_, rt - 0.002))
            mb.box((sx_, sy_, 0.008), mat=m_)
            mb.pop()
        # level-sensor slot and a small access door
        mb.push(radial_frame(psi + up * 0.36, xm - 1.6, rt - 0.004))
        mb.box((0.4, 0.12, 0.012), mat='alu')
        mb.box((0.32, 0.055, 0.016), mat='black_matte')
        mb.pop()
        mb.hatch(0.44, 0.32, matrix=radial_frame(psi - up * 0.4, xm + course + 0.9, rt - 0.012), mat='paint_white',
                 pitch=0.15)
    mb.pop()
    gored_dome(mb, cy, cz, b0, DOME_H, TR - 0.03, -1)
    gored_dome(mb, cy, cz, b1, DOME_H, TR - 0.03, +1)
    for (xp, sg) in ((xa, -1), (xb, 1)):                   # pole fittings
        mb.cyl(0.14, 0.2, loc=(xp + sg * 0.02, cy, cz), axis=X, mat='steel_satin', segs=18)
        mb.flange((xp - sg * 0.09, cy, cz), X, 0.09, n=8, t=0.03, lip=0.06)
    return mb.build(parent=root)


def single_tank(root, clock_deg, radius, xa, xb, num, class_word, label_deg=None, tank_r=None):
    """One library tank on its own, outside a cluster: axis at `radius` from the ship's axis at clock
    angle `clock_deg`, pole to pole from xa to xb (BANK_LEN apart for the standard 69 m3 tank).
    label_deg is the clock angle, round the tank, of its lettering (default: facing straight out).
    tank_r is the tank's own radius (default: the kit's 1.3 m; 1.6 m is the Sarissa's)."""
    global RING_R, CLASS_WORD, VOLUME_SCALE, TR, TANK_VOLUME
    saved = (RING_R, CLASS_WORD, VOLUME_SCALE, LABEL_PSI.get(clock_deg), TR, TANK_VOLUME)
    RING_R, CLASS_WORD, VOLUME_SCALE = radius, class_word.upper(), 1.0
    if tank_r is not None:
        TR, TANK_VOLUME = tank_r, tank_volume(tank_r / BASE_R["TR"])
    LABEL_PSI[clock_deg] = clock_deg if label_deg is None else label_deg
    try:
        return _tank(root, clock_deg, xa, xb, num)
    finally:
        RING_R, CLASS_WORD, VOLUME_SCALE = saved[:3]
        TR, TANK_VOLUME = saved[4:]
        if saved[3] is None:
            del LABEL_PSI[clock_deg]
        else:
            LABEL_PSI[clock_deg] = saved[3]


def _ring_frame(mb, xa, xb, r_in, tag):
    """Machined ring frame with spokes to a hub; the cage rails and tank cradles hang from these."""
    xm = (xa + xb) / 2
    mb.ring(xa, xb, r_in, RIM_R - 0.03, mat='alu', segs=96, chamfer=0.02)
    mb.curved_plates(xa + 0.02, xb - 0.02, RIM_R - 0.03, 24, 1, mat='paint_white', thick=0.03, gap=0.03, arc_sub=4,
                     bolts=0.06)
    for xf, sg in ((xa, -1), (xb, 1)):
        for j in range(24):                                # face ribs
            mb.push(radial_frame(2 * pi * (j + 0.5) / 24, xf + sg * 0.02, (r_in + RIM_R) / 2))
            mb.box((0.04, 0.06, RIM_R - r_in - 0.12), mat='alu')
            mb.pop()
        mb.bolt_circle(RIM_R - 0.13, 72, xf + sg * 0.012, r=0.018, h=0.02)
        mb.bolt_circle(r_in + 0.1, 48, xf + sg * 0.012, r=0.018, h=0.02)
    for pg in GAP_PHI:                                     # spokes
        mb.push(radial_frame(pg, xm, 0.0))
        zl = r_in - HUB_R
        mb.box((xb - xa - 0.08, 0.26, zl), loc=(0, 0, HUB_R + zl / 2), mat='panel_alu')
        for sy in (-1, 1):
            mb.box((xb - xa, 0.035, zl), loc=(0, sy * 0.15, HUB_R + zl / 2), mat='alu')
        for q in range(4):
            mb.cyl(0.1, 0.28, loc=(0, 0, HUB_R + zl * (q + 0.9) / 4.6), axis=Y, mat='paint_dark', segs=12)   # lightening holes
        mb.pop()
    mb.ring(xa - 0.02, xb + 0.02, 0.2, HUB_R + 0.12, mat='alu', segs=40, chamfer=0.02)
    for j in range(12):                                    # colour chips: clocking marks for the servicing arm
        a = radians(30 * j + 10)
        mb.push(radial_frame(a, xm, RIM_R + 0.002))
        mb.box((0.2, 0.3, 0.008), mat='paint_orange' if j % 3 else 'paint_red')
        mb.pop()
    for a_deg in (15, 165, 195, 345):
        a = radians(a_deg)
        mb.text(tag, 0.1, matrix=_up(radial_frame(a, xm, RIM_R + 0.004), a), mat='stencil_black', bend=RIM_R)


def _manifold(mb, x, r, x_pole, brackets_to=None, mat='kapton'):
    """Ring manifold joining the dome fittings of one bank end (six round the ring, one at the centre)."""
    mb.torus(RING_R, r, loc=(x, 0, 0), axis=X, mat=mat, seg_major=96, seg_minor=10)
    for pt in TANK_PHI:
        mb.tube([polar(RING_R, pt, x_pole), polar(RING_R, pt, x)], r * 0.9, mat=mat, segs=10)
        mb.push(radial_frame(pt + radians(10), x, RING_R))
        mb.box((0.15, 0.13, 0.18), mat='steel_satin')                        # isolation valve
        mb.cyl(0.045, 0.13, loc=(0, 0, 0.15), axis=Z, mat='anod_blue', segs=10)
        mb.pop()
    mb.tube([(x_pole, 0, 0), (x, 0, 0), polar(RING_R, GAP_PHI[2], x)], r * 0.9, mat=mat, segs=10, fillet=0.1)   # centre tank
    for j in range(12):
        a = radians(30 * j + 15)
        mb.push(radial_frame(a, x, RING_R))
        mb.box((0.1, 0.11, 0.18), mat='alu')
        if brackets_to is not None:
            mb.rod((0, 0, 0.0), (brackets_to - x, 0, 0.3), 0.03, mat='alu', segs=6)
        mb.pop()


# ------------------------------------------------------------------------------
def build(root):
    v1 = TANK_VOLUME * VOLUME_SCALE
    print(f"INFO tanks: {N_TANKS} x {v1:.1f} m3 = {N_TANKS * v1:.0f} m3, "
          f"{N_TANKS * v1 * 0.0708:.1f} t LH2, envelope radius {RIM_R * VOLUME_SCALE ** (1 / 3):.2f} m")
    mb = MB("TankCage_Adapter")
    # ---- aft adapter: spine corners fan out to the six cage rails ------------------------------
    xs = X_SPINE_FWD
    cr = SPINE_HALF * sqrt(2)
    for k in range(4):
        pc = radians(45 + 90 * k)
        mb.sphere(0.22, loc=polar(cr, pc, xs), mat='titanium', segs=14, rings=8)
        near = sorted(GAP_PHI, key=lambda g: abs((g - pc + pi) % (2 * pi) - pi))[:2]
        for pg in near:
            mb.strut(polar(cr, pc, xs), polar(RAIL_R, pg, X_R1[0] - 0.02), 0.1, mat='carbon', segs=12, fit_len=0.3)
        mb.strut(polar(cr, pc, xs), polar(HUB_R + 0.1, pc, X_R1[0] - 0.02), 0.06, mat='carbon', segs=10)
    # pressurant bottles clustered on the axis inside the adapter
    for k in range(6):
        ph = radians(60 * k + 30)
        cpt = polar(1.02, ph, 65.9)
        mb.sphere(0.44, loc=cpt, mat='carbon', segs=24, rings=14)
        mb.cyl(0.448, 0.06, loc=cpt, axis=polar(1.0, ph), mat='steel', segs=28)
        for sg in (-1, 1):
            mb.cyl(0.1, 0.16, loc=cpt + Vector((sg * 0.47, 0, 0)), axis=X, mat='steel', segs=12)
        mb.tube([cpt + Vector((0.55, 0, 0)), polar(1.02, ph, 66.5), polar(0.45, ph, 66.75)], 0.028, mat='steel',
                segs=6, fillet=0.1)
        f = T(cpt) @ RX(ph - pi / 2) @ T((0, 0, 0.447))
        mb.text("GHe  310 BAR", 0.055, matrix=_up(f, ph), mat='stencil_white', bend=0.447, wrap=0.447)
    mb.cyl(0.45, 0.3, loc=(66.82, 0, 0), axis=X, mat='paint_grey', segs=24)                # pressurant regulator pack
    mb.cylx(64.6, 66.67, 0.16, mat='alu', segs=16)
    for k in range(6):
        ph = radians(60 * k + 30)
        mb.rod(polar(0.16, ph, 65.9), polar(0.6, ph, 65.9), 0.035, mat='titanium', segs=6)
    # main feed: from the spine line down to the ventral rail, where it runs forward past both banks
    pv = GAP_PHI[4]
    mb.tube([(xs + 0.25, 0, 0.5), (xs + 0.9, 0, 0.2), polar(RAIL_R + 0.31, pv, X_R1[0] - 0.4) + Vector((0, -0.34, 0)),
             polar(RAIL_R + 0.27, pv, X_R1[1] + 0.2) + Vector((0, -0.34, 0))], 0.1, mat='kapton', segs=12, fillet=0.5)
    mb.valve(Vector((xs + 0.62, 0, 0.36)), Vector((0.9, 0, -0.42)), 0.1, act=Y)
    mb.build(parent=root)

    mb = MB("TankCage_Frames")
    nf = len(FRAMES)
    for i, fr in enumerate(FRAMES):
        tag = f"FRAME {i + 1}   " + (f"AFT BANK   7 x {_vol()} m3 LH2" if i == 0 else
                                     f"FWD BANK   7 x {_vol()} m3 LH2" if i == nf - 1 else "MID")
        _ring_frame(mb, fr[0], fr[1], min(FRAME_RIN, BULKHEAD_RIN) if (i == nf - 1 and BULKHEAD) else FRAME_RIN, tag)
    for i, bank in enumerate(BANKS):                       # centre-tank pole trunnions
        mb.cylx(FRAMES[i][1], bank[0], 0.12, mat='steel_satin', segs=14)
        mb.cylx(bank[1], FRAMES[i + 1][0], 0.12, mat='steel_satin', segs=14)
    mb.build(parent=root)

    mb = MB("TankCage_Rails")
    # ---- cage rails: these carry the thrust, and the propellant and pressurant lines ----------------
    x0, x1 = X_R1[1], X_RF[0]
    L, xm = x1 - x0, (x0 + x1) / 2
    ks = L / 29.95                                         # fitting counts scale with rail length (29.95 m with two banks)
    n_splice, n_cover, n_clip, n_clamp = round(9 * ks) + 1, round(11 * ks), round(14 * ks) + 1, round(20 * ks) + 1
    for k, pg in enumerate(GAP_PHI):
        dorsal = k in (1, 4)
        mb.push(radial_frame(pg, 0.0, RAIL_R))
        mb.box((L, 0.26, 0.32), loc=(xm, 0, 0), mat='panel_alu')
        for sz in (-1, 1):
            mb.box((L, 0.38, 0.032), loc=(xm, 0, sz * 0.17), mat='panel_alu')
        for q in range(n_splice):                          # splice and bracket blocks
            xq = x0 + 0.5 + q * (L - 1.0) / (n_splice - 1)
            mb.box((0.42, 0.3, 0.36), loc=(xq, 0, 0), mat='alu')
            mb.bolts_rect(0.32, 0.3, 3, 2, z=0.186, matrix=T((xq, 0, 0)))
        if dorsal:                                         # dorsal and ventral rails double as cable raceways
            nseg = n_cover
            sl = (L - 0.3) / nseg
            for q in range(nseg):
                xc_ = x0 + 0.15 + (q + 0.5) * sl
                mb.box((sl - 0.04, 0.48, 0.14), loc=(xc_, 0, 0.27), mat='paint_white')
                mb.bolts_rect(sl - 0.24, 0.38, 5, 2, z=0.34, matrix=T((xc_, 0, 0)))
            mb.tube([(x0 + 0.1, -0.34, 0.27), (x1 - 0.1, -0.34, 0.27)], 0.1 if k == 4 else 0.055, mat='kapton', segs=10)
            mb.tube([(x0 + 0.1, 0.33, 0.24), (x1 - 0.1, 0.33, 0.24)], 0.032, mat='copper', segs=8)
            for q in range(n_clip):
                xq = x0 + 0.5 + q * (L - 1.0) / (n_clip - 1)
                mb.box((0.08, 0.2, 0.08), loc=(xq, -0.3, 0.22), mat='alu')
        else:
            mb.tube([(x0 + 0.1, -0.07, 0.26), (x1 - 0.1, -0.07, 0.26)], 0.065, mat='kapton', segs=10)
            mb.tube([(x0 + 0.1, 0.1, 0.225), (x1 - 0.1, 0.1, 0.225)], 0.035, mat='steel_satin', segs=8)
            for q in range(n_clamp):
                xq = x0 + 0.35 + q * (L - 0.7) / (n_clamp - 1)
                mb.box((0.1, 0.34, 0.09), loc=(xq, 0, 0.26), mat='alu')
                mb.cyl(0.075, 0.055, loc=(xq, -0.07, 0.26), axis=X, mat='steel_satin', segs=12)
        mb.pop()
        # low-conductivity links from the rail to the cradle bands of the two neighbouring tanks
        for s_ in (-1, 1):
            pt = pg + s_ * radians(30)
            for (xa_b, xb_b) in BANKS:
                for xl in (xa_b + DOME_H + 0.17, xb_b - DOME_H - 0.17):
                    c = polar(RING_R, pt, xl)
                    pr = polar(RAIL_R - 0.05, pg, xl)
                    dv = (pr - c).normalized()
                    lug = c + dv * (TR + 0.1)
                    mb.rod(lug, pr - dv * 0.14, 0.04, mat='g10', segs=8)
                    mb.sphere(0.06, loc=lug, mat='steel', segs=10, rings=6)
                    mb.sphere(0.06, loc=pr - dv * 0.14, mat='steel', segs=10, rings=6)
    # bumper pads between each outer tank and the centre tank
    for pt in TANK_PHI:
        for (xa_b, xb_b) in BANKS:
            for xl in (xa_b + DOME_H + 0.17, xb_b - DOME_H - 0.17):
                mb.push(radial_frame(pt, xl, RING_R / 2))
                mb.box((0.28, 0.3, RING_R - 2 * (TR + 0.09)), mat='g10')
                mb.pop()
    mb.build(parent=root)

    # ---- the tanks ------------------------------------------------------------------------------------
    num = 1
    for (xa_b, xb_b) in reversed(BANKS):                   # numbered from the forward bank aft; the last of each seven is the centre tank
        for pt_deg in (0, 60, 120, 180, 240, 300, None):
            _tank(root, pt_deg, xa_b, xb_b, num)
            num += 1

    mb = MB("TankCage_Plumbing")
    # ---- manifolds: feed at the aft end of each bank, vent at the forward end -------------------------------
    feeds, vents = [], []
    for i, (xa_b, xb_b) in enumerate(BANKS):
        last = i == len(BANKS) - 1
        xf = xa_b - (0.13 if i == 0 else 0.2)
        xv = xb_b + (0.22 if last else 0.2)
        _manifold(mb, xf, 0.075, xa_b)
        _manifold(mb, xv, 0.055, xb_b, brackets_to=X_RF[0] if last else None)
        feeds.append(xf)
        vents.append(xv)
    for xman in feeds:                                     # feed risers out to the main line on the ventral rail
        mb.tube([polar(RING_R, GAP_PHI[4], xman), polar(RAIL_R + 0.1, GAP_PHI[4], xman)], 0.075, mat='kapton', segs=10)
        mb.valve(polar(3.2 * WIDTH, GAP_PHI[4], xman), polar(1.0, GAP_PHI[4]), 0.075, act=X)
    for xman in vents:                                     # vent risers out to the dorsal rail line
        mb.tube([polar(RING_R, GAP_PHI[1], xman), polar(RAIL_R + 0.1, GAP_PHI[1], xman)], 0.05, mat='kapton', segs=8)

    # ---- equipment on the mid frames ----------------------------------------------------------------------
    # laser directors on the forward-most mid frame, dishes on the aft-most; with two banks that is the same frame
    eq = _equip_frames()
    pads = [(a, _mid(eq[-1])) for a in (45, 135, 225, 315)] + [(a, _mid(eq[0])) for a in (75, 255)]
    for a_deg, xp in pads:                                 # mounting pads for the laser directors and dishes
        mb.push(radial_frame(radians(a_deg), xp, RIM_R))
        mb.box((1.15, 1.15, 0.05), loc=(0, 0, 0.025), mat='alu')
        mb.bolts_rect(1.05, 1.05, 4, 4, z=0.05)
        for sx in (-0.5, 0.5):
            mb.rod((sx, 0, 0.0), (sx * 0.4, 0, -0.5), 0.03, mat='titanium', segs=6)
        mb.pop()
    for fr in eq:
        xm2 = _mid(fr)
        for a_deg in (0, 180):                             # zero-boil-off cryocoolers with their own radiators, a pair per mid frame
            mb.push(radial_frame(radians(a_deg), xm2, RIM_R))
            mb.box((2.6, 1.4, 0.06), loc=(0, 0, 0.03), mat='alu')
            mb.equip((1.6, 1.0, 0.3), loc=(0.35, 0, 0.21), mat='mli_fine', feet=False, conn=3)
            for sy in (-0.3, 0.3):
                mb.cyl(0.2, 0.8, loc=(-0.8, sy, 0.27), axis=X, mat='steel_satin', segs=16)
                mb.flange((-0.39, sy, 0.27), X, 0.2, n=10, t=0.03, lip=0.04)
            mb.box((2.6, 1.9, 0.04), loc=(0.0, 0, 0.6), mat='rad_white')
            for sx in (-1.15, 0.0, 1.15):
                for sy in (-0.8, 0.8):
                    mb.cyl(0.03, 0.54, loc=(sx, sy, 0.33), axis=Z, mat='alu', segs=6)
            mb.text("CRYOCOOLER   20 K", 0.1, matrix=T((0, 0, 0.622)) @ (RZ(pi) if a_deg == 0 else Matrix.Identity(4)),
                    mat='stencil_black')
            mb.tube([(0.35, 0.5, 0.21), (0.35, 0.9, 0.1), (0.35, 0.9, -0.5)], 0.03, mat='kapton', segs=6, fillet=0.1)
            mb.pop()
        for a_deg in (105, 285):                           # non-propulsive vent tees
            mb.push(radial_frame(radians(a_deg), xm2, RIM_R))
            mb.flange((0, 0, 0.03), Z, 0.05, n=6, t=0.03, lip=0.04)
            mb.cyl(0.05, 0.6, loc=(0, 0, 0.33), axis=Z, mat='steel_satin', segs=10)
            mb.tube([(-0.32, 0, 0.63), (0.32, 0, 0.63)], 0.05, mat='steel_satin', segs=10)
            mb.cyl(0.05, 0.12, loc=(0.38, 0, 0.63), axis=X, mat='steel', segs=12, r2=0.085)
            mb.cyl(0.05, 0.12, loc=(-0.38, 0, 0.63), axis=-X, mat='steel', segs=12, r2=0.085)
            mb.pop()
    mb.push(radial_frame(radians(120), _mid(eq[0]), RIM_R))        # fill / drain umbilical
    mb.box((0.44, 0.9, 0.16), loc=(0, 0, 0.08), mat='paint_grey')
    for sy in (-0.22, 0.22):
        mb.cyl(0.13, 0.14, loc=(0, sy, 0.2), axis=Z, mat='steel_satin', segs=18)
        mb.cyl(0.115, 0.04, loc=(0, sy, 0.29), axis=Z, mat='anod_red', segs=18)
    mb.pop()
    # grapple fixtures on the side rails at the middle of each bank, stern lights on the aft frame
    for pg in (GAP_PHI[0], GAP_PHI[2], GAP_PHI[3], GAP_PHI[5]):
        for i, (xa_b, xb_b) in enumerate(BANKS):
            xg = (xa_b + xb_b) / 2 - (0.05 if i == 0 else 0.0)
            mb.grapple(radial_frame(pg, xg, RAIL_R + 0.19))
    for a_deg in (60, 240):
        mb.light(radial_frame(radians(a_deg), (X_R1[0] + X_R1[1]) / 2, RIM_R + 0.01), mat='light_white')
    return mb.build(parent=root)


class TankCluster(Part):
    """Reaction-mass section: liquid-hydrogen tanks in banks of seven inside a cage of six rails.

    banks: number of banks (2 on the standard reference ship, 3 on the long-range one); each adds 15.45 m.
    width: radial scale of the cluster. 1 is the slim 8.7 m cage of 2.6 m tanks; the Sarissa uses 1.6 / 1.3
    (3.2 m tanks, 10.7 m cage). Lengths do not change, so a wider cluster holds width ** 2 as much.
    bulkhead: the forward frame closes in to 3.5 m radius to meet a 7 m module. False leaves it an open
    frame like the others, for a ship that joins something else to the rail ends.
    One bank works too: the equipment that sits on the mid frames moves to the aft frame.
    Publishes the mounts PDLaser_1..4 (forward-most mid frame), CommDish_Dorsal and CommDish_Ventral
    (aft-most mid frame) and ThrusterPod_Fwd1..4 (forward frame). Its aft adapter picks up the four
    corners of a spine truss.

    One per ship: the layout is module state (configure), shared with the frames it publishes."""
    NAME = "Tanks"
    X0 = X_SPINE_FWD
    NOTES = [
        [r"^RM_Tank_(\d+)", "Reaction-mass tank RM / %s", "69 m³ of liquid hydrogen at 20 K, 2.6 m across"],
        [r"^TankCage_Frames", "Tank cage ring frame", "Carries the rails and tank cradles; mid frames mount the laser directors and dishes"],
        [r"^TankCage_Rails", "Tank cage rail", "Six rails carry the thrust past the tanks, with propellant lines and cable raceways"],
        [r"^TankCage_Plumbing", "Tank plumbing", "Feed and vent ring manifolds, cryocoolers, vent tees and the fill umbilical"],
        [r"^TankCage_Adapter", "Tank section adapter", "Spine-to-cage struts, helium pressurant bottles and the main feed valve"],
    ]

    def __init__(self, banks=2, width=1.0, bulkhead=True, **kw):
        super().__init__(**kw)
        self.banks = banks
        self.width = width
        self.bulkhead = bulkhead
        configure(banks, width, bulkhead)
        self.LENGTH = X_RF[1] - X_SPINE_FWD
        self.n_tanks = N_TANKS
        self.volume = N_TANKS * TANK_VOLUME * self.scale ** 3      # m3
        self.hydrogen_t = self.volume * 0.0708            # tonnes of liquid hydrogen
        self.extra_length = DX                            # compared with two banks
        self.NOTES = [list(n) for n in self.NOTES]
        self.NOTES[0][2] = (f"{TANK_VOLUME * self.scale ** 3:.0f} m³ of liquid hydrogen at 20 K, "
                            f"{2 * TR * self.scale:.1f} m across")

    def build(self, ship, mount):
        global CLASS_WORD, VOLUME_SCALE
        configure(self.banks, self.width, self.bulkhead)
        CLASS_WORD = ship.class_word.upper()
        VOLUME_SCALE = self.scale ** 3
        build(mount)
        for i, f in enumerate(pd_laser_frames()):
            ship.mounts[f"PDLaser_{i + 1}"] = self.frame(f)
        dorsal, ventral = dish_frames()
        ship.mounts["CommDish_Dorsal"] = self.frame(dorsal)
        ship.mounts["CommDish_Ventral"] = self.frame(ventral)
        for i, f in enumerate(fwd_pod_frames()):
            ship.mounts[f"ThrusterPod_Fwd{i + 1}"] = self.frame(f)
        # stations of the mid ring frames, aft to forward, in ship coordinates (for cameras and views)
        self.mid_frames = [self.station(_mid(fr)) for fr in MID_FRAMES]
        ship.must_shadow("tank cage rim", self.station(X_R1[0]), RIM_R * self.scale)
