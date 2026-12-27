extends CharacterBody3D
## THE FORGOTTEN - first-person player controller.
## CharacterBody3D with a smoothed mouse/touch look, walk/sprint/crouch, gentle
## head motion, first-person gloved arms + torch, battery and interaction input.

signal flashlight_changed(is_on: bool, battery: float)
signal interact_requested
signal footstep(is_metal: bool, intensity: float)

const WALK_SPEED := 3.1
const SPRINT_SPEED := 5.2
const CROUCH_SPEED := 1.75
const EYE_STAND := 1.64
const EYE_CROUCH := 1.02
const CAPSULE_STAND := 1.74
const CAPSULE_CROUCH := 1.16
const LOOK_SMOOTH := 20.0
const BASE_FOV := 77.0
const BATTERY_DRAIN := 0.16  # percent per second: about 10 minutes of light

var control_enabled: bool = true
var touch_move: Vector2 = Vector2.ZERO
var touch_sprint: bool = false
var crouched: bool = false
var sprinting: bool = false
var battery: float = 100.0
var flashlight_on: bool = true
var current_room: String = "A01"

var _head: Node3D = null
var _camera: Camera3D = null
var _arms: Node3D = null
var _anim: AnimationPlayer = null
var _flashlight: SpotLight3D = null
var _fill: OmniLight3D = null
var _col: CollisionShape3D = null
var _capsule: CapsuleShape3D = null
var _yaw_target: float = 0.0
var _pitch_target: float = 0.0
var _yaw_cur: float = 0.0
var _pitch_cur: float = 0.0
var _crouch_blend: float = 0.0
var _bob_phase: float = 0.0
var _bob_weight: float = 0.0
var _step_accum: float = 0.0
var _land_dip: float = 0.0
var _was_on_floor: bool = true
var _air_velocity_before: float = 0.0
var _current_anim: String = ""
var _oneshot_anim: String = ""
var _oneshot_timer: float = 0.0
var _arms_base_pos: Vector3 = Vector3.ZERO
var _look_delta_smooth: Vector2 = Vector2.ZERO
var _flash_sway: float = 0.0
var _debug_force_anim: String = ""


func _ready() -> void:
	name = "Player"
	collision_layer = 2
	collision_mask = 1
	floor_snap_length = 0.4
	floor_max_angle = deg_to_rad(48.0)
	floor_stop_on_slope = true
	safe_margin = 0.02
	max_slides = 6
	up_direction = Vector3.UP

	_capsule = CapsuleShape3D.new()
	_capsule.radius = 0.32
	_capsule.height = CAPSULE_STAND
	_col = CollisionShape3D.new()
	_col.name = "PlayerCapsule"
	_col.shape = _capsule
	_col.position = Vector3(0, CAPSULE_STAND * 0.5, 0)
	add_child(_col)

	_head = Node3D.new()
	_head.name = "Head"
	_head.position = Vector3(0, EYE_STAND, 0)
	add_child(_head)
	_camera = Camera3D.new()
	_camera.name = "PlayerCamera"
	_camera.fov = BASE_FOV
	_camera.near = 0.045
	_camera.far = 140.0
	_head.add_child(_camera)
	# Activate the camera only after it is in the tree.
	_camera.current = true
	_camera.make_current()
	_build_arms()
	_build_flashlight()
	_apply_quality()
	Game.settings_changed.connect(_apply_quality)
	if not Game.has_arg("--no-intro-ui"):
		pass
	set_flashlight(flashlight_on, true)


func _build_arms() -> void:
	var path := "res://Assets/Characters/Protagonist/fp_arms.glb"
	if not ResourceLoader.exists(path):
		push_error("[PLAYER] fp_arms.glb missing")
		return
	var scene: PackedScene = load(path)
	_arms = scene.instantiate()
	_arms.name = "FPArms"
	_arms.position = Vector3.ZERO
	_camera.add_child(_arms)
	_arms_base_pos = _arms.position
	for mi in _arms.find_children("*", "MeshInstance3D", true, false):
		var mesh := mi as MeshInstance3D
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mesh.extra_cull_margin = 3.0
	_anim = _arms.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _anim != null:
		for an in ["FP_Idle", "FP_Walk", "FP_Run"]:
			if _anim.has_animation(an):
				_anim.get_animation(an).loop_mode = Animation.LOOP_LINEAR
		for an in ["FP_Flashing", "FP_Flashlight", "FP_Interact"]:
			if _anim.has_animation(an):
				_anim.get_animation(an).loop_mode = Animation.LOOP_NONE
		if _anim.has_animation("FP_Idle"):
			_anim.play("FP_Idle")
			_current_anim = "FP_Idle"


