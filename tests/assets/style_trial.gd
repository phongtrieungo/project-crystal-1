# A01-S02. Original static scale fixtures, drawn directly on integer grids.
extends SceneTree

const INK := "211d38"
const RIM := "ffdf95"
const SIZE := Vector2i(1104, 192)
var view := SubViewport.new()
var stage: Node3D
var camera: Camera3D
var probes: Array[Dictionary] = []
var faults := 0
var checks := 0
var output: String
var drift := false
var reported := {}


func rect(im: Image, x: int, y: int, w: int, h: int, color: String) -> void:
	im.fill_rect(Rect2i(x, y, w, h), Color(color))


func border(im: Image, color: String) -> void:
	var src := im.duplicate() as Image
	for y in im.get_height():
		for x in im.get_width():
			var p := Vector2i(x, y)
			if src.get_pixelv(p).a: continue
			for delta in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]:
				if Rect2i(Vector2i.ZERO, im.get_size()).has_point(p+delta) and src.get_pixelv(p+delta).a:
					im.set_pixelv(p, Color(color))
					break


func figure(dir: int, battle: bool, night: bool) -> Image:
	var im := Image.create(64 if battle else 32, 64 if battle else 48, false, Image.FORMAT_RGBA8)
	var x := im.get_width()/2
	var y := im.get_height()-2
	var side := dir%2 == 1
	var back := dir == 0
	var shift := 3 if side else 0
	var coat := "146275"
	var light := "42b8af"
	var red := "b93446"
	var gold := "ffb747"
	var skin := "ffbd84"
	# Long scarf and raised lantern give the battle pose a wider footprint.
	if battle:
		for i in 5:
			rect(im, x-10-i*4, y-23-i*2, 6, 8, red)
			rect(im, x-10-i*4, y-23-i*2, 5, 2, "fa674a")
		rect(im, x+8, y-18, 13, 5, coat)
		rect(im, x+17, y-20, 5, 6, skin)
		rect(im, x+20, y-52, 2, 49, "6f3541")
		rect(im, x+16, y-52, 10, 13, INK)
		rect(im, x+17, y-49, 8, 8, gold)
		rect(im, x+19, y-48, 4, 6, "fff9c8")
		rect(im, x+19, y-55, 4, 3, gold)
		rect(im, x+21, y-14, 1, 10, gold)
	for i in [-1, 1]:
		var bx: int = x+i*(7 if battle else 5)-3
		rect(im, bx, y-10, 6, 10, INK)
		rect(im, bx+1, y-6, 5, 4, "8c4143")
		rect(im, bx+shift-1, y-2, 7, 2, "633143")
		rect(im, bx, y-6, 6, 1, gold)
	for i in 4:
		rect(im, x-7-i, y-23+4*i, 14+i*2, 5, coat)
		rect(im, x-7-i, y-23+4*i, 4, 4, light)
	rect(im, x-10, y-9, 20, 2, "123954")
	rect(im, x-8, y-16, 16, 3, INK)
	rect(im, x-2+shift, y-16, 4, 3, gold)
	if back:
		rect(im, x-6, y-21, 12, 12, red)
		rect(im, x-2, y-18, 4, 4, gold)
	else:
		rect(im, x-2+shift, y-21, 2, 5, light)
	for i in [-1, 1]:
		if battle and i == 1: continue
		var arm: int = x+i*(5 if side else 10)-2
		rect(im, arm, y-21, 5, 9, coat)
		rect(im, arm, y-21, 4, 4, light)
		rect(im, arm, y-14, 5, 2, gold)
		rect(im, arm+1, y-12, 4, 2, skin)
	rect(im, x-9, y-26, 18, 5, red)
	rect(im, x-8, y-25, 14, 2, "ff754f")
	# Chestnut bob, face and a folded sea-green cap.
	rect(im, x-10, y-36, 20, 10, "633143")
	rect(im, x-8, y-30, 16, 5, "44273d")
	if not back:
		rect(im, x-8+shift, y-35, 16, 8, skin)
		rect(im, x-6+shift, y-27, 12, 2, "e9825e")
		for eye in ( [7] if side else [-5, 4] ):
			rect(im, x+eye, y-32, 2, 4, INK)
			rect(im, x+eye, y-32, 1, 1, "fff5d8")
		rect(im, x-9+shift, y-35, 5, 4, "8c4143")
		rect(im, x-3+shift, y-35, 4, 2, "8c4143")
		rect(im, x-8+shift, y-29, 3, 1, "ed725c")
	rect(im, x-10, y-40, 19, 6, coat)
	rect(im, x-8, y-43, 13, 4, light)
	rect(im, x-5, y-44, 8, 2, light)
	rect(im, x-11+shift, y-36, 22, 2, "123954")
	rect(im, x-10, y-38, 19, 2, gold)
	rect(im, x-9, y-40, 3, 3, "fff5cc")
	if dir == 3: im.flip_x()
	border(im, INK)
	if night: border(im, RIM)
	return im


