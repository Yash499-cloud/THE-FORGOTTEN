extends SceneTree
## Runtime measurement of representative world scenes (rendered, mobile renderer).
## Run under a rendering driver:
##   xvfb-run -a godot --path . --rendering-method mobile --rendering-driver vulkan \
##     --resolution 1280x720 --audio-driver Dummy -s res://Scripts/Editor/measure_world.gd
## Writes Documentation/godot_world_perf.json and prints [GODOT_PERF] lines.

const SCENES := [
	"res://Scenes/Areas/Area_A05_Main_Reception.tscn",
	"res://Scenes/Areas/Area_A17_Cargo_Elevator.tscn",
	"res://Scenes/Areas/Area_A24_The_Core.tscn",
	"res://Scenes/Corridors/Corridor_C07_Showroom_Corridor.tscn",
	"res://Scenes/Chapters/Chapter01_TheArrival.tscn",
	"res://Scenes/Chapters/Chapter02_ThePlayground.tscn",
	"res://Scenes/Chapters/Chapter03_TheDescent.tscn",
	"res://Scenes/Chapters/Chapter04_TheForgottenTruth.tscn",
]
const OUT := "res://Documentation/godot_world_perf.json"


func _initialize() -> void:
	_run()


func _run() -> void:
	var rows := []
	for path in SCENES:
		var t0 := Time.get_ticks_usec()
		var ps: PackedScene = load(path)
		if ps == null:
			continue
		var scene := ps.instantiate()
		get_root().add_child(scene)
		var load_ms := (Time.get_ticks_usec() - t0) / 1000.0
		var cam := scene.find_child("ChapterCamera", true, false)
		if cam == null:
			cam = scene.find_child("MainCamera", true, false)
		if cam != null:
			(cam as Camera3D).current = true
		for i in 14:
			await process_frame
		await RenderingServer.frame_post_draw
		var meshes := 0
		var tris := 0
		var lights := 0
		var shadowed := 0
		var mats := {}
		for n in scene.find_children("*", "MeshInstance3D", true, false):
			var mi := n as MeshInstance3D
			if mi == null or mi.mesh == null:
				continue
			meshes += 1
			for s in mi.mesh.get_surface_count():
				var m := mi.get_active_material(s)
				if m != null:
					mats[m.resource_name] = true
				var arr := mi.mesh.surface_get_arrays(s)
				var idx = arr[Mesh.ARRAY_INDEX]
				if idx != null:
					tris += idx.size() / 3
		for l in scene.find_children("*", "Light3D", true, false):
			lights += 1
			if (l as Light3D).shadow_enabled:
				shadowed += 1
		var row := {
			"scene": path,
			"load_ms": snappedf(load_ms, 0.1),
			"mesh_instances": meshes,
			"triangles": tris,
			"unique_materials": mats.size(),
			"lights": lights,
			"shadowed_lights": shadowed,
			"draw_calls_frame": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
			"primitives_frame": int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
			"objects_frame": int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)),
			"video_mem_used_bytes": int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)),
			"static_mem_bytes": int(Performance.get_monitor(Performance.MEMORY_STATIC)),
		}
		rows.append(row)
		print("[GODOT_PERF] ", JSON.stringify(row))
		scene.queue_free()
		for i in 4:
			await process_frame
	var f := FileAccess.open(OUT, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify({"renderer": "mobile", "driver": "lavapipe (software Vulkan, xvfb)", "rows": rows}, " "))
	quit(0)