func _build_flashlight() -> void:
	_flashlight = SpotLight3D.new()
	_flashlight.name = "Flashlight"
	_flashlight.position = Vector3(0.222, -0.185, -0.375)
	_flashlight.rotation_degrees = Vector3.ZERO
	_flashlight.light_color = Color(1.0, 0.86, 0.66)
	_flashlight.light_energy = 6.0
	_flashlight.light_specular = 0.9
	_flashlight.spot_range = 28.0
	_flashlight.spot_angle = 27.0
	_flashlight.spot_angle_attenuation = 0.75
	_flashlight.spot_attenuation = 1.05
	_flashlight.shadow_enabled = true
	_flashlight.shadow_bias = 0.035
	_flashlight.shadow_normal_bias = 1.5
	_flashlight.shadow_blur = 1.4
	_flashlight.light_volumetric_fog_energy = 0.0
	_camera.add_child(_flashlight)
	_fill = OmniLight3D.new()
	_fill.name = "FlashlightHandFill"
	_fill.position = Vector3(0.15, -0.22, -0.42)
	_fill.light_color = Color(1.0, 0.84, 0.64)
	_fill.light_energy = 0.22
	_fill.omni_range = 2.2
	_fill.omni_attenuation = 1.4
	_fill.shadow_enabled = false
	_camera.add_child(_fill)


func _apply_quality() -> void:
	if _flashlight != null:
		_flashlight.shadow_enabled = int(Game.settings.get("quality", 2)) >= 1
	var vp := get_viewport()
	if vp != null:
		vp.scaling_3d_scale = Game.quality_scale()


func set_control_enabled(enabled: bool) -> void:
	control_enabled = enabled
	if not enabled:
		touch_move = Vector2.ZERO
		touch_sprint = false
		sprinting = false
		_oneshot_timer = 0.0
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func set_view(yaw: float, pitch: float = 0.0) -> void:
	_yaw_target = yaw
	_pitch_target = clampf(pitch, deg_to_rad(-82.0), deg_to_rad(82.0))
	_yaw_cur = _yaw_target
	_pitch_cur = _pitch_target
	rotation.y = _yaw_cur
	if _camera != null:
		_camera.rotation.x = _pitch_cur


func get_yaw() -> float:
	return _yaw_target


func teleport(pos: Vector3, yaw: float, pitch: float = 0.0) -> void:
	global_position = pos
	velocity = Vector3.ZERO
	set_view(yaw, pitch)
	_bob_weight = 0.0
	_bob_phase = 0.0
	_land_dip = 0.0
	_air_velocity_before = 0.0
	if is_inside_tree():
		reset_physics_interpolation()


func add_look(delta_px: Vector2) -> void:
	if not control_enabled:
		return
	var sens: float = 0.0026 * float(Game.settings.get("sensitivity", 1.0))
	_yaw_target -= delta_px.x * sens
	_pitch_target = clampf(_pitch_target - delta_px.y * sens, deg_to_rad(-82.0), deg_to_rad(82.0))
	_look_delta_smooth = _look_delta_smooth.lerp(delta_px, 0.5)


func set_battery(value: float) -> void:
	battery = clampf(value, 0.0, 100.0)
	if battery <= 0.0 and flashlight_on:
		set_flashlight(false)
	flashlight_changed.emit(flashlight_on, battery)


func set_flashlight(on: bool, silent: bool = false) -> void:
	if on and battery <= 0.0:
		on = false
	var changed := on != flashlight_on
	flashlight_on = on
	if _flashlight != null:
		_flashlight.visible = on
	if _fill != null:
		_fill.visible = on
	if changed and not silent:
		Game.play_sfx("flashlight_click", -5.0, randf_range(0.96, 1.04))
		_flash_sway = 1.0
		if on:
			_play_oneshot("FP_Flashlight", 0.72)
	flashlight_changed.emit(flashlight_on, battery)


func toggle_flashlight() -> void:
	if battery <= 0.0:
		Game.play_sfx("ui_back", -10.0)
		return
	set_flashlight(not flashlight_on)


