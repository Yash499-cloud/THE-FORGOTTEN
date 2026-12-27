extends SceneTree
## Renders the opening cinematic stills and the main-menu backdrop from the real
## OpeningCinematic scene (no mockups). Run with xvfb + software Vulkan.
## -s res://Scripts/Editor/render_cinematic_shots.gd -- <out_dir>

const SHOTS := [
	{"name": "menu_backdrop", "t": 5.4, "hide_ui": true},
	{"name": "opening_01_reveal", "t": 5.2, "hide_ui": false},
	{"name": "opening_02_push_in", "t": 8.6, "hide_ui": false},
	{"name": "opening_03_protagonist", "t": 11.6, "hide_ui": false},
	{"name": "opening_04_entrance", "t": 14.2, "hide_ui": false},
	{"name": "opening_05_title", "t": 19.2, "hide_ui": false},
]


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out_dir := args[0] if args.size() > 0 else "/content/shots"
	DirAccess.make_dir_recursive_absolute(out_dir)
	var ps: PackedScene = load("res://Scenes/Cinematic/OpeningCinematic.tscn")
	if ps == null:
		push_error("[SHOTS] cannot load OpeningCinematic.tscn")
		quit(1)
		return
	var opening := ps.instantiate()
	get_root().add_child(opening)
	opening.set_process(false)
	# Freeze the auto timeline at once: software rendering is slow and the cinematic
	# must not advance into gameplay while still images are captured.
	opening.call("qa_freeze_at", 0.0, true)
	for k in 3:
		await process_frame
	for s in SHOTS:
		opening.call("qa_freeze_at", float(s["t"]), bool(s["hide_ui"]))
		for k in 8:
			await process_frame
		await RenderingServer.frame_post_draw
		var img := get_root().get_texture().get_image()
		var path := out_dir.path_join(String(s["name"]) + ".png")
		img.save_png(path)
		print("[CINE_SHOT] ", path, " ", img.get_width(), "x", img.get_height())
	opening.queue_free()
	for k in 3:
		await process_frame
	quit(0)
