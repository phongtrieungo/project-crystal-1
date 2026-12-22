# GW-08 isolated field workload. Record locally only after sampling.
extends "res://field.gd"

const WARM := 60
const COUNT := 120


func _ready() -> void:
	super._ready()
	var profile := int(OS.get_cmdline_user_args()[0])
	if profile == 2:
		last_state = dispatch("start 2")
		sync_field(true)
	measure.call_deferred()


func measure() -> void:
	var frames := PackedInt64Array()
	frames.resize(COUNT)
	await RenderingServer.frame_post_draw
	var first := Time.get_ticks_usec()
	for i in WARM:
		await RenderingServer.frame_post_draw
	var context := {
		"device": RenderingServer.get_video_adapter_name(),
		"renderer": RenderingServer.get_current_rendering_method(),
		"build": "debug" if OS.is_debug_build() else "release",
		"camera": str(town_camera.global_transform, "/", town_camera.size),
		"size": str(Vector2i(get_viewport().get_texture().get_size())),
		"vsync": DisplayServer.window_get_vsync_mode(),
		"profile": last_state.profile, "state": last_state.bytes,
		"warm": WARM, "count": COUNT, "interval": "each frame_post_draw",
		"workload": "ford idle v1"
	}
	var initial := OS.get_static_memory_usage()
	var previous := Time.get_ticks_usec()
	for i in COUNT:
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		frames[i] = now - previous
		previous = now
	var final := OS.get_static_memory_usage()
	var draws := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	if last_state.bytes != context.state:
		push_error("field changed during idle")
		get_tree().quit(1)
		return
	for direction in "WWNNWWWWWNN":
		command(0, "NESW".find(direction))
		while actors[0].position != spot(0):
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
	# Defer the command out of the render callback.
	await get_tree().process_frame
	var start := Time.get_ticks_usec()
	command(2, 0)
	await RenderingServer.frame_post_draw
	var transition := Time.get_ticks_usec() - start
	if view_key != "hall" or last_event != 3 or last_state.tick != 12:
		push_error("unexpected Hall arrival")
		get_tree().quit(1)
		return
	print("GW-08 ", JSON.stringify({"context": context, "frames_us": Array(frames),
		"memory_bytes": [initial, final], "draws": draws, "first_us": first,
		"hall_us": transition, "arrival": last_state.bytes}))
	get_tree().quit()