func toggle_crouch() -> void:
	if crouched:
		# Only stand up when there is head room above.
		if test_move(global_transform, Vector3(0, 0.55, 0)):
			Game.play_sfx("ui_back", -14.0)
			return
		crouched = false
	else:
		crouched = true
	Game.play_sfx("switch_click", -18.0, 0.7)


func _play_oneshot(anim_name: String, duration: float) -> void:
	if _anim != null and _anim.has_animation(anim_name):
		_current_anim = anim_name
		_anim.play(anim_name, 0.12)
		_anim.seek(0.0, true)
		_oneshot_anim = anim_name
		_oneshot_timer = duration


func play_interact_animation() -> void:
	_play_oneshot("FP_Interact", 1.45)


func _unhandled_input(event: InputEvent) -> void:
	if not control_enabled or Game.is_transitioning():
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var mm := event as InputEventMouseMotion
		add_look(mm.relative)
	elif event.is_action_pressed("interact"):
		get_viewport().set_input_as_handled()
		interact_requested.emit()
	elif event.is_action_pressed("flashlight"):
		get_viewport().set_input_as_handled()
		toggle_flashlight()
	elif event.is_action_pressed("crouch"):
		get_viewport().set_input_as_handled()
		toggle_crouch()


func _physics_process(delta: float) -> void:
	# Smooth look toward the target.
	var k := 1.0 - exp(-LOOK_SMOOTH * delta)
	_yaw_cur = lerp_angle(_yaw_cur, _yaw_target, k)
	_pitch_cur = lerpf(_pitch_cur, _pitch_target, k)
	rotation.y = _yaw_cur
	if _camera != null:
		_camera.rotation.x = _pitch_cur

	# Input: keyboard + touch joystick.
	var mv := Vector2.ZERO
	if control_enabled:
		mv = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
		if touch_move.length() > 0.05:
			mv += touch_move
		mv = mv.limit_length(1.0)
	var want_sprint := control_enabled and (Input.is_action_pressed("sprint") or touch_sprint) and mv.y < -0.15 and not crouched

	# Crouch capsule blend.
	var target_blend := 1.0 if crouched else 0.0
	_crouch_blend = move_toward(_crouch_blend, target_blend, delta * 6.0)
	var cap_h := lerpf(CAPSULE_STAND, CAPSULE_CROUCH, _crouch_blend)
	if absf(_capsule.height - cap_h) > 0.001:
		_capsule.height = cap_h
		_col.position.y = cap_h * 0.5

	# Horizontal motion.
	var target_speed := CROUCH_SPEED if crouched else (SPRINT_SPEED if want_sprint else WALK_SPEED)
	var wish_dir := (transform.basis * Vector3(mv.x, 0.0, mv.y))
	wish_dir.y = 0.0
	if wish_dir.length() > 1.0:
		wish_dir = wish_dir.normalized()
	var horiz := Vector3(velocity.x, 0.0, velocity.z)
	if mv.length() > 0.05 and wish_dir.length() > 0.01:
		horiz = horiz.move_toward(wish_dir * target_speed, (18.0 if wish_dir.dot(horiz) >= 0.0 else 26.0) * delta)
	else:
		horiz = horiz.move_toward(Vector3.ZERO, 20.0 * delta)
	velocity.x = horiz.x
	velocity.z = horiz.z

	# Gravity / floor snap.
	if not is_on_floor():
		velocity.y -= 15.0 * delta
		_air_velocity_before = minf(_air_velocity_before, velocity.y)
	else:
		if not _was_on_floor:
			_land_dip = clampf(-_air_velocity_before * 0.011, 0.0, 0.11)
			_air_velocity_before = 0.0
		if velocity.y < 0.0:
			velocity.y = -0.5
	move_and_slide()

	# Landing recovery, bob weight, footsteps.
	_land_dip = move_toward(_land_dip, 0.0, delta * 0.55)
	var real_speed := Vector2(velocity.x, velocity.z).length()
	var moving := is_on_floor() and real_speed > 0.4 and mv.length() > 0.05 and control_enabled
	_bob_weight = move_toward(_bob_weight, 1.0 if moving else 0.0, delta * 5.0)
	if moving:
		_bob_phase += delta * (10.6 if want_sprint else (6.2 if crouched else 8.2)) * clampf(real_speed / WALK_SPEED, 0.55, 1.5)
		_step_accum += real_speed * delta
		var stride := 1.55 if want_sprint else (1.05 if crouched else 1.38)
		if _step_accum >= stride:
			_step_accum = 0.0
			var metal := current_room != "A01" and current_room != "A02"
			var intensity := 1.0 if want_sprint else (0.55 if crouched else 0.8)
			Game.play_sfx(("footstep_metal_" if metal else "footstep_concrete_") + str(randi_range(1, 4 if metal else 3)), -16.0 + 5.0 * intensity, randf_range(0.93, 1.07))
			footstep.emit(metal, intensity)
	else:
		_step_accum = minf(_step_accum, 0.6)
	_was_on_floor = is_on_floor()

	# Camera height, bob and subtle sway.
	var motion := Game.motion_scale()
	var eye_h := lerpf(EYE_STAND, EYE_CROUCH, _crouch_blend)
	_head.position = Vector3(0, eye_h, 0)
	var bob_y := sin(_bob_phase * 2.0) * 0.018 * _bob_weight * motion * (1.45 if want_sprint else 1.0)
	var bob_x := cos(_bob_phase) * 0.012 * _bob_weight * motion * (1.45 if want_sprint else 1.0)
	var roll := clampf(-_look_delta_smooth.x * 0.00045, -0.02, 0.02) * motion
	if _camera != null:
		_camera.position = Vector3(bob_x, bob_y - _land_dip * motion, 0)
		_camera.rotation.z = lerp_angle(_camera.rotation.z, roll, 1.0 - exp(-8.0 * delta))
	_look_delta_smooth = _look_delta_smooth.lerp(Vector2.ZERO, 1.0 - exp(-10.0 * delta))

	# Torch battery.
	if flashlight_on and control_enabled:
		battery = maxf(0.0, battery - BATTERY_DRAIN * delta)
		if battery <= 0.0:
			set_flashlight(false)
			Game.play_sfx("ui_back", -8.0)
		if int(Engine.get_physics_frames()) % 12 == 0:
			flashlight_changed.emit(flashlight_on, battery)
		# Slight torch breathing while moving so the beam feels handheld.
		if _flashlight != null:
			var sway := sin(_bob_phase) * 0.004 * _bob_weight * motion
			_flashlight.position = Vector3(0.222 + sway * 0.6, -0.185 + absf(sway), -0.375)

	_update_arms(delta, real_speed, want_sprint, moving)
	sprinting = want_sprint and real_speed > 3.4
	if _camera != null:
		var target_fov := BASE_FOV + (4.5 if sprinting else 0.0) - (3.0 if crouched else 0.0)
		_camera.fov = lerpf(_camera.fov, target_fov, 1.0 - exp(-6.0 * delta))


