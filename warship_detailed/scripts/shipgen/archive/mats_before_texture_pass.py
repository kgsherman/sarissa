"""Procedural material library. No image textures; everything is driven by object-space coordinates
and Cycles' per-island random value so that every separate plate gets its own slight finish."""
import bpy

_cache = {}
GLOW_NODES = []   # value nodes driving radiator glow, so it can be keyframed
GLOW = 1.0   # main-radiator heat glow multiplier (set before materials are first requested)
PLUME = 1.0  # exhaust brightness multiplier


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
        return self.geo().outputs['Random Per Island']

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

    def mul(self, a, b):
        return self.math('MULTIPLY', a, b)

    def map_range(self, v, a0, a1, b0, b1, smooth=False):
        n = self.new('ShaderNodeMapRange')
        if smooth:
            n.interpolation_type = 'SMOOTHSTEP'
        self.put(n.inputs[0], v)
        for i, val in zip((1, 2, 3, 4), (a0, a1, b0, b1)):
            self.put(n.inputs[i], val)
        return n.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        n = self.new('ShaderNodeVectorMath', operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs['Scale'], scale)
        return n.outputs[0]

    def mixc(self, fac, a, b, blend='MIX'):
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        self.put(n.inputs[0], fac)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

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

    def ramp(self, fac, stops):
        n = self.new('ShaderNodeValToRGB')
        self.put(n.inputs[0], fac)
        els = n.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (pos, c) in zip(els, stops):
            e.position = pos
            e.color = (c, c, c, 1.0) if isinstance(c, (int, float)) else (c[0], c[1], c[2], 1.0)
        return n.outputs[0]

    def lines(self, coord, period, width):
        """0..1 mask that is 1 on thin lines every `period` along a scalar coordinate."""
        fr = self.math('FRACT', self.math('DIVIDE', coord, period))
        d = self.math('ABSOLUTE', self.math('SUBTRACT', fr, 0.5))
        half = width / period / 2
        return self.map_range(d, 0.5 - half * 1.6, 0.5 - half * 0.4, 0.0, 1.0)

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
# generic builders
# ---------------------------------------------------------------------------
def _std(name, base, metal=0.0, rough=0.5, var=0.06, rvar=0.08, dirt=0.10, bevel=0.012,
         bump_scale=70.0, bump_str=0.05, coat=0.0, tint=None, tint_var=0.0, spec=0.5, blotch=0.35,
         pits=0.0, warp=0.0):
    b = NB(name)
    co = b.co()
    rnd = b.rand()
    rnd2 = b.math('FRACT', b.mul(rnd, 17.31))
    big = b.noise(co, scale=blotch, detail=5, rough=0.62)
    fine = b.noise(co, scale=bump_scale, detail=3, rough=0.6)
    col = b.rgb(base)
    if tint is not None and tint_var > 0:
        col = b.mixc(b.mul(rnd2, tint_var), col, b.rgb(tint))
    col = b.mixc(1.0, col, b.map_range(rnd, 0, 1, 1 - var, 1 + var), blend='MULTIPLY')
    col = b.mixc(1.0, col, b.map_range(big, 0.35, 0.8, 1.0, 1.0 - dirt), blend='MULTIPLY')
    height = fine
    if pits > 0:        # sparse micrometeoroid / debris pitting
        vn = b.new('ShaderNodeTexVoronoi')
        b.put(vn.inputs['Vector'], co)
        vn.inputs['Scale'].default_value = 13.0
        cr, _, _ = b.sep(vn.outputs['Color'])
        mask = b.math('GREATER_THAN', cr, 1.0 - 0.06 * pits)
        pit = b.mul(mask, b.map_range(vn.outputs['Distance'], 0.0, 0.17, 1.0, 0.0))
        col = b.mixc(b.mul(pit, 0.75), col, b.rgb((0.025, 0.025, 0.025)))
        height = b.math('SUBTRACT', fine, b.mul(pit, 4.0))
    b.set('Base Color', col)
    b.set('Metallic', metal)
    r = b.add(b.map_range(rnd2, 0, 1, rough - rvar, rough + rvar), b.map_range(fine, 0, 1, -0.05, 0.05))
    r = b.add(r, b.map_range(big, 0.4, 0.8, 0.0, 0.08))
    b.set('Roughness', b.math('MAXIMUM', r, 0.03))
    b.set('Specular IOR Level', spec)
    if coat:
        b.set('Coat Weight', coat)
        b.set('Coat Roughness', 0.1)
    nrm = b.bevel(bevel) if bevel > 0 else None
    if warp > 0:        # slight oil-canning of thin sheet, different on every panel
        wco = b.vmath('ADD', co, b.vmath('SCALE', b.rgb((7.3, 3.1, 5.7)), scale=rnd))
        nrm = b.bump(b.noise(wco, scale=0.9, detail=1.0, rough=0.4), strength=warp, distance=0.03, normal=nrm)
    b.set('Normal', b.bump(height, strength=bump_str, distance=0.004, normal=nrm))
    return b.mat


