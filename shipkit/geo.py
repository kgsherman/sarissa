"""Mesh toolkit: a thin layer over bmesh for building hard-surface parts from code.

Conventions: ship long axis is +X (nose at +X), radiator plane is XY, dorsal is +Z.
Angles `phi` are measured in the YZ plane from +Y toward +Z.
"""
import bpy
import bmesh
import math
from math import pi, sin, cos, radians
from mathutils import Matrix, Vector

from . import mats

NAME_TAG = ""      # appended to the name of every object made while it is set (see Ship.add)


def tagged(name):
    """The name an object gets right now: `name`, plus the tag of the part being built if it has one."""
    return name + NAME_TAG


X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
Z = Vector((0, 0, 1))


def vec(v):
    return v if isinstance(v, Vector) else Vector(v)


def T(loc):
    return Matrix.Translation(vec(loc))


def RX(a):
    return Matrix.Rotation(a, 4, 'X')


def RY(a):
    return Matrix.Rotation(a, 4, 'Y')


def RZ(a):
    return Matrix.Rotation(a, 4, 'Z')


def S(sx, sy=None, sz=None):
    if sy is None:
        sy = sz = sx
    return Matrix.Diagonal((sx, sy, sz, 1.0))


def align_z(direction):
    """Rotation taking +Z onto `direction`."""
    d = vec(direction).normalized()
    return Z.rotation_difference(d).to_matrix().to_4x4()


def polar(r, phi, x=0.0):
    return Vector((x, r * cos(phi), r * sin(phi)))


def radial_frame(phi, x=0.0, r=0.0):
    """Frame whose +Z is radially outward at angle phi, +X is ship +X, origin at radius r."""
    return T(polar(r, phi, x)) @ RX(phi - pi / 2)


def fillet_path(pts, radius, n=5):
    """Round the corners of a polyline."""
    pts = [vec(p) for p in pts]
    if len(pts) < 3 or radius <= 0:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        d1 = (p1 - p0)
        d2 = (p2 - p1)
        l1, l2 = d1.length, d2.length
        if l1 < 1e-6 or l2 < 1e-6:
            out.append(p1)
            continue
        d1 /= l1
        d2 /= l2
        ang = d1.angle(d2)
        if ang < 1e-3:
            out.append(p1)
            continue
        t = min(radius * math.tan(ang / 2), l1 * 0.45, l2 * 0.45)
        a = p1 - d1 * t
        b = p1 + d2 * t
        for k in range(n + 1):
            u = k / n
            out.append((1 - u) ** 2 * a + 2 * (1 - u) * u * p1 + u ** 2 * b)
    out.append(pts[-1])
    return out


_text_cache = {}


