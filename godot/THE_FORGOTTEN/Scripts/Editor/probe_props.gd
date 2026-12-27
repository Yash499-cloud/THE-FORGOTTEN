extends SceneTree
## Probe: which material names do prop GLBs use, and do they match Assets/Materials?
## Run: godot --headless --path <project> -s res://Scripts/Editor/probe_props.gd

func _initialize() -> void:
	var mats := {}
	for fn in DirAccess.get_files_at("res://Assets/Materials"):
		if fn.ends_with(".tres"):
			var m: Material = load("res://Assets/Materials/" + fn)
			if m != null:
				mats[m.resource_name] = fn
	var unresolved := {}
	var resolved := {}
	var checked := 0
	for fn in DirAccess.get_files_at("res://Assets/Props"):
		if not fn.ends_with(".glb") or "_LOD" in fn or fn.begins_with("COL_"):
			continue
		var ps: PackedScene = load("res://Assets/Props/" + fn)
		if ps == null:
			continue
		checked += 1
		var inst: Node = ps.instantiate()
		for c in inst.find_children("*", "MeshInstance3D", true, false):
			var mi := c as MeshInstance3D
			if mi == null or mi.mesh == null:
				continue
			for s in mi.mesh.get_surface_count():
				var m := mi.get_active_material(s)
				if m == null:
					continue
				var nm := String(m.resource_name)
				var key := nm
				if not mats.has(key):
					key = nm.split(".")[0]
				if mats.has(key):
					resolved[key] = true
				else:
					unresolved[nm] = true
		inst.free()
	print("[PROBE] props=", checked, " resolved=", resolved.size(), " unresolved=", unresolved.size())
	print("[PROBE] RESOLVED: ", JSON.stringify(resolved.keys()))
	print("[PROBE] UNRESOLVED: ", JSON.stringify(unresolved.keys()))
	quit(0)