func marker() -> Image:
	var im := Image.create(24, 24, false, Image.FORMAT_RGBA8)
	for i in 8:
		rect(im, 3+i, 5+i, 18-2*i, 4, "ffb747")
		rect(im, 4+i, 5+i, 16-2*i, 1, "fff9c8")
	border(im, INK)
	return im


func tile(night: bool, water: bool) -> Image:
	var im := Image.create(32, 32, false, Image.FORMAT_RGBA8)
	im.fill(Color(("224264" if water else "46506b") if night else ("26859b" if water else "dcac72")))
	var fleck := ("477a99" if water else "555d76") if night else ("8cdbcf" if water else "f2cb85")
	for i in 8:
		rect(im, (i*13)%25, (i*7+i*i)%29, 6 if water else 2, 1, fleck)
	rect(im, 0, 30, 12 if water else 5, 1, ("183251" if night else "18657b") if water else ("38405a" if night else "c08c60"))
	return im


func box(pos: Vector3, dims: Vector3, color: String, texture: Texture2D = null) -> void:
	var node := MeshInstance3D.new()
	var mesh: PrimitiveMesh
	if texture:
		var plane := PlaneMesh.new()
		plane.size = Vector2(dims.x, dims.z)
		pos.y += dims.y/2
		mesh = plane
	else:
		var cube := BoxMesh.new()
		cube.size = dims
		mesh = cube
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(color)
	mat.albedo_texture = texture
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	mesh.material = mat
	node.mesh = mesh
	node.position = pos
	stage.add_child(node)


func sprite(im: Image, foot: Vector3, scale: int, offset: int, bad: bool) -> void:
	var s := Sprite3D.new()
	s.texture = ImageTexture.create_from_image(im)
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	s.pixel_size = 1.0/32
	s.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	var projected := camera.unproject_position(foot)
	var pivot := (projected/scale).round()*scale
	var delta := (pivot-projected)/scale
	s.offset = Vector2(delta.x, -delta.y + im.get_height()/2.0 + offset + (0.5 if bad else 0.0))
	# Bias along the view ray so the top of the contact shadow cannot clip the sole.
	s.position = foot + camera.global_basis.z * 0.06
	stage.add_child(s)
	var anchor := camera.unproject_position(s.global_position) + Vector2(s.offset.x, im.get_height()/2.0 + offset - s.offset.y)*scale
	if anchor.distance_to(pivot) > 0.01:
		if not reported.has(scale):
			reported[scale] = true
			print("FAIL foot pivot drift at ", scale, "x: ", snappedf(anchor.distance_to(pivot), 0.001), " display pixels")
		faults += 1
	probes.append({"source":im, "corner":Vector2i(pivot)-Vector2i(im.get_width()/2, im.get_height()+offset)*scale})