def _text_mesh(text, size, bold=0.012, align='CENTER', extrude=0.0015):
    key = (text, round(size, 4), bold, align)
    if key in _text_cache:
        return _text_cache[key]
    cu = bpy.data.curves.new("txt", 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.offset = bold * size
    cu.resolution_u = 2
    tmp = bpy.data.objects.new("tmp_txt", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    data = ([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)
    _text_cache[key] = data
    return data


class MB:
    """Accumulates primitives into one mesh. Each primitive is its own island."""

    def __init__(self, name):
        self.name = tagged(name)
        self.bm = bmesh.new()
        self.mats = []
        self.stack = [Matrix.Identity(4)]

    # -- transform stack -------------------------------------------------
    @property
    def M(self):
        return self.stack[-1]

    def push(self, m):
        self.stack.append(self.stack[-1] @ m)
        return self

    def pop(self):
        self.stack.pop()
        return self

    # -- internals -------------------------------------------------------
    def _slot(self, mat):
        m = mats.M(mat) if isinstance(mat, str) else mat
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _finish(self, verts, mat):
        idx = self._slot(mat)
        faces = set()
        for v in verts:
            faces.update(v.link_faces)
        for f in faces:
            f.material_index = idx
            f.smooth = True
        return faces

    def _faces(self, faces, mat):
        idx = self._slot(mat)
        for f in faces:
            f.material_index = idx
            f.smooth = True

    # -- primitives ------------------------------------------------------
    def box(self, size, loc=(0, 0, 0), mat='paint_white', rot=None):
        m = self.M @ T(loc)
        if rot is not None:
            m = m @ rot
        m = m @ S(size[0], size[1], size[2])
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        return self._finish(r['verts'], mat)

    def cyl(self, r, depth, loc=(0, 0, 0), axis=X, mat='paint_white', segs=24, r2=None, caps=True):
        """Cylinder / cone centred at loc, axis along `axis`. r at the -axis end, r2 at +axis end."""
        m = self.M @ T(loc) @ align_z(axis)
        res = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=segs,
                                    radius1=r, radius2=r if r2 is None else r2, depth=depth, matrix=m)
        return self._finish(res['verts'], mat)

    def cylx(self, x0, x1, r, y=0.0, z=0.0, **kw):
        return self.cyl(r, abs(x1 - x0), loc=((x0 + x1) / 2, y, z), axis=X if x1 >= x0 else -X, **kw)

    def rod(self, p0, p1, r, mat='carbon', segs=10, r2=None, caps=True):
        p0, p1 = vec(p0), vec(p1)
        d = p1 - p0
        if d.length < 1e-6:
            return set()
        return self.cyl(r, d.length, loc=(p0 + p1) / 2, axis=d, mat=mat, segs=segs, r2=r2, caps=caps)

    def sphere(self, r, loc=(0, 0, 0), mat='paint_white', segs=32, rings=16, scale=None, axis=None):
        m = self.M @ T(loc)
        if axis is not None:
            m = m @ align_z(axis)
        if scale is not None:
            m = m @ S(*scale)
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=r, matrix=m)
        return self._finish(res['verts'], mat)

    def torus(self, R, r, loc=(0, 0, 0), axis=X, mat='steel', seg_major=64, seg_minor=12,
              minor_range=None, squash=1.0):
        """Torus with its hole along `axis`. minor_range=(b0, b1) radians builds only part of the tube
        section (0 = outward, pi = facing the axis)."""
        m = self.M @ T(loc) @ align_z(axis)
        if minor_range is None:
            bs = [2 * pi * j / seg_minor for j in range(seg_minor)]
            closed = True
        else:
            b0, b1 = minor_range
            bs = [b0 + (b1 - b0) * j / seg_minor for j in range(seg_minor + 1)]
            closed = False
        grid = []
        for i in range(seg_major):
            a = 2 * pi * i / seg_major
            row = []
            for b in bs:
                rr = R + r * cos(b)
                row.append(self.bm.verts.new(m @ Vector((rr * cos(a), rr * sin(a), r * sin(b) * squash))))
            grid.append(row)
        faces = []
        nb = len(bs)
        for i in range(seg_major):
            i2 = (i + 1) % seg_major
            for j in range(nb if closed else nb - 1):
                j2 = (j + 1) % nb
                faces.append(self.bm.faces.new((grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2])))
        self._faces(faces, mat)
        return faces

    def lathe(self, profile, mat='paint_white', segs=48, close=False, phase=0.0, matrix=None,
              arc=None, flip=False):
        """Revolve (x, r) profile about the local X axis. Normals face outward when the profile runs
        toward +x (or clockwise for a closed section). `arc`=(phi0, phi1) makes a partial sweep."""
        m = self.M if matrix is None else self.M @ matrix
        if arc is None:
            angs = [phase + 2 * pi * k / segs for k in range(segs)]
            wrap = True
        else:
            angs = [arc[0] + (arc[1] - arc[0]) * k / segs for k in range(segs + 1)]
            wrap = False
        rings = []
        for (x, r) in profile:
            if r <= 1e-7:
                rings.append([self.bm.verts.new(m @ Vector((x, 0, 0)))])
            else:
                rings.append([self.bm.verts.new(m @ Vector((x, r * cos(a), r * sin(a)))) for a in angs])
        pairs = list(zip(rings, rings[1:]))
        if close:
            pairs.append((rings[-1], rings[0]))
        faces = []
        n = len(angs)
        for A, B in pairs:
            if len(A) == 1 and len(B) == 1:
                continue
            for k in range(n if wrap else n - 1):
                k2 = (k + 1) % n
                if len(A) == 1:
                    vs = (A[0], B[k2], B[k])
                elif len(B) == 1:
                    vs = (A[k], A[k2], B[0])
                else:
                    vs = (A[k], A[k2], B[k2], B[k])
                if flip:
                    vs = tuple(reversed(vs))
                faces.append(self.bm.faces.new(vs))
        self._faces(faces, mat)
        return faces

    def ring(self, x0, x1, r_in, r_out, mat='steel', segs=48, chamfer=0.0, phase=0.0, matrix=None):
        """Rectangular-section ring about local X."""
        c = min(chamfer, (r_out - r_in) * 0.45, abs(x1 - x0) * 0.45)
        if c > 0:
            prof = [(x0, r_in), (x0, r_out - c), (x0 + c, r_out), (x1 - c, r_out), (x1, r_out - c), (x1, r_in)]
        else:
            prof = [(x0, r_in), (x0, r_out), (x1, r_out), (x1, r_in)]
        return self.lathe(prof, mat=mat, segs=segs, close=True, phase=phase, matrix=matrix)

    def prism(self, pts2d, depth, matrix=None, mat='paint_white'):
        """Extrude a 2D polygon (local XY, counter-clockwise) symmetrically by `depth` along local Z."""
        m = self.M if matrix is None else self.M @ matrix
        lo = [self.bm.verts.new(m @ Vector((p[0], p[1], -depth / 2))) for p in pts2d]
        hi = [self.bm.verts.new(m @ Vector((p[0], p[1], depth / 2))) for p in pts2d]
        faces = [self.bm.faces.new(hi), self.bm.faces.new(list(reversed(lo)))]
        n = len(pts2d)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
        self._faces(faces, mat)
        return faces

    def tube(self, pts, r, mat='steel', segs=10, fillet=0.0, fillet_n=5, caps=True):
        """Pipe swept along a polyline."""
        pts = fillet_path(pts, fillet, fillet_n) if fillet > 0 else [vec(p) for p in pts]
        # drop duplicates
        clean = [pts[0]]
        for p in pts[1:]:
            if (p - clean[-1]).length > 1e-5:
                clean.append(p)
        pts = clean
        if len(pts) < 2:
            return []
        tans = []
        for i in range(len(pts)):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == len(pts) - 1:
                t = pts[-1] - pts[-2]
            else:
                t = (pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()
                if t.length < 1e-6:
                    t = pts[i + 1] - pts[i]
            tans.append(t.normalized())
        t0 = tans[0]
        ref = Z if abs(t0.dot(Z)) < 0.9 else X
        nrm = t0.cross(ref).normalized()
        rings = []
        prev_t = t0
        for p, t in zip(pts, tans):
            q = prev_t.rotation_difference(t)
            nrm = (q @ nrm).normalized()
            nrm = (nrm - t * nrm.dot(t)).normalized()
            b = t.cross(nrm)
            rings.append([self.bm.verts.new(self.M @ (p + r * (cos(2 * pi * k / segs) * nrm + sin(2 * pi * k / segs) * b)))
                          for k in range(segs)])
            prev_t = t
        faces = []
        for A, B in zip(rings, rings[1:]):
            for k in range(segs):
                k2 = (k + 1) % segs
                faces.append(self.bm.faces.new((A[k], A[k2], B[k2], B[k])))
        if caps:
            faces.append(self.bm.faces.new(list(reversed(rings[0]))))
            faces.append(self.bm.faces.new(rings[-1]))
        self._faces(faces, mat)
        return faces

    def quad(self, a, b, c, d, mat='paint_white'):
        vs = [self.bm.verts.new(self.M @ vec(p)) for p in (a, b, c, d)]
        f = self.bm.faces.new(vs)
        self._faces([f], mat)
        return [f]

    # -- compound helpers --------------------------------------------------
    def bolt_circle(self, R, n, x, r=0.02, h=0.03, mat='steel', phase=0.0, axis=X, segs=6):
        """Ring of bolt heads lying in the plane x=const, heads pointing along axis."""
        for k in range(n):
            a = phase + 2 * pi * k / n
            self.cyl(r, h, loc=(x, R * cos(a), R * sin(a)), axis=axis, mat=mat, segs=segs)

    def plates_on_quad(self, origin, u, v, nu, nv, gap=0.03, thick=0.03, lift=0.0, mat='panel_alu',
                       exclude=None, taper=None, bolts=None, bolt_pitch=0.5):
        """Grid of separate thin plates covering the parallelogram origin + s*u + t*v (s, t in 0..1).
        Normal is u x v. exclude: list of (s0, s1, t0, t1) rectangles in 0..1 space to leave open.
        taper: (v_scale_at_s0, v_scale_at_s1) narrows the v extent symmetrically along u (trapezoid).
        bolts: edge inset in metres; fasteners are laid along every plate edge at about bolt_pitch."""
        origin, u, v = vec(origin), vec(u), vec(v)
        n = u.cross(v).normalized()
        ul, vl = u.length, v.length
        gs, gt = gap / ul / 2, gap / vl / 2

        def P(s, t):
            if taper is not None:
                k = taper[0] + (taper[1] - taper[0]) * s
                t = 0.5 + (t - 0.5) * k
            return origin + u * s + v * t

        for i in range(nu):
            for j in range(nv):
                s0, s1 = i / nu + gs, (i + 1) / nu - gs
                t0, t1 = j / nv + gt, (j + 1) / nv - gt
                if exclude and any(not (s1 <= e[0] or s0 >= e[1] or t1 <= e[2] or t0 >= e[3]) for e in exclude):
                    continue
                base = [P(s0, t0), P(s1, t0), P(s1, t1), P(s0, t1)]
                lo = [self.bm.verts.new(self.M @ (p + n * lift)) for p in base]
                hi = [self.bm.verts.new(self.M @ (p + n * (lift + thick))) for p in base]
                faces = [self.bm.faces.new(hi), self.bm.faces.new(list(reversed(lo)))]
                for a in range(4):
                    b = (a + 1) % 4
                    faces.append(self.bm.faces.new((lo[a], lo[b], hi[b], hi[a])))
                self._faces(faces, mat)
                if bolts:
                    bs, bt = bolts / ul, bolts / vl
                    ks = 1.0 if taper is None else taper[0] + (taper[1] - taper[0]) * (s0 + s1) / 2
                    nbu = max(2, int(round((s1 - s0) * ul / bolt_pitch)) + 1)
                    nbv = max(2, int(round((t1 - t0) * vl * ks / bolt_pitch)) + 1)
                    pts = []
                    for a in range(nbu):
                        ss = s0 + bs + (s1 - s0 - 2 * bs) * a / (nbu - 1)
                        pts += [(ss, t0 + bt), (ss, t1 - bt)]
                    for b in range(1, nbv - 1):
                        tt = t0 + bt + (t1 - t0 - 2 * bt) * b / (nbv - 1)
                        pts += [(s0 + bs, tt), (s1 - bs, tt)]
                    for (ss, tt) in pts:
                        self.cyl(0.016, 0.014, loc=P(ss, tt) + n * (lift + thick + 0.004), axis=n, mat='steel', segs=6)

    def curved_plates(self, x0, x1, R, n_around, n_along, gap=0.03, thick=0.03, mat='panel_alu',
                      arc_sub=4, phase=0.0, phi_range=None, r1=None, bolts=0.07, bolt_pitch=0.6):
        """Curved plates on a cylinder (or cone if r1 given) about X. Each plate is its own island,
        fastened round its edge."""
        r1 = R if r1 is None else r1
        ph0, ph1 = (phase, phase + 2 * pi) if phi_range is None else phi_range
        dphi = (ph1 - ph0) / n_around
        dx = (x1 - x0) / n_along
        for i in range(n_along):
            xa = x0 + i * dx + gap / 2
            xb = x0 + (i + 1) * dx - gap / 2
            ra = R + (r1 - R) * (xa - x0) / (x1 - x0)
            rb = R + (r1 - R) * (xb - x0) / (x1 - x0)
            for j in range(n_around):
                ga = gap / 2 / max(ra, 1e-3)
                a0 = ph0 + j * dphi + ga
                a1 = ph0 + (j + 1) * dphi - ga
                angs = [a0 + (a1 - a0) * k / arc_sub for k in range(arc_sub + 1)]
                lo_a = [self.bm.verts.new(self.M @ polar(ra, a, xa)) for a in angs]
                lo_b = [self.bm.verts.new(self.M @ polar(rb, a, xb)) for a in angs]
                hi_a = [self.bm.verts.new(self.M @ polar(ra + thick, a, xa)) for a in angs]
                hi_b = [self.bm.verts.new(self.M @ polar(rb + thick, a, xb)) for a in angs]
                faces = []
                for k in range(arc_sub):
                    faces.append(self.bm.faces.new((hi_a[k], hi_a[k + 1], hi_b[k + 1], hi_b[k])))
                    faces.append(self.bm.faces.new((lo_a[k + 1], lo_a[k], lo_b[k], lo_b[k + 1])))
                    faces.append(self.bm.faces.new((lo_a[k], lo_a[k + 1], hi_a[k + 1], hi_a[k])))
                    faces.append(self.bm.faces.new((lo_b[k + 1], lo_b[k], hi_b[k], hi_b[k + 1])))
                faces.append(self.bm.faces.new((lo_a[0], hi_a[0], hi_b[0], lo_b[0])))
                faces.append(self.bm.faces.new((hi_a[-1], lo_a[-1], lo_b[-1], hi_b[-1])))
                self._faces(faces, mat)
                if bolts and (xb - xa) > 3 * bolts:
                    rm = (ra + rb) / 2
                    da = bolts / max(rm, 1e-3)
                    nbx = max(2, int(round((xb - xa) / bolt_pitch)) + 1)
                    nba = max(2, int(round((a1 - a0) * rm / bolt_pitch)) + 1)
                    pts = []
                    for q in range(nbx):
                        xx = xa + bolts + (xb - xa - 2 * bolts) * q / (nbx - 1)
                        pts += [(xx, a0 + da), (xx, a1 - da)]
                    for q in range(1, nba - 1):
                        aa = a0 + da + (a1 - a0 - 2 * da) * q / (nba - 1)
                        pts += [(xa + bolts, aa), (xb - bolts, aa)]
                    for (xx, aa) in pts:
                        rr = R + (r1 - R) * (xx - x0) / (x1 - x0) + thick
                        self.cyl(0.016, 0.014, loc=polar(rr + 0.004, aa, xx), axis=polar(1.0, aa), mat='steel', segs=6)

    def sphere_patches(self, R, n_lon, bands, gap=0.02, thick=0.03, mat='paint_white', sub=4, matrix=None):
        """Panelled sphere: separate curved plates. Pole axis is local +X. bands: list of (theta0, theta1)
        polar-angle ranges in radians measured from +X."""
        m = self.M if matrix is None else self.M @ matrix

        def pt(rad, th, ph):
            return m @ Vector((rad * cos(th), rad * sin(th) * cos(ph), rad * sin(th) * sin(ph)))

        for (t0, t1) in bands:
            g_t = gap / 2 / R
            ta, tb = t0 + g_t, t1 - g_t
            for j in range(n_lon):
                rmid = max(R * sin((ta + tb) / 2), 0.05)
                g_p = gap / 2 / rmid
                p0 = 2 * pi * j / n_lon + g_p
                p1 = 2 * pi * (j + 1) / n_lon - g_p
                lo = [[self.bm.verts.new(pt(R, ta + (tb - ta) * a / sub, p0 + (p1 - p0) * b / sub))
                       for b in range(sub + 1)] for a in range(sub + 1)]
                hi = [[self.bm.verts.new(pt(R + thick, ta + (tb - ta) * a / sub, p0 + (p1 - p0) * b / sub))
                       for b in range(sub + 1)] for a in range(sub + 1)]
                faces = []
                for a in range(sub):
                    for b in range(sub):
                        faces.append(self.bm.faces.new((hi[a][b], hi[a + 1][b], hi[a + 1][b + 1], hi[a][b + 1])))
                        faces.append(self.bm.faces.new((lo[a][b + 1], lo[a + 1][b + 1], lo[a + 1][b], lo[a][b])))
                for a in range(sub):
                    faces.append(self.bm.faces.new((lo[a][0], lo[a + 1][0], hi[a + 1][0], hi[a][0])))
                    faces.append(self.bm.faces.new((lo[a + 1][sub], lo[a][sub], hi[a][sub], hi[a + 1][sub])))
                for b in range(sub):
                    faces.append(self.bm.faces.new((lo[0][b + 1], lo[0][b], hi[0][b], hi[0][b + 1])))
                    faces.append(self.bm.faces.new((lo[sub][b], lo[sub][b + 1], hi[sub][b + 1], hi[sub][b])))
                self._faces(faces, mat)
                for (tt, pp) in ((ta, p0), (ta, p1), (tb, p0), (tb, p1)):
                    tq = tt + (0.07 / R if tt == ta else -0.07 / R)
                    pq = pp + (0.07 / rmid if pp == p0 else -0.07 / rmid)
                    nrm = Vector((cos(tq), sin(tq) * cos(pq), sin(tq) * sin(pq)))
                    self.cyl(0.016, 0.014, loc=(Matrix.Identity(4) if matrix is None else matrix) @ (nrm * (R + thick + 0.004)),
                             axis=(Matrix.Identity(3) if matrix is None else matrix.to_3x3()) @ nrm, mat='steel', segs=6)

    def truss_square(self, x0, x1, half, bays, r_long=0.075, r_batten=0.05, r_diag=0.038,
                     mat='carbon', node_mat='titanium'):
        """Square-section truss along X with longerons at (+-half, +-half): composite tubes with metal
        end fittings, splice sleeves and gusset plates at every node."""
        corners = [(half, half), (-half, half), (-half, -half), (half, -half)]
        dx = (x1 - x0) / bays
        for (cy, cz) in corners:
            self.rod((x0, cy, cz), (x1, cy, cz), r_long, mat=mat, segs=12)
        for i in range(bays + 1):
            x = x0 + i * dx
            for k in range(4):
                a, b = corners[k], corners[(k + 1) % 4]
                self.strut((x, a[0], a[1]), (x, b[0], b[1]), r_batten, mat=mat, fit=node_mat, segs=8)
            for (cy, cz) in corners:
                self.cyl(r_long + 0.022, 0.34, loc=(x, cy, cz), axis=X, mat=node_mat, segs=12)
                sy, sz = (1 if cy > 0 else -1), (1 if cz > 0 else -1)
                self.box((0.3, 0.2, 0.014), loc=(x, cy - sy * 0.11, cz), mat=node_mat)
                self.box((0.3, 0.014, 0.2), loc=(x, cy, cz - sz * 0.11), mat=node_mat)
        for i in range(bays):
            xa, xb = x0 + i * dx, x0 + (i + 1) * dx
            for k in range(4):
                a, b = corners[k], corners[(k + 1) % 4]
                if (i + k) % 2 == 0:
                    self.strut((xa, a[0], a[1]), (xb, b[0], b[1]), r_diag, mat=mat, fit=node_mat, segs=8)
                else:
                    self.strut((xa, b[0], b[1]), (xb, a[0], a[1]), r_diag, mat=mat, fit=node_mat, segs=8)

    # -- detail helpers -----------------------------------------------------
    def strut(self, p0, p1, r, mat='carbon', fit='titanium', segs=10, fit_len=None):
        """Tube strut with tapered metal end fittings."""
        p0, p1 = vec(p0), vec(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-5:
            return
        u = d / L
        fl = fit_len if fit_len else min(0.2, L * 0.16)
        self.rod(p0 + u * fl, p1 - u * fl, r, mat=mat, segs=segs)
        for a, sg in ((p0, 1.0), (p1, -1.0)):
            ax = u * sg
            self.cyl(r * 0.75, fl * 0.55, loc=a + ax * fl * 0.275, axis=ax, mat=fit, segs=segs, r2=r * 1.3)
            self.cyl(r * 1.3, fl * 0.6, loc=a + ax * fl * 0.85, axis=ax, mat=fit, segs=segs)

    def flange(self, p, axis, r, mat='steel', n=8, t=0.05, lip=0.06):
        """Bolted pipe flange centred on p."""
        p = vec(p)
        m = T(p) @ align_z(axis)
        self.cyl(r + lip, t, loc=p, axis=axis, mat=mat, segs=max(16, 2 * n))
        rb = r + lip * 0.55
        for k in range(n):
            a = 2 * pi * k / n
            self.cyl(max(0.009, lip * 0.16), t + 0.03, loc=m @ Vector((rb * cos(a), rb * sin(a), 0)), axis=axis,
                     mat=mat, segs=6)

    def bellows(self, p0, p1, r, mat='steel', pitch=0.07):
        p0, p1 = vec(p0), vec(p1)
        d = p1 - p0
        n = max(3, int(d.length / pitch))
        for k in range(n):
            self.torus(r + 0.012, 0.028, loc=p0 + d * ((k + 0.5) / n), axis=d, mat=mat, seg_major=18, seg_minor=6)

    def bands(self, p0, p1, r, n, mat='steel', w=0.04, t=0.012):
        """Strap bands round a straight pipe run."""
        p0, p1 = vec(p0), vec(p1)
        d = p1 - p0
        for k in range(n):
            self.cyl(r + t, w, loc=p0 + d * ((k + 0.5) / n), axis=d, mat=mat, segs=18)

    def valve(self, p, axis, r, act=Z, mat='steel_satin', act_mat='paint_grey'):
        """In-line valve with flanges and an actuator can standing off along `act`."""
        p = vec(p)
        ax = vec(axis).normalized()
        ac = vec(act).normalized()
        self.cyl(r * 1.45, r * 2.4, loc=p, axis=ax, mat=mat, segs=18)
        self.flange(p - ax * r * 1.35, ax, r, n=8, t=r * 0.3, lip=r * 0.55)
        self.flange(p + ax * r * 1.35, ax, r, n=8, t=r * 0.3, lip=r * 0.55)
        self.cyl(r * 0.6, r * 1.2, loc=p + ac * r * 1.9, axis=ac, mat=mat, segs=12)
        self.cyl(r * 0.95, r * 2.2, loc=p + ac * r * 3.5, axis=ac, mat=act_mat, segs=16)
        self.cyl(r * 0.5, r * 0.3, loc=p + ac * r * 4.7, axis=ac, mat='steel', segs=10)

    def equip(self, size, loc=(0, 0, 0), rot=None, mat='paint_white', feet=True, conn=0, conn_axis=-1,
              fins=0, lid=True):
        """Avionics-style box sitting on local z: mounting feet, screwed lid, connectors on a +-x face,
        cooling fins on top."""
        sx, sy, sz = size
        self.push(T(loc) if rot is None else T(loc) @ rot)
        self.box((sx, sy, sz), mat=mat)
        if feet:
            for ax in (-1, 1):
                for ay in (-1, 1):
                    self.box((0.09, 0.07, 0.02), loc=(ax * (sx / 2 + 0.03), ay * (sy / 2 - 0.06), -sz / 2 + 0.01), mat='alu')
                    self.cyl(0.012, 0.03, loc=(ax * (sx / 2 + 0.045), ay * (sy / 2 - 0.06), -sz / 2 + 0.025), axis=Z,
                             mat='steel', segs=6)
        if lid:
            self.box((sx - 0.03, sy - 0.03, 0.008), loc=(0, 0, sz / 2 + 0.004), mat=mat)
            for ax in (-1, 1):
                for ay in (-1, 1):
                    self.cyl(0.009, 0.012, loc=(ax * (sx / 2 - 0.04), ay * (sy / 2 - 0.04), sz / 2 + 0.01), axis=Z,
                             mat='steel', segs=6)
        for k in range(conn):
            yy = (k - (conn - 1) / 2) * min(0.09, (sy - 0.08) / max(conn, 1))
            self.cyl(0.028, 0.07, loc=(conn_axis * (sx / 2 + 0.03), yy, 0), axis=X, mat='connector', segs=10)
            self.cyl(0.034, 0.02, loc=(conn_axis * (sx / 2 + 0.012), yy, 0), axis=X, mat='steel', segs=10)
        for k in range(fins):
            yy = (k - (fins - 1) / 2) * (sy - 0.08) / max(fins - 1, 1)
            self.box((sx - 0.08, 0.008, 0.045), loc=(0, yy, sz / 2 + 0.03), mat='alu')
        self.pop()

    def clamp(self, p, axis, r, toward, h, mat='alu'):
        """Saddle clamp round a pipe at p with a post of length h toward `toward`."""
        p = vec(p)
        tw = vec(toward).normalized()
        self.cyl(r + 0.014, 0.05, loc=p, axis=axis, mat=mat, segs=16)
        self.rod(p + tw * r, p + tw * (r + h), 0.022, mat=mat, segs=6)

    def ring_arc(self, x, R, phi0, phi1, r, mat='steel', n=24, segs=8):
        """Pipe or cable following the hull circumference at station x."""
        return self.tube([polar(R, phi0 + (phi1 - phi0) * k / n, x) for k in range(n + 1)], r, mat=mat, segs=segs)

    def helix_x(self, x0, x1, R, turns, r, mat='copper', matrix=None, n_per=18, segs=5, phase=0.0):
        n = max(2, int(turns * n_per))
        pts = [Vector((x0 + (x1 - x0) * k / n, R * cos(phase + 2 * pi * turns * k / n),
                       R * sin(phase + 2 * pi * turns * k / n))) for k in range(n + 1)]
        if matrix is not None:
            self.push(matrix)
        self.tube(pts, r, mat=mat, segs=segs)
        if matrix is not None:
            self.pop()

    def bolts_rect(self, sx, sy, nx, ny, z=0.0, r=0.012, h=0.012, mat='steel', matrix=None):
        """Fasteners round the edge of a local-XY rectangle, heads along +Z."""
        if matrix is not None:
            self.push(matrix)
        pts = [(-sx / 2 + sx * i / (nx - 1), sg * sy / 2) for i in range(nx) for sg in (-1, 1)]
        pts += [(sg * sx / 2, -sy / 2 + sy * j / (ny - 1)) for j in range(1, ny - 1) for sg in (-1, 1)]
        for (x, y) in pts:
            self.cyl(r, h, loc=(x, y, z + h / 2), axis=Z, mat=mat, segs=6)
        if matrix is not None:
            self.pop()

    def hatch(self, sx, sy, matrix=None, mat='paint_white', t=0.02, pitch=0.22, hinge=True):
        """Bolted access panel lying in local XY."""
        if matrix is not None:
            self.push(matrix)
        self.box((sx + 0.06, sy + 0.06, t * 0.5), loc=(0, 0, t * 0.25), mat='alu')
        self.box((sx, sy, t), loc=(0, 0, t / 2), mat=mat)
        self.bolts_rect(sx - 0.07, sy - 0.07, max(2, int(sx / pitch) + 1), max(2, int(sy / pitch) + 1), z=t,
                        r=0.011, h=0.008)
        if hinge:
            for sg in (-1, 1):
                self.cyl(0.025, 0.14, loc=(sg * sx * 0.3, sy / 2 + 0.035, t * 0.6), axis=X, mat='steel', segs=8)
            self.box((0.1, 0.05, 0.03), loc=(0, -sy / 2 + 0.07, t + 0.015), mat='steel')
        if matrix is not None:
            self.pop()

    def text(self, s, size, matrix=None, mat='stencil_black', bend=None, wrap=None, bold=0.012, align='CENTER'):
        """Stencilled lettering merged into this mesh. Lies in local XY, reads along +X.
        bend=R wraps the glyph height round a cylinder about local X; wrap=R wraps the text length
        round a cylinder about local Y."""
        coords, polys = _text_mesh(s, size, bold, align)
        m = self.M if matrix is None else self.M @ matrix
        new = []
        for c in coords:
            co = Vector(c)
            if bend:
                a = co.y / bend
                rr = bend + co.z
                co.y, co.z = rr * sin(a), rr * cos(a) - bend
            if wrap:
                a = co.x / wrap
                rr = wrap + co.z
                co.x, co.z = rr * sin(a), rr * cos(a) - wrap
            new.append(self.bm.verts.new(m @ co))
        faces = []
        for poly in polys:
            try:
                faces.append(self.bm.faces.new([new[i] for i in poly]))
            except ValueError:
                pass
        idx = self._slot(mat)
        for f in faces:
            f.material_index = idx
            f.smooth = False

    def grapple(self, matrix=None):
        """Robotic grapple fixture: base plate, grapple pin, three cam lugs and an alignment target."""
        if matrix is not None:
            self.push(matrix)
        self.cyl(0.22, 0.03, loc=(0, 0, 0.015), axis=Z, mat='alu', segs=24)
        self.cyl(0.03, 0.26, loc=(0, 0, 0.16), axis=Z, mat='steel', segs=10)
        self.sphere(0.042, loc=(0, 0, 0.3), mat='steel', segs=10, rings=6)
        for k in range(3):
            a = 2 * pi * k / 3
            self.box((0.1, 0.05, 0.06), loc=(0.15 * cos(a), 0.15 * sin(a), 0.06), mat='steel', rot=RZ(a))
        self.box((0.16, 0.16, 0.008), loc=(0.34, 0, 0.004), mat='stencil_white')
        self.box((0.12, 0.022, 0.01), loc=(0.34, 0, 0.006), mat='stencil_black')
        self.box((0.022, 0.12, 0.01), loc=(0.34, 0, 0.006), mat='stencil_black')
        if matrix is not None:
            self.pop()

    def light(self, matrix=None, mat='light_white', r=0.06):
        """Small navigation / formation light."""
        if matrix is not None:
            self.push(matrix)
        self.cyl(r * 1.35, 0.04, loc=(0, 0, 0.02), axis=Z, mat='paint_dark', segs=14)
        self.sphere(r, loc=(0, 0, 0.05), mat=mat, segs=14, rings=8, scale=(1, 1, 0.8))
        if matrix is not None:
            self.pop()

    # -- output ------------------------------------------------------------
    def build(self, parent=None, sharp=32.0, matrix=None, recalc=True, collection=None):
        me = bpy.data.meshes.new(self.name)
        if recalc:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        me.set_sharp_from_angle(angle=radians(sharp))
        ob = bpy.data.objects.new(self.name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        if parent is not None:
            ob.parent = parent
        if matrix is not None:
            ob.matrix_local = matrix
        return ob


def empty(name, parent=None, matrix=None, size=0.5):
    e = bpy.data.objects.new(tagged(name), None)
    e.empty_display_size = size
    bpy.context.scene.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    if matrix is not None:
        e.matrix_local = matrix
    return e


def instance(src, name, parent=None, matrix=None):
    """Linked duplicate (shares mesh data)."""
    o = bpy.data.objects.new(tagged(name), src.data)
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    if matrix is not None:
        o.matrix_local = matrix
    return o


def text_decal(text, size, parent, matrix, mat='stencil_black', align='CENTER', bend=None, bold=0.012,
               extrude=0.0015):
    """Flat stencilled lettering lying in the local XY plane of `matrix` (reads along +X).
    bend=R wraps it round a cylinder of radius R whose axis is parallel to local X, below the text."""
    cu = bpy.data.curves.new("txt_" + text[:12], 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.offset = bold * size
    cu.resolution_u = 3
    tmp = bpy.data.objects.new("tmp_txt", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    if bend:
        for v in me.vertices:
            a = v.co.y / bend
            rr = bend + v.co.z
            v.co.y = rr * math.sin(a)
            v.co.z = rr * math.cos(a) - bend
    me.materials.append(mats.M(mat))
    ob = bpy.data.objects.new("Decal_" + text[:16].replace(" ", "_"), me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.matrix_local = matrix
    return ob
