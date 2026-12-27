# A05-S01 · both interactive controls and render checks use the same native field.
extends Node3D

const Cave := preload("res://echo.gd")
const TURN := {KEY_UP:0, KEY_RIGHT:1, KEY_DOWN:2, KEY_LEFT:3}
var data: Dictionary
var maps := {}
var camera := Camera3D.new()
var actor := Sprite3D.new()
var torch := OmniLight3D.new()
var hint := Label.new()
var state: Dictionary
var scale_factor := 2
var playing := false
var busy := false
var samples := 0
var failed := false


func native(line: String) -> Dictionary:
	return JSON.parse_string(str(ClassDB.class_call_static(&"CrystalFrontendBridge",&"dispatch_line",line)))


func _ready() -> void:
	playing = "--play" in OS.get_cmdline_user_args()
	data = JSON.parse_string(FileAccess.get_file_as_string("res://scene.json"))
	add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.current = true
	var sky := Environment.new()
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color("131326")
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.ambient_light_color = Color("bda9ef")
	sky.ambient_light_energy = 0.62
	camera.environment = sky
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees = Vector3(-52,-32,0)
	sun.light_color = Color("ffc192")
	add_child(torch)
	torch.omni_range = 5
	torch.light_color = Color("ff9447")
	torch.light_energy = 2.8
	for key: String in data.grids:
		var cave := make_map(key)
		add_child(cave)
		maps[key] = cave
		cave.hide()
	add_child(actor)
	var pixels := FileAccess.get_file_as_bytes("res://actor.rgba")
	actor.texture = ImageTexture.create_from_image(Image.create_from_data(256,192,false,Image.FORMAT_RGBA8,pixels))
	actor.hframes = 8
	actor.vframes = 4
	actor.pixel_size = 1.0/32
	actor.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	actor.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(hint)
	hint.position = Vector2(18,12)
	hint.add_theme_font_size_override("font_size",19)
	hint.add_theme_constant_override("outline_size",6)
	if playing:
		start()
	else:
		call_deferred("replay")


func make_map(key: String) -> Cave:
	var cave := Cave.new()
	cave.build(data.grids[key],Vector2i(19,0) if key == "wood" else Vector2i(11,16),key == "wood")
	return cave


func start() -> void:
	native("start %d" % data.profile)
	state = native(data.trace[0].command)
	display(leader(),0)


func leader() -> Vector2:
	return Vector2(state.trail[0][0]+0.5,state.trail[0][1]+0.5)


func display(at: Vector2, column: int, reveal := true) -> void:
	var cave: Cave = maps[state.map]
	for node: Cave in maps.values(): node.visible = node == cave
	var foot := Vector3(at.x,cave.height(at.y),at.y)
	cave.reveal(foot,reveal)
	var focus := foot + Vector3.UP*0.7
	var a := deg_to_rad(40.0)
	camera.size = 720.0/(32*scale_factor)
	camera.position = focus + (Vector3(1,0,1).normalized()*cos(a)+Vector3.UP*sin(a))*48
	camera.look_at(focus)
	torch.position = foot+Vector3(-0.5,1.55,0)
	var uv := camera.unproject_position(foot)
	actor.offset = Vector2(0,24)+(uv.round()-uv)*Vector2(1,-1)/scale_factor
	# Keep the upright billboard clear of the rear wall without shifting its projection.
	actor.position = foot + camera.global_basis.z*0.95
	actor.frame = ((int(state.facing)+2)%4)*8 + column
	var name_key := "Reedwood" if cave.outside else "Echo Cave   ·   Upper gallery"
	var info := "Arrows   Walk     Shift + arrow   Face     Enter   Use     Z   Zoom     R   Restart"
	if cave.outside and state.trail[0] == [19,1]: info = "Face north and press Enter to descend."
	elif not cave.outside and state.trail[0] == [11,15]: info = "Follow the steps north, or face south and press Enter to leave."
	hint.text = name_key+"\n"+info


func _unhandled_key_input(event: InputEvent) -> void:
	if not playing or busy or not event is InputEventKey or not event.pressed or event.echo: return
	var key: Key = event.keycode
	if key == KEY_R:
		start()
		return
	if not maps.has(state.map): return
	if key == KEY_Z:
		scale_factor = 3-scale_factor
		display(leader(),0)
		return
	if not TURN.has(key) and key != KEY_ENTER: return
	var before := leader()
	state = native("step 2 0" if key == KEY_ENTER else "step %d %d" % [int(event.shift_pressed),TURN[key]])
	if not maps.has(state.map):
		hint.text = "End of the cave trial.     R   Restart"
		return
	if state.event == 1:
		busy = true
		for i in 4:
			display(before.lerp(leader(),(i+1)/4.0),i+2)
			await get_tree().create_timer(0.08).timeout
		busy = false
	display(leader(),0)
	if state.status: hint.text += "     Blocked"


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


