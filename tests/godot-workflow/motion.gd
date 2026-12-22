extends SceneTree

# Empty clip for the timing contract only. No battle textures or gameplay callbacks.
const FRAME := Vector2i(64, 64)
const PIVOT := Vector2i(32, 64)


func _initialize() -> void:
	replay.call_deferred()


func replay() -> void:
	var args := OS.get_cmdline_user_args()
	var speed := int(args[0])
	var pending: Array = JSON.parse_string(FileAccess.get_file_as_string("res://events.json"))
	var shown: Array = []
	var sprite := Sprite2D.new()
	sprite.centered = false
	sprite.offset = -Vector2(PIVOT)
	root.add_child(sprite)
	var player := AnimationPlayer.new()
	sprite.add_child(player)
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var clip := Animation.new()
	clip.length = 0.24
	var library := AnimationLibrary.new()
	library.add_animation("cast", clip)
	player.add_animation_library("", library)
	player.speed_scale = speed
	shown.append(pending.pop_front()) # Charge spent starts the cast.
	player.play("cast")
	player.advance(0.08)
	var elapsed := roundi(player.current_animation_position * 1000)
	player.stop()
	if speed == 2 and args.has("--drop-last"):
		pending.pop_back()
	# Interrupt only the visual. Preserve the hit and the next actor's wait.
	while not pending.is_empty():
		shown.append(pending.pop_front())
	player.advance(0.5)
	var sole := sprite.offset + Vector2(FRAME.x / 2.0, FRAME.y)
	var result := [elapsed, player.is_playing(), sole.x, sole.y, shown]
	var output := FileAccess.open("res://result.json", FileAccess.WRITE)
	output.store_string(JSON.stringify(result))
	output.close()
	quit()