func _update_arms(delta: float, real_speed: float, want_sprint: bool, moving: bool) -> void:
	if _anim == null:
		return
	if _oneshot_timer > 0.0:
		_oneshot_timer -= delta
		if _oneshot_timer <= 0.0:
			_oneshot_timer = 0.0
			_current_anim = ""
	if _oneshot_timer <= 0.0:
		var target := "FP_Idle"
		if moving:
			target = "FP_Run" if want_sprint else "FP_Walk"
		if _debug_force_anim != "":
			target = _debug_force_anim
		if target != _current_anim:
			_current_anim = target
			if _anim.has_animation(target):
				_anim.play(target, 0.2)
				_anim.speed_scale = clampf(real_speed / (4.8 if target == "FP_Run" else (2.2 if target == "FP_Walk" else 1.0)), 0.65, 1.35)
	# Very light procedural sway on top of the baked arm actions (user setting aware).
	var motion := Game.motion_scale()
	_flash_sway = move_toward(_flash_sway, 0.0, delta * 3.0)
	var sway_x := clampf(_look_delta_smooth.x * 0.00018, -0.012, 0.012) * motion
	_arms.position = _arms_base_pos + Vector3(sway_x, -0.004 * _flash_sway * motion, 0.0)
	_arms.rotation.z = clampf(_look_delta_smooth.x * 0.00012, -0.02, 0.02) * motion

	if _anim != null and _anim.is_playing() and _oneshot_timer <= 0.0 and _current_anim in ["FP_Walk", "FP_Run"]:
		var target_speed2 := (4.8 if _current_anim == "FP_Run" else 2.2)
		_anim.speed_scale = clampf(real_speed / target_speed2, 0.65, 1.35)
	elif _anim != null and _oneshot_timer <= 0.0 and _current_anim == "FP_Idle":
		_anim.speed_scale = 1.0
