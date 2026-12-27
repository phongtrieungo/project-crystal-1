# CH01-04 · Count pixels that dressing hides. Inherit the shipped field scene.
extends "res://field.gd"

const PROBE := Color(1, 0, 1)
const NAMES := ["ford", "hall", "shop", "inn", "west", "east", "wood", "upper", "lower", "vault", "road"]
const PARTY := 2
const MARK := 4
var failures := 0
var strides := 0
var flat := StandardMaterial3D.new()


func _ready() -> void:
	super._ready()
	set_process(false)
	set_process_unhandled_key_input(false)
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.albedo_color = PROBE
	run.call_deferred()


func fail(message: String) -> void:
	failures += 1
	if failures <= 30: print("CH01-04 FAIL ", message)


# An independent FLD1 checkpoint with the party gathered on one tile.
func stand(map: String, at: Vector2i, face: int, state: int) -> bool:
	var raw := PackedByteArray()
	raw.resize(32)
	for i in 4: raw[i] = "FLD1".unicode_at(i)
	raw[4] = 1
	raw[8] = 1
	raw[9] = NAMES.find(map)
	raw[10] = state
	raw[11] = face
	for i in 4:
		raw[16 + i * 2] = at.x
		raw[17 + i * 2] = at.y
	raw[24] = 100
	var row := dispatch("load 1 " + raw.hex_encode())
	if row.status != 0 or row.bytes != raw.hex_encode(): return false
	last_state = row
	sync_field(true)
	return true


func count(area: Rect2i, mask: int) -> int:
	town_camera.cull_mask = mask
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	area = area.intersection(Rect2i(Vector2i.ZERO, image.get_size()))
	var data := image.get_region(area)
	data.convert(Image.FORMAT_RGB8)
	var bytes := data.get_data()
	var total := 0
	for i in range(0, bytes.size(), 3):
		if bytes[i] > 215 and bytes[i + 1] < 45 and bytes[i + 2] > 215: total += 1
	return total


func around(at: Vector3, w: int, h: int) -> Rect2i:
	var p := Vector2i(town_camera.unproject_position(at))
	return Rect2i(p - Vector2i(w / 2, h - 24), Vector2i(w, h))


func meshes(node: Node, out: Array) -> Array:
	if node is GeometryInstance3D: out.append(node)
	for child in node.get_children(): meshes(child, out)
	return out


# Compare the drawn shapes with the authored tokens, not with the builder's records.
func geometry(map: String) -> void:
	var rows: Array = WORLD.maps[map].grid
	var ground := {}
	var filled := {}
	for node in meshes(scenery, []):
		if not node.is_visible_in_tree(): continue
		if node is MultiMeshInstance3D:
			for i in node.multimesh.instance_count:
				var origin: Vector3 = node.multimesh.get_instance_transform(i).origin - scenery.facing.z * 0.06
				var cell := Vector2i(floori(origin.x), floori(origin.z))
				filled[cell] = true
				if scenery.token(cell) != "T": fail("%s plant on %s" % [map, cell])
			continue
		if node is MeshInstance3D and node.mesh is ArrayMesh and node.get_parent() == scenery:
			var faces: PackedVector3Array = node.mesh.get_faces()
			for i in range(0, faces.size(), 3):
				var c := (faces[i] + faces[i + 1] + faces[i + 2]) / 3
				ground[Vector2i(floori(c.x), floori(c.z))] = true
			continue
		if node is Sprite3D or (node is MeshInstance3D and node.mesh is PlaneMesh): continue
		var parent: Node = node.get_parent()
		if parent.name == "beam" or str(parent.name).begins_with("ferry"): continue
		var box: AABB = node.global_transform * node.get_aabb()
		for y in range(maxi(0, floori(box.position.z)), mini(rows.size(), ceili(box.end.z))):
			for x in range(maxi(0, floori(box.position.x)), mini(rows[0].length(), ceili(box.end.x))):
				var core := Rect2(x + 0.2, y + 0.2, 0.6, 0.6)
				if not core.intersects(Rect2(box.position.x, box.position.z, box.size.x, box.size.z)): continue
				var top := maxf(Scenery.height(map, y + 0.01), Scenery.height(map, y + 0.99))
				var low := minf(Scenery.height(map, y + 0.01), Scenery.height(map, y + 0.99))
				var cell := Vector2i(x, y)
				if box.end.y > low - 0.16 and box.position.y < low: ground[cell] = true
				if box.end.y > top + 0.12:
					filled[cell] = true
					if box.position.y < top + 1.5 and rows[y][x] in [".", ",", "=", "!"]: fail("%s %s blocks %s" % [map, node.get_path(), cell])
	for y in rows.size():
		for x in rows[y].length():
			var cell := Vector2i(x, y)
			var mark: String = rows[y][x]
			if mark in [".", ",", "=", "!"]:
				if not ground.has(cell): fail("%s no floor %s" % [map, cell])
			elif mark == "~":
				if scenery.ART.layout.has(map) and ground.has(cell): fail("%s dry water %s" % [map, cell])
			elif mark not in ["D", "N"] and not filled.has(cell): fail("%s invisible obstacle %s %s" % [map, mark, cell])


