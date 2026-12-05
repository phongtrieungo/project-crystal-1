extends Node

const SAVE := "user://probe-v1.txt"
var bridge: JavaScriptObject
var commands := ""
var output: Label

func _ready() -> void:
	output = Label.new()
	add_child(output)
	output.position = Vector2(18, 18)
	output.text = "Loading browser audit"
	bridge = JavaScriptBridge.get_interface("crystalProbe")
	while not bridge.is_ready():
		await get_tree().process_frame
	if FileAccess.file_exists(SAVE):
		commands = FileAccess.get_file_as_string(SAVE)
		for command in commands:
			bridge.step(int(command))
		show_result("loaded")
	else:
		show_result("ready")

func _unhandled_key_input(event: InputEvent) -> void:
	if bridge == null or not bridge.is_ready():
		return
	if not event.pressed or event.echo:
		return
	match event.physical_keycode:
		KEY_A:
			step(1)
		KEY_B:
			step(0)
		KEY_S:
			var file := FileAccess.open(SAVE, FileAccess.WRITE)
			if file == null:
				show_result("save-error")
				return
			file.store_string(commands)
			file.close()
			show_result("saved")

func step(command: int) -> void:
	bridge.step(command)
	commands += str(command)
	show_result("input")

func show_result(state: String) -> void:
	var result := "%s ticks=%d digest=%d" % [state, int(bridge.ticks()), int(bridge.digest())]
	output.text = "A or B to step, S to save, then reload.\n" + result
	bridge.publish(result)