func arrange(angle: int, scale: int, night: bool, reduced: bool) -> void:
	if stage: stage.free()
	probes.clear()
	view.size = SIZE*scale
	stage = Node3D.new()
	view.add_child(stage)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = SIZE.y/32.0
	stage.add_child(camera)
	var front := Vector3(1, 0, 1).normalized()
	var a := deg_to_rad(angle)
	camera.position = (front*cos(a)+Vector3.UP*sin(a))*48
	camera.look_at(Vector3.ZERO)
	camera.current = true
	var ground := ImageTexture.create_from_image(tile(night, false))
	var water := ImageTexture.create_from_image(tile(night, true))
	for i in range(-18, 19):
		for j in range(-18, 19):
			if abs(i+j)>11 or abs(i-j)>26: continue
			var wet: bool = abs(i-j)<8 and i+j>=1
			box(Vector3(i, -0.15, j), Vector3(1, 0.3, 1), "ffffff", water if wet else ground)
	for n in 12:
		var k := n*2-11
		var foot := Vector3(k, 0, -k)
		if n < 4:
			var gate := foot-front*1.05
			var wall := "493653" if night else "984638"
			for side in [-1, 1]:
				var post: Vector3 = gate+Vector3(1, 0, -1)*side*0.76
				box(post+Vector3.UP*0.91, Vector3(0.36, 1.82, 0.36), wall)
				box(post+Vector3.UP*1.21, Vector3(0.4, 0.28, 0.4), "ffbf56")
			for r in 3:
				var beam := stage.get_child_count()
				box(gate+Vector3.UP*(1.89+r*0.19), Vector3(2.75-r*0.48, 0.2, 0.84-r*0.15), ["412e42", "197774", "124456"][r])
				(stage.get_child(beam) as Node3D).rotation.y = PI/4
		if not reduced:
			box(foot+Vector3.UP*0.01, Vector3(0.67, 0.02, 0.44), "292841" if night else "936141")
		sprite(figure(n%4, n >= 8, night), foot, scale, 0, drift and n == 0)
		if n >= 8: sprite(marker(), foot+front*0.01, scale, 60, false)


func inspect(frame: Image, scale: int) -> void:
	for probe in probes:
		var src: Image = probe.source
		var corner: Vector2i = probe.corner
		for y in src.get_height():
			for x in src.get_width():
				var expected := src.get_pixel(x, y)
				if expected.a == 0: continue
				for j in scale:
					for i in scale:
						var p := corner + Vector2i(x*scale+i, y*scale+j)
						var got := frame.get_pixelv(p)
						checks += 1
						# Compatibility rounds some dark sRGB channels during rendering.
						var diff := Vector3(got.r-expected.r, got.g-expected.g, got.b-expected.b).abs()
						if diff[diff.max_axis_index()] > 5.0/255:
							if faults == 0: print("FAIL at ", p, " expected ", expected, " got ", got)
							faults += 1


func _initialize() -> void:
	output = OS.get_cmdline_user_args()[0]
	drift = "--drift" in OS.get_cmdline_user_args()
	call_deferred("run")


func run() -> void:
	root.add_child(view)
	view.own_world_3d = true
	for angle in [35, 40, 45]:
		for reduced in [false, true]:
			for scale in [1, 2]:
				var sheet := Image.create(SIZE.x*scale, SIZE.y*2*scale, false, Image.FORMAT_RGBA8)
				for night in [false, true]:
					arrange(angle, scale, night, reduced)
					view.render_target_update_mode = SubViewport.UPDATE_ONCE
					await RenderingServer.frame_post_draw
					var frame := view.get_texture().get_image()
					frame.convert(Image.FORMAT_RGBA8)
					inspect(frame, scale)
					sheet.blit_rect(frame, Rect2i(Vector2i.ZERO, frame.get_size()), Vector2i(0, frame.get_height() if night else 0))
				var name := "%d-%s-%dx.png" % [angle, "reduced" if reduced else "standard", scale]
				if sheet.save_png(output.path_join(name)) != OK:
					quit(2)
					return
	print("A01-S02: ", checks, " pixel checks, ", faults, " failures")
	quit(1 if faults else 0)