def _mli(name, base, rough=0.22, crinkle=0.75, metal=1.0, seam=1.2, scale=1.0, dark=0.25):
    b = NB(name)
    co = b.co()
    warp = b.noise(co, scale=1.3 * scale, detail=2, rough=0.5, color=True)
    co2 = b.vmath('ADD', co, b.vmath('SCALE', warp, scale=0.22))
    billow = b.noise(co2, scale=1.2 * scale, detail=3, rough=0.55, distortion=0.5)
    v1 = b.voronoi(co2, scale=6.5 * scale)
    v2 = b.voronoi(co2, scale=17.0 * scale)
    fine = b.noise(co, scale=55 * scale, detail=4, rough=0.7)
    h = b.add(b.add(b.mul(billow, 0.5), b.mul(v1, 0.33)), b.add(b.mul(v2, 0.12), b.mul(fine, 0.05)))
    if seam:
        sx, _, _ = b.sep(co)
        ln = b.lines(sx, seam, 0.035)
        h = b.math('SUBTRACT', h, b.mul(ln, 0.35))
    col = b.mixc(1.0, b.rgb(base), b.map_range(billow, 0.2, 0.8, 1.0 - dark, 1.0), blend='MULTIPLY')
    b.set('Base Color', col)
    b.set('Metallic', metal)
    b.set('Roughness', b.add(rough, b.map_range(fine, 0, 1, -0.06, 0.10)))
    b.set('Normal', b.bump(h, strength=crinkle, distance=0.045))
    return b.mat


def _cloth(name, base=(0.80, 0.80, 0.77)):
    b = NB(name)
    co = b.co()
    sx, sy, sz = b.sep(co)
    billow = b.noise(co, scale=1.6, detail=3, rough=0.5)
    weave = b.noise(co, scale=260, detail=1, rough=0.5)
    seam = b.lines(sx, 0.9, 0.03)
    h = b.math('SUBTRACT', b.add(b.mul(billow, 0.6), b.mul(weave, 0.03)), b.mul(seam, 0.5))
    col = b.mixc(1.0, b.rgb(base), b.map_range(billow, 0.2, 0.8, 0.86, 1.0), blend='MULTIPLY')
    col = b.mixc(b.mul(seam, 0.25), col, b.rgb((0.45, 0.45, 0.43)))
    b.set('Base Color', col)
    b.set('Roughness', 0.82)
    b.set('Sheen Weight', 0.25)
    b.set('Normal', b.bump(h, strength=0.5, distance=0.03))
    return b.mat


