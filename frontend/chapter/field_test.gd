extends RefCounted

const KEYS := [KEY_UP, KEY_RIGHT, KEY_DOWN, KEY_LEFT, KEY_E, KEY_ESCAPE, KEY_F5, KEY_F9, KEY_1, KEY_2, KEY_R]


func run_test(game: Node, directory: String) -> void:
	if not game.dispatch("offline").denied:
		game.get_tree().quit(1)
		return
	var request: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("input.json")))
	if request.get("play", false):
		await play(game, directory, request)
		return
	var rows: Array = []
	var cast := bool(request.get("cast", false))
	if cast:
		game.set_process(false)
	for op: String in request.steps:
		var code := int(op.substr(1))
		for down: bool in [true,false]:
			var key := InputEventKey.new()
			key.keycode = KEYS[code]
			key.shift_pressed = op.begins_with("t")
			key.pressed = down
			Input.parse_input_event(key)
			Input.flush_buffered_events()
		var poses: Array = []
		if cast:
			for duration: float in [0.0, 0.055, 0.05, 0.05, 0.1, 1.21]:
				game.advance_cast(duration)
				var sample: Array = []
				for actor in game.actors + ([game.resident] if game.resident else []):
					sample.append([actor.name, actor.sprite.frame, actor.position.x, actor.position.z,
						[actor.sprite.offset.x, actor.sprite.offset.y], actor.sprite.pixel_size])
				poses.append(sample)
				if request.capture and op.begins_with("t") and poses.size() == 5:
					await game.capture_png(directory.path_join("turn-%d.png" % code))
		# Observe the ordinary movement and follow loop after the leader reaches the tile.
		while not cast and game.actors[0].position != game.spot(0):
			await game.get_tree().process_frame
		var screen: Vector2 = game.town_camera.unproject_position(game.spot(0))
		var viewport: Vector2 = game.get_viewport().get_visible_rect().size
		if not Rect2(Vector2.ZERO, viewport).has_point(screen):
			push_error("Leader outside viewport")
			game.get_tree().quit(1)
			return
		var s: Dictionary = game.last_state
		rows.append([game.result,game.last_event,s.field,game.view_key,s.facing,
			game.following.x,game.following.z])
		if cast:
			rows[-1].append(poses)
	if request.capture:
		await game.get_tree().process_frame
		RenderingServer.force_draw.call_deferred()
		await game.capture_png(directory.path_join("field.png"))
	var out := FileAccess.open(directory.path_join("output.json"),FileAccess.WRITE)
	out.store_string(JSON.stringify(rows))
	out.close()
	game.get_tree().quit()


# Real key events through the shipped screens. Each entry is a key, typed text or a capture.
func play(game: Node, directory: String, request: Dictionary) -> void:
	var rows: Array = []
	for op: String in request.steps:
		if op.begins_with("shot:"):
			if request.capture:
				await game.get_tree().process_frame
				RenderingServer.force_draw.call_deferred()
				await game.capture_png(directory.path_join(op.substr(5) + ".png"))
			continue
		var keys: Array = [op]
		if op.begins_with("type:"): keys = Array(op.substr(5).split(""))
		for name: String in keys:
			var key := InputEventKey.new()
			key.shift_pressed = name.begins_with("Shift+")
			key.keycode = OS.find_keycode_from_string(name.trim_prefix("Shift+"))
			if op.begins_with("type:"): key.unicode = name.unicode_at(0)
			for down: bool in [true, false]:
				key.pressed = down
				Input.parse_input_event(key)
				Input.flush_buffered_events()
		var frames := 0
		while not game.settled():
			frames += 1
			if frames > 2000:
				push_error("Screen never settled after " + op)
				game.get_tree().quit(1)
				return
			await game.get_tree().process_frame
		var s: Dictionary = game.last_state
		rows.append({"key": op, "mode": game.mode, "focus": game.focus, "result": game.result, "event": game.last_event,
			"map": s.map, "bytes": s.bytes, "coins": s.coins, "notice": game.notice,
			"goal": game.panel.objective(s), "prompt": game.panel.prompt(game, s),
			"text": game.page_text() if game.mode in ["talk", "intro"] else ""})
	var out := FileAccess.open(directory.path_join("output.json"), FileAccess.WRITE)
	out.store_string(JSON.stringify(rows))
	out.close()
	game.get_tree().quit()
