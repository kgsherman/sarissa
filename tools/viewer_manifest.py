"""Gathers the manifests of the ships a viewer shows into one file, in the viewer's axes.

    python tools/viewer_manifest.py <out.json> <ship> [<ship> ...]

Each ships/<ship>/<ship>_<variant>.json was written by tools/build.py when the variant was saved. The
ships use Blender's axes (+X nose, +Z dorsal); glTF, three.js and Godot use +Y up, so a point
(x, y, z) becomes (x, z, -y). Model files are expected under the name <ship>_<variant>.
"""
import sys, os, json, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def yup(v):
    return [v[0], v[2], -v[1]]


def main(out, ships):
    result = {"ships": []}
    for key in ships:
        files = sorted(glob.glob(os.path.join(ROOT, "ships", key, f"{key}_*.json")))
        if not files:
            raise SystemExit(f"no manifests for '{key}': build it with tools/build.py --ship {key} --save auto")
        variants = [json.load(open(f, encoding="utf-8")) for f in files]
        first = variants[0]
        ship = {"key": key, "name": first["name"], "tagline": first["tagline"], "common_specs": first["common_specs"],
                "notes": first["notes"], "variants": []}
        seen = {tuple(n) for n in first["notes"]}
        for m in variants:
            for n in m["notes"]:
                if tuple(n) not in seen:
                    seen.add(tuple(n))
                    ship["notes"].insert(-1, n)                 # keep the catch-all pattern last
            views = []
            for v in m["views"]:
                w = {"name": v["name"]}
                if "fit" in v:
                    w["fit"] = yup(v["fit"])
                    if "margin" in v:
                        w["margin"] = v["margin"]
                else:
                    w["pos"], w["tgt"] = yup(v["pos"]), yup(v["tgt"])
                views.append(w)
            ship["variants"].append({
                "key": m["variant"], "label": m["label"], "model": f"{key}_{m['variant']}", "specs": m["specs"],
                "length": m["length"], "stations": m["stations"], "views": views, "folds": m["folds"],
                "controls": [dict(c, axis=yup(c["axis"])) for c in m["controls"]],
            })
        # the order the ship's definition lists its variants in, if it says
        order = {m["variant"]: i for i, m in enumerate(variants)}
        ship["variants"].sort(key=lambda v: (v["key"] != "standard", order[v["key"]]))
        result["ships"].append(ship)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, ensure_ascii=False)
    print(f"wrote {out}: " + "; ".join(f"{s['key']} ({', '.join(v['key'] for v in s['variants'])})" for s in result["ships"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