func geometry(cave: Cave, key: String) -> void:
	var walkable := {}
	for coords: Array in data.walkable[key]:
		walkable[Vector2i(coords[0],coords[1])] = true
	check(cave.inside_corners > 0 and cave.outside_corners > 0,"missing corners")
	check(cave.floors.size() == cave.grid.size()*cave.grid[0].length(),"missing tiles")
	var edges := 0
	for cell: Vector2i in cave.floors:
		var pieces: Array = cave.floors[cell]
		check(walkable.has(cell) == (cave.token(cell) in [".",",","=","!"]),"walkability drift")
		var last := float(cell.y)
		for node: MeshInstance3D in pieces:
			var box := node.global_transform*node.get_aabb()
			check(box.position.x == cell.x and box.end.x == cell.x+1 and box.position.z == last,"tile gap")
			if walkable.has(cell):
				check(box.end.y == cave.height(box.get_center().z),"foot height mismatch")
			last = box.end.z
		check(last == cell.y+1,"unfinished tile")
		if not walkable.has(cell): continue
		for side in [Vector2i.RIGHT,Vector2i.DOWN]:
			var next: Vector2i = cell+side
			if not walkable.has(next): continue
			var adjacent: Array = cave.floors[next]
			if side == Vector2i.RIGHT:
				check(pieces.size() == adjacent.size(),"mismatched treads")
				for i in mini(pieces.size(),adjacent.size()):
					var lhs: MeshInstance3D = pieces[i]
					var rhs: MeshInstance3D = adjacent[i]
					check(lhs.position.y == rhs.position.y and lhs.position.z == rhs.position.z,"uneven tread")
				edges += 1
				continue
			var left: MeshInstance3D = pieces.back()
			var right: MeshInstance3D = cave.floors[next].front()
			var a := left.global_transform*left.get_aabb()
			var b := right.global_transform*right.get_aabb()
			check(absf(a.end.y-b.end.y) <= 0.125 and a.position.y == b.position.y,"open ledge %s to %s" % [cell,next])
			edges += 1
	print(key," cells ",walkable.size()," joins ",edges," corners ",cave.inside_corners,"/",cave.outside_corners)


func inspect_frame(label := "") -> int:
	await RenderingServer.frame_post_draw
	var frame := get_viewport().get_texture().get_image()
	if label != "":
		check(frame.save_png("res://%s-%dx.png" % [label,scale_factor]) == OK,"capture")
	var origin := Vector2i(camera.unproject_position(actor.position).round())-Vector2i(16,48)*scale_factor
	var source := actor.texture.get_image()
	var base := Vector2i(actor.frame%8*32,actor.frame/8*48)
	var lost := 0
	for y in 48:
		for x in 32:
			var c := source.get_pixelv(base+Vector2i(x,y))
			if c.a < 1: continue
			for dy in scale_factor:
				for dx in scale_factor:
					var got := frame.get_pixelv(origin+Vector2i(x,y)*scale_factor+Vector2i(dx,dy))
					if maxi(abs(c.r8-got.r8),maxi(abs(c.g8-got.g8),abs(c.b8-got.b8))) > 5:
						lost += 1
	return lost


func replay() -> void:
	for key: String in maps: geometry(maps[key],key)
	for factor in [1,2]:
		scale_factor = factor
		start()
		for i in data.trace.size():
			var step: Dictionary = data.trace[i]
			var before := leader()
			state = native(step.command)
			if state != step.row:
				push_error("native divergence at ",i)
				get_tree().quit(1)
				return
			if i == 6:
				display(leader(),0,false)
				var hidden := await inspect_frame("fault")
				print("Corner (11,10) ",factor,"x lost ",hidden)
				check(hidden > 0,"missed occlusion")
			var count := 5 if state.event == 1 else 1
			for j in count:
				var pos := before.lerp(leader(),(j+1)/4.0) if j < count-1 else leader()
				display(pos,j+2 if j < count-1 else 0)
				var label: String = {0:"wood",1:"mouth",6:"corner",34:"ledge"}.get(i,"") if j == count-1 else ""
				var lost := await inspect_frame(label)
				check(lost == 0,"hidden at %s, %d pixels" % [pos,lost])
				samples += 1
			check(native("test %d %s" % [data.profile,state.bytes]).bytes == state.bytes,"render mutated field")
	for key: String in maps: geometry(maps[key],key)
	print("A05-S01 complete ",samples)
	get_tree().quit(1 if failed else 0)
