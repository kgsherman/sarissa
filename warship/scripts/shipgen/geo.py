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


class MB:
    """Accumulates primitives into one mesh. Each primitive is its own island."""

    def __init__(self, name):
        self.name = name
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
                       exclude=None, taper=None, bolts=None):
        """Grid of separate thin plates covering the parallelogram origin + s*u + t*v (s, t in 0..1).
        Normal is u x v. exclude: list of (s0, s1, t0, t1) rectangles in 0..1 space to leave open.
        taper: (v_scale_at_s0, v_scale_at_s1) narrows the v extent symmetrically along u (trapezoid)."""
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
                    inset = bolts
                    for (ss, tt) in ((s0, t0), (s1, t0), (s1, t1), (s0, t1)):
                        cs = ss + (inset / ul if ss == s0 else -inset / ul)
                        ct = tt + (inset / vl if tt == t0 else -inset / vl)
                        self.cyl(0.018, 0.016, loc=P(cs, ct) + n * (lift + thick + 0.004), axis=n, mat='steel', segs=6)

    def curved_plates(self, x0, x1, R, n_around, n_along, gap=0.03, thick=0.03, mat='panel_alu',
                      arc_sub=4, phase=0.0, phi_range=None, r1=None):
        """Curved plates on a cylinder (or cone if r1 given) about X. Each plate is its own island."""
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

    def truss_square(self, x0, x1, half, bays, r_long=0.075, r_batten=0.05, r_diag=0.038,
                     mat='carbon', node_mat='titanium'):
        """Square-section truss along X with longerons at (+-half, +-half)."""
        corners = [(half, half), (-half, half), (-half, -half), (half, -half)]
        dx = (x1 - x0) / bays
        for (cy, cz) in corners:
            self.rod((x0, cy, cz), (x1, cy, cz), r_long, mat=mat, segs=12)
        for i in range(bays + 1):
            x = x0 + i * dx
            for k in range(4):
                a, b = corners[k], corners[(k + 1) % 4]
                self.rod((x, a[0], a[1]), (x, b[0], b[1]), r_batten, mat=mat, segs=8)
            for (cy, cz) in corners:
                self.box((0.24, 0.2, 0.2), loc=(x, cy, cz), mat=node_mat)
        for i in range(bays):
            xa, xb = x0 + i * dx, x0 + (i + 1) * dx
            for k in range(4):
                a, b = corners[k], corners[(k + 1) % 4]
                if (i + k) % 2 == 0:
                    self.rod((xa, a[0], a[1]), (xb, b[0], b[1]), r_diag, mat=mat, segs=8)
                else:
                    self.rod((xa, b[0], b[1]), (xb, a[0], a[1]), r_diag, mat=mat, segs=8)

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
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    bpy.context.scene.collection.objects.link(e)
    if parent is not None:
        e.parent = parent
    if matrix is not None:
        e.matrix_local = matrix
    return e


def instance(src, name, parent=None, matrix=None):
    """Linked duplicate (shares mesh data)."""
    o = bpy.data.objects.new(name, src.data)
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
