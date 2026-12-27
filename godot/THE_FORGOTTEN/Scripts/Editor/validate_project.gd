extends SceneTree
## Headless validation of the full Godot 4.8 world.
## Run: godot --headless --path <project> -s res://Scripts/Editor/validate_project.gd
## Writes Documentation/godot_validation_report.json and exits 0 on PASS.

const WORLD_JSON := "res://Settings/world_build.json"
const OUT := "res://Documentation/godot_validation_report.json"


func _initialize() -> void:
	var report := _run()
	var f := FileAccess.open(OUT, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(report, " "))
	print("[GODOT_VALIDATE] ", "PASS" if report["pass"] else "FAIL", " ", JSON.stringify(report["summary"]))
	if not report["pass"]:
		for e in report["errors"].slice(0, 30):
			print("[GODOT_VALIDATE_ERR] ", e)
	quit(0 if report["pass"] else 1)


func _run() -> Dictionary:
	var errors: Array = []
	var w := FileAccess.open(WORLD_JSON, FileAccess.READ)
	if w == null:
		return {"pass": false, "errors": ["missing world_build.json"], "summary": {}}
	var world: Dictionary = JSON.parse_string(w.get_as_text())
	var rooms: Array = world["rooms"]
	var ids := {}
	var room_scenes := {}
	var total_meshes := 0
	var total_surfaces := 0
	var total_tris := 0
	var total_lights := 0
	var total_shadow := 0
	var total_colliders := 0
	var missing_overrides := 0
	var missing_shapes := 0
	var missing_glb := 0
	var loaded_rooms := 0
	var unknown_mats := {}

	for raw in rooms:
		var r: Dictionary = raw
		ids[r["id"]] = r
		room_scenes[r["scene_name"]] = r
		if not ResourceLoader.exists(String(r["glb"])):
			missing_glb += 1
			errors.append("missing glb " + String(r["glb"]))
		if String(r.get("collision_glb", "")) != "" and not ResourceLoader.exists(String(r["collision_glb"])):
			missing_glb += 1
			errors.append("missing collision glb " + String(r["collision_glb"]))
		if not ResourceLoader.exists(String(r["scene_path"])):
			errors.append("missing scene " + String(r["scene_path"]))
			continue
		var ps: PackedScene = load(String(r["scene_path"]))
		if ps == null:
			errors.append("cannot load " + String(r["scene_path"]))
			continue
		var inst: Node = ps.instantiate()
		loaded_rooms += 1
		for c in inst.find_children("*", "MeshInstance3D", true, false):
			var mi := c as MeshInstance3D
			if mi.mesh == null:
				continue
			total_meshes += 1
			for s in mi.mesh.get_surface_count():
				total_surfaces += 1
				var m := mi.get_active_material(s)
				if m == null:
					missing_overrides += 1
				else:
					var p := m.resource_path
					if not p.begins_with("res://Assets/Materials/"):
						unknown_mats[m.resource_name] = true
					if p.begins_with("res://Assets/Materials/"):
						missing_overrides += 0
				var arr := mi.mesh.surface_get_arrays(s)
				var idx = arr[Mesh.ARRAY_INDEX]
				if idx != null:
					total_tris += idx.size() / 3
		var col_count := 0
		for cc in inst.find_children("*", "CollisionShape3D", true, false):
			var cs := cc as CollisionShape3D
			col_count += 1
			if cs.shape == null:
				missing_shapes += 1
		total_colliders += col_count
		if col_count == 0:
			errors.append("no collision in " + String(r["scene_name"]))
		for l in inst.find_children("*", "Light3D", true, false):
			total_lights += 1
			if (l as Light3D).shadow_enabled:
				total_shadow += 1
		inst.free()

	# chapters
	var chapter_info := []
	for raw_ch in world["chapters"]:
		var ch: Dictionary = raw_ch
		if not ResourceLoader.exists(String(ch["scene_path"])):
			errors.append("missing chapter " + String(ch["scene_path"]))
			continue
		var ps2: PackedScene = load(String(ch["scene_path"]))
		if ps2 == null:
			errors.append("cannot load chapter " + String(ch["scene_path"]))
			continue
		var inst2: Node = ps2.instantiate()
		var names := []
		for c in inst2.get_children():
			names.append(String(c.name))
		var missing: Array = []
		for rn in ch["rooms"]:
			if not names.has(rn):
				missing.append(rn)
		if missing.size() > 0:
			errors.append("chapter " + String(ch["scene_name"]) + " missing rooms " + JSON.stringify(missing))
		var cam_ok := inst2.find_child("ChapterCamera", true, false) != null
		if not cam_ok:
			errors.append("chapter camera missing in " + String(ch["scene_name"]))
		chapter_info.append({"name": ch["scene_name"], "rooms": names.size(), "expected": ch["rooms"].size(), "camera": cam_ok})
		inst2.free()

	# Boot + project main scene
	var main_scene := String(ProjectSettings.get_setting("application/run/main_scene"))
	if main_scene != "res://Scenes/Boot/Boot.tscn":
		errors.append("main_scene is not Boot.tscn: " + main_scene)
	var boot := FileAccess.get_file_as_string("res://Scripts/World/boot.gd")
	if not boot.contains("Chapter01_TheArrival.tscn"):
		errors.append("boot.gd does not point to Chapter01_TheArrival.tscn")
	if not ResourceLoader.exists("res://Scenes/Boot/Boot.tscn"):
		errors.append("Boot.tscn missing")

	# portals / connectivity
	var portals: Array = world["portals"]
	for p in portals:
		if not ids.has(p["from"]) or not ids.has(p["to"]):
			errors.append("portal %s has unknown room (%s -> %s)" % [p["id"], p["from"], p["to"]])
	var counts: Dictionary = world["counts"]
	if int(counts["areas"]) != 24:
		errors.append("area count != 24: %d" % int(counts["areas"]))
	if int(counts["corridors"]) != 24:
		errors.append("corridor count != 24: %d" % int(counts["corridors"]))
	if int(counts["secret_rooms"]) != 6:
		errors.append("secret count != 6: %d" % int(counts["secret_rooms"]))
	if portals.size() != 53:
		errors.append("portal count != 53: %d" % portals.size())

	# puzzle + secret-room manifests
	var pm_text := FileAccess.get_file_as_string("res://Documentation/manifests/unity_puzzle_room_manifest.json")
	var puzzle_info := {}
	if pm_text == "":
		errors.append("puzzle manifest missing")
	else:
		var pm: Dictionary = JSON.parse_string(pm_text)
		var puzzles: Array = pm.get("puzzles", [])
		puzzle_info["puzzles"] = puzzles.size()
		puzzle_info["hidden_documents"] = int(pm.get("counts", {}).get("hidden_documents", 0))
		if puzzles.size() != 8:
			errors.append("puzzle count != 8: %d" % puzzles.size())
		for pz in puzzles:
			for loc in pz.get("locations", []):
				if not ids.has(loc.get("area", "")):
					errors.append("puzzle %s location area missing: %s" % [pz.get("id", "?"), loc.get("area", "?")])
		for sr in pm.get("secret_rooms", []):
			if not ids.has(sr.get("id", "")):
				errors.append("manifest secret room missing: " + String(sr.get("id", "?")))

	# materials present
	var mat_count := 0
	for fn in DirAccess.get_files_at("res://Assets/Materials"):
		if fn.ends_with(".tres"):
			mat_count += 1
	if mat_count < 53:
		errors.append("materials count < 53: %d" % mat_count)

	var summary := {
		"rooms_loaded": loaded_rooms, "rooms_expected": rooms.size(),
		"areas": int(counts["areas"]), "corridors": int(counts["corridors"]), "secret_rooms": int(counts["secret_rooms"]),
		"portals": portals.size(), "chapters": chapter_info.size(),
		"mesh_instances": total_meshes, "surfaces": total_surfaces, "triangles": total_tris,
		"lights": total_lights, "shadowed_lights": total_shadow, "collision_shapes": total_colliders,
		"missing_material_overrides": missing_overrides, "missing_collision_shapes": missing_shapes,
		"missing_glb_or_collision": missing_glb, "materials_on_disk": mat_count,
		"unknown_material_names": unknown_mats.keys(), "puzzles": puzzle_info,
	}
	return {"project": "THE FORGOTTEN", "engine": "Godot 4.8.stable", "pass": errors.is_empty(),
			"errors": errors, "summary": summary, "chapters": chapter_info}
