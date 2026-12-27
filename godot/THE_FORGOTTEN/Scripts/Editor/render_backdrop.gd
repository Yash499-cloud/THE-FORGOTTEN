extends SceneTree
## Renders the canonical A02 view and four cinematic camera candidates.
## Run: xvfb-run -a godot --path . --rendering-method mobile --rendering-driver vulkan --resolution 1280x720 \
##        --audio-driver Dummy -s res://Scripts/Editor/render_backdrop.gd -- <out_dir>

const VIEWS := [
	{"name": "a02_canonical", "mode": "camera"},
	{"name": "a02_wide", "pos": Vector3(7.0, 4.6, -8.5), "target": Vector3(-2.0, 2.2, -34.0), "fov": 55.0},
	{"name": "a02_mid", "pos": Vector3(2.0, 2.0, -15.0), "target": Vector3(-1.0, 2.4, -37.0), "fov": 58.0},
	{"name": "a02_close", "pos": Vector3(-1.5, 1.75, -25.0), "target": Vector3(0.0, 2.2, -42.0), "fov": 62.0},
	{"name": "a02_entrance", "pos": Vector3(0.5, 1.6, -35.0), "target": Vector3(0.0, 2.2, -47.0), "fov": 66.0},
	{"name": "a01_start", "scene": "res://Scenes/Areas/Area_A01_Forgotten_Forest_Road.tscn", "pos": Vector3(0.0, 1.7, 54.0), "target": Vector3(0.0, 2.4, 20.0), "fov": 72.0},
]


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out_dir := args[0] if args.size() > 0 else "/content/renders_bg"
	DirAccess.make_dir_recursive_absolute(out_dir)
	for v in VIEWS:
		var scene_path: String = String(v.get("scene", "res://Scenes/Areas/Area_A02_Abandoned_Parking_Lot.tscn"))
		var ps: PackedScene = load(scene_path)
		if ps == null:
			push_error("cannot load " + scene_path)
			continue
		var scene := ps.instantiate()
		get_root().add_child(scene)
		var env: Environment = null
		for we in scene.find_children("*", "WorldEnvironment", true, false):
			env = (we as WorldEnvironment).environment
			break
		var cam := Camera3D.new()
		if String(v.get("mode", "")) == "camera":
			var existing := scene.find_child("MainCamera", true, false) as Camera3D
			if existing != null:
				cam.position = existing.global_position
				cam.look_at_from_position(existing.global_position, existing.global_position - existing.global_transform.basis.z * 10.0, Vector3.UP)
				cam.fov = existing.fov
		else:
			cam.position = v["pos"]
			cam.look_at_from_position(v["pos"], v["target"], Vector3.UP)
			cam.fov = float(v["fov"])
		cam.near = 0.05
		cam.far = 140.0
		if env != null:
			cam.environment = env
		scene.add_child(cam)
		cam.current = true
		for k in 10:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := get_root().get_texture().get_image()
		var path := out_dir.path_join(String(v["name"]) + ".png")
		img.save_png(path)
		print("[BG_SHOT] ", path, " ", img.get_width(), "x", img.get_height())
		scene.queue_free()
		for k in 3:
			await process_frame
	quit(0)
