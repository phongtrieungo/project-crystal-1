# GW-11. Render the original Chapter field with a fixed presentation clock.
extends "res://field.gd"

var args := OS.get_cmdline_user_args()
var frame := 0


func _ready() -> void:
	super._ready()
	set_process(false)
	set_process_unhandled_key_input(false)
	last_state = dispatch("start " + args[0])
	sync_field(true)
	route.call_deferred()


func advance(count: int) -> void:
	for i in count:
		await get_tree().process_frame
		_process(1.0 / 60.0)
		frame += 1
		await RenderingServer.frame_post_draw


func differences(a: Image, b: Image, anchors: Array[Vector2i]) -> Array[int]:
	a.convert(Image.FORMAT_RGB8)
	b.convert(Image.FORMAT_RGB8)
	var left := a.get_data()
	var right := b.get_data()
	var counts: Array[int] = [0, 0]
	if left == right:
		return counts
	var zones: Array[Rect2i] = []
	for point in anchors:
		zones.append(Rect2i(point - Vector2i(42, 126), Vector2i(84, 134)))
	for i in range(0, left.size(), 3):
		if abs(left[i] - right[i]) <= 2 and abs(left[i+1] - right[i+1]) <= 2 and abs(left[i+2] - right[i+2]) <= 2:
			continue
		counts[0] += 1
		var pixel := Vector2i((i / 3) % a.get_width(), i / (3 * a.get_width()))
		for zone in zones:
			if zone.has_point(pixel):
				counts[1] += 1
				break
	return counts


func capture(label: String) -> void:
	var anchors: Array[Vector2i] = []
	for actor in actors:
		anchors.append(Vector2i(town_camera.unproject_position(actor.global_position).round()))
	var image := get_viewport().get_texture().get_image()
	var file := args[0] + "-" + label + ".png"
	if image.save_png(args[1].path_join(file)) != OK:
		push_error("Cannot save " + file)
		return
	var counts: Array[int] = []
	if args[2] != "-":
		var reference := Image.load_from_file(args[2].path_join(file))
		if reference.get_size() != image.get_size():
			push_error("Viewport changed")
			return
		counts = differences(image, reference, anchors)
	print("GW-11 ", JSON.stringify({
		"label": label, "frame": frame, "profile": last_state.profile, "map": view_key,
		"tick": last_state.tick, "event": last_event, "state": last_state.bytes,
		"anchors": anchors.map(func(p: Vector2i) -> Array: return [p.x, p.y]),
		"camera": str(town_camera.global_transform, "/", town_camera.size, "/", town_camera.projection),
		"size": str(image.get_size()), "renderer": RenderingServer.get_current_rendering_method(),
		"device": RenderingServer.get_video_adapter_name(), "changes": counts}))


func route() -> void:
	await advance(30)
	for direction in "WWNNWWWWWNN":
		command(0, "NESW".find(direction))
		await advance(2)
		if last_state.tick == 1:
			capture("walk")
		await advance(6)
	if args[3] == "clip":
		# Retain only the first thirteen rows of each cell without moving the pivot.
		var leader := actors[0].sprite
		var image := leader.texture.get_image()
		for row in leader.vframes:
			image.fill_rect(Rect2i(0, row * 60 + 13, image.get_width(), 47), Color.TRANSPARENT)
		leader.texture = ImageTexture.create_from_image(image)
	await advance(6)
	capture("door")
	await get_tree().process_frame
	command(2, 0)
	await advance(12)
	capture("hall")
	get_tree().quit()
