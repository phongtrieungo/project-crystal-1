extends "res://island.gd"

const WORLD = preload("res://field_maps.gd").DATA
const DELTAS := [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
const FACES := ["North", "East", "South", "West"]
const KEYS := [KEY_UP, KEY_RIGHT, KEY_DOWN, KEY_LEFT]
const FieldActor = preload("res://field_actor.gd")
const Scenery = preload("res://field_scenery.gd")
var scenery: Scenery
var foes := {}
var resident: FieldActor
const MAGIC := "FLIGHT02"
const OLD_MAGIC := "FLIGHT01"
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
	world_env.environment.background_mode = Environment.BG_COLOR
	sun_light.rotation_degrees = Vector3(-56, -28, 0)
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


# Version 2 files hold a journey. Version 1 files hold only a field and are never rewritten.
func slot(old := false) -> String:
	return root.path_join("fading-light-v%d-%d.field" % [1 if old else 2, last_state.profile])


func read_slot(path: String, old := false) -> String:
	if not FileAccess.file_exists(path): return ""
	var size := 32 if old else 160
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() != 40 + size: return ""
	if file.get_buffer(8) != (OLD_MAGIC if old else MAGIC).to_ascii_buffer(): return ""
	var digest := file.get_buffer(32)
	var bytes := file.get_buffer(size)
	if bytes.size() != size or checksum(bytes) != digest: return ""
	var encoded := bytes.hex_encode()
	if dispatch("test %d %s" % [last_state.profile, encoded]).status != 0: return ""
	return encoded


# An incompatible file is not evidence of a torn chapter write.
func damaged_chapter(path: String) -> bool:
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_buffer(8) != MAGIC.to_ascii_buffer(): return false
	if file.get_length() != 200: return file.get_length() < 200
	var digest := file.get_buffer(32)
	return checksum(file.get_buffer(160)) != digest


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


# The newest readable checkpoint. An old save counts only when no new file exists.
func find_save() -> Dictionary:
	var path := slot()
	for suffix: String in ["", ".previous"]:
		var data := read_slot(path + suffix)
		if not data.is_empty(): return {"data": data, "recovered": path if suffix else "", "old": false}
		if suffix == "" and FileAccess.file_exists(path) and not damaged_chapter(path): return {}
	if FileAccess.file_exists(path) or FileAccess.file_exists(path + ".previous"): return {}
	for suffix: String in ["", ".previous"]:
		var data := read_slot(slot(true) + suffix, true)
		if not data.is_empty(): return {"data": data, "recovered": "", "old": true}
	return {}


func load_field() -> bool:
	recovered = ""
	var found := find_save()
	if found.is_empty(): return false
	var restored := dispatch("load %d %s" % [last_state.profile, found.data])
	if restored.status != 0: return false
	recovered = found.recovered
	last_state = restored
	notice = "Journey restored"
	if recovered: notice = "Recovered your previous save"
	if found.old: notice = "Older save upgraded. Your party has 12 coins and a tonic."
	view_key = ""
	sync_field(true)
	return true


func _process(delta: float) -> void:
	if held >= 0:
		repeat_in -= delta
		if repeat_in <= 0:
			command(0, held)
			repeat_in += FieldActor.STEP
	advance_cast(delta)


func advance_cast(delta: float, snap := false) -> void:
	var feet: Array = []
	for i in actors.size():
		var actor := actors[i]
		actor.advance(delta, motion_mode == "reduced")
		actor.position.y = Scenery.height(view_key, actor.position.z)
		# Members fanned out on one landing must not cut away the house beside it.
		if last_state.trail.find(last_state.trail[i]) == i:
			feet.append(actor.position)
	scenery.advance(delta, feet, motion_mode == "reduced", snap)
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
			repeat_in = FieldActor.STEP
	elif key in [KEY_ENTER, KEY_SPACE, KEY_E]:
		command(2, 0)
	elif key == KEY_ESCAPE:
		command(3, 0)
	elif key == KEY_F5:
		if not save_field(): result = 10
		notice = "Journey saved" if result == 0 else "Could not save. Your last save is unchanged."
	elif key == KEY_F9:
		if not load_field():
			result = 10
			notice = "No saved journey to load"
	elif key in [KEY_1, KEY_2] and not last_state.contact:
		last_state = dispatch("start %d" % (1 if key == KEY_1 else 2))
		view_key = ""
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
	# Gather around the leader's exact anchor: right, left, then far right.
	var sharing := 0
	for other in range(index):
		if last_state.trail[other] == xy: sharing += 1
	var offset: float = [0.0, 0.62, -0.62, 1.24][sharing]
	var z: float = xy[1] + 0.5 - offset
	return Vector3(xy[0] + 0.5 + offset, Scenery.height(last_state.map, z), z)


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
	if scenery.flags != int(last_state.flags):
		scenery.present(int(last_state.flags))
		scenery.light(sun_light, world_env.environment)
	for foe: Sprite3D in foes:
		foe.visible = (int(last_state.flags) & int(foes[foe])) == 0
	advance_cast(0, snap)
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
	# Pad beyond the map near corners so the HUD clears the party and the next threshold.
	var diff := point - focus
	var right := Vector3(1,0,-1).normalized()
	var front := Vector3(1,0,1).normalized()
	for axis: Vector3 in [right,front]:
		var limit := town_camera.size * (0.22 * ratio if axis == right else 0.16 / sin(angle))
		var distance := diff.dot(axis)
		focus += axis * (distance - clampf(distance, -limit, limit))
	focus.y = Scenery.ramp(view_key, point.z)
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
	scenery = Scenery.new()
	island.add_child(scenery)
	scenery.dress(view_key, town_camera.global_basis, int(last_state.flags))
	scenery.light(sun_light, world_env.environment)
	foes.clear()
	var points: Dictionary = WORLD.maps[view_key].points
	for who: String in points:
		var at := Vector3(points[who][0] + 0.5, 0, points[who][1] + 0.5)
		var mark: String = WORLD.maps[view_key].grid[points[who][1]][points[who][0]]
		if mark == "N":
			resident = add_actor(FieldActor.CAST.townsfolk[who], 0)
			resident.aim(at, 2, true, false)
		elif mark == "!":
			# Placeholder until the A06 enemy sheets arrive.
			var foe := add_billboard(island, at + Vector3.UP * 0.68, make_enemy_texture(1), 0.10)
			foes[foe] = 2 if who == "prowler" else 16
	actors.clear()
	for i in range(4):
		actors.append(add_actor(FieldActor.CAST.party[int(last_state.party[i].hero)], 4 - i))
	var diamond := make_pixel_texture([
		"...k...", "..kyk..", ".kywyk.", "kywwwyk", ".kyyyk.", "..kyk..", "...k..."
	], {"k": Color("321f32"), "y": Color("ffbb27"), "w": Color("fff5ad")})
	var pointer := add_billboard(actors[0], town_camera.global_basis.y * 1.98, diamond, 1.0 / 32)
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
