# Static A02-S01 inspection sheets from the local, verified RGBA pack.
extends SceneTree

const ROLES := ["warden", "spark", "ranger", "medic", "skiffhand", "lanternist"]
var viewport := SubViewport.new()
var directory: String
var payloads: Dictionary


func label(text: String, x: int, y: int, w: int, size: int, color: String) -> void:
	var node := Label.new()
	node.text = text
	node.add_theme_font_size_override("font_size", size)
	node.add_theme_color_override("font_color", Color(color))
	node.position = Vector2(x, y)
	node.size.x = w
	node.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	viewport.add_child(node)


func panel(x: int, y: int, w: int, h: int, color: String) -> void:
	var node := ColorRect.new()
	node.color = Color(color)
	node.position = Vector2(x, y)
	node.size = Vector2(w, h)
	viewport.add_child(node)


func actor(id: String, x: int, y: int, zoom: int, mode: String, night: bool) -> void:
	var src := Image.create_from_data(32, 48, false, Image.FORMAT_RGBA8, Marshalls.base64_to_raw(payloads[id]))
	var im := Image.create(34, 50, false, Image.FORMAT_RGBA8)
	for j in 48:
		for i in 32:
			var c := src.get_pixel(i, j)
			if c.a == 0: continue
			if mode == "mask":
				c = Color("ffedc9" if night else "211d38")
			elif mode == "value":
				var lum := c.get_luminance()
				c = Color(lum, lum, lum)
			if night and mode != "mask":
				for delta: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
					var pos := Vector2i(i+1, j+1)+delta
					if pos.y < 49 and im.get_pixelv(pos).a == 0:
						im.set_pixelv(pos, Color("ffdf95" if mode == "color" else "e2e2e2"))
			im.set_pixel(i+1, j+1, c)
	var node := Sprite2D.new()
	node.centered = false
	node.texture = ImageTexture.create_from_image(im)
	node.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	node.position = Vector2(x-17*zoom, y-49*zoom)
	node.scale = Vector2.ONE*zoom
	viewport.add_child(node)


func board(zoom: int, mode: String) -> void:
	for child in viewport.get_children(): child.free()
	var col := 116 if zoom == 1 else 168
	var row := 48*zoom+22
	var width := 140+col*6
	var height := 108+row*4
	viewport.size = Vector2i(width, height)
	panel(0, 0, width, height, "102132")
	label("LANTERN FORD     /     A02 • 01", 14, 12, 258, 16, "ffcf73")
	label(mode.to_upper()+"     /     "+str(zoom)+"×", width-176, 12, 160, 16, "9ce3cc")
	for i in 6:
		label(ROLES[i].capitalize(), 128+i*col, 52, col, 17, "fff3d7")
	for r in 4:
		var night := r >= 2
		var tier := "base" if r%2 == 0 else "promoted"
		var y := 82+row*r
		var ink := "c2cfe1" if night else "59413b"
		panel(12, y, width-24, row, "39415c" if night else "f4d8a9")
		label(tier.capitalize(), 12, y+row/2-13, 116, 16, ink)
		for i in 6:
			var x := 128+i*col
			if i%2 == 0: panel(x, y, col, row, "323950" if night else "ecca97")
			actor("role."+ROLES[i]+"."+tier, x+col/2, y+row-10, zoom, mode, night)


func _initialize() -> void:
	directory = OS.get_cmdline_user_args()[0]
	payloads = JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("roles.pack"))).payloads
	call_deferred("run")


func run() -> void:
	root.add_child(viewport)
	for mode in ["color", "value", "mask"]:
		for zoom in [1, 3]:
			board(zoom, mode)
			viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			if viewport.get_texture().get_image().save_png(directory.path_join("%s-%dx.png" % [mode, zoom])) != OK:
				quit(1)
				return
	print("Six role sheets written")
	quit()
