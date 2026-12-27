extends Node
## THE FORGOTTEN - boot loader.
## Opens the main menu. Chapter 1 (The Arrival) is reached through New Game and
## the opening cinematic, or through Continue using the latest checkpoint.
## QA / diagnostic flags (user args after --):
##   --skip-menu                 open the playable world directly (automated tests)
##   --diag-test=a01             Test A: original A01 directly, no menu/save/cinematic
##   --diag-test=opening_only    Test B: opening cinematic only, then a 2D result card
##   --diag-test=full_flow       Test C: normal menu -> New Game flow
##   --diag                      show the 2D flow diagnostic panel

const CHAPTER01 := "res://Scenes/Chapters/Chapter01_TheArrival.tscn"


func _ready() -> void:
	var test := Game.arg_value("--diag-test=", "")
	Game.flow_log("BOOT", "skip_menu=%s diag_test=%s chapter01=%s" % [str(Game.has_arg("--skip-menu")), test if test != "" else "-", CHAPTER01])
	if test == "a01":
		await Game.test_direct_a01()
	elif test == "opening_only":
		await Game.test_opening_only()
	elif Game.has_arg("--skip-menu"):
		Game.diag_test = ""
		Game.current_chapter = 1
		Game.current_room = "A01"
		await Game.change_scene(Game.GAME_WORLD, "DESCENDING INTO THE DARK...", "", 0.2, Game.FlowState.LOADING_WORLD)
	else:
		if test != "":
			Game.diag_test = test
		await Game.goto_main_menu(true)
