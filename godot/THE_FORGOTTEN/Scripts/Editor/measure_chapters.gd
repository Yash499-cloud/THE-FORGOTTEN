extends SceneTree
## Measures the 4 chapter scenes under a rendering driver (software Vulkan on the CPU Colab runtime).
## Run: xvfb-run -a godot --path <project> --rendering-method mobile --rendering-driver vulkan \
##        --resolution 1280x720 --audio-driver Dummy -s res://Scripts/Editor/measure_chapters.gd -- <out_json>
## Draw-call / primitive / object counts come from Godot Performance monitors at the chapter camera.
## These are API-level counts from llvmpipe (software Vulkan) - NOT phone FPS.

const CHAPTERS := [
	"res://Scenes/Chapters/Chapter01_TheArrival.tscn",
	"res://Scenes/Chapters/Chapter02_ThePlayground.tscn",
	"res://Scenes/Chapters/Chapter03_TheDescent.tscn",
	"res://Scenes/Chapters/Chapter04_TheForgottenTruth.tscn",
]


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out_path := "/content/chapter_measure.json"
	if args.size() > 0:
		out_path = args[0]
	var results: Array = []
	for ch_path in CHAPTERS:
		var t0 := Time.get_ticks_usec()
		var ps: PackedScene = load(ch_path)
		var ch := ps.instantiate()
		get_root().add_child(ch)
		var load_ms := (Time.get_ticks_usec() - t0) / 1000.0
		var cam := ch.find_child("ChapterCamera", true, false) as Camera3D
		cam.current = true
		var meshes := 0
		var surfaces := 0
		var tris := 0
		var lights := 0
		var shadowed := 0
		for n in ch.find_children("*", "MeshInstance3D", true, false):
			var mi := n as MeshInstance3D
			if mi.mesh == null:
				continue
			meshes += 1
			for s in mi.mesh.get_surface_count():
				surfaces += 1
				var arr := mi.mesh.surface_get_arrays(s)
				var idx = arr[Mesh.ARRAY_INDEX]
				if idx != null:
					tris += idx.size() / 3
		for l in ch.find_children("*", "Light3D", true, false):
			lights += 1
			if (l as Light3D).shadow_enabled:
				shadowed += 1
		for k in 14:
			await process_frame
		await RenderingServer.frame_post_draw
		var rec := {
			"chapter": ch_path.get_file(),
			"load_ms": load_ms,
			"mesh_instances": meshes, "surfaces": surfaces, "triangles": tris,
			"lights": lights, "shadowed_lights": shadowed,
			"draw_calls": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
			"primitives": int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
			"objects": int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)),
			"video_mem_used_bytes": int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)),
			"static_mem_bytes": int(Performance.get_monitor(Performance.MEMORY_STATIC)),
			"fps_sw_vulkan": int(Performance.get_monitor(Performance.TIME_FPS)),
		}
		results.append(rec)
		print("[GODOT_CH_MEASURE] ", JSON.stringify(rec))
		ch.queue_free()
		for k in 4:
			await process_frame
	var f := FileAccess.open(out_path, FileAccess.WRITE)
	f.store_string(JSON.stringify(results, " "))
	quit(0)
