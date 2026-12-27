# A03-S01 · static 3D preview of the validated terrain payloads.
extends SceneTree

const ELEVATION := deg_to_rad(40.0)
const SIZE := Vector2i(832, 544)
const UVS := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
var view := SubViewport.new()
var camera := Camera3D.new()
var board := Node3D.new()
var fixture: Dictionary


func _initialize() -> void:
	call_deferred("run")


func material(key: String) -> StandardMaterial3D:
	var data := Marshalls.base64_to_raw(fixture.textures[key])
	var image := Image.create_from_data(32, 32, false, Image.FORMAT_RGBA8, data)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	mat.texture_repeat = false
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.albedo_texture = ImageTexture.create_from_image(image)
	return mat


func arrange(light: String) -> void:
	var cache := {}
	var layout: Array = fixture.layouts[light]
	for y in layout.size():
		for x in layout[y].size():
			var key: String = layout[y][x]
			if not cache.has(key):
				cache[key] = material(key)
			var cell := MeshInstance3D.new()
			var surface := SurfaceTool.new()
			surface.begin(Mesh.PRIMITIVE_TRIANGLES)
			surface.set_material(cache[key])
			# Bake world vertices so both sides of a seam use identical transforms.
			for i: int in [0, 1, 2, 0, 2, 3]:
				var uv: Vector2 = UVS[i]
				var corner: String = fixture.corners[y + int(uv.y)][x + int(uv.x)]
				surface.set_uv(uv)
				surface.add_vertex(Vector3(x + uv.x, 0.5 if corner == "c" else 0.0, y + uv.y))
			cell.mesh = surface.commit()
			cell.set_meta("collision", fixture.collision[y][x])
			board.add_child(cell)


func read_back() -> Array[String]:
	# Reconstruct in world space, independently of creation order and artwork.
	var rows: Array[String] = []
	for line: String in fixture.collision:
		rows.append("?".repeat(line.length()))
	for cell: MeshInstance3D in board.get_children():
		var center := cell.to_global(cell.get_aabb().get_center())
		var x := floori(center.x)
		var y := floori(center.z)
		rows[y][x] = cell.get_meta("collision")
	return rows


func setup_board() -> Vector3:
	fixture = JSON.parse_string(FileAccess.get_file_as_string("res://scene.json"))
	root.add_child(view)
	view.own_world_3d = true
	view.transparent_bg = true
	view.add_child(board)
	view.add_child(camera)
	var width: int = fixture.collision[0].length()
	var height: int = fixture.collision.size()
	var focus := Vector3(width, 0, height) / 2
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = SIZE.y / 32.0
	camera.position = focus + (Vector3(1, 0, 1).normalized()*cos(ELEVATION) + Vector3.UP*sin(ELEVATION))*48
	camera.look_at(focus)
	camera.current = true
	return focus


func run() -> void:
	var focus := setup_board()
	for light: String in ["day", "night"]:
		arrange(light)
		var out := FileAccess.open("res://" + light + ".json", FileAccess.WRITE)
		out.store_string(JSON.stringify(read_back()))
		out.close()
		for scale: int in [1, 2]:
			view.size = SIZE * scale
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			var frame := view.get_texture().get_image()
			var covered := 0
			# Invert the orthographic projection on the flat perimeter plane.
			# The raised interior sits entirely inside that outline.
			var unit := 32.0 * scale
			var margin := 1.5 / unit
			for y in frame.get_height():
				var forward := (y + 0.5 - view.size.y * 0.5) / (unit * sin(ELEVATION))
				for x in frame.get_width():
					var right := (x + 0.5 - view.size.x * 0.5) / unit
					if absf(forward + right) / sqrt(2.0) >= focus.x - margin: continue
					if absf(forward - right) / sqrt(2.0) >= focus.z - margin: continue
					if frame.get_pixel(x, y).a < 0.99:
						push_error("Gap at ", x, ",", y)
						quit(1)
						return
					covered += 1
			print(light, " ", scale, "x pixels ", covered)
			if covered < 4*focus.x*focus.z*600*scale*scale or frame.save_png("res://%s-%dx.png" % [light, scale]) != OK:
				quit(1)
				return
		for child in board.get_children():
			child.free()
	quit()
