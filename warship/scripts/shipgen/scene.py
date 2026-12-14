"""Lighting, cameras and render settings."""
import bpy
import math
from math import radians
from mathutils import Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def setup_render(scene, samples=128, res=(1920, 1080), exposure=0.0, look=None, denoise=True):
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = (d.type == 'OPTIX')
        scene.cycles.device = 'GPU'
    except Exception as e:
        print("GPU setup failed, using CPU:", e)
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.015
    c.use_denoising = denoise
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
        c.denoising_use_gpu = True
    except Exception as e:
        print("denoiser:", e)
    c.max_bounces = 8
    c.diffuse_bounces = 4
    c.glossy_bounces = 6
    c.transmission_bounces = 4
    c.volume_bounces = 0
    c.sample_clamp_indirect = 8.0
    r = scene.render
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.image_settings.file_format = 'PNG'
    r.film_transparent = False
    vs = scene.view_settings
    try:
        vs.view_transform = 'AgX'
    except Exception as e:
        print("view transform:", e)
    if look:
        try:
            vs.look = look
        except Exception as e:
            print("look:", e)
    vs.exposure = exposure


def setup_world(scene, stars=0.0, ambient=0.0):
    w = bpy.data.worlds.new("Space")
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    bg.inputs['Strength'].default_value = 1.0
    if stars > 0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.inputs['Scale'].default_value = 420.0
        nt.links.new(tc.outputs['Generated'], vor.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs[1].default_value = 0.0
        mr.inputs[2].default_value = 0.035
        mr.inputs[3].default_value = 1.0
        mr.inputs[4].default_value = 0.0
        nt.links.new(vor.outputs['Distance'], mr.inputs[0])
        # random brightness per star
        pw = nt.nodes.new('ShaderNodeMath')
        pw.operation = 'POWER'
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(vor.outputs['Color'], sep.inputs[0])
        nt.links.new(sep.outputs[0], pw.inputs[0])
        pw.inputs[1].default_value = 6.0
        mul = nt.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        nt.links.new(mr.outputs[0], mul.inputs[0])
        nt.links.new(pw.outputs[0], mul.inputs[1])
        mul2 = nt.nodes.new('ShaderNodeMath')
        mul2.operation = 'MULTIPLY'
        nt.links.new(mul.outputs[0], mul2.inputs[0])
        mul2.inputs[1].default_value = stars
        add = nt.nodes.new('ShaderNodeMath')
        add.operation = 'ADD'
        nt.links.new(mul2.outputs[0], add.inputs[0])
        add.inputs[1].default_value = ambient
        nt.links.new(add.outputs[0], bg.inputs['Color'])
    else:
        bg.inputs['Color'].default_value = (ambient, ambient, ambient, 1.0)
    scene.world = w
    return w


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def add_sun(name, direction, strength, color=(1, 1, 1), angle_deg=0.53):
    """direction: vector the light travels along (from the sun toward the scene)."""
    li = bpy.data.lights.new(name, 'SUN')
    li.energy = strength
    li.color = color
    li.angle = radians(angle_deg)
    ob = bpy.data.objects.new(name, li)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = Vector(direction).normalized().to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_camera(name, loc, target, lens=85.0, clip=(1.0, 5000.0), sensor=36.0):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = sensor
    cam.clip_start, cam.clip_end = clip
    ob = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def render(scene, cam, path):
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


def setup_compositor(scene, bloom=0.25, threshold=1.5, size=0.45):
    """Subtle lens bloom so hot radiators and glints bleed a little, as they do through real optics."""
    try:
        ng = bpy.data.node_groups.new("ShipComp", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Threshold'].default_value = threshold
        gl.inputs['Strength'].default_value = bloom
        gl.inputs['Size'].default_value = size
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], out.inputs[0])
        scene.compositing_node_group = ng
        scene.render.use_compositing = True
    except Exception as e:
        print("WARN compositor setup failed:", e)


