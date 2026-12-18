extends RefCounted

const KEYS := [KEY_UP, KEY_RIGHT, KEY_DOWN, KEY_LEFT, KEY_E, KEY_ESCAPE, KEY_F5, KEY_F9, KEY_1, KEY_2]


func run_test(game: Node, directory: String) -> void:
	if not game.dispatch("offline").denied:
		game.get_tree().quit(1)
		return
	var request: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("input.json")))
	var rows: Array = []
	for op: String in request.steps:
		var code := int(op.right(-1))
		for down: bool in [true,false]:
			var key := InputEventKey.new()
			key.keycode = KEYS[code]
			key.shift_pressed = op.begins_with("t")
			key.pressed = down
			Input.parse_input_event(key)
			Input.flush_buffered_events()
		# Observe the ordinary movement and follow loop after the leader reaches the tile.
		while game.actors[0].position != game.spot(0):
			await game.get_tree().process_frame
		var screen: Vector2 = game.town_camera.unproject_position(game.spot(0))
		var viewport: Vector2 = game.get_viewport().get_visible_rect().size
		if not Rect2(Vector2.ZERO, viewport).has_point(screen):
			push_error("Leader outside viewport")
			game.get_tree().quit(1)
			return
		var s: Dictionary = game.last_state
		rows.append([game.result,game.last_event,s.bytes,game.view_key,s.facing,
			game.following.x,game.following.z])
	if request.capture:
		await game.get_tree().process_frame
		RenderingServer.force_draw.call_deferred()
		await game.capture_png(directory.path_join("field.png"))
	var out := FileAccess.open(directory.path_join("output.json"),FileAccess.WRITE)
	out.store_string(JSON.stringify(rows))
	out.close()
	game.get_tree().quit()
