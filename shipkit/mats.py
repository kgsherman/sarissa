"""Procedural material library (texture pass). No image textures.

Every surface is built from the same physical layers, applied at three scales:
  ship scale   - per-panel tone and finish differences, large discolouration, contamination streaks
  hand scale   - mottling, smudged gloss, wrinkles, quilting, weave, cavity grime, worn edges
  close-up     - rolling/brushing grain, orange peel, pitting, thread and tow patterns
Coordinates are object space in metres, so the patterns stay put when the ship moves."""
import bpy

_cache = {}
GLOW_NODES = []   # value nodes driving radiator glow, so it can be keyframed
GLOW = 1.0        # main-radiator heat glow multiplier (set before materials are first requested)
PLUME = 1.0       # exhaust brightness multiplier


class NB:
    """Small helper for wiring shader nodes."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        try:
            self.mat.use_nodes = True
        except Exception:
            pass
        self.nt = self.mat.node_tree
        self.bsdf = next(n for n in self.nt.nodes if n.type == 'BSDF_PRINCIPLED')
        self.out = next(n for n in self.nt.nodes if n.type == 'OUTPUT_MATERIAL')
        self._co = None
        self._geo = None

    def new(self, idname, **props):
        n = self.nt.nodes.new(idname)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        else:
            try:
                sock.default_value = v
            except Exception:
                if isinstance(v, (int, float)):
                    sock.default_value = (v, v, v, 1.0) if len(sock.default_value) == 4 else (v, v, v)
                else:
                    sock.default_value = tuple(v)[:len(sock.default_value)]

    def set(self, name, v):
        self.put(self.bsdf.inputs[name], v)

    # coordinates ---------------------------------------------------------
    def co(self):
        if self._co is None:
            self._co = self.new('ShaderNodeTexCoord').outputs['Object']
        return self._co

    def geo(self):
        if self._geo is None:
            self._geo = self.new('ShaderNodeNewGeometry')
        return self._geo

    def rand(self):
        """Random 0..1 per separate plate, different again on every instance of a shared mesh."""
        if getattr(self, '_rnd', None) is None:
            oi = self.new('ShaderNodeObjectInfo')
            self._rnd = self.math('FRACT', self.add(self.geo().outputs['Random Per Island'],
                                                    self.mul(oi.outputs['Random'], 0.618)))
        return self._rnd

    def sep(self, v):
        n = self.new('ShaderNodeSeparateXYZ')
        self.put(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def mapping(self, v, scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        n = self.new('ShaderNodeMapping')
        self.put(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale
        n.inputs['Rotation'].default_value = rot
        n.inputs['Location'].default_value = loc
        return n.outputs[0]

    # textures ------------------------------------------------------------
    def noise(self, v, scale=5.0, detail=2.0, rough=0.5, distortion=0.0, color=False):
        n = self.new('ShaderNodeTexNoise')
        self.put(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = distortion
        return n.outputs['Color'] if color else n.outputs[0]

    def voronoi(self, v, scale=5.0, feature='F1', randomness=1.0, out='Distance'):
        n = self.new('ShaderNodeTexVoronoi', feature=feature)
        self.put(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale
        n.inputs['Randomness'].default_value = randomness
        return n.outputs[out]

    def checker(self, v, scale):
        n = self.new('ShaderNodeTexChecker')
        self.put(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale
        return n.outputs['Factor']

    def cell(self, v, size):
        """Random 0..1 value per cell of a 3D grid `size` metres on a side."""
        fl = self.vmath('FLOOR', self.vmath('SCALE', v, scale=1.0 / size))
        wn = self.new('ShaderNodeTexWhiteNoise', noise_dimensions='3D')
        self.put(wn.inputs['Vector'], fl)
        return wn.outputs['Value']

    # math ----------------------------------------------------------------
    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.new('ShaderNodeMath', operation=op)
        n.use_clamp = clamp
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def add(self, a, b):
        return self.math('ADD', a, b)

    def sub(self, a, b):
        return self.math('SUBTRACT', a, b)

    def mul(self, a, b):
        return self.math('MULTIPLY', a, b)

    def vmax(self, *vals):
        out = vals[0]
        for v in vals[1:]:
            out = self.math('MAXIMUM', out, v)
        return out

    def map_range(self, v, a0, a1, b0, b1, smooth=False):
        n = self.new('ShaderNodeMapRange')
        if smooth:
            n.interpolation_type = 'SMOOTHSTEP'
        self.put(n.inputs[0], v)
        for i, val in zip((1, 2, 3, 4), (a0, a1, b0, b1)):
            self.put(n.inputs[i], val)
        return n.outputs[0]

    def smooth(self, v, a0, a1, b0=0.0, b1=1.0):
        return self.map_range(v, a0, a1, b0, b1, smooth=True)

    def vmath(self, op, a, b=None, scale=None):
        n = self.new('ShaderNodeVectorMath', operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs['Scale'], scale)
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else n.outputs[0]

    def mixc(self, fac, a, b, blend='MIX'):
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        self.put(n.inputs[0], fac)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def tone(self, col, k):
        """Multiply a colour by a scalar."""
        return self.mixc(1.0, col, k, blend='MULTIPLY')

    def mixf(self, fac, a, b):
        n = self.new('ShaderNodeMix', data_type='FLOAT')
        self.put(n.inputs[0], fac)
        self.put(n.inputs[2], a)
        self.put(n.inputs[3], b)
        return n.outputs[0]

    def rgb(self, c):
        n = self.new('ShaderNodeRGB')
        n.outputs[0].default_value = (c[0], c[1], c[2], 1.0)
        return n.outputs[0]

    def lines(self, coord, period, width):
        """0..1 mask that is 1 on thin lines every `period` along a scalar coordinate."""
        fr = self.math('FRACT', self.math('DIVIDE', coord, period))
        d = self.math('ABSOLUTE', self.math('SUBTRACT', fr, 0.5))
        half = width / period / 2
        return self.map_range(d, 0.5 - half * 1.6, 0.5 - half * 0.4, 0.0, 1.0)

    def grid(self, v, period, width):
        """Lines of a 3D cell grid (seams, stitching, tile joints)."""
        sx, sy, sz = self.sep(v)
        return self.vmax(self.lines(sx, period, width), self.lines(sy, period, width), self.lines(sz, period, width))

    # geometry-aware masks --------------------------------------------------
    def ao(self, dist=0.3, samples=5):
        """1 in the open, 0 in tight corners (same object only)."""
        n = self.new('ShaderNodeAmbientOcclusion', samples=samples, inside=False, only_local=True)
        n.inputs['Distance'].default_value = dist
        return n.outputs['AO']

    def edge(self, width=0.03, samples=4):
        """1 near geometric edges: where a rounded-edge normal departs from the surface normal."""
        bn = self.new('ShaderNodeBevel', samples=samples)
        bn.inputs['Radius'].default_value = width
        d = self.vmath('DOT_PRODUCT', bn.outputs[0], self.geo().outputs['Normal'])
        return self.map_range(d, 0.992, 0.88, 0.0, 1.0)

    def tangent(self, mode):
        if mode == 'radial_x':
            return self.new('ShaderNodeTangent', direction_type='RADIAL', axis='X').outputs[0]
        if mode == 'radial_z':
            return self.new('ShaderNodeTangent', direction_type='RADIAL', axis='Z').outputs[0]
        vt = self.new('ShaderNodeVectorTransform', vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD')
        vt.inputs[0].default_value = (1.0, 0.0, 0.0)
        return vt.outputs[0]

    # normals -------------------------------------------------------------
    def bevel(self, radius, samples=4):
        n = self.new('ShaderNodeBevel', samples=samples)
        n.inputs['Radius'].default_value = radius
        return n.outputs[0]

    def bump(self, height, strength=0.3, distance=0.01, normal=None):
        n = self.new('ShaderNodeBump')
        n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = distance
        self.put(n.inputs['Height'], height)
        if normal is not None:
            self.put(n.inputs['Normal'], normal)
        return n.outputs[0]


# ---------------------------------------------------------------------------
# the general layered surface
# ---------------------------------------------------------------------------
def _layered(name, base, metal=0.0, rough=0.5, var=0.05, tint=None, tint_amt=0.0, mottle=0.05,
             blotch=None, blotch_amt=0.0, streak=0.0, streak_col=(0.30, 0.27, 0.23), smudge=0.08, rvar=0.05,
             grain=0.05, grain_scale=400.0, grain_stretch=1.0, aniso=0.0, tangent=None,
             ao=0.35, ao_dist=0.3, ao_col=(0.09, 0.08, 0.07), edge=0.0, edge_col=(0.6, 0.6, 0.6), edge_metal=None,
             edge_w=0.03, pits=0.0, warp=0.0, bevel=0.012, coat=0.0, sheen=0.0, spec=0.5,
             cells=None, cell_var=0.06, scratch=0.0, scratch_col=(0.6, 0.6, 0.6), scratch_rough=-0.1, patch=0.0,
             blotch_stretch=1.0, bands=0.0, rim=0.0, rim_w=0.1):
    """Paint, bare metal or plastic with the wear a few years in orbit would give it.

    var/tint     per-plate brightness spread and tint toward a second colour (every plate is its own part)
    mottle       uneven albedo inside a plate
    blotch       large patches of discolouration (oxide, UV yellowing, heat tint)
    streak       contamination streaks running along local X
    smudge/rvar  uneven gloss inside a plate / between plates
    grain        close-up texture; grain_stretch > 1 makes it directional (rolled or brushed stock)
    aniso        stretched highlights of turned ('radial_x') or brushed ('x') metal
    ao           grime in corners and under fittings
    edge         worn edges showing `edge_col` (and bare metal if edge_metal is set)
    pits         sparse micrometeoroid / debris pitting
    warp         oil-canning of thin sheet
    cells        procedural plate seams every N metres for large unbroken surfaces
    scratch      clusters of fine handling scratches (servicing-robot contact, assembly)
    patch        rectangular touch-up patches of fresher finish
    blotch_stretch  > 1 draws the discolouration out along local X instead of leaving round clouds
    bands        bright and dull bands along the rolling direction of sheet or bar stock
    rim          grime gathered along the edges of each plate"""
    b = NB(name)
    co = b.co()
    rnd = b.rand()
    rnd2 = b.math('FRACT', b.mul(rnd, 17.31))
    rnd3 = b.math('FRACT', b.mul(rnd, 43.71))
    co_i = b.vmath('ADD', co, b.vmath('SCALE', b.rgb((7.3, 3.1, 5.7)), scale=rnd))   # each plate gets its own pattern
    bco = co if blotch_stretch == 1.0 else b.mapping(co_i, scale=(1.0 / blotch_stretch, 1.0, 1.0))
    n_big = b.noise(bco, scale=0.22 if blotch_stretch == 1.0 else 1.6, detail=4, rough=0.6)
    n_mid = b.noise(co_i, scale=2.4, detail=5, rough=0.62)
    n_sm = b.noise(co_i, scale=22.0, detail=3, rough=0.6)
    gco = co_i if grain_stretch == 1.0 else b.mapping(co_i, scale=(1.0 / grain_stretch, 1.0, 1.0))
    n_fine = b.noise(gco, scale=grain_scale, detail=2, rough=0.6)

    col = b.rgb(base)
    if tint is not None and tint_amt > 0:
        col = b.mixc(b.mul(rnd2, tint_amt), col, b.rgb(tint))
    col = b.tone(col, b.map_range(rnd, 0, 1, 1 - var, 1 + var))
    col = b.tone(col, b.map_range(n_mid, 0.25, 0.75, 1 - mottle, 1 + mottle))
    col = b.tone(col, b.map_range(n_sm, 0.2, 0.8, 1 - mottle * 0.6, 1 + mottle * 0.6))
    if blotch is not None and blotch_amt > 0:
        bm = b.mul(b.smooth(n_big, 0.45, 0.75), b.map_range(rnd3, 0, 1, 0.4 * blotch_amt, blotch_amt))
        col = b.mixc(bm, col, b.rgb(blotch))
    nb = None
    if bands > 0:
        nb = b.noise(b.mapping(co_i, scale=(0.02, 1.0, 1.0)), scale=16.0, detail=2.0, rough=0.55)
        col = b.tone(col, b.map_range(nb, 0.25, 0.75, 1 - bands, 1 + bands))
    pmask = None
    if patch > 0:
        pmask = b.math('GREATER_THAN', b.cell(b.mapping(co_i, loc=(0.31, 0.17, 0.53)), 0.42), 1.0 - 0.07 * patch)
        col = b.mixc(b.mul(pmask, 0.85), col, b.tone(b.rgb(base), 1.06))
    smask = None
    if streak > 0:
        s1 = b.noise(b.mapping(co, scale=(0.07, 5.0, 5.0)), scale=1.0, detail=3, rough=0.55)
        s2 = b.noise(co, scale=0.6, detail=2)
        smask = b.mul(b.smooth(s1, 0.56, 0.78), b.smooth(s2, 0.35, 0.7))
        col = b.mixc(b.mul(smask, streak), col, b.rgb(streak_col))
    cav = None
    if ao > 0:
        occ = b.sub(1.0, b.ao(ao_dist))
        cav = b.mul(b.smooth(occ, 0.12, 0.65), b.map_range(n_mid, 0.2, 0.8, 0.55, 1.0))
        col = b.mixc(b.mul(cav, ao), col, b.rgb(ao_col))
    if rim > 0:
        rm = b.mul(b.mul(b.edge(rim_w), b.map_range(n_mid, 0.2, 0.8, 0.35, 1.0)), rim)
        col = b.mixc(rm, col, b.rgb(ao_col))
    emask = None
    if edge > 0:
        chip = b.smooth(b.noise(co_i, scale=28.0, detail=4, rough=0.7), 0.36, 0.62)
        emask = b.mul(b.mul(b.edge(edge_w), chip), edge)
        if cav is not None:
            emask = b.mul(emask, b.sub(1.0, cav))
        col = b.mixc(emask, col, b.rgb(edge_col))
    height = n_fine
    scm = None
    if scratch > 0:
        sc1 = b.noise(b.mapping(co_i, scale=(0.03, 1.0, 1.0), rot=(0.2, 0.3, 0.4)), scale=140.0, detail=1.0, rough=0.5)
        sc2 = b.noise(b.mapping(co_i, scale=(1.0, 0.03, 1.0), rot=(0.5, 0.1, 0.9)), scale=140.0, detail=1.0, rough=0.5)
        scm = b.mul(b.vmax(b.smooth(sc1, 0.71, 0.79), b.smooth(sc2, 0.73, 0.81)), b.smooth(n_mid, 0.42, 0.68))
        col = b.mixc(b.mul(scm, scratch), col, b.rgb(scratch_col))
        height = b.sub(height, b.mul(scm, 1.5))
    if pits > 0:
        vn = b.new('ShaderNodeTexVoronoi')
        b.put(vn.inputs['Vector'], co)
        vn.inputs['Scale'].default_value = 13.0
        cr, _, _ = b.sep(vn.outputs['Color'])
        pit = b.mul(b.math('GREATER_THAN', cr, 1.0 - 0.06 * pits), b.map_range(vn.outputs['Distance'], 0.0, 0.17, 1.0, 0.0))
        col = b.mixc(b.mul(pit, 0.75), col, b.rgb((0.025, 0.025, 0.025)))
        height = b.sub(n_fine, b.mul(pit, 4.0))
    seam = None
    if cells:
        seam = b.grid(co, cells, 0.014)
        col = b.tone(col, b.map_range(b.cell(co, cells), 0, 1, 1 - cell_var, 1 + cell_var))
        col = b.mixc(b.mul(seam, 0.65), col, b.rgb((0.04, 0.04, 0.04)))
    b.set('Base Color', col)

    if edge_metal is not None and emask is not None:
        b.set('Metallic', b.mixf(emask, metal, edge_metal))
    else:
        b.set('Metallic', metal)
    r = b.add(b.map_range(rnd2, 0, 1, rough - rvar, rough + rvar), b.map_range(n_mid, 0.2, 0.8, -smudge, smudge))
    r = b.add(r, b.map_range(n_fine, 0, 1, -0.04, 0.04))
    r = b.add(r, b.map_range(n_sm, 0.2, 0.8, -0.05, 0.05))
    if nb is not None:
        r = b.add(r, b.map_range(nb, 0.25, 0.75, bands, -bands))
    if scm is not None:
        r = b.add(r, b.mul(scm, scratch_rough))
    if pmask is not None:
        r = b.sub(r, b.mul(pmask, 0.06))
    if cav is not None:
        r = b.add(r, b.mul(cav, 0.2))
    if smask is not None:
        r = b.add(r, b.mul(smask, 0.12))
    if emask is not None and edge_metal:
        r = b.sub(r, b.mul(emask, 0.15))
    b.set('Roughness', b.math('MINIMUM', b.math('MAXIMUM', r, 0.04), 1.0))
    b.set('Specular IOR Level', spec)
    if coat:
        b.set('Coat Weight', coat)
        b.set('Coat Roughness', 0.08)
    if sheen:
        b.set('Sheen Weight', sheen)
        b.set('Sheen Roughness', 0.5)
    if aniso:
        b.set('Anisotropic', aniso)
        b.put(b.bsdf.inputs['Tangent'], b.tangent(tangent or 'x'))

    nrm = b.bevel(bevel) if bevel > 0 else None
    if warp > 0:
        nrm = b.bump(b.noise(co_i, scale=0.9, detail=1.0, rough=0.4), strength=warp, distance=0.03, normal=nrm)
    if seam is not None:
        nrm = b.bump(b.sub(1.0, seam), strength=0.6, distance=0.004, normal=nrm)
    b.set('Normal', b.bump(height, strength=grain, distance=0.003, normal=nrm))
    return b.mat


# ---------------------------------------------------------------------------
# specialised surfaces
# ---------------------------------------------------------------------------
def _mli(name, base, rough=0.22, crinkle=0.75, metal=1.0, scale=1.0, dark=0.25, quilt=0.5, tape=(0.75, 0.47, 0.12),
         ao=0.3):
    """Multilayer insulation: crinkled metallised film, stitched into quilted panels, taped at the joins."""
    b = NB(name)
    co = b.co()
    warp = b.noise(co, scale=1.3 * scale, detail=2, rough=0.5, color=True)
    co2 = b.vmath('ADD', co, b.vmath('SCALE', warp, scale=0.22))
    billow = b.noise(co2, scale=1.2 * scale, detail=3, rough=0.55, distortion=0.5)
    v1 = b.voronoi(co2, scale=6.5 * scale)
    v2 = b.voronoi(co2, scale=17.0 * scale)
    fine = b.noise(co, scale=55 * scale, detail=4, rough=0.7)
    h = b.add(b.add(b.mul(billow, 0.5), b.mul(v1, 0.33)), b.add(b.mul(v2, 0.12), b.mul(fine, 0.05)))
    col = b.tone(b.rgb(base), b.map_range(billow, 0.2, 0.8, 1.0 - dark, 1.0))
    r = b.add(rough, b.map_range(fine, 0, 1, -0.06, 0.10))
    if quilt:
        qco = b.mapping(co, loc=(0.137, 0.211, 0.083))
        stitch = b.grid(qco, quilt, 0.018)
        puff = b.grid(qco, quilt, 0.2)
        h = b.sub(b.add(h, b.mul(b.sub(1.0, puff), 0.22)), b.mul(stitch, 0.45))
        cr = b.cell(qco, quilt)
        col = b.tone(col, b.map_range(cr, 0, 1, 0.82, 1.06))                 # each blanket panel is cut from a different roll
        r = b.add(r, b.map_range(cr, 0, 1, -0.04, 0.08))
        col = b.mixc(b.mul(stitch, 0.35), col, b.rgb((0.25, 0.22, 0.18)))
        if tape is not None:                                                # tape over some of the seams
            tmask = b.mul(b.grid(qco, quilt, 0.07), b.math('GREATER_THAN', b.cell(b.mapping(co, loc=(0.4, 0.2, 0.7)), quilt * 1.7), 0.62))
            col = b.mixc(b.mul(tmask, 0.8), col, b.rgb(tape))
            r = b.add(r, b.mul(tmask, 0.12))
            h = b.add(h, b.mul(tmask, 0.12))
    if ao > 0:
        cav = b.smooth(b.sub(1.0, b.ao(0.25)), 0.15, 0.7)
        col = b.mixc(b.mul(cav, ao), col, b.rgb((0.07, 0.06, 0.05)))
    b.set('Base Color', col)
    b.set('Metallic', metal)
    b.set('Roughness', b.math('MAXIMUM', r, 0.05))
    b.set('Normal', b.bump(h, strength=crinkle, distance=0.045))
    return b.mat


def _cloth(name, base=(0.74, 0.74, 0.71), quilt=0.26):
    """Beta cloth: woven glass fabric over batting, diamond-quilted, creased and yellowed."""
    b = NB(name)
    co = b.co()
    qco = b.mapping(co, rot=(0.62, 0.71, 0.55), loc=(0.11, 0.07, 0.19))    # skewed grid reads as diamond quilting
    wob = b.noise(co, scale=5.0, detail=2, rough=0.5, color=True)
    qco = b.vmath('ADD', qco, b.vmath('SCALE', wob, scale=0.012))           # hand-sewn seams are never dead straight
    stitch = b.grid(qco, quilt, 0.02)
    pucker = b.grid(qco, quilt, 0.07)
    puff = b.grid(qco, quilt, 0.26)
    sx, sy, sz = b.sep(qco)
    dash = b.math('GREATER_THAN', b.math('FRACT', b.mul(b.add(b.add(sx, sy), sz), 45.0)), 0.35)   # individual stitches
    thread = b.mul(stitch, dash)
    billow = b.noise(co, scale=1.4, detail=3, rough=0.5)
    crease = b.voronoi(b.vmath('ADD', co, b.vmath('SCALE', wob, scale=0.2)), scale=9.0)
    weave = b.checker(b.mapping(co, rot=(0.3, 0.2, 0.78)), 600.0)
    big = b.noise(co, scale=0.3, detail=4, rough=0.6)
    cr = b.cell(qco, quilt)
    h = b.add(b.add(b.mul(billow, 0.35), b.mul(crease, 0.22)), b.mul(b.sub(1.0, puff), 0.55))
    h = b.sub(b.sub(b.add(h, b.mul(weave, 0.015)), b.mul(pucker, 0.25)), b.mul(stitch, 0.35))
    col = b.tone(b.rgb(base), b.map_range(billow, 0.2, 0.8, 0.86, 1.03))
    col = b.tone(col, b.map_range(cr, 0, 1, 0.92, 1.05))
    col = b.tone(col, b.map_range(weave, 0, 1, 0.95, 1.0))
    col = b.tone(col, b.map_range(pucker, 0, 1, 1.0, 0.88))
    col = b.mixc(b.mul(b.smooth(big, 0.42, 0.78), 0.5), col, b.rgb((0.60, 0.54, 0.42)))         # UV yellowing
    col = b.mixc(b.mul(thread, 0.7), col, b.rgb((0.30, 0.30, 0.29)))
    cav = b.smooth(b.sub(1.0, b.ao(0.25)), 0.12, 0.65)
    col = b.mixc(b.mul(cav, 0.55), col, b.rgb((0.11, 0.10, 0.09)))
    b.set('Base Color', col)
    b.set('Roughness', b.map_range(weave, 0, 1, 0.8, 0.92))
    b.set('Sheen Weight', 0.4)
    b.set('Sheen Roughness', 0.45)
    b.set('Normal', b.bump(h, strength=0.8, distance=0.035))
    return b.mat


def _carbon(name):
    """Carbon-fibre composite: twill tows under a resin-rich surface."""
    b = NB(name)
    co = b.co()
    rco = b.mapping(co, rot=(0.0, 0.785, 0.785))
    tw = b.checker(rco, 46.0)
    tw2 = b.checker(b.mapping(rco, loc=(0.0109, 0.0, 0.0109)), 46.0)
    fine = b.noise(b.mapping(rco, scale=(1.0, 30.0, 1.0)), scale=260.0, detail=1.0, rough=0.5)   # filaments
    big = b.noise(co, scale=1.5, detail=3)
    k = b.add(b.mul(tw, 0.6), b.mul(tw2, 0.4))
    col = b.mixc(k, b.rgb((0.010, 0.010, 0.012)), b.rgb((0.036, 0.036, 0.040)))
    col = b.tone(col, b.map_range(fine, 0, 1, 0.8, 1.2))
    cav = b.smooth(b.sub(1.0, b.ao(0.2)), 0.15, 0.7)
    col = b.mixc(b.mul(cav, 0.3), col, b.rgb((0.05, 0.045, 0.04)))
    b.set('Base Color', col)
    b.set('Metallic', 0.25)
    b.set('Roughness', b.add(b.map_range(k, 0, 1, 0.34, 0.5), b.map_range(big, 0, 1, -0.05, 0.08)))
    b.set('Anisotropic', 0.45)
    b.put(b.bsdf.inputs['Tangent'], b.tangent('x'))
    b.set('Coat Weight', 0.55)
    b.set('Coat Roughness', b.map_range(big, 0.2, 0.8, 0.06, 0.2))
    h = b.add(b.mul(k, 0.6), b.mul(fine, 0.4))
    b.set('Normal', b.bump(h, strength=0.12, distance=0.002, normal=b.bevel(0.006)))
    return b.mat


def _hot(name, base, t_root, t_tip, strength, rough=0.72, fins=False):
    """Carbon-carbon radiator surface at operating temperature.
    Coolant enters at the wing root and cools on its way outboard, so the glow falls off with distance
    from the ship axis. On the fin sheet (fins=True) heat arrives only at the heat pipes, so the sheet is
    hottest along each pipe and coolest midway between two of them."""
    b = NB(name)
    co = b.co()
    sx, sy, sz = b.sep(co)
    big = b.noise(co, scale=0.6, detail=3, rough=0.5)
    weave = b.checker(b.mapping(co, rot=(0.0, 0.0, 0.785)), 90.0)
    fine = b.noise(co, scale=140, detail=3, rough=0.6)
    col = b.tone(b.rgb(base), b.map_range(weave, 0, 1, 0.78, 1.15))
    col = b.tone(col, b.map_range(fine, 0, 1, 0.85, 1.12))
    col = b.mixc(b.smooth(big, 0.5, 0.85), col, b.rgb((0.07, 0.068, 0.065)))                    # silicon-carbide coating wear
    b.set('Base Color', col)
    b.set('Roughness', b.add(rough, b.map_range(weave, 0, 1, -0.06, 0.06)))
    b.set('Metallic', 0.0)
    oi = b.new('ShaderNodeObjectInfo')
    _, ly, _ = b.sep(oi.outputs['Location'])
    u = b.map_range(b.math('ABSOLUTE', ly), 2.0, 14.5, 0.0, 1.0)
    temp = b.map_range(u, 0.0, 1.0, t_root, t_tip)
    k = b.math('POWER', b.map_range(u, 0.0, 1.0, 1.0, 0.28), 2.0)
    k = b.mul(k, b.map_range(oi.outputs['Random'], 0.0, 1.0, 0.82, 1.12))
    if fins:
        fr = b.math('FRACT', b.math('DIVIDE', b.add(sx, 2.09), 0.22))
        d = b.mul(b.sub(0.5, b.math('ABSOLUTE', b.sub(fr, 0.5))), 2.0)          # 0 at a heat pipe, 1 midway
        dip = b.math('POWER', d, 1.3)
        temp = b.mul(temp, b.map_range(dip, 0.0, 1.0, 1.0, 0.86))
        k = b.mul(k, b.math('POWER', b.map_range(dip, 0.0, 1.0, 1.0, 0.80), 6.0))
        k = b.mul(k, b.map_range(sy, -0.78, 0.78, 1.12, 0.9))                    # slightly hotter at the evaporator end
    bb = b.new('ShaderNodeBlackbody')
    b.put(bb.inputs[0], temp)
    lvl = b.new('ShaderNodeValue')
    lvl.name = lvl.label = "GlowLevel"
    lvl.outputs[0].default_value = GLOW
    GLOW_NODES.append((b.nt, lvl))
    b.set('Emission Color', bb.outputs[0])
    b.set('Emission Strength', b.mul(b.mul(b.mul(b.map_range(big, 0.2, 0.8, 0.78, 1.12), k), strength), lvl.outputs[0]))
    h = b.add(b.mul(weave, 0.6), b.mul(fine, 0.4))
    b.set('Normal', b.bump(h, strength=0.15, distance=0.002, normal=b.bevel(0.006)))
    return b.mat


def _tile(name, base, rough, period, width=0.006, depth=0.5, metal=0.0, bevel=0.01, tile_var=0.12, wear=0.0,
          wear_col=(0.22, 0.21, 0.20)):
    """Tiled or gridded surface: every tile is slightly different; `wear` adds erosion and chipped joints."""
    b = NB(name)
    co = b.co()
    ln = b.grid(co, period, width)
    cr = b.cell(co, period)
    rnd = b.rand()
    fine = b.noise(co, scale=120, detail=2, rough=0.5)
    big = b.noise(co, scale=0.9, detail=4, rough=0.6)
    col = b.tone(b.rgb(base), b.map_range(fine, 0, 1, 0.85, 1.1))
    col = b.tone(col, b.map_range(cr, 0, 1, 1 - tile_var, 1 + tile_var))
    col = b.tone(col, b.map_range(rnd, 0, 1, 0.94, 1.06))
    r = b.add(rough, b.map_range(cr, 0, 1, -0.1, 0.1))
    if wear > 0:
        er = b.mul(b.smooth(big, 0.45, 0.8), wear)
        col = b.mixc(er, col, b.rgb(wear_col))
        r = b.add(r, b.mul(er, 0.15))
        chips = b.mul(b.grid(co, period, width * 5), b.smooth(b.noise(co, scale=40, detail=3, rough=0.7), 0.52, 0.66))
        col = b.mixc(b.mul(chips, wear), col, b.rgb(wear_col))
    col = b.mixc(b.mul(ln, 0.75), col, b.rgb((base[0] * 0.25, base[1] * 0.25, base[2] * 0.25)))
    cav = b.smooth(b.sub(1.0, b.ao(0.25)), 0.15, 0.7)
    col = b.mixc(b.mul(cav, 0.35), col, b.rgb((0.05, 0.045, 0.04)))
    b.set('Base Color', col)
    b.set('Roughness', b.math('MAXIMUM', r, 0.05))
    b.set('Metallic', metal)
    h = b.add(b.sub(1.0, ln), b.mul(b.map_range(cr, 0, 1, -0.15, 0.15), 1.0))     # tiles sit at slightly different heights
    b.set('Normal', b.bump(h, strength=depth, distance=0.004, normal=b.bevel(bevel) if bevel else None))
    return b.mat


def _stripes(name, c1, c2, period=0.3):
    """Hazard marking: painted stripes, chipped and faded."""
    b = NB(name)
    co = b.co()
    sx, sy, sz = b.sep(co)
    s = b.math('FRACT', b.math('DIVIDE', b.add(b.add(sx, sy), sz), period))
    col = b.mixc(b.math('GREATER_THAN', s, 0.5), b.rgb(c1), b.rgb(c2))
    col = b.tone(col, b.map_range(b.noise(co, scale=3.0, detail=4), 0.2, 0.8, 0.8, 1.08))
    chip = b.smooth(b.noise(co, scale=30.0, detail=5, rough=0.75), 0.6, 0.7)
    col = b.mixc(b.mul(chip, 0.85), col, b.rgb((0.42, 0.42, 0.43)))
    b.set('Base Color', col)
    b.set('Metallic', b.mul(chip, 0.8))
    b.set('Roughness', b.map_range(chip, 0, 1, 0.6, 0.4))
    b.set('Normal', b.bump(b.sub(1.0, chip), strength=0.3, distance=0.002, normal=b.bevel(0.006)))
    return b.mat


def _stencil(name, base):
    """Stencilled paint: thin, slightly uneven coverage."""
    b = NB(name)
    co = b.co()
    n = b.noise(co, scale=60.0, detail=3, rough=0.7)
    n2 = b.noise(co, scale=4.0, detail=2)
    col = b.tone(b.rgb(base), b.map_range(n, 0.2, 0.8, 0.75, 1.15))
    col = b.tone(col, b.map_range(n2, 0.2, 0.8, 0.85, 1.1))
    b.set('Base Color', col)
    b.set('Roughness', b.map_range(n, 0, 1, 0.55, 0.8))
    return b.mat


def _flat(name, base, rough=0.6, metal=0.0, emit=None, emit_strength=0.0):
    b = NB(name)
    b.set('Base Color', (base[0], base[1], base[2], 1.0))
    b.set('Roughness', rough)
    b.set('Metallic', metal)
    if emit is not None:
        b.set('Emission Color', (emit[0], emit[1], emit[2], 1.0))
        b.set('Emission Strength', emit_strength)
    return b.mat


def _glass(name, base=(0.004, 0.004, 0.006), film=0.0):
    b = NB(name)
    co = b.co()
    dust = b.smooth(b.noise(co, scale=25.0, detail=4, rough=0.7), 0.55, 0.85)
    b.set('Base Color', b.mixc(b.mul(dust, 0.15), b.rgb(base), b.rgb((0.3, 0.3, 0.3))))
    b.set('Roughness', b.map_range(dust, 0, 1, 0.025, 0.12))
    b.set('IOR', 1.52)
    b.set('Coat Weight', 1.0)
    b.set('Coat Roughness', b.map_range(dust, 0, 1, 0.015, 0.08))
    if film:
        b.set('Thin Film Thickness', film)
        b.set('Thin Film IOR', 1.38)
    return b.mat


def _mirror(name, base):
    b = NB(name)
    co = b.co()
    dust = b.smooth(b.noise(co, scale=18.0, detail=4, rough=0.7), 0.6, 0.9)
    b.set('Base Color', (base[0], base[1], base[2], 1.0))
    b.set('Metallic', 1.0)
    b.set('Roughness', b.map_range(dust, 0, 1, 0.01, 0.05))
    return b.mat


def _plume(name):
    """Thin emissive hydrogen-plasma exhaust (volume only), written in ship coordinates:
    throat at x = 7.6, expanding aft along the magnetic nozzle."""
    b = NB(name)
    nt = b.nt
    nt.nodes.remove(b.bsdf)
    co = b.co()
    sx, sy, sz = b.sep(co)
    rad = b.math('SQRT', b.add(b.mul(sy, sy), b.mul(sz, sz)))
    R = b.add(0.7, b.mul(b.math('SUBTRACT', 7.6, sx), 0.27))
    rn = b.math('DIVIDE', rad, R)
    edge = b.map_range(rn, 0.0, 1.0, 1.0, 0.0, smooth=True)
    core = b.math('POWER', edge, 1.7)
    thin = b.math('POWER', b.math('DIVIDE', 0.7, R), 1.6)
    fade = b.map_range(sx, -42.0, -4.0, 0.0, 1.0, smooth=True)
    n = b.noise(b.mapping(co, scale=(0.12, 1.4, 1.4)), scale=1.0, detail=3, rough=0.6)
    dens = b.mul(b.mul(b.mul(core, thin), fade), b.map_range(n, 0.2, 0.8, 0.65, 1.2))
    em = b.new('ShaderNodeEmission')
    col = b.mixc(core, b.rgb((0.30, 0.20, 0.95)), b.rgb((1.0, 0.50, 0.78)))
    b.put(em.inputs['Color'], col)
    b.put(em.inputs['Strength'], b.mul(dens, 0.55 * PLUME))
    nt.links.new(em.outputs[0], b.out.inputs['Volume'])
    return b.mat


# ---------------------------------------------------------------------------
# registry
# ---------------------------------------------------------------------------
L = _layered
REG = {
    # ---- armour and painted skins -------------------------------------------------
    # mill-finish aluminium bumper sheet: rolling grain, conversion-coat tint, dulled oxide patches
    'panel_alu':    lambda n: L(n, (0.69, 0.70, 0.71), metal=1.0, rough=0.47, var=0.09, tint=(0.74, 0.68, 0.55), tint_amt=0.4,
                                mottle=0.035, blotch=(0.50, 0.49, 0.47), blotch_amt=0.16, blotch_stretch=9.0, bands=0.07,
                                streak=0.3, smudge=0.07, rvar=0.07, grain=0.16, grain_scale=520.0, grain_stretch=28.0,
                                aniso=0.38, tangent='x', ao=0.55, ao_dist=0.18, edge=0.35, edge_col=(0.86, 0.86, 0.87),
                                edge_w=0.03, pits=1.0, warp=0.24, bevel=0.008, scratch=0.5, scratch_col=(0.88, 0.88, 0.9),
                                rim=0.3, rim_w=0.07),
    # white thermal-control paint: chalky, yellowed unevenly by UV, streaked, grimy in the corners
    'paint_white':  lambda n: L(n, (0.71, 0.71, 0.69), rough=0.66, var=0.075, tint=(0.66, 0.60, 0.47), tint_amt=0.55,
                                mottle=0.1, blotch=(0.48, 0.43, 0.33), blotch_amt=0.6, streak=0.6,
                                streak_col=(0.28, 0.24, 0.20), smudge=0.1, rvar=0.07, grain=0.09, grain_scale=650.0,
                                ao=0.75, ao_dist=0.16, edge=0.65, edge_col=(0.46, 0.47, 0.46), edge_metal=0.7, edge_w=0.04,
                                pits=0.9, warp=0.1, scratch=0.45, scratch_col=(0.40, 0.40, 0.39), scratch_rough=0.06,
                                patch=1.0, rim=0.38),
    'paint_grey':   lambda n: L(n, (0.28, 0.30, 0.32), rough=0.58, var=0.1, tint=(0.33, 0.31, 0.26), tint_amt=0.5,
                                mottle=0.11, blotch=(0.17, 0.17, 0.17), blotch_amt=0.5, streak=0.4,
                                streak_col=(0.52, 0.50, 0.45), smudge=0.12, rvar=0.07, grain=0.09, grain_scale=650.0,
                                ao=0.75, ao_dist=0.16, edge=0.8, edge_col=(0.64, 0.64, 0.65), edge_metal=0.85, edge_w=0.04,
                                pits=0.7, warp=0.08, scratch=0.5, scratch_col=(0.60, 0.60, 0.61), patch=1.0, rim=0.4),
    'paint_dark':   lambda n: L(n, (0.07, 0.075, 0.08), rough=0.55, var=0.12, mottle=0.15, blotch=(0.12, 0.11, 0.10),
                                blotch_amt=0.5, streak=0.3, streak_col=(0.30, 0.29, 0.27), smudge=0.13, grain=0.09,
                                grain_scale=600.0, ao=0.6, ao_dist=0.16, edge=0.75, edge_col=(0.45, 0.45, 0.46),
                                edge_metal=0.85, bevel=0.01, scratch=0.5, scratch_col=(0.4, 0.4, 0.41)),
    'paint_yellow': lambda n: L(n, (0.75, 0.50, 0.03), rough=0.55, var=0.04, mottle=0.07, ao=0.5, edge=0.6,
                                edge_col=(0.55, 0.55, 0.56), edge_metal=0.8, bevel=0.008),
    'paint_orange': lambda n: L(n, (0.80, 0.27, 0.03), rough=0.55, var=0.05, mottle=0.08, ao=0.5, edge=0.6,
                                edge_col=(0.55, 0.55, 0.56), edge_metal=0.8, bevel=0.006, scratch=0.3),
    'paint_red':    lambda n: L(n, (0.50, 0.04, 0.03), rough=0.55, var=0.04, mottle=0.08, ao=0.5, edge=0.6,
                                edge_col=(0.55, 0.55, 0.56), edge_metal=0.8, bevel=0.008),
    # ---- metals ---------------------------------------------------------------------
    # polished stainless (cryostats, flanges, fasteners): lathe-turned, smudged, straw heat tint
    'steel':        lambda n: L(n, (0.66, 0.66, 0.68), metal=1.0, rough=0.2, var=0.05, mottle=0.03,
                                blotch=(0.58, 0.47, 0.30), blotch_amt=0.22, smudge=0.13, rvar=0.05, grain=0.09,
                                grain_scale=900.0, grain_stretch=20.0, aniso=0.6, tangent='radial_x', ao=0.4, bevel=0.01,
                                blotch_stretch=5.0, bands=0.04, scratch=0.3, scratch_col=(0.9, 0.9, 0.92)),
    # bead-blasted stainless (vessels, valves, cans)
    'steel_satin':  lambda n: L(n, (0.55, 0.55, 0.57), metal=1.0, rough=0.42, var=0.06, mottle=0.05,
                                blotch=(0.44, 0.40, 0.33), blotch_amt=0.25, streak=0.12, smudge=0.12, rvar=0.06, grain=0.14,
                                grain_scale=900.0, aniso=0.2, tangent='radial_x', ao=0.5, bevel=0.012),
    # machined aluminium fittings: tool marks, anodise shade differences
    'alu':          lambda n: L(n, (0.80, 0.81, 0.83), metal=1.0, rough=0.3, var=0.07, tint=(0.70, 0.72, 0.78), tint_amt=0.4,
                                mottle=0.04, blotch=(0.6, 0.6, 0.6), blotch_amt=0.2, smudge=0.12, rvar=0.07, grain=0.12,
                                grain_scale=700.0, grain_stretch=18.0, aniso=0.45, tangent='x', ao=0.45, bevel=0.008,
                                blotch_stretch=6.0, bands=0.05, scratch=0.4, scratch_col=(0.92, 0.92, 0.94)),
    # titanium fittings: grey with patches of straw-to-violet oxide where they were welded or run hot
    'titanium':     lambda n: L(n, (0.42, 0.40, 0.38), metal=1.0, rough=0.38, var=0.06, tint=(0.50, 0.40, 0.26), tint_amt=0.5,
                                mottle=0.05, blotch=(0.34, 0.30, 0.46), blotch_amt=0.4, smudge=0.1, grain=0.1,
                                grain_scale=800.0, grain_stretch=14.0, aniso=0.3, tangent='x', ao=0.45, bevel=0.008),
    # phosphated gun steel, worn bright where parts rub
    'gunmetal':     lambda n: L(n, (0.085, 0.085, 0.095), metal=1.0, rough=0.5, var=0.06, mottle=0.1,
                                blotch=(0.14, 0.11, 0.09), blotch_amt=0.3, smudge=0.12, grain=0.1, grain_scale=800.0,
                                ao=0.4, edge=0.7, edge_col=(0.50, 0.50, 0.52), edge_metal=1.0, edge_w=0.012, bevel=0.006),
    'tungsten':     lambda n: L(n, (0.20, 0.20, 0.21), metal=1.0, rough=0.5, var=0.1, mottle=0.1, blotch=(0.13, 0.12, 0.12),
                                blotch_amt=0.4, streak=0.2, streak_col=(0.33, 0.31, 0.28), smudge=0.12, grain=0.14,
                                grain_scale=500.0, ao=0.5, bevel=0.015, cells=0.62, cell_var=0.1),
    # copper windings and bus: bright where new, brown oxide elsewhere
    'mesh_gold':    lambda n: L(n, (0.80, 0.60, 0.30), metal=1.0, rough=0.46, var=0.05),      # gold-plated knitted reflector mesh
    'copper':       lambda n: L(n, (0.85, 0.45, 0.28), metal=1.0, rough=0.3, var=0.08, tint=(0.55, 0.36, 0.20), tint_amt=0.6,
                                mottle=0.08, blotch=(0.30, 0.17, 0.10), blotch_amt=0.55, smudge=0.14, grain=0.1,
                                grain_scale=700.0, grain_stretch=16.0, aniso=0.35, tangent='radial_x', ao=0.5, bevel=0.006),
    # refractory alloy that runs hot (nozzles, turbines): temper colours and soot
    'niobium':      lambda n: L(n, (0.30, 0.28, 0.27), metal=1.0, rough=0.36, var=0.08, tint=(0.18, 0.21, 0.36), tint_amt=0.9,
                                mottle=0.1, blotch=(0.46, 0.30, 0.14), blotch_amt=0.5, smudge=0.14, grain=0.1,
                                grain_scale=600.0, grain_stretch=10.0, aniso=0.3, tangent='radial_x', ao=0.7,
                                ao_col=(0.02, 0.02, 0.02), bevel=0.004),
    # ---- composites, blankets, fabric ---------------------------------------------------
    'carbon':       lambda n: _carbon(n),
    'black_matte':  lambda n: L(n, (0.012, 0.012, 0.013), rough=0.88, var=0.0, mottle=0.2, smudge=0.05, grain=0.1,
                                grain_scale=500.0, ao=0.3, bevel=0.0),
    # braided cable sleeving
    'rubber':       lambda n: L(n, (0.022, 0.022, 0.025), rough=0.62, var=0.1, mottle=0.2, smudge=0.1, grain=0.6,
                                grain_scale=900.0, ao=0.4, bevel=0.0, sheen=0.3),
    'mli_silver':   lambda n: _mli(n, (0.86, 0.86, 0.84)),
    'mli_gold':     lambda n: _mli(n, (0.92, 0.60, 0.20), rough=0.2, tape=(0.86, 0.86, 0.84)),
    'mli_gold_dome': lambda n: _mli(n, (0.95, 0.60, 0.16), rough=0.2, crinkle=0.95, scale=1.5, quilt=None, dark=0.32, ao=0.45),
    'mli_black':    lambda n: _mli(n, (0.03, 0.03, 0.032), rough=0.32, metal=0.0, crinkle=0.6),
    'mli_fine':     lambda n: _mli(n, (0.92, 0.62, 0.22), rough=0.2, scale=3.0, crinkle=0.5, quilt=0.22, tape=(0.86, 0.86, 0.84)),
    'mli_silver_fine': lambda n: _mli(n, (0.86, 0.86, 0.84), rough=0.22, scale=3.0, crinkle=0.5, quilt=0.26),
    'beta_cloth':   lambda n: _cloth(n),
    # ---- thermal ---------------------------------------------------------------------------
    'cc_fin':       lambda n: _hot(n, (0.030, 0.030, 0.032), 1250.0, 1000.0, 0.060, fins=True),
    'cc_pipe':      lambda n: _hot(n, (0.042, 0.042, 0.045), 1400.0, 1080.0, 0.16, rough=0.6),
    'cc_cold':      lambda n: L(n, (0.028, 0.028, 0.03), rough=0.75, var=0.05, ao=0.3, bevel=0.006),
    # white radiator coating: chalky, pitted, browned by years of ultraviolet
    'rad_white':    lambda n: L(n, (0.80, 0.80, 0.78), rough=0.72, var=0.06, tint=(0.74, 0.68, 0.54), tint_amt=0.5,
                                mottle=0.07, blotch=(0.60, 0.54, 0.42), blotch_amt=0.45, streak=0.25, smudge=0.07,
                                grain=0.06, grain_scale=500.0, ao=0.6, ao_dist=0.12, edge=0.45, edge_col=(0.6, 0.6, 0.6),
                                edge_metal=0.6, pits=1.3, warp=0.07, bevel=0.006, scratch=0.25,
                                scratch_col=(0.5, 0.5, 0.49), scratch_rough=0.05, patch=0.6, rim=0.3, rim_w=0.07),
    # plasma-facing ceramic: glazed, eroded pale where the exhaust touches it
    'tile':         lambda n: _tile(n, (0.035, 0.035, 0.04), 0.62, 0.16, width=0.008, wear=0.55),
    'tile_white':   lambda n: _tile(n, (0.70, 0.70, 0.68), 0.6, 0.25, width=0.008, wear=0.3, wear_col=(0.4, 0.38, 0.34)),
    # ---- sensors and optics -------------------------------------------------------------------
    'radar_face':   lambda n: _tile(n, (0.11, 0.12, 0.115), 0.55, 0.055, width=0.005, depth=0.35, tile_var=0.06),
    'glass_dark':   lambda n: _glass(n),
    'glass_coated': lambda n: _glass(n, base=(0.01, 0.006, 0.02), film=310.0),
    'mirror_gold':  lambda n: _mirror(n, (1.0, 0.83, 0.52)),
    'mirror':       lambda n: _mirror(n, (0.95, 0.95, 0.96)),
    # ---- markings ---------------------------------------------------------------------------------
    'hazard':       lambda n: _stripes(n, (0.78, 0.55, 0.02), (0.02, 0.02, 0.02)),
    'stencil_black': lambda n: _stencil(n, (0.025, 0.025, 0.028)),
    'stencil_white': lambda n: _stencil(n, (0.85, 0.85, 0.83)),
    'stencil_red':  lambda n: _stencil(n, (0.55, 0.03, 0.02)),
    'plume':        lambda n: _plume(n),
    'plasma_core':  lambda n: _flat(n, (0.0, 0.0, 0.0), rough=1.0, emit=(1.0, 0.55, 0.85), emit_strength=6.0),
    # ---- fittings ------------------------------------------------------------------------------------
    'kapton':       lambda n: _mli(n, (0.80, 0.47, 0.08), rough=0.26, metal=0.75, scale=2.5, crinkle=0.45, quilt=None, dark=0.2),
    # glass-epoxy laminate: visible cloth, translucent green resin
    'g10':          lambda n: L(n, (0.30, 0.38, 0.14), rough=0.42, var=0.08, mottle=0.1, blotch=(0.40, 0.36, 0.14),
                                blotch_amt=0.4, smudge=0.1, grain=0.2, grain_scale=450.0, grain_stretch=6.0, ao=0.4,
                                bevel=0.004, coat=0.4),
    'connector':    lambda n: L(n, (0.09, 0.10, 0.08), metal=1.0, rough=0.4, var=0.06, mottle=0.08, smudge=0.1, grain=0.1,
                                grain_scale=900.0, ao=0.4, edge=0.6, edge_col=(0.6, 0.6, 0.6), edge_metal=1.0, edge_w=0.008,
                                bevel=0.003),
    'anod_blue':    lambda n: L(n, (0.03, 0.12, 0.55), metal=1.0, rough=0.3, var=0.1, mottle=0.08, smudge=0.1, grain=0.08,
                                grain_scale=900.0, ao=0.4, edge=0.7, edge_col=(0.75, 0.75, 0.77), edge_metal=1.0, edge_w=0.008,
                                bevel=0.003),
    'anod_red':     lambda n: L(n, (0.55, 0.04, 0.04), metal=1.0, rough=0.3, var=0.1, mottle=0.08, smudge=0.1, grain=0.08,
                                grain_scale=900.0, ao=0.4, edge=0.7, edge_col=(0.75, 0.75, 0.77), edge_metal=1.0, edge_w=0.008,
                                bevel=0.003),
    'anod_gold':    lambda n: L(n, (0.80, 0.56, 0.20), metal=1.0, rough=0.32, var=0.1, mottle=0.08, smudge=0.1, grain=0.08,
                                grain_scale=900.0, ao=0.4, edge=0.6, edge_col=(0.75, 0.75, 0.77), edge_metal=1.0, edge_w=0.008,
                                bevel=0.004),
    # braided stainless hose
    'braid':        lambda n: L(n, (0.46, 0.46, 0.48), metal=1.0, rough=0.45, var=0.05, mottle=0.1, smudge=0.1, grain=0.7,
                                grain_scale=700.0, ao=0.4, bevel=0.0),
    'light_red':    lambda n: _flat(n, (0.05, 0.0, 0.0), rough=0.3, emit=(1.0, 0.06, 0.03), emit_strength=6.0),
    'light_green':  lambda n: _flat(n, (0.0, 0.05, 0.0), rough=0.3, emit=(0.05, 1.0, 0.2), emit_strength=6.0),
    'light_white':  lambda n: _flat(n, (0.05, 0.05, 0.05), rough=0.3, emit=(1.0, 0.95, 0.85), emit_strength=8.0),
}


def M(name):
    if name not in _cache:
        _cache[name] = REG[name](name)
    return _cache[name]
