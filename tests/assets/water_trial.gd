# A03-S03 · synthetic travel marks come from the fixture, never from pixels.
extends SceneTree

const SIZE := Vector2i(832, 544)
const LANDING := Vector2i(11, 9)
const CORNERS := [Vector2i.ZERO, Vector2i.RIGHT, Vector2i.ONE, Vector2i.DOWN]
var grid: Array
var board := Node3D.new()
var camera := Camera3D.new()
var surface := ShaderMaterial.new()
var tiles: ImageTexture
var source: Image
var failed := false


func _initialize() -> void:
	call_deferred("run")


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


func make_board() -> void:
	RenderingServer.set_default_clear_color(Color("101e32"))
	root.add_child(board)
	root.add_child(camera)
	var focus := Vector3(8, 0, 7)
	var a := deg_to_rad(40.0)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = SIZE.y / 32.0
	camera.position = focus + (Vector3(1, 0, 1).normalized()*cos(a) + Vector3.UP*sin(a))*48
	camera.look_at(focus)
	camera.current = true
	grid = JSON.parse_string(FileAccess.get_file_as_string("res://water-grid.json"))
	var shader := Shader.new()
	shader.code = FileAccess.get_file_as_string("res://water.gdshader")
	surface.shader = shader
	source = Image.create_from_data(512, 448, false, Image.FORMAT_RGBA8,
		FileAccess.get_file_as_bytes("res://delta.rgba"))
	tiles = ImageTexture.create_from_image(source)
	surface.set_shader_parameter("delta_map", tiles)
	var waves := Image.create_from_data(32, 32, false, Image.FORMAT_RGBA8,
		FileAccess.get_file_as_bytes("res://currents.rgba"))
	surface.set_shader_parameter("currents", ImageTexture.create_from_image(waves))
	for z in grid.size():
		for x in grid[z].length():
			var cell := MeshInstance3D.new()
			var mesh := SurfaceTool.new()
			mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
			mesh.set_material(surface)
			for i: int in [0, 1, 2, 0, 2, 3]:
				var p: Vector2i = Vector2i(x,z) + CORNERS[i]
				mesh.set_uv(Vector2(p) / Vector2(16,14))
				mesh.add_vertex(Vector3(p.x,0,p.y))
			cell.mesh = mesh.commit()
			cell.set_meta("travel", grid[z][x])
			board.add_child(cell)


func read_travel() -> Array:
	var rows := []
	for z in 14:
		rows.append("?".repeat(16))
	for cell: MeshInstance3D in board.get_children():
		var center := cell.to_global(cell.get_aabb().get_center())
		rows[int(center.z)][int(center.x)] = cell.get_meta("travel")
	return rows


func configure(low: bool, reflect: bool) -> void:
	surface.set_shader_parameter("reduced", low)
	surface.set_shader_parameter("reflections", reflect)


func draw_tick(tick: int, low: bool) -> void:
	# 32 fixed ticks per loop. Reduced updates only once per four ticks.
	surface.set_shader_parameter("phase", (tick / 4) * 2 if low else tick)


func capture(tick: int, low: bool) -> Image:
	draw_tick(tick, low)
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()


func marker(frame: Image) -> int:
	var center := camera.unproject_position(Vector3(LANDING.x+0.5, 0, LANDING.y+0.5))
	var count := 0
	for y in range(-10, 11):
		for x in range(-15, 16):
			var c := frame.get_pixelv(Vector2i(center) + Vector2i(x,y))
			if c.r8 > 242 and c.g8 > 160 and c.b8 < 215:
				count += 1
	return count


# Look straight down at source scale to test the scrolling mask against an
# independent integer lookup, including the first row across every join.
func flow_errors(frame: Image, waves: Image, phase: int) -> int:
	var errors := 0
	var origin := (SIZE - source.get_size()) / 2
	for y in 448:
		for x in range(256,288):
			var base := source.get_pixel(x,y)
			if base.a8 == 0:
				continue
			var expected := waves.get_pixel(x%32, posmod(y-2*phase-8*13,32)).r8 > 0
			# Green retains contrast even under the bridge in reduced mode.
			var c := frame.get_pixelv(origin+Vector2i(x,y))
			var crest := c.g8 > base.g8+6
			if crest != expected:
				errors += 1
	return errors


func verify_flow(low: bool) -> void:
	var original := camera.transform
	camera.position = Vector3(8,48,7)
	camera.look_at(Vector3(8,0,7), Vector3.FORWARD)
	configure(low, false)
	var waves: Image = surface.get_shader_parameter("currents").get_image()
	var patch: MeshInstance3D = board.get_child(9*16+8)
	var shifted := surface.duplicate() as ShaderMaterial
	shifted.set_shader_parameter("phase", 1)
	patch.material_override = shifted
	var faults := flow_errors(await capture(0, low), waves, 0)
	print("Phase offset (8,9) mismatches ", faults)
	check(faults > 0, "missed scroll seam")
	patch.material_override = null
	for tick in range(0, 32 if low else 16, 4 if low else 1):
		var errors := flow_errors(await capture(tick, low), waves, tick/2 if low else tick)
		check(errors == 0, "flow mismatch at %d count %d" % [tick, errors])
	camera.transform = original


func exercise(low: bool, label: String) -> void:
	await verify_flow(low)
	configure(low, not low)
	var first := await capture(0, low)
	check(grid[LANDING.y][LANDING.x] == "L", "landing coordinate changed")
	var hidden := source.duplicate() as Image
	hidden.fill_rect(Rect2i(LANDING*32, Vector2i(32,32)), Color(0.1,0.4,0.5,0))
	tiles.update(hidden)
	var obscured := marker(await capture(0, low))
	check(obscured == 0, "missed hidden landing")
	tiles.update(source)
	var gold := marker(first)
	check(gold > 90, "landing too small")
	print(label, " restored marker ", obscured, " -> ", gold)
	for tick in 33:
		var frame := await capture(tick, low)
		check(marker(frame) == gold, "obscured landing at tick %d" % tick)
		check(read_travel() == grid, "travel changed")
		if tick in [0,32]:
			check(frame.get_data() == first.get_data(), "loop seam")
		if tick < 32:
			check(frame.save_png("res://%s-%02d.png" % [label,tick]) == OK, "capture failed")
	configure(low, false)
	var plain := await capture(0, low)
	check(read_travel() == grid and marker(plain) == gold, "reflection toggle changed landing")
	check((plain.get_data() == first.get_data()) == low, "reflection setting ignored")
	var out := FileAccess.open("res://"+label+".json", FileAccess.WRITE)
	out.store_string(JSON.stringify(read_travel()))
	out.close()


func benchmark(low: bool, label: String) -> void:
	configure(low, not low)
	var samples: Array[int] = []
	var last := Time.get_ticks_usec()
	for i in 160:
		draw_tick(i % 32, low)
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		if i >= 32:
			samples.append(now-last)
		last = now
	print("intervals ", label, " ", JSON.stringify(samples))


func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	print("refresh ", DisplayServer.screen_get_refresh_rate(), " vsync ", DisplayServer.window_get_vsync_mode())
	make_board()
	await exercise(false, "full")
	await exercise(true, "low")
	for low: bool in [false,true,true,false]:
		await benchmark(low, "low" if low else "full")
	print("A03-S03 observations complete")
	quit(1 if failed else 0)