def _hot(name, base, t_root, t_tip, strength, rough=0.75):
    """Carbon-carbon radiator surface at operating temperature. Coolant enters at the wing root and
    cools on its way outboard, so temperature (and glow) fall off with distance from the ship axis."""
    b = NB(name)
    co = b.co()
    big = b.noise(co, scale=0.6, detail=3, rough=0.5)
    fine = b.noise(co, scale=90, detail=3, rough=0.6)
    col = b.mixc(1.0, b.rgb(base), b.map_range(fine, 0, 1, 0.8, 1.15), blend='MULTIPLY')
    b.set('Base Color', col)
    b.set('Roughness', rough)
    b.set('Metallic', 0.0)
    oi = b.new('ShaderNodeObjectInfo')
    _, ly, _ = b.sep(oi.outputs['Location'])
    dist = b.math('ABSOLUTE', ly)
    u = b.map_range(dist, 2.0, 14.5, 0.0, 1.0)
    bb = b.new('ShaderNodeBlackbody')
    b.put(bb.inputs[0], b.map_range(u, 0.0, 1.0, t_root, t_tip))
    fall = b.math('POWER', b.map_range(u, 0.0, 1.0, 1.0, 0.28), 2.0)
    b.set('Emission Color', bb.outputs[0])
    lvl = b.new('ShaderNodeValue')
    lvl.name = lvl.label = "GlowLevel"
    lvl.outputs[0].default_value = GLOW
    GLOW_NODES.append((b.nt, lvl))
    b.set('Emission Strength', b.mul(b.mul(b.mul(b.map_range(big, 0.2, 0.8, 0.8, 1.1), fall), strength), lvl.outputs[0]))
    b.set('Normal', b.bump(fine, strength=0.08, distance=0.004, normal=b.bevel(0.006)))
    return b.mat


def _grid(name, base, rough, period, width=0.006, depth=0.5, metal=0.0, bevel=0.01):
    """Flat surface with engraved square grid (radar faces, tile fields)."""
    b = NB(name)
    co = b.co()
    sx, sy, sz = b.sep(co)
    ln = b.math('MAXIMUM', b.lines(sx, period, width), b.math('MAXIMUM', b.lines(sy, period, width),
                                                              b.lines(sz, period, width)))
    rnd = b.rand()
    fine = b.noise(co, scale=120, detail=2, rough=0.5)
    col = b.mixc(1.0, b.rgb(base), b.map_range(fine, 0, 1, 0.85, 1.1), blend='MULTIPLY')
    col = b.mixc(b.mul(ln, 0.7), col, b.rgb((base[0] * 0.3, base[1] * 0.3, base[2] * 0.3)))
    col = b.mixc(1.0, col, b.map_range(rnd, 0, 1, 0.92, 1.08), blend='MULTIPLY')
    b.set('Base Color', col)
    b.set('Roughness', rough)
    b.set('Metallic', metal)
    h = b.math('SUBTRACT', 1.0, ln)
    b.set('Normal', b.bump(h, strength=depth, distance=0.004, normal=b.bevel(bevel) if bevel else None))
    return b.mat


def _stripes(name, c1, c2, period=0.3):
    b = NB(name)
    sx, sy, sz = b.sep(b.co())
    s = b.math('FRACT', b.math('DIVIDE', b.add(b.add(sx, sy), sz), period))
    m = b.math('GREATER_THAN', s, 0.5)
    b.set('Base Color', b.mixc(m, b.rgb(c1), b.rgb(c2)))
    b.set('Roughness', 0.55)
    b.set('Normal', b.bevel(0.006))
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
    b.set('Base Color', (base[0], base[1], base[2], 1.0))
    b.set('Roughness', 0.03)
    b.set('IOR', 1.52)
    b.set('Coat Weight', 1.0)
    b.set('Coat Roughness', 0.02)
    if film:
        b.set('Thin Film Thickness', film)
        b.set('Thin Film IOR', 1.38)
    return b.mat


