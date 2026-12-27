extends SceneTree
## Godot-rendered screenshots for every chapter (plus a corridor and a secret room).
## Run: xvfb-run -a godot --path <project> --rendering-method mobile --rendering-driver vulkan \
##        --resolution 1280x720 --audio-driver Dummy -s res://Scripts/Editor/render_chapter_shots.gd -- <out_dir> [start] [count]

const SHOTS := [
	{"name": "ch01_a05_main_reception", "scene": "res://Scenes/Areas/Area_A05_Main_Reception.tscn"},
	{"name": "ch01_a03_security_checkpoint", "scene": "res://Scenes/Areas/Area_A03_Security_Checkpoint.tscn"},
	{"name": "ch01_s01_office_storage", "scene": "res://Scenes/SecretRooms/Secret_S01_Office_Storage_Room.tscn"},
	{"name": "ch02_a07_toy_showroom", "scene": "res://Scenes/Areas/Area_A07_Toy_Showroom.tscn"},
	{"name": "ch02_a11_toy_testing_arena", "scene": "res://Scenes/Areas/Area_A11_Toy_Testing_Arena.tscn"},
	{"name": "ch03_a15_water_treatment", "scene": "res://Scenes/Areas/Area_A15_Water_Treatment_Facility.tscn"},
	{"name": "ch03_a17_cargo_elevator", "scene": "res://Scenes/Areas/Area_A17_Cargo_Elevator.tscn"},
	{"name": "ch02_c07_showroom_corridor", "scene": "res://Scenes/Corridors/Corridor_C07_Showroom_Corridor.tscn"},
	{"name": "ch04_a21_medical_section", "scene": "res://Scenes/Areas/Area_A21_Medical_Section.tscn"},
	{"name": "ch04_a24_the_core", "scene": "res://Scenes/Areas/Area_A24_The_Core.tscn"},
]


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out_dir := "/content/renders_world"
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
	for i in range(start, end):
		var s: Dictionary = SHOTS[i]
		var ps: PackedScene = load(s["scene"])
		if ps == null:
			push_error("cannot load " + String(s["scene"]))
			continue
		var scene := ps.instantiate()
		get_root().add_child(scene)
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
		print("[GODOT_SHOT] ", path, " ", img.get_width(), "x", img.get_height())
		scene.queue_free()
		for k in 3:
			await process_frame
	quit(0)
