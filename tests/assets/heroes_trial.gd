# A02-S04 stage 1 · place front studies in the shipped village scene. No field command.
extends "res://field.gd"


func _ready() -> void:
	super._ready()
	set_process(false)
	set_process_unhandled_key_input(false)
	run.call_deferred()


func line_up(style: String, info: Dictionary, spot_at: Vector3) -> void:
	for i in 4:
		var actor := add_actor(FieldActor.CAST.party[i], 4 - i)
		var at := spot_at + Vector3(i - 1.5, 0, 1.5 - i) * 0.92
		actor.aim(at, 2, true, true)
		actor.position = at
		actor.sprite.render_priority = 10 + int(at.x + at.z) + i % 2
		if info.is_empty(): continue
		var data := FileAccess.get_file_as_bytes("res://%s-%d.rgba" % [style, i])
		var image := Image.create_from_data(info.w, info.h, false, Image.FORMAT_RGBA8, data)
		actor.sprite.texture = ImageTexture.create_from_image(image)
		actor.sprite.hframes = 1
		actor.sprite.vframes = 1
		actor.sprite.frame = 0
		actor.sprite.offset = Vector2(0, info.h / 2.0)


func run() -> void:
	var sheets: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://heroes.json"))
	for actor in actors: actor.hide()
	panel.hide()
	var folder := OS.get_cmdline_user_args()[0]
	var places := {"door": Vector3(9.0, 0, 9.0), "square": Vector3(18.0, 0, 9.6)}
	var tag := Label.new()
	add_child(tag)
	tag.add_theme_font_size_override("font_size", 20)
	tag.add_theme_constant_override("outline_size", 8)
	tag.add_theme_color_override("font_outline_color", Color("102635"))
	# Double the captured frame so the board shows the exact in-game pixels.
	var board := Image.create(1520, 1000, false, Image.FORMAT_RGB8)
	var row := 0
	for style: String in sheets:
		tag.text = str(style).capitalize()
		for place: String in places:
			var before := island.get_child_count()
			line_up(style, sheets[style], places[place])
			follow_camera(places[place])
			scenery.advance(0, [places[place]], true, true)
			var corner := Vector2i(town_camera.unproject_position(places[place])) - Vector2i(190, 165)
			tag.position = Vector2(corner) + Vector2(8, 4)
			await get_tree().process_frame
			await capture_png(folder.path_join("%s-%s.png" % [style, place]))
			if place == "door":
				var crop := get_viewport().get_texture().get_image().get_region(Rect2i(corner, Vector2i(380, 250)))
				crop.convert(Image.FORMAT_RGB8)
				crop.resize(760, 500, Image.INTERPOLATE_NEAREST)
				board.blit_rect(crop, Rect2i(0, 0, 760, 500), Vector2i(row % 2 * 760, row / 2 * 500))
				row += 1
			for i in range(island.get_child_count() - 1, before - 1, -1):
				island.get_child(i).free()
	board.save_png(folder.path_join("compare.png"))
	print("A02-S04 views ", sheets.size() * places.size())
	get_tree().quit()