def _mirror(name, base):
    b = NB(name)
    b.set('Base Color', (base[0], base[1], base[2], 1.0))
    b.set('Metallic', 1.0)
    b.set('Roughness', 0.012)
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
REG = {
    # armour / structure skins
    'panel_alu':    lambda n: _std(n, (0.70, 0.71, 0.72), metal=1.0, rough=0.52, var=0.07, rvar=0.05, dirt=0.10,
                                   tint=(0.72, 0.68, 0.60), tint_var=0.25, bevel=0.008, pits=1.0, warp=0.22),
    'paint_white':  lambda n: _std(n, (0.74, 0.74, 0.72), rough=0.52, var=0.05, rvar=0.06, dirt=0.14, bevel=0.012,
                                   pits=0.8, warp=0.08),
    'paint_grey':   lambda n: _std(n, (0.30, 0.32, 0.34), rough=0.5, var=0.06, rvar=0.06, dirt=0.15, bevel=0.012),
    'paint_dark':   lambda n: _std(n, (0.075, 0.08, 0.085), rough=0.5, var=0.08, rvar=0.06, dirt=0.2, bevel=0.01),
    'paint_yellow': lambda n: _std(n, (0.75, 0.50, 0.03), rough=0.5, var=0.03, bevel=0.008),
    'paint_red':    lambda n: _std(n, (0.50, 0.04, 0.03), rough=0.5, var=0.03, bevel=0.008),
    # metals
    'steel':        lambda n: _std(n, (0.66, 0.66, 0.68), metal=1.0, rough=0.20, var=0.05, rvar=0.06, dirt=0.06, bevel=0.01),
    'steel_satin':  lambda n: _std(n, (0.56, 0.56, 0.58), metal=1.0, rough=0.42, var=0.06, rvar=0.06, dirt=0.10, bevel=0.012),
    'alu':          lambda n: _std(n, (0.82, 0.83, 0.85), metal=1.0, rough=0.30, var=0.05, rvar=0.06, dirt=0.06, bevel=0.008),
    'titanium':     lambda n: _std(n, (0.42, 0.40, 0.38), metal=1.0, rough=0.38, var=0.05, rvar=0.05, dirt=0.08, bevel=0.008),
    'gunmetal':     lambda n: _std(n, (0.09, 0.09, 0.10), metal=1.0, rough=0.42, var=0.05, rvar=0.05, dirt=0.1, bevel=0.006),
    'tungsten':     lambda n: _std(n, (0.20, 0.20, 0.21), metal=1.0, rough=0.5, var=0.08, rvar=0.06, dirt=0.15, bevel=0.015),
    'copper':       lambda n: _std(n, (0.85, 0.45, 0.28), metal=1.0, rough=0.3, var=0.05, dirt=0.15, bevel=0.006),
    'niobium':      lambda n: _std(n, (0.30, 0.28, 0.27), metal=1.0, rough=0.33, var=0.05, dirt=0.25, bevel=0.004,
                                   tint=(0.20, 0.22, 0.34), tint_var=0.9),
    # composites / blankets
    'carbon':       lambda n: _std(n, (0.018, 0.018, 0.02), rough=0.36, var=0.1, rvar=0.06, dirt=0.0, bevel=0.006,
                                   coat=0.35, bump_scale=300, bump_str=0.03),
    'black_matte':  lambda n: _std(n, (0.01, 0.01, 0.011), rough=0.85, var=0.0, rvar=0.0, dirt=0.0, bevel=0.0),
    'rubber':       lambda n: _std(n, (0.02, 0.02, 0.022), rough=0.7, var=0.0, dirt=0.0, bevel=0.0),
    'mli_silver':   lambda n: _mli(n, (0.86, 0.86, 0.84)),
    'mli_gold':     lambda n: _mli(n, (0.92, 0.60, 0.20), rough=0.2),
    'mli_black':    lambda n: _mli(n, (0.03, 0.03, 0.032), rough=0.32, metal=0.0, crinkle=0.6),
    'mli_fine':     lambda n: _mli(n, (0.92, 0.62, 0.22), rough=0.2, scale=3.0, seam=0, crinkle=0.5),
    'mli_silver_fine': lambda n: _mli(n, (0.86, 0.86, 0.84), rough=0.22, scale=3.0, seam=0, crinkle=0.5),
    'beta_cloth':   lambda n: _cloth(n),
    # thermal
    'cc_fin':       lambda n: _hot(n, (0.028, 0.028, 0.03), 1250.0, 1000.0, 0.035),
    'cc_pipe':      lambda n: _hot(n, (0.04, 0.04, 0.042), 1400.0, 1080.0, 0.16, rough=0.6),
    'cc_cold':      lambda n: _std(n, (0.028, 0.028, 0.03), rough=0.75, var=0.05, dirt=0.0, bevel=0.006),
    'rad_white':    lambda n: _std(n, (0.86, 0.86, 0.84), rough=0.62, var=0.03, rvar=0.04, dirt=0.06, bevel=0.006),
    'tile':         lambda n: _grid(n, (0.035, 0.035, 0.04), 0.7, 0.16, width=0.008),
    # sensors / optics
    'radar_face':   lambda n: _grid(n, (0.11, 0.12, 0.115), 0.55, 0.055, width=0.005, depth=0.35),
    'glass_dark':   lambda n: _glass(n),
    'glass_coated': lambda n: _glass(n, base=(0.01, 0.006, 0.02), film=310.0),
    'mirror_gold':  lambda n: _mirror(n, (1.0, 0.83, 0.52)),
    'mirror':       lambda n: _mirror(n, (0.95, 0.95, 0.96)),
    # markings
    'hazard':       lambda n: _stripes(n, (0.78, 0.55, 0.02), (0.02, 0.02, 0.02)),
    'stencil_black': lambda n: _flat(n, (0.02, 0.02, 0.022), rough=0.6),
    'stencil_white': lambda n: _flat(n, (0.85, 0.85, 0.83), rough=0.6),
    'stencil_red':  lambda n: _flat(n, (0.55, 0.03, 0.02), rough=0.6),
    'plume':        lambda n: _plume(n),
    # detail-pass materials
    'kapton':       lambda n: _std(n, (0.80, 0.47, 0.08), metal=0.7, rough=0.28, var=0.05, dirt=0.05, bevel=0.0),
    'g10':          lambda n: _std(n, (0.33, 0.40, 0.16), rough=0.5, var=0.06, dirt=0.1, bevel=0.004),
    'connector':    lambda n: _std(n, (0.09, 0.10, 0.08), metal=1.0, rough=0.4, var=0.04, dirt=0.05, bevel=0.003),
    'anod_blue':    lambda n: _std(n, (0.03, 0.12, 0.55), metal=1.0, rough=0.3, var=0.04, dirt=0.05, bevel=0.003),
    'anod_red':     lambda n: _std(n, (0.55, 0.04, 0.04), metal=1.0, rough=0.3, var=0.04, dirt=0.05, bevel=0.003),
    'anod_gold':    lambda n: _std(n, (0.80, 0.56, 0.20), metal=1.0, rough=0.32, var=0.04, dirt=0.05, bevel=0.004),
    'braid':        lambda n: _std(n, (0.46, 0.46, 0.48), metal=1.0, rough=0.46, var=0.04, dirt=0.1, bevel=0.0,
                                   bump_scale=420, bump_str=0.35),
    'tile_white':   lambda n: _grid(n, (0.70, 0.70, 0.68), 0.6, 0.25, width=0.008, depth=0.5),
    'light_red':    lambda n: _flat(n, (0.05, 0.0, 0.0), rough=0.3, emit=(1.0, 0.06, 0.03), emit_strength=6.0),
    'light_green':  lambda n: _flat(n, (0.0, 0.05, 0.0), rough=0.3, emit=(0.05, 1.0, 0.2), emit_strength=6.0),
    'light_white':  lambda n: _flat(n, (0.05, 0.05, 0.05), rough=0.3, emit=(1.0, 0.95, 0.85), emit_strength=8.0),
    'plasma_core':  lambda n: _flat(n, (0.0, 0.0, 0.0), rough=1.0, emit=(1.0, 0.55, 0.85), emit_strength=6.0),
}


def M(name):
    if name not in _cache:
        _cache[name] = REG[name](name)
    return _cache[name]