func hide_party() -> void:
	for node in actors + ([resident] if resident else []) + foes.keys(): node.visible = false


func probe_party(map: String, state: int) -> int:
	var rows: Array = WORLD.maps[map].grid
	var silhouette: ImageTexture
	var seen := 0
	for y in rows.size():
		for x in rows[y].length():
			if rows[y][x] not in [".", ",", "=", "!"]: continue
			if not stand(map, Vector2i(x, y), 2, state): continue
			hide_party()
			var leader := actors[0]
			leader.visible = true
			for child in leader.get_children(): child.visible = child == leader.sprite
			if not silhouette:
				var image := leader.sprite.texture.get_image()
				for v in image.get_height():
					for u in image.get_width():
						if image.get_pixel(u, v).a > 0: image.set_pixel(u, v, PROBE)
				silhouette = ImageTexture.create_from_image(image)
			leader.sprite.texture = silhouette
			leader.sprite.layers = PARTY
			var area := around(leader.position, 76, 130)
			var want := await count(area, PARTY)
			var got := await count(area, 0xFFFFF)
			if want < 900 or got < want: fail("%s party %s shows %d of %d" % [map, Vector2i(x, y), got, want])
			seen += 1
			# Halfway through each step east and south, before any cutaway settles.
			for side: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
				if not scenery.walkable(Vector2i(x, y) + side) or not scenery.cutaway: continue
				var at := Vector3(x + 0.5 + side.x * 0.5, 0, y + 0.5 + side.y * 0.5)
				at.y = Scenery.height(map, at.z)
				leader.position = at
				follow_camera(at)
				scenery.advance(0.08, [at], false)
				area = around(at, 76, 130)
				want = await count(area, PARTY)
				got = await count(area, 0xFFFFF)
				if want < 900 or got < want: fail("%s step %s to %s shows %d of %d" % [map, Vector2i(x, y), side, got, want])
				strides += 1
	return seen


# View each landmark from every tile that can use it.
func probe_marks(map: String, state: int, gated := false) -> int:
	var rows: Array = WORLD.maps[map].grid
	var seen := 0
	if view_key != map: stand(map, first_tile(map), 2, state)
	var cells: Array = scenery.targets.keys() if not gated else scenery.gates.filter(func(g: Dictionary) -> bool: return g.node.visible).map(func(g: Dictionary) -> Vector2i: return g.cell)
	for cell: Vector2i in cells:
		for face in 4:
			var from: Vector2i = cell - DELTAS[face]
			if from.x < 0 or from.y < 0 or from.y >= rows.size() or from.x >= rows[0].length(): continue
			if rows[from.y][from.x] not in [".", ",", "="] or not stand(map, from, face, state): continue
			hide_party()
			var nodes: Array = []
			if gated:
				for g in scenery.gates:
					if g.cell == cell: nodes = [g.node]
			else: nodes = scenery.targets[cell]
			# Flags retire some markers, such as the Warden after victory.
			nodes = nodes.filter(func(n: Node3D) -> bool: return n.is_visible_in_tree())
			if nodes.is_empty(): continue
			var parts: Array = []
			for node in nodes: meshes(node, parts)
			for part: GeometryInstance3D in parts:
				part.material_override = flat
				part.layers = MARK
			var area := around(Vector3(cell.x + 0.5, Scenery.height(map, cell.y + 0.5), cell.y + 0.5), 200, 260)
			var want := await count(area, MARK)
			var got := await count(area, 0xFFFFF)
			var share := float(got) / maxf(1, want)
			var spot := town_camera.unproject_position(Vector3(cell.x + 0.5, Scenery.height(map, cell.y + 0.5), cell.y + 0.5))
			if want < 60 or share < 0.5: fail("%s mark %s from %s shows %d of %d" % [map, cell, from, got, want])
			if spot.x < 24 or spot.x > 1256 or spot.y < 116 or spot.y > 606: fail("%s mark %s under HUD %s" % [map, cell, spot])
			seen += 1
			# Repaint for the next probe.
			view_key = ""
	return seen