def setup_world_earth(scene, sun_travel_dir, sun_strength, nadir=(0, 0, -1), altitude_km=420.0,
                      tex_rot=(0.4, 1.3, 2.2), exposure=1.0):
    """World shader that ray-traces a procedural Earth below the ship: ocean, land, cloud decks,
    atmospheric limb. Because it is the world, it also lights the ship with correct earthshine."""
    w = bpy.data.worlds.new("LowEarthOrbit")
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    R = 6371.0
    H = R + altitude_km
    C = Vector(nadir).normalized() * H
    cc = H * H - R * R
    Ls = -Vector(sun_travel_dir).normalized()
    E = sun_strength / math.pi * exposure

    def new(idn, **props):
        n = nt.nodes.new(idn)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, sock)
        elif isinstance(v, (int, float)):
            try:
                sock.default_value = v
            except Exception:
                sock.default_value = (v, v, v)
        else:
            sock.default_value = tuple(v)[:len(sock.default_value)]

    def m(op, a, b=None, c=None, clamp=False):
        n = new('ShaderNodeMath', operation=op)
        n.use_clamp = clamp
        put(n.inputs[0], a)
        if b is not None:
            put(n.inputs[1], b)
        if c is not None:
            put(n.inputs[2], c)
        return n.outputs[0]

    def vm(op, a, b=None, scale=None):
        n = new('ShaderNodeVectorMath', operation=op)
        put(n.inputs[0], a)
        if b is not None:
            put(n.inputs[1], b)
        if scale is not None:
            put(n.inputs['Scale'], scale)
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH') else n.outputs[0]

    def smooth(v, a0, a1, b0=0.0, b1=1.0):
        n = new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        put(n.inputs[0], v)
        for i, val in zip((1, 2, 3, 4), (a0, a1, b0, b1)):
            n.inputs[i].default_value = val
        return n.outputs[0]

    def noise(v, scale, detail=4.0, rough=0.55, dist=0.0, color=False):
        n = new('ShaderNodeTexNoise')
        put(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        n.inputs['Distortion'].default_value = dist
        return n.outputs['Color'] if color else n.outputs[0]

    def mixc(f, a, b):
        n = new('ShaderNodeMix', data_type='RGBA')
        put(n.inputs[0], f)
        for i, v in ((6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                nt.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = (v[0], v[1], v[2], 1.0)
        return n.outputs[2]

    def cscale(c, f):
        n = new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        n.inputs[0].default_value = 1.0
        if isinstance(c, bpy.types.NodeSocket):
            nt.links.new(c, n.inputs[6])
        else:
            n.inputs[6].default_value = (c[0], c[1], c[2], 1.0)
        put(n.inputs[7], f)
        return n.outputs[2]

    def cadd(a, b):
        n = new('ShaderNodeMix', data_type='RGBA', blend_type='ADD')
        n.inputs[0].default_value = 1.0
        nt.links.new(a, n.inputs[6])
        nt.links.new(b, n.inputs[7])
        return n.outputs[2]

    tc = new('ShaderNodeTexCoord')
    d = vm('NORMALIZE', tc.outputs['Generated'])
    b = vm('DOT_PRODUCT', d, tuple(C))
    disc = m('SUBTRACT', m('MULTIPLY', b, b), cc)
    hit = m('MULTIPLY', m('GREATER_THAN', b, 0.0), m('GREATER_THAN', disc, 0.0))
    t = m('SUBTRACT', b, m('SQRT', m('MAXIMUM', disc, 0.0)))
    P = vm('SUBTRACT', vm('SCALE', d, scale=t), tuple(C))
    Nn = vm('SCALE', P, scale=1.0 / R)
    ndl = vm('DOT_PRODUCT', Nn, tuple(Ls))
    day = smooth(ndl, -0.06, 0.28)
    irr = m('MULTIPLY', m('MAXIMUM', ndl, 0.0), E)
    mu = m('MULTIPLY', vm('DOT_PRODUCT', Nn, d), -1.0)

    mp = new('ShaderNodeMapping')
    nt.links.new(Nn, mp.inputs['Vector'])
    mp.inputs['Rotation'].default_value = tex_rot
    q = mp.outputs[0]

    # surface: ocean + land
    land_n = noise(q, 1.7, detail=8, rough=0.56)
    land = smooth(land_n, 0.555, 0.60)
    veg = noise(q, 6.0, detail=6, rough=0.6)
    land_col = mixc(smooth(veg, 0.35, 0.65), (0.045, 0.07, 0.025), (0.24, 0.18, 0.10))
    ocean_col = mixc(smooth(noise(q, 9.0, detail=3), 0.3, 0.7), (0.004, 0.015, 0.05), (0.007, 0.028, 0.075))
    surf = mixc(land, ocean_col, land_col)
    # clouds. Large-scale coverage comes from unit-sphere coordinates; structure comes from a local
    # tangent frame measured in units of 100 km (keeps float precision for kilometre-scale detail).
    P0 = -Vector(nadir).normalized() * R
    ql = vm('SCALE', vm('SUBTRACT', P, tuple(P0)), scale=0.01)
    warp = noise(ql, 0.35, detail=3, rough=0.5, color=True)
    qw = vm('ADD', ql, vm('SCALE', warp, scale=1.6))
    c_lo = noise(q, 2.2, detail=3, rough=0.5)
    c_mid = noise(qw, 0.28, detail=9, rough=0.6, dist=0.5)
    c_fine = noise(qw, 2.6, detail=9, rough=0.66)
    cov = m('ADD', m('ADD', m('MULTIPLY', c_mid, 0.62), m('MULTIPLY', c_fine, 0.26)),
            m('MULTIPLY', m('SUBTRACT', c_lo, 0.5), 0.5))
    cloud = smooth(cov, 0.455, 0.60)
    thick = smooth(cov, 0.50, 0.78, 0.50, 0.88)
    cl_n = new('ShaderNodeCombineColor')
    for i in range(3):
        nt.links.new(thick, cl_n.inputs[i])
    surf = mixc(cloud, surf, cl_n.outputs[0])
    lit = cscale(surf, irr)
    # atmosphere: blue veil that thickens toward the limb
    haze = m('POWER', m('SUBTRACT', 1.0, m('MAXIMUM', mu, 0.0)), 3.0)
    veil = m('ADD', 0.03, m('MULTIPLY', haze, 0.5))
    atm = cscale((0.20, 0.42, 1.0), m('MULTIPLY', m('MULTIPLY', veil, day), E))
    lit = mixc(m('MULTIPLY', haze, 0.5), lit, cscale((0.30, 0.52, 1.0), m('MULTIPLY', day, E * 0.5)))
    earth = cadd(lit, atm)

    # thin glowing limb just above the horizon for rays that miss
    pd = m('SQRT', m('MAXIMUM', m('SUBTRACT', H * H, m('MULTIPLY', b, b)), 0.0))
    alt = m('SUBTRACT', pd, R)
    glow = m('EXPONENT', m('DIVIDE', m('MULTIPLY', alt, -1.0), 14.0))
    Tn = vm('NORMALIZE', vm('SUBTRACT', vm('SCALE', d, scale=b), tuple(C)))
    day_t = smooth(vm('DOT_PRODUCT', Tn, tuple(Ls)), -0.06, 0.28)
    limb_f = m('MULTIPLY', m('MULTIPLY', m('MINIMUM', glow, 1.0), day_t), m('GREATER_THAN', b, 0.0))
    limb = cscale((0.16, 0.38, 1.0), m('MULTIPLY', limb_f, E * 0.55))

    final = mixc(hit, limb, earth)
    nt.links.new(final, bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    scene.world = w
    return w


def frame_camera(cam, pts, aspect, margin=0.06, iters=5, fit_lens=True):
    """Re-aim (and optionally re-lens) a camera so the given world points fill the frame."""
    from mathutils import Vector as V
    hx = hy = 1.0
    for _ in range(iters):
        Rm = cam.rotation_euler.to_matrix()
        right, up, fwd = Rm.col[0], Rm.col[1], -Rm.col[2]
        xs, ys = [], []
        for p in pts:
            v = V(p) - cam.location
            zc = v.dot(fwd)
            if zc <= 0.1:
                continue
            xs.append(v.dot(right) / zc)
            ys.append(v.dot(up) / zc)
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        hx, hy = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
        nd = (fwd + right * cx + up * cy).normalized()
        q = V(fwd).rotation_difference(nd)
        cam.rotation_euler = (q @ cam.rotation_euler.to_quaternion()).to_euler()
    if fit_lens:
        half = cam.data.sensor_width / 2
        cam.data.lens = min(half / (hx * (1 + margin)), half / aspect / (hy * (1 + margin)))
    return cam.data.lens
