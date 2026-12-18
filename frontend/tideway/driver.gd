extends RefCounted

var game: Node


func press(key: int) -> void:
	for down: bool in [true,false]:
		var ev: InputEvent
		if game.reduced and key in game.PAD.values():
			var button := InputEventJoypadButton.new()
			button.button_index = game.PAD.find_key(key)
			button.pressed = down
			ev = button
		else:
			var keyboard := InputEventKey.new()
			keyboard.keycode = key
			keyboard.pressed = down
			ev = keyboard
		Input.parse_input_event(ev)
		Input.flush_buffered_events()


func run(client: Node, directory: String) -> void:
	game = client
	var request: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("request.json")))
	game.slot_root = directory
	var rows: Array = []
	if not game.native("socket_test").denied:
		push_error("socket control succeeded")
		game.get_tree().quit(1)
		return
	if request.reduced:
		press(KEY_Q)
		press(KEY_T)
	if game.reduced != request.reduced or game.text_scale_index != int(request.reduced):
		push_error("Settings shortcut failed")
		game.get_tree().quit(1)
		return
	for item: Dictionary in request.steps:
		var before: int = game.actions_taken
		var line: String = item.line
		if line == "save":
			press(KEY_F5)
		elif line != "title":
			for i in range(game.choices.size()):
				if game.choices[game.cursor][1] == line: break
				press(KEY_DOWN)
			if game.choices[game.cursor][1] != line:
				push_error("Inaccessible input %s at %s" % [line, item.get("step", "?")])
				game.get_tree().quit(1)
				return
			press(KEY_ENTER)
		if line != "title":
			if game.actions_taken != before + 1 or game.last_line != line:
				push_error("Input failed " + line)
				game.get_tree().quit(1)
				return
			var data: Dictionary = game.last_state
			rows.append([data.status,game.digest(str(data.bytes).hex_decode()).hex_encode(),data.events])
		if item.has("capture"):
			await game.get_tree().process_frame
			# A background window can skip drawing while process frames continue.
			# Schedule a draw after capture_png starts waiting for frame_post_draw.
			RenderingServer.force_draw.call_deferred()
			await game.capture_png(directory.path_join(item.capture + ".png"))
		if request.get("render",false):
			await game.get_tree().process_frame
			if request.reduced: await game.get_tree().process_frame
	if request.get("render",false):
		# From the ending, return to the title and start another journey.
		press(KEY_ENTER)
		if not game.title_screen:
			push_error("Could not return to title")
			game.get_tree().quit(1)
			return
		press(KEY_ENTER)
		if game.title_screen or game.last_state.place != 1 or game.last_state.flags:
			push_error("New journey retained progress")
			game.get_tree().quit(1)
			return
	var output := FileAccess.open(directory.path_join("rows.json"),FileAccess.WRITE)
	output.store_string(JSON.stringify(rows))
	output.close()
	game.get_tree().quit()
