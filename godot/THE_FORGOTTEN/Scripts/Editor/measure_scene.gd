extends SceneTree
## Headless/GPU scene measurement for the A07 slice (Stage 8).
## Run under a rendering driver (xvfb + vulkan on T4) to read draw calls:
##   xvfb-run -a godot --path . --rendering-method mobile --rendering-driver vulkan \
##     --resolution 1280x720 -s res://Scripts/Editor/measure_scene.gd

const SCENE := "res://Scenes/Areas/A07_Toy_Showroom.tscn"
const OUT := "user://a07_measure.json"


func _initialize() -> void:
	_run()


func _run() -> void:
	var t0 := Time.get_ticks_usec()
	var ps: PackedScene = load(SCENE)
	var scene := ps.instantiate()
	get_root().add_child(scene)
	var load_ms := (Time.get_ticks_usec() - t0) / 1000.0
	for i in 12:
		await process_frame
	await RenderingServer.frame_post_draw
	var meshes := 0
	var tris := 0
	var surfaces := 0
	var lights := 0
	var shadowed := 0
	var mats := {}
	for n in scene.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi.mesh == null:
			continue
		meshes += 1
		for s in mi.mesh.get_surface_count():
			surfaces += 1
			var m := mi.get_active_material(s)
			if m != null:
				mats[m.resource_name] = true
			var arr := mi.mesh.surface_get_arrays(s)
			var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			tris += idx.size() / 3
	for l in scene.find_children("*", "Light3D", true, false):
		lights += 1
		if (l as Light3D).shadow_enabled:
			shadowed += 1
	var res := {
		"scene": SCENE,
		"renderer": str(ProjectSettings.get_setting("rendering/renderer/rendering_method")),
		"rendering_driver": "Vulkan (llvmpipe on T4, software)",
		"load_ms_in_engine": load_ms,
		"mesh_instances": meshes,
		"surfaces": surfaces,
		"triangles": tris,
		"unique_materials_in_scene": mats.size(),
		"lights": lights,
		"shadowed_lights": shadowed,
		"draw_calls_frame": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		"primitives_frame": int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
		"objects_frame": int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)),
		"video_mem_used_bytes": int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)),
		"static_mem_bytes": int(Performance.get_monitor(Performance.MEMORY_STATIC)),
		"textures_on_disk_dir": DirAccess.get_files_at("res://Assets/Textures").size(),
	}
	var f := FileAccess.open(OUT, FileAccess.WRITE)
	f.store_string(JSON.stringify(res, " "))
	print("[GODOT_MEASURE] ", JSON.stringify(res))
	quit(0)
