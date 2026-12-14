extends RefCounted
## Plain-language names for the objects in a model, looked up from the Blender object name.
##
## The table comes from the ship's manifest (ships.json, "notes"): [pattern, title, description],
## first match wins. "%s" in a title is replaced by the pattern's first capture group.

static var _compiled := {}        # pattern -> RegEx


## Returns [title, description] for a Blender object name.
static func describe(part_name: String, notes: Array) -> PackedStringArray:
	for row: Array in notes:
		var pattern: String = row[0]
		if not _compiled.has(pattern):
			_compiled[pattern] = RegEx.create_from_string(pattern)
		var m: RegExMatch = (_compiled[pattern] as RegEx).search(part_name)
		if m != null:
			var title: String = row[1]
			if title.contains("%s"):
				title = title % m.get_string(1)
			return PackedStringArray([title, row[2]])
	return PackedStringArray([part_name.replace("_", " "), ""])
