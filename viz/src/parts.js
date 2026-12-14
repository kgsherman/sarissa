// Plain-language names for the objects in a model, looked up from the Blender object name.
// The table comes from the ship's manifest (ships.json, "notes"): [pattern, title, description],
// first match wins. "%s" in a title is replaced by the pattern's first capture group.
const compiled = new WeakMap();

/** Returns [title, description] for a Blender object name. */
export function describePart(name, notes) {
  if (!compiled.has(notes)) compiled.set(notes, notes.map(([pattern]) => new RegExp(pattern)));
  const res = compiled.get(notes);
  for (let i = 0; i < notes.length; i++) {
    const m = res[i].exec(name);
    if (m) return [notes[i][1].replace('%s', m[1] ?? ''), notes[i][2]];
  }
  return [name.replace(/_/g, ' '), ''];
}
