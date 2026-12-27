extends SceneTree
## Godot-rendered screenshots for the visual-polish stage (all 4 chapters + priority areas).
## Run: xvfb-run -a godot --path <project> --rendering-method mobile --rendering-driver vulkan \
##        --resolution 1280x720 --audio-driver Dummy -s res://Scripts/Editor/polish_shots.gd -- <out_dir> [start] [count]
## Writes <out_dir>/shots_measure.json with per-shot draw calls / primitives / objects.

const SHOTS := [
	# --- priority areas (stage: Visual Polish)
	{"name": "polish_a02_parking", "scene": "res://Scenes/Areas/Area_A02_Abandoned_Parking_Lot.tscn"},
	{"name": "polish_a03_checkpoint", "scene": "res://Scenes/Areas/Area_A03_Security_Checkpoint.tscn"},
	{"name": "polish_a08_assembly", "scene": "res://Scenes/Areas/Area_A08_Assembly_Hall.tscn"},
	{"name": "polish_a14_pipes", "scene": "res://Scenes/Areas/Area_A14_Pipe_Network.tscn"},
	{"name": "polish_a15_water", "scene": "res://Scenes/Areas/Area_A15_Water_Treatment_Facility.tscn"},
	{"name": "polish_a16_tunnels", "scene": "res://Scenes/Areas/Area_A16_Flooded_Tunnels.tscn"},
	{"name": "polish_a17_elevator", "scene": "res://Scenes/Areas/Area_A17_Cargo_Elevator.tscn"},
	{"name": "polish_a19_research", "scene": "res://Scenes/Areas/Area_A19_Research_Wing.tscn"},
	{"name": "polish_a20_chambers", "scene": "res://Scenes/Areas/Area_A20_Experiment_Chambers.tscn"},
	{"name": "polish_a21_medical", "scene": "res://Scenes/Areas/Area_A21_Medical_Section.tscn"},
	{"name": "polish_a24_core", "scene": "res://Scenes/Areas/Area_A24_The_Core.tscn"},
	# --- chapter set (same shots as render_chapter_shots.gd, refreshed)
	{"name": "ch01_a05_main_reception", "scene": "res://Scenes/Areas/Area_A05_Main_Reception.tscn"},
	{"name": "ch02_a07_toy_showroom", "scene": "res://Scenes/Areas/Area_A07_Toy_Showroom.tscn"},
	{"name": "ch02_a11_toy_testing_arena", "scene": "res://Scenes/Areas/Area_A11_Toy_Testing_Arena.tscn"},
	{"name": "ch02_c07_showroom_corridor", "scene": "res://Scenes/Corridors/Corridor_C07_Showroom_Corridor.tscn"},
	{"name": "ch01_s01_office_storage", "scene": "res://Scenes/SecretRooms/Secret_S01_Office_Storage_Room.tscn"},
]


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out_dir := "/content/renders_polish"
	var start := 0
	var count := SHOTS.size()
	if args.size() > 0:
		out_dir = args[0]
	if args.size() > 1:
		start = int(args[1])
	if args.size() > 2:
		count = int(args[2])
	DirAccess.make_dir_recursive_absolute(out_dir)
	var end: int = min(start + count, SHOTS.size())
	var results: Array = []
	for i in range(start, end):
		var s: Dictionary = SHOTS[i]
		var t0 := Time.get_ticks_usec()
		var ps: PackedScene = load(s["scene"])
		if ps == null:
			push_error("cannot load " + String(s["scene"]))
			continue
		var scene := ps.instantiate()
		get_root().add_child(scene)
		var load_ms := (Time.get_ticks_usec() - t0) / 1000.0
		var cam := scene.find_child("MainCamera", true, false) as Camera3D
		if cam == null:
			push_error("no MainCamera in " + String(s["scene"]))
			scene.queue_free()
			continue
		cam.current = true
		for k in 12:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := get_root().get_texture().get_image()
		var path := out_dir.path_join(String(s["name"]) + ".png")
		img.save_png(path)
		var rec := {
			"name": s["name"], "scene": s["scene"], "load_ms": load_ms,
			"draw_calls": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
			"primitives": int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
			"objects": int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)),
			"video_mem_used_bytes": int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED)),
			"static_mem_bytes": int(Performance.get_monitor(Performance.MEMORY_STATIC)),
		}
		results.append(rec)
		print("[GODOT_SHOT] ", path, " ", img.get_width(), "x", img.get_height(), " draw_calls=", rec["draw_calls"], " prims=", rec["primitives"], " load_ms=", load_ms)
		scene.queue_free()
		for k in 3:
			await process_frame
	var jf := FileAccess.open(out_dir.path_join("shots_measure_%d_%d.json" % [start, end - 1]), FileAccess.WRITE)
	jf.store_string(JSON.stringify(results, " "))
	quit(0)