func first_tile(map: String) -> Vector2i:
	for link: Dictionary in WORLD.links.values():
		for end: Array in link.ends:
			if end[0] == map: return Vector2i(end[3], end[4])
	return Vector2i.ZERO


func shots(folder: String) -> void:
	var views := [["ford", 15, 11, 0], ["ford", 8, 8, 0], ["ford", 21, 8, 0], ["ford", 15, 18, 2], ["ford", 15, 2, 0],
		["ford", 8, 10, 1], ["ford", 4, 15, 0], ["ford", 24, 15, 1], ["hall", 5, 5, 0], ["shop", 6, 2, 3], ["inn", 4, 3, 3], ["west", 5, 4, 0], ["east", 5, 4, 0],
		["wood", 13, 20, 0], ["wood", 13, 13, 0], ["wood", 3, 12, 3], ["wood", 7, 7, 0], ["wood", 19, 2, 0], ["wood", 25, 12, 1],
		["upper", 11, 15, 0], ["upper", 3, 3, 3], ["upper", 16, 4, 2], ["upper", 19, 2, 1], ["upper", 21, 13, 1],
		["lower", 11, 14, 0], ["lower", 4, 6, 3], ["lower", 11, 2, 0], ["vault", 7, 8, 0], ["road", 11, 4, 1]]
	for lit in 2:
		for v in views:
			if lit and v[0] not in ["ford", "wood", "road", "lower", "vault"]: continue
			var state := 63 if lit else (0 if v[0] == "ford" else 3)
			if not stand(v[0], Vector2i(v[1], v[2]), v[3], state):
				if not stand(v[0], Vector2i(v[1], v[2]), v[3], 31): continue
			town_camera.cull_mask = 0xFFFFF
			panel.queue_redraw()
			await get_tree().process_frame
			await capture_png(folder.path_join("%s-%d-%d-%s.png" % [v[0], v[1], v[2], "lit" if lit else "dark"]))


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if args[0] == "shots":
		await shots(args[1])
		get_tree().quit(0)
		return
	panel.hide()
	var fault := args[0] == "fault"
	for map: String in args[1].split(","):
		var state := 63
		if not stand(map, first_tile(map), 2, state): fail("cannot enter " + map)
		var began := Time.get_ticks_msec()
		if not fault: geometry(map)
		view_key = ""
		var start := Time.get_ticks_usec()
		sync_field(true)
		var build := (Time.get_ticks_usec() - start) / 1000
		strides = 0
		scenery.cutaway = not fault
		var tiles := await probe_party(map, state)
		var marks := 0
		if not fault:
			marks = await probe_marks(map, state)
			for closed: int in {"ford": [0], "wood": [31], "road": [], "upper": [15], "lower": [3], "vault": [15]}.get(map, []):
				for gated: bool in [false, true]:
					view_key = ""
					marks += await probe_marks(map, closed, gated)
		print("CH01-04 ", map, " tiles ", tiles, " strides ", strides, " marks ", marks, " build ms ", build, " total ms ", Time.get_ticks_msec() - began)
	print("CH01-04 failures ", failures)
	get_tree().quit(1 if failures else 0)
