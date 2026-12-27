extends SceneTree
## Read-only audit: per-room mesh/triangle/light/prop counts + prop GLB inventory (AABB, tris).
## Run: godot --headless --path <project> -s res://Scripts/Editor/audit_rooms.gd

const WORLD_JSON := "res://Settings/world_build.json"
const OUT := "res://Documentation/godot_room_audit.json"
const PROP_DIR := "res://Assets/Props/"


func _initialize() -> void:
	var res := _run()
	var f := FileAccess.open(OUT, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(res, " "))
	print("[AUDIT] rooms=", res["rooms"].size(), " props=", res["props"].size())
	quit(0)


func _run() -> Dictionary:
	var world: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(WORLD_JSON))
	var rooms_out := []
	for raw in world["rooms"]:
		var r: Dictionary = raw
		var ps: PackedScene = load(String(r["scene_path"]))
		if ps == null:
			continue
		var inst: Node = ps.instantiate()
		var meshes := 0
		var tris := 0
		var surfaces := 0
		for c in inst.find_children("*", "MeshInstance3D", true, false):
			var mi := c as MeshInstance3D
			if mi == null or mi.mesh == null:
				continue
			meshes += 1
			for s in mi.mesh.get_surface_count():
				surfaces += 1
				var arr := mi.mesh.surface_get_arrays(s)
				var idx = arr[Mesh.ARRAY_INDEX]
				if idx != null:
					tris += idx.size() / 3
		var lights := 0
		var shadowed := 0
		for l in inst.find_children("*", "Light3D", true, false):
			lights += 1
			if (l as Light3D).shadow_enabled:
				shadowed += 1
		var props := 0
		for p in inst.find_children("Props", "Node3D", true, false):
			props += p.get_child_count()
		rooms_out.append({
			"id": r["id"], "kind": r["kind"], "chapter": r["chapter"],
			"bounds_min": r["bounds_min"], "bounds_max": r["bounds_max"],
			"meshes": meshes, "tris": tris, "surfaces": surfaces,
			"lights": lights, "shadowed": shadowed, "prop_nodes": props
		})
		inst.free()

	var prop_out := []
	var da := DirAccess.open(PROP_DIR)
	var files := []
	for fn in da.get_files():
		if fn.ends_with(".glb"):
			files.append(fn)
	files.sort()
	for fn in files:
		var pps: PackedScene = load(PROP_DIR + fn)
		if pps == null:
			continue
		var pi: Node = pps.instantiate()
		var root_node := Node3D.new()
		root_node.add_child(pi)
		get_root().add_child(root_node)
		var aabb := AABB()
		var first := true
		var ptris := 0
		var pmeshes := 0
		for c in pi.find_children("*", "MeshInstance3D", true, false):
			var mi := c as MeshInstance3D
			if mi == null or mi.mesh == null:
				continue
			pmeshes += 1
			for s in mi.mesh.get_surface_count():
				var arr := mi.mesh.surface_get_arrays(s)
				var idx = arr[Mesh.ARRAY_INDEX]
				if idx != null:
					ptris += idx.size() / 3
			var local_aabb := mi.get_aabb()
			var gt := mi.global_transform
			for i in 8:
				var corner := local_aabb.get_endpoint(i)
				var w := gt * corner
				if first:
					aabb = AABB(w, Vector3.ZERO)
					first = false
				else:
					aabb = aabb.expand(w)
		root_node.queue_free()
		prop_out.append({
			"file": fn, "meshes": pmeshes, "tris": ptris,
			"size": [aabb.size.x, aabb.size.y, aabb.size.z],
			"min": [aabb.position.x, aabb.position.y, aabb.position.z]
		})
	return {"rooms": rooms_out, "props": prop_out}
