"""Lists the render jobs for a ship, for tools/render_all.sh (plain Python, no Blender).

    python tools/stills.py <ship> <set|all> <variant>

Reads STILLS and VARIANTS straight from the text of ships/<ship>/ship.py. Prints one job per line:
    <file prefix> <deploy> <save|nosave> <camera,camera,...> <output folder>
The first fully deployed job is the one that also saves the .blend and its manifest.
"""
import ast, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DEFAULT = {"wide": [("cruise", 1.0, ["hero_front", "hero_rear", "side", "top"])]}


def literal(tree, name, default):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return default


def main(ship, which, variant):
    tree = ast.parse(open(os.path.join(ROOT, "ships", ship, "ship.py"), encoding="utf-8").read())
    stills = literal(tree, "STILLS", DEFAULT)
    variants = list(literal(tree, "VARIANTS", {"standard": {}}))
    variant = variant or variants[0]
    if variant not in variants:
        raise SystemExit(f"{ship} has no variant '{variant}' (it has: {', '.join(variants)})")
    out = os.path.join(ROOT, "ships", ship, "renders") + ("" if variant == variants[0] else "/" + variant)
    saved = False
    for name, jobs in stills.items():
        for prefix, deploy, cams in jobs:
            cams = [c.split("@")[0] for c in cams if "@" not in c or c.split("@")[1] == variant]
            save = not saved and deploy >= 1.0
            saved = saved or save
            if cams and which in ("all", name):
                print(prefix, deploy, "save" if save else "nosave", ",".join(cams), out.replace("\\", "/"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "all", sys.argv[3] if len(sys.argv) > 3 else "")
