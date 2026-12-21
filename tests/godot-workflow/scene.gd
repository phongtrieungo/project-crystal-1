# Synthetic GW-02 scene. Inherit the shipped Chapter 01 input and view path.
extends "res://field.gd"

signal key_sent(event: InputEventKey)
var requests: Array[String] = []


class Listener extends Node:
	var source: Signal
	var receive: Callable
	var leak := false

	func _enter_tree() -> void:
		if not source.is_connected(receive):
			source.connect(receive)

	func _exit_tree() -> void:
		if not leak and source.is_connected(receive):
			source.disconnect(receive)


func dispatch(line: String) -> Dictionary:
	requests.append(line)
	return super.dispatch(line)


func _ready() -> void:
	super._ready()
	run.call_deferred()


func press(code: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	key_sent.emit(event)
	event.pressed = false
	key_sent.emit(event)


func listener() -> Listener:
	var node := Listener.new()
	node.source = key_sent
	# Each instance needs a distinct subscription to model a retained old scene.
	node.receive = func(event: InputEventKey) -> void: _unhandled_key_input(event)
	return node


func run() -> void:
	var old := listener()
	old.leak = "--leak" in OS.get_cmdline_user_args()
	add_child(old)
	remove_child(old)
	var current := listener()
	add_child(current)
	remove_child(current)
	add_child(current)
	for profile in [1, 2]:
		press(KEY_1 if profile == 1 else KEY_2)
		requests.clear()
		press(KEY_UP)
		if requests != ["step 0 0"]:
			print("GW-02: expected one intent, got ", requests.size())
			old.free()
			get_tree().quit(1)
			return
		if result != 0 or last_event != 1 or last_state.tick != 1 or last_state.profile != profile \
				or last_state.map != "ford" or spot(0) != Vector3(15.5, 0, 10.5):
			printerr("GW-02: wrong walk event, snapshot or scene target")
			old.free()
			get_tree().quit(1)
			return
		var prior: String = last_state.bytes
		press(KEY_UP)
		if requests != ["step 0 0", "step 0 0"] or result != 16 or last_event != 0 \
				or last_state.bytes != prior or notice != "Path blocked":
			printerr("GW-02: rejected move changed state or feedback")
			old.free()
			get_tree().quit(1)
			return
		print("profile ", profile, ": walk 1, blocked 0, unchanged bytes")
	old.free()
	remove_child(current)
	requests.clear()
	press(KEY_UP)
	current.free()
	if not requests.is_empty() or not key_sent.get_connections().is_empty():
		printerr("GW-02: detached listener still active")
		get_tree().quit(1)
		return
	print("GW-02: scene passed")
	get_tree().quit(0)
