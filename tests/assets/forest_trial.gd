# A03-S02 · replay scenery on the A03-S01 camera and terrain.
extends "res://ground_trial.gd"

const FRAME := Vector2i(832, 672)
var props := Node3D.new()
var textures := {}


func anchor(node: Sprite3D, cell: Array, scale: int) -> Vector2i:
	var foot := Vector3(cell[0]+0.5, 0, cell[1]+0.5)
	# Each cell is split on its NW–SE diagonal. The foot sits at its midpoint.
	for i in [0, 1]:
		if fixture.corners[int(cell[1])+i][int(cell[0])+i] == "c":
			foot.y += 0.25
	var projected := camera.unproject_position(foot)
	var pivot := (projected/scale).round()*scale
	var delta := (pivot-projected)/scale
	node.offset = Vector2(delta.x, node.texture.get_height()/2.0-delta.y)
	node.position = foot + camera.global_basis.z*0.06
	node.render_priority = int(cell[0]+cell[1])*2 + (1 if node.name == "actor" else 0)
	return Vector2i(pivot) - Vector2i(node.texture.get_width()/2, node.texture.get_height())*scale


func stamp(key: String, label: String) -> Sprite3D:
	if not textures.has(key):
		var art: Dictionary = fixture.art[key]
		var data := Marshalls.base64_to_raw(art.rgba)
		var im := Image.create_from_data(art.size[0], art.size[1], false, Image.FORMAT_RGBA8, data)
		textures[key] = ImageTexture.create_from_image(im)
	var node := Sprite3D.new()
	node.name = label
	node.texture = textures[key]
	node.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	node.pixel_size = 1.0/32
	node.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	props.add_child(node)
	return node


func mismatch(frame: Image, source: Image, corner: Vector2i, scale: int) -> int:
	var count := 0
	for y in source.get_height():
		for x in source.get_width():
			var expected := source.get_pixel(x,y)
			if expected.a < 1: continue
			for dy in scale:
				for dx in scale:
					var point := corner + Vector2i(x,y)*scale + Vector2i(dx,dy)
					if not Rect2i(Vector2i.ZERO, frame.get_size()).has_point(point):
						count += 1
						continue
					var color := frame.get_pixelv(point)
					# Match the A01-S02 Compatibility sRGB rounding allowance.
					if color.a < 1 or maxi(abs(color.r8-expected.r8), maxi(abs(color.g8-expected.g8), abs(color.b8-expected.b8))) > 5:
						count += 1
	return count


func replay(light: String, scale: int, forced: bool) -> bool:
	view.size = FRAME*scale
	camera.size = FRAME.y/32.0
	for item: Dictionary in fixture.items:
		var node := stamp(item.key+"."+light, item.key.split(".")[1]+str(item.x)+"_"+str(item.z))
		anchor(node, [item.x, item.z], scale)
	if forced:
		var canopy := stamp("grove.tree.alder."+light, "intruder")
		anchor(canopy, fixture.intruder, scale)
	var bell := stamp("grove.bell.post."+light, "bell")
	var bell_corner := anchor(bell, fixture.target, scale)
	var actor := stamp("role.ranger.base", "actor")
	var actor_image := actor.texture.get_image()
	var bell_image := bell.texture.get_image()
	for cell: Array in fixture.route:
		var corner := anchor(actor, cell, scale)
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var frame := view.get_texture().get_image()
		var blocked := mismatch(frame, bell_image, bell_corner, scale)
		var hidden := mismatch(frame, actor_image, corner, scale)
		if forced:
			print("Canopy ", light, " ", scale, "x at ", fixture.target, " lost ", blocked)
			return blocked > 0
		if blocked or hidden:
			push_error("Occluded at ", cell, " actor ", hidden, " bell ", blocked)
			return false
		if cell == fixture.route.back():
			if frame.save_png("res://%s-%dx.png" % [light, scale]) != OK:
				return false
	print(light, " ", scale, "x visible steps ", fixture.route.size())
	return true


func run() -> void:
	setup_board()
	view.add_child(props)
	for light: String in ["day", "night"]:
		arrange(light)
		for scale: int in [1, 2]:
			for forced in [true, false]:
				if not await replay(light, scale, forced):
					quit(1)
					return
				for child in props.get_children():
					child.free()
		var out := FileAccess.open("res://"+light+".json", FileAccess.WRITE)
		out.store_string(JSON.stringify(read_back()))
		out.close()
		for child in board.get_children():
			child.free()
	quit()
