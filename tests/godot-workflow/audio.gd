# Synthetic GW-09 consumer. Only the field bridge advances the route.
extends "res://field.gd"

var trace: Array = []
var plays := 0
var fault := ""
var silent := false


func _ready() -> void:
	super._ready()
	run_audio.call_deferred()


func player(bus: String, file: String, loop: bool) -> AudioStreamPlayer:
	AudioServer.add_bus()
	var index := AudioServer.bus_count - 1
	AudioServer.set_bus_name(index, bus)
	AudioServer.set_bus_mute(index, silent)
	var stream := AudioStreamWAV.load_from_buffer(FileAccess.get_file_as_bytes(file))
	if loop:
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		stream.loop_end = stream.data.size() / 2
	var voice := AudioStreamPlayer.new()
	voice.stream = stream
	voice.bus = bus
	add_child(voice)
	return voice


func step_field(op: int, direction: int) -> void:
	command(op, direction)
	trace.append([result, last_event, last_state.bytes])


func ring(bell: AudioStreamPlayer) -> void:
	plays += 1
	bell.play()


func run_audio() -> void:
	var args := OS.get_cmdline_user_args()
	fault = args[1]
	silent = fault in ["mute", "hidden"]
	if not ProjectSettings.load_resource_pack(args[0]) or not FileAccess.file_exists("res://bell.wav"):
		print("GW-09 missing bell")
		get_tree().quit(1)
		return
	last_state = dispatch("start " + args[2])
	sync_field(true)
	var recording := AudioEffectCapture.new()
	recording.buffer_length = 6.0
	AudioServer.add_bus_effect(0, recording)
	var music := player("Music", "res://music.wav", true)
	var air := player("Ambience", "res://air.wav", true)
	var bell := player("SFX", "res://bell.wav", false)
	bell.max_polyphony = 2
	var overlay := CanvasLayer.new()
	add_child(overlay)
	var caption := Label.new()
	overlay.add_child(caption)
	for direction in "WWNNWWWWWNN":
		step_field(0, "NESW".find(direction))
	music.volume_db = -36
	music.play()
	air.play()
	for visit in [1, 2]:
		step_field(2, 0)
		if view_key != "hall" or last_event != 3:
			push_error("Expected Hall entry")
			return get_tree().quit(1)
		await create_tween().tween_property(music, "volume_db", -24.0, 0.15).finished
		step_field(1, 2)
		step_field(2, 0)
		if view_key != "ford" or last_event != 3:
			push_error("Expected village return")
			return get_tree().quit(1)
		caption.text = "Bell · Return to the beacon"
		caption.visible = fault != "hidden"
		ring(bell)
		if fault == "duplicate" and visit == 2:
			ring(bell)
		if plays != visit or not caption.is_visible_in_tree() or caption.text.is_empty():
			print("GW-09 ", "duplicate" if plays != visit else "hidden")
			return get_tree().quit(1)
		await create_tween().tween_property(music, "volume_db", 0.0, 0.2).finished
		await get_tree().create_timer(0.85).timeout
		caption.hide()
		if visit == 1:
			step_field(1, 0)
	var fade := create_tween().set_parallel()
	for voice in [music, air]:
		fade.tween_property(voice, "volume_db", -60.0, 0.25)
	await fade.finished
	var frames := recording.get_buffer(recording.get_frames_available())
	if recording.get_discarded_frames() or frames.is_empty():
		push_error("Incomplete mix")
		return get_tree().quit(1)
	var output := FileAccess.open(args[3], FileAccess.WRITE)
	output.store_32(AudioServer.get_mix_rate())
	output.store_buffer(frames.to_byte_array())
	output.close()
	AudioServer.remove_bus_effect(0, 0)
	print("GW-09 ", JSON.stringify(trace))
	get_tree().quit()
