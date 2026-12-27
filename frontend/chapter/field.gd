extends "res://island.gd"

const WORLD = preload("res://field_maps.gd").DATA
const DELTAS := [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
const FACES := ["North", "East", "South", "West"]
const KEYS := [KEY_UP, KEY_RIGHT, KEY_DOWN, KEY_LEFT]
const FieldActor = preload("res://field_actor.gd")
var resident: FieldActor
const MAGIC := "FLIGHT01"
var root := "user://"
var actors: Array[FieldActor] = []
var panel: Control
var notice := ""
var held := -1
var repeat_in := 0.0
var following := Vector3.ZERO
var test_driver: RefCounted
var recovered := ""
var last_event := 0
var result := 0


func _ready() -> void:
	build_lighting_and_cameras()
	world_env.environment.glow_enabled = false
	world_env.environment.fog_enabled = false
	world_env.environment.ambient_light_energy = 0.5
	sun_light.light_energy = 0.62
	sun_light.rotation_degrees = Vector3(-56, -28, 0)
	sun_light.light_color = Color("ffe6c0")
	town_camera.size = 10.8
	panel = preload("res://field_hud.gd").new()
	add_child(panel)
	panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var testing := not OS.get_environment("CRYSTAL_FIELD_TEST").is_empty()
	if testing:
		root = OS.get_environment("CRYSTAL_FIELD_TEST")
	last_state = dispatch("start 1")
	sync_field(true)
	if testing:
		test_driver = preload("res://field_test.gd").new()
		test_driver.call_deferred("run_test", self, root)


func dispatch(line: String) -> Dictionary:
	var raw: Variant = ClassDB.class_call_static(&"CrystalFrontendBridge", &"dispatch_line", line)
	return JSON.parse_string(str(raw))


func checksum(bytes: PackedByteArray) -> PackedByteArray:
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(bytes)
	return hash.finish()


func slot() -> String:
	return root.path_join("fading-light-v1-%d.field" % last_state.profile)


func read_slot(path: String) -> String:
	if not FileAccess.file_exists(path): return ""
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() != 72: return ""
	if file.get_buffer(8) != MAGIC.to_ascii_buffer(): return ""
	var digest := file.get_buffer(32)
	var bytes := file.get_buffer(32)
	if bytes.size() != 32 or checksum(bytes) != digest: return ""
	var encoded := bytes.hex_encode()
	if dispatch("test %d %s" % [last_state.profile, encoded]).status != 0: return ""
	return encoded


# An incompatible file is not evidence of a torn chapter write.
func damaged_chapter(path: String) -> bool:
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_buffer(8) != MAGIC.to_ascii_buffer(): return false
	if file.get_length() != 72: return file.get_length() < 72
	var digest := file.get_buffer(32)
	return checksum(file.get_buffer(32)) != digest


func save_field() -> bool:
	if last_state.contact: return false
	var path := slot()
	# Never rotate a foreign or unreadable file over a known good checkpoint.
	var intact := not read_slot(path).is_empty()
	if FileAccess.file_exists(path + ".previous") and read_slot(path + ".previous").is_empty():
		return false
	if FileAccess.file_exists(path) and not intact:
		if recovered != path or not damaged_chapter(path) or read_slot(path + ".previous").is_empty(): return false
		if FileAccess.file_exists(path + ".damaged"): return false
		if DirAccess.rename_absolute(path, path + ".damaged") != OK: return false
	var data := str(last_state.bytes).hex_decode()
	var file := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if not file: return false
	file.store_buffer(MAGIC.to_ascii_buffer() + checksum(data) + data)
	file.flush()
	var ok := file.get_error() == OK
	file.close()
	if not ok or read_slot(path + ".tmp") != str(last_state.bytes): return false
	if intact:
		if DirAccess.copy_absolute(path, path + ".backup") != OK: return false
		if DirAccess.rename_absolute(path + ".backup", path + ".previous") != OK: return false
	return DirAccess.rename_absolute(path + ".tmp", path) == OK


func load_field() -> bool:
	var path := slot()
	recovered = ""
	for suffix: String in ["", ".previous"]:
		var data := read_slot(path + suffix)
		if data.is_empty():
			if suffix == "" and FileAccess.file_exists(path) and not damaged_chapter(path):
				return false
			continue
		var restored := dispatch("load %d %s" % [last_state.profile, data])
		if restored.status != 0: return false
		recovered = path if suffix else ""
		last_state = restored
		notice = "Field restored" if suffix == "" else "Recovered previous save"
		sync_field(true)
		return true
	return false


func _process(delta: float) -> void:
	if held >= 0:
		repeat_in -= delta
		if repeat_in <= 0:
			command(0, held)
			repeat_in = FieldActor.STEP
	advance_cast(delta)


func advance_cast(delta: float) -> void:
	for actor in actors:
		actor.advance(delta, motion_mode == "reduced")
	if resident:
		resident.advance(delta, motion_mode == "reduced")
	# Projected foot depth increases along the camera diagonal. Leader wins ties.
	var ordered := actors.duplicate()
	if resident:
		ordered.append(resident)
	ordered.sort_custom(func(a: FieldActor, b: FieldActor) -> bool:
		var front := a.position.x + a.position.z
		var back := b.position.x + b.position.z
		return a.priority < b.priority if front == back else front < back)
	for i in ordered.size():
		ordered[i].sprite.render_priority = 10 + i
	follow_camera(actors[0].position)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		held = -1


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or event.echo: return
	var key: int = event.keycode
	var d := KEYS.find(key)
	if d < 0: d = [KEY_W, KEY_D, KEY_S, KEY_A].find(key)
	if not event.pressed:
		if held == d: held = -1
		return
	held = -1
	last_event = 0
	result = 0
	if key == KEY_R:
		motion_mode = "full" if motion_mode == "reduced" else "reduced"
		advance_cast(0)
		notice = "Reduced motion" if motion_mode == "reduced" else "Full motion"
	elif d >= 0:
		command(1 if event.shift_pressed else 0, d)
		if not event.shift_pressed and not last_state.contact:
			held = d
			repeat_in = 0.29
	elif key in [KEY_ENTER, KEY_SPACE, KEY_E]:
		command(2, 0)
	elif key == KEY_ESCAPE:
		command(3, 0)
	elif key == KEY_F5:
		if not save_field(): result = 10
		notice = "Field saved" if result == 0 else "Cannot save here or slot incompatible"
	elif key == KEY_F9:
		if not load_field():
			result = 10
			notice = "No valid save for this profile"
	elif key in [KEY_1, KEY_2] and not last_state.contact:
		last_state = dispatch("start %d" % (1 if key == KEY_1 else 2))
		notice = "New journey"
		sync_field(true)
	panel.queue_redraw()


func command(op: int, d: int) -> void:
	var old: Array = last_state.trail
	var row := dispatch("step %d %d" % [op, d])
	result = int(row.status)
	last_event = int(row.event)
	last_state = row
	notice = ""
	match result:
		16: notice = "Path blocked"
		17: notice = "Nothing to use here"
		23:
			match row.map:
				"wood": notice = "Return the lens to Sen" if int(row.flags) & 16 else "Find the lens in Echo Cave"
				"lower": notice = "Align both mirrors"
				_: notice = "Defeat the Warden to open this passage"
		30: notice = "Visit Sen in Keeper’s Hall"
		28: notice = "Already aligned"
	if last_event == 4: notice = "Forest pass received"
	if last_event == 5: notice = "Mirror aligned"
	if last_state.contact: held = -1
	sync_field(last_event == 3, old)


func spot(index: int) -> Vector3:
	var xy: Array = last_state.trail[index]
	var offset := 0.0
	for other in range(index):
		if last_state.trail[other] == xy: offset += 0.46
	return Vector3(xy[0] + 0.5 + offset, 0, xy[1] + 0.5 - offset)


func sync_field(snap: bool, old: Array = []) -> void:
	if view_key != last_state.map:
		view_key = last_state.map
		follow_camera(spot(0))
		rebuild()
	for i in range(4):
		var direction := int(last_state.facing)
		if i > 0 and not snap:
			var a: Array = old[i]
			var b: Array = last_state.trail[i]
			direction = DELTAS.find(Vector2i(b[0] - a[0], b[1] - a[1]))
			if direction < 0:
				direction = actors[i].facing
		actors[i].aim(spot(i), direction, snap, motion_mode == "reduced")
	if resident:
		var relative := spot(0) - resident.position
		var toward := DELTAS.find(Vector2i(relative.x, relative.z))
		resident.aim(resident.position, toward if toward >= 0 else 2, snap, motion_mode == "reduced")
	advance_cast(0)
	panel.queue_redraw()


func follow_camera(point: Vector3) -> void:
	var grid: Array = WORLD.maps[view_key].grid
	var angle := deg_to_rad(40.0)
	var ratio := get_viewport().get_visible_rect().size.aspect()
	var r := town_camera.size * (ratio + 1.0 / sin(angle)) / sqrt(8.0)
	var focus := point
	for axis: int in [0, 2]:
		var n := float(grid[0].length() if axis == 0 else grid.size())
		focus[axis] = n/2 if n <= 2*r else clampf(point[axis], r, n-r)
	# Pad the ground beyond the map near corners to keep the party inside the HUD.
	var diff := point - focus
	var right := Vector3(1,0,-1).normalized()
	var front := Vector3(1,0,1).normalized()
	for axis: Vector3 in [right,front]:
		var limit := town_camera.size * (0.37 * ratio if axis == right else 0.28 / sin(angle))
		var distance := diff.dot(axis)
		focus += axis * (distance - clampf(distance, -limit, limit))
	following = focus
	town_camera.position = focus + (front * cos(angle) + Vector3.UP * sin(angle)) * 32
	town_camera.look_at(focus)


func rebuild() -> void:
	resident = null
	lantern_lights.clear()
	if island:
		remove_child(island)
		island.queue_free()
	island = Node3D.new()
	add_child(island)
	var grid: Array = WORLD.maps[view_key].grid
	var cave := view_key in ["upper","lower","vault"]
	var outside := view_key in ["ford","wood","road"]
	block(grid[0].length()/2.0,-0.52,grid.size()/2.0,70,0.3,70,"236777" if outside else "253247")
	for y in range(grid.size()):
		for x in range(grid[y].length()):
			var tile: String = grid[y][x]
			var color := "809196" if cave else ("dcb777" if outside else "ae7756")
			match tile:
				"~": color = "258c9f"
				",", "T": color = "78a45d"
				"=": color = "995637"
				"#": color = "485965"
				"B": color = "9d5241"
				"D": color = "ffba4b"
			var px := x + 0.5
			var pz := y + 0.5
			var tint := Color(color).darkened(float((x*37 + y*13 + x*y)%7)*0.013)
			add_box(island,Vector3(px,-0.19,pz),Vector3(1,0.38,1),tint)
			match tile:
				"T": pine(px,pz,0.52 + (x%3)*0.07,(x+y)%9==1)
				"B","#":
					# Keep the merchant visible behind the solid counter.
					var height := 0.28 if view_key == "shop" and tile == "B" and y == 3 else 0.72
					block(px,height / 2,pz,1,height,1,"efc483" if tile=="B" else "495269")
					block(px,height + 0.08,pz,0.99,0.20,0.99,color)
				"D":
					for side: int in [-1,1]:
						block(px+side*0.40,0.55,pz,0.12,1.1,0.14,"6e382c")
					block(px,1.15,pz,1.08,0.18,0.24,"ffbf4e",true)
				"N":
					var points: Dictionary = WORLD.maps[view_key].points
					var who: String = points.find_key([x, y])
					resident = add_actor(FieldActor.CAST.townsfolk[who], 0)
					resident.aim(Vector3(px, 0, pz), 2, true, false)
				"L": add_lantern(island,Vector3(px,0,pz))
				"!": add_billboard(island,Vector3(px,0.68,pz),make_enemy_texture(1),0.10)
				"C","M","S": block(px,0.42,pz,0.66,0.8,0.55,"69d9ef" if tile=="M" else "f5ac47")
				"~": block(px,0.02,pz,0.44,0.02,0.06,"77d8d8")
	if view_key == "ford":
		for link: Dictionary in WORLD.links.values():
			var door: Array = link.ends[0]
			if door[0] != "ford" or door[2] == 0: continue
			var cx := float(door[1])+0.5
			var cz := float(door[2])
			var width := 7 if door[2] == 6 else 5
			var depth := 5 if door[1] == 8 else 4
			var roof := "347478" if door[1] in [8, 25] else "a84d36"
			for i in range(5):
				block(cx,1.12+i*0.14,cz+1-depth*0.5,width+0.1,0.16,depth-i*0.77,roof if i%2==0 else "563840")
			for side: int in [-1,1]:
				block(cx+side*1.5,0.52,cz+1.03,0.68,0.53,0.1,"754326")
				block(cx+side*1.5,0.52,cz+1.1,0.49,0.37,0.05,"ffbd63",true)
	actors.clear()
	for i in range(4):
		actors.append(add_actor(FieldActor.CAST.party[i], 4 - i))
	var diamond := make_pixel_texture([
		"...k...", "..kyk..", ".kywyk.", "kywwwyk", ".kyyyk.", "..kyk..", "...k..."
	], {"k": Color("321f32"), "y": Color("ffbb27"), "w": Color("fff5ad")})
	var pointer := add_billboard(actors[0], town_camera.global_basis.y * 1.5, diamond, 1.0 / 32)
	pointer.no_depth_test = true
	pointer.render_priority = 20


func add_actor(key: String, order: int) -> FieldActor:
	var actor := FieldActor.new(key, order)
	island.add_child(actor)
	# Clear the projecting eaves and foreground door sill along the view ray.
	# Orthographic projection keeps the sole on its original ground point.
	actor.sprite.position = town_camera.global_basis.z * 2.0
	add_shadow_disc(actor, Vector3(0, 0.02, 0), 0.34)
	return actor
