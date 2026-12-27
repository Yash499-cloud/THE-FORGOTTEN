extends SceneTree
## Renders the A07 scene with Godot itself (no Blender renders).
## Run: xvfb-run -a godot --path <project> --rendering-method mobile --rendering-driver vulkan \
##        --resolution 1280x720 -s res://Scripts/Editor/render_shots.gd -- <out_dir>
## Shot positions are in Blender metres converted to Godot (x, z, -y).

const SCENE := "res://Scenes/Areas/A07_Toy_Showroom.tscn"

# name, position (Godot), look-at target (Godot), vertical fov
const SHOTS := [
	{"name": "a07_01_hero_interior", "pos": Vector3(-48.3, 2.25, -93.5), "target": Vector3(-65.88, 1.27, -108.3), "fov": 64.7},
	{"name": "a07_02_wide_elevated", "pos": Vector3(-80.0, 5.4, -97.0), "target": Vector3(-62.0, 0.9, -112.0), "fov": 62.0},
	{"name": "a07_03_toy_display_detail", "pos": Vector3(-60.2, 1.45, -103.4), "target": Vector3(-66.1, 0.95, -108.55), "fov": 52.0},
	{"name": "a07_04_clue_board", "pos": Vector3(-63.2, 1.55, -112.4), "target": Vector3(-68.55, 1.05, -109.05), "fov": 55.0},
	{"name": "a07_05_exit_emergency", "pos": Vector3(-62.0, 1.7, -99.0), "target": Vector3(-79.0, 1.6, -119.0), "fov": 60.0},
]


func _initialize() -> void:
	_run()


func _run() -> void:
	var out_dir := "/content/renders"
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	DirAccess.make_dir_recursive_absolute(out_dir)
	var ps: PackedScene = load(SCENE)
	if ps == null:
		push_error("cannot load " + SCENE)
		quit(2)
		return
	var scene := ps.instantiate()
	get_root().add_child(scene)
	var cam := Camera3D.new()
	cam.near = 0.05
	cam.far = 90.0
	scene.add_child(cam)
	var attr := CameraAttributesPractical.new()
	attr.dof_blur_far_enabled = true
	attr.dof_blur_far_distance = 24.0
	attr.dof_blur_far_transition = 14.0
	attr.dof_blur_amount = 0.03
	cam.attributes = attr
	# let the reflection probe update and textures settle
	for i in 6:
		await process_frame
	for s in SHOTS:
		cam.fov = float(s["fov"])
		cam.look_at_from_position(s["pos"], s["target"], Vector3.UP)
		cam.make_current()
		for i in 10:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := get_root().get_texture().get_image()
		var path := out_dir.path_join(String(s["name"]) + ".png")
		img.save_png(path)
		print("[GODOT_SHOT] ", path, " ", img.get_width(), "x", img.get_height())
	quit(0)
