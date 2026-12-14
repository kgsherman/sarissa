"""Fingerprints a built ship so that two builds can be compared.

Inside Blender, on a saved .blend:
    blender --background --factory-startup ship.blend --python tools/fingerprint.py -- out.json
Comparing two fingerprints (plain Python, no Blender):
    python tools/fingerprint.py --compare before.json after.json

For every mesh object it records the vertex and face counts, the materials, and the bounding box,
centre and spread of its vertices in world space, at three points of the radiator animation. Two
builds match when every mesh object of one has a twin of the same name in the other with the same
numbers (to a tenth of a millimetre). Empties may come and go: only what is drawn is compared.
"""
import sys, json

TOL = 1e-4


def record():
    import bpy
    import numpy as np
    out_path = sys.argv[sys.argv.index("--") + 1]
    s = bpy.context.scene
    frames = sorted({s.frame_start, (s.frame_start + s.frame_end) * 3 // 8, s.frame_end})
    objs = {}
    for fr in frames:
        s.frame_set(fr)
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type != 'MESH':
                continue
            me = o.data
            co = np.empty(len(me.vertices) * 3, dtype=np.float64)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            m = np.array(o.matrix_world, dtype=np.float64)
            w = co @ m[:3, :3].T + m[:3, 3]
            e = objs.setdefault(o.name, {
                "verts": len(me.vertices), "faces": len(me.polygons), "mesh": me.name,
                "materials": [sl.material.name if sl.material else "" for sl in o.material_slots], "at": {}})
            e["at"][str(fr)] = ([round(float(v), 5) for v in w.min(0)] + [round(float(v), 5) for v in w.max(0)]
                                + [round(float(v), 5) for v in w.mean(0)] + [round(float(v), 5) for v in w.std(0)]) if len(co) else []
    data = {
        "frames": frames,
        "objects": objs,
        "counts": {"objects": len(bpy.data.objects), "mesh_objects": len(objs),
                   "meshes": len({e["mesh"] for e in objs.values()}),
                   "faces": sum(e["faces"] for e in objs.values()),
                   "materials": len({m for e in objs.values() for m in e["materials"]}),
                   "empties": sum(o.type == 'EMPTY' for o in bpy.data.objects),
                   "actions": len(bpy.data.actions)},
        "empties": sorted(o.name for o in bpy.data.objects if o.type == 'EMPTY'),
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    print("FINGERPRINT", out_path, data["counts"])


def compare(a_path, b_path):
    a, b = json.load(open(a_path)), json.load(open(b_path))
    print(f"before: {a['counts']}")
    print(f"after:  {b['counts']}")
    A, B = a["objects"], b["objects"]
    missing = sorted(set(A) - set(B))
    extra = sorted(set(B) - set(A))
    changed = []
    for name in sorted(set(A) & set(B)):
        x, y = A[name], B[name]
        why = []
        for k in ("verts", "faces", "materials"):
            if x[k] != y[k]:
                why.append(f"{k} {x[k]} -> {y[k]}" if k != "materials" else "materials differ")
        if a["frames"] != b["frames"]:
            why.append("frames differ")
        else:
            worst = 0.0
            for fr in x["at"]:
                for p, q in zip(x["at"][fr], y["at"].get(fr, [])):
                    worst = max(worst, abs(p - q))
            if worst > TOL:
                why.append(f"geometry moved by up to {worst:.4f} m")
        if why:
            changed.append((name, "; ".join(why)))
    shared_a = len(A) - len({e["mesh"] for e in A.values()})
    shared_b = len(B) - len({e["mesh"] for e in B.values()})
    print(f"mesh objects: {len(A)} before, {len(B)} after; missing {len(missing)}, extra {len(extra)}, changed {len(changed)}")
    for n in missing[:15]:
        print("  missing:", n)
    for n in extra[:15]:
        print("  extra:  ", n)
    for n, w in changed[:25]:
        print("  changed:", n, "-", w)
    if shared_a != shared_b:
        print(f"  instancing differs: {shared_a} objects shared a mesh before, {shared_b} after")
    gone = sorted(set(a["empties"]) - set(b["empties"]))
    if gone:
        print("  empties no longer present:", ", ".join(gone[:12]), "..." if len(gone) > 12 else "")
    ok = not (missing or extra or changed) and shared_a == shared_b and a["counts"]["actions"] == b["counts"]["actions"]
    print("IDENTICAL" if ok else "DIFFERENT")
    return ok


if __name__ == "__main__":
    if "--compare" in sys.argv:
        i = sys.argv.index("--compare")
        sys.exit(0 if compare(sys.argv[i + 1], sys.argv[i + 2]) else 1)
    record()
